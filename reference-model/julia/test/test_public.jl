# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Guards:
# - src/Groundwater.jl::Groundwater.execute
# - src/Groundwater.jl::Groundwater.write_tables
# - src/Groundwater.jl::Groundwater.BUDGET_HEADER
# - src/Groundwater.jl::Groundwater.HEAD_HEADER
# - src/Groundwater.jl::Groundwater.write_svg
# - src/Groundwater.jl::Groundwater.escape
# - src/Groundwater.jl::Groundwater.exact
# - src/Groundwater.jl::Groundwater.profiles
# - src/Groundwater.jl::Groundwater.shown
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
# - cases/demo.json
# Whole-file guard reasons:
# cases/demo.json — document
using Test
using Groundwater
using JSON
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "support.jl"))

@testset "demo tables" begin
    model = case("demo.json")
    result = solve(model)
    mktempdir() do out
        write_tables(model, result, out)
        read_rows(name) = [split(line, ',') for line in split(strip(read(joinpath(out, name), String)), '\n')]
        heads = read_rows("heads.csv")
        budget = read_rows("budget.csv")
        @test heads[1] == ["step", "time_day", "x_m", "head_m"]
        @test budget[1] == ["step", "time_day", "left_in_m2_day", "right_in_m2_day", "recharge_m2_day",
                            "well_out_m2_day", "storage_m2_day", "residual_m2_day"]
        @test length(heads) - 1 == length(model["output_steps"]) * model["cells"]
        @test length(budget) - 1 == model["steps"]
        @test all(value -> isfinite(parse(Float64, value)), vcat(heads[2:end]..., budget[2:end]...))
        for (i, row) in enumerate(heads[2:end])
            step = model["output_steps"][(i - 1) ÷ model["cells"] + 1]
            cell = (i - 1) % model["cells"] + 1
            @test parse(Int, row[1]) == step
            @test abs(parse(Float64, row[2]) - step * model["dt_day"]) <= 1e-12
            @test abs(parse(Float64, row[3]) - result.x_m[cell]) <= 1e-12
            @test parse(Float64, row[4]) == result.heads[step][cell]
        end
        for (i, row) in enumerate(budget[2:end])
            @test parse(Int, row[1]) == i
            @test abs(parse(Float64, row[2]) - i * model["dt_day"]) <= 1e-12
            @test [parse(Float64, value) for value in row[3:end]] == collect(result.budget[i])
        end
        balance(model, result)
    end
end

attribute(tag, name) = (m = match(Regex("$name=\"([^\"]*)\""), tag); m === nothing ? nothing : m[1])

@testset "demo plot" begin
    model = case("demo.json")
    result = solve(model)
    mktempdir() do out
        path = joinpath(out, "heads.svg")
        write_svg(model, result, path)
        svg = read(path, String)
        labels = Set(m[1] for m in eachmatch(r"<text[^>]*>([^<]*)</text>", svg))
        for label in ("Distance (m)", "Head (m)", "Time (days)")
            @test label in labels
        end
        for kind in ("Model", "Exact"), time in (0.025, 0.05, 0.1)
            @test "$kind, $time days" in labels
        end
        curves = Dict("$(attribute(m.match, "data-kind"))/$(attribute(m.match, "data-step"))" => m.match
                      for m in eachmatch(r"<polyline[^>]*>", svg))
        @test length(curves) == 6
        numbers(text) = parse.(Float64, split(text))
        for (step, time) in ((32, 0.025), (64, 0.05), (128, 0.1))
            modeled, exact = curves["model/$step"], curves["exact/$step"]
            @test attribute(modeled, "stroke") == attribute(exact, "stroke")
            @test attribute(exact, "stroke-dasharray") !== nothing && attribute(modeled, "stroke-dasharray") === nothing
            @test parse(Float64, attribute(exact, "data-time-day")) == time
            xs = numbers(attribute(exact, "data-x-m"))
            @test xs == [0.0; result.x_m; 1.0]
            @test numbers(attribute(modeled, "data-head-m")) == result.heads[step]
            expected = [1 - x - 2 / pi * fsum(sin(n * pi * x) * exp(-time * (n * pi)^2) / n for n in 1:16) for x in xs]
            @test closeto(numbers(attribute(exact, "data-head-m")), expected, 1e-9)
            points = [parse.(Float64, split(p, ',')) for p in split(attribute(exact, "points"))]
            (x0, y1), (x1, y0) = points[1], points[end]
            @test x0 < x1 && y1 < y0
            for ((px, py), x, h) in zip(points, xs, expected)
                @test abs((px - x0) / (x1 - x0) - x) <= 1e-9
                @test abs((py - y0) / (y1 - y0) - h) <= 1e-9
            end
        end
    end
end

@testset "invalid cases" begin
    for (field, value) in (("interface_m", 0.51), ("output_steps", [0, 64, 64]), ("storativity", NaN))
        model = case("demo.json")
        model[field] = value
        @test_throws ArgumentError solve(model)
    end
    overflow = case("demo.json")
    overflow["dt_day"] = 1e308
    overflow["steps"] = 2
    overflow["output_steps"] = [0, 2]
    overflow["left"]["value"] = 0
    @test_throws ArgumentError solve(overflow)
    # The public run command refuses the same case before it creates its output directory.
    mktempdir() do out
        path = joinpath(out, "overflow.json")
        write(path, JSON.json(overflow))
        destination = joinpath(out, "outputs")
        @test_throws ArgumentError execute("run", path, destination)
        @test !ispath(destination)
    end
end
