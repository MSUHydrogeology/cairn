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
// - cases/verification/series.json
// - cases/verification/recharge.json
// - cases/verification/mixed-pump.json
// - cases/verification/mirrored-pump.json
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/verification/series.json — document
// cases/verification/recharge.json — document
// cases/verification/mixed-pump.json — document
// cases/verification/mirrored-pump.json — document
#include "support.h"

CAIRN_CASE(series) {
    cj_case model;
    gw_solution solution;
    SOLVE("verification/series.json", model, solution);
    const double *heads = last_head(&solution);
    double expected[8], slope[7];
    for (int i = 0; i < 8; i++) CAIRN_CHECK(solution.x_m[i] == 0.25 + 0.5 * i);
    for (int i = 0; i < 8; i++) expected[i] = 4.0 - fmin(solution.x_m[i], 1.0) - fmax(solution.x_m[i] - 1.0, 0.0) / 3.0;
    const double head_limit = steady_limit(&model, expected, 8), width = cell_width(&model);
    CAIRN_CHECK(closeto(heads, expected, 8, head_limit));
    for (int i = 0; i < 7; i++) slope[i] = (heads[i + 1] - heads[i]) / width;
    const double first = -1.0, rest[5] = {-1.0 / 3, -1.0 / 3, -1.0 / 3, -1.0 / 3, -1.0 / 3};
    CAIRN_CHECK(closeto(slope, &first, 1, 2.0 * head_limit / width));
    CAIRN_CHECK(closeto(slope + 2, rest, 5, 2.0 * head_limit / width));
    const double *row = last_row(&solution), ends[2] = {1.0, -1.0};
    const double rate_limit = steady_limit(&model, ends, 2);
    CAIRN_CHECK(closeto(row, ends, 2, rate_limit));
    // The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
    CAIRN_CHECK(fabs(24.0 / 23.0 - row[0]) > rate_limit);
    balance(&model, &solution);
    gw_free(&solution);
}

CAIRN_CASE(equal_zones) {
    cj_case model;
    gw_solution solution;
    REQUIRE(load_case("verification/series.json", &model) == 0);
    model.k_right_m_day = model.k_left_m_day;
    char error[CJ_ERROR];
    REQUIRE(gw_solve(&model, &solution, error) == GW_OK);
    double expected[8];
    for (int i = 0; i < 8; i++) expected[i] = 4.0 - solution.x_m[i] / 2.0;
    CAIRN_CHECK(closeto(last_head(&solution), expected, 8, steady_limit(&model, expected, 8)));
    const double ends[2] = {0.5, -0.5};
    CAIRN_CHECK(closeto(last_row(&solution), ends, 2, steady_limit(&model, ends, 2)));
    balance(&model, &solution);
    gw_free(&solution);
}

CAIRN_CASE(recharge) {
    cj_case model;
    gw_solution solution;
    SOLVE("verification/recharge.json", model, solution);
    const double offset = 0.00390625;
    double continuum[8], expected[8], differences[8], offsets[8];
    for (int i = 0; i < 8; i++) {
        const double x = solution.x_m[i];
        continuum[i] = 2.0 + 0.25 * x * (4.0 - x) / (2.0 * 2.0);
        expected[i] = continuum[i] + offset;
        offsets[i] = offset;
    }
    const double limit = steady_limit(&model, expected, 8), *heads = last_head(&solution);
    CAIRN_CHECK(closeto(heads, expected, 8, limit));
    for (int i = 0; i < 8; i++) differences[i] = heads[i] - continuum[i];
    CAIRN_CHECK(closeto(differences, offsets, 8, limit));
    const double ends[2] = {-0.5, -0.5};
    CAIRN_CHECK(closeto(last_row(&solution), ends, 2, steady_limit(&model, ends, 2)));
    balance(&model, &solution);
    gw_free(&solution);
}

CAIRN_CASE(mixed_pump_and_mirrored_pump) {
    cj_case model, mirror;
    gw_solution solution, mirrored;
    SOLVE("verification/mixed-pump.json", model, solution);
    SOLVE("verification/mirrored-pump.json", mirror, mirrored);
    double expected[8], slope[7];
    for (int i = 0; i < 8; i++)
        expected[i] = 2.0 + 0.25 * (4.0 - solution.x_m[i]) / 2.0 + (0.5 - 0.25) * fmax(1.25 - solution.x_m[i], 0.0) / 2.0;
    const double limit = steady_limit(&model, expected, 8), *heads = last_head(&solution), width = cell_width(&model);
    CAIRN_CHECK(closeto(heads, expected, 8, limit));
    for (int i = 0; i < 7; i++) slope[i] = (heads[i + 1] - heads[i]) / width;
    const double left_slope[2] = {-0.25, -0.25}, right_slope[5] = {-0.125, -0.125, -0.125, -0.125, -0.125};
    CAIRN_CHECK(closeto(slope, left_slope, 2, 4.0 * limit));
    CAIRN_CHECK(closeto(slope + 2, right_slope, 5, 4.0 * limit));
    const double end[5] = {0.5, -0.25, 0.0, 0.25, 0.0}, pair[2] = {0.5, -0.25};
    CAIRN_CHECK(closeto(last_row(&solution), end, 5, steady_limit(&model, pair, 2)));
    const long steps[2] = {1, 96};
    for (int k = 0; k < 2; k++) {
        const double *normal = gw_head(&solution, steps[k]), *other = gw_head(&mirrored, steps[k]);
        double reversed[8];
        REQUIRE(normal && other);
        for (int i = 0; i < 8; i++) reversed[i] = normal[7 - i];
        CAIRN_CHECK(closeto(other, reversed, 8, steady_limit(&model, normal, 8)));
        const double *row = solution.budget + 6 * (steps[k] - 1), swapped[6] = {row[1], row[0], row[2], row[3], row[4], row[5]};
        CAIRN_CHECK(closeto(mirrored.budget + 6 * (steps[k] - 1), swapped, 6, steady_limit(&model, row, 6)));
    }
    balance(&model, &solution);
    balance(&mirror, &mirrored);
    gw_free(&solution);
    gw_free(&mirrored);
}

