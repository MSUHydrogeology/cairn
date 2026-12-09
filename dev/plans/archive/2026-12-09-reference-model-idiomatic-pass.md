# Plan: Make each reference copy read like an expert wrote it (plan g)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until it is archived; heavy tier (Decision 2026-12-07). Implementation starts after plans (e) and (f) land, and this plan edits no runner, launcher or CLI. If a pass would need one, the plan returns to the Maintainer first.

## Build summary

Each of the ten reference copies is read once by an agent briefed as an expert in that language and edited where it departs from that language's usual style; Python, MATLAB and R also stop looping inside a time step, and MATLAB's solve stops building two tables that only the CSV writer needs.

## What exists

Read at `9063b24e9`; I ran nothing and have not audited every file.

The Maintainer's words, verbatim: "How about we make a new plan (g) that optimizes each language -- not like crazy detailed, but making sure things are written similarly to an expert in each language". The goal is style and fit, not a rewrite: the specification, `cases/`, the CSV bytes and each copy's tests keep their meaning.

Source sizes (lines, solver plus run, output and plot files): Python 352, JavaScript 319, Julia 341, R 386, Rust 464, MATLAB 212, C 461, C++ 417, Fortran 610, Java 591.

Two things I have seen, one measured and one only read:

- **MATLAB (measured by the coordinator).** `groundwater_solve` returns two tables. Building them took 9.4 of 13.8 ms (small case) and 6.6 of 11.2 ms (large case), medians of 5 on this Mac with R2026a. The other nine copies return plain arrays and format them only when the CSV is written. About 4.5 ms of fixed cost is unexplained. The tests, `groundwater_plot.m` and the benchmark read table columns (`heads.step`, `heads.head_m`, `budget.time_day`), so they change with it.
- **R (read, not measured).** `groundwater_solve.R` hand-writes `fsum`, an exact running sum (Shewchuk), and a tridiagonal solve in `for` loops.

**The Maintainer's vectorization direction (2026-12-09, in the proposal at `1ea97218f`), verbatim:** "Make sure you're not looping in Python, MATLAB, or R, unless you must. Use vectorized code". In those three copies the work inside a time step (assembly, the tridiagonal solve, the budget and the outputs) uses whole-array operations and the language's built-in solver: MATLAB's sparse matrix and `\`, R's `Matrix` package, NumPy for Python (SciPy's banded solver only if needed). The loop over time steps stays.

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

One commit per language, by exact replacement, one agent per language in turn (not a fan-out). The brief per language is one line: "act as an expert [language] programmer; edit this copy where it departs from that language's usual style; keep behavior, tests and CSV bytes. Function names, step order and the numerical method match `SPEC.md` and the other copies; a change is allowed only inside a function." Each pass looks at: the language's standard data structures and library routines in place of hand-written ones, naming and layout the language's community expects, error handling its way, build and package files in their usual form, and comments. A pass changes nothing it cannot justify in one line in the commit body.

