// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.c::run_benchmark
// - benchmarks/benchmark.c::ascending
// - benchmarks/benchmark.c::check
// - benchmarks/benchmark.c::now
// - benchmarks/benchmark.c::STORAGE_REFERENCE
// - case-reader/case_json.c::cj_count
// - case-reader/case_json.c::cj_integer
// - src/groundwater.c::gw_solve
// - src/groundwater.c::positive
// - src/groundwater.c::refuse
// - src/groundwater.c::within_balance
// - benchmarks/benchmark.h
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/benchmark.json
// Whole-file guard reasons:
// benchmarks/benchmark.h — computed-load
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/benchmark.json — document
#include <string.h>
#include "benchmark.h"
#include "support.h"

CAIRN_CASE(small_and_large_workloads) {
    bench_row rows[4];
    int count = 0;
    char path[1200], error[CJ_ERROR] = "";
    case_path("benchmark.json", path, sizeof path);
    REQUIRE(run_benchmark(path, rows, 4, &count, error) == 0);
    REQUIRE(count == 2);
    CAIRN_CHECK(!strcmp(rows[0].id, "bench-small") && !strcmp(rows[1].id, "bench-large"));
    for (int r = 0; r < count; r++) {
        double min = rows[r].seconds[0], max = rows[r].seconds[0];
        CAIRN_CHECK(rows[r].repetitions == 5);
        for (int i = 0; i < rows[r].repetitions; i++) {
            CAIRN_CHECK(isfinite(rows[r].seconds[i]) && rows[r].seconds[i] > 0.0);
            min = fmin(min, rows[r].seconds[i]);
            max = fmax(max, rows[r].seconds[i]);
        }
        CAIRN_CHECK(rows[r].min == min && rows[r].max == max);
        CAIRN_CHECK(rows[r].min <= rows[r].median && rows[r].median <= rows[r].max);
        for (int k = 0; k < 3; k++) CAIRN_CHECK(isfinite(rows[r].phase_median[k]) && rows[r].phase_median[k] >= 0.0);
    }
}

CAIRN_CLOSE()
