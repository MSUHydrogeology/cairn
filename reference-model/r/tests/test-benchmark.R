# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/groundwater_benchmark.R::run_benchmark
# - R/groundwater_solve.R::solve_groundwater
# - cases/benchmark.json
# - benchmarks/groundwater_benchmark.R
# - R/groundwater_solve.R::.balance_error
# - R/groundwater_solve.R::.boundary
# - R/groundwater_solve.R::.field
# - R/groundwater_solve.R::.number
# - R/groundwater_solve.R::.whole
# - R/groundwater_solve.R::.within_balance
# Whole-file guard reasons:
# cases/benchmark.json — document
# benchmarks/groundwater_benchmark.R — computed-load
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
    expect_equal(names(row$phase_median_seconds), c("setup", "steps", "balance"))
    expect_true(all(unlist(row$phase_median_seconds) >= 0))
  }
})
