# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - R/groundwater_solve.R::solve_groundwater
# - R/groundwater_solve.R::fsum
# - cases/validation/two-zone.json
# - cases/validation/observations.csv
# - R/groundwater_solve.R::.balance_error
# - R/groundwater_solve.R::.boundary
# - R/groundwater_solve.R::.field
# - R/groundwater_solve.R::.number
# - R/groundwater_solve.R::.whole
# - R/groundwater_solve.R::.within_balance
# Whole-file guard reasons:
# cases/validation/two-zone.json — document
# cases/validation/observations.csv — document
source("support.R", local = TRUE)

test_that("validation", {
  model <- read_case("validation/two-zone.json")
  result <- solve_groundwater(model)
  heads <- head_at(result, model[["steps"]])
  rows <- read.csv(case_path("validation", "observations.csv"), stringsAsFactors = FALSE)
  holdout <- rows[rows$split == "holdout", ]
  expect_equal(nrow(holdout), 6)
  errors <- vapply(seq_len(nrow(holdout)), function(i) {
    index <- which(result$x_m == holdout$x_m[i])
    expect_equal(length(index), 1)
    heads[index] - holdout$observed_head_m[i]
  }, numeric(1))
  rmse <- sqrt(sum(errors^2) / length(errors))
  expect_true(rmse <= 0.125)
  expect_true(abs(rmse - 0.0524402658411) <= 1e-9)
  balance(model, result)
})
