"""Exercise real Streamlit widget callbacks and session state headlessly."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

from cases import CASES
from engine import simulate


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=50)
        self.app.run()

    def last(self):
        self.assertFalse(self.app.exception)
        return self.app.session_state["history"][-1][1]

    def test_cases_reset_and_history(self):
        at = self.app
        for label, params in CASES.items():
            at.selectbox(key="scenario").select(label).run()
            row = self.last()
            self.assertAlmostEqual(row["electricity_kwe"],simulate(params).power_out)
            self.assertAlmostEqual(row["heat_kwth"],simulate(params).heat_out)
        at.slider(key="electric_value").set_value(30).run()
        self.assertAlmostEqual(self.last()["electricity_kwe"],20)
        at.button(key="reset").click().run()
        self.assertEqual(self.last()["electricity_kwe"],0)
        length=len(at.session_state["history"])
        for view in ("Electricity","Temperatures","Thermal inputs"):
            at.segmented_control(key="series").set_value(view).run()
            self.assertFalse(at.exception)
            self.assertEqual(len(at.session_state["history"]),length)
        at.button(key="clear").click().run()
        self.assertEqual(self.last()["step"],1)

    def test_control_modes(self):
        at=self.app
        at.slider(key="electric_value").set_value(27).run()
        at.segmented_control(key="policy").set_value("Manual").run()
        self.assertFalse(at.exception)
        for value in (0,100,65):
            at.slider(key="split").set_value(value).run()
            self.assertEqual(self.last()["manual_power_pct"],value)
        at.segmented_control(key="policy").set_value("Automatic").run()
        self.assertEqual(self.last()["electric_value"],27)
        self.assertAlmostEqual(self.last()["heat_kwth"],470)
        at.slider(key="flow_kg_s").set_value(0.0).run()
        self.assertEqual(self.last()["mode"],"Idle")
        at.number_input(key="heat_limit_th").set_value(0).run()
        at.slider(key="flow_kg_s").set_value(4.0).run()
        self.assertEqual(self.last()["mode"],"A · Power")
        at.segmented_control(key="policy").set_value("Manual").run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.last()["manual_power_pct"],65)
        at.button(key="reset").click().run()
        self.assertEqual(self.last()["mode"],"C · Combined")
