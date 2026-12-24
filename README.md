# Waste Heat Converter

**Leapshot Challenge 2026 · Industrial Waste Heat Converter**

[Open the interactive simulator](https://waste-heat-converter.streamlit.app/) in your browser. No installation or sign-in is required.

CP201 selects how much of a limited heat supply goes to the community hall and how much goes to the factory power cycle. Change the exhaust conditions or demand, then watch the valve states, power balance and unmet loads update together.

This is an interactive, steady-state engineering concept. All readings and operating limits are simulated. The software has no sensor connection or equipment control interface.

## Streamlit Community Cloud

This repository is the complete application. The entry point is `app.py` on `main`. Use Python 3.13 in **Advanced settings**. Community Cloud supplies the address and port. There are no secrets, external APIs, database connections or Blender dependencies.

Each session starts in **Normal operation**. Choose **Low waste heat** to see the power branch close as the primary return temperature falls below its simulated limit. Switch back to **Normal operation** to restore the initial conditions.

See [Deployment and access checks](DEPLOYMENT.md) for the publishing steps and [Model and control method](METHODOLOGY.md) for the equations, assumed limits and worked example.

## Run locally

Run all commands from the repository root with Python 3.13. The only direct dependencies are Streamlit, Plotly, NumPy and SciPy. The first installation needs access to PyPI.

### Windows PowerShell

From the extracted project folder that contains `app.py`, run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

### macOS and Linux

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [the dashboard](http://127.0.0.1:8501) in a browser on the same computer. The local commands above restrict the server to loopback. Keep the terminal running. Press Ctrl+C in that terminal to stop it. To restart, repeat only the last command. If the port is occupied, choose another port and change the local URL accordingly.

## Record a short demonstration

| Time | Action | What to point out |
| --- | --- | --- |
| 0–10 s | Start at **Normal operation** | The hall receives 470 kWth. A separate 400 kWth branch produces 20 kWe. Both valves are open. |
| 10–20 s | Select **Reduced E101 performance** | The 38% recovery factor reduces the budget. At 1× priority, direct heating wins and the power valve closes. |
| 20–30 s | Raise **Electricity priority** to 30× | Automatic control restores 20 kWe, leaving about 61.6 kWth for the hall. The display reports the trade-off. |
| 30–40 s | Choose **Manual** and set a 50% power share | Each branch receives 232.74 kWth but the two useful outputs differ. |
| 40–50 s | Select **Low waste heat** | Even a demand for power cannot override the temperature lockout. |
| 50–60 s | Open **Simulation history** | Compare the steps, switch between the three graphs and export the CSV. |

Scenario selection and **Reset scenario** restore the preset and automatic mode. Use **High waste heat** to show a surplus or **Heating demand spike** to show the district limit. Scroll down in the sidebar to edit losses, supply temperature, conversion assumptions and thermal input limits.

## Read the display

- **Available heat** is the gas enthalpy rate above the selected exhaust floor. The first bar shows the fraction E101 could recover.
- **Heat recovered** is the actual gross E101 extraction, which can be below that ceiling. The second bar shows extraction as a fraction of available heat.
- **Community heating** and **Factory power** report useful outputs and fractions of demand covered. kWth is thermal power and kWe is electrical power.
- **Thermal allocation** divides the net potential into heat sent to each branch and unused potential. Unused heat stays in the exhaust. It is already included in the stack term.
- **Energy balance** accounts for actual flows. Hover over the diagram for values. Open the operating-period calculator to convert constant kW to kWh.
- **Simulation history** retains up to 200 distinct consecutive settings in the current browser session. A step is a change of inputs, with no implied elapsed time. Export before reloading if the history matters. **Clear history** starts again at the current point.

## Simulation examples

These values come from the code and assumed inputs. They are not industrial measurements. Figures are rounded here. The [CSV](example_results.csv) includes full settings, additional manual and priority cases and the balance residual.

| Preset | Available kWth | Net budget kWth | Hall kWth | Factory kWe | Unused kWth |
| --- | ---: | ---: | ---: | ---: | ---: |
| Normal operation | 1,276.00 | 918.72 | 470.00 | 20.00 | 18.72 |
| Low waste heat | 134.75 | 55.44 | 52.11 | 0.00 | 0.00 |
| High waste heat | 2,838.00 | 1,344.00 | 470.00 | 20.00 | 444.00 |
| Heating demand spike | 1,276.00 | 918.72 | 799.00 | 3.44 | 0.00 |
| Reduced E101 performance | 1,276.00 | 465.48 | 437.56 | 0.00 | 0.00 |

## Reproduce the checks

In the same directory use the virtual environment's Python. On macOS or Linux substitute `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe examples.py
```

Use `examples.py --write` to regenerate the checked-in fixture after intentional model changes. Tests cover the worked balance, physical constraints, temperature boundaries, zero input and zero load, priority reversal, manual limits, interval energy, 250 seeded operating points, scenario callbacks, history, the SVG, CSV reproduction, pinned versions, portable assets and session isolation. A Streamlit context warning can appear when running headless tests. Check the final unittest status.

## Source guide

| File | Purpose |
| --- | --- |
| [engine.py](engine.py) | Heat availability, compatibility, SciPy dispatch, warnings and power balance |
| [cases.py](cases.py) | Five editable simulation presets |
| [app.py](app.py) | Streamlit controls, session state, history charts and CSV export |
| [diagram.py](diagram.py), [display.py](display.py), [style.css](style.css) | Animated process diagram, KPIs and Plotly energy balance |
| [METHODOLOGY.md](METHODOLOGY.md) | System mapping, equations, worked example, sources and limits |
| [examples.py](examples.py), [tests](tests/) | Reproducible results and regression tests |

The project runs independently of the Blender files. It includes no video, render cache or CAD assets. Keep the hidden `.streamlit/config.toml` file with the project when copying it.

## AI usage disclosure

OpenAI Codex assisted with preparing the cloud release, interpreting the supplied V5 design and animation notes, drafting the model and assumptions, writing the Python code and original diagram, running checks and preparing documentation. The optimization uses an explicit linear program. No trained model, online AI service or API key is involved at runtime. The tests check the implementation against the stated assumptions. Physical performance still requires independent engineering and experimental validation.
