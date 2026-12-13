// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include <errno.h>
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include "groundwater.h"

static int refuse(char *error, int status, const char *format, ...) {
    va_list arguments;
    va_start(arguments, format);
    vsnprintf(error, CJ_ERROR, format, arguments);
    va_end(arguments);
    return status;
}

// Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.
// Promises:
// - gw_fsum sums `count` finite numbers by exact partials, so the total does not depend on term order.
double gw_fsum(const double *values, long count) {
    double partials[64];
    int used = 0;
    for (long k = 0; k < count; k++) {
        double x = values[k];
        int kept = 0;
        for (int i = 0; i < used; i++) {
            double y = partials[i];
            if (fabs(x) < fabs(y)) { double swap = x; x = y; y = swap; }
            double high = x + y, low = y - (high - x);
            if (low != 0.0) partials[kept++] = low;
            x = high;
        }
        used = kept;
        partials[used++] = x;
    }
    double total = 0.0;
    for (int i = 0; i < used; i++) total += partials[i];
    return total;
}

static int within_balance(double error, double scale) {
    return isfinite(error) && isfinite(scale) && fabs(error) <= 1e-9 * fmax(scale, 1.0);
}

static int positive(double v) { return isfinite(v) && v > 0.0; }

// Promises:
// - gw_free releases the arrays of a solution and leaves it zeroed, so a second call is harmless.
void gw_free(gw_solution *solution) {
    free(solution->x_m);
    free(solution->heads);
    free(solution->budget);
    memset(solution, 0, sizeof *solution);
}

// Promises:
// - gw_head returns the heads at output step `step`, or NULL when it was not requested.
const double *gw_head(const gw_solution *solution, long step) {
    for (int i = 0; i < solution->n_output; i++)
        if (solution->output_steps[i] == step) return solution->heads + (long)i * solution->cells;
    return NULL;
}

