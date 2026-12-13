// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]
#include <cstdio>
#include <exception>
#include <string>
#include "benchmark.h"
#include "groundwater.h"

// Promises:
// - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time before creating its output
//   directory.
// - The plot command writes the SVG with positive-time head profiles.
// - The benchmark command prints the checked wall times and phase medians of each workload.
int main(int argc, char** argv) {
    try {
        const std::string command = argc > 1 ? argv[1] : "";
        if (command == "benchmark" && argc >= 4) {
            for (const auto& row : bench::run_benchmark(argv[2]))
                std::printf("%s median %.6f min %.6f max %.6f seconds (%zu runs); phases setup %.6f steps %.6f balance %.6f;"
                            " revision %s; %s\n", row.id.c_str(), row.median, row.min, row.max, row.seconds.size(), row.phase_median[0],
                            row.phase_median[1], row.phase_median[2], argv[3], argc > 4 ? argv[4] : "hardware not given");
            return 0;
        }
        if (argc != 4 || (command != "run" && command != "plot")) {
            std::fputs("usage: groundwater run|plot case.json destination | groundwater benchmark benchmark.json REVISION [HARDWARE]\n", stderr);
            return 2;
        }
        gw::execute(command, argv[2], argv[3]);
        return 0;
    } catch (const std::exception& error) {
        std::fprintf(stderr, "groundwater: %s\n", error.what());
        return 1;
    }
}
