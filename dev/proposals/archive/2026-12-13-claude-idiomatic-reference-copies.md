# Write each reference copy the way its language is normally written

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Accepted at light tier, with the Response and the Second response. Each of the ten reference-model copies uses its language's normal tools where it now hand-writes a replacement or adds a step only to make the copies' text identical: the built-in sum, standard number formatting and rounding, built-in constants, the linear-algebra and parsing libraries practitioners use (LAPACK in Python, Fortran, C and C++; Julia's standard library; Rust's `serde` derive), ordinary directory creation and the usual data structures. Python and JavaScript also take two ordinary speed-ups. Every copy's benchmark reports where its time goes, and `reference_cli.py benchmark --profile` runs the language's own profiler where it has one. The hand-written SVG plots stay, every refusal of a malformed case stays, and MATLAB keeps `fprintf` for its CSV files because `writetable` loses digits. Then the benchmarks run again on this Mac. Where the body, the Response and the Second response differ, the Second response governs. Implemented on 2026-12-13. Two later Maintainer orders added a graph change so C, C++ and Fortran can link LAPACK, and returned MATLAB to numeric arrays (see Implementation, second part).

Proposed paths: `reference-model/` (the ten copies' `src/`, `app/`, `benchmarks/`, setup files and tests, `SPEC.md` only where it names a copy's internals, and the READMEs), `tests/verify_reference_graph.py` where its checks name a changed structure or crate, and `reference-model/reference_cli.py` for the profile option.

## Context

The Maintainer asked on 2026-12-13 whether numba would speed up the Python copy and what could speed up R and JavaScript. Measured on this Mac (M4 Pro) for the 512-cell, 128-step benchmark case: C 0.69 ms, Python 2.95 ms, JavaScript 6.2 ms, R 32 to 41 ms.

- **Summation.** Nine copies hand-write Shewchuk's exact summation (C `gw_fsum`, `c/src/groundwater.c:23`; Python uses `math.fsum`); MATLAB uses `sum()` (`matlab/src/groundwater_solve.m:87`) and meets the same checks. In R, `fsum` of 512 numbers takes 165 µs against about 1 µs for `sum()`; in JavaScript 27 µs against 0.26 µs. In scratch copies of R (nothing committed), plain `sum()` and a compensated sum both passed all 1,258 R test checks; heads were bit-identical to the exact sum in all 856 values, rates differed by at most 3.6e−15 m²/day, and the benchmark case fell from 38–105 ms to 3.4–3.8 ms (timings shared the Mac with another agent's test run).
- **Tolerances.** `SPEC.md` line 28 compares copies within absolute limits (heads 1e−9 m, rates 1e−8 m²/day); line 34 sets the per-step balance limit at 1e−9 × the rate scale. `reference-model/README.md` lines 66 to 70 compare copies "using the agreement limits in the specification". Nothing requires identical text or a correctly rounded sum.
- **Python solver.** Per step, `cho_solve_banded` takes 7.8 µs and LAPACK's tridiagonal `dpttrs` 1.2 µs.
- **Other unusual code.** A read-only survey on 2026-12-13 listed the items below with file and line; I checked five of its citations against the code.

The Maintainer's choices in chat on 2026-12-13: "Use each language's normal built-in sum"; "I like the other two Python changes"; "Keeping the plotting without graphics libraries--we don't need to mess with that now. 2-8 look good."; "Tables and writetable sound good too"; "Yes, include all four."; and "Okay, you have my approval of this proposal. Go ahead and implement it. Then, run the benchmarks again".

## Proposal

**Speed**
1. **Built-in sums.** Every copy sums with its language's normal sum (`sum` in MATLAB, R and Julia, `np.sum` or `sum` in Python, a plain loop or `reduce` in the others). The exact-summation functions and their order-independence promises are removed.
2. **Python's tridiagonal solve.** Factor once with `scipy.linalg.lapack.dpttrf` and solve each step with `dpttrs`.
3. **JavaScript arrays.** Work in `Float64Array` buffers allocated once and reused each step.

**Idiomatic code (survey items 2 to 8)**