// Use the SPEC.md fields of a case and return centers, requested heads and budget rates.
// Promises:
// - gw_solve conserves water with backward Euler, half-cell fixed-head faces, series resistance at interfaces,
//   inward-signed end rates and one cell extraction.
// - The solution holds exactly the requested output steps. Each budget row has left, right, recharge, well, storage
//   and residual rates in order.
// - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule. The right end belongs
//   to the final cell.
// - An invalid case field, including overflow at the final time, returns GW_CASE and a failed balance returns
//   GW_BALANCE.
int gw_solve(const cj_case *model, gw_solution *solution, char *error) {
    memset(solution, 0, sizeof *solution);
    if (!model->id[0]) return refuse(error, GW_CASE, "id must be a nonempty string");
    if (model->cells < 2) return refuse(error, GW_CASE, "cells must be an integer of at least 2");
    if (model->steps < 1) return refuse(error, GW_CASE, "steps must be an integer of at least 1");
    if (model->n_output < 1) return refuse(error, GW_CASE, "output_steps must be increasing integers from zero through steps");
    for (int i = 0; i < model->n_output; i++)
        if (model->output_steps[i] < 0 || model->output_steps[i] > model->steps || (i && model->output_steps[i] <= model->output_steps[i - 1]))
            return refuse(error, GW_CASE, "output_steps must be increasing integers from zero through steps");
    if (!positive(model->length_m) || !positive(model->dt_day) || !positive(model->storativity) || !positive(model->thickness_m)
        || !positive(model->k_left_m_day) || !positive(model->k_right_m_day))
        return refuse(error, GW_CASE, "a length, step, storage or conductivity field must be a positive finite number");
    if (!isfinite((double)model->steps * model->dt_day)) return refuse(error, GW_CASE, "final time (steps times dt_day) must be finite");
    if (!isfinite(model->initial_head_m) || !isfinite(model->interface_m) || !isfinite(model->recharge_m_day)
        || !isfinite(model->left_value) || !isfinite(model->right_value))
        return refuse(error, GW_CASE, "a head, rate or position field must be a finite number");

    const long count = model->cells, steps = model->steps;
    const double width = model->length_m / (double)count, dt = model->dt_day;
    const double storage_per_m = model->storativity * width, storage = storage_per_m / dt;
    const double left_t = model->thickness_m * model->k_left_m_day, right_t = model->thickness_m * model->k_right_m_day;
    const double face_position = model->interface_m / width, split_value = rint(face_position);
    if (!(0.0 < split_value && split_value < (double)count && fabs(face_position - split_value) <= 64.0 * GW_EPSILON * (double)count))
        return refuse(error, GW_CASE, "interface_m must be on an interior cell face");
    const long split = (long)split_value;
    if (!(model->well_x_m >= 0.0 && model->well_x_m <= model->length_m && model->well_extraction_m2_day >= 0.0
          && isfinite(model->well_extraction_m2_day)))
        return refuse(error, GW_CASE, "well requires x_m within the domain and nonnegative extraction");
    double coordinate = (model->well_x_m / model->length_m) * (double)count;
    const double nearest = rint(coordinate);
    if (0.0 < nearest && nearest < (double)count && fabs(coordinate - nearest) <= 8.0 * GW_EPSILON * fmax(fabs(coordinate), 1.0)) coordinate = nearest;
    long pumped = (long)floor(coordinate);
    if (pumped > count - 1) pumped = count - 1;

    double *work = malloc(sizeof(double) * (size_t)(7 * count));
    double *trans = work, *faces = work + count, *pivots = work + 2 * count, *factors = work + 3 * count,
           *source = work + 4 * count, *old = work + 5 * count, *fresh = work + 6 * count;
    solution->cells = (int)count;
    solution->steps = steps;
    solution->n_output = model->n_output;
    memcpy(solution->output_steps, model->output_steps, sizeof(long) * (size_t)model->n_output);
    solution->x_m = malloc(sizeof(double) * (size_t)count);
    solution->heads = malloc(sizeof(double) * (size_t)(count * model->n_output));
    solution->budget = malloc(sizeof(double) * (size_t)(6 * steps));
    if (!work || !solution->x_m || !solution->heads || !solution->budget) {
        free(work);
        gw_free(solution);
        return refuse(error, GW_IO, "out of memory");
    }

    for (long i = 0; i < count; i++) trans[i] = i < split ? left_t : right_t;
    for (long i = 0; i + 1 < count; i++) faces[i] = 1.0 / (width / (2.0 * trans[i]) + width / (2.0 * trans[i + 1]));
    for (long i = 0; i < count; i++) {
        pivots[i] = storage;
        source[i] = model->recharge_m_day * width;
    }
    for (long i = 0; i + 1 < count; i++) { pivots[i] += faces[i]; pivots[i + 1] += faces[i]; }
    source[pumped] -= model->well_extraction_m2_day;
    const long cell[2] = {0, count - 1};
    const int fixed[2] = {model->left_is_head, model->right_is_head};
    const double value[2] = {model->left_value, model->right_value};
    double conductance[2];
    for (int side = 0; side < 2; side++) {
        conductance[side] = fixed[side] ? 2.0 * trans[cell[side]] / width : 0.0;
        pivots[cell[side]] += conductance[side];
        source[cell[side]] += fixed[side] ? conductance[side] * value[side] : value[side];
    }
    // Thomas factorization for off-diagonal entries -faces, reused at every step.
    for (long i = 0; i + 1 < count; i++) {
        factors[i] = faces[i] / pivots[i];
        pivots[i + 1] -= factors[i] * faces[i];
    }
    for (long i = 0; i < count; i++) old[i] = model->initial_head_m;
    int next = 0, status = GW_OK;
    if (model->output_steps[0] == 0) { memcpy(solution->heads, old, sizeof(double) * (size_t)count); next = 1; }
    for (long step = 1; step <= steps && status == GW_OK; step++) {
        for (long i = 0; i < count; i++) fresh[i] = source[i] + storage * old[i];
        for (long i = 0; i + 1 < count; i++) fresh[i + 1] += factors[i] * fresh[i];
        fresh[count - 1] /= pivots[count - 1];
        for (long i = count - 2; i >= 0; i--) fresh[i] = (fresh[i] + faces[i] * fresh[i + 1]) / pivots[i];
        double end[2];
        for (int side = 0; side < 2; side++)
            end[side] = conductance[side] == 0.0 ? value[side] : conductance[side] * (value[side] - fresh[cell[side]]);
        for (long i = 0; i < count; i++) old[i] = fresh[i] - old[i];  // the head change, kept in `old` until it is replaced
        const double storage_rate = storage * gw_fsum(old, count);
        const double rates[5] = {end[0], end[1], model->recharge_m_day * model->length_m, model->well_extraction_m2_day, storage_rate};
        const double terms[5] = {end[0], end[1], rates[2], -rates[3], -storage_rate};
        const double residual = gw_fsum(terms, 5);
        double magnitudes[5];
        for (int i = 0; i < 5; i++) magnitudes[i] = fabs(rates[i]);
        if (!within_balance(residual, gw_fsum(magnitudes, 5))) {
            status = refuse(error, GW_BALANCE, "BalanceError: water balance failed at step %ld", step);
            break;
        }
        double *row = solution->budget + 6 * (step - 1);
        memcpy(row, rates, sizeof rates);
        row[5] = residual;
        memcpy(old, fresh, sizeof(double) * (size_t)count);
        if (next < model->n_output && model->output_steps[next] == step) {
            memcpy(solution->heads + (long)next * count, old, sizeof(double) * (size_t)count);
            next++;
        }
    }
    if (status == GW_OK) {
        double *change = work;  // the first work row is free again
        for (long i = 0; i < count; i++) change[i] = old[i] - model->initial_head_m;
        const double volume = storage_per_m * gw_fsum(change, count);
        double *net = malloc(sizeof(double) * (size_t)(2 * steps)), *scale = net + steps;
        if (!net) {
            free(work);
            gw_free(solution);
            return refuse(error, GW_IO, "out of memory");
        }
        for (long k = 0; k < steps; k++) {
            const double *row = solution->budget + 6 * k;
            net[k] = row[0] + row[1] + row[2] - row[3];
            scale[k] = fabs(row[0]) + fabs(row[1]) + fabs(row[2]) + fabs(row[3]);
        }
        if (!within_balance(volume - dt * gw_fsum(net, steps), dt * gw_fsum(scale, steps)))
            status = refuse(error, GW_BALANCE, "BalanceError: water balance failed over the full run");
        free(net);
    }
    if (status == GW_OK)
        for (long i = 0; i < count; i++) solution->x_m[i] = ((double)i + 0.5) * width;
    free(work);
    if (status != GW_OK) gw_free(solution);
    return status;
}

