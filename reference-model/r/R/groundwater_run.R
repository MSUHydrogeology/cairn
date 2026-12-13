# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Usage: Rscript R/groundwater_run.R run|plot case.json destination

HEAD_HEADER <- "step,time_day,x_m,head_m"
BUDGET_HEADER <- paste0("step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,",
                        "well_out_m2_day,storage_m2_day,residual_m2_day")

# Decimal text that reads back as the same binary64 number: 15 significant digits when R's own reader (exact
# for 15 digits and moderate sizes) returns the number, else 17 digits, which always do.
# Promises:
# - number_text gives decimal text that reads back as the same binary64 number.
number_text <- function(value) {
  if (value == 0) return("0")
  if (abs(value) >= 1e-5 && abs(value) < 1e15) {
    text <- sprintf("%.15g", value)
    if (as.numeric(text) == value) return(text)
  }
  sprintf("%.17g", value)
}

# Write heads.csv and budget.csv for a solved case into `destination` (created when absent).
# Promises:
# - write_tables writes the SPEC.md CSV tables at binary64 round-trip precision.
write_tables <- function(model, result, destination) {
  dt <- as.numeric(model[["dt_day"]])
  dir.create(destination, recursive = TRUE, showWarnings = FALSE)
  rows <- character(0)
  for (step in result$steps) {
    head <- head_at(result, step)
    rows <- c(rows, paste(sprintf("%.0f", step), number_text(step * dt), vapply(result$x_m, number_text, ""),
                          vapply(head, number_text, ""), sep = ","))
  }
  writeLines(c(HEAD_HEADER, rows), file.path(destination, "heads.csv"), useBytes = TRUE)
  budget <- vapply(seq_len(nrow(result$budget)), function(step) {
    paste(c(step, number_text(step * dt), vapply(result$budget[step, ], number_text, "")), collapse = ",")
  }, "")
  writeLines(c(BUDGET_HEADER, budget), file.path(destination, "budget.csv"), useBytes = TRUE)
  invisible(NULL)
}

# Promises:
# - The run command writes the tables and refuses a nonfinite final time before creating its
#   output directory; the plot command writes the SVG with positive-time head profiles.
groundwater_main <- function(arguments) {
  if (length(arguments) != 3L || !(arguments[1] %in% c("run", "plot"))) {
    message("usage: Rscript R/groundwater_run.R run|plot case.json destination")
    return(2L)
  }
  tryCatch({
    model <- load_case(arguments[2])
    result <- solve_groundwater(model)
    if (arguments[1] == "run") write_tables(model, result, arguments[3]) else write_svg(model, result, arguments[3])
    0L
  }, error = function(error) {
    message("groundwater: ", conditionMessage(error))
    1L
  })
}

if (sys.nframe() == 0L) {  # run as a script, not sourced
  here <- dirname(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))
  source(file.path(here, "groundwater_solve.R"))
  source(file.path(here, "groundwater_plot.R"))
  quit(status = groundwater_main(commandArgs(trailingOnly = TRUE)))
}
