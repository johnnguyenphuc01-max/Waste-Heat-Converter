"""Local presentation components and Plotly figures."""
from base64 import b64encode

import plotly.graph_objects as go
from diagram import diagram, GAS, HOT, COLD, FLUID, POWER, GREEN, DIM
from engine import EPS

def drawing(svg, alt="", kind="wh-icon"):
    """Use an isolated SVG image, since the page sanitizer removes inline SVG."""
    if "xmlns=" not in svg:
        svg=svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{kind}" alt="{alt}" src="data:image/svg+xml;base64,{data}">'


BRAND = """<div class="wh wh-brand">""" + drawing("""<svg width="39" height="42" viewBox="0 0 42 42">
<rect x="1" y="1" width="40" height="40" rx="10" fill="#173539" stroke="#285950"/>
<path d="M10 26L21 32L32 26M10 20L21 26L32 20" stroke="#48ddbf" stroke-width="2.3" stroke-linejoin="round" fill="none"/>
<path d="M10 14L21 8L32 14L21 20Z" stroke="#e1fbf5" stroke-width="2" stroke-linejoin="round" fill="none"/>
</svg>""",kind="wh-emblem") + """<div><b>Operator controls</b><div class="wh-over">CP201 &nbsp; / &nbsp; Simulation</div></div></div>"""

ICONS = [
    "M4 18C-2 11 10 11 4 4M12 20C5 13 19 10 12 2M20 18C14 11 26 11 20 4",
    "M3 6H20M15 2L20 6L15 10M21 18H4M9 14L4 18L9 22",
    "M2 11L12 3L22 11M5 9V21H19V9M9 14V18M12 14V18M15 14V18",
    "M14 2L4 14H11L10 22L20 10H13Z",
]


def stat(name, n, unit, detail, ratio, color, i):
    icon = drawing(f'<svg viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[i]}"/></svg>')
    return f"""<div class="wh-box wh-stat" style="--tone:{color}">
    <div class="wh-stat-label">{name}{icon}</div>
    <div class="wh-num">{n:,.{2 if i==3 else 1}f} <span>{unit}</span></div>
    <div class="wh-sub">{detail}</div>
    <div class="wh-meter"><b style="width:{100*min(1,max(ratio,0)):.3f}%"></b></div></div>"""


def ratio(n,d):
    return n/d if d else 0


def demand(n,d):
    if d == 0:
        return "No demand"
    share = ratio(n,d)
    pct = "&lt;100%" if 0.995 <= share < 1-1e-8 else f"{share:.0%}"
    return f"{pct} of {d:,} requested"


def decision(p,r):
    if r.dispatched < EPS:
        return "Both valves are shut. No branch can use the current supply under these settings."
    if p.manual_power_pct is not None:
        return (f"Power receives up to {p.manual_power_pct}% of the heat budget. "
                "Demand, capacity and temperature limits still apply.")
    if not r.src.power_ready and p.factory_demand_e:
        return "The water is too cool for the evaporator. Available heat goes to the hall."
    if not r.src.heat_ready and p.hall_demand_th:
        return "The heating loop cannot reach its target. The controller checks the power branch independently."
    if r.heat_gap + r.power_gap < EPS:
        return "All requested output is covered. E101 draws only the heat needed and leaves any surplus in the exhaust."
    first = "electricity" if p.electric_value*r.src.power_eff > r.src.heat_eff+1e-10 else "heating"
    if r.src.heat_bound>0 and r.src.power_bound>0 and r.src.budget+EPS < r.src.heat_bound+r.src.power_bound:
        return f"Supply is limited. The selected value per useful kWh gives {first} priority."
    return "The controller has reached a branch limit. Additional heat cannot satisfy the remaining load."


