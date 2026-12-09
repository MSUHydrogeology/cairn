# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/benchmark.jl
# - src/Groundwater.jl
# - cases/benchmark.json
# Whole-file guard reasons:
# - The benchmark, solve and frozen workload cases define this run.
using Test
using Groundwater
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "..", "benchmarks", "benchmark.jl"))

@testset "small and large workloads" begin
    report = run_benchmark(case("benchmark.json"))
    @test [row.id for row in report] == ["bench-small", "bench-large"]
    for row in report
        @test length(row.wall_seconds) == 5
        @test all(value -> isfinite(value) && value > 0, row.wall_seconds)
        @test row.min_seconds == minimum(row.wall_seconds)
        @test row.max_seconds == maximum(row.wall_seconds)
        @test row.min_seconds <= row.median_seconds <= row.max_seconds
    end
end