// ---------------------------------------------------------------------------
// Output
// ---------------------------------------------------------------------------

// Promises:
// - gw_text writes the shortest text that reads back as the same binary64 number (a whole number has no point).
void gw_text(double value, char *out, size_t size) {
    for (int digits = 1; digits <= 17; digits++) {
        snprintf(out, size, "%.*g", digits, value);
        if (strtod(out, NULL) == value) break;
    }
}

// `value` to `digits` significant digits, without trailing zeros.
static void shown(double value, int digits, char *out, size_t size) {
    char rounded[64];
    snprintf(rounded, sizeof rounded, "%.*e", digits - 1, value);
    gw_text(strtod(rounded, NULL), out, size);
}

static int make_directories(const char *path) {
    char copy[1024];
    snprintf(copy, sizeof copy, "%s", path);
    for (char *p = copy + 1; *p; p++)
        if (*p == '/') { *p = 0; if (mkdir(copy, 0777) && errno != EEXIST) return -1; *p = '/'; }
    return mkdir(copy, 0777) && errno != EEXIST ? -1 : 0;
}

// Promises:
// - gw_write_tables writes the SPEC.md CSV tables at binary64 round-trip precision.
int gw_write_tables(const cj_case *model, const gw_solution *solution, const char *directory, char *error) {
    if (make_directories(directory)) return refuse(error, GW_IO, "%s: cannot create the directory", directory);
    char path[1100], a[40], b[40], c[40];
    snprintf(path, sizeof path, "%s/heads.csv", directory);
    FILE *heads = fopen(path, "w");
    if (!heads) return refuse(error, GW_IO, "%s: cannot be written", path);
    fputs("step,time_day,x_m,head_m\n", heads);
    for (int n = 0; n < solution->n_output; n++)
        for (int i = 0; i < solution->cells; i++) {
            long step = solution->output_steps[n];
            gw_text((double)step * model->dt_day, a, sizeof a);
            gw_text(solution->x_m[i], b, sizeof b);
            gw_text(solution->heads[(long)n * solution->cells + i], c, sizeof c);
            fprintf(heads, "%ld,%s,%s,%s\n", step, a, b, c);
        }
    fclose(heads);
    snprintf(path, sizeof path, "%s/budget.csv", directory);
    FILE *budget = fopen(path, "w");
    if (!budget) return refuse(error, GW_IO, "%s: cannot be written", path);
    fputs("step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day\n", budget);
    for (long step = 1; step <= solution->steps; step++) {
        gw_text((double)step * model->dt_day, a, sizeof a);
        fprintf(budget, "%ld,%s", step, a);
        for (int k = 0; k < 6; k++) {
            gw_text(solution->budget[6 * (step - 1) + k], a, sizeof a);
            fprintf(budget, ",%s", a);
        }
        fputc('\n', budget);
    }
    fclose(budget);
    return GW_OK;
}

