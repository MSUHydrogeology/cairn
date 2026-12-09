# Plan: Test graph runner interface (plan 2)

**Source proposal**: dev/proposals/archive/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plan 3 follows. This plan starts after plan 1b (`dev/plans/archive/2026-12-08-test-graph-core-and-python-reader.md`) passes code review, and step 1 re-reads every line number from that head.

Proposed paths:
- dev/tools/_graph/core/runner.py
- dev/tools/_graph/languages/python/runner.py
- dev/tools/_graph/languages/python/plugin.py
- dev/tools/_graph/languages/matlab/runner.py
- dev/tools/_graph/languages/matlab/test_graph_matlab_runner.m

## Build summary

Each language's test runner moves into its own folder behind one documented interface, so the core starts, folds and checks a run without naming pytest or MATLAB.

## What exists

Read at `0f174e6da`; plan 1b's changes to `core/` are not yet in.

- `core/store.py` (4,246 lines) branches on the literal `'pytest'` in `_launch_plugin`, `_fold_plugin`, `_collect_release`, `_plugin_receipts`, `_receipt_origin`, the fingerprint (`runPlugins`) and the live-progress call. Other backends go through `_native_plugin`, which imports `Plugin.runner_module` (`core/plugins.py`).
- The native side already has the shape wanted: `test_graph_matlab.py` offers `runtime_identity(root, config=)` and `run(root, paths, config=, collect_only=)`, which returns a verified per-file report.
- The pytest side is spread through `store.py`: `launch_pytest`, `start_pytest`, `fold_results`, `_check_code_reports`, `_admit_evidence`, `_plugin_module`, `_PLUGIN_NAME`, `_pytest_settings` and `pytest_hash`. The pytest child loads `dev/tools/test_graph_plugin.py` as `<tool folder>.test_graph_plugin`, and `_admit_evidence` refuses results unless the plugin file is exactly that path.
- Paths that name the files to move: `graph_release.py` (`_MATLAB_BRIDGE`, `_MATLAB_DRIVER`, the plugin in `local_paths`, the bridge import in `_matlab_collection`), `vm.py` (the `-p dev.tools.test_graph_plugin` words), `install/_scaffold/config.py` (rows 1592 on), `tests/test_test_graph_port.py`, `tests/test_reference_model_graph.py`, `tests/test_vm_tool.py`, `reference-model/README.md`, `dev/modules/test-graph.md` and its twin.
- The MATLAB launcher's hash is part of MATLAB evidence identity. The pytest backend has no runner identity in the saved-result fingerprint, so a moved plugin file stales no Python result (to be shown, below).

## The work

Order: 1, then 2 to 4 (each its own commit), then 5.

