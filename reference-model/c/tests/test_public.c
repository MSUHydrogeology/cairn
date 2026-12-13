// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Guards:
// - src/groundwater.c::gw_execute
// - src/groundwater.c::gw_write_tables
// - src/groundwater.c::make_directories
// - src/groundwater.c::refuse
// - src/groundwater.c::gw_write_svg
// - src/groundwater.c::escape
// - src/groundwater.c::exact_head
// - src/groundwater.c::numbers
// - src/groundwater.c::positive
// - src/groundwater.c::put_label
// - src/groundwater.c::put_line
// - src/groundwater.c::shown
// - src/groundwater.c::gw_text
// - src/groundwater.c::gw_solve
// - src/groundwater.c::within_balance
// - src/groundwater.c::gw_head
// - case-reader/case_json.c::cj_case_at
// - src/groundwater.h
// - case-reader/case_json.h
// - cases/demo.json
// Whole-file guard reasons:
// src/groundwater.h — computed-load
// case-reader/case_json.h — computed-load
// cases/demo.json — document
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "support.h"

// The whole text of a file, or NULL.
static char *slurp(const char *path) {
    FILE *file = fopen(path, "rb");
    if (!file) return NULL;
    fseek(file, 0, SEEK_END);
    long size = ftell(file);
    rewind(file);
    char *text = calloc((size_t)size + 1, 1);
    if (fread(text, 1, (size_t)size, file) != (size_t)size) { free(text); text = NULL; }
    fclose(file);
    return text;
}

static void remove_folder(const char *folder) {
    static const char *const names[] = {"heads.csv", "budget.csv", "heads.svg"};
    char path[1100];
    for (int i = 0; i < 3; i++) { snprintf(path, sizeof path, "%s/%s", folder, names[i]); unlink(path); }
    rmdir(folder);
}

static void scratch(char *folder, size_t size) {
    const char *base = getenv("TMPDIR");
    snprintf(folder, size, "%s/groundwater-XXXXXX", base && *base ? base : "/tmp");
    mkdtemp(folder);
}

CAIRN_CASE(demo_tables) {
    cj_case model;
    gw_solution solution;
    char folder[1024], path[1100], error[CJ_ERROR], line[512];
    SOLVE("demo.json", model, solution);
    scratch(folder, sizeof folder);
    REQUIRE(gw_write_tables(&model, &solution, folder, error) == GW_OK);
    snprintf(path, sizeof path, "%s/heads.csv", folder);
    FILE *heads = fopen(path, "r");
    REQUIRE(heads != NULL);
    REQUIRE(fgets(line, sizeof line, heads) != NULL);
    CAIRN_CHECK(!strcmp(line, "step,time_day,x_m,head_m\n"));
    long rows = 0;
    while (fgets(line, sizeof line, heads)) {
        const long step = strtol(line, NULL, 10);
        const char *time = strchr(line, ',') + 1, *x = strchr(time, ',') + 1, *head = strchr(x, ',') + 1;
        const int cell = (int)(rows % model.cells), index = (int)(rows / model.cells);
        CAIRN_CHECK(step == model.output_steps[index]);
        CAIRN_CHECK(fabs(strtod(time, NULL) - (double)step * model.dt_day) <= 1e-12);
        CAIRN_CHECK(fabs(strtod(x, NULL) - solution.x_m[cell]) <= 1e-12);
        CAIRN_CHECK(strtod(head, NULL) == gw_head(&solution, step)[cell]);
        rows++;
    }
    fclose(heads);
    CAIRN_CHECK(rows == (long)model.n_output * model.cells);
    snprintf(path, sizeof path, "%s/budget.csv", folder);
    FILE *budget = fopen(path, "r");
    REQUIRE(budget != NULL);
    REQUIRE(fgets(line, sizeof line, budget) != NULL);
    CAIRN_CHECK(!strcmp(line, "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day\n"));
    long step = 0;
    while (fgets(line, sizeof line, budget)) {
        step++;
        char *cursor = strchr(line, ',') + 1;
        CAIRN_CHECK(strtol(line, NULL, 10) == step);
        CAIRN_CHECK(fabs(strtod(cursor, NULL) - (double)step * model.dt_day) <= 1e-12);
        for (int k = 0; k < 6; k++) {
            cursor = strchr(cursor, ',') + 1;
            CAIRN_CHECK(strtod(cursor, NULL) == solution.budget[6 * (step - 1) + k]);
        }
    }
    fclose(budget);
    CAIRN_CHECK(step == model.steps);
    balance(&model, &solution);
    remove_folder(folder);
    gw_free(&solution);
}

