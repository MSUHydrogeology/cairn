# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run both benchmark workloads and check their reports.

Guards:
- benchmarks/benchmark.py
- groundwater.solve
- cases/benchmark.json

Whole-file guard reasons:
The benchmark, solve and frozen workload cases define this run.
"""

import math

from benchmark import run_benchmark


def test_small_and_large_workloads(load_case):
    report = run_benchmark(load_case("benchmark.json"))
    assert [row["id"] for row in report] == ["bench-small", "bench-large"]
    for row in report:
        assert len(row["wall_seconds"]) == 5
        assert all(math.isfinite(value) and value > 0 for value in row["wall_seconds"])
        assert row["min_seconds"] == min(row["wall_seconds"])
        assert row["max_seconds"] == max(row["wall_seconds"])
        assert row["min_seconds"] <= row["median_seconds"] <= row["max_seconds"]
