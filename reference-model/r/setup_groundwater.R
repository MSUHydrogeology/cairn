# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - Load the solver, table and plot code, find the shared case files in the standalone or Cairn
#   source layout and give the tests read_case and case_path for them.

# The folder of this file: the one `source()` was given a path in.
PROJECT <- (function() {
  for (frame in rev(sys.frames())) {
    if (!is.null(frame$ofile)) return(dirname(normalizePath(frame$ofile)))
  }
  getwd()
})()

source(file.path(PROJECT, "R", "groundwater_solve.R"), local = TRUE)
source(file.path(PROJECT, "R", "groundwater_run.R"), local = TRUE)
source(file.path(PROJECT, "R", "groundwater_plot.R"), local = TRUE)

CASES <- if (dir.exists(file.path(PROJECT, "cases"))) {
  file.path(PROJECT, "cases")
} else {
  normalizePath(file.path(PROJECT, "..", "cases"))
}

# The path of a file below the shared cases folder.
case_path <- function(...) file.path(CASES, ...)

# The case list at a path relative to the cases folder, for example "verification/series.json".
read_case <- function(relative) load_case(do.call(case_path, as.list(strsplit(relative, "/", fixed = TRUE)[[1]])))
