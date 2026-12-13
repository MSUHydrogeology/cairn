# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/groundwater_benchmark.R::benchmark_report
# - benchmarks/groundwater_benchmark.R::.run_case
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

# The report fields SPEC.md lists, top level and per case.
FIELDS <- c("hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
            "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds",
            "phase_median_seconds", "setup", "balance", "midpoint_left_head_m", "stored_volume_m2",
            "integrated_input_m2", "max_balance_residual_m2_day")

test_that("small and large workloads", {
  workload <- read_case("benchmark.json")
  text <- benchmark_report(workload, "test-revision", "test-hardware")
  keys <- regmatches(text, gregexpr('"(\\w+)"\\s*:', text, perl = TRUE))[[1]]
  expect_setequal(unique(sub('"(\\w+)"\\s*:', "\\1", keys, perl = TRUE)), FIELDS)
  report <- jsonlite::fromJSON(text, simplifyVector = FALSE)
  expect_true(all(nzchar(c(report$hardware, report$os, report$runtime))))
  expect_equal(vapply(report$cases, function(row) row$id, ""), c("bench-small", "bench-large"))
  for (row in report$cases) {
    seconds <- unlist(row$wall_seconds)
    expect_equal(length(seconds), workload[["repetitions"]])
    expect_true(all(is.finite(seconds) & seconds >= 0))
    expect_equal(row$min_seconds, min(seconds))
    expect_equal(row$max_seconds, max(seconds))
    expect_true(row$min_seconds <= row$median_seconds && row$median_seconds <= row$max_seconds)
    expect_equal(names(row$phase_median_seconds), c("setup", "steps", "balance"))
    expect_true(all(unlist(row$phase_median_seconds) >= 0))
  }
})
