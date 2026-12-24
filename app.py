"""Streamlit interface for the local waste heat simulator."""
import csv
import io
from dataclasses import asdict
from pathlib import Path

from display import BRAND, ledger, overview, sankey

import plotly.graph_objects as go
import streamlit as st

from cases import BASE, CASES
from engine import Inputs, period_energy, simulate

st.set_page_config(page_title="Waste heat dispatch · CP201", layout="wide",
                   initial_sidebar_state="expanded", page_icon="♨")
st.html(Path(__file__).with_name('style.css'))
ss = st.session_state
ss.setdefault("scenario", next(iter(CASES)))
ss.setdefault("history", [])


def reset_case():
    for k, v in asdict(CASES[ss.scenario]).items():
        if k != "manual_power_pct":
            ss[k] = v
    ss["policy"] = "Automatic"
    ss["split"] = 50


def clear_history():
    ss.history = []


if "inlet_c" not in ss:
    reset_case()


def controls():
    st.html(BRAND)
    st.selectbox("Scenario", list(CASES), key="scenario", on_change=reset_case)
    st.segmented_control("Control mode", ["Automatic", "Manual"], required=True,
                         key="policy", width="stretch")
    # Reassign hidden sliders so Streamlit retains the last setting on mode switches.
    for key in ("electric_value", "split"):
        ss[key] = ss.get(key, 1 if key == 'electric_value' else 50)
    manual = ss.policy == "Manual"
    if manual:
        st.slider("Power share of heat budget", 0, 100, key="split", format="%d%%",
                  help="The rest is reserved for heating. Limits still apply. Spare heat stays in the exhaust.")
    else:
        st.slider("Electricity priority", 1, 40, key="electric_value", format="%d×",
                  help="Usefulness of a kWh of electricity relative to a kWh of heat. 1× maximizes useful kWh.")
    st.button("Reset scenario", icon=":material/restart_alt:", key="reset", on_click=reset_case, width="stretch")
    st.markdown("#### Demand")
    st.slider("Community heating", 0, 1500, step=10, key="hall_demand_th", format="%d kWth")
    st.slider("Factory power", 0, 75, key="factory_demand_e", format="%d kWe")
    st.markdown("#### Exhaust & recovery")
    st.slider("Inlet temperature", 50, 800, step=5, key="inlet_c", format="%d °C")
    st.slider("Mass flow", 0.0, 12.0, step=0.1, key="flow_kg_s", format="%.1f kg/s")
    st.slider("E101 recovery factor", 0, 100, key="recovery_pct", format="%d%%")
    with st.expander("Temperatures & losses"):
        st.number_input("Exhaust outlet floor (°C)", 50, 500, step=5, key="floor_c")
        st.number_input("Specific heat (kJ/kg·K)", 0.5, 2.0, step=0.01, key="cp_kj_kgk")
        st.number_input("Hall supply target (°C)", 45, 90, key="hall_supply_c")
        st.number_input("Primary loss (%)", 0, 40, key="primary_loss_pct")
        st.number_input("District loss (%)", 0, 50, key="district_loss_pct")
        st.number_input("Net heat to power (%)", 1, 7, key="electric_pct")
    with st.expander("Thermal input limits"):
        st.number_input("E101 recovery (kWth)", 0, 3000, step=50, key="e101_limit")
        st.number_input("E201 power branch (kWth)", 0, 2000, step=50, key="power_limit_th")
        st.number_input("E202 heating branch (kWth)", 0, 2000, step=50, key="heat_limit_th")
    st.caption("All inputs are simulated. This app sends no commands to equipment.")
    params = {k: ss.get(k, v) for k, v in asdict(BASE).items()}
    params["manual_power_pct"] = ss.split if manual else None
    return Inputs(**params)


def record(p, r):
    signature = (ss.scenario, p)
    if not ss.history or ss.history[-1][0] != signature:
        index = ss.history[-1][1]["step"] + 1 if ss.history else 1
        row = dict(step=index, data_source="Simulated", scenario=ss.scenario, controller=ss.policy, **asdict(p),
                   mode=r.mode, gas_kwth=r.src.available, potential_kwth=r.src.budget,
                   recovered_kwth=r.gross, heat_input_kwth=r.heat_in, power_input_kwth=r.power_in,
                   heat_kwth=r.heat_out, electricity_kwe=r.power_out, surplus_kwth=r.unused,
                   heat_gap_kwth=r.heat_gap, power_gap_kwe=r.power_gap, exhaust_out_c=r.outlet_c,
                   header_c=r.src.header_c if r.gross else None, return_c=r.src.return_c if r.gross else None,
                   primary_loss_kwth=r.line_loss, district_loss_kwth=r.district_loss,
                   cycle_rejection_kwth=r.rejected, stack_kwth=r.stack)
        ss.history = (ss.history + [(signature, row)])[-200:]
    return [row for _, row in ss.history]


def csv_data(rows):
    buff = io.StringIO()
    writer = csv.DictWriter(buff, fieldnames=rows[0].keys())
    writer.writeheader()
    writer.writerows(rows)
    return buff.getvalue()


