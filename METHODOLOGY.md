# Model and control method

## System boundary

The equipment names and paths follow the supplied V5 integrated model, its operating layers and the seven-scene animation. The geometry establishes the connections. All numerical set points, capacities and efficiencies in this simulator are assumptions.

| Path | Model interpretation |
| --- | --- |
| F101 → G01 → E101 → G02/G03 | Industrial exhaust transfers sensible heat on the shell side and leaves through the stack. |
| P201 → E101 → M200 → branches → M210 | Primary water stays inside the E101 tubes. Water returns to P201 after the two branches. |
| CV-201 → E201 | A separate working fluid takes heat from E201, drives T301 and returns through E302 and P301. K301 couples T301 to G301. Electricity goes to the factory via EL301. |
| CV-202 → E202 | District water passes through TK401 and E401 and returns through P401. E401 heats the separate HW402 hall circuit with P402. |
| CP201 | Mode A enables only power, B enables only heating and C enables both. Idle means zero dispatch. |

The display simplifies the physical arrangement. HX means heat exchanger. Open means positive heat allocation. Animation speed indicates activity and does not calculate hydraulic velocity or actuator position.

## 1. Exhaust and primary-water limits

All heat rates are in kWth. Mass flow is kg/s and specific heat is kJ/(kg K), so their product is kW/K. Temperatures use °C with differences in kelvin. The gas stream uses a constant specific heat, a negligible pressure change and no phase change. This uses the constant-pressure enthalpy relation described by [NASA Glenn](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/enthalpy-2-2/).

Let `Tin` be the inlet temperature, `Tmin` the user-selected outlet floor and `C = m_dot × cp`. Divide percentage controls by 100 before using them as fractions.

```text
Available gas power      A = C × max(Tin − Tmin, 0)
Primary hot set point    Th = min(130, Tin − 15)
Primary return           Tr = Th − 20
Effective gas floor      Tf = max(Tmin, Tr + 15)
E101 potential           R = min(E101 limit, f × C × max(Tin − Tf, 0))
Header temperature       Ts = Tr + 20 × (1 − Lp)
Net budget               B = R × (1 − Lp)
```

The model assumes a pressurized primary-water loop, a fixed 20 K lift through E101, variable circulation and a 15 K approach at both ends. The recovery factor `f` captures the usable fraction of the gas window after these temperature constraints. It is a lumped factor, distinct from effectiveness in a full effectiveness–NTU calculation. The primary loss fraction `Lp` reduces the temperature lift delivered to the manifold. When the return would be below 45 °C, recovery is disabled. During idle operation the display suppresses inactive water temperatures. An inlet below the configured floor stays at the inlet temperature with zero extraction and a warning.

## 2. Compatible heat loads

**Heating.** The hall return is assumed to be 35 °C. The two plate exchangers each require 5 K of approach. The header must therefore reach the requested hall supply plus 10 K and the primary return must be at least 45 °C. The heating delivery fraction is `ηh = 1 − district loss fraction`. The default combines transfer and distribution losses into 6%. The tank passes flow at steady state. The model gives it no independent demand, stored-energy credit or discharge capability.

**Electricity.** A low-temperature closed power cycle is represented by fixed evaporation at 80 °C, condensation at 30 °C and a required 10 K approach at the coldest primary-water point. CV-201 is unavailable below 90 °C primary return. The driver is a separate working fluid. Neither flue gas nor hall water enters the turbine.

