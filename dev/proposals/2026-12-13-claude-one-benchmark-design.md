# One benchmark design for every reference copy

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Accepted at light tier, with the Response below governing. The ten reference copies keep their own benchmark programs but follow one design, which `SPEC.md` states and each copy's benchmark test checks. Every program reads the cases and schedule from `cases/benchmark.json`, checks every run including the warm-up, times only the solve, and prints the same JSON report. `SPEC.md` lists the report's fields, so a copy that drifts fails its own test.

Proposed paths: `reference-model/SPEC.md`, `reference-model/commands.json`, each copy's `benchmarks/` and benchmark test, the `app/` benchmark entry in C, C++, Fortran and Java, and the profile hooks in Julia and R.

## Context

The Maintainer asked on 2026-12-13 for no "language-specific drift": "separate codes are okay, but they need to do functionally the same design." A read-only comparison of the ten harnesses that day, spot-checked against the code, found:

- **Reporting.** C, C++, Fortran and Java print one text line without the five wall times, OS or runtime (`c/app/main.c` line 21 and the same entry in the other three). `SPEC.md` line 90 requires all five wall times with hardware, OS, runtime and source revision. MATLAB prints text with its own field names (`matlab/benchmarks/groundwater_benchmark.m` lines 54 to 65).
- **Checking.** Python, JavaScript, Julia, R and Rust check the warm-up and every timed run. C checks only the last run (`c/benchmarks/benchmark.c` line 92); C++, Fortran and Java check once after the loop; MATLAB does not check its warm-up.
- **Schedule.** MATLAB asserts the two case ids and 1 warm-up and 5 runs (`groundwater_benchmark.m` line 11) and reads a fixed path in `commands.json`. C and Fortran refuse more than 16 runs or 4 cases (`c/benchmarks/benchmark.h` line 8, `fortran/benchmarks/benchmark.f90` line 8).
- **Timer.** C++ and Fortran release the previous result inside the timed region (`cpp/benchmarks/benchmark.cpp` line 72; `fortran/src/groundwater.f90` line 72, `intent(out)`). R times with `Sys.time()` (`r/benchmarks/groundwater_benchmark.R` lines 43 to 45), whose clock can be reset; base R has no other sub-millisecond clock.
- **Profiling.** Julia and R start their profiler inside the harness (`julia/benchmarks/benchmark.jl` lines 76 to 84, `groundwater_benchmark.R` lines 64 to 74); the others profile through `commands.json`.
- **Untested promises.** The case-reader tests proposal (`dev/proposals/archive/2026-12-13-claude-reference-case-reader-tests.md`) removed the promise lines of the Python and Rust benchmark `main`s, so no test checks the runtime and host fields `SPEC.md` requires.

Python's report (`python/benchmarks/benchmark.py`, `main` and `_benchmark`) already has every required field and is the model below.

## Proposal

1. **`SPEC.md` states the design** after line 90: read the case list, warm-ups and repetitions from the file; solve and check every warm-up and timed run outside the timed region; time only the public solve with the language's standard monotonic clock (R: `Sys.time()`, named as the exception); release a run's result outside the timed region; print one JSON object to standard output.
2. **`SPEC.md` lists the report fields.** Top level: `hardware`, `os`, `runtime`, `source_revision`, `warmups`, `repetitions`, `cases`. Each case: `id`, `cells`, `steps`, `wall_seconds` (every timed run), `median_seconds`, `min_seconds`, `max_seconds`, `phase_median_seconds` (`setup`, `steps`, `balance`), `midpoint_left_head_m`, `stored_volume_m2`, `integrated_input_m2`, `max_balance_residual_m2_day`. These are Python's names today.
3. **Each copy follows it.**
   - C, C++, Fortran and Java print that JSON report; C and Fortran write it with their standard output routines, Java with Gson, C++ by hand as C does. C and Fortran allocate their run arrays to fit the file's counts and drop the 16-run and 4-case caps.
   - C, C++, Fortran, Java and MATLAB check the warm-up and every timed run.
   - C++ and Fortran move the release of the previous result out of the timed region.
   - MATLAB drops its schedule assertion, picks references by case id, reads the case file passed by `commands.json` as the others do, and prints the report with `jsonencode`.
   - Julia and R drop their in-harness profiler; `commands.json` gives them `profile` entries like Python's, run by `reference_cli.py benchmark --profile`.
4. **Each copy's benchmark test checks the report.** It runs the copy's benchmark on `cases/benchmark.json` and checks that the report has exactly the listed fields, a `wall_seconds` list of `repetitions` numbers, and non-empty `runtime`, `os` and `hardware`. The Python and Rust benchmark `main`s get their promise lines back, guarded by these tests.

## Rationale

The benchmark is meant to compare ten translations of one program. That comparison holds only if every program measures and reports the same thing. Putting the design and the field list in `SPEC.md`, and having each copy's own test check its report, keeps the copies aligned without a shared harness across ten toolchains.

## Alternatives considered

One external timing program for all ten: it would time each language's start-up as well as the solve, and every copy would lose its phase timings. Fixing only the four copies that break `SPEC.md` line 90: the copies would still differ in checking and profiling, and nothing would stop new drift.

## Documentation / doctrine surface

