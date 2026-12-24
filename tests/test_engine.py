import unittest
from dataclasses import replace

import numpy as np

from cases import BASE, CASES
from engine import CARNOT, Inputs, simulate, period_energy


class PhysicsTests(unittest.TestCase):
    def check_point(self, p):
        r = simulate(p)
        s = r.src
        quantities = [s.available, s.budget, r.heat_in, r.power_in, r.heat_out, r.power_out,
                      r.gross,r.line_loss,r.district_loss,r.rejected,r.unused,r.stack,r.power_gap,r.heat_gap]
        self.assertTrue(all(np.isfinite(quantities)) and min(quantities)>=-1e-9)
        self.assertAlmostEqual(r.residual, 0, places=7)
        self.assertAlmostEqual(r.gross, p.flow_kg_s*p.cp_kj_kgk*(p.inlet_c-r.outlet_c))
        self.assertAlmostEqual(r.gross,r.line_loss+r.dispatched)
        self.assertAlmostEqual(r.dispatched+r.unused, s.budget)
        self.assertAlmostEqual(r.heat_gap+r.heat_out, p.hall_demand_th)
        self.assertAlmostEqual(r.power_gap+r.power_out, p.factory_demand_e)
        if p.inlet_c >= p.floor_c:
            self.assertGreaterEqual(r.outlet_c + 1e-8,p.floor_c)
        if r.gross:
            self.assertGreaterEqual(r.outlet_c+1e-8,s.return_c+15)
        self.assertLessEqual(r.heat_in,p.heat_limit_th+1e-8)
        self.assertLessEqual(r.power_in,p.power_limit_th+1e-8)
        self.assertLessEqual(r.gross,p.e101_limit+1e-8)
        self.assertLessEqual(r.gross,s.available+1e-8)
        self.assertLessEqual(r.heat_out, p.hall_demand_th+1e-8)
        self.assertLessEqual(r.power_out, p.factory_demand_e+1e-8)
        self.assertLessEqual(r.power_out, CARNOT*r.power_in+1e-8)
        if r.power_in:
            self.assertGreaterEqual(s.return_c,90)
        if r.heat_in:
            self.assertGreaterEqual(s.header_c, p.hall_supply_c+10)
            self.assertGreaterEqual(s.return_c,45)
        if p.manual_power_pct is None:
            # Independent vertex oracle for the two-variable linear program.
            best = min(s.budget, s.power_bound+s.heat_bound)
            self.assertAlmostEqual(r.dispatched,best)
            payoff = r.heat_out + p.electric_value*r.power_out
            for h in [min(best,s.heat_bound), max(0,best-s.power_bound)]:
                self.assertGreaterEqual(payoff+1e-7, h*s.heat_eff+(best-h)*s.power_eff*p.electric_value)
        else:
            self.assertLessEqual(r.power_in, s.budget*p.manual_power_pct/100+1e-8)
            self.assertLessEqual(r.heat_in, s.budget*(1-p.manual_power_pct/100)+1e-8)
        return r

    def test_hand_calculation(self):
        r=self.check_point(BASE)
        for v, ref in [(r.src.available,1276),(r.src.budget,918.72),(r.gross,937.5),
                       (r.line_loss,37.5),(r.heat_in,500),(r.heat_out,470),
                       (r.power_in,400),(r.power_out,20),(r.rejected,380),
                       (r.unused,18.72),(r.stack,338.5),(r.outlet_c,420-937.5/4.4)]:
            self.assertAlmostEqual(v,ref)
        self.assertEqual(r.mode,"C · Combined")

    def test_integrated_energy(self):
        point = simulate(BASE)
        energy = period_energy(point, 2.5)
        self.assertAlmostEqual(energy["electricity_kwh_e"], 50)
        self.assertAlmostEqual(energy["heating_kwh_th"], 1175)
        self.assertEqual(period_energy(point, 0)["heating_kwh_th"], 0)
        with self.assertRaises(ValueError):
            period_energy(point, -1)

    def test_zero_recovery_and_zero_demand(self):
        for changes in [dict(flow_kg_s=0),dict(inlet_c=130),dict(inlet_c=90),dict(e101_limit=0),
                        dict(recovery_pct=0),dict(primary_loss_pct=100),
                        dict(hall_demand_th=0,factory_demand_e=0),dict(district_loss_pct=100,electric_pct=0)]:
            p=replace(BASE,**changes)
            r=self.check_point(p)
            self.assertEqual(r.gross,0)
            self.assertEqual(r.outlet_c,p.inlet_c)
            self.assertEqual(r.mode,"Idle")

    def test_grade_cutoffs(self):
        p=replace(BASE, inlet_c=115, floor_c=75)
        r=self.check_point(p)
        self.assertEqual(r.mode,"B · Heating")
        self.assertFalse(r.src.power_ready)
        self.assertEqual(r.src.outlet_floor,95)
        self.assertGreater(self.check_point(replace(p,inlet_c=125,hall_demand_th=0)).power_in,0)
        self.assertEqual(self.check_point(replace(p,inlet_c=124,hall_demand_th=0)).power_in,0)
        self.assertEqual(self.check_point(replace(p,hall_supply_c=90)).heat_in,0)

    def test_saturation_and_surplus(self):
        r=self.check_point(CASES["High waste heat"])
        self.assertAlmostEqual(r.unused,444)
        self.assertGreater(r.outlet_c, r.src.outlet_floor)
        r=self.check_point(replace(BASE,heat_limit_th=25,power_limit_th=30))
        self.assertEqual((r.heat_in,r.power_in),(25,30))
        r=self.check_point(replace(BASE,e101_limit=100))
        self.assertAlmostEqual(r.gross,100)

    def test_scarcity_and_priority(self):
        p=CASES["Reduced E101 performance"]
        hot=self.check_point(p)
        electric=self.check_point(replace(p,electric_value=30))
        self.assertGreater(hot.heat_gap,0)
        self.assertEqual(hot.power_out,0)
        self.assertAlmostEqual(electric.power_out,20)
        self.assertGreater(hot.heat_out,electric.heat_out)
        self.assertEqual(self.check_point(replace(p,electric_value=18.8)).power_in,0)

    def test_manual_no_spill(self):
        r=self.check_point(replace(BASE,manual_power_pct=100))
        self.assertEqual(r.mode,"A · Power")
        self.assertAlmostEqual(r.unused,518.72)
        self.assertEqual(r.heat_out,0)
        self.assertEqual(self.check_point(replace(BASE,manual_power_pct=0)).power_in,0)

    def test_invalid_parameters(self):
        for kw in [dict(flow_kg_s=-1),dict(recovery_pct=101),dict(cp_kj_kgk=0),
                   dict(primary_loss_pct=float("nan")), dict(factory_demand_e=float("inf")),
                   dict(electric_pct=25),dict(manual_power_pct=-3),dict(electric_value=0)]:
            with self.assertRaises(ValueError):
                Inputs(**kw)

    def test_seeded_dispatch(self):
        rng=np.random.default_rng(2026)
        for i in range(250):
            u=rng.uniform
            p=Inputs(inlet_c=u(65,800),floor_c=u(50,380),flow_kg_s=u(0,12),
                     cp_kj_kgk=u(.5,2),recovery_pct=u(0,100),primary_loss_pct=u(0,40),
                     e101_limit=u(0,3000), heat_limit_th=u(0,2000), power_limit_th=u(0,2000),
                     hall_demand_th=u(0,1400),factory_demand_e=u(0,80),hall_supply_c=u(45,90),
                     district_loss_pct=u(0,50),electric_pct=u(1,7),electric_value=u(1,40),
                     manual_power_pct=None if i%2 else u(0,100))
            self.check_point(p)


if __name__=="__main__":
    unittest.main()
