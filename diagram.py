"""Inline, state-dependent process drawing. All geometry and animation are local."""
from engine import EPS

GAS, HOT, COLD = "#ffad52", "#ff7954", "#4eafff"
FLUID, POWER, GREEN, DIM = "#b597ff", "#fbd366", "#47dbbe", "#7991a6"


def label(x, y, text, color="#cfdeed", size=13, bold=550, anchor="middle"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" '
            f'font-family="Segoe UI, sans-serif" font-weight="{bold}" font-size="{size}">{text}</text>')


def pipe(path, color, rate, width=7):
    ink = color if rate > EPS else "#415469"
    motion = ""
    if rate > EPS:
        period = 1.7 - min(1, rate) * 1.1
        motion = (f'<path class="wh-travel" d="{path}" stroke="#fff" opacity=".88" '
                  f'style="animation-duration:{period:.2f}s" stroke-width="{max(1.8,width*.38)}" '
                  'stroke-dasharray="10 30"/>')
    return (f'<g fill="none" stroke-linejoin="round" stroke-linecap="round">'
            f'<path d="{path}" stroke="#0a1420" stroke-width="{width+5}"/>'
            f'<path d="{path}" stroke="{ink}" stroke-width="{width}"/>{motion}</g>')


def valve(x, y, name, kw):
    on = kw > EPS
    color = GREEN if on else DIM
    return f"""<g transform="translate({x},{y})">
      <path d="M0 0V-18" stroke="#8ca8ba" stroke-width="3"/>
      <rect x="-13" y="-24" width="26" height="12" rx="3" fill="#263f4e" stroke="#6d889c"/>
      <path d="M-8 -18H8" stroke="{color}" stroke-width="4"/>
      <path d="M-15 -9L15 9V-9L-15 9Z" fill="#193143" stroke="{color}" stroke-width="2"/>
      {label(0,-32,name+" · "+("OPEN" if on else "SHUT"),color,12,650)}
      {label(0,24,f"{kw:,.1f} kWth","#e2ebf5",14,650)}
    </g>"""


def plates(x,y,name):
    fins = "".join(f'<rect x="{i}" y="3" width="4" height="72" rx="1" fill="url(#whV)"/>' for i in range(7,55,6))
    return f"""<g transform="translate({x},{y})">
    <rect x="-4" y="78" width="69" height="5" rx="1" fill="#385368"/>
    <rect width="61" height="78" rx="4" fill="#172936" stroke="#7895ac"/>
    {fins}<path d="M-3 10H64M-3 68H64" stroke="#a4bdce" stroke-width="3"/>
    <rect x="2" y="27" width="57" height="24" fill="#132432" stroke="#688499" rx="2"/>
    {label(30,44,name,"#dceaf5",13,700)}</g>"""