4. **Number text.** Write numbers with the language's standard round-trip formatting (`%.17g`, `std::to_chars`, `Double.toString`, `ES25.17E3` or its equivalent) instead of hand-written shortest-text loops and Python's exponent layout; plot labels use a plain short format such as `%.3g`. C, C++, Fortran, Java, R and Rust, and the label helpers in six copies.
5. **Rounding.** Use the language's ordinary `round`/`nint` in place of round-half-to-even (Rust, C, C++, Fortran, Java). The 64ε and 8ε windows in `SPEC.md` lines 16 and 20 exclude exact halves.
6. **Constants.** Machine epsilon and π from the language (`eps()`, `.Machine$double.eps`, `DBL_EPSILON`, `Number.EPSILON`, `f64::EPSILON`, `epsilon(1.0_dp)`, `M_PI` or its equivalent) instead of typed literals.
7. **Library solvers.** Julia uses `SymTridiagonal` with `ldlt`; Fortran uses LAPACK `dpttrf`/`dpttrs` if the build already links LAPACK, otherwise it keeps its solver. JavaScript, Rust, C, C++ and Java keep their hand-written solvers, the normal choice there.
8. **Case reading.** Rust derives `Deserialize` into a struct, Java reads with `Gson.fromJson` into a class, C++ uses the C reader it shares today unless a JSON library is already a dependency. Readers stop rejecting unknown keys and drop size caps the spec does not set; every required field is still required (`SPEC.md`: "Each field is required").
9. **Type checks.** Python, Julia, JavaScript and R stop rejecting booleans and similar values beyond what the spec's range and integer checks already catch.
10. **Directories.** C++ uses `std::filesystem::create_directories`; Fortran keeps its shell call, the only standard route, but quotes the path safely.

**Single-copy items**

11. **MATLAB** writes its tables with `table` and `writetable` in place of the column-number struct.
12. **R** returns heads as a matrix, one row per requested step, beside the step vector, instead of a list keyed by formatted step numbers.
13. **Python** returns heads as a 2-D NumPy array, one row per requested step, instead of tuples of floats.
14. **Rust's** plot code raises an error on a missing value instead of substituting zero.
15. **JavaScript** reads command-line arguments with `util.parseArgs`.

**Out of scope.** The hand-written SVG plots in nine copies stay as they are. The spec-required tolerance rules and balance checks stay.

**Benchmarks.** After the change, run every copy's benchmark once on this Mac and record each median beside the earlier figures.

## Rationale

The reference model shows scientists how one model reads in ten languages. Code that a practitioner of each language would recognize teaches that better than code bent to make ten outputs byte-identical, which the spec does not require. The speed changes come mostly from removing the interpreted exact-sum loops.

## Alternatives considered

Numba for Python: it cannot call `math.fsum` or SciPy's banded solver inside compiled code, adds a large pinned dependency and a compile pause per process. Pairwise summation everywhere: slightly more accurate on very large models, but a hand-written function in most languages. Keeping exact summation: about ten times slower in R and JavaScript for no measured difference at these sizes.

## Documentation / doctrine surface

Each copy's README where it describes summation, number output or data structures; `SPEC.md` only if it names a copy's internal structure. No Cairn rule changes.

## Evidence / verification plan

- Each copy's native tests pass once, through the reference CLI in a scratch runs folder (51 test files; accepting this proposal approves that count, as the earlier 51-file run on 2026-12-13 was approved).
- `tests/verify_reference_graph.py` passes for all ten copies.
- Copies agree within the `SPEC.md` line 28 limits on the demo and verification cases, checked once by a scratch script that reads every copy's tables.
- The benchmarks run once per copy on this Mac.

## Signals the change is wrong

A copy's tests or the spec's agreement limits fail; a balance check that passed before fails; a copy becomes slower; or a test that checked a promised behaviour is deleted rather than changed to the new structure.

## Review -- Claude (independent Proposal Reviewer) -- 2026-12-13

**Tier**: light

I read commit `a007d5ce4`: `SPEC.md`, each copy's reader and summation code, `case-reader/`, the `build.json` files, `Cargo.toml` and `tests/verify_reference_graph.py`. I ran `python3` and `julia` one-liners on how they type JSON `true`. I ran no copy's tests and no Gson code; the Gson points below are its documented behaviour.

**Findings:**

