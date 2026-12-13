// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include "benchmark.h"

#include <sys/utsname.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <sstream>
#include <stdexcept>
#include <vector>
#include "groundwater.h"

namespace bench {

namespace {

constexpr double STORAGE_REFERENCE = 0.0436176191392;

// The checked values of one solve: midpoint-adjacent head, stored water, integrated input and largest residual.
struct Checked {
    double head_m = 0, stored_m2 = 0, entered_m2 = 0, residual = 0;
};

void check(const cj_case& model, const gw::Solution& solution, Checked& row) {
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

// A JSON number that reads back to the same double.
std::string number(double value) {
    char text[32];
    std::snprintf(text, sizeof text, "%.17g", value);
    return text;
}

// A JSON string.
std::string quoted(const std::string& text) {
    std::string out = "\"";
    for (unsigned char c : text) {
        if (c == '"' || c == '\\') { out += '\\'; out += static_cast<char>(c); }
        else if (c < 0x20) { char escape[8]; std::snprintf(escape, sizeof escape, "\\u%04x", c); out += escape; }
        else out += static_cast<char>(c);
    }
    return out + "\"";
}

// Solve and check every warm-up and timed run of one case and return its report object.
std::string run_case(const cj_case& model, long warmups, long repetitions) {
    std::vector<double> seconds;
    std::array<std::vector<double>, 3> phases;
    Checked last;
    for (long run = 0; run < warmups + repetitions; run++) {
        const auto started = std::chrono::steady_clock::now();
        const gw::Solution solution = gw::solve(model);
        const double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
        check(model, solution, last);
        if (run < warmups) continue;
        seconds.push_back(elapsed);
        for (size_t k = 0; k < 3; k++) phases[k].push_back(solution.phase_seconds[k]);
    }  // each solution is released here, after its timer stopped
    std::ostringstream out;
    out << "    {\n      \"id\": " << quoted(model.id) << ",\n      \"cells\": " << model.cells << ",\n      \"steps\": "
        << model.steps << ",\n      \"wall_seconds\": [";
    for (size_t i = 0; i < seconds.size(); i++) out << (i ? ", " : "") << number(seconds[i]);
    out << "],\n      \"median_seconds\": " << number(median(seconds))
        << ",\n      \"min_seconds\": " << number(*std::min_element(seconds.begin(), seconds.end()))
        << ",\n      \"max_seconds\": " << number(*std::max_element(seconds.begin(), seconds.end()))
        << ",\n      \"phase_median_seconds\": {\"setup\": " << number(median(phases[0])) << ", \"steps\": "
        << number(median(phases[1])) << ", \"balance\": " << number(median(phases[2]))
        << "},\n      \"midpoint_left_head_m\": " << number(last.head_m) << ",\n      \"stored_volume_m2\": "
        << number(last.stored_m2) << ",\n      \"integrated_input_m2\": " << number(last.entered_m2)
        << ",\n      \"max_balance_residual_m2_day\": " << number(last.residual) << "\n    }";
    return out.str();
}

}  // namespace

// Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
// Promises:
// - report solves and checks every warm-up and timed run of each workload case (the per-step budget, the head and
//   two measures of stored water, outside the timed region) and throws std::runtime_error when a check fails or the
//   workload file is invalid.
// - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine architecture
//   when none is given), the OS, the compiler as runtime, the revision, the schedule, and per case the wall time of
//   every timed run, their median, minimum and maximum, the median time of each solver phase (setup, steps, balance)
//   and the checked values of the last timed run.
std::string report(const std::string& path, const std::string& revision, const std::string& hardware) {
    char error[CJ_ERROR];
    long warmups, repetitions;
    const int cases = cj_count(path.c_str(), "cases", error);
    if (cases < 0 || cj_integer(path.c_str(), "warmups", &warmups, error) || cj_integer(path.c_str(), "repetitions", &repetitions, error))
        throw std::runtime_error(error);
    if (warmups < 0 || repetitions < 1) throw std::runtime_error("the workload needs at least zero warm-ups and one repetition");
    struct utsname host;
    if (uname(&host)) throw std::runtime_error("the operating system name is unavailable");
    std::ostringstream out;
    out << "{\n  \"hardware\": " << quoted(hardware.empty() ? host.machine : hardware)
        << ",\n  \"os\": " << quoted(std::string(host.sysname) + " " + host.release)
        << ",\n  \"runtime\": " << quoted("C++ " __VERSION__) << ",\n  \"source_revision\": " << quoted(revision)
        << ",\n  \"warmups\": " << warmups << ",\n  \"repetitions\": " << repetitions << ",\n  \"cases\": [\n";
    for (int index = 0; index < cases; index++)
        out << run_case(gw::load_study_case(path, "cases", index), warmups, repetitions) << (index + 1 < cases ? ",\n" : "\n");
    out << "  ]\n}";
    return out.str();
}

}  // namespace bench
