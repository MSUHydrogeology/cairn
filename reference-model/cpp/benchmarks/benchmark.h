// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#ifndef BENCHMARK_H
#define BENCHMARK_H

#include <array>
#include <string>
#include <vector>

namespace bench {

struct Row {
    std::string id;
    std::vector<double> seconds;
    double min = 0, median = 0, max = 0, head_m = 0, stored_m2 = 0, entered_m2 = 0, residual = 0;
    std::array<double, 3> phase_median{};  // median wall seconds of setup, the time steps and the balance checks
};

// Time and check every workload of a benchmark file; throws std::runtime_error when a check fails.
std::vector<Row> run_benchmark(const std::string& path);

}  // namespace bench

#endif
