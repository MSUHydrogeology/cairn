# Write each reference copy the way its language is normally written

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Accepted at light tier, with the Response and the Second response. Each of the ten reference-model copies uses its language's normal tools where it now hand-writes a replacement or adds a step only to make the copies' text identical: the built-in sum, standard number formatting and rounding, built-in constants, the linear-algebra and parsing libraries practitioners use (LAPACK in Python, Fortran, C and C++; Julia's standard library; Rust's `serde` derive), ordinary directory creation and the usual data structures. Python and JavaScript also take two ordinary speed-ups. Every copy's benchmark reports where its time goes, and `reference_cli.py benchmark --profile` runs the language's own profiler where it has one. The hand-written SVG plots stay, every refusal of a malformed case stays, and MATLAB keeps `fprintf` for its CSV files because `writetable` loses digits. Then the benchmarks run again on this Mac. Where the body, the Response and the Second response differ, the Second response governs.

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