def overview(p,r,policy,case):
    s=r.src
    tags=[(GAS,"Exhaust"),(HOT,"Hot water"),(COLD,"Return"),(FLUID,"Working fluid"),(POWER,"Electricity")]
    legend="".join(f'<span><i style="color:{c}"></i>{n}</span>' for c,n in tags)
    loads=[("Power branch",r.power_in,FLUID),("Heating branch",r.heat_in,HOT),("Unallocated",r.unused,"#708ba2")]
    bar="".join(f'<i style="width:{ratio(v,s.budget):.3%};background:{c}"></i>' for _,v,c in loads if v>EPS)
    quantities="".join(f'<div class="wh-line"><span><i style="color:{c}"></i>{n}</span><b>{v:,.2f} kWth</b></div>' for n,v,c in loads)
    temps = [("Exhaust in",p.inlet_c),("Exhaust out",r.outlet_c),("TT-201 · Supply",s.header_c if r.gross else None),
             ("TT-204 · Return",s.return_c if r.gross else None)]
    thermal="".join(f'<div>{n}<b>'+ (f"{x:.1f} °C" if x is not None else "Idle") +'</b></div>' for n,x in temps)
    warnings="".join(f'<div class="wh-note wh-warn"><b>△</b><span>{text}</span></div>' for text in r.warnings)
    if not warnings:
        warnings='<div class="wh-note"><b>✓</b> No operating warnings</div>'
    if p.manual_power_pct is None and s.power_eff and s.heat_ready and s.power_ready:
        threshold = s.heat_eff/s.power_eff
        hint = f"Above {threshold:.1f}×, power takes priority when heat is scarce." if threshold < 40 else "Heating takes priority across the selected weight range."
        warnings+=f'<div class="wh-note"><span>{hint}</span></div>'
    return f"""<div class="wh">
    <div class="wh-head"><div><div class="wh-over"><i></i>Leapshot 2026 &nbsp; / &nbsp; Waste Heat Converter</div>
    <div class="wh-h1">Waste heat dispatch</div></div>
    <div class="wh-state"><span>{case}</span><span class="wh-chip"><i></i> SIMULATED DATA</span></div></div>
    <div class="wh-grid">
      {stat("Available heat",s.available,"kWth",f"{s.recovery_limit:,.1f} kWth recoverable",ratio(s.recovery_limit,s.available),GAS,0)}
      {stat("Heat recovered",r.gross,"kWth",f"{ratio(r.gross,s.available):.1%} of available heat",ratio(r.gross,s.available),GREEN,1)}
      {stat("Community heating",r.heat_out,"kWth",demand(r.heat_out,p.hall_demand_th),ratio(r.heat_out,p.hall_demand_th),HOT,2)}
      {stat("Factory power",r.power_out,"kWe",demand(r.power_out,p.factory_demand_e),ratio(r.power_out,p.factory_demand_e),POWER,3)}
    </div>
    <div class="wh-box wh-drawing">
      <div class="wh-title">System flow<div class="wh-legend">{legend}</div></div>
      <div class="wh-scroll">{drawing(diagram(p,r), "Simulated flow from furnace to power and community heating. " + r.mode, "wh-map")}</div>
      <div class="wh-thermal">{thermal}</div>
    </div>
    <div class="wh-cols">
      <div class="wh-box">
        <div class="wh-title">Thermal allocation<span class="wh-status">{s.budget:,.2f} kWth budget</span></div>
        <div class="wh-lines">{bar}</div>{quantities}
      </div>
      <div class="wh-box">
        <div class="wh-title">{policy} control<span class="wh-status">{("Mode " if r.mode!="Idle" else "")+r.mode}</span></div>
        <div class="wh-detail">{decision(p,r)}</div>{warnings}
      </div>
    </div></div>"""


def ledger(p,r):
    amounts=[("Gas above the outlet floor",r.src.available),
             ("Left in the exhaust",r.stack),("E101 extraction",r.gross),
             ("Primary loss",r.line_loss),("Thermal input to branches",r.dispatched),
             ("District loss",r.district_loss),("Power cycle rejection",r.rejected),
             ("Community heating",r.heat_out),("Factory electricity",r.power_out)]
    rows="".join(f'<div class="wh-line"><span>{name}</span><b>{q:,.2f} {"kWe" if i==8 else "kWth"}</b></div>'
                 for i,(name,q) in enumerate(amounts))
    return f"""<div class="wh wh-box"><div class="wh-title">Power balance<span class="wh-status">Δ {abs(r.residual):.3f} kW</span></div>
    {rows}<div class="wh-foot">Net electrical efficiency {p.electric_pct}% · District delivery {100-p.district_loss_pct}%</div></div>"""


def sankey(r):
    labels=["Exhaust","E101","Stack","Main loss","E201","E202","Rejected","Power","Loss","Hall"]
    colors=[GAS,GREEN,DIM,DIM,FLUID,HOT,DIM,POWER,DIM,HOT]
    links=[(0,1,r.gross),(0,2,r.stack),(1,3,r.line_loss),(1,4,r.power_in),
           (1,5,r.heat_in),(4,6,r.rejected),(4,7,r.power_out),(5,8,r.district_loss),(5,9,r.heat_out)]
    valid=[(a,b,n) for a,b,n in links if n>EPS]
    def tint(color):
        rgb=",".join(str(int(color[i:i+2],16)) for i in [1,3,5])
        return f"rgba({rgb},0.36)"
    data = go.Sankey(valueformat=",.2f",valuesuffix=" kW",node=dict(label=labels,pad=22,thickness=12,
                   line=dict(width=0),color=colors,align="left"),link=dict(source=[a for a,_,_ in valid],
                   target=[b for _,b,_ in valid],value=[n for _,_,n in valid],
                   color=[tint(colors[b]) for _,b,_ in valid]))
    fig=go.Figure(data)
    fig.update_layout(height=330,margin=dict(t=12,b=15,l=12,r=12),
                      font=dict(family="Segoe UI",color="#e0ecf6",size=13),
                      paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)")
    return fig
