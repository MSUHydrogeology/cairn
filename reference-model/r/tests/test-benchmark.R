# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/groundwater_benchmark.R
# - R/groundwater_solve.R
# - cases/benchmark.json
# Whole-file guard reasons:
# - The benchmark, solve and frozen workload cases define this run.
source(file.path(PROJECT, "benchmarks", "groundwater_benchmark.R"), local = TRUE)

test_that("small and large workloads", {
  report <- run_benchmark(read_case("benchmark.json"))
  expect_equal(vapply(report, function(row) row$id, ""), c("bench-small", "bench-large"))
  for (row in report) {
    expect_equal(length(row$wall_seconds), 5)
    expect_true(all(is.finite(row$wall_seconds) & row$wall_seconds >= 0))
    expect_equal(row$min_seconds, min(row$wall_seconds))
    expect_equal(row$max_seconds, max(row$wall_seconds))
    expect_true(row$min_seconds <= row$median_seconds && row$median_seconds <= row$max_seconds)
  }
})
