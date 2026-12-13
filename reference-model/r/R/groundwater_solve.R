# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

# The head vector of a solved case at an output step (a row of the heads matrix).
# Promises:
# - head_at returns the head vector of a solved case at an output step.
head_at <- function(result, step) result$heads[match(step, result$steps), ]

# Promises:
# - case_error makes an error condition of class case_error with the given message.
case_error <- function(message) {
  structure(class = c("case_error", "error", "condition"), list(message = message, call = NULL))
}

.balance_error <- function(message) {
  structure(class = c("balance_error", "error", "condition"), list(message = message, call = NULL))
}

.field <- function(model, name) {
  if (!is.list(model) || !(name %in% names(model))) stop(case_error(paste(name, "is required")))
  model[[name]]
}

.number <- function(model, name, positive = FALSE) {
  value <- .field(model, name)
  if (!(is.numeric(value) && length(value) == 1L && is.finite(value))) {
    stop(case_error(paste(name, "must be a finite number")))
  }
  if (positive && value <= 0) stop(case_error(paste(name, "must be positive")))
  as.numeric(value)
}

.whole <- function(model, name, minimum) {
  value <- .field(model, name)
  if (!(is.numeric(value) && length(value) == 1L && is.finite(value) && value == floor(value) && value >= minimum)) {
    stop(case_error(paste(name, "must be an integer of at least", minimum)))
  }
  as.numeric(value)
}

.boundary <- function(model, side) {
  entry <- .field(model, side)
  kind <- .field(entry, "kind")
  if (!(is.character(kind) && length(kind) == 1L && kind %in% c("head", "inflow"))) {
    stop(case_error(paste(side, "kind must be head or inflow")))
  }
  list(kind = kind, value = .number(entry, "value"))
}

.within_balance <- function(error, scale) {
  is.finite(error) && is.finite(scale) && abs(error) <= 1e-9 * max(1, scale)
}