1. Item 9 would let Python and Julia accept `"steps": true` as one step: `isinstance(True, int)` and `true isa Integer` are both true, and `true >= 1`, so the range checks do not catch it. R (`is.numeric`, `r/R/groundwater_solve.R:57`) and JavaScript (`typeof`, `Number.isInteger`, `javascript/src/groundwater.js:29,35`) reject booleans with ordinary checks already. Replace item 9 with: "Python and Julia keep their boolean exclusion; R and JavaScript need no change."
2. Item 8, Java: `Gson.fromJson` into a class leaves a missing primitive field at 0 or false and reads a quoted number into a number field. Add: "Java checks after `fromJson` that every field is present and of JSON number type."
3. Item 8, Rust: deriving `Deserialize` needs `serde` with `derive` as a new direct dependency (`Cargo.toml` lists only `serde_json`). Name it, and update the comment at `tests/verify_reference_graph.py:81-82` that says `serde_derive` is not built.
4. Item 8, caps: the shared C reader's `CJ_MAX_STEPS` bounds the fixed array `output_steps[CJ_MAX_STEPS]` (`case-reader/case_json.h:22`). Add: "The shared C reader keeps its size limits, which bound fixed buffers."
5. Item 7: `fortran/build.json` links only `-lm`. State that Fortran keeps its solver.
6. Item 13 lacks R's step vector. Add "beside the step vector" so the 2-D array can still be read by step.
7. Context: eight copies hand-write the exact sum (C, C++, Fortran, Java, JavaScript, Julia, R, Rust); Python uses `math.fsum`. Change "Nine" to "Eight".
8. Signals: only C, Python, JavaScript and R have earlier timings, so name those four in "a copy becomes slower". Change "a test that checked a promised behaviour is deleted" so it excludes the refusals this proposal withdraws: unknown keys, size caps and order-independent sums.

About 30 test files name `fsum` in their Guards lists (for example `c/tests/test_steady.c:8`); the implementation must edit them.

**Foundations:**

1. **Should this happen as framed?** Yes. `SPEC.md` asks for agreement within tolerances, not identical text; the R scratch run supports plain sums.
2. **How does it fit the project?** It changes only `reference-model/` and one graph check, neither on the high-risk list.
3. **Best alternative.** Make only the speed changes (items 1 to 3) and leave the reader and type-check changes (items 8 and 9) out, keeping what each copy already refuses.
4. **What would show it wrong?** A copy accepts a case that `SPEC.md` excludes, or a balance or agreement check fails in a copy other than R, where plain sums have not yet been tested.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

I checked the cited lines at `efc3931fa`. All eight findings are accepted. Where the proposal body and this Response differ, this Response governs.

1. **Item 9 is dropped.** In Python and Julia a JSON `true` is an integer equal to 1, so removing the boolean check would accept `"steps": true` as one step; R and JavaScript already refuse it with their ordinary checks. No copy's type checks change.
2. **Java (item 8).** Java reads the case with `Gson.fromJson` into a class, then checks explicitly that every required field was present and numeric, so a missing field or a quoted number is still refused.
3. **Rust (item 8).** Rust keeps reading through `serde_json::Value`. Deriving `Deserialize` would build `serde_derive` and its tree, which `tests/verify_reference_graph.py` lines 81 to 82 record as not built; this proposal adds no dependency.
4. **The shared C reader (item 8).** The reader C, C++ and Fortran share keeps its size limits, because `CJ_MAX_STEPS` bounds a fixed-size array (`case-reader/case_json.h:22`). It may stop rejecting unknown keys.
5. **Fortran (item 7).** `fortran/build.json` links only `-lm`, so Fortran keeps its own solver. Only Julia changes solver.
6. **Python (item 13).** The 2-D heads array comes with a step vector beside it, as in R's item 12.
7. **Context.** Eight copies hand-write exact summation; Python uses `math.fsum` and MATLAB uses `sum()`.
8. **Signals.** "A copy becomes slower" applies to C, Python, JavaScript and R, the copies with earlier timings. "A test that checked a promised behaviour is deleted" excludes tests of the exact-summation and order-independence promises this proposal removes.

The review's note stands: about 30 test files list `fsum` in their `Guards:` lists, and the implementation edits those lines with the function they guard.

Status: ready for the Maintainer's Decision.

