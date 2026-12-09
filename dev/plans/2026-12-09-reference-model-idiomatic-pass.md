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

## Plan review -- Claude (Internal plan reviewer) -- 2026-12-09

Read at `06ecc8d86`: this plan, the MATLAB source, test (private helpers included) and benchmark files under `reference-model/matlab/`, `r/R/groundwater_solve.R`, `reference-model/commands.json`, `SPEC.md` (searched for summation rules), the proposal's tier line and plan (f)'s review. No test run.

1. **The R example would change behavior, and the plan files it under style.** `fsum` is Shewchuk exact summation (the same result as Python's `math.fsum`), and its comment says storage and residual must not depend on term order. R's base `sum` is not exact. `SPEC.md` does not mention summation, so nothing there says exactness is optional. Closes it: say in the R item that `fsum` stays unless the pass shows the specification's limits hold without it on the cross-language check, and that a swap is a behavior change, so it returns here first. The tridiagonal loop is fine to rewrite as long as the CSVs stay within limits.
2. **MATLAB's column handling is left open, and the plan lists the wrong set of files.** Arrays have no column names, so every reader needs an index for `step`, `time_day`, `x_m`, `head_m` and the budget columns. The plan names the five test files, the plot and the benchmark, but `reference-model/matlab/tests/private/verify_groundwater_balance.m` also reads `heads.head_m`, `budget.residual_m2_day` and `budget{:, 3:7}`, and `reference-model/matlab/tests/testPublic.m` reads the CSVs back with `readtable` (that part does not change). Closes it: say where the column order is written once (for example a small function or constants in `src/`, used by `groundwater_run.m`, the plot, the tests and the benchmark), and add the private helper to the list. Without it ten files each hard-code column numbers.
3. **Nothing says each pass runs its own tests before its commit.** Tests run once at the end through the graph, so a broken Rust or Fortran pass would be found after ten commits. Closes it: each language's pass runs that language's five native files (five files, under the ask-first line) before its commit and puts the pass count in the commit body; the final graph run stays as written.
4. **The re-time step depends on a script outside the repository.** "As the coordinator did" points at a file in a scratch folder. Plan (e)'s `commands.json` already has a `benchmark` entry per language (Python's and MATLAB's at lines 12 to 27). Closes it: use that entry for before and after, and take the "before" again in the same session on the same revision as the "after" for copies near 0.1 ms, where a 20 percent limit is inside run-to-run noise (C 0.000072 s). Or state the 20 percent applies only to medians the plan has measured twice.
5. **Tier disagrees with the proposal.** The proposal's header says `required(Internal + Internal Security Review)`; this plan says `required(Internal)`. A rule says the heavy tier adds one Security Review at the plan stage. This plan touches no input boundary, so skipping is defensible, but the plan does not say so, and only the Maintainer lowers a tier or waives a review. Closes it: one line naming whether the proposal's one Security Review is already used by plan (f) or (e), or ask the Maintainer.
6. **The "one expert pass" brief invites rewrites.** "Act as an expert programmer; edit where it departs from usual style" is open-ended for Sonnet and the ten copies are meant to correspond line by line to each other (the spec ports `fsum` and the same step order everywhere). Closes it: add to the brief that function names, step order and the numerical method match `SPEC.md` and the other copies, and that a departure is allowed only inside a function. This is the same point as finding 1 stated for all ten.
7. **Dependency note is stale.** The Maintainer's 2026-12-09 runner-parity direction changes plan (f) to include Python, so "both touch the five interpreted copies' tests and runners" understates it. Closes it: say plan (g) starts after (e) and (f) are implemented and does not edit runners, and that the stale set after (f) is ten languages, so the final recorded run covers all ten as written.

**Foundations** (one line each):

1. **What already exists?** The nine other copies already return plain arrays; the MATLAB change matches them. The shared `commands.json` and `reference_cli.py` (plan (e)) are the right tools for the benchmark.
2. **Is the arc complete?** Not yet: findings 2 (private helper and column order) and 4 (benchmark source). The READMEs need no edit unless a command changes, as the plan says; MATLAB's README line 15 does not mention table returns.
3. **Is there a simpler set of changes?** The MATLAB array change is the one measured gain (9.4 and 6.6 ms). The other nine passes have no measured problem, so the plan could drop to MATLAB plus R alone and stop; the Maintainer asked for all ten, so I keep it, and finding 6 bounds the risk.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