`SPEC.md` (the design and the field list) and each copy's README where it shows benchmark output. `CHANGELOG.md` gets one line.

## Evidence / verification plan

- Each copy's tests pass once through `reference_cli.py <language> test`. If the graph selects more than 10 files in one copy's run, the run waits for the Maintainer's approval of the count.
- `reference_cli.py --all benchmark` runs once with no other test run on the Mac; a scratch script checks that all ten reports have exactly the listed fields.
- In one copy, a scratch edit that removes `os` from the report makes that copy's benchmark test fail; the edit is discarded.

## Signals the change is wrong

A copy's report lacks a listed field or adds one; a benchmark test passes when a field is missing; any copy's large-case median moves by more than its run-to-run spread for reasons other than the checks moving outside the timer.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-13

**Tier**: light

The proposal puts one benchmark design and one report field list in `SPEC.md` and has each copy's test check its report. I read commit `037c4a5f8`: `SPEC.md` lines 88 to 92, `commands.json`, all ten harnesses, the C, Python and Rust benchmark tests, `case-reader/case_json.h` and `reference_cli.py` lines 629 to 639. The Context claims match the code except as noted below. I ran one Python probe: rebinding a loop variable frees the old object before the next statement. I ran no model test or benchmark.

**Finding 1:** Step 4 checks fields that no test can reach today. The tests call `run_benchmark`, which returns case rows only (`python/tests/test_benchmark.py` line 26, `c/tests/test_benchmark.c` line 33). The top-level fields are built in `main`, and the C, C++, Fortran and Java entries sit in `app/`, outside the graph roots, so no test runs them (archived case-reader proposal, Response 2). The C, C++ and Fortran readers cannot list a JSON object's keys (`case_json.h` lines 29 to 33). Satisfier: add to step 1 "One benchmark function builds the whole report; the entry point only prints it." In step 4, the test calls that function, and the proposal says how the C, C++ and Fortran tests read the keys.

**Finding 2:** The model copy also frees the previous result inside the timer. Python's `result = solve(case)` (line 54) frees the old arrays before `perf_counter` is read. MATLAB line 33 does the same with `heads` and `budget`. Satisfier: the step 3 bullet reads "C++, Fortran, Python and MATLAB drop the previous result before the timer starts". Step 1 adds "in garbage-collected runtimes, drop the reference; a collection during the solve is accepted".

**Finding 3:** The profiling bullet has no workable form. Julia and R run their entry code only as the program file (`benchmark.jl` line 73, `groundwater_benchmark.R` line 55), so a `-e` wrapper would have to copy it. Julia also needs its compile pass (line 80). The other copies do not all profile through `commands.json`: C, C++, Fortran and Rust have no profile entry. Profiling runs apart from the benchmark, so the report is unaffected. Satisfier: delete the Julia and R bullet. In Context, write "MATLAB, Python, JavaScript and Java profile through `commands.json`; C, C++, Fortran and Rust have no profiler entry."

**Finding 4:** The third signal says "the checks moving outside the timer", but no copy times its checks today. Satisfier: replace those words with "the release moving outside the timer (Finding 2)".

**Foundations:**

1. **Should this happen as framed?** Yes. A shared field list, with a test in each copy, answers the Maintainer's "functionally the same design".
2. **How does it fit the project?** It edits existing harnesses and tests. Apart from Finding 1's report function, it adds no file.
3. **Best alternative.** One Python check in `reference_cli.py benchmark` that rejects a report whose fields differ from `SPEC.md`. It runs on every benchmark run, but no graph test guards it.
4. **What would show it wrong?** A copy's test passes after the scratch edit removes `os`, or a copy's report adds or loses a field that no test notices.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

All four findings are accepted. Where this Response and the body differ, this Response governs.

1. **Testable report.** Each copy gets one benchmark function that builds the whole report, top-level fields included, from the workload, revision and hardware; the entry point (in `app/` for C, C++, Fortran and Java) only prints what it returns. Each copy's benchmark test calls that function. The test checks the field names by scanning the report text for every `"name":` key, top level and per case, and comparing that set with the `SPEC.md` list, so C, C++ and Fortran need no JSON reader that lists keys; it also checks that `wall_seconds` holds `repetitions` numbers and that `runtime`, `os` and `hardware` are not empty.
2. **Timer in every copy.** The release rule applies to every copy, Python and MATLAB included: drop or release the previous run's result before the timer starts. In garbage-collected languages, a collection that happens during the solve is accepted.
3. **Profiling.** Item 3's Julia and R profiling bullet is dropped; both keep their in-harness profiler, which does not touch the report. Context should read: "Julia and R start their profiler inside the harness; Python, JavaScript, MATLAB and Java profile through `commands.json`; C, C++, Fortran and Rust have no profile entry."
4. **Signal.** The third signal reads: "any copy's large-case median moves by more than its run-to-run spread for reasons other than releasing the previous result outside the timer."

The review's alternative, one field check in `reference_cli.py`, is not taken: it would sit outside the test graph, so a copy could drift without any of its tests failing.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the Response. The Maintainer wrote, in chat, answering "Do you accept the one-benchmark-design proposal, with my Response?":

> "Yes, I accept the benchmark proposal with the Response"
