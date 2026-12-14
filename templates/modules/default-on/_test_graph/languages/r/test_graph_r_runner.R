# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - Run exactly the requested test files with testthat, each in an environment of its own that the
#   plugin's setup file was sourced into, and report every test_that block as one case with its outcome.
# - Report skipped and empty tests as incomplete, and an error outside a test as a failed file-level case. Give an
#   incomplete test a skip line: its first skip condition's reason and, when it is in the test file, its line.
# - Load the packages the request names first, then report R's own folder and version, every loaded
#   package with its version and path, and the source file of each function the setup file defined, and
#   refuse a request that names another driver.
# The request arrives on standard input and the report leaves on the descriptor named by
# CAIRN_REPORT_FD, both as tab-separated lines (see languages/launch.py); the package and origin lines are
# the R runner's own.
options(keep.source = TRUE, warn = 1)
suppressMessages(library(testthat))

field <- function(text) gsub("[\t\r\n]+", " ", gsub("::", ":", as.character(text), fixed = TRUE))

# The reason and line of a test's first skip condition, or NULL; the line is "-" unless the skip is in the test file.
first_skip <- function(results, path) {
  for (result in results) {
    if (inherits(result, "expectation_skip")) {
      why <- trimws(gsub("[[:cntrl:][:space:]]+", " ", sub("^Reason: ", "", conditionMessage(result))))
      where <- result$srcref
      line <- if (!is.null(where) && attr(where, "srcfile")$filename %in% c(basename(path), path)) where[1] else "-"
      return(c(if (nzchar(why)) why else "-", line))
    }
  }
  NULL
}

main <- function() {
  request <- list(files = list())
  for (line in readLines(file("stdin"), warn = FALSE)) {
    parts <- strsplit(line, "\t", fixed = TRUE)[[1]]
    if (parts[1] == "file") {
      request$files[[length(request$files) + 1L]] <- parts[2:3]
    } else if (parts[1] == "load") {
      request$load <- c(request$load, parts[2])
    } else {
      request[[parts[1]]] <- parts[2]
    }
  }
  report <- file(paste0("/dev/fd/", Sys.getenv("CAIRN_REPORT_FD")), "w")
  emit <- function(...) writeLines(paste(c(...), collapse = "\t"), report)
  me <- normalizePath(sub("^--file=", "", grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))
  if (!identical(request[["protocol"]], "1") || !identical(request[["driver"]], me)) {
    emit("refuse", "driver")
    emit("end")
    close(report)
    return(invisible())
  }
  for (name in request$load) loadNamespace(name)  # the pinned set loads whether or not a test needs it
  emit("commit", request[["commit"]])
  emit("runtime", normalizePath(R.home()), R.version.string)
  origins <- list()
  for (entry in request$files) {
    env <- new.env(parent = globalenv())
    source(request[["setup"]], local = env, keep.source = TRUE)
    for (name in ls(env, all.names = TRUE)) {
      object <- get(name, envir = env)
      reference <- if (is.function(object) && !is.primitive(object)) attr(object, "srcref") else NULL
      if (!is.null(reference)) {
        origin <- c(name, attr(reference, "srcfile")$filename)
        origins[[paste(origin, collapse = "\t")]] <- origin
      }
    }
    outcome <- tryCatch(
      as.data.frame(test_file(entry[2], env = env, reporter = ListReporter$new(), stop_on_failure = FALSE,
                              load_package = "none")),
      error = function(condition) conditionMessage(condition))
    skips <- list()
    if (is.character(outcome) || nrow(outcome) == 0L) {
      names <- "(file level)"
      kinds <- "failed"
      seconds <- 0
    } else {
      skips <- lapply(outcome$result, first_skip, path = entry[2])
      names <- ifelse(is.na(outcome$test), "(file level)", field(outcome$test))
      kinds <- ifelse(outcome$error | outcome$failed > 0, "failed",
                      ifelse(outcome$skipped | outcome$nb == 0, "incomplete", "passed"))
      seconds <- outcome$real
    }
    seen <- list()
    unique <- character(length(names))
    for (index in seq_along(names)) {
      count <- if (is.null(seen[[names[index]]])) 1L else seen[[names[index]]] + 1L
      seen[[names[index]]] <- count
      unique[index] <- if (count == 1L) names[index] else paste0(names[index], " (", count, ")")
    }
    seconds[is.na(seconds)] <- 0
    emit("file", field(entry[1]), entry[2])
    for (case in unique) emit("plan", field(entry[1]), case)
    for (index in seq_along(unique)) {
      emit("case", field(entry[1]), unique[index], kinds[index], sprintf("%.6f", seconds[index]))
    }
    for (index in seq_along(skips)) {
      if (kinds[index] == "incomplete" && !is.null(skips[[index]])) {
        emit("skip", field(entry[1]), unique[index], "skipped", field(skips[[index]][1]), skips[[index]][2])
      }
    }
  }
  for (name in sort(loadedNamespaces())) {
    where <- if (name == "base") file.path(.Library, "base") else getNamespaceInfo(name, "path")
    emit("package", name, as.character(getNamespaceVersion(name)), where)
  }
  for (origin in origins) emit("origin", origin[1], origin[2])
  emit("end")
  close(report)
}

main()
