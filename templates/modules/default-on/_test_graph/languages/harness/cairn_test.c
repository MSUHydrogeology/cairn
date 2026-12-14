// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
// Promises:
// - The harness writes the report in the line form native.parse_lines reads, to the path in CAIRN_REPORT: one
//   commit, runtime and file line, a plan line for every case before any case runs, one case line per case with
//   passed, failed or incomplete, and a closing end line.
// - A case with a failed check is failed; a skipped case is incomplete, with a skip line giving the first skip's
//   reason and line (- for none); the exit status is 1 when any case failed.
// - Without CAIRN_REPORT the harness writes nothing to a file and only prints the failures.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "cairn_test.h"

#define MAX_CASES 256

static struct { const char *name; void (*body)(void); } cases[MAX_CASES];
static int count;
static FILE *report;
static const char *test_name = "unknown";
static int failures, current_failed, current_skipped, cases_failed, skip_line;
static const char *current;
static char skip_reason[1024];
static clock_t started;

static const char *env(const char *name, const char *fallback) {
    const char *value = getenv(name);
    return value && *value ? value : fallback;
}

static void line(const char *kind, const char *a, const char *b, const char *c, const char *d, const char *e) {
    if (!report) return;
    fputs(kind, report);
    const char *fields[5] = {a, b, c, d, e};
    for (int i = 0; i < 5 && fields[i]; i++) { fputc('\t', report); fputs(fields[i], report); }
    fputc('\n', report);
    fflush(report);
}

void cairn_register(const char *name, void (*body)(void)) {
    if (count == MAX_CASES) { fputs("cairn_test: too many cases\n", stderr); exit(2); }
    cases[count].name = strdup(name);  // the caller (Fortran) may pass a temporary
    cases[count++].body = body;
}

int cairn_open(const char *origin, const char *version) {
    const char *path = getenv("CAIRN_REPORT");
    test_name = env("CAIRN_TEST", origin);
    report = path && *path ? fopen(path, "w") : NULL;
    if (path && *path && !report) { fputs("cairn_test: cannot open the report\n", stderr); return 2; }
    line("commit", env("CAIRN_COMMIT", "none"), NULL, NULL, NULL, NULL);
    line("runtime", env("CAIRN_RUNTIME", "none"), version, NULL, NULL, NULL);
    line("file", test_name, origin, NULL, NULL, NULL);
    for (int i = 0; i < count; i++) line("plan", test_name, cases[i].name, NULL, NULL, NULL);
    return 0;
}

void cairn_begin(const char *name) {
    current = strdup(name);
    current_failed = current_skipped = skip_line = 0;
    started = clock();
}

void cairn_end(void) {
    char seconds[40];
    snprintf(seconds, sizeof seconds, "%.9f", (double)(clock() - started) / CLOCKS_PER_SEC);
    const char *outcome = current_failed ? "failed" : current_skipped ? "incomplete" : "passed";
    if (current_failed) cases_failed++;
    line("case", test_name, current, outcome, seconds, NULL);
    if (current_skipped && !current_failed) {
        char where[24];
        snprintf(where, sizeof where, "%d", skip_line);
        line("skip", test_name, current, "skipped", skip_reason, skip_line > 0 ? where : "-");
    }
    current = NULL;
}

void cairn_check(int ok, const char *text, const char *file, int line_number) {
    if (ok) return;
    failures++;
    current_failed = 1;
    fprintf(stderr, "FAIL %s:%d: %s\n", file, line_number, text);
}

void cairn_skip(const char *why, int line_number) {
    if (!current_skipped) {  // the first skip of a case names it: printable text, "-" for none
        size_t n = 0;
        for (const char *c = why ? why : ""; *c && n + 1 < sizeof skip_reason; c++) {
            unsigned char ch = (unsigned char)*c;
            skip_reason[n++] = ch < 0x20 || ch == 0x7f ? ' ' : (char)ch;
        }
        while (n && skip_reason[n - 1] == ' ') n--;
        skip_reason[n] = '\0';
        if (!n) strcpy(skip_reason, "-");
        skip_line = line_number;
    }
    current_skipped = 1;
    fprintf(stderr, "SKIP %s: %s\n", current ? current : "?", why);
}

int cairn_close(void) {
    line("end", NULL, NULL, NULL, NULL, NULL);
    if (report) fclose(report);
    report = NULL;
    return cases_failed ? 1 : 0;
}

int cairn_run(const char *origin, const char *version) {
    int status = cairn_open(origin, version);
    if (status) return status;
    for (int i = 0; i < count; i++) {
        cairn_begin(cases[i].name);
        cases[i].body();
        cairn_end();
    }
    return cairn_close();
}
