# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

# The exact finite-interval head at x (m) and time (day); see SPEC.md "Transient and refinement".
.exact_head <- function(x, length_m, time, diffusivity, left, right) {
  u <- x / length_m
  tau <- diffusivity * time / length_m^2
  k <- 1:16
  vapply(u, function(position) {
    departure <- fsum(2 * sin(k * pi * position) * exp(-(k * pi)^2 * tau) / (k * pi))
    right + (left - right) * (1 - position - departure)
  }, numeric(1))
}

.profiles <- function(model, result) {
  length_m <- as.numeric(model[["length_m"]])
  dt <- as.numeric(model[["dt_day"]])
  left <- model[["left"]]
  right <- model[["right"]]
  diffusivity <- model[["thickness_m"]] * model[["k_left_m_day"]] / model[["storativity"]]
  reference <- left[["kind"]] == "head" && right[["kind"]] == "head" &&
    right[["value"]] == model[["initial_head_m"]] && model[["k_left_m_day"]] == model[["k_right_m_day"]] &&
    model[["recharge_m_day"]] == 0 && model[["well"]][["extraction_m2_day"]] == 0
  found <- list()
  for (step in result$steps) {
    if (step == 0) next
    time <- step * dt
    found[[length(found) + 1L]] <- list(step = step, time = time, kind = "Model", xs = result$x_m,
                                        heads = head_at(result, step))
    if (reference && diffusivity * time / length_m^2 >= 0.025) {
      xs <- c(0, result$x_m, length_m)
      found[[length(found) + 1L]] <- list(step = step, time = time, kind = "Exact", xs = xs,
                                          heads = .exact_head(xs, length_m, time, diffusivity, left[["value"]], right[["value"]]))
    }
  }
  found
}

.escape <- function(text) {
  text <- gsub("&", "&amp;", as.character(text), fixed = TRUE)
  text <- gsub("<", "&lt;", text, fixed = TRUE)
  text <- gsub(">", "&gt;", text, fixed = TRUE)
  gsub("\"", "&quot;", text, fixed = TRUE)
}

# A value to `digits` significant digits for labels and coordinates, without trailing zeros.
.shown <- function(value, digits) sprintf(paste0("%.", digits, "g"), value)

# Write the positive-time model profiles of a solved case to an SVG file.
# Promises:
# - write_svg writes the positive-time model profiles with labeled axes and, where the case is the
#   uniform two-fixed-head transient with initial head equal to the right value, a dashed exact
#   finite-interval curve of the same color for each time from dimensionless time 0.025 on.
# - A case with no positive output step signals an error of class case_error.
write_svg <- function(model, result, destination) {
  curves <- .profiles(model, result)
  if (length(curves) == 0L) stop(case_error("the plot needs at least one positive output step"))
  low <- min(vapply(curves, function(curve) min(curve$heads), numeric(1)))
  high <- max(vapply(curves, function(curve) max(curve$heads), numeric(1)))
  pad <- 0.05 * (if (high - low == 0) max(abs(high), 1) else high - low)
  low <- low - pad
  high <- high + pad
  length_m <- as.numeric(model[["length_m"]])
  left <- 82
  top <- 42
  width <- 526
  height <- 300
  bottom <- top + height
  legend <- bottom + 84
  sx <- function(x) left + width * x / length_m
  sy <- function(head) top + height * (high - head) / (high - low)
  out <- character(0)
  add <- function(text) out <<- c(out, text)
  line <- function(x0, y0, x1, y1, color = "#334155", extra = "") {
    add(sprintf("<line x1=\"%s\" y1=\"%s\" x2=\"%s\" y2=\"%s\" stroke=\"%s\"%s/>",
                x0, y0, x1, y1, color, extra))
  }
  label <- function(x, y, content, attrs = "") {
    add(sprintf("<text x=\"%s\" y=\"%s\"%s>%s</text>", x, y, attrs, .escape(content)))
  }
  add(sprintf("<title>%s</title>", .escape(paste0("Groundwater head profiles, ", model[["id"]]))))
  add("<rect width=\"100%\" height=\"100%\" fill=\"white\"/>")
  for (index in 0:4) {
    value <- low + (high - low) * index / 4
    line(left, number_text(sy(value)), left + width, number_text(sy(value)), "#e2e8f0")
    label(left - 9, number_text(sy(value) + 4), .shown(value, 3), " text-anchor=\"end\"")
    label(number_text(sx(length_m * index / 4)), bottom + 19, .shown(length_m * index / 4, 3),
          " text-anchor=\"middle\"")
  }
  line(left, top, left, bottom)
  line(left, bottom, left + width, bottom)
  label(345, bottom + 44, "Distance (m)", " text-anchor=\"middle\"")
  label(24, 192, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\"")
  label(left, legend - 20, "Time (days)", " font-weight=\"bold\"")
  palette <- c("#1251a0", "#a84515", "#137354", "#7e3987", "#57530d")
  colors <- list()
  for (index in seq_along(curves)) {
    curve <- curves[[index]]
    key <- as.character(curve$step)
    if (is.null(colors[[key]])) colors[[key]] <- palette[(length(colors) %% length(palette)) + 1L]
    color <- colors[[key]]
    name <- paste0(curve$kind, ", ", .shown(curve$time, 6), " days")
    row <- legend + 23 * (index - 1)
    points <- paste(vapply(seq_along(curve$xs), function(i) {
      paste0(.shown(sx(curve$xs[i]), 12), ",", .shown(sy(curve$heads[i]), 12))
    }, ""), collapse = " ")
    dash <- if (curve$kind == "Exact") " stroke-dasharray=\"6 4\"" else ""
    add(paste0("<polyline points=\"", points, "\" fill=\"none\" stroke=\"", color, "\" stroke-width=\"2\"", dash,
               " data-kind=\"", tolower(curve$kind), "\" data-step=\"", sprintf("%.0f", curve$step),
               "\" data-time-day=\"", number_text(curve$time), "\"",
               " data-x-m=\"", paste(vapply(curve$xs, number_text, ""), collapse = " "), "\"",
               " data-head-m=\"", paste(vapply(curve$heads, number_text, ""), collapse = " "), "\">",
               "<title>", .escape(name), "</title></polyline>"))
    line(left, row - 4, left + 26, row - 4, color, dash)
    label(left + 36, row, name)
  }
  rows <- legend + 24 * length(curves)
  writeLines(c("<?xml version=\"1.0\" encoding=\"utf-8\"?>",
               sprintf(paste0("<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 %s\" ",
                              "font-family=\"sans-serif\" font-size=\"13\" role=\"img\" ",
                              "aria-label=\"Groundwater head profiles\">"), rows),
               out, "</svg>"), destination, useBytes = TRUE)
  invisible(NULL)
}
