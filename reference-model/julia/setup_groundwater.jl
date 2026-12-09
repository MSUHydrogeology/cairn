# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - Find the shared case files in the standalone or Cairn source layout and load them.
using Groundwater

const CASES = isdir(joinpath(@__DIR__, "cases")) ? joinpath(@__DIR__, "cases") : normpath(joinpath(@__DIR__, "..", "cases"))

"""The path of a file below the shared cases folder."""
case_path(parts...) = joinpath(CASES, parts...)

"""The case dictionary at a path relative to the cases folder, for example `verification/series.json`."""
case(relative) = Groundwater.load_case(case_path(split(relative, '/')...))