// The value of ` name="..."` in a tag (copied into `out`), or 0 when the tag has no such attribute.
static int attribute(const char *tag, const char *name, char *out, size_t size) {
    char key[64];
    snprintf(key, sizeof key, " %s=\"", name);
    const char *start = strstr(tag, key);
    if (!start) return 0;
    start += strlen(key);
    const char *end = strchr(start, '"');
    snprintf(out, size, "%.*s", (int)(end - start), start);
    return 1;
}

// The polyline tag (up to its first `>`) with the given kind and step, copied into `out`.
static int find_curve(const char *svg, const char *kind, long step, char *out, size_t size) {
    char wanted[32], value[64];
    snprintf(wanted, sizeof wanted, "%ld", step);
    for (const char *tag = strstr(svg, "<polyline"); tag; tag = strstr(tag + 1, "<polyline")) {
        snprintf(out, size, "%.*s", (int)(strchr(tag, '>') - tag) < (int)size - 1 ? (int)(strchr(tag, '>') - tag) : (int)size - 1, tag);
        if (attribute(out, "data-kind", value, sizeof value) && !strcmp(value, kind)
            && attribute(out, "data-step", value, sizeof value) && !strcmp(value, wanted)) return 1;
    }
    return 0;
}

// Read whitespace- or comma-separated numbers from `text`; return how many.
static long numbers(const char *text, double *out, long limit) {
    long count = 0;
    char *end;
    for (const char *p = text; count < limit;) {
        double v = strtod(p, &end);
        if (end == p) break;
        out[count++] = v;
        p = end + (*end == ',' || *end == ' ');
    }
    return count;
}

CAIRN_CASE(demo_plot) {
    cj_case model;
    gw_solution solution;
    char folder[1024], path[1100], error[CJ_ERROR];
    SOLVE("demo.json", model, solution);
    scratch(folder, sizeof folder);
    snprintf(path, sizeof path, "%s/heads.svg", folder);
    REQUIRE(gw_write_svg(&model, &solution, path, error) == GW_OK);
    char *svg = slurp(path);
    REQUIRE(svg != NULL);
    const char *labels[] = {">Distance (m)</text>", ">Head (m)</text>", ">Time (days)</text>", ">Model, 0.025 days</text>",
                            ">Model, 0.05 days</text>", ">Model, 0.1 days</text>", ">Exact, 0.025 days</text>",
                            ">Exact, 0.05 days</text>", ">Exact, 0.1 days</text>"};
    for (size_t i = 0; i < sizeof labels / sizeof *labels; i++) CAIRN_CHECK(strstr(svg, labels[i]) != NULL);
    int tags = 0;
    for (const char *tag = strstr(svg, "<polyline"); tag; tag = strstr(tag + 1, "<polyline")) tags++;
    CAIRN_CHECK(tags == 6);
    const long steps[3] = {32, 64, 128};
    const double times[3] = {0.025, 0.05, 0.1}, pi = M_PI;
    for (int k = 0; k < 3; k++) {
        char modeled[20000], exact[20000], a[64], b[64];
        REQUIRE(find_curve(svg, "model", steps[k], modeled, sizeof modeled) && find_curve(svg, "exact", steps[k], exact, sizeof exact));
        CAIRN_CHECK(attribute(modeled, "stroke", a, sizeof a) && attribute(exact, "stroke", b, sizeof b) && !strcmp(a, b));
        CAIRN_CHECK(attribute(exact, "stroke-dasharray", a, sizeof a) && !attribute(modeled, "stroke-dasharray", a, sizeof a));
        static double xs[100], heads[100], expected[100], model_heads[100];
        char big[100000];
        CAIRN_CHECK(attribute(exact, "data-time-day", a, sizeof a) && strtod(a, NULL) == times[k]);
        REQUIRE(attribute(exact, "data-x-m", big, sizeof big));
        const long n = numbers(big, xs, 100);
        CAIRN_CHECK(n == model.cells + 2 && xs[0] == 0.0 && xs[n - 1] == 1.0);
        for (int i = 0; i < model.cells; i++) CAIRN_CHECK(xs[i + 1] == solution.x_m[i]);
        REQUIRE(attribute(modeled, "data-head-m", big, sizeof big));
        CAIRN_CHECK(numbers(big, model_heads, 100) == model.cells);
        CAIRN_CHECK(closeto(model_heads, gw_head(&solution, steps[k]), model.cells, 0.0));
        REQUIRE(attribute(exact, "data-head-m", big, sizeof big));
        CAIRN_CHECK(numbers(big, heads, 100) == n);
        for (long i = 0; i < n; i++) {
            double series = 0.0;
            for (int m = 1; m <= 16; m++) series += sin(m * pi * xs[i]) * exp(-times[k] * pow(m * pi, 2)) / m;
            expected[i] = 1.0 - xs[i] - 2.0 / pi * series;
        }
        CAIRN_CHECK(closeto(heads, expected, n, 1e-9));
        REQUIRE(attribute(exact, "points", big, sizeof big));
        static double points[200];
        CAIRN_CHECK(numbers(big, points, 200) == 2 * n);
        const double x0 = points[0], y1 = points[1], x1 = points[2 * n - 2], y0 = points[2 * n - 1];
        CAIRN_CHECK(x0 < x1 && y1 < y0);
        for (long i = 0; i < n; i++) {
            CAIRN_CHECK(fabs((points[2 * i] - x0) / (x1 - x0) - xs[i]) <= 1e-9);
            CAIRN_CHECK(fabs((points[2 * i + 1] - y0) / (y1 - y0) - expected[i]) <= 1e-9);
        }
    }
    free(svg);
    remove_folder(folder);
    gw_free(&solution);
}

