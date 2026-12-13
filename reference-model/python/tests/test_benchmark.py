# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Run both benchmark workloads and check their reports.

Guards:
- benchmarks/benchmark.py::run_benchmark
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
        assert set(row["phase_median_seconds"]) == {"setup", "steps", "balance"}
        assert all(value >= 0 for value in row["phase_median_seconds"].values())
