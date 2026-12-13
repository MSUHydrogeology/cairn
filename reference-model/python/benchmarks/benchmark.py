# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Time fresh in-memory solves and check each result outside the timed region."""

import argparse
import json
from pathlib import Path
import platform
from statistics import median
from time import perf_counter

import numpy as np

from groundwater import solve


_REFERENCES = {
    "bench-small": (0.266529629940, 0.005, 0.0004),
    "bench-large": (0.263696260131, 0.0015, 0.00012),
}
_STORAGE_REFERENCE = 0.0436176191392


def _check(case, result):
    head_reference, head_limit, volume_limit = _REFERENCES[case["id"]]
    heads = result.head(case["steps"])
    head = heads[case["cells"] // 2 - 1]
    width = case["length_m"] / case["cells"]
    stored = case["storativity"] * width * np.sum(heads - case["initial_head_m"])
    rates = result.budget
    entered = case["dt_day"] * np.sum(rates[:, 0] + rates[:, 1] + rates[:, 2] - rates[:, 3])
    if not np.all(np.abs(rates[:, 5]) <= 1e-9 * np.maximum(1, np.sum(np.abs(rates[:, :5]), axis=1))):
        raise ArithmeticError(f"{case['id']} failed the per-step balance tolerance")
    if not (
        abs(head - head_reference) <= head_limit
        and abs(stored - _STORAGE_REFERENCE) <= volume_limit
        and abs(entered - _STORAGE_REFERENCE) <= volume_limit
    ):
        raise ArithmeticError(f"{case['id']} failed its reference head or volume tolerance")
    return {
        "midpoint_left_head_m": float(head),
        "stored_volume_m2": float(stored),
        "integrated_input_m2": float(entered),
        "max_balance_residual_m2_day": float(np.max(np.abs(rates[:, 5]))),
    }


def _benchmark(case, warmups, repetitions):
    for _ in range(warmups):
        _check(case, solve(case))
    elapsed, phases = [], []
    for _ in range(repetitions):
        start = perf_counter()
        result = solve(case)
        elapsed.append(perf_counter() - start)
        phases.append(result.phase_seconds)
        checked = _check(case, result)
        del result  # release this run's arrays before the next timer starts
    return {
        "id": case["id"],
        "cells": case["cells"],
        "steps": case["steps"],
        "wall_seconds": elapsed,
        "median_seconds": median(elapsed),
        "min_seconds": min(elapsed),
        "max_seconds": max(elapsed),
        "phase_median_seconds": {name: median(phase[name] for phase in phases) for name in phases[0]},
        **checked,
    }


def benchmark_report(workload, revision, hardware=None):
    """Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.

    Promises:
    - benchmark_report solves and checks every warm-up and timed run of each workload case (the per-step budget, the
      head and two measures of stored water, outside the timed region) and raises ArithmeticError when a check fails.
    - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine architecture
      when none is given), the OS, the Python runtime, the revision, the schedule, and per case the wall time of every
      timed run, their median, minimum and maximum, the median time of each solver phase (setup, steps, balance) and
      the checked values of the last timed run.
    """
    return json.dumps({
        "hardware": hardware or platform.machine(),
        "os": platform.platform(),
        "runtime": f"{platform.python_implementation()} {platform.python_version()}",
        "source_revision": revision,
        "warmups": workload["warmups"],
        "repetitions": workload["repetitions"],
        "cases": [_benchmark(case, workload["warmups"], workload["repetitions"]) for case in workload["cases"]],
    }, indent=2)


def main():
    """Print the benchmark report of a workload file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", type=Path, help="shared benchmark.json")
    parser.add_argument("--revision", required=True, help="source Git revision")
    parser.add_argument("--hardware", help="CPU or hardware model (default: the machine architecture)")
    args = parser.parse_args()
    workload = json.loads(args.case.read_text(encoding="utf-8"))
    print(benchmark_report(workload, args.revision, args.hardware))


if __name__ == "__main__":
    main()
