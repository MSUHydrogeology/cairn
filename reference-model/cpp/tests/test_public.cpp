// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/groundwater.cpp::gw.execute
// - src/groundwater.cpp::gw.write_tables
// - src/groundwater.cpp::gw.make_directories
// - src/groundwater.cpp::gw.open
// - src/groundwater.cpp::gw.write_svg
// - src/groundwater.cpp::gw.escape
// - src/groundwater.cpp::gw.exact_head
// - src/groundwater.cpp::gw.join
// - src/groundwater.cpp::gw.positive
// - src/groundwater.cpp::gw.shown
// - src/groundwater.cpp::gw.text
// - src/groundwater.cpp::gw.solve
// - src/groundwater.cpp::gw.within_balance
// - src/groundwater.cpp::gw.load_case
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/demo.json
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/demo.json — document
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <unistd.h>
#include "support.h"

namespace {

namespace fs = std::filesystem;

fs::path scratch() {
    const char* base = std::getenv("TMPDIR");
    std::string pattern = std::string(base && *base ? base : "/tmp") + "/groundwater-XXXXXX";
    return mkdtemp(pattern.data());
}

std::string slurp(const fs::path& path) {
    std::ifstream file(path);
    std::stringstream text;
    text << file.rdbuf();
    return text.str();
}

std::vector<std::vector<std::string>> rows(const fs::path& path) {
    std::vector<std::vector<std::string>> found;
    std::stringstream lines(slurp(path));
    for (std::string line; std::getline(lines, line);) {
        std::vector<std::string> fields;
        std::stringstream cells(line);
        for (std::string cell; std::getline(cells, cell, ',');) fields.push_back(cell);
        found.push_back(fields);
    }
    return found;
}

// The value of ` name="..."` in a tag, or an empty optional.
bool attribute(const std::string& tag, const std::string& name, std::string& value) {
    const std::string key = " " + name + "=\"";
    const size_t start = tag.find(key);
    if (start == std::string::npos) return false;
    value = tag.substr(start + key.size(), tag.find('"', start + key.size()) - start - key.size());
    return true;
}

std::vector<double> numbers(const std::string& text) {
    std::vector<double> found;
    std::stringstream stream(text);
    for (std::string token; stream >> token;) {
        std::replace(token.begin(), token.end(), ',', ' ');
        std::stringstream pieces(token);
        for (double v; pieces >> v;) found.push_back(v);
    }
    return found;
}

}  // namespace

CAIRN_CASE(demo_tables) {
    const cj_case model = load_case("demo.json");
    const gw::Solution solution = gw::solve(model);
    const fs::path out = scratch();
    gw::write_tables(model, solution, out.string());
    const auto heads = rows(out / "heads.csv"), budget = rows(out / "budget.csv");
    CAIRN_CHECK((heads[0] == std::vector<std::string>{"step", "time_day", "x_m", "head_m"}));
    CAIRN_CHECK((budget[0] == std::vector<std::string>{"step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day",
                                                       "well_out_m2_day", "storage_m2_day", "residual_m2_day"}));
    CAIRN_CHECK(static_cast<long>(heads.size()) - 1 == model.n_output * model.cells);
    CAIRN_CHECK(static_cast<long>(budget.size()) - 1 == model.steps);
    for (size_t i = 1; i < heads.size() && i - 1 < static_cast<size_t>(model.n_output * model.cells); i++) {
        const long step = model.output_steps[(i - 1) / model.cells];
        const size_t cell = (i - 1) % model.cells;
        CAIRN_CHECK(std::stol(heads[i][0]) == step);
        CAIRN_CHECK(std::fabs(std::stod(heads[i][1]) - static_cast<double>(step) * model.dt_day) <= 1e-12);
        CAIRN_CHECK(std::fabs(std::stod(heads[i][2]) - solution.x_m[cell]) <= 1e-12);
        CAIRN_CHECK(std::stod(heads[i][3]) == solution.heads.at(step)[cell]);
    }
    for (size_t i = 1; i < budget.size() && i - 1 < solution.budget.size(); i++) {
        CAIRN_CHECK(std::stol(budget[i][0]) == static_cast<long>(i));
        CAIRN_CHECK(std::fabs(std::stod(budget[i][1]) - static_cast<double>(i) * model.dt_day) <= 1e-12);
        for (size_t k = 0; k < 6; k++) CAIRN_CHECK(std::stod(budget[i][2 + k]) == solution.budget[i - 1][k]);
    }
    balance(model, solution);
    fs::remove_all(out);
}

