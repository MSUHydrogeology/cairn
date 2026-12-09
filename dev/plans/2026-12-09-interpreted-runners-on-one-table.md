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

## Plan review -- Claude (Internal plan reviewer) -- 2026-12-09

Read at `9063b24e9`: this plan, `native.py`, `build.py`, the JavaScript, Julia and R runners, `graph_release.py` lines 555 to 610, `install/_scaffold/config.py`, plan (e) and the untracked `reference-model/reference_cli.py`. No test run.

1. **The stale-evidence set is every language, not five.** `native.source_hashes` always adds `native.py`'s hash (line 129), and the Python runner (line 580), `build.py` (line 153) and all five interpreted runners call it. Step 1 edits `native.py`, so each recorded run for C, C++, Fortran, Java and Python goes stale as well as the five. Step 4 and "Shown working" name only the five and 25 files. Closes it: say ten languages go stale, and name the before and after run (the Mac list, count and time the Maintainer approves) as covering all ten, or move `begin`, `finish`, `folder`, `join` and `interface` into `interpreted.py` so `native.py` does not change (then only the languages that hash `interpreted.py` go stale). Pick one in the plan.
2. **MATLAB's release check rejects a new identity key.** `graph_release.py` `_matlab_provenance` (lines 569 and 592) requires the runtime's keys to equal exactly `launcher, version, bridge, driver, native` hashes, and compares `native_sha256` to the committed `native.py`. Step 4 has every row language hash `interpreted.py`; for MATLAB that adds `interpreted_sha256` and the release path refuses it. Closes it: either MATLAB does not import `interpreted.py` (its toolchain row lives in `native.py` or stays in its runner, which keeps the CLI lookup through `matlab._default_launcher` as plan (e) has it), or the plan names the `graph_release.py` edit and its release-path test. Leaving MATLAB's row out is the smaller change.
3. **The hook shapes do not fit the three runners as written.** "`facts` (read at identity: Julia's manifest ...)" is wrong for Julia: `_read_setup_folder` needs `tracked` (from `acquisition`) and `runtime['stdlib']` (from the probe), so it runs after identity; R reads its package list inside `identity` with its own `_list_revision` call; JavaScript hashes `package.json` in `identity`. Julia also refuses a `:` in the checkout path before `identity` (line 176) and its extra request line comes from the facts. Closes it: give each hook its call point and arguments in the plan (for example `identity_facts(root, config, program)`, `plan(root, config, tracked, runtime)` returning `(verified, extra_lines)`), and keep Julia's `:` refusal ahead of identity, so the test for it still fails the same way.
4. **Probe arguments differ between the runners and the CLI.** Runner rows probe with Julia's three-line `_PROBE` and R's `_PROBE`; plan (e)'s `reference_cli.py` (lines 63 to 67) probes with `--version`. Step 5 says the CLI reads the rows without saying which probe it uses. Closes it: the CLI resolves the path through the row's environment name and default and takes the version from the row's probe, or the row carries a second `cli_probe`; state which, since a changed probe changes the recorded version text.
5. **The size estimate stands but "expected net 100 to 200" has no evidence for the shared side.** The runner side is read by function size; the 120 added and 30 removed lines are guesses, and the hooks (finding 3) add lines. Step 6's count decides, which is right. Closes it: nothing more than keeping step 6; if the net is under about 100 lines, say so at closeout and let the Maintainer judge whether the table earns its keep (the "one place to fix a launch defect" gain is the stated reason).
6. **"Shown working" tests do not name the moved pieces.** `tests/test_native_runners.py` imports rule functions and `validate_report` wrappers; the plan keeps the rule functions but does not say the five `validate_report` wrappers stay as module names. Closes it: one line, that each runner keeps `identity`, `run`, `validate_report`, `fold`, `collect` and `receipts` as names (built by the table), so the 37 tests need only import edits.

**Foundations** (one line each):