The ideal upper bound at the assumed cycle temperatures is `1 − 303.15/353.15 = 14.16%` using kelvin. See [Penn State's Carnot efficiency explanation](https://courses.ems.psu.edu/egee102/node/2334). The assumed net conversion `ηe` defaults to 5%, with a dashboard range of 1–7%. This includes an allowance for cycle auxiliaries. For context, a [laboratory study of a low-temperature organic Rankine cycle](https://www.sciencedirect.com/science/article/abs/pii/S1359431123007354) reports a peak electrical efficiency of 4.7% at its 120 °C heat-source condition. That experiment involved different equipment. The selected 5% is a demonstration assumption, with no fitted relationship to this system. Residual cycle heat and conversion losses leave together. The software gives them no second use.

## 3. Dispatch

Let `h` and `g` denote the **thermal inputs** to heating and power. Let `Dh` be requested heat in kWth and `De` requested electricity in kWe. The default thermal limits are 1,400 kWth at E101, 850 kWth at E202 and 500 kWth at E201. They are independent of the CAD dimensions.

```text
H = min(E202 limit, Dh / ηh)
G = min(E201 limit, De / ηe)
0 ≤ h ≤ H        0 ≤ g ≤ G        h + g ≤ B
Useful heating   Qh = ηh × h
Net electricity  Pe = ηe × g
```

A branch bound becomes zero if its temperature test fails or its conversion fraction is zero. This avoids division by zero and dispatch to an unusable destination.

**Automatic.** All admitted marginal utilities are positive, so the minimum possible unused budget is obtained at `h + g = min(B, H + G)`. On that feasible line, SciPy's HiGHS linear program minimizes the negative of `ηh × h + w × ηe × g`. NumPy stores the bounds and utility coefficients. The weight `w` expresses relative value per useful kWh. At 1×, useful delivered power is maximized. Other weights can sacrifice useful kWh to serve a higher-value electrical load. At equal marginal value the controller prefers direct heating. With default efficiencies, electricity moves ahead of heating when `w > 0.94 / 0.05 = 18.8`. This is a continuous linear dispatch with a sharp priority change.

**Manual.** A user allocation `a` reserves a fraction of B for power. Then `g = min(a × B, G)` and `h = min((1 − a) × B, H)`. Clipped allocation stays unused. The software keeps all temperature, capacity and demand constraints active.

## 4. Actual balance and curtailed heat

```text
Gross extraction X    = (g + h) / (1 − Lp) if dispatched, otherwise 0
Actual gas outlet     = Tin − X / C if X > 0, otherwise Tin
Stack above Tmin      = A − X
Net unused potential  = B − g − h
Primary loss          = X − h − g
District loss         = h − Qh
Cycle rejection       = g − Pe
Unmet loads           = max(Dh − Qh, 0) and max(De − Pe, 0)
```

The source balance is `A = stack + primary loss + district loss + cycle rejection + Qh + Pe`. Each term appears exactly once. Unused potential is a net opportunity at the manifold. Actual extraction drops when the branches cannot use the full budget. Unused potential therefore stays upstream in the stack and cannot be added again as a separate loss.

The energy calculator multiplies each power by the selected hours of unchanged operation. For example, a constant 20 kWe over 2.5 h yields 50 kWh of electricity. The history chart records independent input changes without a time assumption.

## 5. Reproducible calculation

For **Normal operation**, the assumed inlet is 420 °C, outlet floor 130 °C, flow 4 kg/s and specific heat 1.10 kJ/(kg K). The 130 °C hot set point gives 110 °C return and a 129.2 °C header after 4% primary loss. Both grades qualify.

1. Available gas power is `4 × 1.10 × (420 − 130) = 1,276 kWth`.
2. The recovery factor is 75%. E101 could extract 957 kWth. The net budget is `957 × 0.96 = 918.72 kWth`.
3. Delivering 470 kWth to the hall needs `470 / 0.94 = 500 kWth`. Delivering 20 kWe needs `20 / 0.05 = 400 kWth`.
4. Actual extraction is `900 / 0.96 = 937.5 kWth`. The unallocated net budget is 18.72 kWth and the simulated outlet is 206.93 °C.
5. The balance closes at `338.5 + 37.5 + 30 + 380 + 470 + 20 = 1,276 kW`.

## 6. Limits of interpretation

The simulator omits flue chemistry, dew point prediction, pressure drops, actual water-flow limits beyond the assumed thermal caps, phase equilibrium, transient storage, component sizing, start-up, minimum stable loads, hydraulic balancing and external pumping electricity. It assumes a suitable condenser sink is available. A demand spike compares steady points before and after a step. The chosen temperatures do not establish safe plant conditions. Real operation would require measured gas properties, equipment curves, site constraints and independently validated control and protection systems.
