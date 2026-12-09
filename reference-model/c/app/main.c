// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
//   directory.
// - The plot command writes the SVG with positive-time head profiles.
// - The benchmark command prints the checked wall times of each workload.
// Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
#include <stdio.h>
#include <string.h>
#include "benchmark.h"
#include "groundwater.h"

int main(int argc, char **argv) {
    char error[CJ_ERROR] = "";
    if (argc >= 4 && !strcmp(argv[1], "benchmark")) {
        bench_row rows[4];
        int count = 0;
        if (run_benchmark(argv[2], rows, 4, &count, error)) { fprintf(stderr, "groundwater: %s\n", error); return 1; }
        for (int i = 0; i < count; i++) {
            printf("%s median %.6f min %.6f max %.6f seconds (%d runs); revision %s; %s\n", rows[i].id, rows[i].median, rows[i].min,
                   rows[i].max, rows[i].repetitions, argv[3], argc > 4 ? argv[4] : "hardware not given");
        }
        return 0;
    }
    if (argc != 4 || (strcmp(argv[1], "run") && strcmp(argv[1], "plot"))) {
        fputs("usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]\n", stderr);
        return 2;
    }
    cj_case model;
    gw_solution solution;
    int status = cj_case_at(argv[2], NULL, 0, &model, error) ? GW_IO : gw_solve(&model, &solution, error);
    if (!status) {
        status = !strcmp(argv[1], "run") ? gw_write_tables(&model, &solution, argv[3], error) : gw_write_svg(&model, &solution, argv[3], error);
        gw_free(&solution);
    }
    if (status) { fprintf(stderr, "groundwater: %s\n", error); return 1; }
    return 0;
}
