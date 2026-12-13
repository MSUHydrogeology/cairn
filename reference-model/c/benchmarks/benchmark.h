/* SPDX-License-Identifier: MIT */
/* Copyright (c) 2026 Anthony Kendall and the Cairn contributors */
#ifndef BENCHMARK_H
#define BENCHMARK_H

#include "case_json.h"

/* Time and check every workload of a benchmark file and return the SPEC.md report as JSON text the caller frees;
   NULL with a message in `error` on failure. An empty `hardware` reports the machine architecture. */
char *benchmark_report(const char *path, const char *revision, const char *hardware, char *error);

#endif