1. **Inventory first.** List which of the pytest names above only serve the pytest run (for example `_pytest_settings` and `pytest_hash` also feed the fingerprint, so they may stay in the core's environment code). Anything the core uses for a non-pytest purpose stays. Record under "Moved names" each moved name and the core helper it needs (`_mark_expr`, `classify_file`, `_binding`, `select`, `_RUN_TOTALS`, `_tool_package` and the like) with where that helper lives. Import direction: a runner imports from `core/`; `core/` reaches a runner only through `runner_for`, called at run time, never at import, so there is no cycle. An unlisted name stays.
2. **The interface.** `core/runner.py` states, in a docstring and no logic, what a runner gives the core:
   - `identity(root, *, config)`: the evidence identity of the runtime, or `None` (pytest, which is why Python evidence carries no runner identity). MATLAB's `runtime_identity` is renamed to it.
   - `run(root, paths, *, config, collect_only, **options)`: run named test files in the private checkout and return `(status, raw)`. The MATLAB runner now builds the status itself (the `failed` line from `_launch_plugin`); the core keeps the `_RUN_TOTALS` mark and the identity comparison, after the call.
   - `fold(root, paths, status, raw, *, config, **options)`: per-file rows `{outcome, skipped, seconds}`, or `(None, why)` to record nothing.
   - `collect(candidate, raw, paths, *, config)` and `receipts(...)`: the release acquisition for that language.
   - `live_progress`: whether the run reports files as they finish.
   `languages/__init__.py` gains one lookup, `runner_for(backend)`. `core/plugins.py` loses `runner_module`; `core/store.py` and `core/cli.py` (which calls `store._plugin_module`) call the lookup and no longer test `backend == 'pytest'`. Every other selection and key rule stays as plan 1b leaves it.
3. **Python runner.** `languages/python/runner.py` takes the "Moved names" by exact move, with `languages/python/plugin.py` from `test_graph_plugin.py` by `git mv`. `_plugin_module`, the `-p` argument, `_admit_evidence`'s plugin-path check, `_collect_release`'s check and `vm.py` name the new module path. The tool folder is still read from configuration; no `parents[N]` literal. `test_graph_plugin.py` is deleted with no alias.
4. **MATLAB runner.** `test_graph_matlab.py` moves to `languages/matlab/runner.py` and the driver to `languages/matlab/test_graph_matlab_runner.m` (same file and function name, since MATLAB requires them to match; the driver text does not change). Changed lines: the module path, the imports (`from ...core import plugins, select`, both forms), the `run` and `identity` names and status, the driver and bridge lookups (`_tool_file`, including the `'test_graph_matlab.py'` string that feeds the bridge digest) and the `_START` addpath line. The bridge digest changes, which is part of the one MATLAB rerun. `graph_release.py` points `_MATLAB_BRIDGE`, `_MATLAB_DRIVER` and the plugin path at the new files; its origin check still covers every `_graph` file from the committed tree, and the plan 1a foreign-submodule test gets one case for a planted `runner.py`.
5. **Install, docs, changelog.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row per new file, twins under `templates/modules/default-on/_graph/`, `_RETIRED_INSTALLS` rows for `test_graph_plugin.py`, `test_graph_matlab.py` and `test_graph_matlab_runner.m` with digests per released tag as in plan 1a, lock and manifests by their maintained command. Tests whose `Guards:` or text name the old paths are updated, with `tests/quality_gate_unused_def_whitelist.py`. `dev/.cairn/base/dev/modules/test-graph.md` follows the maintained lock command, not a hand edit. `dev/modules/test-graph.md` and its twin: the runner interface and where each runner lives; MATLAB's reader and method guards wait for plan 3. One `### Major changes` line in `CHANGELOG.md`. Prose by exact replacement.

Doctrine surface: the module page and the changelog; no `AGENTS.md` or rule change.

**Order against MATLAB runs.** This plan and plan 3 both land before any licensed MATLAB run, so saved MATLAB evidence reruns once (proposal Response 5). Until then no MATLAB run is started.

## Scope check

The same as plan 2 in the proposal and its Responses: one runner interface, with pytest and MATLAB behind it. Two choices are this plan's. The release acquisition readers (`collect_nodes`, `receipts`, `collect_native`, `native_receipts`) stay in `graph_release.py`, the trust check that reads a candidate tree, and the runner only names which pair applies; moving them would change what release certification accepts. And the interface is today's calls named, none added, so a language that needs more brings its own proposal.

## Shown working

- `git diff -M` of moved files shows only paths, imports and the lines named above; any other change is explained in the commit body.
- The graph's own tests, plain `pytest` in the cairn env, run by file and not by the selector: `test_test_graph_port.py`, `test_test_graph_store.py`, `test_test_graph_ignored_worktree.py`, `contract/test_test_graph_roster.py` (with the planted `runner.py`), `test_reference_model_graph.py` (its MATLAB checks that need no licence: request, report and identity), `test_vm_tool.py`, `test_scaffold.py`, `test_upgrade_removes_retired_files.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- One graph run of at most ten Python test files on the Mac (`python -B dev/tools/test_graph.py run --files ...`): the environment fingerprint is unchanged, so nothing is stale for that reason (the fingerprint holds no plugin file). The ten are test files whose guards name no file this plan edits, picked by `select` from the plan's diff; their outcomes equal the stored ones. Files this plan does edit or import (for example the port test) will get new keys and rerun; that is expected. The list goes to the Maintainer first if it is over ten.
- A scratch check that `core/store.py` names no `'pytest'` backend literal outside configuration keys (an `ast` scan, proved on a known positive).
- A scratch install shows the new rows install and the retired rows remove an unedited old copy and keep an edited one.
- `git grep` for `test_graph_plugin` and `test_graph_matlab` outside archives finds only retired rows, the changelog line and history; the negative search is proved on a known positive.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: any MATLAB run (licence; plan 3 first), Linux and Windows (release certification), the 50-pair comparison (no selection rule changes here).

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

The plan is sound in shape and the file inventory is close to complete. Four things need fixing before it is built: one proof cannot pass as written, one step contradicts the interface, one import direction is unstated, and two files are missing from the update list. I read code, rules and the proposal and ran no test. Findings (five):

1. **"No Python file newly stale" cannot hold.** "Shown working" says the ten-file graph run shows no Python file newly stale. Step 2 moves `fold_results`, `_launch_plugin`, `_fold_plugin` and others out of `core/store.py`, and step 3 renames the module that `tests/test_test_graph_port.py` imports (11 hits for the old names). A test that guards or imports that code gets a new result key by the graph's own rule, so some files will be stale. The claim that the move "stales no Python result" is only about the environment fingerprint, which holds the dependency hash, Python version, program digests, `pytestIni` and the settings hash (`store.py:1451`) and not the plugin file; that part reads as true. Fix: say the check is (a) the environment fingerprint is unchanged, so no file is stale for that reason, and (b) the ten files chosen are ones whose guarded code this plan does not edit, and their stored outcomes still match. Name how the ten are chosen.
2. **Step 4 contradicts step 2.** Step 2 gives `identity(...)` and `run(...) -> (status, raw)`. Today's MATLAB module offers `runtime_identity` and a `run` that returns only the report; the `(status, raw)` pair is built in `_launch_plugin` (`store.py:2214-2218`), together with the `_RUN_TOTALS` mark and the fingerprint comparison. Step 4 says only the module path, the lookups and `_START` change. One of these must give: either the core keeps building the status (then say `run` returns the report and the interface says so), or the MATLAB `run` and `runtime_identity` change names and shape (then step 4 and the `test_reference_model_graph.py` checks list it). Also state what `identity` returns for pytest (none today, which is why Python evidence does not stale).
3. **Import direction is not stated.** The moved pytest names call helpers that stay in the store (`_mark_expr`, `classify_file`, `_binding`, `select`, `_RUN_TOTALS`, `_tool_package`), while `store.py` will call `runner_for`. A runner importing the store while the store imports the runner is a cycle. Fix: step 1's inventory records, for each moved name, which core helper it needs and where that helper lives (the runner imports from core; core reaches runners only through `runner_for`, loaded at call time). `core/cli.py:189` also calls `store._plugin_module`; add it to the callers list.
4. **MATLAB module imports change too.** `test_graph_matlab.py` imports `from ._graph.core import plugins, select` with a fallback `from _graph.core import ...` (lines 26 and 28). From `languages/matlab/runner.py` those become `from ...core`, so the "only the path, lookups and `_START`" list is short by the import lines and the `'test_graph_matlab.py'` string at line 154 (a bridge digest in evidence identity). The plan's claim that the move changes only those lines is a claim about shipped behavior; add the import lines and say that the bridge digest changes, as the plan already says for MATLAB evidence.
5. **Update list misses two files.** `tests/quality_gate_unused_def_whitelist.py:64` names the old plugin path (a comment and a whitelist entry that may be keyed to it), and `dev/.cairn/base/dev/modules/test-graph.md` holds a copy of the module page. Add the whitelist to step 5's file list; say whether the base copy follows the maintained command or is edited by hand. Minor: the plan is 1,052 words against the 1,000-word target.

Not a finding: keeping the release readers in `graph_release.py` is right, since moving them would change what certification accepts. The interface names today's calls and adds none.

**Foundations** (one line each):

1. **What already exists?** The native shape (`runtime_identity`, `run`) and `_native_plugin` are reused as the model; finding 2 says where the pytest side does not match it.
2. **Is the arc complete?** Nearly: the whitelist and base copy (5), the MATLAB imports (4) and the `cli.py` caller (3) are the gaps.
3. **Is there a simpler set of changes?** No; one interface with two runners behind it is the smallest that removes the `'pytest'` literals.

Not run: any test, the `ast` scan, the scratch install, the graph run.

## Plan review dispositions -- Claude (Plan author) -- 2026-12-08

1. Accepted: the proof is now the unchanged environment fingerprint plus ten files chosen as unguarded by edited code; edited files rerun by design.
2. Accepted: the MATLAB `run` builds the status and `runtime_identity` becomes `identity`; the core keeps the totals mark and comparison; pytest identity is `None`. Step 4 lists the changes.
3. Accepted: step 1 records each moved name's core helper; runners import from core, core calls `runner_for` at run time; `cli.py` is a caller.
4. Accepted: step 4 lists the imports and the bridge-digest string.
5. Accepted: whitelist added; the base copy follows the lock command. Length is over the target by the dispositions; the plan body was not padded.

## Moved names

Moved by exact line move from `core/store.py` to `languages/python/runner.py` (each needs the core helper named; the runner imports it from `core.store`, `core.select` or `languages/python/environment.py`, and the core reaches the runner only through `runner_for` at run time):

- `start_pytest`, `launch_pytest`: `_mark_expr`, `_binding`, `_is_count`, `_MAX_SEED`, `_RUN_TOTALS`, `_pytest_settings`, `_setting_args`, `_release_support` (all stay in `store.py`), `select._NAME`.
- `fold_results`, `_admit_evidence`, `_check_code_reports`, `_check_environment_reports`, `_finished_workers`, `_lost_workers_allowed`: `_mark_expr`, `classify_file`, `test_graph_environment` (the Python environment module).
- `_load_results`, `_valid_results`, `_plugin_module`: `_read_json`, `_refuse_duplicates`, `_refuse_constant`.
- `_ProgressReader`, `_progress_pass` (now `ProgressReader`, `progress_pass`; `_admit_evidence` and `_plugin_module` are now `admit_evidence`, `plugin_module`): `_read_json`, `classify_file`.
- Constants only these use: `_PLUGIN_NAME` (now the path parts of `plugin.py`), `_RESULTS_LIMIT`, `_PROGRESS_NAME`, `_PROGRESS_PAUSE`, `_WORKER_REPORT`, `_RESULT_KEYS`, `_CODE_RESULT_KEYS`, `_ENVIRONMENT_RESULT_KEYS`, `_RESULT_OPTIONS`, `_LAUNCH_REQUEST`, `_PACKAGE_ALIAS`, `_APPROVED_TEST_FILES`, `_DROPPED_VARIABLES`.

Stayed in `store.py` because the core uses them for more than the pytest run: `_pytest_settings`, `_setting_args`, `pytest_hash` (the fingerprint, skip marks), `_startup_refusal` (plans the run; it asks `runner_for('pytest')` for the plug-in name), `_uses_pytest`, `_is_pytest_canary`, `_plugin_batches` (the default backend), `_measure_environment`, `_MAX_SEED`, `_RUN_TOTALS`, `_mark_expr`, `classify_file`, `_binding`, `_tool_package`, `_release_support`. The remaining `'pytest'` literals in `store.py` (checked by an `ast` scan, proved on a known positive) are skip marks, the canary plan, the default backend, settings keys and the `_startup_refusal` lookup; none is in launch, fold, collection, receipts, origin tagging, fingerprint identity or the live-progress call.

## Implementation notes

- The interface has two names beyond the plan's list: `native` (the runner's files carry the backend name in the release origin and its runtime in `raw['runtime']`, which the core compares after `run`) and, for the Python runner, `plugin_module`, `ProgressReader`, `admit_evidence` and `progress_pass` for the core's live saver. `collect` and `receipts` take `release` (the `graph_release` module) as their first argument so a runner never imports the release reader itself.
- The `_START` line in the MATLAB runner needed no edit: it already adds the folder of the driver path it is given, which is now the runner's own folder.
- Not run (temporary orders from the Maintainer): every test file, the graph run, the scratch install, `tests/check_cairn.py`. Prose gates `claim_check.py` and `link_check.py` ran on the module page and the changelog; the changelog shows one hard flag, from another plan's Pulse entry.

