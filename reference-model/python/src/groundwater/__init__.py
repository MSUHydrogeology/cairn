# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Cell-centered, one-dimensional confined groundwater flow."""

from dataclasses import dataclass
from math import floor, fsum, isfinite
from sys import float_info

import numpy as np
from scipy.linalg import cho_solve_banded, cholesky_banded


@dataclass
class _Result:
    x_m: tuple[float, ...]
    heads: dict[int, tuple[float, ...]]
    budget: list[tuple[float, ...]]


def _number(value, name, *, positive=False):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if positive and value <= 0:
        raise ValueError(f"{name} must be positive")
    return float(value)


def _integer(value, name, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{name} must be an integer of at least {minimum}")
    return value


def _boundary(case, side):
    boundary = case[side]
    kind = boundary["kind"]
    if kind not in ("head", "inflow"):
        raise ValueError(f"{side}.kind must be head or inflow")
    return kind, _number(boundary["value"], f"{side}.value")


def solve(case):
    """Use the SPEC.md fields and return centers, requested heads and budget rates.

    Promises:
    - Backward Euler conserves water with half-cell fixed-head faces, series
      resistance at interfaces, inward-signed end rates and one cell extraction.
    - Output heads include exactly the requested steps in order. Each budget
      tuple has left, right, recharge, well, storage and residual rates in order.
    - Assign a well on a cell face to the right-hand cell using the SPEC.md
      floating-point tie rule. The right end belongs to the final cell.
    - Reject invalid case fields, including overflow at the final time, and
      raise ArithmeticError on a failed balance.
    """
    if not isinstance(case, dict) or not isinstance(case.get("id"), str) or not case["id"]:
        raise ValueError("id must be a nonempty string")

    count = _integer(case["cells"], "cells", 2)
    steps = _integer(case["steps"], "steps", 1)
    requested = case["output_steps"]
    if (not isinstance(requested, list) or not requested
        or any(type(n) is not int or not 0 <= n <= steps for n in requested)
        or any(a >= b for a, b in zip(requested, requested[1:]))):
        raise ValueError("output_steps must be increasing integers from zero through steps")
    output = set(requested)

    length = _number(case["length_m"], "length_m", positive=True)
    width = length / count
    dt = _number(case["dt_day"], "dt_day", positive=True)
    if not isfinite(steps * dt):
        raise ValueError("final time (steps times dt_day) must be finite")
    storage_per_m = _number(case["storativity"], "storativity", positive=True) * width
    storage = storage_per_m / dt
    initial = _number(case["initial_head_m"], "initial_head_m")
    thickness = _number(case["thickness_m"], "thickness_m", positive=True)
    left_t, right_t = [
        thickness * _number(case[key], key, positive=True)
        for key in ("k_left_m_day", "k_right_m_day")
    ]
    interface = _number(case["interface_m"], "interface_m") / width
    split = round(interface)
    if not 0 < split < count or abs(interface - split) > 64 * float_info.epsilon * count:
        raise ValueError("interface_m must be on an interior cell face")

    recharge = _number(case["recharge_m_day"], "recharge_m_day")
    well = case["well"]
    location = _number(well["x_m"], "well.x_m")
    pumping = _number(well["extraction_m2_day"], "well.extraction_m2_day")
    if not 0 <= location <= length or pumping < 0:
        raise ValueError("well requires x_m within the domain and nonnegative extraction")
    coordinate = (location / length) * count
    nearest = round(coordinate)
    if 0 < nearest < count and abs(coordinate - nearest) <= 8 * float_info.epsilon * max(1, abs(coordinate)):
        coordinate = nearest
    pumped_cell = min(count - 1, floor(coordinate))

    transmissivity = np.repeat((left_t, right_t), (split, count - split))
    faces = 1 / (width / (2 * transmissivity[:-1]) + width / (2 * transmissivity[1:]))
    diagonal = np.full(count, storage)
    diagonal[1:] += faces
    diagonal[:-1] += faces
    source = np.full(count, recharge * width)
    source[pumped_cell] -= pumping
    boundaries = []
    for cell, side in ((0, "left"), (-1, "right")):
        kind, value = _boundary(case, side)
        conductance = float(2 * transmissivity[cell] / width) if kind == "head" else 0.0
        diagonal[cell] += conductance
        source[cell] += conductance * value if kind == "head" else value
        boundaries.append((cell, conductance, value))
    # The matrix is symmetric positive definite and tridiagonal: factor it once, reuse it at every step.
    factor = cholesky_banded(np.vstack((np.append(0.0, -faces), diagonal)))

    heads = {}
    budget = []
    head = np.full(count, initial)
    if 0 in output:
        heads[0] = tuple(head.tolist())
    for step in range(1, steps + 1):
        new = cho_solve_banded((factor, False), source + storage * head)
        left, right = [
            float(conductance * (value - new[cell])) if conductance else value
            for cell, conductance, value in boundaries
        ]
        storage_rate = storage * fsum(new - head)
        rates = (left, right, recharge * length, pumping, storage_rate)
        residual = fsum((left, right, rates[2], -pumping, -storage_rate))
        if not _within_balance(residual, fsum(map(abs, rates))):
            raise ArithmeticError(f"water balance failed at step {step}")
        budget.append((*rates, residual))
        head = new
        if step in output:
            heads[step] = tuple(head.tolist())

    volume = storage_per_m * fsum(head - initial)
    input_volume = dt * fsum(left + right + source_rate - well_rate
                             for left, right, source_rate, well_rate, _, _ in budget)
    volume_scale = dt * fsum(abs(rate) for row in budget for rate in row[:4])
    if not _within_balance(volume - input_volume, volume_scale):
        raise ArithmeticError("water balance failed over the full run")
    return _Result(tuple(((np.arange(count) + 0.5) * width).tolist()), heads, budget)


def _within_balance(error, scale):
    return isfinite(error) and isfinite(scale) and abs(error) <= 1e-9 * max(1, scale)
