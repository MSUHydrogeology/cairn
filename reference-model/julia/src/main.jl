# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - The run command writes the SPEC.md CSV tables and refuses a nonfinite final time
#   before creating its output directory.
# - The plot command writes the SVG with positive-time head profiles.
# Usage: julia --project=. src/main.jl run|plot case.json destination
using Groundwater

function main(arguments)
    if length(arguments) != 3 || !(arguments[1] in ("run", "plot"))
        println(stderr, "usage: julia --project=. src/main.jl run|plot case.json destination")
        return 2
    end
    command, case_file, destination = arguments
    try
        model = load_case(case_file)
        result = solve(model)
        command == "run" ? write_tables(model, result, destination) : write_svg(model, result, destination)
    catch error
        error isa Union{ArgumentError,BalanceError,SystemError,KeyError} || rethrow()
        println(stderr, "groundwater: ", sprint(showerror, error))
        return 1
    end
    return 0
end

exit(main(ARGS))
