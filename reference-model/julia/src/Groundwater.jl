# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
module Groundwater

import JSON

export solve, write_tables, write_svg, load_case, execute, fsum, BalanceError

"""
Promises:
- BalanceError reports a failed water balance; it shows as "BalanceError: " and its message.
"""
struct BalanceError <: Exception
    message::String
end
Base.showerror(io::IO, error::BalanceError) = print(io, "BalanceError: ", error.message)

struct Result
    x_m::Vector{Float64}
    steps::Vector{Int}                    # the requested output steps, in order
    heads::Dict{Int,Vector{Float64}}
    budget::Vector{NTuple{6,Float64}}     # left, right, recharge, well, storage, residual
end

"""
Sum of finite numbers by Shewchuk's partials, so storage and residual do not depend on term order.

Promises:
- fsum sums finite numbers by exact partials, so the total does not depend on term order.
"""
function fsum(values)
    partials = Float64[]
    for value in values
        x = Float64(value)
        kept = 0
        for y in partials
            abs(x) < abs(y) && ((x, y) = (y, x))
            high = x + y
            low = y - (high - x)
            low != 0 && (partials[kept += 1] = low)
            x = high
        end
        resize!(partials, kept)
        push!(partials, x)
    end
    total = 0.0
    for part in partials
        total += part
    end
    return total
end

const EPSILON = 2.0^-52

function field(model, name)
    haskey(model, name) || throw(ArgumentError("$name is required"))
    return model[name]
end

function number(model, name; positive=false)
    value = field(model, name)
    (value isa Real && !(value isa Bool) && isfinite(value)) || throw(ArgumentError("$name must be a finite number"))
    positive && value <= 0 && throw(ArgumentError("$name must be positive"))
    return Float64(value)
end

function integer(model, name, minimum)
    value = field(model, name)
    (value isa Integer && !(value isa Bool) && value >= minimum) ||
        throw(ArgumentError("$name must be an integer of at least $minimum"))
    return Int(value)
end

function boundary(model, side)
    entry = field(model, side)
    kind = field(entry, "kind")
    kind in ("head", "inflow") || throw(ArgumentError("$side.kind must be head or inflow"))
    return kind, number(entry, "value")
end

within_balance(error, scale) = isfinite(error) && isfinite(scale) && abs(error) <= 1e-9 * max(1, scale)

