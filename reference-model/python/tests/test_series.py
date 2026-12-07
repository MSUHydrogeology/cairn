# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Steady series resistance and its equal-conductivity limit.

Guards:
- groundwater.solve
- cases/verification/series.json

Whole-file guard reasons:
cases/verification/series.json — the test loads this complete case for both controls.
"""

from sys import float_info

import pytest

from groundwater import solve


@pytest.mark.parametrize("equal_zones", [False, True], ids=["series", "equal-zones"])
def test_series(load_case, equal_zones):
    case = load_case("verification/series.json")
    if equal_zones:
        case["k_right_m_day"] = case["k_left_m_day"]
    result = solve(case)
    heads = result.heads[96]
    width = 0.5
    if equal_zones:
        reference = [4 - x / 2 for x in result.x_m]
        left_slope, right_slope, flux = -0.5, -0.5, 0.5
    else:
        reference = [4 - x if x <= 1 else 3 - (x - 1) / 3 for x in result.x_m]
        left_slope, right_slope, flux = -1, -1 / 3, 1
    assert result.x_m == tuple(0.25 + 0.5 * index for index in range(8))
    rate_tol = 512 * float_info.epsilon * case["cells"]
    head_tol = rate_tol * max(1, *map(abs, reference))
    assert heads == pytest.approx(reference, abs=head_tol, rel=0)
    slopes = [(right - left) / width for left, right in zip(heads, heads[1:])]
    assert slopes[0] == pytest.approx(left_slope, abs=2 * head_tol / width, rel=0)
    assert slopes[2:] == pytest.approx([right_slope] * 5, abs=2 * head_tol / width, rel=0)
    assert result.budget[-1][:2] == pytest.approx((flux, -flux), abs=rate_tol, rel=0)
    if not equal_zones:
        assert abs(24 / 23 - flux) > rate_tol
