# Plan: Interpreted-language runners on one table (plan f)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until it is archived; heavy tier (Decision 2026-12-07). Implementation starts after plan (e)'s implementer releases its claims. Under the proposal's recorded direction "find as many places as possible to share code".

Proposed paths:
- `dev/tools/_graph/languages/interpreted.py`
- `templates/modules/default-on/_graph/languages/interpreted.py`
- `tests/test_interpreted_rows.py`

## Build summary

JavaScript, Julia, R, Rust and MATLAB each describe their host program and report check in one row of a table, and one shared launch routine does the rest, the way `build.py` serves C, C++, Fortran and Java.

## What exists

Read at `df7bbff6a`; no run. The five runners total 1,234 lines (JavaScript 137, Julia 223, R 238, Rust 358, MATLAB 278). By function size, these parts are the same or nearly so across them:

- `run` opening and closing steps (refuse the host, `check_scope`, `acquisition`, the file loop, `request`, `bound`, `validate_report`, `check_after`, `failed`): 35, 42 and 37 lines in JavaScript, Julia and R, about half of Rust's 68, and about half of MATLAB's 32 with `_request`.
- `_run_native` (JavaScript 10, Julia 13, R 9) and the thin `validate_report` wrappers (12, 10, 11).
- `fold`, `collect`, `receipts` (three lines each, five times), the module flags `native` and `live_progress`, and `_folder` and `_join` (Julia, R, Rust).

What stays each language's own: Julia's manifest rules, R's package list and origin check, Rust's cargo metadata and text parsers, MATLAB's JSON report and bindings, JavaScript's `package.json` hash. `build.py` already holds the table pattern (`ROWS`, `interface`) and `native.py` the launch code, so this adds no new idea.

**Python stays out.** Its 608-line runner reads pytest result files, tracks workers and reports live progress (`native = False`); it calls only `run_child` and `source_hashes` from the shared layer, and no table row describes it. That is the evidence; the Maintainer can override it.

**Your question, "Does having this new CLI allow the plugins to be simplified and standardized?"** Not directly. The CLI runs the copies' commands; the graph's runners stay independent of `commands.json` (proposal, 2026-12-09). What both do share is host-program lookup. Plan (e) has the CLI import tool defaults "from `build.py` or each runner", which means five separate lookups. One row per language, read by the runner and the CLI, closes that gap; that is step 5.

## The work

One commit per step; prose by exact replacement.

1. **Shared launch in `native.py`.** Move `interface` out of `build.py`. Add `folder`/`join` for the setup folder, and `begin` and `finish` for the common opening and closing of a run (the list above); `build.run` calls them too. Its own change is the first proof that the pieces fit.
2. **`dev/tools/_graph/languages/interpreted.py`: the table and one `run`.** A frozen `Row` holds: tool environment name, default path, probe arguments, the version rule, driver path, refused tracked files, refusal messages, the child's argument list and extra environment, and the limits. Three optional hooks hold what is truly the language's own: `facts` (read at identity: Julia's manifest, R's package list, JavaScript's `package.json`), `plan` (extra verified files and request lines, refusals before the run) and `after` (checks on the report: R's loaded packages). JavaScript, Julia and R become a row and their hooks; their rule functions (`check_manifest`, `read_locked`, `check_loaded` and the rest) stay in their runner files, where `tests/test_native_runners.py` imports them.
3. **Rust and MATLAB** keep their own body and call `begin`, `finish` and `interface`. Rust's cargo run, its parsers and its offline environment stay; MATLAB's request, JSON report and `collect`/`receipts` stay. Their toolchain lookups become rows read the same way.
4. **Identity.** `interpreted.py` joins each language's identity as `build.py` does (`source_hashes`, the `acquisition` byte check, the verified set), so a change to it cannot leave passing evidence standing. Every recorded run for these five languages is stale and is re-run on the Mac (step 6). Twins: `templates/modules/default-on/_graph/languages/interpreted.py` and the copies there of `native.py`, `build.py` and the five runners, and the `InstallSpec` lines in `install/_scaffold/config.py`.
5. **The CLI reads the rows**, once plan (e) has landed: `reference-model/reference_cli.py` takes its `{node}`, `{julia}`, `{rscript}`, `{cargo}`, `{rustc}` and `{matlab}` lookups from the rows, not from the runners. The graph's own code still never reads `commands.json`.
6. **Count.** Record the five runners' line count, the new module's and `native.py`'s change, before and after.

**Expected size, unmeasured.** The coordinator estimated 500 to 700 of the 1,234 lines. From the function sizes above I expect the runners to drop by about 250 to 300, and the shared code to add back about 120 and take about 30 from `build.py`, so a net 100 to 200. I cannot support 500 to 700; the count in step 6 decides. The gain is mainly one place to fix a launch defect.

Doctrine surface: `templates/modules/default-on/test-graph.md` gains one sentence naming the table. No `AGENTS.md`, rule or changelog change.

## Scope check

Plan (f) of the proposal, on the Maintainer's words "Yes, write plan (f)", with the proposal's "find as many places as possible to share code" and "Python and MATLAB should use that toolchain as well, and any other languages". Python is left out on the evidence above.

## Shown working

- Behavior is unchanged: `tests/test_native_runners.py` (37 tests), `tests/test_compiled_runners.py`, `tests/test_reference_model_graph.py` and `tests/test_test_graph_port.py` pass, by file, with only import lines edited.
- New `tests/test_interpreted_rows.py`: each row refuses a tool named by project settings or inside the checkout; a foreign or malformed report yields no pass in each language; a changed `interpreted.py` changes every row's identity; the row table and the CLI's lookups agree. A planted defect in the shared `begin` (a skipped `check_scope`) must fail it for all five.
- The recorded Mac run is the real check: the five reference copies' graph tests (five files each, 25 files, over ten) before and after, with the same case counts and passes. Host, file list and time go to the Maintainer first, as the proposal requires for runs over ten files; the MATLAB batch is part of it. Runs go through the graph runner (`dev/rules/testing.md`).
- Prose gates `claim_check.py`, `link_check.py` and `tests/check_cairn.py` for this document.
- Not run: Linux and Windows (refused), release certification.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