static void same_outputs(const gw_solution *a, const gw_solution *b, double head_limit, double rate_limit) {
    for (int i = 0; i < a->n_output; i++) CAIRN_CHECK(closeto(a->heads + (long)i * a->cells, b->heads + (long)i * b->cells, a->cells, head_limit));
    CAIRN_CHECK(closeto(a->budget, b->budget, 6 * a->steps, rate_limit));
}

CAIRN_CASE(well_face) {
    cj_case model, moved;
    gw_solution solution, face;
    char error[CJ_ERROR];
    SOLVE("verification/mixed-pump.json", model, solution);
    moved = model;
    moved.well_x_m = 1.0;
    REQUIRE(gw_solve(&moved, &face, error) == GW_OK);
    CAIRN_CHECK(closeto(face.x_m, solution.x_m, 8, 1e-12));
    same_outputs(&face, &solution, 1e-9, 1e-8);
    balance(&moved, &face);
    gw_free(&face);
    // Decimal faces can fall on opposite sides of their intended face in binary64.
    const double variants[2][4] = {{1.0, 0.3, 0.35, 0.299}, {0.2, 0.06, 0.07, 0.059}};
    for (int v = 0; v < 2; v++) {
        cj_case variant = model;
        gw_solution on_face, in_cell, left;
        variant.cells = 10;
        variant.length_m = variants[v][0];
        variant.interface_m = variants[v][0] / 2.0;
        variant.well_x_m = variants[v][1];
        REQUIRE(gw_solve(&variant, &on_face, error) == GW_OK);
        balance(&variant, &on_face);
        variant.well_x_m = variants[v][2];
        REQUIRE(gw_solve(&variant, &in_cell, error) == GW_OK);
        same_outputs(&in_cell, &on_face, 1e-9, 1e-8);
        variant.well_x_m = variants[v][3];
        REQUIRE(gw_solve(&variant, &left, error) == GW_OK);
        double largest = 0.0;
        for (int i = 0; i < 10; i++) largest = fmax(largest, fabs(last_head(&on_face)[i] - last_head(&left)[i]));
        CAIRN_CHECK(largest > 1e-9);
        gw_free(&on_face);
        gw_free(&in_cell);
        gw_free(&left);
    }
    gw_free(&solution);
}

CAIRN_CASE(closed_recharge) {
    cj_case model;
    gw_solution solution;
    char error[CJ_ERROR];
    REQUIRE(load_case("verification/recharge.json", &model) == 0);
    model.left_is_head = model.right_is_head = 0;
    model.left_value = model.right_value = 0.0;
    model.n_output = (int)model.steps + 1;
    for (int i = 0; i < model.n_output; i++) model.output_steps[i] = i;
    REQUIRE(gw_solve(&model, &solution, error) == GW_OK);
    for (int i = 0; i < solution.n_output; i++) {
        double expected[8];
        for (int k = 0; k < 8; k++) expected[k] = 2.0 + (0.25 / 0.125) * (double)solution.output_steps[i] * model.dt_day;
        CAIRN_CHECK(closeto(solution.heads + (long)i * 8, expected, 8, steady_limit(&model, expected, 1)));
    }
    const double one = 1.0, rates[5] = {0.0, 0.0, 1.0, 0.0, 1.0};
    for (long step = 0; step < solution.steps; step++)
        CAIRN_CHECK(closeto(solution.budget + 6 * step, rates, 5, steady_limit(&model, &one, 1)));
    balance(&model, &solution);
    gw_free(&solution);

    // At this datum the representable storage increments cannot match the source.
    gw_solution huge;
    model.initial_head_m = pow(2.0, 55);
    model.storativity = 1.0;
    model.n_output = 2;
    model.output_steps[1] = model.steps;
    CAIRN_CHECK(gw_solve(&model, &huge, error) == GW_BALANCE);
}

CAIRN_CLOSE()
