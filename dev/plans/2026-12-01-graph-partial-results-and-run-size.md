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

## Plan review -- Claude (Sonnet 5.5, fresh plan Reviewer) -- 2026-12-01

Findings only, read from the code; no tests or graph run. Numbered 1 to 3 are changes the plan cannot be built without; the rest are gaps.

**Item 1 (per-file saving)**

1. **The plug-in cannot be the writer. The runner must be.** The plug-in lives in the pytest child (`start_pytest` -> `launch_pytest`, `test_graph_run.py:1827`, `subprocess.run`). `write_board` needs `plan`, `plan.ids`, the fingerprint, `cutoffs`, `find_misses`, `merge_run` and the recipe, all of which exist only in the runner (`_save_run`, `:3110` to `:3243`). The plug-in has none of them, and importing the 3,800-line runner into pytest would change the process the run is measuring (`_check_code_reports`, `:1952`). Fix: the plug-in appends one JSON line per finished file (path, outcome, skipped, seconds) to a progress file beside `results.json` and flushes it; the runner replaces the blocking `subprocess.run` with a poll loop that reads new lines and calls a partial `_save_run`. Lock safety is not a problem: the runner holds `writer.lock` only inside `write_board` (`:764`, `flock` is per open file), and while pytest runs it holds nothing. One writer, so no contention. If the runner itself is `SIGKILL`ed with the child, only live saving helps, so do not defer to a "fold the progress file afterwards" design; and the temp folder is removed in `finally` (`:1829`), so a leftover file cannot be resumed from.
2. **The controller can know a file is complete.** `state['collected']` is filled from the workers' collections (`test_graph_plugin.py:190`), and xdist starts no test until every worker has collected the same list. A file is done when `_final(test)` is not None for every collected id of it (`:296`); a crashed worker's test is reported as failed by xdist, so it still resolves. Under `-n`, one file's tests run on several workers, so the check must be per file over all its ids, not "the last report seen".
3. **A per-file save skips checks the end-of-run fold makes.** `fold_results` (`:1878` to `:1984`) refuses on missing worker origin and environment reports, which arrive only at worker shutdown (`pytest_testnodedown`, `:194`; `boardEnvironment` is written in `pytest_sessionfinish`, `:358`), on the exit-status and results cross-check (`:1980` to `:1983`), and on the options check. The plan says "exactly as the end of a run does today"; that is not true. Fix: each worker writes its origin and environment report to its own file at collection finish; the runner admits no file until all `workers` reports are present and pass `_check_code_reports` / `_check_environment_reports`; the options check runs on a header line written at session start. State this in the plan, and say what is deliberately not checked (the exit-status cross-check).
4. **Write greens only (pass, and skip if you want it).** Writing a failure mid-run creates a record with `seq` above the launch `cutoff`; a later rerun of the same file in the same run (spread, retry) then hits `_positive_block_reason` ("kept newer applicable failure", `:3113`). The Maintainer asked for green. Say so in the plan.
5. **Late failures after a "green" file.** Session-scoped fixture teardown errors are reported against the last item on a worker at worker shutdown, after the controller may have called that file done. Today they turn the file into `error` in `_final`. A per-file save would already have recorded it green. Fix: either hold the save until the file's `teardown` is reported and accept this narrow gap, saying so in the plan, or have the final fold overwrite (a later fail record at the same snapshot replaces the pass; confirm `merge_outcomes` does that, `:713`).
6. **Only the main, admitted, general-mark batch may save per file.** `_run_ordinary` keeps only fails from marked canary batches (`:3412` `kept`), and records nothing until the environment is accepted (`plan.admitted`, `:3140`; `--new-environment` runs the canary first). A per-file save inside `start()` must skip `batch.mark != general`, canary batches, and any run where the environment is not yet admitted, and must honour `unverified` ("pass withheld", `:3143`).
7. **The pending recipe breaks on the second save.** In `_save_run`, a resumed run sets `update_recipe` and `prepare()` calls `_write_recipe(store, None)` (`:3205`) before the board write. The next per-file save then finds `incumbent != plan.saved` and refuses with "resume inputs changed before publication" (`:3138`). Every later file in a resumed run is lost. Fix: a `partial=True` mode that passes `pending=None`, does not read or write the recipe, and skips the `plan.pending` equality check; the recipe is touched only by the final save. Consequence to state: a run killed midway leaves the old recipe, so `--resume` still works, and the saved greens simply shrink the next selection. The cumulative `launched` count (`:3101`, `_prior_launches`) is not advanced by killed runs, so kill-and-restart restarts the size count; say that is accepted.
8. **Cost is not 0.35 s.** The measurement covers store I/O and tree read only. Each save also runs `_ordinary_fingerprint` (`:2558`; with `watched_distributions` it re-measures the installed packages), `board_report` twice, `find_misses`, and `write_blob` for every snapshot path (`prepare`, `:3221`). `merge_run` reuses an identical snapshot (`:708`), so snapshots do not grow, but `seq` goes up by one per save. Measure one full partial save on the Mac and on the VM before relying on the number; batch the poll (save every few seconds with all newly finished files, not one write per file) if it is over a second.
9. **Refusals will repeat.** If the tree changes mid-run, every later file prints "nothing recorded: the worktree changed" (`:3207`). Say once, then stop trying for that run.

