# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""closeto, steady_limit and balance give the tolerance checks the test files share."""

from math import fsum
from sys import float_info


def closeto(actual, expected, tolerance, message=""):
    """Assert two numbers, or two same-length lists of numbers, differ by at most ``tolerance``.

    Promises:
    - closeto asserts two numbers, or two same-length lists of numbers, differ by at most a tolerance.
    """
    if isinstance(expected, (list, tuple)):
        assert len(actual) == len(expected), f"{message} length"
        for index, (a, e) in enumerate(zip(actual, expected)):
            closeto(a, e, tolerance, f"{message}[{index}]")
        return
    assert abs(actual - expected) <= tolerance, f"{message} {actual} differs from {expected} by more than {tolerance}"


def steady_limit(case, expected):
    """The steady limit of SPEC.md for ``expected`` (a number or a list).

    Promises:
    - steady_limit is the SPEC.md limit: 512 eps N times the larger of one and the largest reference magnitude.
    """
    values = expected if isinstance(expected, (list, tuple)) else [expected]
    return 512 * float_info.epsilon * case["cells"] * max(1.0, *(abs(value) for value in values))


def balance(case, result):
    """Check each step's residual and the end-to-end storage balance of a solved case.

    Promises:
    - balance checks each step's residual and the end-to-end storage balance of a solved case.
    """
    for step, (left, right, recharge, well, storage, residual) in enumerate(result.budget, start=1):
        net = left + right + recharge - well
        scale = max(1.0, abs(left) + abs(right) + abs(recharge) + abs(well) + abs(storage))
        closeto(residual, net - storage, 1e-12, f"residual of step {step}")
        assert abs(residual) / scale <= 1e-9, f"step {step} balance"
    initial, final = result.heads.get(0), result.heads.get(case["steps"])
    if initial and final:
        change = case["storativity"] * (case["length_m"] / case["cells"]) * fsum(f - i for f, i in zip(final, initial))
        entered = case["dt_day"] * fsum(left + right + recharge - well for left, right, recharge, well, *_ in result.budget)
        scale = case["dt_day"] * fsum(abs(rate) for row in result.budget for rate in row[:4])
        closeto(change, entered, 1e-9 * max(1.0, scale), "stored volume")
