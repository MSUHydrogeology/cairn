// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.c::benchmark_report
// - benchmarks/benchmark.c::run_case
// - benchmarks/benchmark.c::check
// - benchmarks/benchmark.c::median
// - benchmarks/benchmark.c::ascending
// - benchmarks/benchmark.c::now
// - benchmarks/benchmark.c::put_string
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
#include <stdlib.h>
#include <string.h>
#include "benchmark.h"
#include "support.h"

/* The report fields SPEC.md lists, top level and per case. */
static const char *const FIELDS[] = {
    "hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
    "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds", "phase_median_seconds",
    "setup", "balance", "midpoint_left_head_m", "stored_volume_m2", "integrated_input_m2", "max_balance_residual_m2_day",
};
#define FIELD_COUNT (int)(sizeof FIELDS / sizeof FIELDS[0])

/* True when the set of "name": keys in a JSON text is exactly FIELDS. */
static int exact_fields(const char *text) {
    int seen[FIELD_COUNT] = {0};
    for (const char *c = text; *c; c++) {
        if (*c != '"') continue;
        const char *start = ++c;
        while (*c && *c != '"') c += (*c == '\\' && c[1]) ? 2 : 1;
        if (!*c) return 0;
        const char *next = c + 1;
        while (*next == ' ' || *next == '\n') next++;
        if (*next != ':') continue;
        int found = 0;
        for (int i = 0; i < FIELD_COUNT; i++)
            if (strlen(FIELDS[i]) == (size_t)(c - start) && !strncmp(FIELDS[i], start, (size_t)(c - start))) found = seen[i] = 1;
        if (!found) return 0;
    }
    for (int i = 0; i < FIELD_COUNT; i++)
        if (!seen[i]) return 0;
    return 1;
}

/* The text just after the first "key": at or after `from`, or NULL. */
static const char *after(const char *from, const char *key) {
    char pattern[64];
    snprintf(pattern, sizeof pattern, "\"%s\": ", key);
    const char *at = from ? strstr(from, pattern) : NULL;
    return at ? at + strlen(pattern) : NULL;
}

CAIRN_CASE(small_and_large_workloads) {
    char path[1200], error[CJ_ERROR] = "";
    long repetitions = 0;
    case_path("benchmark.json", path, sizeof path);
    REQUIRE(cj_integer(path, "repetitions", &repetitions, error) == 0);
    char *text = benchmark_report(path, "test-revision", "test-hardware", error);
    REQUIRE(text != NULL);
    CAIRN_CHECK(exact_fields(text));
    static const char *const named[] = {"hardware", "os", "runtime"};
    for (int i = 0; i < 3; i++) {
        const char *value = after(text, named[i]);
        CAIRN_CHECK(value && value[0] == '"' && value[1] != '"');
    }
    const char *id = after(text, "id");
    CAIRN_CHECK(id && !strncmp(id, "\"bench-small\"", 13));
    id = after(id, "id");
    CAIRN_CHECK(id && !strncmp(id, "\"bench-large\"", 13) && !after(id, "id"));
    int rows = 0;
    for (const char *row = after(text, "wall_seconds"); row; row = after(row, "wall_seconds"), rows++) {
        double seconds[64], min = INFINITY, max = -INFINITY;
        long count = 0;
        const char *c = row + 1;
        while (*c != ']' && count < 64) {
            char *end;
            seconds[count] = strtod(c, &end);
            CAIRN_CHECK(end != c && isfinite(seconds[count]) && seconds[count] > 0.0);
            if (end == c) break;
            min = fmin(min, seconds[count]);
            max = fmax(max, seconds[count]);
            count++;
            c = end + (*end == ',');
        }
        CAIRN_CHECK(count == repetitions);
        const double median = strtod(after(row, "median_seconds"), NULL);
        CAIRN_CHECK(strtod(after(row, "min_seconds"), NULL) == min && strtod(after(row, "max_seconds"), NULL) == max);
        CAIRN_CHECK(min <= median && median <= max);
        static const char *const phases[] = {"setup", "steps", "balance"};
        const char *phase = after(row, "phase_median_seconds");
        for (int k = 0; k < 3 && phase; k++) {
            phase = after(phase, phases[k]);
            CAIRN_CHECK(phase && strtod(phase, NULL) >= 0.0);
        }
    }
    CAIRN_CHECK(rows == 2);
    free(text);
}

CAIRN_CLOSE()
