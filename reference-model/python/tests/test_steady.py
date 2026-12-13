# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Steady series resistance, recharge, pumping and closed-end storage.

Guards:
- groundwater.solve
- groundwater._boundary
- groundwater._integer
- groundwater._number
- groundwater._within_balance
- tests/support.py::balance
- tests/support.py::closeto
- tests/support.py::steady_limit
- cases/verification/series.json
- cases/verification/recharge.json
- cases/verification/mixed-pump.json
- cases/verification/mirrored-pump.json

Whole-file guard reasons:
cases/verification/series.json — document
cases/verification/recharge.json — document
cases/verification/mixed-pump.json — document
cases/verification/mirrored-pump.json — document
"""

import copy

import pytest

from groundwater import solve
from support import balance, closeto, steady_limit


def _final(case, result):
    return result.heads[case["steps"]]


def test_series(load_case):
    case = load_case("verification/series.json")
    result = solve(case)
    heads = _final(case, result)
    assert result.x_m == tuple(0.25 + 0.5 * index for index in range(8))
    expected = [4 - min(x, 1) - max(x - 1, 0) / 3 for x in result.x_m]
    head_limit = steady_limit(case, expected)
    closeto(heads, expected, head_limit, "heads")
    width = case["length_m"] / case["cells"]
    slope = [(b - a) / width for a, b in zip(heads, heads[1:])]
    slope_limit = 2 * head_limit / width
    closeto(slope[0], -1, slope_limit)
    closeto(slope[2:], [-1 / 3] * 5, slope_limit)
    left, right = result.budget[-1][:2]
    closeto([left, right], [1, -1], steady_limit(case, [1, -1]))
    # The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
    assert abs(24 / 23 - left) > steady_limit(case, [1, -1])
    balance(case, result)


def test_equal_zones(load_case):
    case = load_case("verification/series.json")
    case["k_right_m_day"] = case["k_left_m_day"]
    result = solve(case)
    expected = [4 - x / 2 for x in result.x_m]
    closeto(_final(case, result), expected, steady_limit(case, expected))
    closeto(list(result.budget[-1][:2]), [0.5, -0.5], steady_limit(case, [0.5, -0.5]))
    balance(case, result)


def test_recharge(load_case):
    case = load_case("verification/recharge.json")
    result = solve(case)
    continuum = [2 + 0.25 * x * (4 - x) / (2 * 2) for x in result.x_m]
    offset = 0.00390625
    expected = [value + offset for value in continuum]
    limit = steady_limit(case, expected)
    heads = _final(case, result)
    closeto(heads, expected, limit)
    closeto([head - value for head, value in zip(heads, continuum)], [offset] * case["cells"], limit)
    closeto(list(result.budget[-1][:2]), [-0.5, -0.5], steady_limit(case, [-0.5, -0.5]))
    balance(case, result)


def test_mixed_pump_and_mirrored_pump(load_case):
    case = load_case("verification/mixed-pump.json")
    mirror = load_case("verification/mirrored-pump.json")
    result = solve(case)
    mirrored = solve(mirror)
    expected = [2 + 0.25 * (4 - x) / 2 + (0.5 - 0.25) * max(1.25 - x, 0) / 2 for x in result.x_m]
    limit = steady_limit(case, expected)
    heads = _final(case, result)
    closeto(heads, expected, limit)
    width = case["length_m"] / case["cells"]
    slope = [(b - a) / width for a, b in zip(heads, heads[1:])]
    closeto(slope[:2], [-0.25, -0.25], 4 * limit)
    closeto(slope[2:], [-0.125] * 5, 4 * limit)
    closeto(list(result.budget[-1][:5]), [0.5, -0.25, 0, 0.25, 0], steady_limit(case, [0.5, -0.25]))
    for step in (1, 96):
        normal = result.heads[step]
        closeto(mirrored.heads[step], normal[::-1], steady_limit(case, normal))
        left, right, *rest = result.budget[step - 1]
        closeto(list(mirrored.budget[step - 1]), [right, left, *rest], steady_limit(case, list(result.budget[step - 1])))
    balance(case, result)
    balance(mirror, mirrored)


def test_well_face(load_case):
    case = load_case("verification/mixed-pump.json")
    result = solve(case)
    moved = copy.deepcopy(case)
    moved["well"]["x_m"] = 1
    face = solve(moved)
    assert list(face.heads) == list(result.heads)
    closeto(list(face.x_m), list(result.x_m), 1e-12)
    for step, heads in result.heads.items():
        closeto(face.heads[step], heads, 1e-9)
    for row, expected in zip(face.budget, result.budget, strict=True):
        closeto(list(row), list(expected), 1e-8)
    balance(moved, face)

    # Decimal faces can fall on opposite sides of their intended face in binary64.
    for length, face_x, center_x, left_x in ((1, 0.3, 0.35, 0.299), (0.2, 0.06, 0.07, 0.059)):
        variant = copy.deepcopy(case)
        variant.update(cells=10, length_m=length, interface_m=length / 2)
        variant["well"]["x_m"] = face_x
        on_face = solve(variant)
        balance(variant, on_face)
        variant["well"]["x_m"] = center_x
        in_cell = solve(variant)
        for step, heads in on_face.heads.items():
            closeto(in_cell.heads[step], heads, 1e-9)
        for row, expected in zip(in_cell.budget, on_face.budget, strict=True):
            closeto(list(row), list(expected), 1e-8)
        variant["well"]["x_m"] = left_x
        left = solve(variant)
        a, b = on_face.heads[variant["steps"]], left.heads[variant["steps"]]
        assert max(abs(x - y) for x, y in zip(a, b)) > 1e-9, "the left-cell well differs"


def test_closed_recharge(load_case):
    case = load_case("verification/recharge.json")
    case["left"] = {"kind": "inflow", "value": 0}
    case["right"] = {"kind": "inflow", "value": 0}
    case["output_steps"] = list(range(case["steps"] + 1))
    result = solve(case)
    for step, heads in result.heads.items():
        expected = 2 + (0.25 / 0.125) * step * case["dt_day"]
        closeto(heads, [expected] * case["cells"], steady_limit(case, expected), f"step {step}")
    for row in result.budget:
        closeto(list(row[:5]), [0, 0, 1, 0, 1], steady_limit(case, 1))
    balance(case, result)

    # At this datum the representable storage increments cannot match the source.
    huge = copy.deepcopy(case)
    huge.update(initial_head_m=2.0**55, storativity=1, output_steps=[0, huge["steps"]])
    with pytest.raises(ArithmeticError):
        solve(huge)