"""
Use the SPEC.md fields of a case (a dictionary) and return centers, requested heads and budget rates.

Promises:
- solve conserves water with backward Euler, half-cell fixed-head faces, series
  resistance at interfaces, inward-signed end rates and one cell extraction.
- Output heads include exactly the requested steps in order. Each budget row has
  left, right, recharge, well, storage and residual rates in order.
- A well on a cell face goes to the right-hand cell by the SPEC.md floating-point
  tie rule. The right end belongs to the final cell.
- Invalid case fields, including overflow at the final time, throw an ArgumentError
  and a failed balance throws a BalanceError.
"""
function solve(model)
    (model isa AbstractDict && get(model, "id", nothing) isa AbstractString && !isempty(model["id"])) ||
        throw(ArgumentError("id must be a nonempty string"))
    count = integer(model, "cells", 2)
    steps = integer(model, "steps", 1)
    requested = field(model, "output_steps")
    (requested isa AbstractVector && !isempty(requested) &&
        all(n -> n isa Integer && !(n isa Bool) && 0 <= n <= steps, requested) &&
        all(i -> requested[i-1] < requested[i], 2:length(requested))) ||
        throw(ArgumentError("output_steps must be increasing integers from zero through steps"))
    output = Set{Int}(requested)

    length_m = number(model, "length_m"; positive=true)
    width = length_m / count
    dt = number(model, "dt_day"; positive=true)
    isfinite(steps * dt) || throw(ArgumentError("final time (steps times dt_day) must be finite"))
    storage_per_m = number(model, "storativity"; positive=true) * width
    storage = storage_per_m / dt
    initial = number(model, "initial_head_m")
    thickness = number(model, "thickness_m"; positive=true)
    left_t = thickness * number(model, "k_left_m_day"; positive=true)
    right_t = thickness * number(model, "k_right_m_day"; positive=true)
    face_position = number(model, "interface_m") / width
    split = Int(round(face_position))
    (0 < split < count && abs(face_position - split) <= 64 * EPSILON * count) ||
        throw(ArgumentError("interface_m must be on an interior cell face"))

    recharge = number(model, "recharge_m_day")
    well = field(model, "well")
    location = number(well, "x_m")
    pumping = number(well, "extraction_m2_day")
    (0 <= location <= length_m && pumping >= 0) ||
        throw(ArgumentError("well requires x_m within the domain and nonnegative extraction"))
    coordinate = (location / length_m) * count
    nearest = round(coordinate)
    if 0 < nearest < count && abs(coordinate - nearest) <= 8 * EPSILON * max(1, abs(coordinate))
        coordinate = nearest
    end
    pumped_cell = min(count, Int(floor(coordinate)) + 1)  # one-based

    transmissivity = [fill(left_t, split); fill(right_t, count - split)]
    faces = @. 1 / (width / (2 * transmissivity[1:end-1]) + width / (2 * transmissivity[2:end]))
    diagonal = storage .+ [0.0; faces] .+ [faces; 0.0]
    source = fill(recharge * width, count)
    source[pumped_cell] -= pumping
    boundaries = Tuple{Int,Float64,Float64}[]
    for (cell, side) in ((1, "left"), (count, "right"))
        kind, value = boundary(model, side)
        conductance = kind == "head" ? 2 * transmissivity[cell] / width : 0.0
        diagonal[cell] += conductance
        source[cell] += kind == "head" ? conductance * value : value
        push!(boundaries, (cell, conductance, value))
    end

    # Thomas factorization for off-diagonal entries -faces, reused at every step.
    pivots = copy(diagonal)
    factors = zeros(count - 1)
    for (i, face) in enumerate(faces)
        factors[i] = face / pivots[i]
        pivots[i+1] -= factors[i] * face
    end
    function advance(old)
        new = source .+ storage .* old
        for i in 1:count-1
            new[i+1] += factors[i] * new[i]
        end
        new[count] /= pivots[count]
        for i in count-1:-1:1
            new[i] = (new[i] + faces[i] * new[i+1]) / pivots[i]
        end
        return new
    end

    heads = Dict{Int,Vector{Float64}}()
    budget = NTuple{6,Float64}[]
    head = fill(initial, count)
    0 in output && (heads[0] = copy(head))
    for step in 1:steps
        new = advance(head)
        left, right = ((conductance != 0 ? conductance * (value - new[cell]) : value)
                       for (cell, conductance, value) in boundaries)
        storage_rate = storage * fsum(new .- head)
        rates = (left, right, recharge * length_m, pumping, storage_rate)
        residual = fsum((left, right, rates[3], -pumping, -storage_rate))
        within_balance(residual, fsum(abs.(rates))) || throw(BalanceError("water balance failed at step $step"))
        push!(budget, (rates..., residual))
        head = new
        step in output && (heads[step] = copy(head))
    end

    volume = storage_per_m * fsum(head .- initial)
    input_volume = dt * fsum(row[1] + row[2] + row[3] - row[4] for row in budget)
    volume_scale = dt * fsum(abs(value) for row in budget for value in row[1:4])
    within_balance(volume - input_volume, volume_scale) || throw(BalanceError("water balance failed over the full run"))
    return Result((Float64.(1:count) .- 0.5) .* width, collect(Int, requested), heads, budget)
end

"""
The case dictionary of a JSON file (read with the package the Project.toml pins).

Promises:
- load_case returns the case dictionary of a JSON file and throws when the file cannot be read or parsed.
"""
function load_case(path)
    return JSON.parsefile(path; dicttype=Dict{String,Any})
end

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

const HEAD_HEADER = "step,time_day,x_m,head_m"
const BUDGET_HEADER = "step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day"

"""
Write heads.csv and budget.csv for a solved case into `destination` (created when absent).

Promises:
- write_tables writes the SPEC.md CSV tables at binary64 round-trip precision.
"""
function write_tables(model, result::Result, destination)
    dt = Float64(model["dt_day"])
    mkpath(destination)
    open(joinpath(destination, "heads.csv"), "w") do io
        println(io, HEAD_HEADER)
        for step in result.steps, (x, head) in zip(result.x_m, result.heads[step])
            println(io, step, ",", step * dt, ",", x, ",", head)
        end
    end
    open(joinpath(destination, "budget.csv"), "w") do io
        println(io, BUDGET_HEADER)
        for (step, rates) in enumerate(result.budget)
            println(io, step, ",", step * dt, ",", join(rates, ","))
        end
    end
    return nothing
end

function exact(x, length_m, time, diffusivity, left, right)
    u = x / length_m
    tau = diffusivity * time / length_m^2
    departure = fsum(2 * sin(k * pi * u) * exp(-(k * pi)^2 * tau) / (k * pi) for k in 1:16)
    return right + (left - right) * (1 - u - departure)
end

function profiles(model, result::Result)
    length_m, dt = Float64(model["length_m"]), Float64(model["dt_day"])
    left, right = model["left"], model["right"]
    diffusivity = model["thickness_m"] * model["k_left_m_day"] / model["storativity"]
    reference = left["kind"] == "head" && right["kind"] == "head" &&
                right["value"] == model["initial_head_m"] && model["k_left_m_day"] == model["k_right_m_day"] &&
                model["recharge_m_day"] == 0 && model["well"]["extraction_m2_day"] == 0
    found = NamedTuple[]
    for step in result.steps
        step == 0 && continue
        time = step * dt
        push!(found, (step=step, time=time, kind="Model", xs=result.x_m, heads=result.heads[step]))
        if reference && diffusivity * time / length_m^2 >= 0.025
            xs = [0.0; result.x_m; length_m]
            push!(found, (step=step, time=time, kind="Exact", xs=xs,
                          heads=[exact(x, length_m, time, diffusivity, left["value"], right["value"]) for x in xs]))
        end
    end
    return found
