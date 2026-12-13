// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.cpp::bench.run_benchmark
// - benchmarks/benchmark.cpp::bench.check
// - src/groundwater.cpp::gw.solve
// - src/groundwater.cpp::gw.positive
// - src/groundwater.cpp::gw.within_balance
// - benchmarks/benchmark.h
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/benchmark.json
// Whole-file guard reasons:
// benchmarks/benchmark.h — computed-load
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/benchmark.json — document
#include "benchmark.h"
#include "support.h"

CAIRN_CASE(small_and_large_workloads) {
    const auto report = bench::run_benchmark(case_path("benchmark.json"));
    CAIRN_CHECK(report.size() == 2);
    if (report.size() != 2) return;
    CAIRN_CHECK(report[0].id == "bench-small" && report[1].id == "bench-large");
    for (const auto& row : report) {
        CAIRN_CHECK(row.seconds.size() == 5);
        for (double v : row.seconds) CAIRN_CHECK(std::isfinite(v) && v > 0.0);
        CAIRN_CHECK(row.min == *std::min_element(row.seconds.begin(), row.seconds.end()));
        CAIRN_CHECK(row.max == *std::max_element(row.seconds.begin(), row.seconds.end()));
        CAIRN_CHECK(row.min <= row.median && row.median <= row.max);
        for (double phase : row.phase_median) CAIRN_CHECK(std::isfinite(phase) && phase >= 0.0);
    }
}

CAIRN_CLOSE()
