// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures of stored water for each
//   workload, outside the timed region.
// - It reports five wall times, their median and range per workload; the command line adds the runtime and the
//   supplied host details.
#include "benchmark.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <stdexcept>
#include "groundwater.h"

namespace bench {

namespace {

constexpr double STORAGE_REFERENCE = 0.0436176191392;

void check(const cj_case& model, const gw::Solution& solution, Row& row) {
    const std::string id = model.id;
    double head_reference, head_limit, volume_limit;
    if (id == "bench-small") { head_reference = 0.266529629940; head_limit = 0.005; volume_limit = 0.0004; }
    else if (id == "bench-large") { head_reference = 0.263696260131; head_limit = 0.0015; volume_limit = 0.00012; }
    else throw std::runtime_error(id + " has no reference");
    const auto& heads = solution.heads.at(model.steps);
    const double width = model.length_m / static_cast<double>(model.cells);
    std::vector<double> gain, input;
    for (double h : heads) gain.push_back(h - model.initial_head_m);
    row.residual = 0.0;
    for (const auto& r : solution.budget) {
        input.push_back(r[0] + r[1] + r[2] - r[3]);
        row.residual = std::max(row.residual, std::fabs(r[5]));
        std::vector<double> magnitudes;
        for (int k = 0; k < 5; k++) magnitudes.push_back(std::fabs(r[k]));
        if (std::fabs(r[5]) > 1e-9 * std::max(gw::fsum(magnitudes), 1.0)) throw std::runtime_error(id + " failed the per-step balance tolerance");
    }
    row.head_m = heads[model.cells / 2 - 1];
    row.stored_m2 = model.storativity * width * gw::fsum(gain);
    row.entered_m2 = model.dt_day * gw::fsum(input);
    if (!(std::fabs(row.head_m - head_reference) <= head_limit && std::fabs(row.stored_m2 - STORAGE_REFERENCE) <= volume_limit
          && std::fabs(row.entered_m2 - STORAGE_REFERENCE) <= volume_limit))
        throw std::runtime_error(id + " failed its reference head or volume tolerance");
}

}  // namespace

// Time fresh in-memory solves of a workload's cases and check each result.
std::vector<Row> run_benchmark(const std::string& path) {
    char error[CJ_ERROR];
    long warmups, repetitions;
    const int cases = cj_count(path.c_str(), "cases", error);
    if (cases < 0 || cj_integer(path.c_str(), "warmups", &warmups, error) || cj_integer(path.c_str(), "repetitions", &repetitions, error))
        throw std::runtime_error(error);
    std::vector<Row> report;
    for (int index = 0; index < cases; index++) {
        const cj_case model = gw::load_study_case(path, "cases", index);
        Row row;
        row.id = model.id;
        gw::Solution solution;
        for (long run = 0; run < warmups + repetitions; run++) {
            const auto started = std::chrono::steady_clock::now();
            solution = gw::solve(model);
            const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
            if (run >= warmups) row.seconds.push_back(seconds);
        }
        check(model, solution, row);
        std::vector<double> sorted = row.seconds;
        std::sort(sorted.begin(), sorted.end());
        row.min = sorted.front();
        row.max = sorted.back();
        const size_t mid = sorted.size() / 2;
        row.median = sorted.size() % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2.0;
        report.push_back(row);
    }
    return report;
}

}  // namespace bench
