# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - R/groundwater_solve.R::solve_groundwater
# - R/groundwater_solve.R::fsum
# - cases/verification/refinement.json
# - R/groundwater_solve.R::.balance_error
# - R/groundwater_solve.R::.boundary
# - R/groundwater_solve.R::.field
# - R/groundwater_solve.R::.number
# - R/groundwater_solve.R::.whole
# - R/groundwater_solve.R::.within_balance
# Whole-file guard reasons:
# cases/verification/refinement.json — document
source("support.R", local = TRUE)

exact <- function(x) {
  k <- 1:16
  vapply(x, function(position) {
    1 - position - fsum(2 * sin(k * pi * position) * exp(-(k * pi)^2 * 0.1) / (k * pi))
  }, numeric(1))
}

errors <- function(trials) {
  vapply(trials, function(model) {
    result <- solve_groundwater(model)
    expect_true(abs(model[["steps"]] * model[["dt_day"]] - 0.1) <= 1e-12)
    heads <- head_at(result, model[["steps"]])
    expect_equal(length(heads), model[["cells"]])
    balance(model, result)
    max(abs(heads - exact(result$x_m)))
  }, numeric(1))
}

study <- function(name, expected, limits) {
  cases <- read_case("verification/refinement.json")[[name]]
  expect_equal(vapply(cases, function(entry) entry[["id"]], ""), paste0(name, "-", c(4, 8, 16)))
  found <- errors(cases)
  expect_true(all(abs(found - expected) <= 0.02 * expected))
  for (i in 1:2) expect_true(limits[1] <= found[i] / found[i + 1] && found[i] / found[i + 1] <= limits[2])
  found
}

test_that("space-4, space-8, space-16", {
  found <- study("space", c(0.0224828, 0.00530547, 0.00136912), c(3.5, 4.6))
  expect_true(found[length(found)] > 0.001)
})

test_that("time-4, time-8, time-16", {
  study("time", c(0.0352781, 0.0178109, 0.00894935), c(1.8, 2.2))
})