// Write the demo case to `path` with the member `key` dropped (`quote` 0) or its value given as text (`quote` 1).
static int broken_demo(const char *path, const char *key, int quote) {
    char source[1200], name[64];
    case_path("demo.json", source, sizeof source);
    char *text = slurp(source);
    snprintf(name, sizeof name, "\"%s\":", key);
    char *at = text ? strstr(text, name) : NULL;
    FILE *file = at ? fopen(path, "w") : NULL;
    if (!file) { free(text); return 0; }
    char *start = at, *value = at + strlen(name) + 1;
    while (start > text && start[-1] != '\n') start--;
    if (quote) fprintf(file, "%.*s\"%.*s\"%s", (int)(value - text), text, (int)(strchr(value, ',') - value), value, strchr(value, ','));
    else fprintf(file, "%.*s%s", (int)(start - text), text, strchr(at, '\n') + 1);
    fclose(file);
    free(text);
    return 1;
}

CAIRN_CASE(invalid_cases) {
    cj_case model;
    gw_solution solution;
    char error[CJ_ERROR];
    REQUIRE(load_case("demo.json", &model) == 0);
    const cj_case demo = model;
    model.interface_m = 0.51;
    CAIRN_CHECK(gw_solve(&model, &solution, error) == GW_CASE);
    model = demo;
    model.n_output = 3;
    model.output_steps[0] = 0;
    model.output_steps[1] = 64;
    model.output_steps[2] = 64;
    CAIRN_CHECK(gw_solve(&model, &solution, error) == GW_CASE);
    model = demo;
    model.storativity = NAN;
    CAIRN_CHECK(gw_solve(&model, &solution, error) == GW_CASE);
    model = demo;
    model.dt_day = 1e308;
    model.steps = 2;
    model.n_output = 2;
    model.output_steps[1] = 2;
    model.left_value = 0.0;
    CAIRN_CHECK(gw_solve(&model, &solution, error) == GW_CASE);
    // The public run command refuses the same case before it creates its output directory.
    char folder[1024], path[1100], destination[1200];
    scratch(folder, sizeof folder);
    snprintf(path, sizeof path, "%s/overflow.json", folder);
    snprintf(destination, sizeof destination, "%s/outputs", folder);
    FILE *file = fopen(path, "w");
    REQUIRE(file != NULL);
    fputs("{\"id\":\"demo\",\"length_m\":1,\"cells\":32,\"thickness_m\":0.5,\"storativity\":0.125,\"interface_m\":0.5,"
          "\"k_left_m_day\":0.25,\"k_right_m_day\":0.25,\"initial_head_m\":0,\"left\":{\"kind\":\"head\",\"value\":0},"
          "\"right\":{\"kind\":\"head\",\"value\":0},\"recharge_m_day\":0,\"well\":{\"x_m\":0,\"extraction_m2_day\":0},"
          "\"dt_day\":1e308,\"steps\":2,\"output_steps\":[0,2]}\n", file);
    fclose(file);
    CAIRN_CHECK(gw_execute("run", path, destination, error) != GW_OK);
    CAIRN_CHECK(strstr(error, "final time") != NULL);
    CAIRN_CHECK(access(destination, F_OK) != 0);
    unlink(path);
    // The case reader refuses the demo case with a required field missing or a number given as text.
    const char *const keys[2] = {"dt_day", "steps"};
    for (int quote = 0; quote < 2; quote++) {
        snprintf(path, sizeof path, "%s/broken.json", folder);
        REQUIRE(broken_demo(path, keys[quote], quote));
        CAIRN_CHECK(cj_case_at(path, NULL, 0, &model, error) != 0 && strstr(error, keys[quote]) != NULL);
        unlink(path);
    }
    rmdir(folder);
}

CAIRN_CLOSE()