## Second response -- Claude Opus 5.5 (author) -- 2026-12-13

The Maintainer gave three directions in chat on 2026-12-13, before any Decision: "I suspect that table/writetable is gonna be slow. Be sure to check that."; "I think we should use the LAPACK or other language specific libraries. People would use those."; and "I think we should build some basic optimization and profiling into our benchmarking tools." This section folds them in and governs over the body and the first Response where they differ.

**1. MATLAB tables (item 11).** Measured with MATLAB R2026a on this Mac (scratch script, 66,048 rows by 4 columns, median of 5): `writetable` 85.8 ms, the copy's `fprintf` with `%.17g` 76.0 ms. Speed is close, but `writetable` writes 15 significant digits, so only 81,996 of 264,192 values read back exactly; `SPEC.md` line 23 requires round-trip digits, and `writetable` has no precision setting. So `groundwater_solve` returns two tables with named variables in place of the arrays and the column-number struct, and `groundwater_run` keeps writing each table with `fprintf` and `%.17g`.

**2. Libraries practitioners use (items 7 and 8).** This replaces findings 3 and 5 of the first Response.
- **Solvers.** Fortran, C and C++ factor once with LAPACK `dpttrf` and solve each step with `dpttrs`, called through the standard Fortran interface and linked with `-framework Accelerate`. Their builds pass `-isysroot {sdk}`, so they build only on macOS today, where Accelerate is part of the system. Julia uses `SymTridiagonal` with `ldlt`; Python uses SciPy's LAPACK wrappers (item 2); R (`Matrix::Cholesky`) and MATLAB (`decomposition`) already use libraries. JavaScript, Rust and Java keep their hand-written tridiagonal solvers: none has a standard linear-algebra library with one, and a practitioner would not add a dependency for it.
- **Case reading.** Rust derives `Deserialize` with `serde`'s `derive` feature. `serde_derive` is already pinned in `rust/Cargo.lock`, so no new crate enters the lock; it is now built, and the comment and crate list at `tests/verify_reference_graph.py` lines 80 to 83 change to say so. The Rust struct keeps every required field required and the copy's range checks unchanged. Java reads with `Gson.fromJson` and checks for missing fields, as the first Response says. C and Fortran keep the shared reader, since neither has JSON in its standard library; C++ keeps it too, because adopting a C++ JSON library would need new package machinery the reference model does not have. The shared reader keeps its size limits.

**3. Profiling in the benchmarks.**
- Each copy's benchmark reports, beside its median, the median time of three phases: setup and factorization, the time steps, and the balance checks. The phases are timed with the clock the benchmark already uses; output writing is outside the benchmark, as now.
- `python reference-model/reference_cli.py benchmark <language> --profile` runs one benchmark case under the language's built-in profiler and saves its report in the run folder: `cProfile` for Python, `Rprof` for R, `profile` for MATLAB, `Profile` for Julia, `node --cpu-prof` for JavaScript and Java Flight Recorder for Java. C, C++, Fortran and Rust have no built-in profiler, so they report the phase timings only.
- "Optimization" is read as making the slow parts visible so they can be improved; the compiled copies already build with `-O2` (`dev/tools/_test_graph/languages/build.py` line 53). No automatic tuning is added.

**Unchanged.** Item 9 stays dropped; the plots stay; the verification plan stands, with one addition: the benchmark run records each copy's phase timings and one profile report for Python, R and JavaScript.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the Response and the Second response. The Maintainer wrote, in chat, answering "Do you accept the idiomatic-copies proposal, including the second response?":

> "Yes, I accept the proposal with the second response"

## Implementation -- Claude Opus 5.5 (Implementer) -- 2026-12-13

All ten copies are changed and their 51 test files pass through the reference CLI. One accepted outcome is not delivered: C, C++ and Fortran keep their hand-written solvers instead of LAPACK, because the graph's test link cannot add Accelerate (below). Commits `3a0efccd3` to `b7b5e0114`, one per copy, then the CLI.