## Code review -- Claude (Code reviewer) -- 2026-12-08

The move is sound as far as reading can show: the store calls `runner_for` and tests no framework name in launch, fold, collection, receipts, origin tagging, fingerprint or live progress, and the two runners keep the old behavior behind the new names. I read commits 64db4a1e7 to 689df4bc2 and ran no test file, per the Maintainer's order. Findings (two):

1. **A store-level patch no longer reaches the Python runner.** `languages/python/runner.py` imports `_release_support` (and `_RUN_TOTALS`, `_binding`, `_mark_expr` and others) from `core/store.py` by name, so it keeps the function it saw at import. `tests/test_test_graph_port.py` (the concurrent-failure test, near line 822) patches `graph_store._release_support`; the runner's call at the certificate branch of `start_pytest` (line 247) now uses the original. It matters only if `_tool_package()` loads a different `graph_release` object than the test's own, which I could not check without a run. Satisfier: have the runner call `store._release_support()` through the module (`from ...core import store`), or show in the batched run that this test passes. The same applies to any later patch of those names; the one other patch I found (`_RUN_TOTALS`, near line 2680) calls `_log_run` directly and is not affected.
2. **The plan's own prose fails `claim_check.py`.** "What exists" cites the old plug-in path (line 28), a hard flag; the implementation notes say only the module page and changelog were checked. Satisfier: a `claim-check-allow` comment for that path. I added that one comment line to the plan so this review could be committed on exit 0; it changes no wording.

