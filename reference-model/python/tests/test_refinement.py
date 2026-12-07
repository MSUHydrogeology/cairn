# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Measure space and time errors against the analytic transient at 0.1 day.

Guards:
- groundwater.solve
- cases/verification/refinement.json

Whole-file guard reasons:
cases/verification/refinement.json — both studies solve all of these cases.
"""

from math import exp, pi, sin

import pytest

from groundwater import solve


def _exact(x):
    return 1 - x - 2 / pi * sum(sin(n * pi * x) * exp(-0.1 * (n * pi)**2) / n
                                for n in range(1, 17))


@pytest.mark.parametrize(
    ("study", "expected", "ratio_limits"),
    [
        ("space", [0.0224828, 0.00530547, 0.00136912], (3.5, 4.6)),
        ("time", [0.0352781, 0.0178109, 0.00894935], (1.8, 2.2)),
    ],
    ids=["space-4-8-16", "time-4-8-16"],
)
def test_refinement(load_case, study, expected, ratio_limits):
    cases = load_case("verification/refinement.json")[study]
    errors = []
    for case in cases:
        result = solve(case)
        assert case["steps"] * case["dt_day"] == pytest.approx(0.1, abs=1e-12, rel=0)
        heads = result.heads[case["steps"]]
        errors.append(max(abs(head - _exact(x)) for x, head in zip(result.x_m, heads, strict=True)))
    assert [case["id"] for case in cases] == [f"{study}-{count}" for count in (4, 8, 16)]
    assert errors == pytest.approx(expected, rel=0.02, abs=0)
    for coarse, fine in zip(errors, errors[1:]):
        assert ratio_limits[0] <= coarse / fine <= ratio_limits[1]
    if study == "space":
        assert errors[-1] > 0.001