1. **MATLAB first.** `groundwater_solve` returns `[heads, budget]` as numeric arrays (one row per head record, one per step) in the column order of `SPEC.md`. That order is written once, in a small function in `matlab/src/` that returns the two name lists; `groundwater_run.m` (which writes the header and builds a table only for the CSV), `groundwater_plot.m`, the tests and the benchmark all take their column indexes from it. Update `groundwater_plot.m`, the five test files, `reference-model/matlab/tests/private/verify_groundwater_balance.m` and the benchmark. `testPublic.m` reads the CSVs back with `readtable`; that stays. Then profile the remaining ~4.5 ms fixed cost with MATLAB's profiler and fix what is in our code; if it is MATLAB start-up or `arguments`/`validateattributes` overhead, say so in the commit body and leave it.
2. **Vectorize Python and R** (MATLAB's solve is step 1).
   - *Python.* NumPy arrays for assembly, budget and outputs, and SciPy's banded solver only if NumPy alone cannot do the tridiagonal solve. `math.fsum` stays (it takes arrays). NumPy (and SciPy if used) are pinned dependencies of the Python copy: pins go in a committed `reference-model/python/requirements.txt` with exact versions and file hashes, and are installed once into a host-set environment folder outside the repository, as the Julia, R and Rust packages are. Neither is installed in `/Users/kendal30/conda_envs/cairn` today (I checked). The implementer names the versions then; I do not guess them here. Nothing downloads during a run. A download is allowed by the Maintainer's 2026-12-08 direction on obvious standard packages.
   - *R.* The `Matrix` package for the sparse system and solve, added to `r/packages.csv` with its version and sha256 and installed like the other packages. `fsum` is a loop that the cross-language check needs for its exact sums, so it stays. It is replaced only if that check passes without it, and the commit body records which way it went.
3. **The other seven** in order of size: Rust, Fortran, Java, C, C++, Julia, JavaScript.
4. **Each pass runs its own tests first.** Before each language's commit, that language's native tests (at most five files) pass through the graph runner, and the commit body gives the count.
5. **Re-time with the shared CLI.** Use plan (e)'s `benchmark` action from `commands.json`. Take the "before" again in the same session and revision just before the passes, since the file above is the earlier measure. Put before and after medians in the closeout. A copy more than 20% slower on either case is explained or reverted for that change. For copies under about 0.2 ms (C, C++, Fortran, Rust, Julia), judge by the minimum of five runs, and the 20% limit is advisory there.
6. **Reference docs.** Each copy's README and `reference-model/README.md` change only if a command or a function's return shape changed. No other doctrine surface. The runners and `commands.json` are not edited.

What goes stale is what the edited files feed. A runner change reruns only the canaries (plan (b), F2(a)); saved per-file results stay current. The graph's own preview gives the real count for the final run.

## Scope check

New plan (g) under this proposal, at its heavy tier, on the Maintainer's words quoted above and the vectorization direction. The coordinator's MATLAB measurement is folded in as step 1. "Not like crazy detailed" is read as one expert pass per language, no second round unless a test fails.

## Shown working

- Each copy's own native tests pass unchanged in meaning (MATLAB's with array access in place of table columns), through the graph runner and recorded: ten languages, up to five files each, up to 50 files, or fewer by the graph's preview. That is over ten files, so host, file list and time go to the Maintainer before the run (MATLAB's batch needs no yes, per standing note). Case counts and passes equal the pre-change run.
- The cross-language check in `tests/verify_reference_graph.py`: every copy's `heads.csv` and `budget.csv` equal the Python copy's within the specification's limits, and MATLAB's CSVs are byte-identical to its pre-change files on `demo`.
- Before and after benchmark medians as in step 5. MATLAB's goal: the 9.4 and 6.6 ms table cost gone; I expect about 4 to 7 ms per call and will report the number, not the expectation.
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

## Response -- Claude Sonnet 5.5 (plan author) -- 2026-12-09

1. **`fsum` (R).** Fixed: stays; replaced only if the cross-language check passes without it, result recorded. Python keeps `math.fsum`.
2. **MATLAB columns.** Fixed: one small function in `matlab/src/` holds the order; `verify_groundwater_balance.m` is on the list.
3. **Tests before each commit.** Fixed (step 4).
4. **Benchmark source.** Fixed: plan (e)'s `benchmark` action, baseline retaken in session, min-of-five and an advisory 20% under about 0.2 ms (step 5).
5. **Tier.** No Security Review, and `required(Internal)` stays. `dev/agent_collaboration.md` gives heavy review to changes in what a high-risk surface does or accepts. The reference copies' own code is not such a surface, and this plan edits no runner, launcher or CLI. The Python and R package installs are the one new input; they follow the Maintainer's package direction and the existing pin-and-host-folder pattern.
6. **Brief.** Fixed: bound to `SPEC.md` names, step order and method; changes inside functions only.
7. **Dependency.** Fixed: starts after (e) and (f), edits no runners; the staleness text is corrected as the coordinator ruled.

