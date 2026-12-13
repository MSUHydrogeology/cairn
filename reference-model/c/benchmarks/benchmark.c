// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/utsname.h>
#include <time.h>
#include "benchmark.h"
#include "groundwater.h"

#define STORAGE_REFERENCE 0.0436176191392
#ifndef __VERSION__
#define __VERSION__ "unknown compiler"
#endif

/* The checked values of one solve: midpoint-adjacent head, stored water, integrated input and largest residual. */
typedef struct checked {
    double head_m, stored_m2, entered_m2, residual;
} checked;

static int check(const cj_case *model, const gw_solution *solution, checked *out, char *error) {
    double head_reference, head_limit, volume_limit;
    if (!strcmp(model->id, "bench-small")) { head_reference = 0.266529629940; head_limit = 0.005; volume_limit = 0.0004; }
    else if (!strcmp(model->id, "bench-large")) { head_reference = 0.263696260131; head_limit = 0.0015; volume_limit = 0.00012; }
    else { snprintf(error, CJ_ERROR, "%s has no reference", model->id); return -1; }
    const long cells = model->cells;
    const double *heads = gw_head(solution, model->steps);
    const double width = model->length_m / (double)cells;
    double change = 0.0, net = 0.0, residual = 0.0;
    for (long i = 0; i < cells; i++) change += heads[i] - model->initial_head_m;
    const double stored = model->storativity * width * change;
    int status = 0;
    for (long k = 0; k < model->steps; k++) {
        const double *r = solution->budget + 6 * k;
        net += r[0] + r[1] + r[2] - r[3];
        residual = fmax(residual, fabs(r[5]));
        if (fabs(r[5]) > 1e-9 * fmax(fabs(r[0]) + fabs(r[1]) + fabs(r[2]) + fabs(r[3]) + fabs(r[4]), 1.0)) status = -1;
    }
    const double entered = model->dt_day * net, head = heads[cells / 2 - 1];
    if (status) { snprintf(error, CJ_ERROR, "%s failed the per-step balance tolerance", model->id); return -1; }
    if (!(fabs(head - head_reference) <= head_limit && fabs(stored - STORAGE_REFERENCE) <= volume_limit
          && fabs(entered - STORAGE_REFERENCE) <= volume_limit)) {
        snprintf(error, CJ_ERROR, "%s failed its reference head or volume tolerance", model->id);
        return -1;
    }
    *out = (checked){head, stored, entered, residual};
    return 0;
}

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec + 1e-9 * (double)t.tv_nsec;
}

static int ascending(const void *a, const void *b) { return (*(const double *)a > *(const double *)b) - (*(const double *)a < *(const double *)b); }

/* The median of `count` values; sorts them in place. */
static double median(double *values, long count) {
    qsort(values, (size_t)count, sizeof(double), ascending);
    return count % 2 ? values[count / 2] : (values[count / 2 - 1] + values[count / 2]) / 2.0;
}

/* Write a JSON string. */
static void put_string(FILE *out, const char *text) {
    fputc('"', out);
    for (const unsigned char *c = (const unsigned char *)text; *c; c++) {
        if (*c == '"' || *c == '\\') fprintf(out, "\\%c", *c);
        else if (*c < 0x20) fprintf(out, "\\u%04x", *c);
        else fputc(*c, out);
    }
    fputc('"', out);
}