typedef struct { long step; double time; int exact; int n; double *xs, *heads; } curve;

// The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement".
static double exact_head(double x, double length, double time, double diffusivity, double left, double right) {
    const double u = x / length, tau = diffusivity * time / (length * length), pi = 3.14159265358979323846;
    double terms[16];
    for (int k = 1; k <= 16; k++)
        terms[k - 1] = 2.0 * sin(k * pi * u) * exp(-pow(k * pi, 2) * tau) / (k * pi);
    return right + (left - right) * (1.0 - u - gw_fsum(terms, 16));
}

static void escape(FILE *out, const char *content) {
    for (const char *p = content; *p; p++)
        switch (*p) {
            case '&': fputs("&amp;", out); break;
            case '<': fputs("&lt;", out); break;
            case '>': fputs("&gt;", out); break;
            case '"': fputs("&quot;", out); break;
            default: fputc(*p, out);
        }
}

static void numbers(FILE *out, const double *values, int n) {
    char t[40];
    for (int i = 0; i < n; i++) { gw_text(values[i], t, sizeof t); fprintf(out, i ? " %s" : "%s", t); }
}

static void put_line(FILE *out, double x0, double y0, double x1, double y1, const char *color, const char *extra) {
    char a[40], b[40], c[40], d[40];
    gw_text(x0, a, sizeof a); gw_text(y0, b, sizeof b); gw_text(x1, c, sizeof c); gw_text(y1, d, sizeof d);
    fprintf(out, "<line x1=\"%s\" y1=\"%s\" x2=\"%s\" y2=\"%s\" stroke=\"%s\"%s/>\n", a, b, c, d, color, extra);
}

static void put_label(FILE *out, double x, double y, const char *content, const char *attributes) {
    char a[40], b[40];
    gw_text(x, a, sizeof a); gw_text(y, b, sizeof b);
    fprintf(out, "<text x=\"%s\" y=\"%s\"%s>", a, b, attributes);
    escape(out, content);
    fputs("</text>\n", out);
}

