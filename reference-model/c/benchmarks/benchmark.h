/* SPDX-License-Identifier: MIT */
/* Copyright (c) 2026 Anthony Kendall and the Cairn contributors */
#ifndef BENCHMARK_H
#define BENCHMARK_H

#include "case_json.h"

#define BENCH_MAX_REPETITIONS 16

typedef struct bench_row {
    char id[64];
    int repetitions;
    double seconds[BENCH_MAX_REPETITIONS];
    double min, median, max, head_m, stored_m2, entered_m2, residual;
    double phase_median[3]; /* median wall seconds of setup, the time steps and the balance checks */
} bench_row;

/* Time and check every workload of a benchmark file; 0 on success, else -1 with a message in `error`. */
int run_benchmark(const char *path, bench_row *rows, int max_rows, int *count, char *error);

#endif