**What changed.** Every copy sums with its language's normal sum and drops its exact-sum function (item 1). Python solves with `dpttrf`/`dpttrs` (item 2) and returns a 2-D `heads` array with a `steps` vector (item 13). JavaScript works in reused `Float64Array` buffers (item 3) and reads arguments with `util.parseArgs` (item 15). Number text is `%.17g` (C), `std::to_chars` (C++), `Double.toString` (Java), Display (Rust), `sprintf("%.17g")` (R) and `ES24.16E3` (Fortran); labels use a short plain format (item 4). Rounding uses `round`, `Math.round` or `anint` (item 5); epsilon and π come from the language (item 6). Julia solves with `ldlt(SymTridiagonal(...))` (item 7). Rust derives `Deserialize` into `Case`; Java checks every required field's presence and JSON type, then calls `Gson.fromJson` (item 8). C++ uses `std::filesystem::create_directories`; Fortran quotes its `mkdir` path (item 10). MATLAB returns tables and keeps `fprintf` with `%.17g` (item 11). R returns a heads matrix beside a step vector (item 12). Rust's plot reads typed fields, so a missing value cannot become zero (item 14).

**Phase timings.** Each solve records three wall times: setup (validation, assembly and factorization), steps (the time loop) and balance (the per-step residuals and the whole-run balance check, now done after the loop; the refusal message still names the failing step). Each benchmark reports the median of each phase beside its overall median.

**Profiling.** `reference_cli.py benchmark <language> --profile` runs the `profile` entry in `commands.json`: `cProfile` with a text summary (Python), `Rprof` with `summaryRprof` (R), MATLAB `profile` with `profsave`, Julia `Profile` (flat report), `node --cpu-prof` (JavaScript) and Java Flight Recorder. R and Julia read the report path from `GROUNDWATER_PROFILE`. C, C++, Fortran and Rust have no entry; the CLI says so and runs the plain benchmark.

**Departures.**
1. **Blocked: LAPACK for C, C++ and Fortran.** The graph links compiled tests with a fixed `-lm` (`dev/tools/_test_graph/languages/build.py` line 451), so code calling `dpttrf` cannot link in the test run. Adding `-framework Accelerate` there changes the graph, which this proposal does not name. Maintainer decision needed: allow that graph change (a follow-up), or keep the hand-written solvers.
2. **R's clock.** The phases use `Sys.time()`, not `proc.time()`, which resolves only 1 ms (the Second response asked for "the clock the benchmark already uses"); the R benchmark now uses `Sys.time()` throughout.
3. **Profile scope.** `--profile` profiles the whole benchmark run (both cases, warm-up included), not one case.
4. **Java repeated keys.** Gson keeps the last of a repeated key, so Java no longer refuses one. Python and JavaScript never did; `SPEC.md` sets no rule.
5. **The shared C reader is unchanged.** It still refuses unknown keys (the Response allowed, not required, the change).
6. **Fortran.** `anint` (the real-valued form of `nint`) avoids integer overflow on huge inputs; `ES24.16E3` gives 17 significant digits, as `%.17g` does, where `ES25.17E3` would give 18.

**Verification** (Apple M4 Pro, this Mac, at `b7b5e0114`).
- **Tests.** Each copy's test files ran once through `reference_cli.py <language> test` in `~/Modeling/Cairn/reference-runs`: 51 files, all green (Python 6, the other nine 5 each). Nine languages needed `--new-environment` because the graph's runner files changed since their last accepted run; Python did not.
- **Graph check.** `tests/verify_reference_graph.py` for all ten copies, with `CAIRN_JULIA_DEPOT`, `CAIRN_CARGO_HOME` and `--r-library` set: exit 0. This covers case selection and reuse, the fault sites, the Julia, R and Rust package lists, and the C, C++, Fortran and Java tables against Python's.
- **Agreement.** A scratch script compared the other nine copies' tables with Python's on the demo and four verification cases (series, recharge, mixed-pump, mirrored-pump), 90 table pairs. All are within the `SPEC.md` line 28 limits. The largest difference was 1.8e−14 (MATLAB, series budget).
- **CLI test.** `tests/test_reference_cli.py` ran once through the graph: 33 passed.
- **Scratch checks before commit.** Python: pytest 14 passed; `dpttrf`/`dpttrs` matched `np.linalg.solve`. JavaScript: `node --test` 13 passed. R: testthat, all five files passed. Julia: all test files passed. MATLAB: 13 passed. Rust: `cargo test` 13 passed. Java: JUnit 13 passed; a quoted `length_m` and a missing `steps` were refused. C, C++ and Fortran: 13 cases each, built with the graph's flags and harness. Fortran: a run into a folder whose name contains a quote succeeded.

