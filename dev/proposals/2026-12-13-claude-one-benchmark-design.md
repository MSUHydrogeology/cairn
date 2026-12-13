# One benchmark design for every reference copy

**Author**: Claude
**Status**: proposed
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Proposed at light tier. The ten reference copies keep their own benchmark programs but follow one design, which `SPEC.md` states and each copy's benchmark test checks. Every program reads the cases and schedule from `cases/benchmark.json`, checks every run including the warm-up, times only the solve, and prints the same JSON report. `SPEC.md` lists the report's fields, so a copy that drifts fails its own test.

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