What I checked and found sound:
- **Interface fit.** `_launch_plugin` passes `workers`, `mark` and the options to every runner; the MATLAB `run` ignores them, and its status (failed case, else 0) equals the old `_launch_plugin` line. A collect-only MATLAB report has no results, so the new generic `status != 0` check in `_collect_release` cannot refuse it.
- **Moved pytest checks.** The plugin-path, worker and distribution checks and `_check_code_reports` moved verbatim into `collect`; `_plugin_file` and `plugin_module` give the same path the old `_PLUGIN_NAME` did, under the new folder.
- **Imports.** A name scan (undefined names and unused imports) of `store.py`, both runners, `cli.py` and `plugins.py` is clean. `runner_for` imports at call time, so no cycle. Tests patching `start_pytest`, `launch_pytest` and `fold_results` now point at `python_runner`, and `run` calls `start_pytest` through the module global, so those patches take effect.
- **Retired rows.** The digests for the old plug-in (v0.9.0, v0.9.1, v0.10.0 and v0.10.1, the last two the same blob), the MATLAB bridge and the driver (v0.10.1) match the tagged blobs and file hashes.
- **Twins and paths.** Every `_graph` file in `templates/modules/default-on/` is byte-identical to its `dev/tools` copy, and so is the module page. A `git grep` for the old names outside archives finds only the retired rows, the changelog and plan or proposal history (the old pattern did match, so the search works). The remaining `'pytest'` literals in `store.py` are skip marks, settings keys, the canary plan, the default backend, admission and the `_startup_refusal` lookup, as the plan's "Moved names" says.
- **MATLAB move.** Only the path, import, name and status changes the plan lists; the driver is a pure rename; the bridge digest changes by design.

