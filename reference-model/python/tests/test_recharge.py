# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Steady recharge correction and storage with closed ends.

Guards:
- groundwater.solve
- cases/verification/recharge.json

Whole-file guard reasons:
cases/verification/recharge.json — both recharge controls use this complete case.
"""

from sys import float_info

import pytest

from groundwater import solve


def test_recharge(load_case):
    case = load_case("verification/recharge.json")
    result = solve(case)
    continuum = [2 + 0.25 * x * (4 - x) / 4 for x in result.x_m]
    correction = 0.00390625
    reference = [head + correction for head in continuum]
    rate_tol = 512 * float_info.epsilon * case["cells"]
    head_tol = rate_tol * max(reference)
    heads = result.heads[96]
    assert heads == pytest.approx(reference, abs=head_tol, rel=0)
    offsets = [head - exact for head, exact in zip(heads, continuum, strict=True)]
    assert offsets == pytest.approx([correction] * 8, abs=head_tol, rel=0)
    assert result.budget[-1][:2] == pytest.approx((-.5, -.5), abs=rate_tol, rel=0)


def test_closed_recharge(load_case):
    case = load_case("verification/recharge.json")
    case["left"] = case["right"] = {"kind": "inflow", "value": 0}
    case["output_steps"] = list(range(case["steps"] + 1))
    result = solve(case)
    rate_tol = 512 * float_info.epsilon * case["cells"]
    for step, heads in result.heads.items():
        expected_head = 2 + 0.25 * step / 0.125
        assert heads == pytest.approx([expected_head] * 8, abs=rate_tol * expected_head, rel=0)
    for rates in result.budget:
        assert rates[:5] == pytest.approx((0, 0, 1, 0, 1), abs=rate_tol, rel=0)
