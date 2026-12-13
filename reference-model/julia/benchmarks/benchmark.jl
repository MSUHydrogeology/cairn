# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Usage: julia --project=. benchmarks/benchmark.jl cases/benchmark.json REVISION [HARDWARE]
using Groundwater
using JSON
using Statistics: median
using Profile

"""
Promises:
- REFERENCES gives each workload's reference head and its head and volume tolerances.
"""
const REFERENCES = Dict("bench-small" => (0.266529629940, 0.005, 0.0004), "bench-large" => (0.263696260131, 0.0015, 0.00012))
"""
Promises:
- STORAGE_REFERENCE is the stored water (m2) both workloads must reach.
"""
const STORAGE_REFERENCE = 0.0436176191392

"""
Promises:
- check throws when a solved workload misses the per-step balance tolerance or its reference head or volume
  tolerance, and returns the checked head, volumes and largest residual.
"""
function check(model, result)
    head_reference, head_limit, volume_limit = REFERENCES[model["id"]]
    heads = result.heads[model["steps"]]
    head = heads[model["cells"] ÷ 2]
    width = model["length_m"] / model["cells"]
    stored = model["storativity"] * width * sum(heads .- model["initial_head_m"])
    entered = model["dt_day"] * sum(row[1] + row[2] + row[3] - row[4] for row in result.budget)
    for row in result.budget
        abs(row[6]) <= 1e-9 * max(1.0, sum(abs, row[1:5])) || error("$(model["id"]) failed the per-step balance tolerance")
    end
    (abs(head - head_reference) <= head_limit && abs(stored - STORAGE_REFERENCE) <= volume_limit &&
     abs(entered - STORAGE_REFERENCE) <= volume_limit) || error("$(model["id"]) failed its reference head or volume tolerance")
    return (midpoint_left_head_m=head, stored_volume_m2=stored, integrated_input_m2=entered,
            max_balance_residual_m2_day=maximum(abs(row[6]) for row in result.budget))
end

"""
Time fresh in-memory solves of a workload's cases and check each result.

Promises:
- run_benchmark checks the per-step budget, the midpoint-adjacent head and two measures
  of stored water for each workload, outside the timed region.
- It reports five wall times, their median and range and the median time of each solver
  phase (setup, steps, balance) per workload; the command line adds the runtime and the
  supplied host details.
"""
function run_benchmark(workload)
    return map(workload["cases"]) do model
        for _ in 1:workload["warmups"]
            check(model, solve(model))
        end
        seconds = Float64[]
        phases = NamedTuple[]
        checked = nothing
        for _ in 1:workload["repetitions"]
            started = time_ns()
            result = solve(model)
            push!(seconds, (time_ns() - started) / 1e9)
            push!(phases, result.phase_seconds)
            checked = check(model, result)
        end
        phase_medians = Dict(string(name) => median(phase[name] for phase in phases) for name in keys(phases[1]))
        (id=model["id"], cells=model["cells"], steps=model["steps"], wall_seconds=seconds,
         median_seconds=median(seconds), min_seconds=minimum(seconds), max_seconds=maximum(seconds),
         phase_median_seconds=phase_medians, checked...)
    end
end

if abspath(PROGRAM_FILE) == @__FILE__
    length(ARGS) >= 2 || (println(stderr, "usage: julia --project=. benchmarks/benchmark.jl cases/benchmark.json REVISION [HARDWARE]"); exit(2))
    workload = JSON.parsefile(ARGS[1]; dicttype=Dict{String,Any})
    profile = get(ENV, "GROUNDWATER_PROFILE", "")
    if isempty(profile)
        cases = run_benchmark(workload)
    else
        run_benchmark(workload)  # compile first, so the profile shows the solve
        Profile.clear()
        cases = @profile run_benchmark(workload)
        open(io -> Profile.print(IOContext(io, :displaysize => (1000, 200)); format=:flat, sortedby=:count), profile, "w")
    end
    report = Dict("hardware" => length(ARGS) >= 3 ? ARGS[3] : string(Sys.ARCH), "os" => string(Sys.KERNEL),
                  "runtime" => "julia $VERSION", "source_revision" => ARGS[2], "warmups" => workload["warmups"],
                  "repetitions" => workload["repetitions"], "cases" => cases)
    println(JSON.json(report, 2))
end
