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
// - cases/verification/refinement.json
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/verification/refinement.json — document
#include "support.h"

namespace {

double exact(double x) {
    const double pi = 3.14159265358979323846;
    std::vector<double> terms;
    for (int k = 1; k <= 16; k++) terms.push_back(2.0 * std::sin(k * pi * x) * std::exp(-std::pow(k * pi, 2) * 0.1) / (k * pi));
    return 1.0 - x - gw::fsum(terms);
}

std::vector<double> study(const std::string& name, const std::vector<double>& expected, double low, double high) {
    std::vector<double> errors;
    for (int trial = 0; trial < 3; trial++) {
        const cj_case model = load_study_case("verification/refinement.json", name, trial);
        CAIRN_CHECK(std::string(model.id) == name + "-" + std::to_string(4 << trial));
        CAIRN_CHECK(std::fabs(static_cast<double>(model.steps) * model.dt_day - 0.1) <= 1e-12);
        const gw::Solution solution = gw::solve(model);
        const auto& heads = solution.heads.at(model.steps);
        CAIRN_CHECK(static_cast<long>(heads.size()) == model.cells);
        double worst = 0.0;
        for (size_t i = 0; i < heads.size(); i++) worst = std::max(worst, std::fabs(heads[i] - exact(solution.x_m[i])));
        CAIRN_CHECK(std::fabs(worst - expected[trial]) <= 0.02 * expected[trial]);
        balance(model, solution);
        errors.push_back(worst);
    }
    for (int i = 0; i < 2; i++) CAIRN_CHECK(low <= errors[i] / errors[i + 1] && errors[i] / errors[i + 1] <= high);
    return errors;
}

}  // namespace

CAIRN_CASE(space_4_8_16) {
    const auto errors = study("space", {0.0224828, 0.00530547, 0.00136912}, 3.5, 4.6);
    CAIRN_CHECK(errors[2] > 0.001);
}

CAIRN_CASE(time_4_8_16) { study("time", {0.0352781, 0.0178109, 0.00894935}, 1.8, 2.2); }

CAIRN_CLOSE()
