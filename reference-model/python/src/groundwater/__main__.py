# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run a case or render its head profiles."""

import argparse
import csv
import json
from pathlib import Path

from . import solve
from ._plot import write_svg


def _write_csv(path, header, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def _run(case, result, destination):
    dt = case["dt_day"]
    destination.mkdir(parents=True, exist_ok=True)
    _write_csv(
        destination / "heads.csv", ("step", "time_day", "x_m", "head_m"),
        ((step, step * dt, x, head) for step, heads in zip(result.steps.tolist(), result.heads.tolist(), strict=True)
         for x, head in zip(result.x_m.tolist(), heads, strict=True)),
    )
    _write_csv(
        destination / "budget.csv",
        ("step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day",
         "well_out_m2_day", "storage_m2_day", "residual_m2_day"),
        ((step, step * dt, *rates) for step, rates in enumerate(result.budget.tolist(), start=1)),
    )


def main():
    """Run the run or plot command named on the command line.

    Promises:
    - The run command writes the SPEC.md CSV tables with every required row and
      binary64 round-trip precision.
    - The run command refuses a nonfinite final time before creating its output
      directory.
    - The plot command writes an SVG with positive-time head profiles and labeled
      exact overlays for the demo.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("run", "plot"))
    parser.add_argument("case", type=Path, help="input JSON file")
    parser.add_argument("destination", type=Path, help="CSV directory or SVG file")
    args = parser.parse_args()
    try:
        case = json.loads(args.case.read_text(encoding="utf-8"))
        result = solve(case)
        if args.command == "run":
            _run(case, result, args.destination)
        else:
            write_svg(case, result, args.destination)
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as error:
        parser.exit(1, f"groundwater: {error}\n")


if __name__ == "__main__":
    main()
