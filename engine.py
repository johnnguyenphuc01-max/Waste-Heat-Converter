"""Steady-state, illustrative dispatch for the approved two-branch installation.

All powers are kW. Suffixes _th and _e distinguish heat and electricity.
Temperatures are degrees Celsius, differences are kelvin and percentages are 0..100.
"""
from dataclasses import dataclass, fields
from math import isfinite
from numbers import Real

import numpy as np
from scipy.optimize import linprog

EPS = 1e-8
PRIMARY_LIFT = 20.0
GAS_APPROACH = 15.0
MAX_SUPPLY = 130.0
PLATE_APPROACH = 5.0
HALL_RETURN = 35.0
EVAPORATION = 80.0
CONDENSATION = 30.0
# Lower than the ideal efficiency even at the maximum permitted set point.
CARNOT = 1 - (CONDENSATION + 273.15) / (EVAPORATION + 273.15)


@dataclass(frozen=True)
class Inputs:
    inlet_c: float = 420
    floor_c: float = 130
    flow_kg_s: float = 4.0
    cp_kj_kgk: float = 1.1
    recovery_pct: float = 75
    primary_loss_pct: float = 4
    e101_limit: float = 1400
    power_limit_th: float = 500
    heat_limit_th: float = 850
    hall_demand_th: float = 470
    factory_demand_e: float = 20
    hall_supply_c: float = 60
    district_loss_pct: float = 6
    electric_pct: float = 5
    electric_value: float = 1
    manual_power_pct: float | None = None

    def __post_init__(self):
        for f in fields(self):
            x = getattr(self, f.name)
            if f.name == "manual_power_pct" and x is None:
                continue
            if isinstance(x, bool) or not isinstance(x, Real) or not isfinite(x) or x < 0:
                raise ValueError(f"{f.name} must be finite and non-negative")
            if f.name.endswith("_pct") and x > 100:
                raise ValueError(f"{f.name} exceeds 100%")
        if not 0 < self.cp_kj_kgk <= 10 or not 0 < self.electric_value <= 100:
            raise ValueError("Specific heat and the electricity weight must be positive and in range")
        if not HALL_RETURN < self.hall_supply_c <= 95:
            raise ValueError("Hall supply must exceed its return temperature and be at most 95 °C")
        if self.electric_pct > 7 or self.electric_pct / 100 > CARNOT:
            raise ValueError("Use a net power conversion assumption between 0% and 7%")
        if max(self.inlet_c, self.floor_c) > 2000 or self.flow_kg_s > 10000:
            raise ValueError("Gas conditions exceed the scope of this model")


@dataclass(frozen=True)
class Source:
    available: float         # Gas enthalpy above the specified floor
    recovery_limit: float    # Gross E101 ceiling after both approaches and capacity
    budget: float            # Corresponding net budget at the manifold
    outlet_floor: float
    header_c: float          # Feasible temperature if circulating
    return_c: float
    heat_ready: bool
    power_ready: bool
    heat_eff: float
    power_eff: float
    heat_bound: float
    power_bound: float


def source(p: Inputs) -> Source:
    c_gas = p.flow_kg_s * p.cp_kj_kgk
    available = c_gas * max(0.0, p.inlet_c - p.floor_c)
    hot = min(MAX_SUPPLY, p.inlet_c - GAS_APPROACH)
    ret = hot - PRIMARY_LIFT
    floor = max(p.floor_c, ret + GAS_APPROACH)
    kept = 1 - p.primary_loss_pct / 100
    header = ret + PRIMARY_LIFT * kept
    # The variable-flow water loop is inactive below its minimum return grade.
    circulating = ret >= HALL_RETURN + 2 * PLATE_APPROACH
    window = c_gas * max(0.0, p.inlet_c - floor)
    limit = min(p.e101_limit, window * p.recovery_pct / 100) if circulating else 0.0
    budget = limit * kept
    heat_ready = circulating and header >= p.hall_supply_c + 2 * PLATE_APPROACH
    power_ready = ret >= EVAPORATION + 10.0
    eh = 1 - p.district_loss_pct / 100
    ep = p.electric_pct / 100
    hmax = min(p.heat_limit_th, p.hall_demand_th / eh) if heat_ready and eh > 0 else 0.0
    pmax = min(p.power_limit_th, p.factory_demand_e / ep) if power_ready and ep > 0 else 0.0
    return Source(available, limit, budget, floor, header, ret, heat_ready,
                  power_ready, eh, ep, hmax, pmax)


