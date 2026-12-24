"""Public release checks. No test needs GitHub credentials or internet access."""
import importlib.metadata
import re
import tomllib
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


class DeploymentTests(unittest.TestCase):
    def test_dependencies_and_root_assets(self):
        for entry in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
            if not entry.strip() or entry.startswith("#"):
                continue
            name, version = entry.strip().split("==")
            self.assertEqual(importlib.metadata.version(name), version)
        config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["theme"]["base"], "dark")
        self.assertNotIn("address", config.get("server", {}))
        self.assertNotIn("port", config.get("server", {}))
        self.assertTrue((ROOT / "style.css").is_file())
        self.assertFalse((ROOT / ".streamlit" / "secrets.toml").exists())

    def test_no_windows_paths_in_runtime(self):
        for path in [*ROOT.glob("*.py"), ROOT / "style.css", ROOT / ".streamlit" / "config.toml"]:
            self.assertNotRegex(path.read_text(encoding="utf-8"), re.compile(r"(?i)\b[a-z]:[\\/]"))

    def test_separate_visitors(self):
        a = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        a.selectbox(key="scenario").select("Low waste heat").run()
        self.assertFalse(a.exception)
        b = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
        self.assertFalse(b.exception)
        self.assertEqual(len(b.session_state["history"]), 1)
        first = b.session_state["history"][0][1]
        self.assertEqual(first["data_source"], "Simulated")
        self.assertEqual(first["scenario"], "Normal operation")
        self.assertEqual(a.session_state["history"][-1][1]["scenario"], "Low waste heat")
        self.assertEqual(a.session_state["history"][-1][1]["electricity_kwe"], 0)
        self.assertEqual(first["electricity_kwe"], 20)
