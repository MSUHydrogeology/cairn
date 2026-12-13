# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - benchmarks/benchmark.jl::run_benchmark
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

@testset "small and large workloads" begin
    report = run_benchmark(case("benchmark.json"))
    @test [row.id for row in report] == ["bench-small", "bench-large"]
    for row in report
        @test length(row.wall_seconds) == 5
        @test all(value -> isfinite(value) && value > 0, row.wall_seconds)
        @test row.min_seconds == minimum(row.wall_seconds)
        @test row.max_seconds == maximum(row.wall_seconds)
        @test row.min_seconds <= row.median_seconds <= row.max_seconds
        @test sort(collect(keys(row.phase_median_seconds))) == ["balance", "setup", "steps"]
        @test all(>=(0), values(row.phase_median_seconds))
    end
end
