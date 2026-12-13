// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "benchmark.h"
#include "groundwater.h"

// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
//   directory.
// - The plot command writes the SVG with positive-time head profiles.
// - The benchmark command prints the SPEC.md benchmark report as JSON.
int main(int argc, char **argv) {
    char error[CJ_ERROR] = "";
    if (argc >= 4 && !strcmp(argv[1], "benchmark")) {
        char *report = benchmark_report(argv[2], argv[3], argc > 4 ? argv[4] : "", error);
        if (!report) { fprintf(stderr, "groundwater: %s\n", error); return 1; }
        puts(report);
        free(report);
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
