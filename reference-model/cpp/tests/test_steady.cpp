// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/groundwater.cpp::gw.solve
// - src/groundwater.cpp::gw.magnitudes
// - src/groundwater.cpp::gw.positive
// - src/groundwater.cpp::gw.within_balance
// - src/groundwater.cpp::gw.fsum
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

namespace {

const std::vector<double>& last_head(const cj_case& model, const gw::Solution& solution) { return solution.heads.at(model.steps); }

std::vector<double> slopes(const std::vector<double>& heads, double width) {
    std::vector<double> found;
    for (size_t i = 0; i + 1 < heads.size(); i++) found.push_back((heads[i + 1] - heads[i]) / width);
    return found;
}

std::vector<double> tail(const std::vector<double>& values, size_t from) { return {values.begin() + from, values.end()}; }

std::vector<double> centers(const gw::Solution& solution, double (*f)(double)) {
    std::vector<double> found;
    for (double x : solution.x_m) found.push_back(f(x));
    return found;
}

void same_outputs(const gw::Solution& a, const gw::Solution& b, double head_limit, double rate_limit) {
    for (long step : a.steps) CAIRN_CHECK(closeto(a.heads.at(step), b.heads.at(step), head_limit));
    for (size_t i = 0; i < a.budget.size(); i++)
        CAIRN_CHECK(closeto({a.budget[i].begin(), a.budget[i].end()}, {b.budget[i].begin(), b.budget[i].end()}, rate_limit));
}

}  // namespace

CAIRN_CASE(series) {
    const cj_case model = load_case("verification/series.json");
    const gw::Solution solution = gw::solve(model);
    const auto& heads = last_head(model, solution);
    for (int i = 0; i < 8; i++) CAIRN_CHECK(solution.x_m[static_cast<size_t>(i)] == 0.25 + 0.5 * i);
    const auto expected = centers(solution, [](double x) { return 4.0 - std::min(x, 1.0) - std::max(x - 1.0, 0.0) / 3.0; });
    const double head_limit = steady_limit(model, expected), width = cell_width(model);
    CAIRN_CHECK(closeto(heads, expected, head_limit));
    const auto slope = slopes(heads, width);
    CAIRN_CHECK(closeto({slope[0]}, {-1.0}, 2.0 * head_limit / width));
    CAIRN_CHECK(closeto(tail(slope, 2), std::vector<double>(5, -1.0 / 3), 2.0 * head_limit / width));
    const auto& row = solution.budget.back();
    const double rate_limit = steady_limit(model, {1.0, -1.0});
    CAIRN_CHECK(closeto({row[0], row[1]}, {1.0, -1.0}, rate_limit));
    // The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
    CAIRN_CHECK(std::fabs(24.0 / 23.0 - row[0]) > rate_limit);
    balance(model, solution);
}

CAIRN_CASE(equal_zones) {
    cj_case model = load_case("verification/series.json");
    model.k_right_m_day = model.k_left_m_day;
    const gw::Solution solution = gw::solve(model);
    const auto expected = centers(solution, [](double x) { return 4.0 - x / 2.0; });
    CAIRN_CHECK(closeto(last_head(model, solution), expected, steady_limit(model, expected)));
    const auto& row = solution.budget.back();
    CAIRN_CHECK(closeto({row[0], row[1]}, {0.5, -0.5}, steady_limit(model, {0.5, -0.5})));
    balance(model, solution);
}

CAIRN_CASE(recharge) {
    const cj_case model = load_case("verification/recharge.json");
    const gw::Solution solution = gw::solve(model);
    const double offset = 0.00390625;
    const auto continuum = centers(solution, [](double x) { return 2.0 + 0.25 * x * (4.0 - x) / (2.0 * 2.0); });
    std::vector<double> expected, differences;
    for (double c : continuum) expected.push_back(c + offset);
    const double limit = steady_limit(model, expected);
    const auto& heads = last_head(model, solution);
    CAIRN_CHECK(closeto(heads, expected, limit));
    for (size_t i = 0; i < heads.size(); i++) differences.push_back(heads[i] - continuum[i]);
    CAIRN_CHECK(closeto(differences, std::vector<double>(8, offset), limit));
    const auto& row = solution.budget.back();
    CAIRN_CHECK(closeto({row[0], row[1]}, {-0.5, -0.5}, steady_limit(model, {-0.5, -0.5})));
    balance(model, solution);
}

