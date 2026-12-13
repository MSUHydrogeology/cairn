// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
#include <stdio.h>
#include <string.h>
#include "benchmark.h"
#include "groundwater.h"

// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
//   directory.
// - The plot command writes the SVG with positive-time head profiles.
// - The benchmark command prints the checked wall times and phase medians of each workload.
int main(int argc, char **argv) {
    char error[CJ_ERROR] = "";
    if (argc >= 4 && !strcmp(argv[1], "benchmark")) {
        bench_row rows[4];
        int count = 0;
        if (run_benchmark(argv[2], rows, 4, &count, error)) { fprintf(stderr, "groundwater: %s\n", error); return 1; }
        for (int i = 0; i < count; i++) {
            printf("%s median %.6f min %.6f max %.6f seconds (%d runs); phases setup %.6f steps %.6f balance %.6f; revision %s; %s\n",
                   rows[i].id, rows[i].median, rows[i].min, rows[i].max, rows[i].repetitions, rows[i].phase_median[0],
                   rows[i].phase_median[1], rows[i].phase_median[2], argv[3], argc > 4 ? argv[4] : "hardware not given");
        }
        return 0;
    }
    if (argc != 4 || (strcmp(argv[1], "run") && strcmp(argv[1], "plot"))) {
        fputs("usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]\n", stderr);
        return 2;
    }
    const int status = gw_execute(argv[1], argv[2], argv[3], error);
    if (status) { fprintf(stderr, "groundwater: %s\n", error); return 1; }
    return 0;
}
