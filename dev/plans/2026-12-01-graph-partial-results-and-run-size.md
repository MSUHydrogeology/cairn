# Plan: keep partial graph results, and make large runs state their size

**Source proposal**: none; the Maintainer's direction in chat, 2026-12-01
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/testing.md`, `dev/agent_collaboration.md` > "Working tree and commits"

## Build summary

A killed or crashed graph run keeps every test file that finished green, a run over ten files names its exact file count to start, the runner reports the run against its own selection, and graph settings that cannot change a test's result no longer count as a new environment.

The Maintainer, chat 2026-12-01: *"Modify the tree to save green test statuses immediately so that partial runs still count."*, *"Those runs were massive and should have triggered a check with me. We need to create stronger obstacles to running such huge sets."*, *"Approval of a plan is not consent to a massive test set"*, and on the four changes listed here: *"Yes, okay."* Nothing here adds to the plan template or the rules beyond one word in `dev/rules/testing.md` (item 2).

## What exists

- **Results are written once, at the end.** The pytest plug-in folds each report into its test's record (`pytest_runtest_logreport`, `dev/tools/test_graph_plugin.py:264`) and writes the results file at session end (`pytest_sessionfinish`, `:354`, `:433`); the runner then publishes the board (`write_board`, `dev/tools/test_graph_run.py:861`, called at `:3245`). A killed run publishes nothing.
- **The run's tree is fixed.** The runner reads the worktree before pytest starts and refuses to record if a later read differs (`_run_binding_refusal`, `:3051`); any partial admission must keep that check.
- **The size gate** is `_scope_refusal` (`:2983`): over ten files needs `--maintainer-approved` and named `--files`; the flag is a bare switch (`:3727`). `dev/tools/vm.py` passes it through (`graph`).
- **The summary** is `_print_run_results` (`:3252`).
- **The environment fingerprint** includes `config`, the hash of the whole validated `[tool.test_graph]` table (`:1545`, `:2562`), so editing `unread_files` or `canary_folders` asks for `--new-environment`.

## The work

1. **Record each file as it finishes** (`test_graph_plugin.py`, `test_graph_run.py`): in the main pytest process (the xdist controller, so one writer), when the last collected node of a test file reports, re-read the tree, and if it still matches the run's snapshot, write that file's result to the store through `write_board` under the store's writer lock, exactly as the end of a run does today. Measured on the Mac at `852510a3`: store read and write 3 ms, tree read 0.33 s, so about 0.35 s per file; re-reading only that file's guarded paths would cut it further. A killed run has then already saved every finished file; a file still running is not recorded. The spread after a failure, which the selector computes from the failed files, still runs at the end of the run.
2. **State the size** (`test_graph_run.py`, `vm.py`, `tests/README.md`, `dev/rules/testing.md`): `--maintainer-approved N` takes the number of test files the preview selected; the runner refuses when N differs from the launch count and prints the count it found. `vm.py graph HOST --maintainer-approved N` passes it through. The rule text changes "use `--maintainer-approved`" to "use `--maintainer-approved` with the file count the Maintainer approved".
3. **Report against the selection** (`_print_run_results`): after the counts, one line, `this run: N file(s) selected by the edits, all green` (or the failures), and when stale files remain outside the selection, `M stale file(s) outside this run were not selected; release certification covers them`. The same run also prints `reused K green file(s)`.
4. **Settings that cannot change a result** (`test_graph.py`, `test_graph_run.py`): the fingerprint's `config` part hashes only the table keys that can change how a test runs (`pytest_config`, `watched_distributions`, the roots' package and tests paths and kinds, and any future `pythonpath`); keys that only change what is read or selected (`unread_folders`, `unread_files`, `canary_folders`, `broad_folders`, `text_guards`, `root_files`, `home_files`) are left out of it. The full table hash stays where selection and result keys use it.

No doctrine surface.

## Scope check

The four changes the Maintainer agreed to. Not in scope: closeout or template text; credit for reuse beyond the printed line.

## Shown working

- New port test: a run killed after some files finish keeps those files green on the next `status`; a file still running is not recorded; a file finishing after the tree changed is not recorded.
- New port test: `--maintainer-approved` with the wrong count is refused with the right count printed; with the right count the run starts.
- New port test: the summary names the selection and the stale files outside it.
- New port test: editing `unread_files` keeps the environment accepted; changing `pytest_config` still asks for `--new-environment`.
- The existing port tests (`tests/test_test_graph_port.py`) and `tests/test_vm_tool.py`, run as plain pytest. No graph run until the Maintainer says so.

## Plan review -- <reviewer> -- <YYYY-MM-DD>
