# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Usage: Rscript benchmarks/groundwater_benchmark.R cases/benchmark.json REVISION [HARDWARE]

BENCHMARK_REFERENCES <- list("bench-small" = c(0.266529629940, 0.005, 0.0004),
                             "bench-large" = c(0.263696260131, 0.0015, 0.00012))
STORAGE_REFERENCE <- 0.0436176191392

.check_workload <- function(model, result) {
  reference <- BENCHMARK_REFERENCES[[model[["id"]]]]
  heads <- head_at(result, model[["steps"]])
  head <- heads[model[["cells"]] %/% 2]
  width <- model[["length_m"]] / model[["cells"]]
  stored <- model[["storativity"]] * width * sum(heads - model[["initial_head_m"]])
  b <- result$budget
  entered <- model[["dt_day"]] * sum(b[, 1] + b[, 2] + b[, 3] - b[, 4])
  for (step in seq_len(nrow(b))) {
    if (!(abs(b[step, 6]) <= 1e-9 * max(1, sum(abs(b[step, 1:5]))))) {
      stop(model[["id"]], " failed the per-step balance tolerance")
    }
  }
  if (!(abs(head - reference[1]) <= reference[2] && abs(stored - STORAGE_REFERENCE) <= reference[3] &&
        abs(entered - STORAGE_REFERENCE) <= reference[3])) {
    stop(model[["id"]], " failed its reference head or volume tolerance")
  }
  list(midpoint_left_head_m = head, stored_volume_m2 = stored, integrated_input_m2 = entered,
       max_balance_residual_m2_day = max(abs(b[, 6])))
}

# Time fresh in-memory solves of a workload's cases and check each result.
# Promises:
# - run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures of
#   stored water for each workload, outside the timed region.
# - It reports five wall times, their median and range and the median time of each solver phase
#   (setup, steps, balance) per workload; the command line adds the runtime and the supplied host details.
run_benchmark <- function(workload) {
  lapply(workload[["cases"]], function(model) {
    for (i in seq_len(workload[["warmups"]])) .check_workload(model, solve_groundwater(model))
    seconds <- numeric(0)
    phases <- NULL
    checked <- NULL
    for (i in seq_len(workload[["repetitions"]])) {
      started <- as.numeric(Sys.time())
      result <- solve_groundwater(model)
      seconds <- c(seconds, as.numeric(Sys.time()) - started)
      phases <- rbind(phases, result$phase_seconds)
      checked <- .check_workload(model, result)
    }
    c(list(id = model[["id"]], cells = model[["cells"]], steps = model[["steps"]], wall_seconds = seconds,
           median_seconds = median(seconds), min_seconds = min(seconds), max_seconds = max(seconds),
           phase_median_seconds = as.list(apply(phases, 2, median))), checked)
  })
}

if (sys.nframe() == 0L) {  # run as a script, not sourced
  arguments <- commandArgs(trailingOnly = TRUE)
  if (length(arguments) < 2L) {
    message("usage: Rscript benchmarks/groundwater_benchmark.R cases/benchmark.json REVISION [HARDWARE]")
    quit(status = 2)
  }
  here <- dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))
  source(file.path(here, "..", "R", "groundwater_solve.R"))
  workload <- load_case(arguments[1])
  profile <- Sys.getenv("GROUNDWATER_PROFILE")
  if (nzchar(profile)) Rprof(profile, interval = 0.001)
  cases <- run_benchmark(workload)
  if (nzchar(profile)) {
    Rprof(NULL)
    summary <- summaryRprof(profile)
    sink(paste0(profile, ".txt"))
    print(summary$by.self)
    print(summary$by.total)
    sink()
  }
  report <- list(hardware = if (length(arguments) >= 3L) arguments[3] else R.version$arch, os = R.version$os,
                 runtime = R.version.string, source_revision = arguments[2], warmups = workload[["warmups"]],
                 repetitions = workload[["repetitions"]], cases = cases)
  cat(jsonlite::toJSON(report, auto_unbox = TRUE, pretty = TRUE, digits = NA), "\n", sep = "")
}