// Write the positive-time model profiles of a solved case to an SVG file.
// Promises:
// - gw_write_svg writes the positive-time profiles with labeled exact overlays.
int gw_write_svg(const cj_case *model, const gw_solution *solution, const char *path, char *error) {
    const double length = model->length_m, diffusivity = model->thickness_m * model->k_left_m_day / model->storativity;
    const int reference = model->left_is_head && model->right_is_head && model->right_value == model->initial_head_m
        && model->k_left_m_day == model->k_right_m_day && model->recharge_m_day == 0.0 && model->well_extraction_m2_day == 0.0;
    curve curves[2 * CJ_MAX_STEPS];
    int n = 0;
    for (int index = 0; index < solution->n_output; index++) {
        const long step = solution->output_steps[index];
        if (step == 0) continue;
        const double time = (double)step * model->dt_day;
        curves[n++] = (curve){step, time, 0, solution->cells, solution->x_m, solution->heads + (long)index * solution->cells};
        if (reference && diffusivity * time / (length * length) >= 0.025) {
            const int m = solution->cells + 2;
            double *xs = malloc(sizeof(double) * (size_t)(2 * m)), *hs = xs + m;
            xs[0] = 0.0;
            memcpy(xs + 1, solution->x_m, sizeof(double) * (size_t)solution->cells);
            xs[m - 1] = length;
            for (int i = 0; i < m; i++) hs[i] = exact_head(xs[i], length, time, diffusivity, model->left_value, model->right_value);
            curves[n++] = (curve){step, time, 1, m, xs, hs};
        }
    }
    if (!n) return refuse(error, GW_CASE, "the plot needs at least one positive output step");
    double low = INFINITY, high = -INFINITY;
    for (int c = 0; c < n; c++)
        for (int i = 0; i < curves[c].n; i++) { low = fmin(low, curves[c].heads[i]); high = fmax(high, curves[c].heads[i]); }
    const double pad = 0.05 * (high - low == 0.0 ? fmax(fabs(high), 1.0) : high - low);
    low -= pad;
    high += pad;
    const double left = 82.0, top = 42.0, width = 526.0, height = 300.0, bottom = top + height, legend = bottom + 84.0;
    FILE *out = fopen(path, "w");
    if (!out) return refuse(error, GW_IO, "%s: cannot be written", path);
    char a[64], b[64], c[64];
    fputs("<?xml version=\"1.0\" encoding=\"utf-8\"?>\n", out);
    gw_text(legend + 24.0 * n, a, sizeof a);
    fprintf(out, "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 %s\" font-family=\"sans-serif\" font-size=\"13\" role=\"img\" aria-label=\"Groundwater head profiles\">\n", a);
    fputs("<title>Groundwater head profiles, ", out);
    escape(out, model->id);
    fputs("</title>\n<rect width=\"100%\" height=\"100%\" fill=\"white\"/>\n", out);
    for (int index = 0; index <= 4; index++) {
        const double fraction = index / 4.0, value = low + (high - low) * fraction, sy = top + height * (high - value) / (high - low);
        put_line(out, left, sy, left + width, sy, "#e2e8f0", "");
        shown(value, 3, a, sizeof a);
        put_label(out, left - 9.0, sy + 4.0, a, " text-anchor=\"end\"");
        shown(length * fraction, 3, a, sizeof a);
        put_label(out, left + width * fraction, bottom + 19.0, a, " text-anchor=\"middle\"");
    }
    put_line(out, left, top, left, bottom, "#334155", "");
    put_line(out, left, bottom, left + width, bottom, "#334155", "");
    put_label(out, 345.0, bottom + 44.0, "Distance (m)", " text-anchor=\"middle\"");
    put_label(out, 24.0, 192.0, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\"");
    put_label(out, left, legend - 20.0, "Time (days)", " font-weight=\"bold\"");
    static const char *const palette[] = {"#1251a0", "#a84515", "#137354", "#7e3987", "#57530d"};
    long seen[CJ_MAX_STEPS];
    int known = 0;
    for (int index = 0; index < n; index++) {
        const curve *k = &curves[index];
        int slot = -1;
        for (int j = 0; j < known; j++) if (seen[j] == k->step) slot = j;
        if (slot < 0) { slot = known; seen[known++] = k->step; }
        const char *color = palette[slot % 5], *dash = k->exact ? " stroke-dasharray=\"6 4\"" : "";
        const double row = legend + 23.0 * index;
        char name[96];
        shown(k->time, 6, a, sizeof a);
        snprintf(name, sizeof name, "%s, %s days", k->exact ? "Exact" : "Model", a);
        fputs("<polyline points=\"", out);
        for (int i = 0; i < k->n; i++) {
            shown(left + width * k->xs[i] / length, 12, a, sizeof a);
            shown(top + height * (high - k->heads[i]) / (high - low), 12, b, sizeof b);
            fprintf(out, i ? " %s,%s" : "%s,%s", a, b);
        }
        gw_text(k->time, c, sizeof c);
        fprintf(out, "\" fill=\"none\" stroke=\"%s\" stroke-width=\"2\"%s data-kind=\"%s\" data-step=\"%ld\" data-time-day=\"%s\" data-x-m=\"",
                color, dash, k->exact ? "exact" : "model", k->step, c);
        numbers(out, k->xs, k->n);
        fputs("\" data-head-m=\"", out);
        numbers(out, k->heads, k->n);
        fputs("\"><title>", out);
        escape(out, name);
        fputs("</title></polyline>\n", out);
        put_line(out, left, row - 4.0, left + 26.0, row - 4.0, color, dash);
        put_label(out, left + 36.0, row, name, "");
        if (k->exact) free(k->xs);
    }
    fputs("</svg>\n", out);
    fclose(out);
    return GW_OK;
}

// Promises:
// - gw_execute runs the public run or plot command on a case file and writes nothing when the case is refused.
int gw_execute(const char *command, const char *case_path, const char *destination, char *error) {
    cj_case model;
    gw_solution solution;
    int status = cj_case_at(case_path, NULL, 0, &model, error) ? GW_IO : gw_solve(&model, &solution, error);
    if (!status) {
        status = !strcmp(command, "run") ? gw_write_tables(&model, &solution, destination, error)
                                         : gw_write_svg(&model, &solution, destination, error);
        gw_free(&solution);
    }
    return status;
}
