# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Score the six frozen held-out observations against the simplified model.

Guards:
- groundwater.solve
- groundwater._boundary
- groundwater._integer
- groundwater._number
- groundwater._within_balance
- tests/support.py::balance
- tests/support.py::closeto
- cases/validation/two-zone.json
- cases/validation/observations.csv

Whole-file guard reasons:
cases/validation/two-zone.json — document
cases/validation/observations.csv — document
"""

import csv
from math import sqrt

from groundwater import solve
from support import balance, closeto


def test_validation(load_case, case_dir):
    case = load_case("validation/two-zone.json")
    result = solve(case)
    heads = result.head(case["steps"])
    centers = result.x_m.tolist()
    with (case_dir / "validation/observations.csv").open(encoding="utf-8", newline="") as stream:
        holdout = [row for row in csv.DictReader(stream) if row["split"] == "holdout"]
    assert len(holdout) == 6
    errors = []
    for row in holdout:
        assert float(row["x_m"]) in centers, f"no cell center at {row['x_m']}"
        errors.append(heads[centers.index(float(row["x_m"]))] - float(row["observed_head_m"]))
    rmse = sqrt(sum(error**2 for error in errors) / len(errors))
    assert rmse <= 0.125
    closeto(rmse, 0.0524402658411, 1e-9)
    balance(case, result)
