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

function run_case(model, warmups, repetitions)
    for _ in 1:warmups
        check(model, solve(model))
    end
    seconds = Float64[]
    phases = NamedTuple[]
    checked = nothing
    for _ in 1:repetitions
        started = time_ns()
        result = solve(model)
        push!(seconds, (time_ns() - started) / 1e9)
        push!(phases, result.phase_seconds)
        checked = check(model, result)
    end
    phase_medians = Dict(string(name) => median(phase[name] for phase in phases) for name in keys(phases[1]))
    return (id=model["id"], cells=model["cells"], steps=model["steps"], wall_seconds=seconds,
            median_seconds=median(seconds), min_seconds=minimum(seconds), max_seconds=maximum(seconds),
            phase_median_seconds=phase_medians, checked...)
end

"""
Time fresh in-memory solves of each workload case, check every run and return the SPEC.md report as JSON text.

Promises:
- benchmark_report solves and checks every warm-up and timed run of each workload case
  (the per-step budget, the head and two measures of stored water, outside the timed
  region) and throws when a check fails.
- It returns one JSON object with exactly the SPEC.md report fields: the hardware label
  (the machine architecture when none is given), the OS, the Julia runtime, the revision,
  the schedule, and per case the wall time of every timed run, their median, minimum and
  maximum, the median time of each solver phase (setup, steps, balance) and the checked
  values of the last timed run.
"""
function benchmark_report(workload, revision, hardware="")
    cases = [run_case(model, workload["warmups"], workload["repetitions"]) for model in workload["cases"]]
    report = Dict("hardware" => isempty(hardware) ? string(Sys.ARCH) : hardware, "os" => string(Sys.KERNEL),
                  "runtime" => "julia $VERSION", "source_revision" => revision, "warmups" => workload["warmups"],
                  "repetitions" => workload["repetitions"], "cases" => cases)
    return JSON.json(report, 2)
end

if abspath(PROGRAM_FILE) == @__FILE__
    length(ARGS) >= 2 || (println(stderr, "usage: julia --project=. benchmarks/benchmark.jl cases/benchmark.json REVISION [HARDWARE]"); exit(2))
    workload = JSON.parsefile(ARGS[1]; dicttype=Dict{String,Any})
    hardware = length(ARGS) >= 3 ? ARGS[3] : ""
    profile = get(ENV, "GROUNDWATER_PROFILE", "")
    if isempty(profile)
        text = benchmark_report(workload, ARGS[2], hardware)
    else
        benchmark_report(workload, ARGS[2], hardware)  # compile first, so the profile shows the solve
        Profile.clear()
        text = @profile benchmark_report(workload, ARGS[2], hardware)
        open(io -> Profile.print(IOContext(io, :displaysize => (1000, 200)); format=:flat, sortedby=:count), profile, "w")
    end
    println(text)
end
