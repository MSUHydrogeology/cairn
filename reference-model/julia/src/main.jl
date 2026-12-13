# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Usage: julia --project=. src/main.jl run|plot case.json destination
using Groundwater

"""
Run the run or plot command through `execute`, which holds its promises; return the exit status.
"""
function main(arguments)
    if length(arguments) != 3 || !(arguments[1] in ("run", "plot"))
        println(stderr, "usage: julia --project=. src/main.jl run|plot case.json destination")
        return 2
    end
    command, case_file, destination = arguments
    try
        execute(command, case_file, destination)
    catch error
        error isa Union{ArgumentError,BalanceError,SystemError,KeyError} || rethrow()
        println(stderr, "groundwater: ", sprint(showerror, error))
        return 1
    end
    return 0
end

exit(main(ARGS))
