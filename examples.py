"""Print reproducible snapshots, or regenerate the example CSV with --write."""
import argparse
import csv
import io
from dataclasses import asdict, replace
from pathlib import Path

from cases import CASES
from engine import simulate


def snapshots():
    cases = CASES.copy()
    scarce = cases["Reduced E101 performance"]
    cases["Reduced E101 with 30x electricity weight"] = replace(scarce, electric_value=30)
    cases["Reduced E101 manual 50-50"] = replace(scarce, manual_power_pct=50)
    cases["Zero flow"] = replace(scarce, flow_kg_s=0)
    for name, p in cases.items():
        r = simulate(p)
        yield dict(
            simulated_case=name, **asdict(p), mode=r.mode,
            available_kwth=r.src.available, recoverable_kwth=r.src.recovery_limit,
            net_budget_kwth=r.src.budget, actual_e101_kwth=r.gross,
            power_branch_kwth=r.power_in, heating_branch_kwth=r.heat_in,
            electricity_kwe=r.power_out, heating_kwth=r.heat_out,
            surplus_kwth=r.unused, unmet_kwe=r.power_gap, unmet_kwth=r.heat_gap,
            exhaust_out_c=r.outlet_c, stack_kwth=r.stack, primary_loss_kwth=r.line_loss,
            district_loss_kwth=r.district_loss, rejection_kwth=r.rejected,
            residual_kw=abs(r.residual),
        )


def generate():
    rows = list(snapshots())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    return buf.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write example_results.csv")
    if parser.parse_args().write:
        Path(__file__).with_name("example_results.csv").write_text(
            generate(), encoding="utf-8", newline="\n"
        )
    else:
        print(generate(), end="")
