# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - R/groundwater_run.R::groundwater_main
# - R/groundwater_run.R::write_tables
# - R/groundwater_plot.R::write_svg
# - R/groundwater_run.R::number_text
# - R/groundwater_solve.R::solve_groundwater
# - R/groundwater_solve.R::load_case
# - R/groundwater_solve.R::case_error
# - R/groundwater_solve.R::head_at
# - cases/demo.json
# - R/groundwater_plot.R::.profiles
# - R/groundwater_plot.R::.exact_head
# - R/groundwater_plot.R::.escape
# - R/groundwater_plot.R::.shown
# - R/groundwater_solve.R::.balance_error
# - R/groundwater_solve.R::.boundary
# - R/groundwater_solve.R::.field
# - R/groundwater_solve.R::.number
# - R/groundwater_solve.R::.whole
# - R/groundwater_solve.R::.within_balance
# Whole-file guard reasons:
# cases/demo.json — document
source("support.R", local = TRUE)

test_that("demo tables", {
  model <- read_case("demo.json")
  result <- solve_groundwater(model)
  out <- tempfile("tables-")
  on.exit(unlink(out, recursive = TRUE))
  write_tables(model, result, out)
  read_rows <- function(name) strsplit(readLines(file.path(out, name)), ",", fixed = TRUE)
  heads <- read_rows("heads.csv")
  budget <- read_rows("budget.csv")
  expect_equal(heads[[1]], c("step", "time_day", "x_m", "head_m"))
  expect_equal(budget[[1]], c("step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day",
                              "well_out_m2_day", "storage_m2_day", "residual_m2_day"))
  expect_equal(length(heads) - 1, length(model[["output_steps"]]) * model[["cells"]])
  expect_equal(length(budget) - 1, model[["steps"]])
  expect_true(all(is.finite(as.numeric(unlist(c(heads[-1], budget[-1]))))))
  steps <- unlist(model[["output_steps"]])
  for (i in seq_along(heads[-1])) {
    row <- heads[-1][[i]]
    step <- steps[(i - 1) %/% model[["cells"]] + 1]
    cell <- (i - 1) %% model[["cells"]] + 1
    expect_equal(as.numeric(row[1]), step)
    expect_true(abs(as.numeric(row[2]) - step * model[["dt_day"]]) <= 1e-12)
    expect_true(abs(as.numeric(row[3]) - result$x_m[cell]) <= 1e-12)
    expect_true(abs(as.numeric(row[4]) - head_at(result, step)[cell]) <= 1e-14)
  }
  for (i in seq_along(budget[-1])) {
    row <- budget[-1][[i]]
    expect_equal(as.numeric(row[1]), i)
    expect_true(abs(as.numeric(row[2]) - i * model[["dt_day"]]) <= 1e-12)
    expect_true(closeto(as.numeric(row[3:8]), as.vector(result$budget[i, ]), 1e-14 * max(1, abs(result$budget[i, ]))))
  }
  balance(model, result)
})

attribute <- function(tag, name) {
  found <- regmatches(tag, regexec(paste0(" ", name, "=\"([^\"]*)\""), tag))[[1]]
  if (length(found) == 0) NULL else found[2]
}

test_that("demo plot", {
  model <- read_case("demo.json")
  result <- solve_groundwater(model)
  path <- tempfile("heads-", fileext = ".svg")
  on.exit(unlink(path))
  write_svg(model, result, path)
  svg <- paste(readLines(path), collapse = "\n")
  texts <- regmatches(svg, gregexec("<text[^>]*>([^<]*)</text>", svg))[[1]]
  labels <- texts[2, ]
  for (label in c("Distance (m)", "Head (m)", "Time (days)")) expect_true(label %in% labels)
  for (kind in c("Model", "Exact")) {
    for (time in c(0.025, 0.05, 0.1)) expect_true(paste0(kind, ", ", format(time), " days") %in% labels)
  }
  tags <- regmatches(svg, gregexpr("<polyline[^>]*>", svg))[[1]]
  curves <- setNames(tags, vapply(tags, function(tag) {
    paste0(attribute(tag, "data-kind"), "/", attribute(tag, "data-step"))
  }, ""))
  expect_equal(length(curves), 6)
  numbers <- function(text) as.numeric(strsplit(text, " ", fixed = TRUE)[[1]])
  for (entry in list(c(32, 0.025), c(64, 0.05), c(128, 0.1))) {
    step <- entry[1]
    time <- entry[2]
    modeled <- curves[[paste0("model/", step)]]
    exact <- curves[[paste0("exact/", step)]]
    expect_equal(attribute(modeled, "stroke"), attribute(exact, "stroke"))
    expect_true(!is.null(attribute(exact, "stroke-dasharray")) && is.null(attribute(modeled, "stroke-dasharray")))
    expect_equal(as.numeric(attribute(exact, "data-time-day")), time)
    xs <- numbers(attribute(exact, "data-x-m"))
    expect_equal(xs, c(0, result$x_m, 1))
    expect_true(closeto(numbers(attribute(modeled, "data-head-m")), head_at(result, step), 1e-14))
    expected <- vapply(xs, function(x) {
      n <- 1:16
      1 - x - 2 / pi * sum(sin(n * pi * x) * exp(-time * (n * pi)^2) / n)
    }, numeric(1))
    expect_true(closeto(numbers(attribute(exact, "data-head-m")), expected, 1e-9))
    points <- lapply(strsplit(attribute(exact, "points"), " ", fixed = TRUE)[[1]], function(p) as.numeric(strsplit(p, ",")[[1]]))
    first <- points[[1]]
    last <- points[[length(points)]]
    x0 <- first[1]
    y1 <- first[2]
    x1 <- last[1]
    y0 <- last[2]
    expect_true(x0 < x1 && y1 < y0)
    px <- vapply(points, function(p) p[1], numeric(1))
    py <- vapply(points, function(p) p[2], numeric(1))
    expect_true(all(abs((px - x0) / (x1 - x0) - xs) <= 1e-9))
    expect_true(all(abs((py - y0) / (y1 - y0) - expected) <= 1e-9))
  }
})

test_that("invalid cases", {
  for (change in list(list("interface_m", 0.51), list("output_steps", list(0, 64, 64)), list("storativity", NaN))) {
    model <- read_case("demo.json")
    model[[change[[1]]]] <- change[[2]]
    expect_error(solve_groundwater(model), class = "case_error")
  }
  overflow <- read_case("demo.json")
  overflow[["dt_day"]] <- 1e308
  overflow[["steps"]] <- 2
  overflow[["output_steps"]] <- list(0, 2)
  overflow[["left"]][["value"]] <- 0
  expect_error(solve_groundwater(overflow), class = "case_error")
  # The public run command refuses the same case before it creates its output directory.
  path <- tempfile(fileext = ".json")
  destination <- tempfile("outputs-")
  on.exit(unlink(c(path, destination), recursive = TRUE))
  writeLines(jsonlite::toJSON(overflow, auto_unbox = TRUE, digits = NA), path)
  status <- suppressMessages(groundwater_main(c("run", path, destination)))
  expect_equal(status, 1L)
  expect_false(dir.exists(destination))
})
