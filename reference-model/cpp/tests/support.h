// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - closeto, steady_limit and balance give the tolerance checks the test files share; case_path, load_case and
//   load_study_case (setup_groundwater.cpp) find and read the shared case files.
#ifndef SUPPORT_H
#define SUPPORT_H

#include <algorithm>
#include <cfloat>
#include <cmath>
#include <string>
#include <vector>
#include "cairn_test.h"
#include "groundwater.h"

std::string case_path(const std::string& relative);
cj_case load_case(const std::string& relative);
cj_case load_study_case(const std::string& relative, const std::string& key, int index);

// True when every pair of values differs by at most `tolerance`.
inline bool closeto(const std::vector<double>& actual, const std::vector<double>& expected, double tolerance) {
    if (actual.size() != expected.size()) return false;
    for (size_t i = 0; i < actual.size(); i++)
        if (!(std::fabs(actual[i] - expected[i]) <= tolerance)) return false;
    return true;
}

// The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude.
inline double steady_limit(const cj_case& model, const std::vector<double>& expected) {
    double scale = 1.0;
    for (double v : expected) scale = std::max(scale, std::fabs(v));
    return 512.0 * DBL_EPSILON * static_cast<double>(model.cells) * scale;
}

inline double cell_width(const cj_case& model) { return model.length_m / static_cast<double>(model.cells); }

// Check each step's residual and the end-to-end storage balance of a solved case.
inline void balance(const cj_case& model, const gw::Solution& solution) {
    for (const auto& r : solution.budget) {
        const double net = r[0] + r[1] + r[2] - r[3];
        const double scale = std::max(std::fabs(r[0]) + std::fabs(r[1]) + std::fabs(r[2]) + std::fabs(r[3]) + std::fabs(r[4]), 1.0);
        CAIRN_CHECK(std::fabs(r[5] - (net - r[4])) <= 1e-12);
        CAIRN_CHECK(std::fabs(r[5]) / scale <= 1e-9);
    }
    const auto first = solution.heads.find(0), last = solution.heads.find(model.steps);
    if (first == solution.heads.end() || last == solution.heads.end()) return;
    std::vector<double> gain, net, scale;
    for (size_t i = 0; i < last->second.size(); i++) gain.push_back(last->second[i] - first->second[i]);
    for (const auto& r : solution.budget) {
        net.push_back(r[0] + r[1] + r[2] - r[3]);
        scale.push_back(std::fabs(r[0]) + std::fabs(r[1]) + std::fabs(r[2]) + std::fabs(r[3]));
    }
    const double stored = model.storativity * cell_width(model) * gw::fsum(gain);
    CAIRN_CHECK(std::fabs(stored - model.dt_day * gw::fsum(net)) <= 1e-9 * std::max(model.dt_day * gw::fsum(scale), 1.0));
}

#endif
