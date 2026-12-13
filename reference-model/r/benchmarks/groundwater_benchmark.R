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

.run_case <- function(model, warmups, repetitions) {
  for (i in seq_len(warmups)) .check_workload(model, solve_groundwater(model))
  seconds <- numeric(0)
  phases <- NULL
  checked <- NULL
  for (i in seq_len(repetitions)) {
    result <- NULL  # release the previous run's result before the timer starts
    started <- as.numeric(Sys.time())
    result <- solve_groundwater(model)
    seconds <- c(seconds, as.numeric(Sys.time()) - started)
    phases <- rbind(phases, result$phase_seconds)
    checked <- .check_workload(model, result)
  }
  c(list(id = model[["id"]], cells = model[["cells"]], steps = model[["steps"]], wall_seconds = I(seconds),
         median_seconds = median(seconds), min_seconds = min(seconds), max_seconds = max(seconds),
         phase_median_seconds = as.list(apply(phases, 2, median))), checked)
}

# Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.
# Promises:
# - benchmark_report solves and checks every warm-up and timed run of each workload case (the per-step budget,
#   the head and two measures of stored water, outside the timed region) and stops when a check fails.
# - It returns one JSON object with exactly the SPEC.md report fields: the hardware label (the machine
#   architecture when none is given), the OS, the R runtime, the revision, the schedule, and per case the wall
#   time of every timed run, their median, minimum and maximum, the median time of each solver phase (setup,
#   steps, balance) and the checked values of the last timed run.
benchmark_report <- function(workload, revision, hardware = "") {
  cases <- lapply(workload[["cases"]], .run_case, workload[["warmups"]], workload[["repetitions"]])
  report <- list(hardware = if (nzchar(hardware)) hardware else R.version$arch, os = R.version$os,
                 runtime = R.version.string, source_revision = revision, warmups = workload[["warmups"]],
                 repetitions = workload[["repetitions"]], cases = cases)
  as.character(jsonlite::toJSON(report, auto_unbox = TRUE, pretty = TRUE, digits = NA))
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
  hardware <- if (length(arguments) >= 3L) arguments[3] else ""
  profile <- Sys.getenv("GROUNDWATER_PROFILE")
  if (nzchar(profile)) Rprof(profile, interval = 0.001)
  text <- benchmark_report(workload, arguments[2], hardware)
  if (nzchar(profile)) {
    Rprof(NULL)
    summary <- summaryRprof(profile)
    sink(paste0(profile, ".txt"))
    print(summary$by.self)
    print(summary$by.total)
    sink()
  }
  cat(text, "\n", sep = "")
}
