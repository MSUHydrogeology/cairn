// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Anthony Kendall and the Cairn contributors
#ifndef BENCHMARK_H
#define BENCHMARK_H

#include <string>

namespace bench {

// Time and check every workload of a benchmark file and return the SPEC.md report as JSON text; throws
// std::runtime_error when a check fails. An empty `hardware` reports the machine architecture.
std::string report(const std::string& path, const std::string& revision, const std::string& hardware);

}  // namespace bench

#endif
