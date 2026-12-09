# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - solve_groundwater conserves water with backward Euler, half-cell fixed-head faces, series
#   resistance at interfaces, inward-signed end rates and one cell extraction.
# - The result holds exactly the requested output steps in order. Each budget row has left,
#   right, recharge, well, storage and residual rates in order.
# - A well on a cell face goes to the right-hand cell by the SPEC.md floating-point tie rule.
#   The right end belongs to the final cell.
# - An invalid case field, including overflow at the final time, signals an error of class
#   case_error and a failed balance signals one of class balance_error.
# - load_case reads a case file with jsonlite as plain lists.

EPSILON <- 2^-52

# The head vector of a solved case at an output step (the heads are keyed by the step's whole-number text).
head_at <- function(result, step) result$heads[[sprintf("%.0f", step)]]

case_error <- function(message) {
  structure(class = c("case_error", "error", "condition"), list(message = message, call = NULL))
}

balance_error <- function(message) {
  structure(class = c("balance_error", "error", "condition"), list(message = message, call = NULL))
}

# Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.
fsum <- function(values) {
  partials <- numeric(0)
  for (value in as.numeric(values)) {
    x <- value
    kept <- 0L
    for (y in partials) {
      if (abs(x) < abs(y)) {
        swap <- x
        x <- y
        y <- swap
      }
      high <- x + y
      low <- y - (high - x)
      if (low != 0) {
        kept <- kept + 1L
        partials[kept] <- low
      }
      x <- high
    }
    partials <- c(partials[seq_len(kept)], x)
  }
  total <- 0
  for (part in partials) total <- total + part
  total
}

field <- function(model, name) {
  if (!is.list(model) || !(name %in% names(model))) stop(case_error(paste(name, "is required")))
  model[[name]]
}

number <- function(model, name, positive = FALSE) {
  value <- field(model, name)
  if (!(is.numeric(value) && length(value) == 1L && is.finite(value))) {
    stop(case_error(paste(name, "must be a finite number")))
  }
  if (positive && value <= 0) stop(case_error(paste(name, "must be positive")))
  as.numeric(value)
}

whole <- function(model, name, minimum) {
  value <- field(model, name)
  if (!(is.numeric(value) && length(value) == 1L && is.finite(value) && value == floor(value) && value >= minimum)) {
    stop(case_error(paste(name, "must be an integer of at least", minimum)))
  }
  as.numeric(value)
}

boundary <- function(model, side) {
  entry <- field(model, side)
  kind <- field(entry, "kind")
  if (!(is.character(kind) && length(kind) == 1L && kind %in% c("head", "inflow"))) {
    stop(case_error(paste(side, "kind must be head or inflow")))
  }
  list(kind = kind, value = number(entry, "value"))
}

within_balance <- function(error, scale) {
  is.finite(error) && is.finite(scale) && abs(error) <= 1e-9 * max(1, scale)
}

