# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run both benchmark workloads and check their reports.

Guards:
- benchmarks/benchmark.py::benchmark_report
- benchmarks/benchmark.py::_benchmark
- benchmarks/benchmark.py::_check
- groundwater.solve
- groundwater._boundary
- groundwater._integer
- groundwater._number
- groundwater._within_balance
- cases/benchmark.json

Whole-file guard reasons:
cases/benchmark.json — document
"""

import json
import math
import re

from benchmark import benchmark_report

# The report fields SPEC.md lists, top level and per case.
FIELDS = {
    "hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
    "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds", "phase_median_seconds",
    "setup", "balance", "midpoint_left_head_m", "stored_volume_m2", "integrated_input_m2", "max_balance_residual_m2_day",
}


def test_small_and_large_workloads(load_case):
    workload = load_case("benchmark.json")
    text = benchmark_report(workload, "test-revision", "test-hardware")
    assert set(re.findall(r'"(\w+)"\s*:', text)) == FIELDS
    report = json.loads(text)
    assert all(report[name] for name in ("hardware", "os", "runtime"))
    assert [row["id"] for row in report["cases"]] == ["bench-small", "bench-large"]
    for row in report["cases"]:
        assert len(row["wall_seconds"]) == workload["repetitions"]
        assert all(math.isfinite(value) and value > 0 for value in row["wall_seconds"])
        assert row["min_seconds"] == min(row["wall_seconds"])
        assert row["max_seconds"] == max(row["wall_seconds"])
        assert row["min_seconds"] <= row["median_seconds"] <= row["max_seconds"]
        assert set(row["phase_median_seconds"]) == {"setup", "steps", "balance"}
        assert all(value >= 0 for value in row["phase_median_seconds"].values())