def allocate(p: Inputs, s: Source) -> tuple[float, float]:
    """Return heat and power branch inputs, both thermal, in that order."""
    bounds = np.array([s.heat_bound, s.power_bound])
    target = min(s.budget, float(bounds.sum()))
    if target <= EPS:
        return 0.0, 0.0
    if p.manual_power_pct is not None:
        fraction = p.manual_power_pct / 100
        # Hold the prescribed shares. Do not quietly transfer clipped heat.
        used = np.minimum(bounds, s.budget * np.array([1 - fraction, fraction]))
    else:
        # All admitted loads have positive value. Fix maximal throughput and
        # maximize the weighted useful outputs over that feasible line.
        utility = np.array([s.heat_eff, s.power_eff * p.electric_value])
        if abs(utility[0] - utility[1]) < 1e-10:
            utility = np.array([1.0, 0.0])  # Tie goes to direct heating.
        fit = linprog(-utility, A_eq=[[1.0, 1.0]], b_eq=[target],
                      bounds=[(0, float(x)) for x in bounds], method="highs")
        if not fit.success:
            raise RuntimeError(f"Dispatch solver failed: {fit.message}")
        used = np.clip(fit.x, 0.0, bounds)
    return float(used[0]), float(used[1])


@dataclass(frozen=True)
class Result:
    src: Source
    heat_in: float
    power_in: float
    heat_out: float
    power_out: float
    gross: float
    line_loss: float
    district_loss: float
    rejected: float
    unused: float            # Unallocated net potential. Never an extra sink.
    stack: float             # Gas enthalpy left above the specified floor
    outlet_c: float
    heat_gap: float
    power_gap: float
    mode: str
    warnings: tuple[str, ...]

    @property
    def dispatched(self):
        return self.heat_in + self.power_in

    @property
    def useful(self):
        return self.heat_out + self.power_out

    @property
    def residual(self):
        return self.src.available - (self.useful + self.line_loss + self.district_loss
                                     + self.rejected + self.stack)


def simulate(p: Inputs) -> Result:
    s = source(p)
    h, g = allocate(p, s)
    used = h + g
    heat, power = h * s.heat_eff, g * s.power_eff
    gross = used / (1 - p.primary_loss_pct / 100) if used else 0.0
    outlet = p.inlet_c - gross / (p.flow_kg_s * p.cp_kj_kgk) if gross else p.inlet_c
    heat_gap = max(p.hall_demand_th - heat, 0.0)
    power_gap = max(p.factory_demand_e - power, 0.0)
    mode = {(False, False): "Idle", (True, False): "B · Heating",
            (False, True): "A · Power", (True, True): "C · Combined"}[h > EPS, g > EPS]
    messages = []
    if p.inlet_c < p.floor_c:
        messages.append("The inlet is already below the exhaust floor. Recovery is off.")
    elif s.budget <= EPS:
        messages.append("No usable heat reaches the manifold. Check gas flow, temperature and E101 limits.")
    if not s.power_ready and p.factory_demand_e:
        messages.append("CV-201 locked. The power loop requires at least 90 °C at the primary return.")
    if not s.heat_ready and p.hall_demand_th:
        messages.append(f"CV-202 locked. Heating needs a {p.hall_supply_c+10:g} °C header and a 45 °C return.")
    if heat_gap > EPS:
        messages.append(f"Community heating is short by {heat_gap:,.1f} kWth.")
    if power_gap > EPS:
        messages.append(f"Factory electricity is short by {power_gap:,.2f} kWe.")
    unused = max(s.budget - used, 0.0)
    if p.manual_power_pct is not None and unused > EPS and (heat_gap > EPS or power_gap > EPS):
        messages.append("Manual shares are fixed. Unused budget stays in the exhaust.")
    if s.budget > EPS and s.recovery_limit >= p.e101_limit - EPS:
        messages.append("The E101 rating limits recoverable heat.")
    if s.budget > EPS and unused > 0.1 * s.budget:
        messages.append(f"{unused:,.1f} kWth of net potential remains unallocated.")
    result = Result(s, h, g, heat, power, gross, gross-used, h-heat, g-power, unused,
                    max(s.available-gross, 0.0), outlet, heat_gap, power_gap, mode, tuple(messages))
    if (abs(result.residual) > 1e-6 or used > s.budget + EPS
            or (gross and outlet < s.outlet_floor - EPS)):
        raise ArithmeticError("Invalid heat balance")
    return result


def period_energy(r: Result, hours: float) -> dict[str, float]:
    """Integrate one unchanged operating point. Do not integrate UI history clicks."""
    if isinstance(hours, bool) or not isinstance(hours, Real) or not isfinite(hours) or hours < 0:
        raise ValueError("Duration must be finite and non-negative")
    return {name: rate * hours for name, rate in (
        ("available_kwh_th", r.src.available), ("recovered_kwh_th", r.gross),
        ("heating_kwh_th", r.heat_out), ("electricity_kwh_e", r.power_out),
        ("unmet_kwh_th", r.heat_gap), ("unmet_kwh_e", r.power_gap),
    )}
