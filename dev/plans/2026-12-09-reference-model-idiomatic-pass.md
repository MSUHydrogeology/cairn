# Plan: Make each reference copy read like an expert wrote it (plan g)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until it is archived; heavy tier (Decision 2026-12-07). Implementation follows plan (e); it also waits for plan (f) to land or be dropped, because both touch the five interpreted copies' tests and runners.

## Build summary

Each of the ten reference copies is read once by an agent briefed as an expert in that language and edited where it departs from that language's usual style, starting with MATLAB, whose solve builds two tables on every call that only the CSV writer needs.

## What exists

Read at `9063b24e9`; I ran nothing and have not audited every file.

The Maintainer's words, verbatim: "How about we make a new plan (g) that optimizes each language -- not like crazy detailed, but making sure things are written similarly to an expert in each language". The goal is style and fit, not a rewrite: the specification, `cases/`, the CSV bytes and each copy's tests keep their meaning.

Source sizes (lines, solver plus run, output and plot files): Python 352, JavaScript 319, Julia 341, R 386, Rust 464, MATLAB 212, C 461, C++ 417, Fortran 610, Java 591.

Two things I have seen, one measured and one only read:

- **MATLAB (measured by the coordinator).** `groundwater_solve` returns two tables. Building them took 9.4 of 13.8 ms (small case) and 6.6 of 11.2 ms (large case), medians of 5 on this Mac with R2026a. The other nine copies return plain arrays and format them only when the CSV is written. About 4.5 ms of fixed cost is unexplained. The tests, `groundwater_plot.m` and the benchmark read table columns (`heads.step`, `heads.head_m`, `budget.time_day`), so they change with it.
- **R (read, not measured).** `groundwater_solve.R` hand-writes a running-sum routine (`fsum`) and a tridiagonal solve in `for` loops. Whether each is needed for the specification's tolerances, or whether R's vectorised or base routines serve as well, is the first question the R pass answers. Not assumed.

Baseline benchmark medians (seconds, small / large case, revision `ee33e72fb`, file `/private/tmp/claude-501/s/527265470736/scratchpad/bench/medians.json`):

| Language | Small | Large |
|---|---:|---:|
| C | 0.000072 | 0.001101 |
| C++ | 0.000095 | 0.001224 |
| Fortran | 0.000107 | 0.001433 |
| Rust | 0.000102 | 0.001605 |
| Julia | 0.000183 | 0.001788 |
| Java | 0.000363 | 0.002010 |
| JavaScript | 0.001367 | 0.006777 |
| Python | 0.000930 | 0.014274 |
| MATLAB | 0.014164 | 0.013869 |
| R | 0.005000 | 0.066000 |

The benchmark is a check on change, not a goal: no copy is tuned for speed at the cost of reading clearly.

## The work

One commit per language, by exact replacement, one agent per language in turn (not a fan-out). The brief per language is one line: "act as an expert [language] programmer; edit this copy where it departs from that language's usual style; keep behavior, tests and CSV bytes." Each pass looks at: the language's standard data structures and library routines in place of hand-written ones, naming and layout the language's community expects, error handling its way, build and package files in their usual form, and comments. A pass changes nothing it cannot justify in one line in the commit body.

1. **MATLAB first.** `groundwater_solve` returns `[heads, budget]` as numeric arrays (one row per head record, one per step) with the column order from `SPEC.md`. The tables are built where the CSV is written: `groundwater_run.m` takes the column names from one constant list and writes the arrays. Update `groundwater_plot.m`, the five test files and the benchmark to the arrays. Then profile the remaining ~4.5 ms fixed cost with MATLAB's profiler and fix what is in our code; if it is MATLAB start-up or `arguments`/`validateattributes` overhead, say so in the commit body and leave it.
2. **The other nine** in order of size: Rust, Fortran, Java, C, C++, R, Julia, JavaScript, Python.
3. **Re-time.** Run each copy's benchmark as the coordinator did for the baseline and put before and after medians in the closeout. A copy that got more than 20% slower on either case is explained or reverted for that change.
4. **Reference docs.** Each copy's README and `reference-model/README.md` change only if a command or a function's return shape changed. No other doctrine surface. The runners and `commands.json` should not need edits; if a pass would need one, the plan returns here first.

Changing a source file makes its guarded tests stale in the graph by design; the recorded run under Shown working re-runs them.

## Scope check

New plan (g) under this proposal, at its heavy tier, on the Maintainer's words quoted above. The coordinator's MATLAB measurement is folded in as step 1. "Not like crazy detailed" is read as one expert pass per language, no second round unless a test fails.

## Shown working

- Each copy's own native tests pass unchanged in meaning (MATLAB's with array access in place of table columns), through the graph runner and recorded: ten languages, five files each, 50 files. That is over ten files, so host, file list and time go to the Maintainer before the run (MATLAB's batch needs no yes, per standing note). Case counts and passes equal the pre-change run.
- The cross-language check in `tests/verify_reference_graph.py`: every copy's `heads.csv` and `budget.csv` equal the Python copy's within the specification's limits, and MATLAB's CSVs are byte-identical to its pre-change files on `demo`.
- Before and after benchmark medians as in step 3. MATLAB's goal: the 9.4 and 6.6 ms table cost gone; I expect about 4 to 7 ms per call and will report the number, not the expectation.
- Prose gates `claim_check.py`, `link_check.py` and `tests/check_cairn.py` for this document. Not run: Linux and Windows (refused), release certification.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