end

escape(text) = replace(string(text), "&" => "&amp;", "<" => "&lt;", ">" => "&gt;", "\"" => "&quot;")
shown(value, digits) = string(parse(Float64, string(round(value; sigdigits=digits))))

"""
Write the positive-time model profiles of a solved case to an SVG file.

Promises:
- write_svg writes the positive-time profiles with labeled exact overlays.
"""
function write_svg(model, result::Result, destination)
    curves = profiles(model, result)
    isempty(curves) && throw(ArgumentError("the plot needs at least one positive output step"))
    low = minimum(minimum(c.heads) for c in curves)
    high = maximum(maximum(c.heads) for c in curves)
    pad = 0.05 * (high - low == 0 ? max(abs(high), 1) : high - low)
    low, high = low - pad, high + pad
    length_m = Float64(model["length_m"])
    left, top, width, height = 82, 42, 526, 300
    bottom = top + height
    legend = bottom + 84
    sx(x) = left + width * x / length_m
    sy(head) = top + height * (high - head) / (high - low)
    out = String[]
    line(x0, y0, x1, y1, color="#334155", extra="") =
        push!(out, "<line x1=\"$x0\" y1=\"$y0\" x2=\"$x1\" y2=\"$y1\" stroke=\"$color\"$extra/>")
    label(x, y, content, attrs="") = push!(out, "<text x=\"$x\" y=\"$y\"$attrs>$(escape(content))</text>")
    push!(out, "<title>$(escape("Groundwater head profiles, $(model["id"])"))</title>")
    push!(out, "<rect width=\"100%\" height=\"100%\" fill=\"white\"/>")
    for index in 0:4
        value = low + (high - low) * index / 4
        line(left, sy(value), left + width, sy(value), "#e2e8f0")
        label(left - 9, sy(value) + 4, shown(value, 3), " text-anchor=\"end\"")
        label(sx(length_m * index / 4), bottom + 19, shown(length_m * index / 4, 3), " text-anchor=\"middle\"")
    end
    line(left, top, left, bottom)
    line(left, bottom, left + width, bottom)
    label(345, bottom + 44, "Distance (m)", " text-anchor=\"middle\"")
    label(24, 192, "Head (m)", " transform=\"rotate(-90 24 192)\" text-anchor=\"middle\"")
    label(left, legend - 20, "Time (days)", " font-weight=\"bold\"")
    palette = ("#1251a0", "#a84515", "#137354", "#7e3987", "#57530d")
    colors = Dict{Int,String}()
    for (index, curve) in enumerate(curves)
        color = get!(colors, curve.step) do
            palette[mod1(length(colors) + 1, length(palette))]
        end
        name = "$(curve.kind), $(shown(curve.time, 6)) days"
        row = legend + 23 * (index - 1)
        points = join(("$(shown(sx(x), 12)),$(shown(sy(h), 12))" for (x, h) in zip(curve.xs, curve.heads)), " ")
        dash = curve.kind == "Exact" ? " stroke-dasharray=\"6 4\"" : ""
        push!(out, "<polyline points=\"$points\" fill=\"none\" stroke=\"$color\" stroke-width=\"2\"$dash" *
                   " data-kind=\"$(lowercase(curve.kind))\" data-step=\"$(curve.step)\" data-time-day=\"$(curve.time)\"" *
                   " data-x-m=\"$(join(curve.xs, " "))\" data-head-m=\"$(join(curve.heads, " "))\">" *
                   "<title>$(escape(name))</title></polyline>")
        line(left, row - 4, left + 26, row - 4, color, dash)
        label(left + 36, row, name)
    end
    rows = legend + 24 * length(curves)
    open(destination, "w") do io
        print(io, "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n",
              "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 650 $rows\" font-family=\"sans-serif\" font-size=\"13\"",
              " role=\"img\" aria-label=\"Groundwater head profiles\">\n", join(out, "\n"), "\n</svg>\n")
    end
    return nothing
end

"""
Run the `run` or `plot` command on a case file and write its output to `destination`; an invalid case throws
before anything is written.

Promises:
- execute runs the public run or plot command on a case file, writing nothing when the case is invalid.
"""
function execute(command, case_file, destination)
    model = load_case(case_file)
    result = solve(model)
    command == "run" ? write_tables(model, result, destination) : write_svg(model, result, destination)
    return nothing
end

end # module
