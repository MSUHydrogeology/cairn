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
# - cases/validation/two-zone.json
# - cases/validation/observations.csv
# Whole-file guard reasons:
# cases/validation/two-zone.json — document
# cases/validation/observations.csv — document
using Test
using Groundwater
include(joinpath(@__DIR__, "..", "setup_groundwater.jl"))
include(joinpath(@__DIR__, "support.jl"))

@testset "validation" begin
    model = case("validation/two-zone.json")
    result = solve(model)
    heads = result.heads[model["steps"]]
    lines = split(strip(read(case_path("validation", "observations.csv"), String)), '\n')
    columns = split(lines[1], ',')
    rows = [Dict(zip(columns, split(line, ','))) for line in lines[2:end]]
    holdout = filter(row -> row["split"] == "holdout", rows)
    @test length(holdout) == 6
    errors = map(holdout) do row
        index = findfirst(==(parse(Float64, row["x_m"])), result.x_m)
        @test index !== nothing
        heads[index] - parse(Float64, row["observed_head_m"])
    end
    rmse = sqrt(sum(errors .^ 2) / length(errors))
    @test rmse <= 0.125
    @test abs(rmse - 0.0524402658411) <= 1e-9
    balance(model, result)
end
