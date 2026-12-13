// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include "benchmark.h"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <numeric>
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
    double gain = 0.0, input = 0.0;
    for (double h : heads) gain += h - model.initial_head_m;
    row.residual = 0.0;
    for (const auto& r : solution.budget) {
        input += r[0] + r[1] + r[2] - r[3];
        row.residual = std::max(row.residual, std::fabs(r[5]));
        const double magnitude = std::fabs(r[0]) + std::fabs(r[1]) + std::fabs(r[2]) + std::fabs(r[3]) + std::fabs(r[4]);
        if (std::fabs(r[5]) > 1e-9 * std::max(magnitude, 1.0)) throw std::runtime_error(id + " failed the per-step balance tolerance");
    }
    row.head_m = heads[model.cells / 2 - 1];
    row.stored_m2 = model.storativity * width * gain;
    row.entered_m2 = model.dt_day * input;
    if (!(std::fabs(row.head_m - head_reference) <= head_limit && std::fabs(row.stored_m2 - STORAGE_REFERENCE) <= volume_limit
          && std::fabs(row.entered_m2 - STORAGE_REFERENCE) <= volume_limit))
        throw std::runtime_error(id + " failed its reference head or volume tolerance");
}

double median(std::vector<double> values) {
    std::sort(values.begin(), values.end());
    const size_t mid = values.size() / 2;
    return values.size() % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2.0;
}

}  // namespace

// Time fresh in-memory solves of a workload's cases and check each result.
// Promises:
// - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures of stored water for each
//   workload, outside the timed region.
// - It reports five wall times, their median and range and the median time of each solver phase (setup, steps,
//   balance) per workload; the command line adds the runtime and the supplied host details.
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
        std::array<std::vector<double>, 3> phases;
        for (long run = 0; run < warmups + repetitions; run++) {
            const auto started = std::chrono::steady_clock::now();
            solution = gw::solve(model);
            const double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
            if (run < warmups) continue;
            row.seconds.push_back(seconds);
            for (size_t k = 0; k < 3; k++) phases[k].push_back(solution.phase_seconds[k]);
        }
        check(model, solution, row);
        row.min = *std::min_element(row.seconds.begin(), row.seconds.end());
        row.max = *std::max_element(row.seconds.begin(), row.seconds.end());
        row.median = median(row.seconds);
        for (size_t k = 0; k < 3; k++) row.phase_median[k] = median(phases[k]);
        report.push_back(row);
    }
    return report;
}

}  // namespace bench