def history_chart(rows, signals):
    fig = go.Figure()
    for name, field, color in signals:
        fig.add_scatter(x=[a["step"] for a in rows], y=[a[field] for a in rows],
                        text=[a["scenario"] for a in rows], name=name,
                        mode="lines+markers", line=dict(color=color, width=2.5, shape="hv"),
                        marker=dict(size=7), hovertemplate="%{text}<br>%{y:,.2f}<extra>%{fullData.name}</extra>")
    fig.update_layout(height=282, margin=dict(t=28,b=36,l=12,r=20), hovermode="x unified",
                      xaxis_title="Simulation step", xaxis=dict(tickmode="linear" if len(rows)<14 else "auto",
                      dtick=1 if len(rows)<14 else None, showgrid=False), yaxis=dict(rangemode="tozero"),
                      legend=dict(orientation="h",y=1.03,yanchor="bottom"))
    st.plotly_chart(fig, width="stretch", config={"displayModeBar":False})


def session(rows):
    if len(rows)==1:
        st.caption("Change an input or select another scenario to compare the next result with this first point.")
    series = st.segmented_control("History metric", ["Thermal inputs", "Electricity", "Temperatures"],
                                  key="series", default="Thermal inputs", required=True)
    signals = {
        "Thermal inputs": [("Net budget · kWth","potential_kwth","#37d9bf"),
                           ("Heating · kWth","heat_input_kwth","#ff8f54"),
                           ("Power loop · kWth","power_input_kwth","#b998fa")],
        "Electricity": [("Demand · kWe","factory_demand_e","#92a8bb"),("Delivered · kWe","electricity_kwe","#ffd26b")],
        "Temperatures": [("Inlet · °C","inlet_c","#ff8f54"),("Exhaust out · °C","exhaust_out_c","#8cb3ce"),
                         ("Header · °C","header_c","#37d9bf"),("Return · °C","return_c","#5fa9ff")],
    }
    history_chart(rows, signals[series])
    st.caption("One step per changed operating point. Up to 200 steps in this session. No measured data.")
    c1,c2,_=st.columns([1,1,1.5])
    c1.download_button("Export CSV", csv_data(rows), "simulated_dispatch.csv", "text/csv", width="stretch")
    c2.button("Clear history", key="clear", on_click=clear_history, width="stretch")


def analysis_tabs(p,r,rows):
    balance,history,model = st.tabs(["Energy balance","Simulation history","Model & limits"])
    with balance:
        left, right = st.columns([1.65,1],gap="medium")
        with left:
            if r.src.available > 1e-8:
                st.plotly_chart(sankey(r),theme=None,width="stretch",config={"displayModeBar":False})
            else:
                st.info("There is no exhaust energy above the selected floor to distribute.")
        right.html(ledger(p,r))
        st.caption("Flow widths show power in kW. The stack includes any heat left unused. The net budget is the maximum available after primary losses.")
        with st.expander("Energy over a steady operating period"):
            hours = st.number_input("Duration (hours)", 0.25, 24.0, value=1.0, step=0.25, key="hours")
            totals = period_energy(r, hours)
            cols = st.columns(3)
            cols[0].metric("Recovered heat", f"{totals['recovered_kwh_th']:,.1f} kWhth")
            cols[1].metric("Hall heating", f"{totals['heating_kwh_th']:,.1f} kWhth")
            cols[2].metric("Factory electricity", f"{totals['electricity_kwh_e']:,.2f} kWhe")
            st.caption("The current operating point is held constant for the selected period.")
    with history:
        session(rows)
    with model:
        st.markdown("""**Simulated operating points**\x20\x20
The controller works from assumed steady conditions. Each change records a step in this session.
Changing scenarios restores the scenario defaults. An hour at a constant 1 kW delivers 1 kWh.

**F101 → E101**\x20\x20
Available heat equals exhaust mass flow times specific heat times the positive inlet-to-floor temperature difference.
E101 also needs a 15 K approach at each end. Its recovery factor applies to that narrower window before the duty limit.
Water circulates at a fixed 20 K rise, with a maximum supply of 130 °C in an assumed pressurized loop.
Unused potential stays in the exhaust.

**CP201 → CV-201 and CV-202**\x20\x20
Automatic mode maximizes weighted useful output for the feasible heat budget. A 1× weight treats a kWh of electricity and a
kWh of heat equally. Manual shares reserve thermal input for each branch. An unused share stays in the exhaust.
With zero demand or no usable heat, both valves close.

**Factory power**\x20\x20
E201 heats a separate working fluid. The T301 and G301 path requires at least 90 °C primary return.
The assumed evaporation and condensation temperatures are 80 °C and 30 °C.
The simplified net conversion includes cycle auxiliaries. Remaining energy leaves through the cycle rejection term.

**Community heat**\x20\x20
E202 feeds TK401 and E401. The primary header must exceed the hall target by at least 10 K.
The buffer has no net charge or discharge in this steady-state model.
The diagram's moving highlights indicate direction. Their speeds do not represent measured velocity.
No temperatures, limits, efficiencies or outputs are certified or measured.""")
        if r.src.power_eff:
            st.info(f"At the current efficiencies, electricity takes priority above "
                    f"{r.src.heat_eff/r.src.power_eff:.2f}× when both branches compete for heat.")
    st.html('<div class="wh-foot">Concept simulation · kWth denotes thermal power. kWe denotes electrical power. All readings are simulated.</div>')


with st.sidebar:
    params = controls()
result = simulate(params)
log = record(params,result)
st.html(overview(params,result,ss.policy,ss.scenario))
analysis_tabs(params,result,log)
