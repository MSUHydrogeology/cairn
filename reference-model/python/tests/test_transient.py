# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Measure space and time errors against the analytic transient at 0.1 day.

Guards:
- groundwater.solve
- groundwater._boundary
- groundwater._integer
- groundwater._number
- groundwater._within_balance
- tests/support.py::balance
- tests/support.py::closeto
- cases/verification/refinement.json

Whole-file guard reasons:
cases/verification/refinement.json — document
"""

from math import exp, fsum, pi, sin

from groundwater import solve
from support import balance, closeto


def _exact(x):
    return 1 - x - fsum(2 * sin(k * pi * x) * exp(-((k * pi) ** 2) * 0.1) / (k * pi) for k in range(1, 17))


def _errors(trials):
    found = []
    for case in trials:
        result = solve(case)
        closeto(case["steps"] * case["dt_day"], 0.1, 1e-12)
        heads = result.heads[case["steps"]]
        assert len(heads) == case["cells"]
        balance(case, result)
        found.append(max(abs(head - _exact(x)) for head, x in zip(heads, result.x_m, strict=True)))
    return found


def _study(load_case, name, expected, limits):
    cases = load_case("verification/refinement.json")[name]
    assert [case["id"] for case in cases] == [f"{name}-{count}" for count in (4, 8, 16)]
    found = _errors(cases)
    for index, value in enumerate(found):
        closeto(value, expected[index], 0.02 * expected[index], f"{name} error {index}")
    for index in range(2):
        ratio = found[index] / found[index + 1]
        assert limits[0] <= ratio <= limits[1], f"{name} ratio {ratio}"
    return found


def test_space_4_8_16(load_case):
    found = _study(load_case, "space", [0.0224828, 0.00530547, 0.00136912], (3.5, 4.6))
    assert found[-1] > 0.001


def test_time_4_8_16(load_case):
    _study(load_case, "time", [0.0352781, 0.0178109, 0.00894935], (1.8, 2.2))