# Use the SPEC.md fields of a case (a list) and return centers, requested heads and budget rates.
# Promises:
# - solve_groundwater conserves water with backward Euler, half-cell fixed-head faces, series
#   resistance at interfaces, inward-signed end rates and one cell extraction.
# - The result holds exactly the requested output steps in order. Each budget row has left,
#   right, recharge, well, storage and residual rates in order.
# - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule.
#   The right end belongs to the final cell.
# - An invalid case field, including overflow at the final time, signals an error of class
#   case_error and a failed balance signals one of class balance_error.
# - heads is a matrix with one row per requested step (in the order of steps) and one column per cell;
#   phase_seconds gives the wall time of setup, stepping and the balance checks.
solve_groundwater <- function(model) {
  started <- as.numeric(Sys.time())
  id <- if (is.list(model)) model[["id"]] else NULL
  if (!(is.character(id) && length(id) == 1L && nzchar(id))) stop(case_error("id must be a nonempty string"))
  count <- .whole(model, "cells", 2)
  steps <- .whole(model, "steps", 1)
  requested <- .field(model, "output_steps")
  requested <- if (is.list(requested)) unlist(requested) else requested
  if (!(is.numeric(requested) && length(requested) > 0L && all(is.finite(requested)) &&
        all(requested == floor(requested) & requested >= 0 & requested <= steps) &&
        all(diff(requested) > 0))) {
    stop(case_error("output_steps must be increasing integers from zero through steps"))
  }

  length_m <- .number(model, "length_m", positive = TRUE)
  width <- length_m / count
  dt <- .number(model, "dt_day", positive = TRUE)
  if (!is.finite(steps * dt)) stop(case_error("final time (steps times dt_day) must be finite"))
  storage_per_m <- .number(model, "storativity", positive = TRUE) * width
  storage <- storage_per_m / dt
  initial <- .number(model, "initial_head_m")
  thickness <- .number(model, "thickness_m", positive = TRUE)
  left_t <- thickness * .number(model, "k_left_m_day", positive = TRUE)
  right_t <- thickness * .number(model, "k_right_m_day", positive = TRUE)
  face_position <- .number(model, "interface_m") / width
  split <- round(face_position)
  if (!(0 < split && split < count && abs(face_position - split) <= 64 * .Machine$double.eps * count)) {
    stop(case_error("interface_m must be on an interior cell face"))
  }

  recharge <- .number(model, "recharge_m_day")
  well <- .field(model, "well")
  location <- .number(well, "x_m")
  pumping <- .number(well, "extraction_m2_day")
  if (!(0 <= location && location <= length_m && pumping >= 0)) {
    stop(case_error("well requires x_m within the domain and nonnegative extraction"))
  }
  coordinate <- (location / length_m) * count
  nearest <- round(coordinate)
  if (0 < nearest && nearest < count && abs(coordinate - nearest) <= 8 * .Machine$double.eps * max(1, abs(coordinate))) {
    coordinate <- nearest
  }
  pumped_cell <- min(count, floor(coordinate) + 1)  # one-based

  transmissivity <- rep(c(left_t, right_t), c(split, count - split))
  faces <- 1 / (width / (2 * transmissivity[-count]) + width / (2 * transmissivity[-1]))
  diagonal <- storage + c(0, faces) + c(faces, 0)
  source <- rep(recharge * width, count)
  source[pumped_cell] <- source[pumped_cell] - pumping
  ends <- lapply(c("left", "right"), function(side) .boundary(model, side))
  cells <- c(1, count)
  kinds <- vapply(ends, function(entry) entry$kind, character(1))
  values <- vapply(ends, function(entry) entry$value, numeric(1))
  conductance <- ifelse(kinds == "head", 2 * transmissivity[cells] / width, 0)
  diagonal[cells] <- diagonal[cells] + conductance
  source[cells] <- source[cells] + ifelse(kinds == "head", conductance * values, values)

  # The matrix is symmetric positive definite and tridiagonal: factor it once, reuse it at every step.
  matrix_a <- Matrix::bandSparse(count, k = c(0, 1), diagonals = list(diagonal, -faces), symmetric = TRUE)
  factor <- Matrix::Cholesky(matrix_a, perm = FALSE, LDL = FALSE)

  stepping <- as.numeric(Sys.time())

  heads <- matrix(0, nrow = length(requested), ncol = count)
  budget <- matrix(0, nrow = steps, ncol = 6,
                   dimnames = list(NULL, c("left", "right", "recharge", "well", "storage", "residual")))
  head <- rep(initial, count)
  if (requested[1] == 0) heads[1, ] <- head
  for (step in seq_len(steps)) {
    new <- as.numeric(Matrix::solve(factor, source + storage * head))
    inflow <- ifelse(conductance != 0, conductance * (values - new[cells]), values)
    budget[step, 1:5] <- c(inflow, recharge * length_m, pumping, storage * sum(new - head))
    head <- new
    row <- match(step, requested)
    if (!is.na(row)) heads[row, ] <- head
  }
  checking <- as.numeric(Sys.time())

  rates <- budget[, 1:5, drop = FALSE]
  budget[, 6] <- rates[, 1] + rates[, 2] + rates[, 3] - rates[, 4] - rates[, 5]
  failed <- which(!(abs(budget[, 6]) <= 1e-9 * pmax(1, rowSums(abs(rates)))))
  if (length(failed) > 0L) stop(.balance_error(paste("water balance failed at step", failed[1])))
  volume <- storage_per_m * sum(head - initial)
  input_volume <- dt * sum(rates[, 1] + rates[, 2] + rates[, 3] - rates[, 4])
  volume_scale <- dt * sum(abs(rates[, 1:4]))
  if (!.within_balance(volume - input_volume, volume_scale)) {
    stop(.balance_error("water balance failed over the full run"))
  }
  finished <- as.numeric(Sys.time())
  list(x_m = (seq_len(count) - 0.5) * width, steps = as.numeric(requested), heads = heads, budget = budget,
       phase_seconds = c(setup = stepping - started, steps = checking - stepping, balance = finished - checking))
}

# The case list of a JSON file (read with jsonlite).
# Promises:
# - load_case reads a case file with jsonlite as plain lists.
load_case <- function(path) {
  jsonlite::read_json(path, simplifyVector = FALSE)
}
