# Plan: Fold the interpreted runners' own execute steps into the shared row

**Source proposal**: dev/proposals/archive/2026-12-09-claude-fold-runner-execute-steps.md
**Status**: awaiting-code-review
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

Standard tier (Decision 2026-12-09, "Yes, I accept the runner-fold proposal"). The package is already named `_test_graph/` (rename `05bd83737`), so nothing here waits on it. Read at `21d31fd33` with the working tree as it stands (the MATLAB runner's `facts` and the Python plug-in's `session_kernel` are public now); nothing was run.

## Build summary

Python, Rust and MATLAB start their tests through the same launch and check path in `languages/interpreted.py` as JavaScript, Julia and R, and the reference model's build engine no longer has an R branch.

## What exists

- `languages/interpreted.py` (373 lines) holds the table `Row` and `run`. `run` has two paths. A row with a `driver` goes through `shared.begin`, `refuse_files`, the row's `plan`, one `_one` per file or per unit, the strict report parse, the row's `after`, and `shared.check_after`. A row with no `driver` (Python) takes `_whole` instead (lines 189 to 205): host and collect refusals, `precheck`, `identity` before and after, and a call to the row's `execute(root, paths, config, options)`.
- Three rows set `execute`. Rust's `_execute(unit)` (`rust/runner.py`, lines 277 to 311, about 35 lines) and MATLAB's `_execute(unit)` (`matlab/runner.py`, lines 199 to 228, about 30 lines) already take the `Unit` the shared path builds, so they already run inside `_one` and get `shared.begin`, the report validation and `check_after`. Python's `_execute` (`python/runner.py`, line 571, 5 lines) takes `(root, paths, config, options)` and calls `start_pytest` (line 144, about 115 lines), which builds its own argument list and environment and starts pytest through `launch_pytest`.
- What Rust and MATLAB repeat that the other four rows get from `_child`: a scratch folder as `TMPDIR` plus `shared.child_env({...})`, one `shared.run_child` with limits and `unit.watch`, and a bounded read of the report. Rust does this three times per file (`_cargo`, line 232); MATLAB once, after writing `request.json`, `startup.m` and a copy of `.matlab7rc.sh`.
- R's `refuse_test_folder_files` (`r/runner.py`, line 167) is called from R's `plan` (line 206). Its test is `test_r_refuses_files_testthat_runs_for_the_folder` (`tests/test_native_runners.py`, line 789). `refused` (tracked files that must not exist) is the existing declared check on a `Row`; the new field below sits beside it.
- `reference-model/build_engine.py` has one `language ==` branch: `build()` calls `_verify_r(spec, store)` after `setup` (lines 294 and 295), and `_verify_r` (lines 265 to 272) imports `dev.tools._test_graph.languages.r.runner` for `read_places` and `read_locked`. `FIELDS` (line 41) lists the `build.json` keys; `load_spec` rejects any other. Its test is `test_r_stamp_is_withheld_on_a_version_mismatch` (`tests/test_reference_build.py`, line 210).
- Tests that already cover the six rows: `tests/test_interpreted_rows.py` (the stub-launcher cases, `test_python_is_a_row_with_the_shared_identity_and_its_own_run`, `test_a_row_run_whole_gives_no_pass_when_its_identity_changes_during_the_run`, `test_begin_checks_scope_for_every_row`, `test_host_and_collection_refusals_are_row_options`), `tests/test_native_runners.py`, and the Python paths in `tests/test_test_graph_port.py` and `tests/test_test_graph_store.py`.
- Every file named below that sits under `dev/tools/_test_graph/` has a twin under `templates/modules/default-on/_test_graph/` with the same relative path. Each commit refreshes the twin it touches.
- Python's launch differs from the others in a way step 1 must settle: `start_pytest` runs pytest on the root it is given and passes `paths`; it reads no driver, no setup file and no committed-file acquisition. `shared.acquisition` requires a committed HEAD, a driver, a setup file and their hashes. Whether Python's use of the working tree is a need or an accident is not known yet.