# Use the SPEC.md fields of a case (a list) and return centers, requested heads and budget rates.
solve_groundwater <- function(model) {
  id <- if (is.list(model)) model[["id"]] else NULL
  if (!(is.character(id) && length(id) == 1L && nzchar(id))) stop(case_error("id must be a nonempty string"))
  count <- whole(model, "cells", 2)
  steps <- whole(model, "steps", 1)
  requested <- field(model, "output_steps")
  requested <- if (is.list(requested)) unlist(requested) else requested
  if (!(is.numeric(requested) && length(requested) > 0L && all(is.finite(requested)) &&
        all(requested == floor(requested) & requested >= 0 & requested <= steps) &&
        all(diff(requested) > 0))) {
    stop(case_error("output_steps must be increasing integers from zero through steps"))
  }

  length_m <- number(model, "length_m", positive = TRUE)
  width <- length_m / count
  dt <- number(model, "dt_day", positive = TRUE)
  if (!is.finite(steps * dt)) stop(case_error("final time (steps times dt_day) must be finite"))
  storage_per_m <- number(model, "storativity", positive = TRUE) * width
  storage <- storage_per_m / dt
  initial <- number(model, "initial_head_m")
  thickness <- number(model, "thickness_m", positive = TRUE)
  left_t <- thickness * number(model, "k_left_m_day", positive = TRUE)
  right_t <- thickness * number(model, "k_right_m_day", positive = TRUE)
  face_position <- number(model, "interface_m") / width
  split <- round(face_position)
  if (!(0 < split && split < count && abs(face_position - split) <= 64 * EPSILON * count)) {
    stop(case_error("interface_m must be on an interior cell face"))
  }

  recharge <- number(model, "recharge_m_day")
  well <- field(model, "well")
  location <- number(well, "x_m")
  pumping <- number(well, "extraction_m2_day")
  if (!(0 <= location && location <= length_m && pumping >= 0)) {
    stop(case_error("well requires x_m within the domain and nonnegative extraction"))
  }
  coordinate <- (location / length_m) * count
  nearest <- round(coordinate)
  if (0 < nearest && nearest < count && abs(coordinate - nearest) <= 8 * EPSILON * max(1, abs(coordinate))) {
    coordinate <- nearest
  }
  pumped_cell <- min(count, floor(coordinate) + 1)  # one-based

  transmissivity <- ifelse(seq_len(count) <= split, left_t, right_t)
  faces <- 1 / (width / (2 * transmissivity[-count]) + width / (2 * transmissivity[-1]))
  diagonal <- rep(storage, count)
  for (i in seq_along(faces)) {
    diagonal[i] <- diagonal[i] + faces[i]
    diagonal[i + 1] <- diagonal[i + 1] + faces[i]
  }
  source <- rep(recharge * width, count)
  source[pumped_cell] <- source[pumped_cell] - pumping
  boundaries <- list()
  for (side in list(list(1, "left"), list(count, "right"))) {
    cell <- side[[1]]
    entry <- boundary(model, side[[2]])
    conductance <- if (entry$kind == "head") 2 * transmissivity[cell] / width else 0
    diagonal[cell] <- diagonal[cell] + conductance
    source[cell] <- source[cell] + if (entry$kind == "head") conductance * entry$value else entry$value
    boundaries[[length(boundaries) + 1L]] <- c(cell, conductance, entry$value)
  }

  # Thomas factorization for off-diagonal entries -faces, reused at every step.
  pivots <- diagonal
  factors <- numeric(count - 1)
  for (i in seq_along(faces)) {
    factors[i] <- faces[i] / pivots[i]
    pivots[i + 1] <- pivots[i + 1] - factors[i] * faces[i]
  }
  advance <- function(old) {
    new <- source + storage * old
    for (i in seq_len(count - 1)) new[i + 1] <- new[i + 1] + factors[i] * new[i]
    new[count] <- new[count] / pivots[count]
    for (i in rev(seq_len(count - 1))) new[i] <- (new[i] + faces[i] * new[i + 1]) / pivots[i]
    new
  }

  heads <- list()
  budget <- matrix(0, nrow = steps, ncol = 6)
  head <- rep(initial, count)
  if (0 %in% requested) heads[[sprintf("%.0f", 0)]] <- head
  for (step in seq_len(steps)) {
    new <- advance(head)
    ends <- vapply(boundaries, function(entry) {
      if (entry[2] != 0) entry[2] * (entry[3] - new[entry[1]]) else entry[3]
    }, numeric(1))
    left <- ends[1]
    right <- ends[2]
    storage_rate <- storage * fsum(new - head)
    rates <- c(left, right, recharge * length_m, pumping, storage_rate)
    residual <- fsum(c(left, right, rates[3], -pumping, -storage_rate))
    if (!within_balance(residual, fsum(abs(rates)))) stop(balance_error(paste("water balance failed at step", step)))
    budget[step, ] <- c(rates, residual)
    head <- new
    if (step %in% requested) heads[[sprintf("%.0f", step)]] <- head
  }

  volume <- storage_per_m * fsum(head - initial)
  input_volume <- dt * fsum(budget[, 1] + budget[, 2] + budget[, 3] - budget[, 4])
  volume_scale <- dt * fsum(abs(budget[, 1:4]))
  if (!within_balance(volume - input_volume, volume_scale)) {
    stop(balance_error("water balance failed over the full run"))
  }
  list(x_m = (seq_len(count) - 0.5) * width, steps = as.numeric(requested), heads = heads, budget = budget)
}

# The case list of a JSON file (read with jsonlite).
load_case <- function(path) {
  jsonlite::read_json(path, simplifyVector = FALSE)
}
