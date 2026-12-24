import base64
from html.parser import HTMLParser
from pathlib import Path
import unittest
from xml.etree import ElementTree

from cases import CASES
from display import overview
from engine import simulate
from examples import generate


class DiagramReader(HTMLParser):
    chart = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "img" and a.get("class") == "wh-map":
            assert a["src"].startswith("data:image/svg+xml;base64,")
            self.chart = base64.b64decode(a["src"].split(",", 1)[1]).decode("utf-8")


class PresentationTests(unittest.TestCase):
    def test_examples_match_engine(self):
        fixture = Path(__file__).resolve().parents[1] / "example_results.csv"
        self.assertEqual(fixture.read_text(encoding="utf-8"), generate())

    def test_valves_and_animation(self):
        for name, p in CASES.items():
            r = simulate(p)
            reader = DiagramReader()
            reader.feed(overview(p, r, "Automatic", name))
            self.assertIsNotNone(reader.chart)
            ElementTree.fromstring(reader.chart)
            self.assertIn("@keyframes wh-flow", reader.chart)
            self.assertIn("CV-201 · " + ("OPEN" if r.power_in else "SHUT"), reader.chart)
            self.assertIn("CV-202 · " + ("OPEN" if r.heat_in else "SHUT"), reader.chart)
            self.assertIn('class="wh-travel"',reader.chart)