## How this plan sits beside the three sibling plans

Three plans are being written at the same time from accepted proposals: **graph trusts the project** (`dev/proposals/archive/2026-12-09-claude-graph-trusts-what-the-project-trusts.md`, heavy), **project environment** (`...-establish-the-project-environment.md`, heavy) and **release certification** (`...-ship-release-certification.md`, heavy). I read the three proposals, not their plans, which do not exist yet; what follows is from the proposals and the tree.

**Re-checked against the three plans as they now stand** (`dev/plans/2026-12-09-graph-trusts-what-the-project-trusts.md`, `...-establish-the-project-environment.md`, `...-ship-release-certification.md`, all awaiting plan review). They agree with the order below.

- **This plan lands first.** Graph trusts says the fold lands before its Python and parity steps (its step 4, after the fold, adds `interpreted.python_program` and changes `launch_pytest` and `start_pytest`; its step 7 removes `Row.refuse_host` and `Row.refuse_collect` and changes `begin`'s `check_host` and `no_collect` arguments). Release certification says both the fold and graph trusts land before it. Environment says it shares no file with this plan.
- **Order: fold, graph trusts, release certification.** The project environment has no order against this plan and starts after graph trusts' steps 1 and 4 only for its own joint test.
- **`native.py` is the contested file.** This plan does not edit `begin` (review point 1); its only `native.py` edit is step 5's move of `read_places`, `read_locked`, `_rows` and `_PLACES` beside `check_pins`. Graph trusts edits `toolchain`, `begin`; release certification edits the `collect` and `receipts` hooks. Those are different functions, and claims are per step.
- **`python/runner.py`:** this plan, `_execute` and `ROW` (and the `start_pytest` call); graph trusts, `launch_pytest` and `start_pytest`; release certification, line 235 (`execution_environment`) and `collect` and `receipts`. **`matlab/runner.py`:** this plan, `_execute`; release certification, `receipts`. **`r/runner.py`:** this plan, the `refuse_test_folder_files` call site and the moved names; graph trusts, library and `check_loaded`. Re-read each at the tip before the claim.

Files shared with the siblings:

| File | This plan changes | Sibling that also edits it |
|---|---|---|
| `languages/interpreted.py` | `run`, `_whole`, `Row`, new helpers | graph trusts (Row fields for refusals: its group 3 widens host and collection parity; a program setting for Python) |
| `languages/native.py` | `begin` (allow a row with no driver), possibly one helper | graph trusts (toolchain, recorded compilers); release certification (the Native release hooks `collect`, `receipts`) |
| `languages/python/runner.py` | `_execute`, `ROW`, the `start_pytest` call, `launch_pytest` only if the move needs it | graph trusts (the `sys.executable` check in `launch_pytest`, the interpreter in `start_pytest`, `pytest_config`, the canary); release certification (`start_pytest`'s certificate branch calls `store._release_support()`; `collect` and `receipts` at the foot) |
| `languages/r/runner.py` | `refuse_test_folder_files` call site and where `read_places` and `read_locked` live | graph trusts (library rule, `packages.csv` as a recorded difference, `check_loaded`) |
| `languages/rust/runner.py` | `_execute` | none |
| `languages/matlab/runner.py` | `_execute` | release certification (`receipts`) |
| `reference-model/build_engine.py`, `reference-model/r/build.json` | the `verify` field | graph trusts' own text says the reference engine stays out of it; environment's record is a different file |

**Must land first.** None of the three has to land before this one: this plan reads no host record, no project table and no release extension. The reverse is not true: graph trusts changes how Python and R start, and doing that on two launch paths means doing it twice. **I recommend this plan lands first, then graph trusts, then release certification (its plan requires both first); the project environment has no order against it.** Environment shares no code file with this plan (it extends `local-env.json` and its reader); release certification shares `python/runner.py` and `native.py` only at places this plan does not edit. If graph trusts lands first instead, step 3 (Python) is re-read against its `launch_pytest` change before any claim, and its interpreter setting becomes one more thing the shared Python row passes through; the work does not change in kind. Claims are taken per step, so two plans cannot hold the same file at once.

## The work

One commit per step, in order, exact replacement, twin refreshed in the same commit. Before each step: `intent.py stage`, then `intent.py claim` alone and read its output. Doctrine surface: the descriptive layer (`dev/modules/test-graph.md` and its twin, only if they describe the Python-only branch; step 7 checks) and the tool header promises. None in `AGENTS.md` or `docs/methodology/`.

1. **Measure, and settle what Python can share (no code change).** Record the commit. Write down, in this plan's "Step 1 result", per runner: the line counts of `interpreted.py`, `python/runner.py`, `rust/runner.py` and `matlab/runner.py` now, and for Python the answer to each of: (a) Python runs the working tree today, while `shared.begin` and `acquisition` need a committed HEAD, and `begin` reads `runtime['driver_sha256']` and the setup bytes, which Python's identity does not have (it would raise `KeyError`). Moving Python onto `acquisition` changes which code is tested and what the evidence binds, which is a trust change, not a tidy-up. State in the result whether Python must keep the working tree. If it must, the decision rule applies: Python stays and the reason goes in the header. **Do not add a "no driver" branch to `begin` to make it fit;** `begin` is not edited by this plan; (b) which pytest options must reach the plug-in untouched (`-m`, keyword, deselect, `--lf`, the shuffle seed, `-n`, release collection) and whether the `options` dictionary already carries them through `Unit` (`extra`) without a Python-named branch in `interpreted.py`; (c) which of `precheck`, `refuse_files`, `plan`, the per-file loop and the report check apply to pytest and which are meaningless for it (pytest's plug-in writes its own results file, checked by `fold_results`). **Decision rule, from the proposal:** if (a) or (b) cannot be met without a Python-named branch in `interpreted.py`, or if the fold would make `python/runner.py` plus `interpreted.py` longer, Python stays as it is and the reason goes into `interpreted.py`'s header (step 3 then becomes only that header edit). Rust and MATLAB do not depend on this answer and proceed.
2. **Shared helpers for the scratch environment, the child and the bounded report (Rust, MATLAB).** In `interpreted.py` add `scratch_env(unit, extra)` (returns `shared.child_env({'TMPDIR': unit.folder, **extra})`) and `run_unit(row, unit, argv, env, *, report)` (one `shared.run_child` with the row's limits, `unit.watch` and, when `report` is true, the bounded report read, with the one error text `_child` already uses; the flag is an explicit argument because Rust passes it on one of its three commands and MATLAB does not, and its `Promises:` block says so). The tests replace `native.run_child` by attribute (`tests/test_interpreted_rows.py`), which moving the calls into these helpers does not break, and make `_child` call them. Rust's `_execute` then calls them for its three cargo commands and MATLAB's for its one MATLAB child. Lines that disappear, named by statement because line numbers have moved (MATLAB's `_execute` now starts near line 208): Rust's `env = shared.child_env({...})` block and the `run_child` plumbing in `_cargo` (`limits` and `report=True`); MATLAB's `env = shared.child_env(...)`, its `run_child` call, the `if code:` refusal and its final bounded read. Re-measure the line counts in step 1 and quote names, not line numbers, in the commit message. Lines that stay, because no other language shares them: Rust's `cargo metadata`, `--list` and run sequence with `parse_list`, `parse_run`, `check_metadata`, `check_sources`; MATLAB's `request.json`, `startup.m`, `.matlab7rc.sh` copy and preferences folder. Each helper gets a `Promises:` block, and any helper called from another module is public (no leading underscore). The step's commit message gives the before and after line counts of the two `_execute` functions.
3. **Python on the shared path (only if step 1 allows).** Change Python's `execute` to take the `Unit` and delete `_whole` and the `row.driver is None` branch in `run`; Python then runs through `shared.begin` (unchanged; step 3 happens only if step 1 (a) shows Python can use the committed acquisition without changing what is tested), the per-file checks and `check_after`. The options step 1 (b) found are carried in `Unit.extra` and unpacked by Python's `execute`, with no change to `start_pytest`'s argument list, the plug-in, `fold_results`, the progress reader, `-n` or release collection. If step 1 says no, the only edit is the header paragraph of `interpreted.py` ("Python is a row too, with the one difference that is technical...") rewritten to state the specific reason found. The commit message gives the line counts before and after.
4. **The declared check on a `Row` (the spec step), with R's refusal as its first user.** Add a `Row` field `verify` (a function `verify(root, paths) -> None` that raises `ValueError`; R's check needs exactly those two, and later Row fields from the graph-trusts plan follow this shape: named arguments, no launch object), called by `run` after `begin` and before the child, replacing a refusal that a runner hides inside `plan`. Move R's call to `refuse_test_folder_files` from `_plan` to `verify=`; `plan` keeps returning the package names and `load` lines. MATLAB's scratch-file writes are not a refusal and are not moved: they are the request, and stay in MATLAB's `execute`. Existing test: `test_r_refuses_files_testthat_runs_for_the_folder`, unchanged and still failing on a planted bad folder.
5. **The reference engine's verify field.** Add `verify` to `FIELDS` in `build_engine.py`, validated in `load_spec` as a single name from a short fixed list (`"host-package-versions"` is the only entry); `build()` runs the named check after `setup` for any language whose spec declares one, and the `if language == "r"` branch and `_verify_r`'s import of the graph's R runner are deleted. R's `build.json` gains `"verify": "host-package-versions"`; the other nine `build.json` files are untouched. **One concept, or two?** Both fields are a named check run at a point in a launch (before the child; after `setup`). They take different arguments (`root, paths` against `spec, store`), and this plan keeps one naming rule and two small callers. The check's own code is the question: `read_places` and `read_locked` read `packages.csv`, which both the graph's R row and the engine need. This step moves them into `languages/native.py`, beside `check_pins`, so the engine imports `native`, not the R runner; R's runner imports them from there. They use `_rows`, `_PLACES` and `shared.check_pins`, so at least `_rows` and `_PLACES` move too. The commit message and the README line say only that the engine no longer depends on a *language runner*: `reference_cli.py` already imports `native`, `build`, `interpreted` and the Rust runner from the graph, so the reference model still depends on the graph. If the move needs more than those names, the plan records why and leaves the import in `build_engine.py` with `verify` still replacing the `language ==` branch. `reference-model/README.md` (the paragraph on the build engine, line 40) and `reference-model/SPEC.md` (if it lists the `build.json` keys) say the new field. Test: `test_r_stamp_is_withheld_on_a_version_mismatch`, unchanged and still failing on a wrong version, plus one new case that a spec naming an unknown `verify` is refused by `load_spec`.
6. **Header promises.** `interpreted.py`, `python/runner.py`, `rust/runner.py` and `matlab/runner.py` headers and promise blocks match what the code now does (exact replacement). Every new or changed public function carries a `Promises:` block; a function called from outside its module is public.
7. **Prose check.** `git grep` `dev/modules/test-graph.md` and its twin for the Python-only branch, `_whole` and `execute`; edit only the lines that say it. Run `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

The fold of each language is judged on its own: if a step would make that runner or `interpreted.py` longer, that language is left as it is, with the reason in `interpreted.py`'s header, as the proposal says.

## Step 1 result -- Implementer -- 2026-12-09

Measured at `a8c909b17` (line counts by `wc -l`): `interpreted.py` 373, `python/runner.py` 612, `rust/runner.py` 318, `matlab/runner.py` 250. Nothing was run.

- **(a) Python must keep the working tree, so Python stays.** `shared.begin` reads `runtime['driver_sha256']` and the setup bytes and takes a committed HEAD; Python's identity has no driver, so `begin` would raise `KeyError`. The only way to make it fit is a "no driver" branch in `begin`, which the plan forbids. Moving Python onto the committed acquisition would also change which code is tested (committed against working tree) and what the evidence binds: a trust change, not a tidy-up. Decision rule applies: step 3 becomes the header edit only.
- **(b) The pytest options do not fit `Unit`.** `Unit.extra` is a tuple of request lines for a driver; the options (`-m`, keyword, deselect, `--lf`, shuffle seed, `-n`, release collection, `certificate`, `initial`, `approved_scope`, `progress`) are keyword arguments of `start_pytest`. Carrying them in `extra` would need a Python-named unpacking in `interpreted.py` or a second meaning for `extra`.
- **(c) Of the shared steps, only the host and collection refusals, `precheck` and the identity before and after apply to pytest.** `refuse_files`, `plan`, the per-file loop and the strict report parse have no pytest counterpart; the plug-in's own results file is checked by `fold_results`.

## Step 2 result -- Implementer -- 2026-12-09

Rust and MATLAB are left as they are. I drafted the two helpers and counted:

- `run_unit` would be one `shared.run_child(argv, env, cwd, row.limits, stdin=..., report=..., watch=unit.watch)` call. The error texts differ (Rust's own `cargo metadata failed` and `cargo could not build or list the tests`, MATLAB's text with no output tail, `_child`'s text with a tail), and Rust runs in `work`, not the scratch folder, so the helper cannot hold the error text and is a pass-through of one call.
- `scratch_env` would be `shared.child_env({'TMPDIR': unit.folder, **extra})`. MATLAB sets no `TMPDIR` today, so using it there changes the child's environment, which cannot be shown safe without a MATLAB run.
- Two helpers with `Promises:` blocks add about 22 lines to `interpreted.py`; the lines that disappear are about 3 in Rust (the `env` block, `_cargo`'s limits and report plumbing), 4 in MATLAB and 3 in `_child`. `interpreted.py` and the total both get longer.

The plan's rule applies ("if a step would make that runner or `interpreted.py` longer, that language is left as it is, with the reason in `interpreted.py`'s header"). The reason goes in the header in step 3. Steps 4 and 5 do not depend on this.

## Scope check

Same as the proposal: preserved. Four readings, for the reviewer to confirm. (1) "Spec step" is read as the `Row.verify` field and the `build.json` `verify` field, one rule of naming, two callers (proposal item 3 allows two if the arguments force it). (2) The proposal's "ten `build.json` files, only R's gains the field" is kept. (3) Step 5's move of `read_places` and `read_locked` to a shared module is the proposal's "says where they live afterward"; the choice of module is mine. (4) `build.py`'s Java and Fortran branches are not touched, as the proposal says.

## Shown working

- Identity: every interpreted runner's identity hash changes (the proposal says so); `test_a_changed_interpreted_file_changes_the_identity` stays. The stub-launcher cases below are run after step 6 to show the new identity is measured.
- Rust and MATLAB: the stub-launcher cases in `tests/test_interpreted_rows.py` and the Rust and MATLAB cases in `tests/test_native_runners.py` pass unchanged (`test_each_file_gets_its_own_child_and_scratch_folder`, `test_a_one_child_row_runs_every_file_in_one_child`, `test_a_report_with_a_foreign_or_unchecked_line_gives_no_pass`, `test_cargo_runs_offline_and_locked_with_only_its_own_variables`).
- Python (if step 3 is done): `test_python_is_a_row_with_the_shared_identity_and_its_own_run` (rewritten to the new form, not deleted), `test_a_row_run_whole_gives_no_pass_when_its_identity_changes_during_the_run` (renamed with the case it still shows), `test_pytest_starts_with_the_fixed_argument_list`; and one existing test each for progress, `-n` and `--lf` in `tests/test_test_graph_port.py` found in step 1 and run to show they still pass. No whole-tree or full `test_test_graph_port.py` run is started (it took over 17 minutes on 2026-12-09); the plan names files, scoped runs first.
- R and the reference engine: `test_r_refuses_files_testthat_runs_for_the_folder` and `test_r_stamp_is_withheld_on_a_version_mismatch` stay and are not edited to pass; the one new `load_spec` case from step 5.
- Signals the change is wrong, from the proposal: a runner gets longer; a check in the shared header stops firing for a language (a test that used to fail stops failing); Python-named code in `interpreted.py`.
- Not run by this plan's author: any test; Windows and Linux.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

All six points accepted and written into the steps above; none needed a plan rewrite.

1. **Accepted (doc, step 1 and 3).** Step 1 (a) now states the working-tree versus committed-acquisition difference and the `KeyError`, and `begin` is not edited; step 3 happens only if Python can use the acquisition without changing what is tested.
2. **Accepted (doc, step 2).** `run_unit` takes `report` as an explicit argument, stated in its `Promises:`; the `run_child` patch targets are noted as safe.
3. **Accepted (doc, step 2).** Lines are named by statement; step 1 re-measures; the commit message uses names.
4. **Accepted (doc, step 4).** `verify(root, paths)`.
5. **Accepted (doc, step 5).** At least `_rows` and `_PLACES` move; the claim is only that the engine stops depending on a language runner.
6. **Accepted (doc, order section).** Re-checked against the three plans: they agree (fold, graph trusts, release certification; environment independent). The `native.py` contest is narrowed by not editing `begin`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Internal (Developer role, Sonnet 5.5) -- 2026-12-09

Reviewed at `16e991aae`. Verdict: **ACCEPT**, with six points the implementer settles at the step named, none needing a plan rewrite. The shape is right: measure first, a stated rule for leaving Python alone, Rust and MATLAB independent of that answer, one commit per step, and the twin refreshed in each. I read the plan, `interpreted.py`, `native.begin`, the three `_execute` functions, `r/runner.py` (`read_locked`, `read_places`), `build_engine.py` and `reference_cli.py`. I ran no test.

**Points to settle**

1. **Step 3: `begin` needs more than "accept no driver".** `begin` also builds `launch.bound` from `runtime['driver_sha256']` and the setup bytes, and `acquisition` requires a committed HEAD. Python's identity has no driver hash (`files` omits it), so `begin` would raise `KeyError`, not skip. Python also runs the working tree today. Moving it onto `acquisition` would change which code is tested (committed versus working tree) and what the evidence binds. That is a trust change, not a tidy-up. Step 1 (a) should say so in its result and, if Python must keep the working tree, apply the decision rule (Python stays, reason in the header). Do not add a "no driver" branch to `begin` to make it fit.
2. **Step 2: patch targets are safe.** Tests replace `native.run_child` by attribute (`tests/test_interpreted_rows.py` lines 74 and 113), so moving the Rust and MATLAB calls into `interpreted.py` helpers does not break them. The helper's `report=` argument is under-specified: Rust passes it on one of its three commands and MATLAB does not use it. Give `run_unit` the report flag as an explicit argument and state that in its `Promises:` block.
3. **Line numbers are stale.** MATLAB's `_execute` starts at line 208 and its `run_child` is at line 237, not the plan's 199 to 228 and 218 to 226. The plan says it was read at `21d31fd33`, so this is expected. Re-measure in step 1 and use names, not lines, in the step 2 commit message.
4. **Step 4: say what `verify` receives.** "Launch values" is undefined. R's check needs `root` and `paths`. Name the arguments (`verify(root, paths)`) so the second concept in step 5 is not confused with it, and so graph trusts' later Row fields have a stated shape to follow.
5. **Step 5: the move is bigger than two functions.** `read_places` and `read_locked` use `_rows`, `_PLACES` and `shared.check_pins`, so at least `_rows` and `_PLACES` move too. The plan's fallback (leave the import, still replace the `language ==` branch) covers this. Note also that `reference_cli.py` already imports `native`, `build`, `interpreted` and the Rust runner from the graph, so the claim that this removes the reference model's dependence on the graph overstates it. It removes only the dependence on a language runner. Say that in the commit message and the README line.
6. **Sibling order.** The recommendation to land this first rests on proposals only (the sibling plans did not exist when it was written). Re-check the table against the three plans as they now stand before the first claim, and expect `native.py` to be the contested file (steps 3 and 5 here, graph trusts' toolchain, the release hooks).

**Foundations**

1. **What already exists?** The shared `_child` path, `shared.child_env`, `run_child`, `begin`, `check_after`, `refused`, and the stub-launcher tests. The plan reuses them and adds two helpers and two fields.
2. **Is the arc complete?** Yes: header promises (6), prose check (7), twins, and the leave-it-alone rule per language. The Python outcome is correctly left to step 1.
3. **Does each addition earn its keep?** `scratch_env` and `run_unit` are justified only if the two `_execute` functions get shorter; the commit message must show it, and the plan's own rule leaves a language alone if not. `verify` on `Row` and in `build.json` is justified by deleting R-named code from the engine and from `plan`.

Not run: any test, `claim_check.py` on the plan's claims about other files beyond the spot checks above, Windows and Linux.

## Implementation closeout -- Implementer (Developer role, Sonnet 5.5) -- 2026-12-09

Works for what was built; two of the plan's folds were not done, by the plan's own rule. Commits: `b2dbb522` (steps 1 and 2, results only), `8e7e8231` (step 3), `9682d9b9` (step 4), `66854808` (step 5), `af8372ea` (steps 6 and 7).

- **Python, Rust and MATLAB keep their own `execute`.** Python needs the working tree and has no driver hash, so `native.begin` cannot take it; Rust and MATLAB helpers would add about 22 lines to `interpreted.py` to remove about 10 elsewhere. The reasons are in `interpreted.py`'s header and in "Step 1 result" and "Step 2 result". The helper line counts are from a draft I counted, not from built code.
- **Built:** `Row.verify(root, paths)`, called by `run` after `begin` and `refuse_files`, before the plan and any child; R's `refuse_test_folder_files` is its first user. The reference engine's `verify` field (one name, `host-package-versions`) replaces its `language == "r"` branch; `read_places`, `read_locked`, `_rows` and `_PLACES` moved from the R runner to `languages/native.py`. The engine no longer imports a language runner; `reference_cli.py` still imports the graph. Twins refreshed in each commit.
- **Departures from the plan's text:** `test_r_stamp_is_withheld_on_a_version_mismatch` had to name `verify` in its spec, because without the field nothing runs the check (the plan said unchanged). The five R-reader calls in `tests/test_native_runners.py` now go through `native`. One new test each for `Row.verify` (`tests/test_interpreted_rows.py`) and an unknown `verify` (`tests/test_reference_build.py`).
- **Effect:** R's `build.json` bytes changed, so an existing R reference store's setup stamp differs once and its setup reruns. Every interpreted runner's identity hash changed (`interpreted.py` and the R runner).
- **Checks run:** 13 stub-launcher cases in `test_interpreted_rows.py` and `test_r_refuses_files_testthat_runs_for_the_folder` after step 4; after step 5, `test_reference_build.py` and `test_native_runners.py` (111 passed). `link_check.py` is clean. `claim_check.py` returned 0 on the plan and the README.
- **Not run:** the full `test_interpreted_rows.py` after step 5, because another build's rename of the VM tool's module in the working tree made that file fail to import; Windows and Linux; any R, Rust or MATLAB toolchain.
- **Pre-existing failures, not from this change:** `tests/test_reference_cli.py::test_exported_repository_excludes_out_and_the_graph_accepts_it` fails the same way on a clean checkout of HEAD; `python tests/check_cairn.py` flags `dev/release/report_boundary.py:57` (another build's file).

Remaining: rerun `tests/test_interpreted_rows.py` once the `vm.py` rename is committed. Home: the remote-tool build that owns the rename.
Remaining: the `test_reference_cli.py` export failure at HEAD. Home: not filed; the Maintainer's call.
