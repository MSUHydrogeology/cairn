# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

# True when every pair of values differs by at most `tolerance`.
# Promises:
# - closeto gives a tolerance check the test files share.
closeto <- function(actual, expected, tolerance) {
  length(actual) == length(expected) && all(abs(actual - expected) <= tolerance)
}

# The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude.
# Promises:
# - steady_limit gives a tolerance the test files share.
steady_limit <- function(model, expected) {
  512 * .Machine$double.eps * model[["cells"]] * max(1, abs(expected))
}

# Check each step's residual and the end-to-end storage balance of a solved case.
# Promises:
# - balance gives a tolerance check the test files share.
balance <- function(model, result) {
  b <- result$budget
  net <- b[, 1] + b[, 2] + b[, 3] - b[, 4]
  scale <- pmax(1, abs(b[, 1]) + abs(b[, 2]) + abs(b[, 3]) + abs(b[, 4]) + abs(b[, 5]))
  expect_true(all(abs(b[, 6] - (net - b[, 5])) <= 1e-12))
  expect_true(all(abs(b[, 6]) / scale <= 1e-9))
  final <- sprintf("%.0f", model[["steps"]])
  if (all(c("0", final) %in% names(result$heads))) {
    change <- model[["storativity"]] * (model[["length_m"]] / model[["cells"]]) *
      fsum(result$heads[[final]] - result$heads[["0"]])
    input <- model[["dt_day"]] * fsum(net)
    spread <- model[["dt_day"]] * fsum(abs(b[, 1:4]))
    expect_true(abs(change - input) <= 1e-9 * max(1, spread))
  }
}
