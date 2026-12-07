# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Cell-centered, one-dimensional confined groundwater flow."""

from dataclasses import dataclass
from math import floor, fsum, isfinite
from sys import float_info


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


def _factor(faces, diagonal):
    # Thomas factorization for off-diagonal entries -faces, reused at every step.
    pivots = diagonal.copy()
    factors = []
    for i, face in enumerate(faces):
        factor = face / pivots[i]
        factors.append(factor)
        pivots[i + 1] -= factor * face
    return pivots, factors


def _advance(source, old, storage, faces, pivots, factors):
    new = [rate + storage * head for rate, head in zip(source, old, strict=True)]
    for i, factor in enumerate(factors):
        new[i + 1] += factor * new[i]
    new[-1] /= pivots[-1]
    for i in range(len(faces) - 1, -1, -1):
        new[i] = (new[i] + faces[i] * new[i + 1]) / pivots[i]
    return new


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

    transmissivity = [left_t] * split + [right_t] * (count - split)
    faces = [
        1 / (width / (2 * left) + width / (2 * right))
        for left, right in zip(transmissivity, transmissivity[1:])
    ]
    diagonal = [storage] * count
    for i, face in enumerate(faces):
        diagonal[i] += face
        diagonal[i + 1] += face
    source = [recharge * width] * count
    source[pumped_cell] -= pumping
    boundaries = []
    for cell, side in ((0, "left"), (-1, "right")):
        kind, value = _boundary(case, side)
        conductance = 2 * transmissivity[cell] / width if kind == "head" else 0.0
        diagonal[cell] += conductance
        source[cell] += conductance * value if kind == "head" else value
        boundaries.append((cell, conductance, value))
    pivots, factors = _factor(faces, diagonal)

    heads = {}
    budget = []
    head = [initial] * count
    if 0 in output:
        heads[0] = tuple(head)
    for step in range(1, steps + 1):
        new = _advance(source, head, storage, faces, pivots, factors)
        left, right = [
            conductance * (value - new[cell]) if conductance else value
            for cell, conductance, value in boundaries
        ]
        storage_rate = storage * fsum(after - before for after, before in zip(new, head, strict=True))
        rates = (left, right, recharge * length, pumping, storage_rate)
        residual = fsum((left, right, rates[2], -pumping, -storage_rate))
        if not _within_balance(residual, fsum(map(abs, rates))):
            raise ArithmeticError(f"water balance failed at step {step}")
        budget.append((*rates, residual))
        head = new
        if step in output:
            heads[step] = tuple(head)

    volume = storage_per_m * fsum(value - initial for value in head)
    input_volume = dt * fsum(left + right + source_rate - well_rate
                             for left, right, source_rate, well_rate, _, _ in budget)
    volume_scale = dt * fsum(abs(rate) for row in budget for rate in row[:4])
    if not _within_balance(volume - input_volume, volume_scale):
        raise ArithmeticError("water balance failed over the full run")
    return _Result(tuple((i + 0.5) * width for i in range(count)), heads, budget)


def _within_balance(error, scale):
    return isfinite(error) and isfinite(scale) and abs(error) <= 1e-9 * max(1, scale)
