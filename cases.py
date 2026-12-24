"""Illustrative scenarios. Each change is a new independent operating point."""
from dataclasses import replace
from engine import Inputs

BASE = Inputs()
CASES = {
    "Normal operation": BASE,
    "Low waste heat": replace(BASE, inlet_c=115, floor_c=80, flow_kg_s=3.5),
    "High waste heat": replace(BASE, inlet_c=560, flow_kg_s=6.0),
    "Heating demand spike": replace(BASE, hall_demand_th=850),
    "Reduced E101 performance": replace(BASE, recovery_pct=38),
}