**Benchmarks.** One `reference_cli.py --all benchmark` run, all ten copies ok. These are medians of five timed solves of the large case (512 cells, 128 steps). The earlier figures are from the Context section; only these four copies had one.

| Copy | Before | After | Setup / steps / balance (ms) |
|---|---|---|---|
| C | 0.69 ms | 0.40 ms | 0.003 / 0.39 / 0.001 |
| C++ | — | 0.41 ms | 0.003 / 0.41 / 0.000 |
| Fortran | — | 0.67 ms | 0.005 / 0.67 / 0.001 |
| Rust | — | 0.59 ms | 0.003 / 0.59 / 0.001 |
| Julia | — | 0.35 ms | 0.014 / 0.33 / 0.001 |
| Java | — | 0.80 ms | 0.028 / 0.75 / 0.015 |
| Python | 2.95 ms | 0.64 ms | 0.021 / 0.57 / 0.021 |
| JavaScript | 6.2 ms | 0.71 ms | 0.042 / 0.65 / 0.013 |
| R | 32 to 41 ms | 3.4 ms | 0.45 / 2.9 / 0.045 |
| MATLAB | — | 13.5 ms | 1.2 / 1.3 / 0.08 |

No copy with an earlier figure got slower. The MATLAB phases add up to about 2.6 ms of its 13.5 ms; the other 10.9 ms falls after the balance phase, where the solve builds its two result tables. So tables are slow in the solve itself, as the Maintainer suspected, not only in `writetable`. No earlier MATLAB figure exists to compare. I did not change this; it is the next place to look.

**Profiles.** `benchmark --profile` ran once each for Python, R and JavaScript. Each saved its report in the run repository's `out/profile/`. Python: imports take 0.43 s of the 0.47 s run (NumPy and SciPy loading); the solves are small beside them. R: lazy loading of the `Matrix` package takes 39% of the run. JavaScript: one `.cpuprofile` file. I did not run the MATLAB, Julia and Java profile entries.

**Not run.** No second host. The graph's release check was not run. No test was added for `--profile`; the profile runs above exercised it.

Status: implemented except the C, C++ and Fortran LAPACK change, which waits on the Maintainer (departure 1).

## Implementation, second part -- Claude Opus 5.5 (Implementer) -- 2026-12-13

C, C++ and Fortran now solve with LAPACK, and MATLAB returns numeric arrays again. Every accepted outcome is delivered. Both changes follow two Maintainer orders given in chat on 2026-12-13 and relayed to me by the coordinating agent:

- Asked "Do you want the test graph changed so that C, C++ and Fortran can link LAPACK, taking the extra link libraries from each copy's build.json?", the Maintainer answered: "Yes, change the graph to link LAPACK." This resolves departure 1 above.
- After the coordinator measured MATLAB table construction at 9.8 ms per solve against 0.06 ms for plain arrays, the Maintainer wrote: "Also fix MATLAB".

Commits `37c67f00d` (graph), `2404fa5d2` (C, C++, Fortran, CLI), `84c3d112c` and `bf790967d` (MATLAB).

**What changed.**
- **Graph.** A compiled language's plugin table may set `link`, a list of `-l<name>` words and `-framework <name>` pairs. The graph's own test link puts them after the objects (`dev/tools/_test_graph/languages/build.py` and its shipped twin, byte-identical). Paths, other flags, Java and a project build are refused. The setting joins the result key. The test-graph module page and its twin gained one sentence; the lock file's two hashes were refreshed. The existing settings check in `tests/test_test_graph_project_trust.py` gained one valid and three refused cases.
- **Copies.** C, C++ and Fortran factor once with `dpttrf` and solve each step with `dpttrs`, through the Fortran interface, from Apple's Accelerate. Each `build.json` holds `"link": ["-framework", "Accelerate"]`, used at the program link as `{link}`. The build engine accepts the field. When the CLI exports a run repository, it writes that list into the copy's graph plugin table, so the program and the tests link the same libraries. The R library writer became the shared `_with_setting` helper. A failed factorization is reported as a balance error ("the flow matrix is not positive definite"); a valid case cannot produce one.
- **MATLAB.** `groundwater_solve` returns numeric arrays again, and `groundwater_columns.m` (restored) names their columns. `groundwater_run` writes them with `fprintf` and `%.17g`. The plot, the benchmark and the tests index columns as at `bb9119c0b`. The phase timings stay. `testPublic` now names `groundwater_columns` in its Guards list, because the graph reported the restored file unguarded.

