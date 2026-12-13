# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/benchmark.jl::benchmark_report
# - benchmarks/benchmark.jl::run_case
# - benchmarks/benchmark.jl::check
# - benchmarks/benchmark.jl::REFERENCES
# - benchmarks/benchmark.jl::STORAGE_REFERENCE
# - src/Groundwater.jl::Groundwater.solve
# - src/Groundwater.jl::Groundwater.boundary
# - src/Groundwater.jl::Groundwater.field
# - src/Groundwater.jl::Groundwater.integer
# - src/Groundwater.jl::Groundwater.number
# - src/Groundwater.jl::Groundwater.within_balance
# - cases/benchmark.json
# Whole-file guard reasons:
# cases/benchmark.json — document
using Test
using Groundwater
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "..", "benchmarks", "benchmark.jl"))

# The report fields SPEC.md lists, top level and per case.
const FIELDS = Set(["hardware", "os", "runtime", "source_revision", "warmups", "repetitions", "cases",
                    "id", "cells", "steps", "wall_seconds", "median_seconds", "min_seconds", "max_seconds",
                    "phase_median_seconds", "setup", "balance", "midpoint_left_head_m", "stored_volume_m2",
                    "integrated_input_m2", "max_balance_residual_m2_day"])

@testset "small and large workloads" begin
    workload = case("benchmark.json")
    text = benchmark_report(workload, "test-revision", "test-hardware")
    @test Set(m[1] for m in eachmatch(r"\"(\w+)\"\s*:", text)) == FIELDS
    report = JSON.parse(text)
    @test all(!isempty(report[name]) for name in ("hardware", "os", "runtime"))
    @test [row["id"] for row in report["cases"]] == ["bench-small", "bench-large"]
    for row in report["cases"]
        @test length(row["wall_seconds"]) == workload["repetitions"]
        @test all(value -> isfinite(value) && value > 0, row["wall_seconds"])
        @test row["min_seconds"] == minimum(row["wall_seconds"])
        @test row["max_seconds"] == maximum(row["wall_seconds"])
        @test row["min_seconds"] <= row["median_seconds"] <= row["max_seconds"]
        @test sort(collect(keys(row["phase_median_seconds"]))) == ["balance", "setup", "steps"]
        @test all(>=(0), values(row["phase_median_seconds"]))
    end
end
