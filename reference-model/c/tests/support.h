/* SPDX-License-Identifier: MIT */
/* Copyright (c) 2026 Anthony Kendall and the Cairn contributors */
/* Promises: */
/* - closeto, steady_limit and balance give the tolerance checks the test files share; case_path, load_case and */
/*   load_study_case (setup_groundwater.c) find and read the shared case files. */
#ifndef SUPPORT_H
#define SUPPORT_H

#include <float.h>
#include <math.h>
#include <stddef.h>
#include <stdio.h>
#include "cairn_test.h"
#include "case_json.h"
#include "groundwater.h"

void case_path(const char *relative, char *out, size_t size);
int load_case(const char *relative, cj_case *out);
int load_study_case(const char *relative, const char *key, int index, cj_case *out);

/* Stop the case when a setup step cannot continue (the check records why). */
#define REQUIRE(condition) do { int ok_ = (condition) ? 1 : 0; CAIRN_CHECK(ok_); if (!ok_) return; } while (0)

/* Load a case and solve it. */
#define SOLVE(relative, model, solution) do { char error_[CJ_ERROR]; \
    REQUIRE(load_case(relative, &(model)) == 0); REQUIRE(gw_solve(&(model), &(solution), error_) == GW_OK); } while (0)

static inline const double *last_head(const gw_solution *solution) { return gw_head(solution, solution->steps); }
static inline const double *last_row(const gw_solution *solution) { return solution->budget + 6 * (solution->steps - 1); }
static inline double cell_width(const cj_case *model) { return model->length_m / (double)model->cells; }

/* True when every pair of values differs by at most `tolerance`. */
static inline int closeto(const double *actual, const double *expected, long count, double tolerance) {
    for (long i = 0; i < count; i++)
        if (!(fabs(actual[i] - expected[i]) <= tolerance)) return 0;
    return 1;
}

/* The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude. */
static inline double steady_limit(const cj_case *model, const double *expected, long count) {
    double scale = 1.0;
    for (long i = 0; i < count; i++) scale = fmax(scale, fabs(expected[i]));
    return 512.0 * DBL_EPSILON * (double)model->cells * scale;
}

/* Check each step's residual and the end-to-end storage balance of a solved case. */
static inline void balance(const cj_case *model, const gw_solution *solution) {
    for (long step = 0; step < solution->steps; step++) {
        const double *r = solution->budget + 6 * step;
        const double net = r[0] + r[1] + r[2] - r[3];
        const double scale = fmax(fabs(r[0]) + fabs(r[1]) + fabs(r[2]) + fabs(r[3]) + fabs(r[4]), 1.0);
        CAIRN_CHECK(fabs(r[5] - (net - r[4])) <= 1e-12);
        CAIRN_CHECK(fabs(r[5]) / scale <= 1e-9);
    }
    const double *initial = gw_head(solution, 0), *final = gw_head(solution, model->steps);
    if (initial && final) {
        double diff[1024];
        const long cells = model->cells;
        if (cells > 1024) return;
        for (long i = 0; i < cells; i++) diff[i] = final[i] - initial[i];
        double input = 0.0, magnitude = 0.0;
        for (long step = 0; step < solution->steps; step++) {
            const double *r = solution->budget + 6 * step;
            input += r[0] + r[1] + r[2] - r[3];
            magnitude += fabs(r[0]) + fabs(r[1]) + fabs(r[2]) + fabs(r[3]);
        }
        const double stored = model->storativity * cell_width(model) * gw_fsum(diff, cells);
        CAIRN_CHECK(fabs(stored - model->dt_day * input) <= 1e-9 * fmax(model->dt_day * magnitude, 1.0));
    }
}

#endif
