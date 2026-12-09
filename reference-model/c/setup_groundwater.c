// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - Find the shared case files in the standalone or Cairn source layout and load them.
#include <stdio.h>
#include <string.h>
#include "case_json.h"

// The folder of this file, taken from the path the compiler was given (the runner gives an absolute path).
static void here(char *out, size_t size) {
    snprintf(out, size, "%s", __FILE__);
    char *slash = strrchr(out, '/');
    if (slash) *slash = 0; else snprintf(out, size, ".");
}

// The path of a file below the shared cases folder: `cases` beside this file, else `../cases`.
void case_path(const char *relative, char *out, size_t size) {
    char folder[1024], probe[1100];
    here(folder, sizeof folder);
    snprintf(probe, sizeof probe, "%s/cases/demo.json", folder);
    FILE *file = fopen(probe, "r");
    if (file) fclose(file);
    snprintf(out, size, "%s/%s/%s", folder, file ? "cases" : "../cases", relative);
}

// The case at a path relative to the cases folder, for example `verification/series.json`.
int load_case(const char *relative, cj_case *out) {
    char path[1200], error[CJ_ERROR];
    case_path(relative, path, sizeof path);
    if (cj_case_at(path, NULL, 0, out, error)) { fprintf(stderr, "%s\n", error); return -1; }
    return 0;
}

// Case `index` of the array `key` of a study file below the cases folder.
int load_study_case(const char *relative, const char *key, int index, cj_case *out) {
    char path[1200], error[CJ_ERROR];
    case_path(relative, path, sizeof path);
    if (cj_case_at(path, key, index, out, error)) { fprintf(stderr, "%s\n", error); return -1; }
    return 0;
}
