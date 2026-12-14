# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
# Promises:
# - Run exactly the requested test files through Julia's Test library, each in a module of its own,
#   and report every top-level test set as one case with its outcome.
# - Report broken and skipped tests as incomplete, never as passed, with a skip line for the first of them:
#   @test_skip skipped, @test_broken xfailed, the expression as the reason (a string literal as itself).
# - Report Julia's own folder and version, and refuse a request that names another driver or a
#   package that resolves to a path other than the requested one.
# The request arrives on standard input and the report leaves on the descriptor named by
# CAIRN_REPORT_FD, both as tab-separated lines (see languages/launch.py).
using Test

mutable struct CairnSet <: Test.AbstractTestSet
    description::String
    results::Vector{Any}
    started::Float64
    seconds::Float64
    CairnSet(description; kwargs...) = new(String(description), Any[], time(), 0.0)
end

Test.record(set::CairnSet, child::Test.AbstractTestSet) = (push!(set.results, child); child)
Test.record(set::CairnSet, result::Test.Result) = (result isa Union{Test.Fail,Test.Error} && println(result); push!(set.results, result); result)
function Test.finish(set::CairnSet)
    set.seconds = time() - set.started
    Test.get_testset_depth() != 0 && Test.record(Test.get_testset(), set)
    return set
end

function tally(set, counts=[0, 0, 0])  # passed, failed, broken
    for result in set.results
        if result isa CairnSet
            tally(result, counts)
        elseif result isa Union{Test.Fail,Test.Error}
            counts[2] += 1
        elseif result isa Test.Broken
            counts[3] += 1
        elseif result isa Test.Pass
            counts[1] += 1
        end
    end
    return counts
end

function outcome(set)
    passed, failed, broken = tally(set)
    failed > 0 && return "failed"
    (broken > 0 || passed == 0) && return "incomplete"
    return "passed"
end

field(text) = replace(string(text), r"[\t\r\n]" => " ")

function broken(set)  # the first Broken result of a set and its children, or nothing
    for result in set.results
        found = result isa CairnSet ? broken(result) : result isa Test.Broken ? result : nothing
        found === nothing || return found
    end
    return nothing
end

function skip_fields(result)  # the kind and reason a skip line gives a Broken result
    text = result.orig_expr isa AbstractString ? result.orig_expr : string(result.orig_expr)
    text = strip(replace(text, r"[\p{C}\p{Z}]+" => " "))
    return (result.test_type === :skipped ? "skipped" : "xfailed", isempty(text) ? "-" : text)
end

function main()
    request = Dict{String,Any}("files" => Tuple{String,String}[], "packages" => Tuple{String,String}[])
    for line in split(read(stdin, String), '\n'; keepempty=false)
        fields = split(line, '\t')
        if fields[1] == "file"
            push!(request["files"], (String(fields[2]), String(fields[3])))
        elseif fields[1] == "package"
            push!(request["packages"], (String(fields[2]), String(fields[3])))
        else
            request[String(fields[1])] = String(fields[2])
        end
    end
    report = Base.fdio(parse(Int, ENV["CAIRN_REPORT_FD"]))
    out = String[]
    finish(lines) = (write(report, join(vcat(lines, "end"), "\n"), "\n"); flush(report); exit(0))
    if get(request, "protocol", "") != "1" || get(request, "driver", "") != abspath(PROGRAM_FILE)
        finish(["refuse\tdriver"])
    end
    for (name, path) in request["packages"]
        id = Base.identify_package(name)
        if id === nothing || Base.locate_package(id) != path
            finish(["refuse\torigin"])
        end
    end
    push!(out, "commit\t$(request["commit"])", "runtime\t$(field(Sys.BINDIR))\t$(field(VERSION))")
    for (index, (name, absolute)) in enumerate(request["files"])
        file_module = Module(Symbol("CairnFile", index), true)
        Core.eval(file_module, :(include(path) = Base.include($file_module, path)))  # a bare module has no include
        set = @testset CairnSet "file" begin
            Base.include(file_module, absolute)
        end
        push!(out, "file\t$(field(name))\t$(field(absolute))")
        planned, rows, skips = String[], String[], String[]
        counts = Dict{String,Int}()
        function add(case, child, seconds)
            counts[case] = get(counts, case, 0) + 1
            unique = counts[case] == 1 ? case : "$case ($(counts[case]))"
            label = outcome(child)
            push!(planned, "plan\t$(field(name))\t$(field(unique))")
            push!(rows, "case\t$(field(name))\t$(field(unique))\t$label\t$seconds")
            first = label == "incomplete" ? broken(child) : nothing
            if first !== nothing
                kind, why = skip_fields(first)
                push!(skips, "skip\t$(field(name))\t$(field(unique))\t$kind\t$why\t-")
            end
        end
        direct = [r for r in set.results if !(r isa CairnSet)]
        if !isempty(direct)
            level = CairnSet("file level")
            append!(level.results, direct)
            add("(file level)", level, set.seconds)
        end
        for child in set.results
            child isa CairnSet && add(child.description, child, child.seconds)
        end
        append!(out, planned, rows, skips)
    end
    finish(out)
end

main()