CAIRN_CASE(mixed_pump_and_mirrored_pump) {
    const cj_case model = load_case("verification/mixed-pump.json"), mirror = load_case("verification/mirrored-pump.json");
    const gw::Solution solution = gw::solve(model), mirrored = gw::solve(mirror);
    const auto expected = centers(solution, [](double x) { return 2.0 + 0.25 * (4.0 - x) / 2.0 + (0.5 - 0.25) * std::max(1.25 - x, 0.0) / 2.0; });
    const double limit = steady_limit(model, expected);
    const auto& heads = last_head(model, solution);
    CAIRN_CHECK(closeto(heads, expected, limit));
    const auto slope = slopes(heads, cell_width(model));
    CAIRN_CHECK(closeto({slope[0], slope[1]}, {-0.25, -0.25}, 4.0 * limit));
    CAIRN_CHECK(closeto(tail(slope, 2), std::vector<double>(5, -0.125), 4.0 * limit));
    const auto& end = solution.budget.back();
    CAIRN_CHECK(closeto({end.begin(), end.begin() + 5}, {0.5, -0.25, 0.0, 0.25, 0.0}, steady_limit(model, {0.5, -0.25})));
    for (long step : {1L, 96L}) {
        const auto& normal = solution.heads.at(step);
        const std::vector<double> reversed(normal.rbegin(), normal.rend());
        CAIRN_CHECK(closeto(mirrored.heads.at(step), reversed, steady_limit(model, normal)));
        const auto& row = solution.budget[step - 1];
        const std::vector<double> swapped{row[1], row[0], row[2], row[3], row[4], row[5]};
        const auto& other = mirrored.budget[step - 1];
        CAIRN_CHECK(closeto({other.begin(), other.end()}, swapped, steady_limit(model, {row.begin(), row.end()})));
    }
    balance(model, solution);
    balance(mirror, mirrored);
}

CAIRN_CASE(well_face) {
    const cj_case model = load_case("verification/mixed-pump.json");
    const gw::Solution solution = gw::solve(model);
    cj_case moved = model;
    moved.well_x_m = 1.0;
    const gw::Solution face = gw::solve(moved);
    CAIRN_CHECK(face.steps == solution.steps);
    CAIRN_CHECK(closeto(face.x_m, solution.x_m, 1e-12));
    same_outputs(face, solution, 1e-9, 1e-8);
    balance(moved, face);
    // Decimal faces can fall on opposite sides of their intended face in binary64.
    for (const auto& v : std::vector<std::array<double, 4>>{{1.0, 0.3, 0.35, 0.299}, {0.2, 0.06, 0.07, 0.059}}) {
        cj_case variant = model;
        variant.cells = 10;
        variant.length_m = v[0];
        variant.interface_m = v[0] / 2.0;
        variant.well_x_m = v[1];
        const gw::Solution on_face = gw::solve(variant);
        balance(variant, on_face);
        variant.well_x_m = v[2];
        same_outputs(gw::solve(variant), on_face, 1e-9, 1e-8);
        variant.well_x_m = v[3];
        const gw::Solution left = gw::solve(variant);
        double largest = 0.0;
        for (size_t i = 0; i < 10; i++) largest = std::max(largest, std::fabs(on_face.heads.at(variant.steps)[i] - left.heads.at(variant.steps)[i]));
        CAIRN_CHECK(largest > 1e-9);
    }
}

CAIRN_CASE(closed_recharge) {
    cj_case model = load_case("verification/recharge.json");
    model.left_is_head = model.right_is_head = 0;
    model.left_value = model.right_value = 0.0;
    model.n_output = static_cast<int>(model.steps) + 1;
    for (int i = 0; i < model.n_output; i++) model.output_steps[i] = i;
    const gw::Solution solution = gw::solve(model);
    for (long step : solution.steps) {
        const double expected = 2.0 + (0.25 / 0.125) * static_cast<double>(step) * model.dt_day;
        CAIRN_CHECK(closeto(solution.heads.at(step), std::vector<double>(8, expected), steady_limit(model, {expected})));
    }
    for (const auto& row : solution.budget)
        CAIRN_CHECK(closeto({row.begin(), row.begin() + 5}, {0.0, 0.0, 1.0, 0.0, 1.0}, steady_limit(model, {1.0})));
    balance(model, solution);

    // At this datum the representable storage increments cannot match the source.
    cj_case huge = model;
    huge.initial_head_m = std::pow(2.0, 55);
    huge.storativity = 1.0;
    huge.n_output = 2;
    huge.output_steps[1] = huge.steps;
    bool failed = false;
    try { gw::solve(huge); } catch (const gw::BalanceError&) { failed = true; }
    CAIRN_CHECK(failed);
}

CAIRN_CLOSE()