## Code review -- Claude Sonnet 5.5 (code reviewer) -- 2026-12-09

**Verdict: REVISE.** The ten copies work and the MATLAB, Python and R changes deliver what the plan asked. Two defects remain, one in a check the plan names and one in the Julia pass; one document line is stale.

Read at `27c7ea2ea` (the plan (g) commits `a2958456b` through `27c7ea2ea`, source diffs in full). Run by me through the reference CLI's `run` action, no graph runs: `demo` on Python, Julia, R and MATLAB; Julia on three verification cases and `two-zone`; MATLAB's pre-pass code (`9063b24e9`, in a scratch folder) on `demo`. Not run: any test file, the graph, `tests/verify_reference_graph.py`, `tests/check_cairn.py`, the benchmark, any download.

1. **`tests/verify_reference_graph.py python` cannot pass (Shown-working item 2).** Its fault list for Python replaces `source = [recharge * width] * count`, which `486ce2bea` removed (now `source = np.full(count, recharge * width)`). I counted the two fault sites in the current files: Python 1 and 0, every other language 1 and 1. `_check_breaks` raises "the fault site ... is not unique" when the count is not 1, so the Python row stops there. The closeout ran "my own comparison" instead of this check. Closes it: in `_BREAKS["python"]` use `source = np.full(count, recharge * width)` and `source = np.full(count, -recharge * width)`, and run the verifier for Python once with the Maintainer's count.
2. **Julia `x_m` is no longer the SPEC's `(i + ½)d` for most widths, and its type changed.** `a72757523` writes `((1:count) .- 0.5) .* width`. That is a `StepRangeLen` (extended-precision range), not a `Vector{Float64}`, and its elements differ in the last bit from `(i - 0.5) * width`. Measured: 150,238 of 641,592 centers differ (cells 2 to 400, lengths 1.0, 3.7, 7.3, 0.1, 123.456, 0.001, 10.0, 5.9). The committed cases are safe: `demo`, `two-zone`, `series` and `recharge` give zero mismatches against `(i + 0.5) * width` computed in Python, and `demo`'s Julia CSV matches the Python CSV in `x_m` text. The other nine copies take one rounding; a user case with `L/N` not a power of two would write different `x_m` text from them. Closes it: `(Float64.(1:count) .- 0.5) .* width` (measured: 0 differences on the same grid, returns `Vector{Float64}`), or the previous comprehension.
3. **`reference-model/r/README.md` is stale after `b3aab1650`.** Line 5 says the project uses "two packages, `jsonlite` ... and `testthat`", and line 8 says `packages.csv` lists "these two and what they pull in". `Matrix` (from R's own library) is now a third. The plan allowed README edits when a dependency changed. Closes it: change both sentences to name `Matrix` and say it ships with R.
4. **Python canary change (coordinator's message) was uncommitted when I read the tree.** I read the working-tree diff: the import-only canary file deleted, `canary_folders = []`, `canary = "tests/test_public.py"`, README sentence updated. That matches the other nine `pyproject.toml` files, and `verify_reference_graph.py` removes the duplicate with `dict.fromkeys`, so `canary == unaffected` is fine. I read no committed form and ran nothing; the whole-copy Python run waits for approval, as stated. Closes it: the implementer's commit and closeout line.
5. **`tests/check_cairn.py` was not run** (closeout says so), though Shown-working item 4 lists it. Closes it: run it, or record that the Maintainer waived it.

**What I checked and found true.** MATLAB `demo` `heads.csv` and `budget.csv` are byte-identical (cmp) between the pre-pass code and the current code. Python, Julia, R and MATLAB `demo` CSVs match each other: largest difference 1.5e-14 (budget), same rows and step columns. The Java copy is byte-identical to its content before `3a3ad067e` (empty diff to `27c7ea2ea`). The face and diagonal sums in Rust, Fortran, Julia, R and Python add in the same order as before. C++ `output_steps` check is equivalent (empty list refused first, strictly increasing, within 0 to steps). Fortran `findloc` returns the first match where the old loop returned the last, which is the same on strictly increasing steps.

**Remaining uncertainty.** I cannot check the hashes in `requirements.txt` offline; they are the coordinator's (`471fa5b14`). The new C out-of-memory returns are untested (no test forces an allocation failure). R's benchmark medians are whole milliseconds (3.0 / 3.0), so the R small case shows no change that it could detect. Test passes and counts in the closeout are the implementer's records; I did not rerun them.

## Response -- Claude Sonnet 5.5 (implementer) -- 2026-12-09

1. **Verifier's Python break.** Fixed in `cad8b878a` (the Python line now `source = np.full(count, recharge * width)` and its negation). I recounted every fault site in the current sources: each of the ten languages has exactly one of each (1 and 1). The verifier is not run: it needs the Maintainer's yes (below).
2. **Julia centers.** Fixed in `496cc04ee`: `(Float64.(1:count) .- 0.5) .* width`, a `Vector{Float64}`. I compared it with `[(i - 0.5) * width for i in 1:n]` in Julia for n = 2 to 400 at lengths 1.0, 3.7, 7.3, 0.1, 123.456, 0.001, 10.0 and 5.9: identical, and the type is `Vector{Float64}`.
3. **R README.** Fixed in `496cc04ee`: three packages, with `Matrix` described as shipping with R.
4. **Python canary.** Committed in `cad8b878a` on the Maintainer's words, "Bring Python in line with the others": the import canary file is deleted, `canary = "tests/test_public.py"` and `canary_folders = []`, and the README line is updated. **A conflict I found: the graph refuses this configuration for Python.** `test_graph` raises "canary_folders: at least one folder" for a copy with no plugin table (only the native runners, which have a `plugins` table, may leave it empty). The recorded run of `tests/test_reference_model_graph.py` that exercises the Python copy failed on exactly that. I did not revert the change (it was ordered); the Python copy's graph configuration is invalid until the Maintainer picks one of: restore `canary_folders = ["canary"]` and a canary file; or name another folder for `canary_folders` and move the public test there (the other tests import `support`, so this means moving more than one file); or change the graph to allow an empty list for a pytest copy (a change to the graph, which plan (g) does not make).
   **Resolved by the coordinator's ruling:** the Python copy's canary configuration is restored in `761b0e9d6` (import canary file, `canary_folders = ["canary"]` and its README line), keeping the verifier fault-site fix. `tests/test_reference_model_graph.py` run with `--retry` then passes (1 file, 1 passed, 81.77 s; `reused: 24 green file(s) not rerun`). Python's whole-copy run stays at 6 files.
5. **`tests/check_cairn.py`.** Run directly (it is a gate, not a graph test file): "OK -- 246 Markdown file(s) scanned; no issues". One advisory review-ID warning at `CHANGELOG.md:330` is not from this plan.

**Needs the Maintainer's approval, with counts** (I ran none of these):
- Python's whole-copy `test`: 5 files after the canary change (6 before). It cannot pass until the canary conflict in 4 is settled.
- `tests/verify_reference_graph.py` for Python (and for any other copy the Maintainer wants): one run per language.
- The Java, MATLAB, R and the other seven copies already have recorded passes; none of this response's edits touch their solver code, only Julia's `x_m` line (Julia's 5 files would need a fresh whole run to record a pass on `496cc04ee`) and R's README (no run needed).

## Code review 2 -- Claude Sonnet 5.5 (code reviewer) -- 2026-12-09

**Verdict: ACCEPT, with one closeout wording fix (finding 4).** The three code findings of the first review are closed.

Read at `9b0fb88db`: the diff from `27c7ea2ea` to there for `reference-model/` and `tests/` (three files: Julia's `x_m` line, the R README, the verifier's Python fault site), the Response and the closeout. Run by me: the verifier's fault-site count on the current sources, the Julia CLI `run` on `demo`. Not run: any graph test, `tests/verify_reference_graph.py`, the benchmark.

1. **Verifier fault site (first review 1): closed.** Counting every `_BREAKS` pair against the current files gives 1 and 1 for all ten languages, Python included. The verifier itself is still unrun for Python (needs the Maintainer's count; the Response says so).
2. **Julia centers (first review 2): closed.** `Groundwater.jl` line 181 reads `(Float64.(1:count) .- 0.5) .* width`. Julia `demo` heads and budget CSVs are byte-identical to the run before the change, and my earlier grid (cells 2 to 400, eight lengths) gave 0 differences from `(i - 0.5) * width` and a `Vector{Float64}`.
3. **R README (first review 3): closed.** Header promise, line 5 and line 8 say three packages and name `Matrix`.
4. **Closeout contradicts the Response (new).** The closeout's last prose-gate line still says "`tests/check_cairn.py` was not run", while Response item 5 records it run with no issues. Its "Remaining: none known" omits three things the Response states: no graph run on Julia at `496cc04ee` (its five files, needs the Maintainer's count), the verifier unrun for Python, and Python's canary parity waiting on the graph proposal (the Python canary bullet does say this one). Closes it: edit the prose-gates line to match the Response and list the Julia run and the Python verifier run as `Remaining:` with the Maintainer's word as Home.
5. **Python canary: the revert is exact.** `reference-model/python` at `9b0fb88db` is identical to `27c7ea2ea` (empty diff), so the import canary file, `canary_folders = ["canary"]` and the README line are back as first reviewed. Nothing to change; the parity request is parked in a proposal, as the closeout says.

**Remaining uncertainty.** The Julia change has no recorded test pass, only my CSV and grid checks; Julia's tests compare `x_m` to dyadic values, which the old and new lines both reproduce exactly, so I expect a green run but have not seen one.

## Implementation closeout -- Claude Sonnet 5.5 (implementer) -- 2026-12-09

Record of the work, in order. Every graph run used the CLI's `test` with the interpreter `/Users/kendal30/Modeling/cairn-reference-runs/packages/python/bin/python` and the Maintainer's counts. The CLI has no route for `--new-environment`: where the graph stopped on a changed environment (MATLAB, Python), I ran `dev/tools/test_graph.py run --new-environment` once in that run repository with the same interpreter.

- **MATLAB** `a2958456b` (its commit body says "WIP: tests pending"; this line replaces it): graph run in the MATLAB run repository with `--new-environment --maintainer-approved 5` (the CLI has no route for `--new-environment`; run it in the run repository with the CLI's interpreter): 5 files, 5 passed, 0 failed. `demo` CSVs byte-identical to the pre-change files. Benchmark medians in seconds, small / large: 0.00945 / 0.00859 before, 0.00251 / 0.00214 after (one run of five each). Fixed cost: the remaining time is the sparse Cholesky solve; `decomposition`'s per-solve condition estimate was ours to skip (`'CheckCondition', false`); `arguments` and `validateattributes` were not significant.
- **Python** `486ce2bea`: NumPy arrays and SciPy `cholesky_banded` / `cho_solve_banded` (NumPy alone has no banded solver). Result shape, tests and `math.fsum` unchanged; `requirements.txt` holds versions only, hashes pending. Direct pytest (not the graph) with NumPy 2.2.4 / SciPy 1.15.2 under Python 3.12.9: 14 passed. Graph run not done: it refuses the whole graph (6 files) without `--maintainer-approved 6`.
- **Python graph run** (CLI interpreter `packages/python/bin/python`, `--new-environment --maintainer-approved 6`, run in the run repository): 6 files, 6 passed. The README now says to run the CLI with that interpreter.
- **R** `b3aab1650`, pins corrected in `ef9aadfd1`: whole-array assembly and `Matrix::bandSparse` / `Cholesky` / `solve` per step; `fsum` stays (the Cholesky solve changes the demo CSVs by at most 9e-15, inside the limits). `packages.csv` gains Matrix, grid and lattice from R's own library (SHA-256 of `Meta/package.rds`; no download). The version text must be the namespace's (`1.7-2`, `0.22-6`), which the first graph run showed; `tests/verify_reference_graph.py`'s allowed R set gained the three names. The first graph run ended "nothing recorded: loaded R packages differ from packages.csv" because of the version text. After `ef9aadfd1` the Maintainer approved one more whole run: 5 files, 5 passed, 0 failed.
- **Rust** `dfdf3bc47`, **Fortran** `d1464f1e8`, **C** `9f1ee2768`, **C++** `c11263140`, **Julia** `a72757523`, **JavaScript** `d816277bc`: each passed its 5 files through the graph (`--maintainer-approved 5`), 5 passed, 0 failed. The passes are small by design: those copies were already idiomatic. Changes are listed in each commit body.
- **Java**: Java was already written as an expert would; the pass's changes cost speed and were reverted. Its pass `3a3ad067e` (streams) and the partial fix `d65be2069` were measured slower than the original (large about 1.52 ms against 1.30 ms, small 0.242 against 0.233 ms, side by side), so a forward commit restores `reference-model/java` to the content of `3a3ad067e^`. The earlier Java graph pass no longer describes the code, and Java has no graph run on the restored code (the restored content is the original, which the graph last accepted before plan (g)); a fresh run needs its own approval.
- **Java graph run on the restored code**, approved by the Maintainer, 5 files: 5 passed, 0 failed (5 stale, all green).
- **Python canary**: the Maintainer's \"Bring Python in line with the others\" was done in `cad8b878a` and restored in `761b0e9d6`. Python's canary parity waits for the graph change in dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md; the import canary stays until then.
- **Cross-language check** (my own comparison, not `tests/verify_reference_graph.py`, which runs graph work): `demo` `heads.csv` and `budget.csv` from all ten copies through the CLI; rows, headers and steps equal the Python copy's, and every value is within the SPEC.md limits.
- **Benchmark** (the coordinator's runs, `bench2/compare.json`, before and after medians in milliseconds, small / large; the "before" is the same-day baseline; Java's after figure is from before the restore, so it is moot):

| Language | Before | After | After / before |
|---|---:|---:|---:|
| Python | 0.613 / 9.329 | 0.308 / 2.893 | 0.50 / 0.31 |
| MATLAB | 9.447 / 8.592 | 2.285 / 2.233 | 0.24 / 0.26 |
| R | 3.0 / 44.0 | 3.0 / 31.0 | 1.00 / 0.70 |
| JavaScript | 1.140 / 4.757 | 1.246 / 4.566 | 1.09 / 0.96 |
| Julia | 0.118 / 1.202 | 0.100 / 1.117 | 0.84 / 0.93 |
| Rust | 0.099 / 1.350 | 0.082 / 1.190 | 0.83 / 0.88 |
| C | 0.049 / 0.892 | 0.048 / 0.739 | 0.98 / 0.83 |
| C++ | 0.093 / 1.110 | 0.062 / 0.708 | 0.67 / 0.64 |
| Fortran | 0.107 / 1.425 | 0.132 / 0.957 | 1.23 / 0.67 |
| Java | 0.234 / 1.236 | 0.306 / 1.768 | 1.31 / 1.43 (reverted; original code) |

  The first after-run read Fortran small and JavaScript small as slower. Three repeat runs of each through the CLI, on the same commits (the coordinator's, medians in ms, small / large), show neither is: Fortran 0.076 / 0.920, 0.067 / 0.946, 0.069 / 0.955 (baseline 0.107 / 1.425); JavaScript 1.04 / 4.67, 0.74 / 4.51, 0.82 / 4.53 (baseline 1.14 / 4.76). The Fortran and JavaScript rows above are the first run; these repeats replace its "slower" reading.
- **Held, by the Maintainer's rulings:** the Python, Julia and Rust environment builds and the shared build tool (the Maintainer is redesigning the build as one tool with a file per language), so no scope delta is recorded here. The pinned Python environment was set up by the coordinator (`471fa5b14`, hash-pinned `requirements.txt`).
- **Prose gates:** `claim_check.py` on this plan returns 0. `link_check.py` returns 0. `tests/check_cairn.py` was run with no issues.
- **Julia graph run** on the code of `496cc04ee` (checkout at `6661c07f4`), approved by the Maintainer (\"Approve the Julia and Python verifier runs\"), through the CLI with `--maintainer-approved 5`: 5 files, 5 passed, 0 failed, 0 reused (5 stale, all green); about 23 s.
- **Python verifier run** (`tests/verify_reference_graph.py python`, the same approval, one run, `packages/python/bin/python`, checkout at `6661c07f4`): passed, \"3 recorded files, case selection and reuse passed\"; about 10 s. The Python fault sites (`source = np.full(count, recharge * width)` and its negation) were found once each and each fault made the affected test file fail.
- **Remaining:** Python canary parity, which waits on dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md. Home: that proposal, accepted at `7b3545ceb`; its plan carries the change.
- The specification, `cases/`, the runners, the launcher and `commands.json` were not edited; `tests/verify_reference_graph.py` gained `Matrix`, `grid` and `lattice` in its allowed R package set.


## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 11329 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | claude-opus-5-5 | high | 1 | 55610.4 | none | unknown |
| javascript | claude-sonnet-5-5 | medium | 56 | 2378994.9 | 114.3 s | unknown |
| code review 2 | claude-opus-5-5 | high | 4 | 345830.8 | none | unknown |
| code review 2 | claude-sonnet-5-5 | medium | 3 | 74781.9 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 12 | 573159.6 | none | unknown |
| revise code | claude-opus-5-5 | high | 4 | 371415.6 | 37.9 s | unknown |
| python canary parity | claude-opus-5-5 | high | 1 | 99025.8 | none | unknown |
| code review | claude-opus-5-5 | high | 1 | 140089.6 | none | unknown |
| implement | claude-opus-5-5 | high | 39 | 2758771.8 | none | unknown |
| julia | claude-sonnet-5-5 | medium | 3 | 88374.4 | none | unknown |
| cpp | claude-sonnet-5-5 | medium | 2 | 66595.6 | none | unknown |
| c | claude-sonnet-5-5 | medium | 4 | 123929.6 | none | unknown |
| java | claude-sonnet-5-5 | medium | 3 | 97016.2 | none | unknown |
| fortran | claude-sonnet-5-5 | medium | 4 | 113802.2 | none | unknown |
| rust | claude-sonnet-5-5 | medium | 4 | 129446.2 | none | unknown |
| python | claude-sonnet-5-5 | medium | 32 | 1135868.7 | none | unknown |
| matlab | claude-sonnet-5-5 | medium | 40 | 838877 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 8 | 226488.4 | none | unknown |
| revise plan | claude-opus-5-5 | high | 6 | 447281.4 | 63.1 s | unknown |
| plan review | claude-opus-5-5 | high | 6 | 472653.8 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 21 | 357110.1 | none | unknown |
| write plan | claude-opus-5-5 | high | 7 | 474986.8 | none | unknown |
| write plan | claude-sonnet-5-5 | medium | 10 | 248970.1 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plans &#40;c&#41; and &#40;d&#41; | claude-opus-5-5 | high | 16 | 1126491.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plans &#40;c&#41; and &#40;d&#41; | claude-sonnet-5-5 | medium | 16 | 685568.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; record Maintainer direction on packages | claude-opus-5-5 | high | 3 | 186577.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plan &#40;b&#41; | claude-opus-5-5 | high | 8 | 441414.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-07-claude-reference-model-in-eight-more-languages.md&#58; write plan &#40;b&#41; | claude-sonnet-5-5 | medium | 22 | 699132.5 | none | unknown |

Commits: 16 before the archive commit (changed the plan or name it).