/* Solve and check every warm-up and timed run of one case and write its report object; 0 on success. */
static int run_case(const cj_case *model, long warmups, long repetitions, FILE *out, char *error) {
    double *seconds = malloc(sizeof(double) * 5 * (size_t)repetitions);
    if (!seconds) { snprintf(error, CJ_ERROR, "out of memory"); return -1; }
    double *phases = seconds + repetitions, *sorted = seconds + 4 * repetitions;  /* three phase columns, then scratch */
    checked last = {0};
    for (long run = 0; run < warmups + repetitions; run++) {
        gw_solution solution;
        char message[CJ_ERROR];
        const double started = now();
        if (gw_solve(model, &solution, message)) { snprintf(error, CJ_ERROR, "%s", message); free(seconds); return -1; }
        const double elapsed = now() - started;
        const int failed = check(model, &solution, &last, error);
        if (!failed && run >= warmups) {
            seconds[run - warmups] = elapsed;
            for (int k = 0; k < 3; k++) phases[k * repetitions + run - warmups] = solution.phase_seconds[k];
        }
        gw_free(&solution);
        if (failed) { free(seconds); return -1; }
    }
    fputs("    {\n      \"id\": ", out);
    put_string(out, model->id);
    fprintf(out, ",\n      \"cells\": %ld,\n      \"steps\": %ld,\n      \"wall_seconds\": [", model->cells, model->steps);
    for (long i = 0; i < repetitions; i++) fprintf(out, "%s%.17g", i ? ", " : "", seconds[i]);
    memcpy(sorted, seconds, sizeof(double) * (size_t)repetitions);
    const double middle = median(sorted, repetitions);
    fprintf(out, "],\n      \"median_seconds\": %.17g,\n      \"min_seconds\": %.17g,\n      \"max_seconds\": %.17g,\n",
            middle, sorted[0], sorted[repetitions - 1]);
    static const char *const names[3] = {"setup", "steps", "balance"};
    fputs("      \"phase_median_seconds\": {", out);
    for (int k = 0; k < 3; k++) fprintf(out, "%s\"%s\": %.17g", k ? ", " : "", names[k], median(phases + k * repetitions, repetitions));
    fprintf(out, "},\n      \"midpoint_left_head_m\": %.17g,\n      \"stored_volume_m2\": %.17g,\n"
                 "      \"integrated_input_m2\": %.17g,\n      \"max_balance_residual_m2_day\": %.17g\n    }",
            last.head_m, last.stored_m2, last.entered_m2, last.residual);
    free(seconds);
    return 0;
}

// Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
// Promises:
// - benchmark_report solves and checks every warm-up and timed run of each workload case (the per-step budget, the
//   head and two measures of stored water, outside the timed region) and returns NULL with a message when a check
//   fails or the workload file is invalid.
// - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine architecture
//   when none is given), the OS, the compiler as runtime, the revision, the schedule, and per case the wall time of
//   every timed run, their median, minimum and maximum, the median time of each solver phase (setup, steps, balance)
//   and the checked values of the last timed run.
char *benchmark_report(const char *path, const char *revision, const char *hardware, char *error) {
    long warmups, repetitions;
    const int cases = cj_count(path, "cases", error);
    if (cases < 0 || cj_integer(path, "warmups", &warmups, error) || cj_integer(path, "repetitions", &repetitions, error)) return NULL;
    if (warmups < 0 || repetitions < 1) {
        snprintf(error, CJ_ERROR, "the workload needs at least zero warm-ups and one repetition");
        return NULL;
    }
    struct utsname host;
    if (uname(&host)) { snprintf(error, CJ_ERROR, "the operating system name is unavailable"); return NULL; }
    char *text = NULL;
    size_t size = 0;
    FILE *out = open_memstream(&text, &size);
    if (!out) { snprintf(error, CJ_ERROR, "out of memory"); return NULL; }
    char os[2 * sizeof host.release + 2];
    snprintf(os, sizeof os, "%s %s", host.sysname, host.release);
    fputs("{\n  \"hardware\": ", out);
    put_string(out, hardware && *hardware ? hardware : host.machine);
    fputs(",\n  \"os\": ", out);
    put_string(out, os);
    fputs(",\n  \"runtime\": ", out);
    put_string(out, "C " __VERSION__);
    fputs(",\n  \"source_revision\": ", out);
    put_string(out, revision);
    fprintf(out, ",\n  \"warmups\": %ld,\n  \"repetitions\": %ld,\n  \"cases\": [\n", warmups, repetitions);
    int status = 0;
    for (int index = 0; index < cases && !status; index++) {
        cj_case model;
        status = cj_case_at(path, "cases", index, &model, error) || run_case(&model, warmups, repetitions, out, error);
        if (!status) fputs(index + 1 < cases ? ",\n" : "\n", out);
    }
    fputs("  ]\n}", out);
    fclose(out);
    if (status) { free(text); return NULL; }
    return text;
}
