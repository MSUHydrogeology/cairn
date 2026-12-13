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
// - cases/validation/two-zone.json
// - cases/validation/observations.csv
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/validation/two-zone.json — document
// cases/validation/observations.csv — document
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "support.h"

CAIRN_CASE(validation) {
    cj_case model;
    gw_solution solution;
    char path[1200], text[256];
    SOLVE("validation/two-zone.json", model, solution);
    case_path("validation/observations.csv", path, sizeof path);
    FILE *file = fopen(path, "r");
    REQUIRE(file != NULL);
    REQUIRE(fgets(text, sizeof text, file) != NULL);
    CAIRN_CHECK(!strcmp(text, "x_m,split,truth_head_m,noise_m,observed_head_m\n"));
    const double *heads = last_head(&solution);
    double sum = 0.0;
    int holdouts = 0;
    while (fgets(text, sizeof text, file)) {
        char *x_text = strtok(text, ","), *split = strtok(NULL, ",");
        strtok(NULL, ",");
        strtok(NULL, ",");
        char *observed = strtok(NULL, ",\n");
        REQUIRE(x_text && split && observed);
        if (strcmp(split, "holdout")) continue;
        const double x = strtod(x_text, NULL);
        int index = -1;
        for (int i = 0; i < model.cells; i++) if (solution.x_m[i] == x) index = i;
        CAIRN_CHECK(index >= 0);  // a holdout location is a cell center
        if (index < 0) continue;
        const double difference = heads[index] - strtod(observed, NULL);
        sum += difference * difference;
        holdouts++;
    }
    fclose(file);
    CAIRN_CHECK(holdouts == 6);
    const double rmse = sqrt(sum / (holdouts ? holdouts : 1));
    CAIRN_CHECK(rmse <= 0.125);
    CAIRN_CHECK(fabs(rmse - 0.0524402658411) <= 1e-9);
    balance(&model, &solution);
    gw_free(&solution);
}

CAIRN_CLOSE()
