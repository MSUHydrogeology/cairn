// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#ifndef GROUNDWATER_H
#define GROUNDWATER_H

#include <array>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
#include "case_json.h"

namespace gw {

struct CaseError : std::runtime_error { using std::runtime_error::runtime_error; };
struct BalanceError : std::runtime_error { using std::runtime_error::runtime_error; };
struct IoError : std::runtime_error { using std::runtime_error::runtime_error; };

// The cell centers, the heads at each requested step, the per-step budget (left, right, recharge, well,
// storage, residual) and the phase times of a solved case.
struct Solution {
    std::vector<double> x_m;
    std::vector<long> steps;
    std::map<long, std::vector<double>> heads;
    std::vector<std::array<double, 6>> budget;
    // Wall seconds of setup, the time steps and the balance checks.
    std::array<double, 3> phase_seconds{};
};

Solution solve(const cj_case& model);
cj_case load_case(const std::string& path);
cj_case load_study_case(const std::string& path, const std::string& key, int index);
std::string text(double value);
void write_tables(const cj_case& model, const Solution& solution, const std::string& directory);
void write_svg(const cj_case& model, const Solution& solution, const std::string& path);
// The public run (tables) or plot (SVG) command on a case file; a refused case throws before anything is written.
void execute(const std::string& command, const std::string& case_path, const std::string& destination);

}  // namespace gw

#endif