1. **What already exists?** `build.py`'s `Row`, `ROWS` and `interface` are the pattern and are reused; `native.toolchain` and `host_folder` already do host lookup. Python is rightly kept out (it calls only `run_child` and `source_hashes`).
2. **Is the arc complete?** Not yet: finding 1 (all ten languages stale), finding 2 (`graph_release.py`), and the twins list should add `tests/test_interpreted_rows.py` coverage of the template copies; `InstallSpec` lines for `interpreted.py` are named and `config.py` has the other runner lines.
3. **Is there a simpler set of changes?** Smaller: do steps 1 to 4 for JavaScript, Julia and R only, and leave Rust and MATLAB with `begin`/`finish`/`interface` and no row (step 3's row lookups are the part that touches `graph_release.py` and the CLI probe). The plan's own count says the gain is about one launch routine, so the table for two languages that keep their own body buys little.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

Read at `9063b24e9` with `native.py`, `build.py`, the five runners, the Python runner's header, `graph_release.py` lines 65 to 130 and 565 to 630, `store.py` lines 1445 to 1470 and 2431 to 2446, and `reference-model/reference_cli.py` at `3aa76da38`. No test run. Measured by search: no test in `tests/` names `--permission`, `allow-fs`, `R_LIBS_USER`, `JULIA_LOAD_PATH` or `--history-file`. The Internal review's findings 1 (ten languages go stale), 2 (MATLAB's release key set) and 3 (Julia's `:` refusal) are security-relevant and are not repeated here.

**[S1] The child's limits move into table data, and no check would notice one lost.** Each runner's Promises name how its child is started: Node under `--permission` with read access to the checkout and one folder and write access to that folder only (`javascript/runner.py` lines 76 to 85); Julia with no start-up or history file, the temporary depot first, offline, and a load path of the standard library and the setup folder (`julia/runner.py` lines 152 to 165); R with `--vanilla` and a user library that does not exist (`r/runner.py` lines 176 to 185). Step 2 moves these into the row's "argument list and extra environment". Plausible failure: during the move JavaScript's row loses `--permission`, or its write flag gets `{root}`. The 37 tests and the 25 reference files still pass, because these settings only stop a test that misbehaves. The same holds for any later edit to a row. Closes it: `tests/test_interpreted_rows.py` gains one case for each row. It replaces `run_child` with a recorder, runs the row's launch with a fixed folder and root, and compares the argument list and environment with the values the runner's Promises name. That is one check of one promise class, the child's limits.

**[S2] R's report has lines the shared parser refuses, and the hooks have no place to remove them.** R's driver adds `package` and `origin` lines. `r.validate_report` strips them with `split_report` (line 170) before `native.parse_lines`, which refuses any unknown line for every language (`native.py` lines 351 to 373). `check_loaded` then checks them (line 221). Step 2's hooks are `facts`, `plan` and `after`; none runs between the raw report and the parse. Plausible failure: to make R pass, the shared `finish` ignores unknown line kinds. A JavaScript or Julia report could then carry lines nobody checks, and R's `after` could be skipped without any parse error. Closes it: R's row names `split_report` as a report filter that runs before `parse_lines` and hands the lines it removed to `after`. `parse_lines` stays strict. `finish` calls `after` before `check_after` and before it returns evidence. The planned "foreign or malformed report" case includes an R `package` line sent to the JavaScript row.

**[S3] `begin` refuses the host and collection, and MATLAB, and now Python, need both.** Step 1's `begin` holds "refuse the host" and the runners' `refuse_collect`. MATLAB has no host refusal: it names Linux and Windows architectures (`matlab/runner.py` lines 62 to 70). It also collects for release through `collect` and `receipts`. Plausible failure: MATLAB calls `begin` in step 3 and is refused on Linux and Windows and in release collection. Or the refusals become flags that default to off, so a new row runs on every host with no measured sandbox. "Not run: Linux and Windows (refused)" is wrong for MATLAB. Closes it: `begin` takes the host and collection refusals as row options that default to refusing. MATLAB turns both off. The "Not run" line says MATLAB runs on Linux and Windows and was not run there. The MATLAB toolchain lookup stays in its runner, as the Internal review's finding 2 prefers. The CLI already reads it there (`reference_cli.py` lines 46 and 356).

**After this read: the parity direction (`06ecc8d86`).** The Maintainer's "Parity. Python doesn't get special treatment" brings the Python runner into this plan. That runner runs Cairn's own security-tier tests. Its `fold`, `collect` and `receipts` decide what certification admits: whole, unfiltered runs from this root's own plug-in (`python/runner.py` header, `_valid_results`, `_check_code_reports`, `_check_environment_reports`, `admit_evidence`). When the plan is revised, it lists those checks among the technical differences Python keeps. The checks' existing tests then pass with only their import lines changed. S3 applies too: Python runs on all three hosts and collects for release. A direct read at code review settles it.

**Foundations**
1. **What already exists?** `build.interface`'s refusing `collect` and `receipts`, `graph_release._matlab_provenance`, and the CLI's MATLAB lookup through `matlab.runner`. Each is reused above.
2. **Is the arc complete?** On the security side, with S1 to S3 and the Internal findings 1 to 3. The Python part depends on the revision.
3. **Is there a simpler set of changes?** Keeping MATLAB off the table removes S3's lookup half and the Internal review's finding 2 together.

**Briefing for the Maintainer.** S1 is one test case per row. Without it, the child's sandbox settings rest on review alone once they are data. S2 is one row field. It keeps the rule that every language's report refuses unknown lines. S3 is two row options and one corrected line. The parity note sets a condition on the revision, not on this text.

**Not checked.** Any run on any host. Whether Cairn's Linux and Windows hosts have MATLAB. How the Python runner's admission would fit `begin` and `finish`; the revision does not exist yet.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
