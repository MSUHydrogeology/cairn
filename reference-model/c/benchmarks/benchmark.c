// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "benchmark.h"
#include "groundwater.h"

#define STORAGE_REFERENCE 0.0436176191392

static int check(const cj_case *model, const gw_solution *solution, bench_row *row, char *error) {
    double head_reference, head_limit, volume_limit;
    if (!strcmp(model->id, "bench-small")) { head_reference = 0.266529629940; head_limit = 0.005; volume_limit = 0.0004; }
    else if (!strcmp(model->id, "bench-large")) { head_reference = 0.263696260131; head_limit = 0.0015; volume_limit = 0.00012; }
    else { snprintf(error, CJ_ERROR, "%s has no reference", model->id); return -1; }
    const long cells = model->cells;
    const double *heads = gw_head(solution, model->steps);
    const double width = model->length_m / (double)cells;
    double change = 0.0, net = 0.0, residual = 0.0;
    for (long i = 0; i < cells; i++) change += heads[i] - model->initial_head_m;
    const double stored = model->storativity * width * change;
    int status = 0;
    for (long k = 0; k < model->steps; k++) {
        const double *r = solution->budget + 6 * k;
        net += r[0] + r[1] + r[2] - r[3];
        residual = fmax(residual, fabs(r[5]));
        if (fabs(r[5]) > 1e-9 * fmax(fabs(r[0]) + fabs(r[1]) + fabs(r[2]) + fabs(r[3]) + fabs(r[4]), 1.0)) status = -1;
    }
    const double entered = model->dt_day * net, head = heads[cells / 2 - 1];
    if (status) { snprintf(error, CJ_ERROR, "%s failed the per-step balance tolerance", model->id); return -1; }
    if (!(fabs(head - head_reference) <= head_limit && fabs(stored - STORAGE_REFERENCE) <= volume_limit
          && fabs(entered - STORAGE_REFERENCE) <= volume_limit)) {
        snprintf(error, CJ_ERROR, "%s failed its reference head or volume tolerance", model->id);
        return -1;
    }
    row->head_m = head;
    row->stored_m2 = stored;
    row->entered_m2 = entered;
    row->residual = residual;
    return 0;
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + 1e-9 * (double)t.tv_nsec;
}

static int ascending(const void *a, const void *b) { return (*(const double *)a > *(const double *)b) - (*(const double *)a < *(const double *)b); }

static double median(const double *values, long count) {
    double sorted[BENCH_MAX_REPETITIONS];
    memcpy(sorted, values, sizeof(double) * (size_t)count);
    qsort(sorted, (size_t)count, sizeof(double), ascending);
    return count % 2 ? sorted[count / 2] : (sorted[count / 2 - 1] + sorted[count / 2]) / 2.0;
}

// Time fresh in-memory solves of a workload's cases and check each result.
// Promises:
// - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures of stored water for each
//   workload, outside the timed region.
// - It reports five wall times, their median and range and the median time of each solver phase (setup, steps,
//   balance) per workload; the command line adds the runtime and the supplied host details.
int run_benchmark(const char *path, bench_row *rows, int max_rows, int *count, char *error) {
    long warmups, repetitions;
    int cases = cj_count(path, "cases", error);
    if (cases < 0 || cj_integer(path, "warmups", &warmups, error) || cj_integer(path, "repetitions", &repetitions, error)) return -1;
    if (cases > max_rows || warmups < 0 || repetitions < 1 || repetitions > BENCH_MAX_REPETITIONS) {
        snprintf(error, CJ_ERROR, "the workload has too many cases or repetitions");
        return -1;
    }
    for (int index = 0; index < cases; index++) {
        cj_case model;
        gw_solution solution;
        char message[CJ_ERROR];
        bench_row *row = &rows[index];
        if (cj_case_at(path, "cases", index, &model, error)) return -1;
        memset(row, 0, sizeof *row);
        snprintf(row->id, sizeof row->id, "%s", model.id);
        row->repetitions = (int)repetitions;
        double phases[3][BENCH_MAX_REPETITIONS];
        for (long run = 0; run < warmups + repetitions; run++) {
            const double started = now();
            if (gw_solve(&model, &solution, message)) { snprintf(error, CJ_ERROR, "%s", message); return -1; }
            const double seconds = now() - started;
            if (run >= warmups) {
                row->seconds[run - warmups] = seconds;
                for (int k = 0; k < 3; k++) phases[k][run - warmups] = solution.phase_seconds[k];
            }
            if (run + 1 == warmups + repetitions && check(&model, &solution, row, error)) { gw_free(&solution); return -1; }
            gw_free(&solution);
        }
        double sorted[BENCH_MAX_REPETITIONS];
        memcpy(sorted, row->seconds, sizeof(double) * (size_t)repetitions);
        qsort(sorted, (size_t)repetitions, sizeof(double), ascending);
        row->min = sorted[0];
        row->max = sorted[repetitions - 1];
        row->median = median(row->seconds, repetitions);
        for (int k = 0; k < 3; k++) row->phase_median[k] = median(phases[k], repetitions);
    }
    *count = cases;
    return 0;
}
