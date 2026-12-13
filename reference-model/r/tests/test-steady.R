# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - R/groundwater_solve.R::solve_groundwater
# - R/groundwater_solve.R::fsum
# - cases/verification/series.json
# - cases/verification/recharge.json
# - cases/verification/mixed-pump.json
# - cases/verification/mirrored-pump.json
# - R/groundwater_solve.R::.balance_error
# - R/groundwater_solve.R::.boundary
# - R/groundwater_solve.R::.field
# - R/groundwater_solve.R::.number
# - R/groundwater_solve.R::.whole
# - R/groundwater_solve.R::.within_balance
# Whole-file guard reasons:
# cases/verification/series.json — document
# cases/verification/recharge.json — document
# cases/verification/mixed-pump.json — document
# cases/verification/mirrored-pump.json — document
source("support.R", local = TRUE)

final <- function(model, result) head_at(result, model[["steps"]])

test_that("series", {
  model <- read_case("verification/series.json")
  result <- solve_groundwater(model)
  heads <- final(model, result)
  expect_identical(result$x_m, 0.25 + 0.5 * (0:7))
  expected <- 4 - pmin(result$x_m, 1) - pmax(result$x_m - 1, 0) / 3
  head_limit <- steady_limit(model, expected)
  expect_true(closeto(heads, expected, head_limit))
  width <- model[["length_m"]] / model[["cells"]]
  slope <- diff(heads) / width
  slope_limit <- 2 * head_limit / width
  expect_true(closeto(slope[1], -1, slope_limit))
  expect_true(closeto(slope[3:length(slope)], rep(-1 / 3, 5), slope_limit))
  ends <- result$budget[nrow(result$budget), 1:2]
  expect_true(closeto(ends, c(1, -1), steady_limit(model, c(1, -1))))
  # The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
  expect_true(abs(24 / 23 - ends[1]) > steady_limit(model, c(1, -1)))
  balance(model, result)
})

test_that("equal-zones", {
  model <- read_case("verification/series.json")
  model[["k_right_m_day"]] <- model[["k_left_m_day"]]
  result <- solve_groundwater(model)
  expected <- 4 - result$x_m / 2
  expect_true(closeto(final(model, result), expected, steady_limit(model, expected)))
  expect_true(closeto(result$budget[nrow(result$budget), 1:2], c(0.5, -0.5), steady_limit(model, c(0.5, -0.5))))
  balance(model, result)
})

test_that("recharge", {
  model <- read_case("verification/recharge.json")
  result <- solve_groundwater(model)
  continuum <- 2 + 0.25 * result$x_m * (4 - result$x_m) / (2 * 2)
  offset <- 0.00390625
  expected <- continuum + offset
  limit <- steady_limit(model, expected)
  heads <- final(model, result)
  expect_true(closeto(heads, expected, limit))
  expect_true(closeto(heads - continuum, rep(offset, model[["cells"]]), limit))
  expect_true(closeto(result$budget[nrow(result$budget), 1:2], c(-0.5, -0.5), steady_limit(model, c(-0.5, -0.5))))
  balance(model, result)
})

test_that("mixed-pump and mirrored-pump", {
  model <- read_case("verification/mixed-pump.json")
  mirror <- read_case("verification/mirrored-pump.json")
  result <- solve_groundwater(model)
  mirrored <- solve_groundwater(mirror)
  expected <- 2 + 0.25 * (4 - result$x_m) / 2 + (0.5 - 0.25) * pmax(1.25 - result$x_m, 0) / 2
  limit <- steady_limit(model, expected)
  heads <- final(model, result)
  expect_true(closeto(heads, expected, limit))
  slope <- diff(heads) / (model[["length_m"]] / model[["cells"]])
  expect_true(closeto(slope[1:2], c(-0.25, -0.25), 4 * limit))
  expect_true(closeto(slope[3:length(slope)], rep(-0.125, 5), 4 * limit))
  expect_true(closeto(result$budget[nrow(result$budget), 1:5], c(0.5, -0.25, 0, 0.25, 0), steady_limit(model, c(0.5, -0.25))))
  for (step in c(1, 96)) {
    normal <- head_at(result, step)
    expect_true(closeto(head_at(mirrored, step), rev(normal), steady_limit(model, normal)))
    row <- result$budget[step, ]
    expect_true(closeto(mirrored$budget[step, ], c(row[2], row[1], row[3:6]), steady_limit(model, row)))
  }
  balance(model, result)
  balance(mirror, mirrored)
})

test_that("well-face", {
  model <- read_case("verification/mixed-pump.json")
  result <- solve_groundwater(model)
  moved <- model
  moved[["well"]][["x_m"]] <- 1
  face <- solve_groundwater(moved)
  expect_equal(face$steps, result$steps)
  expect_true(closeto(face$x_m, result$x_m, 1e-12))
  for (step in result$steps) expect_true(closeto(head_at(face, step), head_at(result, step), 1e-9))
  expect_true(closeto(face$budget, result$budget, 1e-8))
  balance(moved, face)

  # Decimal faces can fall on opposite sides of their intended face in binary64.
  for (variant_case in list(c(1, 0.3, 0.35, 0.299), c(0.2, 0.06, 0.07, 0.059))) {
    variant <- model
    variant[["cells"]] <- 10
    variant[["length_m"]] <- variant_case[1]
    variant[["interface_m"]] <- variant_case[1] / 2
    variant[["well"]][["x_m"]] <- variant_case[2]
    on_face <- solve_groundwater(variant)
    balance(variant, on_face)
    variant[["well"]][["x_m"]] <- variant_case[3]
    in_cell <- solve_groundwater(variant)
    for (step in on_face$steps) expect_true(closeto(head_at(in_cell, step), head_at(on_face, step), 1e-9))
    expect_true(closeto(in_cell$budget, on_face$budget, 1e-8))
    variant[["well"]][["x_m"]] <- variant_case[4]
    left <- solve_groundwater(variant)
    expect_true(max(abs(head_at(on_face, variant[["steps"]]) - head_at(left, variant[["steps"]]))) > 1e-9)
  }
})

test_that("closed-recharge", {
  model <- read_case("verification/recharge.json")
  model[["left"]] <- list(kind = "inflow", value = 0)
  model[["right"]] <- list(kind = "inflow", value = 0)
  model[["output_steps"]] <- as.list(0:model[["steps"]])
  result <- solve_groundwater(model)
  for (step in result$steps) {
    expected <- 2 + (0.25 / 0.125) * step * model[["dt_day"]]
    expect_true(closeto(head_at(result, step), rep(expected, model[["cells"]]), steady_limit(model, expected)))
  }
  for (row in seq_len(nrow(result$budget))) {
    expect_true(closeto(result$budget[row, 1:5], c(0, 0, 1, 0, 1), steady_limit(model, 1)))
  }
  balance(model, result)

  # At this datum the representable storage increments cannot match the source.
  huge <- model
  huge[["initial_head_m"]] <- 2^55
  huge[["storativity"]] <- 1
  huge[["output_steps"]] <- list(0, huge[["steps"]])
  expect_error(solve_groundwater(huge), class = "balance_error")
})
