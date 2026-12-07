# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Score the six frozen held-out observations against the simplified model.

Guards:
- groundwater.solve
- cases/validation/two-zone.json
- cases/validation/observations.csv

Whole-file guard reasons:
cases/validation/two-zone.json — the score uses the solution for this complete fitted case.
cases/validation/observations.csv — this table supplies both holdout membership and observed heads.
"""

import csv
from math import sqrt

import pytest

from groundwater import solve


def test_validation(load_case, case_dir):
    case = load_case("validation/two-zone.json")
    result = solve(case)
    predictions = dict(zip(result.x_m, result.heads[case["steps"]], strict=True))
    with (case_dir / "validation/observations.csv").open(encoding="utf-8", newline="") as stream:
        errors = [predictions[float(row["x_m"])] - float(row["observed_head_m"])
                  for row in csv.DictReader(stream) if row["split"] == "holdout"]
    assert len(errors) == 6
    rmse = sqrt(sum(error**2 for error in errors) / len(errors))
    assert rmse <= 0.125
    assert rmse == pytest.approx(0.0524402658411, abs=1e-9, rel=0)