**Verification** (Apple M4 Pro, this Mac).
- **Tests.** `reference_cli.py <language> test` for C, C++ and Fortran: 15 files, all green. Each needed `--new-environment` once, because the graph's runner file changed. MATLAB: 5 files green; after the Guards line, its one stale file reran green.
- **Graph tests.** `tests/test_compiled_runners.py` and `tests/test_test_graph_project_trust.py` through the graph: 65 passed. `tests/test_reference_cli.py` through the graph: 33 passed.
- **Graph check.** `tests/verify_reference_graph.py c cpp fortran matlab` (run venv's Python, `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` set) at `bf790967d`: exit 0. Its fresh exports carry the `link` setting, so this also exercises the export step.
- **Agreement.** The scratch comparison against Python's tables, rerun for the four changed copies on the same five cases (40 table pairs): all within the `SPEC.md` limits. C, C++ and Fortran heads now equal Python's exactly, since all four call the same LAPACK routines; their largest budget difference is 6.7e−16. MATLAB's largest is 1.8e−14.
- **Scratch checks before commit.** C, C++ and Fortran built with the graph's flags and harness plus Accelerate: 13 cases passed in each.

**Benchmarks.** `reference_cli.py <language> benchmark` once each, one after another, with no other test run on this Mac, at `bf790967d`. Medians of five timed solves of the large case (512 cells, 128 steps); "Earlier today" is the table above.

| Copy | Earlier today | Now | Setup / steps / balance (ms) |
|---|---|---|---|
| C | 0.40 ms | 0.53 ms (rerun: 0.25 ms) | 0.006 / 0.53 / 0.000 |
| C++ | 0.41 ms | 0.35 ms | 0.003 / 0.35 / 0.000 |
| Fortran | 0.67 ms | 0.28 ms | 0.003 / 0.28 / 0.001 |
| MATLAB | 13.5 ms | 2.2 ms | 0.80 / 1.27 / 0.05 |

MATLAB is about six times faster: the table construction that took most of its time is gone, and its phases (2.1 ms) now account for nearly all of the solve. C++ and Fortran got faster with LAPACK. C's first run, 0.53 ms, was slower than this morning's 0.40 ms, but its five solves agreed closely (0.529 to 0.535 ms); one rerun gave 0.25 ms (0.239 to 0.306 ms). I do not know why the two C runs differ by a factor of two; with one rerun I cannot say which figure is typical, so both are shown. The small-case MATLAB median (5.8 ms) is above the large case's; I did not investigate why.

**Not run.** No second host. The graph's release check was not run. The MATLAB profile entry was not run.

Status: implemented.

## Implementation closeout -- Claude Opus 5.5 (Implementer) -- 2026-12-13

Every accepted outcome is delivered, in commits `3a0efccd3` to `6fcc5afeb` and `37c67f00d` to `63215ef3f` on `0.11.1-dev`. The coordinator relayed that the graph's `link` setting carries out the Maintainer's "Yes, change the graph to link LAPACK." and needs no further Decision.

Review findings: 1 (item 9 accepts booleans) `accept`, item 9 dropped; 2 (Java field checks) `accept`; 3 (Rust `serde` derive) `accept`, then superseded by the Second response, which derives `Deserialize`; 4 (C reader caps) `accept`; 5 (Fortran keeps its solver) `accept`, then superseded by the Second response, which moved Fortran, C and C++ to LAPACK; 6 (R-style step vector) `accept`; 7 (eight copies) `accept`; 8 (signals) `accept`.

Departures 2 to 6 of the first implementation record stand as written; departure 1 is resolved by the second part. Open questions: none.

Remaining: the C benchmark's two runs (0.53 ms and 0.25 ms) differ by a factor of two, cause unknown, as recorded in the second part. The MATLAB, Julia and Java profile entries have not been run.
