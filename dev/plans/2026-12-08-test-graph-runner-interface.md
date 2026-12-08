# Plan: Test graph runner interface (plan 2)

**Source proposal**: dev/proposals/2026-12-08-claude-language-neutral-test-graph-core.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`, `dev/rules/protected-surfaces.md`

The proposal stays active: plan 3 follows. This plan starts after plan 1b (`dev/plans/2026-12-08-test-graph-core-and-python-reader.md`) passes code review, and step 1 re-reads every line number from that head.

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

1. **Inventory first.** List which of the pytest names above only serve the pytest run (for example `_pytest_settings` and `pytest_hash` also feed the fingerprint, so they may stay in the core's environment code). Anything the core uses for a non-pytest purpose stays. Record the list in this plan under "Moved names"; an unlisted name stays.
2. **The interface.** `core/runner.py` states, in a docstring and no logic, what a runner gives the core:
   - `identity(root, *, config)`: the evidence identity of the runtime.
   - `run(root, paths, *, config, collect_only, **options)`: run named test files in the private checkout and return `(status, raw)`.
   - `fold(root, paths, status, raw, *, config, **options)`: per-file rows `{outcome, skipped, seconds}`, or `(None, why)` to record nothing.
   - `collect(candidate, raw, paths, *, config)` and `receipts(...)`: the release acquisition for that language.
   - `live_progress`: whether the run reports files as they finish.
   `languages/__init__.py` gains one lookup, `runner_for(backend)`. `core/plugins.py` loses `runner_module`; `core/store.py` calls the lookup and no longer tests `backend == 'pytest'`. Every other selection and key rule stays as plan 1b leaves it.
3. **Python runner.** `languages/python/runner.py` takes the "Moved names" by exact move, with `languages/python/plugin.py` from `test_graph_plugin.py` by `git mv`. `_plugin_module`, the `-p` argument, `_admit_evidence`'s plugin-path check, `_collect_release`'s check and `vm.py` name the new module path. The tool folder is still read from configuration; no `parents[N]` literal. `test_graph_plugin.py` is deleted with no alias.
4. **MATLAB runner.** `test_graph_matlab.py` moves to `languages/matlab/runner.py` and the driver to `languages/matlab/test_graph_matlab_runner.m` (same file and function name, since MATLAB requires them to match; the driver text does not change). Only the module path, the driver and bridge lookups (`_tool_file`) and the `_START` addpath line change. `graph_release.py` points `_MATLAB_BRIDGE`, `_MATLAB_DRIVER` and the plugin path at the new files; its origin check still covers every `_graph` file from the committed tree, and the plan 1a foreign-submodule test gets one case for a planted `runner.py`.
5. **Install, docs, changelog.** `install/_scaffold/config.py` (a high-risk surface; cite by name, other writers have uncommitted changes there): one row per new file, twins under `templates/modules/default-on/_graph/`, `_RETIRED_INSTALLS` rows for `test_graph_plugin.py`, `test_graph_matlab.py` and `test_graph_matlab_runner.m` with digests per released tag as in plan 1a, lock and manifests by their maintained command. Tests whose `Guards:` or text name the old paths are updated. `dev/modules/test-graph.md` and its twin: the runner interface and where each runner lives; MATLAB's reader and method guards wait for plan 3. One `### Major changes` line in `CHANGELOG.md`. Prose by exact replacement.

Doctrine surface: the module page and the changelog; no `AGENTS.md` or rule change.

**Order against MATLAB runs.** This plan and plan 3 both land before any licensed MATLAB run, so saved MATLAB evidence reruns once (proposal Response 5). Until then no MATLAB run is started.

## Scope check

The same as plan 2 in the proposal and its Responses: one runner interface, with pytest and MATLAB behind it. Two choices are this plan's. The release acquisition readers (`collect_nodes`, `receipts`, `collect_native`, `native_receipts`) stay in `graph_release.py`, the trust check that reads a candidate tree, and the runner only names which pair applies; moving them would change what release certification accepts. And the interface is today's calls named, none added, so a language that needs more brings its own proposal.

## Shown working

- `git diff -M` of moved files shows only paths, imports and the lines named above; any other change is explained in the commit body.
- The graph's own tests, plain `pytest` in the cairn env, run by file and not by the selector: `test_test_graph_port.py`, `test_test_graph_store.py`, `test_test_graph_ignored_worktree.py`, `contract/test_test_graph_roster.py` (with the planted `runner.py`), `test_reference_model_graph.py` (its MATLAB checks that need no licence: request, report and identity), `test_vm_tool.py`, `test_scaffold.py`, `test_upgrade_removes_retired_files.py`. If more than ten files are needed, the list goes to the Maintainer with host and time first.
- One graph run of at most ten Python test files on the Mac (`python -B dev/tools/test_graph.py run --files ...`): outcomes equal the stored ones and `status` shows no Python file newly stale. The file list goes to the Maintainer first if it is over ten.
- A scratch check that `core/store.py` names no `'pytest'` backend literal outside configuration keys (an `ast` scan, proved on a known positive).
- A scratch install shows the new rows install and the retired rows remove an unedited old copy and keep an edited one.
- `git grep` for `test_graph_plugin` and `test_graph_matlab` outside archives finds only retired rows, the changelog line and history; the negative search is proved on a known positive.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: any MATLAB run (licence; plan 3 first), Linux and Windows (release certification), the 50-pair comparison (no selection rule changes here).
