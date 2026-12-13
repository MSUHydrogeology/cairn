// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/groundwater.c::gw_solve
// - src/groundwater.c::positive
// - src/groundwater.c::refuse
// - src/groundwater.c::within_balance
// - src/groundwater.c::gw_fsum
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/verification/refinement.json
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/verification/refinement.json — document
#include <string.h>
#include "support.h"

static double exact(double x) {
    const double pi = 3.14159265358979323846;
    double terms[16];
    for (int k = 1; k <= 16; k++) terms[k - 1] = 2.0 * sin(k * pi * x) * exp(-pow(k * pi, 2) * 0.1) / (k * pi);
    return 1.0 - x - gw_fsum(terms, 16);
}

// The largest head error of each of the three trials of a study, coarse to fine; 0 on success.
static int study(const char *name, const double expected[3], double low, double high, double errors[3]) {
    for (int trial = 0; trial < 3; trial++) {
        cj_case model;
        gw_solution solution;
        char error[CJ_ERROR], id[16];
        snprintf(id, sizeof id, "%s-%d", name, 4 << trial);
        if (load_study_case("verification/refinement.json", name, trial, &model)) return -1;
        CAIRN_CHECK(!strcmp(model.id, id));
        CAIRN_CHECK(fabs((double)model.steps * model.dt_day - 0.1) <= 1e-12);
        if (gw_solve(&model, &solution, error) != GW_OK) return -1;
        const double *heads = last_head(&solution);
        errors[trial] = 0.0;
        for (long i = 0; i < model.cells; i++) errors[trial] = fmax(errors[trial], fabs(heads[i] - exact(solution.x_m[i])));
        CAIRN_CHECK(fabs(errors[trial] - expected[trial]) <= 0.02 * expected[trial]);
        balance(&model, &solution);
        gw_free(&solution);
    }
    for (int i = 0; i < 2; i++) CAIRN_CHECK(low <= errors[i] / errors[i + 1] && errors[i] / errors[i + 1] <= high);
    return 0;
}

CAIRN_CASE(space_4_8_16) {
    const double expected[3] = {0.0224828, 0.00530547, 0.00136912};
    double errors[3];
    REQUIRE(study("space", expected, 3.5, 4.6, errors) == 0);
    CAIRN_CHECK(errors[2] > 0.001);
}

CAIRN_CASE(time_4_8_16) {
    const double expected[3] = {0.0352781, 0.0178109, 0.00894935};
    double errors[3];
    REQUIRE(study("time", expected, 1.8, 2.2, errors) == 0);
}

CAIRN_CLOSE()
