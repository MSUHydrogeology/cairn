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
# - test/support.jl::closeto
# - test/support.jl::steady_limit
# - cases/verification/series.json
# - cases/verification/recharge.json
# - cases/verification/mixed-pump.json
# - cases/verification/mirrored-pump.json
# Whole-file guard reasons:
# cases/verification/series.json — document
# cases/verification/recharge.json — document
# cases/verification/mixed-pump.json — document
# cases/verification/mirrored-pump.json — document
using Test
using Groundwater
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "support.jl"))

final(model, result) = result.heads[model["steps"]]

@testset "series" begin
    model = case("verification/series.json")
    result = solve(model)
    heads = final(model, result)
    @test result.x_m == [0.25 + 0.5 * i for i in 0:7]
    expected = [4 - min(x, 1) - max(x - 1, 0) / 3 for x in result.x_m]
    head_limit = steady_limit(model, expected)
    @test closeto(heads, expected, head_limit)
    width = model["length_m"] / model["cells"]
    slope = diff(heads) ./ width
    slope_limit = 2 * head_limit / width
    @test closeto(slope[1], -1, slope_limit)
    @test closeto(slope[3:end], fill(-1 / 3, 5), slope_limit)
    left, right = result.budget[end][1:2]
    @test closeto([left, right], [1, -1], steady_limit(model, [1, -1]))
    # The arithmetic-mean interface flux 24/23 is the known wrong answer and must fail this limit.
    @test abs(24 / 23 - left) > steady_limit(model, [1, -1])
    balance(model, result)
end

@testset "equal-zones" begin
    model = case("verification/series.json")
    model["k_right_m_day"] = model["k_left_m_day"]
    result = solve(model)
    expected = [4 - x / 2 for x in result.x_m]
    @test closeto(final(model, result), expected, steady_limit(model, expected))
    @test closeto(collect(result.budget[end][1:2]), [0.5, -0.5], steady_limit(model, [0.5, -0.5]))
    balance(model, result)
end

@testset "recharge" begin
    model = case("verification/recharge.json")
    result = solve(model)
    continuum = [2 + 0.25 * x * (4 - x) / (2 * 2) for x in result.x_m]
    offset = 0.00390625
    expected = continuum .+ offset
    limit = steady_limit(model, expected)
    heads = final(model, result)
    @test closeto(heads, expected, limit)
    @test closeto(heads .- continuum, fill(offset, model["cells"]), limit)
    @test closeto(collect(result.budget[end][1:2]), [-0.5, -0.5], steady_limit(model, [-0.5, -0.5]))
    balance(model, result)
end

@testset "mixed-pump and mirrored-pump" begin
    model = case("verification/mixed-pump.json")
    mirror = case("verification/mirrored-pump.json")
    result = solve(model)
    mirrored = solve(mirror)
    expected = [2 + 0.25 * (4 - x) / 2 + (0.5 - 0.25) * max(1.25 - x, 0) / 2 for x in result.x_m]
    limit = steady_limit(model, expected)
    heads = final(model, result)
    @test closeto(heads, expected, limit)
    slope = diff(heads) ./ (model["length_m"] / model["cells"])
    @test closeto(slope[1:2], [-0.25, -0.25], 4 * limit)
    @test closeto(slope[3:end], fill(-0.125, 5), 4 * limit)
    @test closeto(collect(result.budget[end][1:5]), [0.5, -0.25, 0, 0.25, 0], steady_limit(model, [0.5, -0.25]))
    for step in (1, 96)
        normal = result.heads[step]
        @test closeto(mirrored.heads[step], reverse(normal), steady_limit(model, normal))
        left, right, rest... = result.budget[step]
        @test closeto(collect(mirrored.budget[step]), [right, left, rest...], steady_limit(model, collect(result.budget[step])))
    end
    balance(model, result)
    balance(mirror, mirrored)
end

@testset "well-face" begin
    model = case("verification/mixed-pump.json")
    result = solve(model)
    moved = deepcopy(model)
    moved["well"]["x_m"] = 1
    face = solve(moved)
    @test face.steps == result.steps
    @test closeto(face.x_m, result.x_m, 1e-12)
    for step in result.steps
        @test closeto(face.heads[step], result.heads[step], 1e-9)
    end
    for (row, expected) in zip(face.budget, result.budget)
        @test closeto(collect(row), collect(expected), 1e-8)
    end
    balance(moved, face)

    # Decimal faces can fall on opposite sides of their intended face in binary64.
    for (length_m, face_x, center_x, left_x) in ((1, 0.3, 0.35, 0.299), (0.2, 0.06, 0.07, 0.059))
        variant = deepcopy(model)
        variant["cells"] = 10
        variant["length_m"] = length_m
        variant["interface_m"] = length_m / 2
        variant["well"]["x_m"] = face_x
        on_face = solve(variant)
        balance(variant, on_face)
        variant["well"]["x_m"] = center_x
        in_cell = solve(variant)
        for step in on_face.steps
            @test closeto(in_cell.heads[step], on_face.heads[step], 1e-9)
        end
        for (row, expected) in zip(in_cell.budget, on_face.budget)
            @test closeto(collect(row), collect(expected), 1e-8)
        end
        variant["well"]["x_m"] = left_x
        left = solve(variant)
        @test maximum(abs.(on_face.heads[variant["steps"]] .- left.heads[variant["steps"]])) > 1e-9
    end
end

@testset "closed-recharge" begin
    model = case("verification/recharge.json")
    model["left"] = Dict("kind" => "inflow", "value" => 0)
    model["right"] = Dict("kind" => "inflow", "value" => 0)
    model["output_steps"] = collect(0:model["steps"])
    result = solve(model)
    for step in result.steps
        expected = 2 + (0.25 / 0.125) * step * model["dt_day"]
        @test closeto(result.heads[step], fill(expected, model["cells"]), steady_limit(model, expected))
    end
    for row in result.budget
        @test closeto(collect(row[1:5]), [0, 0, 1, 0, 1], steady_limit(model, 1))
    end
    balance(model, result)

    # At this datum the representable storage increments cannot match the source.
    huge = deepcopy(model)
    huge["initial_head_m"] = 2.0^55
    huge["storativity"] = 1
    huge["output_steps"] = [0, huge["steps"]]
    @test_throws BalanceError solve(huge)
end
