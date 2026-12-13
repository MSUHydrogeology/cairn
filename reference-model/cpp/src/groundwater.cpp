// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include "groundwater.h"

#include <algorithm>
#include <cerrno>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <fstream>
#include <sstream>
#include <sys/stat.h>

namespace gw {

namespace {

const double PI = 3.14159265358979323846;

[[noreturn]] void invalid(const std::string& message) { throw CaseError(message); }

bool positive(double v) { return std::isfinite(v) && v > 0.0; }

bool within_balance(double error, double scale) {
    return std::isfinite(error) && std::isfinite(scale) && std::fabs(error) <= 1e-9 * std::max(scale, 1.0);
}

std::vector<double> magnitudes(std::initializer_list<double> values) {
    std::vector<double> found;
    for (double v : values) found.push_back(std::fabs(v));
    return found;
}

}  // namespace

// Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.
// Promises:
// - fsum sums finite numbers by exact partials, so the total does not depend on term order.
double fsum(const std::vector<double>& values) {
    std::vector<double> partials;
    for (double x : values) {
        size_t kept = 0;
        for (double y : partials) {
            if (std::fabs(x) < std::fabs(y)) std::swap(x, y);
            const double high = x + y, low = y - (high - x);
            if (low != 0.0) partials[kept++] = low;
            x = high;
        }
        partials.resize(kept);
        partials.push_back(x);
    }
    double total = 0.0;
    for (double part : partials) total += part;
    return total;
}

// Use the SPEC.md fields of a case and return centers, requested heads and budget rates.
// Promises:
// - solve conserves water with backward Euler, half-cell fixed-head faces, series resistance at interfaces,
//   inward-signed end rates and one cell extraction.
// - The solution holds exactly the requested output steps. Each budget row has left, right, recharge, well, storage
//   and residual rates in order.
// - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule. The right end belongs
//   to the final cell.
// - An invalid case field, including overflow at the final time, throws CaseError and a failed balance throws
//   BalanceError.
Solution solve(const cj_case& m) {
    if (!m.id[0]) invalid("id must be a nonempty string");
    if (m.cells < 2) invalid("cells must be an integer of at least 2");
    if (m.steps < 1) invalid("steps must be an integer of at least 1");
    const long *const first = m.output_steps, *const last = m.output_steps + m.n_output;
    if (m.n_output < 1 || *std::min_element(first, last) < 0 || *std::max_element(first, last) > m.steps
        || std::adjacent_find(first, last, std::greater_equal<>{}) != last) invalid("output_steps must be increasing integers from zero through steps");
    for (double v : {m.length_m, m.dt_day, m.storativity, m.thickness_m, m.k_left_m_day, m.k_right_m_day})
        if (!positive(v)) invalid("a length, step, storage or conductivity field must be a positive finite number");
    if (!std::isfinite(static_cast<double>(m.steps) * m.dt_day)) invalid("final time (steps times dt_day) must be finite");
    for (double v : {m.initial_head_m, m.interface_m, m.recharge_m_day, m.left_value, m.right_value})
        if (!std::isfinite(v)) invalid("a head, rate or position field must be a finite number");

    const long n = m.cells;
    const double width = m.length_m / static_cast<double>(n), dt = m.dt_day;
    const double storage_per_m = m.storativity * width, storage = storage_per_m / dt;
    const double position = m.interface_m / width, rounded = std::nearbyint(position);
    if (!(0.0 < rounded && rounded < static_cast<double>(n) && std::fabs(position - rounded) <= 64.0 * EPSILON * static_cast<double>(n)))
        invalid("interface_m must be on an interior cell face");
    const long split = static_cast<long>(rounded);
    if (!(m.well_x_m >= 0.0 && m.well_x_m <= m.length_m && m.well_extraction_m2_day >= 0.0 && std::isfinite(m.well_extraction_m2_day)))
        invalid("well requires x_m within the domain and nonnegative extraction");
    double coordinate = (m.well_x_m / m.length_m) * static_cast<double>(n);
    const double nearest = std::nearbyint(coordinate);
    if (0.0 < nearest && nearest < static_cast<double>(n) && std::fabs(coordinate - nearest) <= 8.0 * EPSILON * std::max(std::fabs(coordinate), 1.0))
        coordinate = nearest;
    const long pumped = std::min(static_cast<long>(std::floor(coordinate)), n - 1);

    // Each cell's transmissivity, each interior face's conductance, and the diagonal and source of the linear system.
    std::vector<double> trans(n), face(n - 1), diagonal(n, storage), source(n, m.recharge_m_day * width);
    std::fill(trans.begin(), trans.begin() + split, m.thickness_m * m.k_left_m_day);
    std::fill(trans.begin() + split, trans.end(), m.thickness_m * m.k_right_m_day);
    for (long i = 0; i + 1 < n; i++) {
        face[i] = 1.0 / (width / (2.0 * trans[i]) + width / (2.0 * trans[i + 1]));
        diagonal[i] += face[i];
        diagonal[i + 1] += face[i];
    }
    source[pumped] -= m.well_extraction_m2_day;
    const long end_cell[2] = {0, n - 1};
    const bool fixed[2] = {m.left_is_head != 0, m.right_is_head != 0};
    const double value[2] = {m.left_value, m.right_value};
    double conductance[2];
    for (int side = 0; side < 2; side++) {
        conductance[side] = fixed[side] ? 2.0 * trans[end_cell[side]] / width : 0.0;
        diagonal[end_cell[side]] += conductance[side];
        source[end_cell[side]] += fixed[side] ? conductance[side] * value[side] : value[side];
    }
    // Thomas factorization for off-diagonal entries -face, reused at every step.
    std::vector<double> factor(n - 1);
    for (long i = 0; i + 1 < n; i++) {
        factor[i] = face[i] / diagonal[i];
        diagonal[i + 1] -= factor[i] * face[i];
    }

    Solution solution;
    solution.x_m.resize(n);
    for (long i = 0; i < n; i++) solution.x_m[i] = (static_cast<double>(i) + 0.5) * width;
    solution.steps.assign(m.output_steps, m.output_steps + m.n_output);
    auto wanted = [&](long step) { return std::binary_search(solution.steps.begin(), solution.steps.end(), step); };
    std::vector<double> head(n, m.initial_head_m), next(n), change(n);
    if (wanted(0)) solution.heads[0] = head;
    for (long step = 1; step <= m.steps; step++) {
        for (long i = 0; i < n; i++) next[i] = source[i] + storage * head[i];
        for (long i = 0; i + 1 < n; i++) next[i + 1] += factor[i] * next[i];
        next[n - 1] /= diagonal[n - 1];
        for (long i = n - 2; i >= 0; i--) next[i] = (next[i] + face[i] * next[i + 1]) / diagonal[i];
        double end[2];
        for (int side = 0; side < 2; side++)
            end[side] = conductance[side] == 0.0 ? value[side] : conductance[side] * (value[side] - next[end_cell[side]]);
        std::transform(next.begin(), next.end(), head.begin(), change.begin(), std::minus<>{});
        const double storage_rate = storage * fsum(change), recharge = m.recharge_m_day * m.length_m, pumping = m.well_extraction_m2_day;
        const double residual = fsum({end[0], end[1], recharge, -pumping, -storage_rate});
        if (!within_balance(residual, fsum(magnitudes({end[0], end[1], recharge, pumping, storage_rate}))))
            throw BalanceError("water balance failed at step " + std::to_string(step));
        solution.budget.push_back({end[0], end[1], recharge, pumping, storage_rate, residual});
        head = next;
        if (wanted(step)) solution.heads[step] = head;
    }
    std::vector<double> gain(n), input, scale;
    input.reserve(solution.budget.size());
    scale.reserve(solution.budget.size());
    std::transform(head.begin(), head.end(), gain.begin(), [&](double h) { return h - m.initial_head_m; });
    for (const auto& row : solution.budget) {
        input.push_back(row[0] + row[1] + row[2] - row[3]);
        scale.push_back(std::fabs(row[0]) + std::fabs(row[1]) + std::fabs(row[2]) + std::fabs(row[3]));
    }
    if (!within_balance(storage_per_m * fsum(gain) - dt * fsum(input), dt * fsum(scale)))
        throw BalanceError("water balance failed over the full run");
    return solution;
}

// Promises:
// - load_case reads one SPEC.md case file through the shared case reader and throws IoError with the reader's reason
//   when it refuses the file.
cj_case load_case(const std::string& path) { return load_study_case(path, "", 0); }

// Promises:
// - load_study_case reads case `index` of the array `key` of a study or workload file through the shared case reader
//   and throws IoError with the reader's reason when it refuses the file.
cj_case load_study_case(const std::string& path, const std::string& key, int index) {
    cj_case model;
    char error[CJ_ERROR];
    if (cj_case_at(path.c_str(), key.c_str(), index, &model, error)) throw IoError(error);
    return model;
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

// Promises:
// - text returns the shortest text that reads back as the same binary64 number (a whole number has no point).
std::string text(double value) {
    char out[40];
    for (int digits = 1; digits <= 17; digits++) {
        std::snprintf(out, sizeof out, "%.*g", digits, value);
        if (std::strtod(out, nullptr) == value) break;
    }
    return out;
}

namespace {

// `value` to `digits` significant digits, without trailing zeros.
std::string shown(double value, int digits) {
    char rounded[64];
    std::snprintf(rounded, sizeof rounded, "%.*e", digits - 1, value);
    return text(std::strtod(rounded, nullptr));
}

void make_directories(const std::string& path) {
    for (size_t at = path.find('/', 1); at != std::string::npos; at = path.find('/', at + 1)) mkdir(path.substr(0, at).c_str(), 0777);
    if (mkdir(path.c_str(), 0777) && errno != EEXIST) throw IoError(path + ": cannot create the directory");
}

std::ofstream open(const std::string& path) {
    std::ofstream file(path);
    if (!file) throw IoError(path + ": cannot be written");
    return file;
}

}  // namespace

// Promises:
// - write_tables writes the SPEC.md CSV tables at binary64 round-trip precision.
void write_tables(const cj_case& model, const Solution& solution, const std::string& directory) {
    make_directories(directory);
    std::ofstream heads = open(directory + "/heads.csv");
    heads << "step,time_day,x_m,head_m\n";
    for (long step : solution.steps)
        for (size_t i = 0; i < solution.x_m.size(); i++)
            heads << step << ',' << text(static_cast<double>(step) * model.dt_day) << ',' << text(solution.x_m[i]) << ','
                  << text(solution.heads.at(step)[i]) << '\n';
    std::ofstream budget = open(directory + "/budget.csv");
    budget << "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day\n";
    for (size_t index = 0; index < solution.budget.size(); index++) {
        const long step = static_cast<long>(index) + 1;
        budget << step << ',' << text(static_cast<double>(step) * model.dt_day);
        for (double rate : solution.budget[index]) budget << ',' << text(rate);
        budget << '\n';
    }
}

namespace {

struct Curve {
    long step;
    double time;
    bool exact;
    std::vector<double> xs, heads;
};

// The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement".
double exact_head(double x, double length, double time, double diffusivity, double left, double right) {
    const double u = x / length, tau = diffusivity * time / (length * length);
    std::vector<double> terms;
    for (int k = 1; k <= 16; k++) terms.push_back(2.0 * std::sin(k * PI * u) * std::exp(-std::pow(k * PI, 2) * tau) / (k * PI));
    return right + (left - right) * (1.0 - u - fsum(terms));
}

std::string escape(const std::string& content) {
    std::string out;
    for (char c : content) {
        if (c == '&') out += "&amp;";
        else if (c == '<') out += "&lt;";
        else if (c == '>') out += "&gt;";
        else if (c == '"') out += "&quot;";
        else out += c;
    }
    return out;
}

std::string join(const std::vector<double>& values) {
    std::string out;
    for (size_t i = 0; i < values.size(); i++) out += (i ? " " : "") + text(values[i]);
    return out;
}

}  // namespace

// Write the positive-time model profiles of a solved case to an SVG file.
// Promises:
// - write_svg writes the positive-time profiles with labeled exact overlays.
void write_svg(const cj_case& model, const Solution& solution, const std::string& path) {
    const double length = model.length_m, diffusivity = model.thickness_m * model.k_left_m_day / model.storativity;
    const bool reference = model.left_is_head && model.right_is_head && model.right_value == model.initial_head_m
        && model.k_left_m_day == model.k_right_m_day && model.recharge_m_day == 0.0 && model.well_extraction_m2_day == 0.0;
    std::vector<Curve> curves;
    for (long step : solution.steps) {
        if (step == 0) continue;
        const double time = static_cast<double>(step) * model.dt_day;
        curves.push_back({step, time, false, solution.x_m, solution.heads.at(step)});
        if (reference && diffusivity * time / (length * length) >= 0.025) {
            std::vector<double> xs{0.0};
            xs.insert(xs.end(), solution.x_m.begin(), solution.x_m.end());
            xs.push_back(length);
            std::vector<double> hs;
            for (double x : xs) hs.push_back(exact_head(x, length, time, diffusivity, model.left_value, model.right_value));
            curves.push_back({step, time, true, xs, hs});
        }
    }
    if (curves.empty()) invalid("the plot needs at least one positive output step");
    double low = INFINITY, high = -INFINITY;
    for (const auto& curve : curves)
        for (double h : curve.heads) { low = std::min(low, h); high = std::max(high, h); }
    const double pad = 0.05 * (high - low == 0.0 ? std::max(std::fabs(high), 1.0) : high - low);
    low -= pad;
    high += pad;
    const double left = 82.0, top = 42.0, width = 526.0, height = 300.0, bottom = top + height, legend = bottom + 84.0;
    auto sx = [&](double x) { return left + width * x / length; };
    auto sy = [&](double h) { return top + height * (high - h) / (high - low); };
    std::vector<std::string> out;
    auto line = [&](double x0, double y0, double x1, double y1, const std::string& color, const std::string& extra) {
        out.push_back("<line x1=\"" + text(x0) + "\" y1=\"" + text(y0) + "\" x2=\"" + text(x1) + "\" y2=\"" + text(y1)
                      + "\" stroke=\"" + color + "\"" + extra + "/>");
    };
    auto label = [&](double x, double y, const std::string& content, const std::string& attributes) {
        out.push_back("<text x=\"" + text(x) + "\" y=\"" + text(y) + "\"" + attributes + ">" + escape(content) + "</text>");
    };
    out.push_back("<title>" + escape(std::string("Groundwater head profiles, ") + model.id) + "</title>");
    out.push_back("<rect width=\"100%\" height=\"100%\" fill=\"white\"/>");
    for (int index = 0; index <= 4; index++) {
        const double fraction = index / 4.0, value = low + (high - low) * fraction;
        line(left, sy(value), left + width, sy(value), "#e2e8f0", "");
        label(left - 9.0, sy(value) + 4.0, shown(value, 3), " text-anchor=\"end\"");
        label(sx(length * fraction), bottom + 19.0, shown(length * fraction, 3), " text-anchor=\"middle\"");
    }
    line(left, top, left, bottom, "#334155", "");
    line(left, bottom, left + width, bottom, "#334155", "");
    label(345.0, bottom + 44.0, "Distance (m)", " text-anchor=\"middle\"");
    label(24.0, 192.0, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\"");
    label(left, legend - 20.0, "Time (days)", " font-weight=\"bold\"");
    const char* palette[] = {"#1251a0", "#a84515", "#137354", "#7e3987", "#57530d"};
    std::map<long, const char*> colors;
    for (size_t index = 0; index < curves.size(); index++) {
        const Curve& curve = curves[index];
        const char* next = palette[colors.size() % 5];
        const char* color = colors.emplace(curve.step, next).first->second;
        const std::string name = std::string(curve.exact ? "Exact" : "Model") + ", " + shown(curve.time, 6) + " days";
        const double row = legend + 23.0 * static_cast<double>(index);
        std::string points;
        for (size_t i = 0; i < curve.xs.size(); i++)
            points += (i ? " " : "") + shown(sx(curve.xs[i]), 12) + "," + shown(sy(curve.heads[i]), 12);
        const std::string dash = curve.exact ? " stroke-dasharray=\"6 4\"" : "";
        out.push_back("<polyline points=\"" + points + "\" fill=\"none\" stroke=\"" + color + "\" stroke-width=\"2\"" + dash
                      + " data-kind=\"" + (curve.exact ? "exact" : "model") + "\" data-step=\"" + std::to_string(curve.step)
                      + "\" data-time-day=\"" + text(curve.time) + "\" data-x-m=\"" + join(curve.xs) + "\" data-head-m=\""
                      + join(curve.heads) + "\"><title>" + escape(name) + "</title></polyline>");
        line(left, row - 4.0, left + 26.0, row - 4.0, color, dash);
        label(left + 36.0, row, name, "");
    }
    std::ofstream file = open(path);
    file << "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 "
         << text(legend + 24.0 * static_cast<double>(curves.size()))
         << "\" font-family=\"sans-serif\" font-size=\"13\" role=\"img\" aria-label=\"Groundwater head profiles\">\n";
    for (const auto& item : out) file << item << '\n';
    file << "</svg>\n";
}

// Promises:
// - execute runs the public run or plot command on a case file and writes nothing when the case is refused.
void execute(const std::string& command, const std::string& case_path, const std::string& destination) {
    const cj_case model = load_case(case_path);
    const Solution solution = solve(model);
    if (command == "run") write_tables(model, solution, destination);
    else write_svg(model, solution, destination);
}

}  // namespace gw
