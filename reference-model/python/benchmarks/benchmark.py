# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Time fresh in-memory solves and check each result outside the timed region."""

import argparse
import json
from math import fsum
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

from groundwater import solve


_REFERENCES = {
    "bench-small": (0.266529629940, 0.005, 0.0004),
    "bench-large": (0.263696260131, 0.0015, 0.00012),
}
_STORAGE_REFERENCE = 0.0436176191392


def _check(case, result):
    head_reference, head_limit, volume_limit = _REFERENCES[case["id"]]
    heads = result.heads[case["steps"]]
    head = heads[case["cells"] // 2 - 1]
    width = case["length_m"] / case["cells"]
    stored = case["storativity"] * width * fsum(value - case["initial_head_m"] for value in heads)
    entered = case["dt_day"] * fsum(left + right + recharge - well
                                    for left, right, recharge, well, _, _ in result.budget)
    for rates in result.budget:
        if not abs(rates[-1]) <= 1e-9 * max(1, fsum(map(abs, rates[:-1]))):
            raise ArithmeticError(f"{case['id']} failed the per-step balance tolerance")
    if not (
        abs(head - head_reference) <= head_limit
        and abs(stored - _STORAGE_REFERENCE) <= volume_limit
        and abs(entered - _STORAGE_REFERENCE) <= volume_limit
    ):
        raise ArithmeticError(f"{case['id']} failed its reference head or volume tolerance")
    return {
        "midpoint_left_head_m": head,
        "stored_volume_m2": stored,
        "integrated_input_m2": entered,
        "max_balance_residual_m2_day": max(abs(rates[-1]) for rates in result.budget),
    }


def _benchmark(case, warmups, repetitions):
    for _ in range(warmups):
        _check(case, solve(case))
    elapsed = []
    for _ in range(repetitions):
        start = perf_counter()
        result = solve(case)
        elapsed.append(perf_counter() - start)
        checked = _check(case, result)
    return {
        "id": case["id"],
        "cells": case["cells"],
        "steps": case["steps"],
        "wall_seconds": elapsed,
        "median_seconds": median(elapsed),
        "min_seconds": min(elapsed),
        "max_seconds": max(elapsed),
        **checked,
    }


def run_benchmark(workload):
    """Time fresh in-memory solves of each workload case and check every result; return one row per case.

    Promises:
    - run_benchmark returns, per workload case, five wall times with their median, minimum and maximum, after checking
      the per-step budget, the head and two measures of stored water outside the timed region.
    """
    return [_benchmark(case, workload["warmups"], workload["repetitions"]) for case in workload["cases"]]


def main():
    """Print the benchmark report of a workload file.

    Promises:
    - main prints the checked report as JSON with the runtime and the supplied revision and host details.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="shared benchmark.json")
    parser.add_argument("--revision", required=True, help="source Git revision")
    parser.add_argument("--hardware", default=platform.machine(), help="CPU or hardware model")
    args = parser.parse_args()
    workload = json.loads(args.case.read_text(encoding="utf-8"))
    warmups, repetitions = workload["warmups"], workload["repetitions"]
    rows = run_benchmark(workload)
    print(json.dumps({
        "hardware": args.hardware,
        "os": platform.platform(),
        "runtime": f"{platform.python_implementation()} {platform.python_version()}",
        "source_revision": args.revision,
        "warmups": warmups,
        "repetitions": repetitions,
        "cases": rows,
    }, indent=2))


if __name__ == "__main__":
    main()
