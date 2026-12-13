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
// - cases/validation/two-zone.json
// - cases/validation/observations.csv
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/validation/two-zone.json — document
// cases/validation/observations.csv — document
#include <fstream>
#include <sstream>
#include "support.h"

CAIRN_CASE(validation) {
    const cj_case model = load_case("validation/two-zone.json");
    const gw::Solution solution = gw::solve(model);
    const auto& heads = solution.heads.at(model.steps);
    std::ifstream file(case_path("validation/observations.csv"));
    std::string line;
    std::getline(file, line);
    CAIRN_CHECK(line == "x_m,split,truth_head_m,noise_m,observed_head_m");
    double sum = 0.0;
    int holdouts = 0;
    while (std::getline(file, line)) {
        std::stringstream fields(line);
        std::string x_text, split, truth, noise, observed;
        std::getline(fields, x_text, ',');
        std::getline(fields, split, ',');
        std::getline(fields, truth, ',');
        std::getline(fields, noise, ',');
        std::getline(fields, observed, ',');
        if (split != "holdout") continue;
        const double x = std::stod(x_text);
        const auto found = std::find(solution.x_m.begin(), solution.x_m.end(), x);
        CAIRN_CHECK(found != solution.x_m.end());  // a holdout location is a cell center
        if (found == solution.x_m.end()) continue;
        const double difference = heads[static_cast<size_t>(found - solution.x_m.begin())] - std::stod(observed);
        sum += difference * difference;
        holdouts++;
    }
    CAIRN_CHECK(holdouts == 6);
    const double rmse = std::sqrt(sum / std::max(holdouts, 1));
    CAIRN_CHECK(rmse <= 0.125);
    CAIRN_CHECK(std::fabs(rmse - 0.0524402658411) <= 1e-9);
    balance(model, solution);
}

CAIRN_CLOSE()