**Item 2 (size)**

10. **`--full` bypasses the gate today.** `allowWhole = full or allowWhole` (`:3283`) and `allowWhole=args.maintainer_approved` (`:3819`): `run --full` needs no flag at all, so the largest run has no obstacle. Make `--full` require the count (the whole applicable count) too, or the change leaves the biggest hole open.
11. **Define N exactly.** Use the cumulative launch count (`initial | _prior_launches`, `:3286`), the number the refusal already prints, and refuse any later batch (spread, `blocked(batchSpread)`, `:3310`) that would push `launches` past N, with the existing `incomplete` / `--resume` path. Below the routine limit no flag is needed; say N is not required there. The refusal and the preview should print the count in the same words (`:3013`, `:2986`, `:2990`).
12. **Argument plumbing.** The flag is read as a bool at `:3743`, `:3779`, `:3819`; `0` is falsy and `type=int` makes the bare flag a usage error. List every site, and the user-facing strings: usage line `:18`, resume hints `:3373` and `:3375`, `vm.py:22`, `:34`, `:203`. `vm.graph` already has `len(files)` (`:178`); have it refuse locally on mismatch, and still let the runner be the authority.
13. **Existing tests will fail, not "run as before".** Bare `--maintainer-approved` is used in `tests/test_test_graph_port.py:995, 1097, 1130, 1161, 2193` and asserted in `:1076`, `:1135`. List updating them, plus `tests/test_vm_tool.py`, in the work.
14. **The rule should say where N comes from.** If an agent copies N from its own preview, the flag is a typing step, not consent. In `dev/rules/testing.md` and `tests/README.md`, say N is the number in the Maintainer's message approving the host and list.

**Item 3 (summary)**

15. Name the numbers by what they are. A run also contains canary, spread, retry and `--spot` files, so "N files selected by the edits" will be wrong for those runs. Print selected, spread, retried and reused separately, or print only what the plan can state exactly. "Stale outside the selection" is computable from `plan.report['files']` states, but say it also lists files outside `--files` (named runs), which is the only case it arises.

**Item 4 (settings hash)**

16. **Use a deny list, not an allow list.** The plan's allow list leaves out `skip_marker`, `skip_folder`, `skip_plugin`, `guard_marker`, `programs`, `program_folders`, `deps_skip_*`, `reexport_module`, `dispatch_*`, which are all unmentioned. `skip_marker`, `skip_plugin`, `skip_folder` and `programs` change the `-m` text and `-p no:` arguments (`start_pytest`, `:1804`, `:1806`), that is, which tests run and what they do; leaving them out would let a changed result environment be accepted silently. Fix: hash the table minus exactly the seven named keys (`unread_folders`, `unread_files`, `canary_folders`, `broad_folders`, `text_guards`, `root_files`, `home_files`), so a future key defaults to counted. `home_files` is safe to drop because the file contents are hashed into `programs` (`:1538`).
17. **Three places, not two.** The fingerprint is set at `:1545` (`nativeHash`, dropping only `watched_distributions`, built at `test_graph.py:3174`) and overwritten at `:2562` with the full `config['hash']` when `watched_distributions` is set. Both must call one function. `test_graph.py:3173` stays as the full hash.
18. **The plan's claim that selection and result keys use the full hash is not true.** `config['hash']` is used only at `:1545`, `:2562`, `:3067` (the during-run check) and the print at `:3557`. After the change the board records no trace of the dropped keys. Check that a change in `unread_*`, `root_files` or `canary_folders` still changes the snapshot ids (`plan.ids`) by changing what is read; if `root_files` changes dependency edges without changing the read bytes, a stored green could outlive it. Decide `root_files` after reading `select_tests`, and add that case to Shown working.
19. **One-time migration.** Every stored fingerprint holds the old `config` value, so the first run after this change will ask for `--new-environment` and a canary on every board and host (and recipes bound to `_binding(plan.fingerprint)` become invalid). Say so in the plan and in the release note, or the first Maintainer-approved run will look like a bug.

**Missing from Shown working**: a port test that kills the child after one file (the plan names it, but needs a progress-file kill, not a mock), a resumed run saving two files in a row (finding 7), a marked canary batch saving nothing per file (6), and `--full` with the wrong N (10).