CAIRN_CASE(demo_plot) {
    const cj_case model = load_case("demo.json");
    const gw::Solution solution = gw::solve(model);
    const fs::path out = scratch();
    gw::write_svg(model, solution, (out / "heads.svg").string());
    const std::string svg = slurp(out / "heads.svg");
    for (const char* label : {"Distance (m)", "Head (m)", "Time (days)"}) CAIRN_CHECK(svg.find(std::string(">") + label + "</text>") != std::string::npos);
    for (const char* kind : {"Model", "Exact"})
        for (const char* time : {"0.025", "0.05", "0.1"})
            CAIRN_CHECK(svg.find(std::string(">") + kind + ", " + time + " days</text>") != std::string::npos);
    std::vector<std::string> tags;
    for (size_t at = svg.find("<polyline"); at != std::string::npos; at = svg.find("<polyline", at + 1)) tags.push_back(svg.substr(at, svg.find('>', at) - at));
    CAIRN_CHECK(tags.size() == 6);
    auto find = [&](const std::string& kind, long step) {
        for (const auto& tag : tags) {
            std::string k, s;
            if (attribute(tag, "data-kind", k) && attribute(tag, "data-step", s) && k == kind && s == std::to_string(step)) return tag;
        }
        return std::string();
    };
    const double pi = M_PI;
    const std::vector<std::pair<long, double>> checks{{32, 0.025}, {64, 0.05}, {128, 0.1}};
    for (const auto& [step, time] : checks) {
        const std::string modeled = find("model", step), exact = find("exact", step);
        CAIRN_CHECK(!modeled.empty() && !exact.empty());
        if (modeled.empty() || exact.empty()) continue;
        std::string a, b;
        CAIRN_CHECK(attribute(modeled, "stroke", a) && attribute(exact, "stroke", b) && a == b);
        CAIRN_CHECK(attribute(exact, "stroke-dasharray", a) && !attribute(modeled, "stroke-dasharray", a));
        CAIRN_CHECK(attribute(exact, "data-time-day", a) && std::stod(a) == time);
        attribute(exact, "data-x-m", a);
        const auto xs = numbers(a);
        std::vector<double> expected_xs{0.0};
        expected_xs.insert(expected_xs.end(), solution.x_m.begin(), solution.x_m.end());
        expected_xs.push_back(1.0);
        CAIRN_CHECK(xs == expected_xs);
        attribute(modeled, "data-head-m", a);
        CAIRN_CHECK(numbers(a) == solution.heads.at(step));
        std::vector<double> expected;
        for (double x : xs) {
            double series = 0.0;
            for (int n = 1; n <= 16; n++) series += std::sin(n * pi * x) * std::exp(-time * std::pow(n * pi, 2)) / n;
            expected.push_back(1.0 - x - 2.0 / pi * series);
        }
        attribute(exact, "data-head-m", a);
        CAIRN_CHECK(closeto(numbers(a), expected, 1e-9));
        attribute(exact, "points", a);
        const auto points = numbers(a);
        CAIRN_CHECK(points.size() == 2 * xs.size());
        if (points.size() != 2 * xs.size()) continue;
        const double x0 = points[0], y1 = points[1], x1 = points[points.size() - 2], y0 = points.back();
        CAIRN_CHECK(x0 < x1 && y1 < y0);
        for (size_t i = 0; i < xs.size(); i++) {
            CAIRN_CHECK(std::fabs((points[2 * i] - x0) / (x1 - x0) - xs[i]) <= 1e-9);
            CAIRN_CHECK(std::fabs((points[2 * i + 1] - y0) / (y1 - y0) - expected[i]) <= 1e-9);
        }
    }
    fs::remove_all(out);
}

CAIRN_CASE(invalid_cases) {
    const cj_case demo = load_case("demo.json");
    auto refused = [](const cj_case& model) {
        try { gw::solve(model); } catch (const gw::CaseError&) { return true; } catch (...) {}
        return false;
    };
    cj_case model = demo;
    model.interface_m = 0.51;
    CAIRN_CHECK(refused(model));
    model = demo;
    model.n_output = 3;
    model.output_steps[1] = 64;
    model.output_steps[2] = 64;
    CAIRN_CHECK(refused(model));
    model = demo;
    model.storativity = NAN;
    CAIRN_CHECK(refused(model));
    model = demo;
    model.dt_day = 1e308;
    model.steps = 2;
    model.n_output = 2;
    model.output_steps[1] = 2;
    model.left_value = 0.0;
    CAIRN_CHECK(refused(model));
    // The public run command refuses the same case before it creates its output directory.
    const fs::path folder = scratch();
    std::ofstream(folder / "overflow.json")
        << "{\"id\":\"demo\",\"length_m\":1,\"cells\":32,\"thickness_m\":0.5,\"storativity\":0.125,\"interface_m\":0.5,"
           "\"k_left_m_day\":0.25,\"k_right_m_day\":0.25,\"initial_head_m\":0,\"left\":{\"kind\":\"head\",\"value\":0},"
           "\"right\":{\"kind\":\"head\",\"value\":0},\"recharge_m_day\":0,\"well\":{\"x_m\":0,\"extraction_m2_day\":0},"
           "\"dt_day\":1e308,\"steps\":2,\"output_steps\":[0,2]}\n";
    bool thrown = false;
    try {
        gw::execute("run", (folder / "overflow.json").string(), (folder / "outputs").string());
    } catch (const gw::CaseError& error) {
        thrown = std::string(error.what()).find("final time") != std::string::npos;
    }
    CAIRN_CHECK(thrown);
    CAIRN_CHECK(!fs::exists(folder / "outputs"));
    // The case reader refuses the demo case with a required field missing or a number given as text.
    const std::string text = slurp(case_path("demo.json"));
    for (const std::string key : {"dt_day", "steps"}) {
        std::string broken = text;
        const size_t at = broken.find("\"" + key + "\":"), value = at + key.size() + 4;
        if (key == "dt_day") broken.erase(broken.rfind('\n', at) + 1, broken.find('\n', at) - broken.rfind('\n', at));
        else broken.insert(broken.find(',', value), "\"").insert(value, "\"");
        std::ofstream(folder / "broken.json") << broken;
        thrown = false;
        try {
            gw::load_case((folder / "broken.json").string());
        } catch (const gw::IoError& error) {
            thrown = std::string(error.what()).find(key) != std::string::npos;
        }
        CAIRN_CHECK(thrown);
    }
    fs::remove_all(folder);
}

CAIRN_CLOSE()