def diagram(p, r):
    """Animation rate indicates activity, never fluid velocity or mass flow."""
    budget = max(r.src.budget, EPS)
    h, g = r.heat_in/budget, r.power_in/budget
    gas = p.flow_kg_s / 5
    fire = GAS if gas > EPS and p.inlet_c > p.floor_c else DIM
    c = FLUID if r.power_in > EPS else DIM
    shell = "".join(
        pipe(f"M227 {y}H391", f"url(#whWater)" if h+g else DIM, h+g, 5)
        for y in (156,168,180,192))
    baffles = "".join(f'<path d="M{x} {144 if i%2 else 164} v40" stroke="#a1b6c7" stroke-width="3"/>'
                      for i,x in enumerate([247,278,309,340,371]))
    motor = "".join(f'<path d="M905 {y}h63" stroke="#0b5463" stroke-width="3"/>'
                    for y in range(55,102,6))
    coil = "".join(f'<path d="M{x} 100v16" stroke="#678997" stroke-width="2"/>' for x in range(725,777,5))
    windows = "".join(f'<rect x="{x}" y="81" width="9" height="14" fill="{POWER if g else DIM}"/>'
                       for x in range(1082,1143,16))
    return f"""<svg class="wh-map" viewBox="0 0 1190 325" xmlns="http://www.w3.org/2000/svg"
        role="img" aria-label="Simulated furnace, isolated heat exchanger, two control valves, generator and hall. {r.mode}.">
    <style>
      @keyframes wh-flow {{ from {{stroke-dashoffset:40}} to {{stroke-dashoffset:0}} }}
      .wh-travel {{animation:wh-flow 1s linear infinite}}
      @media(prefers-reduced-motion:reduce) {{.wh-travel{{animation:none}}}}
      @media(max-width:950px) {{text{{font-size:15px}}}}
    </style>
    <defs>
      <linearGradient id="whV">
        <stop stop-color="#435f74"/><stop offset=".22" stop-color="#adc5d4"/>
        <stop offset=".45" stop-color="#819bb0"/><stop offset=".86" stop-color="#49657b"/>
        <stop offset="1" stop-color="#233f53"/>
      </linearGradient>
      <linearGradient id="whH" x2="0%" y2="100%">
        <stop stop-color="#b5c9d5"/><stop offset=".15" stop-color="#6e8fa8"/>
        <stop offset=".49" stop-color="#456176"/><stop offset="1" stop-color="#233749"/>
      </linearGradient>
      <linearGradient id="whWater" gradientUnits="userSpaceOnUse" x1="227" x2="391" y1="0" y2="0">
        <stop stop-color="{COLD}"/><stop offset="1" stop-color="{HOT}"/>
      </linearGradient>
      <linearGradient id="whTank" x2="0%" y2="100%">
        <stop stop-color="{HOT if h else DIM}"/><stop offset=".48" stop-color="#334455"/>
        <stop offset="1" stop-color="{COLD if h else DIM}"/>
      </linearGradient>
      <radialGradient id="whFire">
        <stop stop-color="{fire}"/><stop offset=".55" stop-color="{'#b64c1d' if fire==GAS else '#384856'}"/>
        <stop offset="1" stop-color="#462d2a"/>
      </radialGradient>
    </defs>
    <g stroke="#274051" stroke-width="1" stroke-dasharray="3 6"><path d="M489 164H1165"/></g>
    {pipe("M629 104H505Q495 104 495 114V265",COLD,g,5)}
    {pipe("M624 265H495",COLD,h,5)+pipe("M495 265H204Q195 265 195 256V181Q195 175 202 175H226",COLD,h+g,5)}
    {pipe("M404 175H451",HOT,h+g)}
    {pipe("M451 175V73Q451 64 460 64H627",HOT,g)}
    {pipe("M451 175V215Q451 224 460 224H627",HOT,h)}
    <circle cx="451" cy="175" r="6" fill="{HOT if h+g else DIM}"/>
    {pipe("M92 129V82Q92 70 104 70H237Q249 70 249 82V145",GAS,gas,11)}
    {pipe("M369 143V83Q369 70 382 70H395", "#8ca3b8",gas,10)}
    <path d="M395 62L410 70 395 78Z" fill="#8ca3b8"/>
    {label(157,49,"Hot exhaust",GAS)}
    {label(363,49,"Stack","#9fb6ca")}
    <g stroke="#a4b9c7" stroke-width="3"><path d="M83 99h18M83 108h18M240 109h18M360 109h18"/></g>
    <g transform="translate(34,123)">
      <rect x="33" y="-9" width="50" height="12" rx="2" fill="#597589"/>
      <path d="M0 1H108L121 -7H14Z" fill="#a4b6c7"/>
      <path d="M108 1L121 -7V104L108 112Z" fill="#263e50"/>
      <rect width="108" height="112" rx="3" fill="url(#whH)"/>
      <rect x="11" y="11" width="86" height="89" rx="3" fill="#203545" stroke="#496274" stroke-width="3"/>
      <rect x="22" y="22" width="64" height="66" rx="2" fill="url(#whFire)" stroke="#101e2b" stroke-width="5"/>
      <path d="M35 73V43Q35 37 40 37T45 43V69Q45 75 51 75T57 69V43Q57 37 63 37T69 43V73"
            stroke="{fire}" stroke-width="3.5" fill="none"/>
      <path d="M8 31h9M8 76h9M90 56h10" stroke="#a1b5c3" stroke-width="7"/>
      <path d="M-5 113h121M8 121h15M88 121h15" stroke="#537188" stroke-width="6"/>
    </g>
    {label(91,292,"F101 · Furnace")}
    <g>
      <path d="M249 128v14M369 128v14" stroke="#6b889a" stroke-width="15"/>
      <path d="M247 204v16M375 204v16" stroke="#7795a9" stroke-width="10"/>
      <path d="M231 220h32M359 220h32" stroke="#597488" stroke-width="5"/>
      <rect x="212" y="136" width="195" height="77" rx="29" fill="url(#whH)"/>
      <rect x="228" y="145" width="163" height="59" rx="4" fill="#182735" stroke="#8ca7b9"/>
      {shell}{baffles}
      <path d="M226 138v72M392 138v72" stroke="#7895a8" stroke-width="6"/>
    </g>
    {label(309,119,"E101")}
    <circle cx="307" cy="265" r="14" fill="#1f394e" stroke="#8eacbc" stroke-width="3"/>
    <path d="M313 258L300 265L313 272Z" fill="{COLD if h+g else DIM}"/>
    {label(307,240,"Tube bundle","#95b1c6",12)}
    {label(307,293,"P201 · Return","#a4bbcf")}
    {valve(558,64,"CV-201",r.power_in)}
    {valve(558,224,"CV-202",r.heat_in)}
    {pipe("M676 64H712V55H811",FLUID,g,6)}
    {pipe("M848 99V108H676",FLUID,g,5)}
    {plates(621,43,"E201")}
    {plates(621,204,"E202")}
    {label(651,144,"Evaporator")}
    {label(651,305,"District HX")}
    <g>
      <rect x="723" y="98" width="56" height="20" rx="2" fill="#172737" stroke="#506c84"/>
      {coil}
      <circle cx="701" cy="108" r="9" fill="#263c54" stroke="{c}" stroke-width="3"/>
      <path d="M704 104L696 108L704 112Z" fill="{c}"/>
      <path d="M803 75H910" stroke="#a5bac9" stroke-width="11"/>
      <path d="M800 49L868 36V106L800 93Z" fill="url(#whH)" stroke="#8ca9bb" stroke-width="2"/>
      <path d="M806 56L862 46V95L806 86Z" fill="#192839"/>
      <path d="M805 71H865" stroke="#cfdae0" stroke-width="6"/>
      <path d="M815 56L820 86M831 54L836 89M848 51L853 92" stroke="{c}" stroke-width="7"/>
      <rect x="876" y="64" width="12" height="22" rx="3" fill="#d6af55"/>
      <rect x="892" y="44" width="91" height="62" rx="15" fill="#397887" stroke="#93b6bd" stroke-width="2"/>
      {motor}<rect x="917" y="34" width="41" height="13" rx="2" fill="#5c8492"/>
      <path d="M899 114H980M801 114H871" stroke="#475f73" stroke-width="6"/>
    </g>
    {label(747,144,"E302 · P301","#abc2d4",12)}
    {label(844,144,"T301 · Turbine")}
    {label(965,144,"G301 · Generator")}
    {pipe("M983 75H1066",POWER,g,5)}
    <path d="M1062 106V62H1070V31H1083V61L1106 48V61L1132 48V61L1158 48V106Z" fill="url(#whH)" stroke="#7d9ab0"/>
    {windows}
    <path d="M1055 110H1166" stroke="#567189" stroke-width="5"/>
    {label(1110,144,"Factory",POWER if g else DIM,14)}
    {pipe("M678 224H752",HOT,h)}
    {pipe("M795 215H912",HOT,h)}
    {pipe("M912 265H676",COLD,h,5)}
    <rect x="741" y="181" width="69" height="75" rx="28" fill="url(#whV)" stroke="#889faf"/>
    <rect x="754" y="189" width="42" height="59" rx="15" fill="url(#whTank)" stroke="#b3c5ce"/>
    <path d="M752 219H798" stroke="#cecfce" stroke-dasharray="4 3"/>
    <path d="M765 177H785" stroke="#688398" stroke-width="5"/>
    {label(774,305,"TK401 · Buffer")}
    <circle cx="866" cy="265" r="12" fill="#284459" stroke="#8eacbc" stroke-width="3"/>
    <path d="M871 259L860 265L871 271Z" fill="{COLD if h else DIM}"/>
    {pipe("M964 224H1077",HOT,h,6)}
    {pipe("M1082 265H964",COLD,h,5)}
    <circle cx="1010" cy="265" r="10" fill="#284459" stroke="#8eacbc" stroke-width="2"/>
    <path d="M1014 260L1005 265L1014 270Z" fill="{COLD if h else DIM}"/>
    {plates(906,204,"E401")}
    {label(937,305,"Building HX")}
    <path d="M1064 282V213L1108 180L1152 213V282Z" fill="url(#whH)" stroke="#7f9aae"/>
    <path d="M1052 220L1108 178L1163 220" fill="none" stroke="#a3baca" stroke-width="6"/>
    <rect x="1076" y="225" width="64" height="44" rx="3" fill="#142938"/>
    <path d="M1084 232H1132V247H1084V261H1132" fill="none" stroke="url(#whTank)" stroke-width="5"/>
    <path d="M1057 282h101" stroke="#7e97aa" stroke-width="5"/>
    {label(1108,305,"Community hall",HOT if h else DIM,14)}
    </svg>"""
