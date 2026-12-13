// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - benchmarks/benchmark.cpp::bench.report
// - benchmarks/benchmark.cpp::bench.run_case
// - benchmarks/benchmark.cpp::bench.check
// - benchmarks/benchmark.cpp::bench.median
// - benchmarks/benchmark.cpp::bench.number
// - benchmarks/benchmark.cpp::bench.quoted
// - src/groundwater.cpp::gw.solve
// - src/groundwater.cpp::gw.positive
// - src/groundwater.cpp::gw.within_balance
// - benchmarks/benchmark.h
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/benchmark.json
// Whole-file guard reasons:
// benchmarks/benchmark.h — computed-load
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/benchmark.json — document
#include <cstdlib>
#include <regex>
#include <set>
#include <sstream>
#include "benchmark.h"
#include "support.h"

// The report fields SPEC.md lists, top level and per case.
static const std::set<std::string> FIELDS = {
    "hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
    "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds", "phase_median_seconds",
    "setup", "balance", "midpoint_left_head_m", "stored_volume_m2", "integrated_input_m2", "max_balance_residual_m2_day",
};

// The number just after the first "key": at or after `from` in `text`, and where it ends.
static double value_after(const std::string& text, size_t& from, const std::string& key) {
    const std::string pattern = "\"" + key + "\": ";
    from = text.find(pattern, from);
    if (from == std::string::npos) return NAN;
    from += pattern.size();
    return std::strtod(text.c_str() + from, nullptr);
}

CAIRN_CASE(small_and_large_workloads) {
    const std::string path = case_path("benchmark.json");
    char error[CJ_ERROR];
    long repetitions = 0;
    CAIRN_CHECK(cj_integer(path.c_str(), "repetitions", &repetitions, error) == 0);
    const std::string text = bench::report(path, "test-revision", "test-hardware");
    const std::regex key("\"(\\w+)\"\\s*:");
    std::set<std::string> names;
    for (auto it = std::sregex_iterator(text.begin(), text.end(), key); it != std::sregex_iterator(); ++it) names.insert((*it)[1]);
    CAIRN_CHECK(names == FIELDS);
    for (const char* name : {"hardware", "os", "runtime"}) {
        const size_t at = text.find("\"" + std::string(name) + "\": \"");
        CAIRN_CHECK(at != std::string::npos && text[at + std::string(name).size() + 5] != '"');
    }
    const size_t small = text.find("\"id\": \"bench-small\""), large = text.find("\"id\": \"bench-large\"");
    CAIRN_CHECK(small != std::string::npos && large != std::string::npos && small < large);
    int rows = 0;
    for (size_t row = text.find("\"wall_seconds\": ["); row != std::string::npos; row = text.find("\"wall_seconds\": [", row + 1), rows++) {
        const size_t open = text.find('[', row), close = text.find(']', row);
        std::vector<double> seconds;
        std::istringstream list(text.substr(open + 1, close - open - 1));
        for (std::string item; std::getline(list, item, ',');) seconds.push_back(std::strtod(item.c_str(), nullptr));
        CAIRN_CHECK(static_cast<long>(seconds.size()) == repetitions);
        for (double v : seconds) CAIRN_CHECK(std::isfinite(v) && v > 0.0);
        size_t at = close;
        const double median = value_after(text, at, "median_seconds");
        const double min = value_after(text, at, "min_seconds"), max = value_after(text, at, "max_seconds");
        CAIRN_CHECK(min == *std::min_element(seconds.begin(), seconds.end()));
        CAIRN_CHECK(max == *std::max_element(seconds.begin(), seconds.end()));
        CAIRN_CHECK(min <= median && median <= max);
        for (const char* phase : {"setup", "steps", "balance"}) {
            const double value = value_after(text, at, phase);
            CAIRN_CHECK(std::isfinite(value) && value >= 0.0);
        }
    }
    CAIRN_CHECK(rows == 2);
}

CAIRN_CLOSE()
