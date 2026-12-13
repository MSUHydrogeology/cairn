# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
using Test
using Groundwater

"""
True when every pair of values differs by at most `tolerance`.

Promises:
- closeto gives a tolerance check the test files share.
"""
closeto(actual, expected, tolerance) = length(actual) == length(expected) && all(abs.(actual .- expected) .<= tolerance)

"""
The steady limit of SPEC.md: 512 eps N times the larger of one and the largest reference magnitude.

Promises:
- steady_limit gives a tolerance the test files share.
"""
steady_limit(model, expected) = 512 * eps(Float64) * model["cells"] * max(1.0, maximum(abs.(expected)))

"""
Check each step's residual and the end-to-end storage balance of a solved case.

Promises:
- balance gives a tolerance check the test files share.
"""
function balance(model, result)
    for (step, (left, right, recharge, well, storage, residual)) in enumerate(result.budget)
        net = left + right + recharge - well
        scale = max(1.0, abs(left) + abs(right) + abs(recharge) + abs(well) + abs(storage))
        @test abs(residual - (net - storage)) <= 1e-12
        @test abs(residual) / scale <= 1e-9
    end
    if haskey(result.heads, 0) && haskey(result.heads, model["steps"])
        initial, final = result.heads[0], result.heads[model["steps"]]
        change = model["storativity"] * (model["length_m"] / model["cells"]) * fsum(final .- initial)
        input = model["dt_day"] * fsum(row[1] + row[2] + row[3] - row[4] for row in result.budget)
        scale = model["dt_day"] * fsum(abs(value) for row in result.budget for value in row[1:4])
        @test abs(change - input) <= 1e-9 * max(1.0, scale)
    end
end
