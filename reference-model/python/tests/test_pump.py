# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Test well placement and both directions of mixed boundary flow.

Guards:
- groundwater.solve
- cases/verification/mixed-pump.json
- cases/verification/mirrored-pump.json

Whole-file guard reasons:
cases/verification/mixed-pump.json — this is the complete off-center pumping case.
cases/verification/mirrored-pump.json — this is the complete reflected case.
"""

from sys import float_info

import pytest

from groundwater import solve


def test_mixed_pump(load_case):
    case = load_case("verification/mixed-pump.json")
    result = solve(case)
    at_well = 2 + 0.25 * (4 - 1.25) / 2
    expected = [at_well + 0.5 * (1.25 - x) / 2 if x < 1.25 else 2 + 0.25 * (4 - x) / 2
                for x in result.x_m]
    rate_tol = 512 * float_info.epsilon * case["cells"]
    head_tol = rate_tol * max(expected)
    heads = result.heads[96]
    assert heads == pytest.approx(expected, abs=head_tol, rel=0)
    assert (heads[2] - heads[1]) / 0.5 == pytest.approx(-0.25, abs=4 * head_tol, rel=0)
    assert (heads[3] - heads[2]) / 0.5 == pytest.approx(-0.125, abs=4 * head_tol, rel=0)
    assert result.budget[95][:5] == pytest.approx((0.5, -0.25, 0, 0.25, 0), abs=rate_tol, rel=0)


def test_mirrored_pump(load_case):
    case = load_case("verification/mixed-pump.json")
    result = solve(case)
    mirror = solve(load_case("verification/mirrored-pump.json"))
    scale = 512 * float_info.epsilon * case["cells"]
    for step in (1, 96):
        heads = result.heads[step]
        left, right, *rates = result.budget[step - 1]
        assert mirror.heads[step] == pytest.approx(heads[::-1], abs=scale * max(heads), rel=0)
        assert mirror.budget[step - 1] == pytest.approx((right, left, *rates), abs=scale, rel=0)


def test_well_face(load_case):
    case = load_case("verification/mixed-pump.json")
    center = solve(case)
    case["well"]["x_m"] = 1
    face = solve(case)
    assert center.x_m == face.x_m
    assert center.heads.keys() == face.heads.keys()
    for step in center.heads:
        assert center.heads[step] == pytest.approx(face.heads[step], abs=1e-9, rel=0)
    for before, after in zip(center.budget, face.budget, strict=True):
        assert before == pytest.approx(after, abs=1e-8, rel=0)
