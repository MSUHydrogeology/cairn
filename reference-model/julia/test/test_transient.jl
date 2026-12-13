# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - src/Groundwater.jl::Groundwater.solve
# - src/Groundwater.jl::Groundwater.EPSILON
# - src/Groundwater.jl::Groundwater.boundary
# - src/Groundwater.jl::Groundwater.field
# - src/Groundwater.jl::Groundwater.integer
# - src/Groundwater.jl::Groundwater.number
# - src/Groundwater.jl::Groundwater.within_balance
# - src/Groundwater.jl::Groundwater.fsum
# - test/support.jl::balance
# - cases/verification/refinement.json
# Whole-file guard reasons:
# cases/verification/refinement.json — document
using Test
using Groundwater
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "support.jl"))

exact(x) = 1 - x - fsum(2 * sin(k * pi * x) * exp(-(k * pi)^2 * 0.1) / (k * pi) for k in 1:16)

function errors(trials)
    return map(trials) do model
        result = solve(model)
        @test abs(model["steps"] * model["dt_day"] - 0.1) <= 1e-12
        heads = result.heads[model["steps"]]
        @test length(heads) == model["cells"]
        balance(model, result)
        maximum(abs.(heads .- exact.(result.x_m)))
    end
end

function study(name, expected, limits)
    cases = case("verification/refinement.json")[name]
    @test [c["id"] for c in cases] == ["$name-$n" for n in (4, 8, 16)]
    found = errors(cases)
    @test all(abs.(found .- expected) .<= 0.02 .* expected)
    for i in 1:2
        @test limits[1] <= found[i] / found[i+1] <= limits[2]
    end
    return found
end

@testset "space-4, space-8, space-16" begin
    found = study("space", [0.0224828, 0.00530547, 0.00136912], (3.5, 4.6))
    @test found[end] > 0.001
end

@testset "time-4, time-8, time-16" begin
    study("time", [0.0352781, 0.0178109, 0.00894935], (1.8, 2.2))
end