Observations, not findings:
- `dev/.cairn/base/dev/modules/test-graph.md` still names `dev.tools.test_graph_plugin` at line 25. It was already behind plan 1's wording before this plan, so it appears to refresh at release; confirm that is when the lock command rewrites it.
- The MATLAB runner now imports `core/store.py` (for `classify_file`), so the MATLAB bridge loads the whole store. It works; it does tie that evidence file to store changes.

**Not run** (Maintainer's order or no authority): every test file, the graph run, the scratch install, the `ast` literal scan as a script, `tests/check_cairn.py`, any MATLAB run, Linux and Windows.

## Code review dispositions -- Claude (Implementer) -- 2026-12-08

1. Accepted: `languages/python/runner.py` now imports the store module and calls `store._release_support()` through it, so a store-level patch reaches the runner. The name is no longer imported by value. The other by-name imports (`_RUN_TOTALS`, `_binding`, `_mark_expr` and the rest) stay; no test patches them. The twin and the lock row follow. The concurrent-failure test joins the batched run after Step 3 to confirm.
2. Accepted: the `claim-check-allow` comment the reviewer added covers the old plug-in path in "What exists", which names the file as it was. `claim_check.py` on this plan is the check for the commit.

Observations: the base copy of the module page is refreshed by the lock rebuild at release; the MATLAB runner loading the store is accepted (it needs `classify_file`).

Remaining: run `tests/test_test_graph_port.py`, `tests/test_test_graph_store.py`, `tests/test_test_graph_ignored_worktree.py`, `tests/contract/test_test_graph_roster.py`, `tests/test_reference_model_graph.py`, `tests/test_vm_tool.py`, `tests/test_scaffold.py`, `tests/test_upgrade_removes_retired_files.py` and `tests/check_cairn.py`; the scratch install check of the new and retired rows. Home: the batch run after the board's Step 3, and the MATLAB rerun for the runner's bridge digest.

## Archive closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Test evidence: the Step 3 batch at 87feb6360 (114 of 128 files), the 13-file and 16-file reruns at 35abd704e and the 2-file run at a15eece25, all green, so all 128 files are green at a15eece25. This closes every Remaining line above that waits on the batch run; no test was run for the archive.

The one licensed MATLAB rerun (saved MATLAB results rerun once because their keys changed) ran on the Mac at 87feb6360, in the reference-run repository: 5 of 5 files green, the 4 stale ones and the canary. A later preview after refreshing the tools to f63edb3ba found none stale. Nothing remains.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 10885 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | claude-opus-5-5 | high | 3 | 186515.8 | none | unknown |
| implement steps 1-5 | claude-sonnet-5-5 | medium | 96 | 2951341.3 | none | unknown |
| code review | claude-opus-5-5 | high | 8 | 494003.4 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 33 | 699871.8 | none | unknown |
| revise plan | claude-opus-5-5 | high | 3 | 169770 | none | unknown |
| revise plan 2 | claude-sonnet-5-5 | medium | 1 | 23365.4 | none | unknown |
| write plan 2 | claude-sonnet-5-5 | medium | 7 | 167853.8 | none | unknown |
| plan review | claude-opus-5-5 | high | 3 | 168882.6 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 3 | 67003.5 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 13 | 310747.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-sonnet-5-5 | medium | 7 | 220530 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 3 | claude-opus-5-5 | high | 3 | 180895.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-opus-5-5 | high | 3 | 169291.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 2 | claude-sonnet-5-5 | medium | 10 | 290330.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-opus-5-5 | high | 3 | 142666.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; write plan 1b | claude-sonnet-5-5 | medium | 9 | 282591.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-opus-5-5 | high | 3 | 161211.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-language-neutral-test-graph-core.md&#58; plan 1a authoring | claude-sonnet-5-5 | medium | 17 | 557351.9 | none | unknown |

Commits: 9 before the archive commit (changed the plan or name it).
