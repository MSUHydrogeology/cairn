# Plan: keep partial graph results, and make large runs state their size

**Source proposal**: none; the Maintainer's direction in chat, 2026-12-01
**Status**: archived
**Plan review**: required(Internal); done `266dc81e`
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

1. **Save greens as each file finishes** (`test_graph_plugin.py`, `test_graph_run.py`). The plug-in runs in the pytest child and cannot write the store; the runner can. So: the plug-in, in the xdist controller, appends one line to a progress file in the store when every collected id of a test file has its final outcome; each worker writes its origin and environment report at collection finish, not only at shutdown. The runner polls the progress file while pytest runs and saves finished green files through a partial mode of its existing save, under the store's lock, after checking the tree still matches the run's snapshot. Partial saves record greens only, leave a resumed run's pending recipe untouched (today the first save clears it, `:3205`, and a second would refuse), and are skipped for canary and marked batches and for an environment not yet admitted. The end-of-run save, its cross-checks and the selector's spread after a failure are unchanged. A failure in session teardown after a file was saved is named in the run's output. Re-measure the per-file cost including the fingerprint, `board_report` and blob writes.
2. **State the size** (`test_graph_run.py` `:3283`, `:3743`, `:3779`, `:3819`; `vm.py`; `tests/README.md`; `dev/rules/testing.md`). `--maintainer-approved N` takes the number of test files; it applies to `--full` too (today `--full` sets the approval itself) and to the batches a run adds later (spread, retry), which state their new total and stop for a new N. The runner refuses a wrong N and prints the count. `vm.py graph HOST --maintainer-approved N` passes it through. The rule says N comes from the Maintainer's message. Existing port tests that pass the bare flag are updated (`tests/test_test_graph_port.py:995`, `:1076`, `:1097`, `:1130`, `:1135`, `:1161`, `:2193`).
3. **Report what ran** (`_print_run_results`, `:3252`): after the counts, the run's files by why they ran (selected by edits, canary, spread, retry, spot), whether each group is green, how many green files were reused, and how many stale files were outside the run (release certification covers them).
4. **Clerical settings leave the environment** (`test_graph.py`, `test_graph_run.py` `:1545`, `:2562`): one function builds the fingerprint's settings hash for both places, from the table with seven keys removed: `unread_folders`, `unread_files`, `canary_folders`, `broad_folders`, `text_guards`, `root_files`, `home_files`. Check `root_files` against `select_tests` before removing it. Every stored fingerprint changes once, so the first run afterwards asks for `--new-environment` and a canary.

No doctrine surface.

## Scope check

The four changes the Maintainer agreed to. Not in scope: closeout or template text; credit for reuse beyond the printed line.

## Shown working

- Port tests: a run killed after some files finish keeps those files green on the next `status`, and a file still running is not saved; a file finishing after the tree changed is not saved; a resumed run saves two files in a row; a marked canary batch saves nothing per file.
- Port tests: a wrong `--maintainer-approved` count is refused with the right count printed, for a plain run and for `--full`; with the right count the run starts.
- Port test: the summary names each group of files and the stale files outside the run.
- Port test: editing `unread_files` keeps the environment accepted; changing `pytest_config` or `skip_marker` still asks for `--new-environment`.
- The changed port tests and `tests/test_vm_tool.py`, as plain pytest. No graph run until the Maintainer says so.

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

## Implementation closeout -- Claude (Opus 5.5, implementer) -- 2026-12-01

**Works, by plain pytest only.** All four items are in (commits `f6c46985`, `a46dda4a`, `31dcd28a`, `b8b367b5`, `c34128db`). `tests/test_test_graph_port.py` and `tests/test_vm_tool.py`: 111 passed, 1 failed. The one failure, `test_a_whole_file_guard_names_a_file_with_a_promise_block`, reads the live tree and fails the same way at `7ff19fbd` in a clean worktree. No graph run was made, on any host, as ordered.

**Differed from the plan.**
- The progress file sits in the run's temporary folder, beside `results.json`, not in the store. The runner is the only reader and saves live, so a store copy would only leave stray files after a kill.
- `board_report` keeps the selector's answers for a run across its saves. One selector comparison on this repository measured 14.9 s, and every save asked again.
- The rule edit is four words ("of the file count"), not one.
- Summary groups say "selected as stale", not "selected by edits": a stale file can also be one with no pass yet.
- A test for `vm.graph` was added after `coverage 7ff19fbd HEAD` named `dev/tools/vm.py` new and uncovered.

**Not checked.**
- No port test covers a marked canary batch. A per-file save needs an admitted environment, and canary batches run only before admission. The port test checks that a canary run and the batch after it save nothing.
- A per-file save took 0.33 to 0.39 s, measured once in a scratch clone with an empty board, on the Mac only. It was not measured on a full board or on the VMs.
- Per-file saving with two workers was checked once, ad hoc in a scratch file, and is not a kept test.
- Windows was not checked.

**Accepted gaps, as the review stated.** A per-file save does not make the end-of-run exit-status cross-check. A run killed partway leaves the old recipe, and its launch count starts again.

Remaining: the first run after `f6c46985` asks for `--new-environment` and a canary on every board and host, and the release verdict says the environment needs the canary until then. Release note needed. Home: the coordinator's CHANGELOG.md entry for this plan.
The live-tree failure in `test_a_whole_file_guard_names_a_file_with_a_promise_block` was fixed in `00ebb5b0`.

Code review fold: findings 1 to 3 are folded and 4 to 5 accepted as written. A kept port test now saves green files under `-n 2` while a later file waits for them. A later failure merged at the same snapshot replaces a saved pass, because `merge_outcomes` adds it with a higher `seq`. The clerical-settings test also drops a `root_files` name.

`root_files` check: `select_tests` sees `root_files` only through `_kind` (which root files enter the tree, and so the snapshot ids) and guard parsing; it never changes what pytest runs, so it left the fingerprint.

## Code review -- Claude (Sonnet 5.5, fresh code Reviewer) -- 2026-12-01

Read the diff `7ff19fbd..HEAD` and the changed code paths; ran plain pytest on `tests/test_vm_tool.py` and the port tests for crashed run, resumed run, summary, clerical settings, approval, whole/full, named resume, changed environment and cross-platform (15 passed). The four items match the plan and the plan-review fixes. Verdict: ACCEPT with the findings below; none blocks closing.

1. **Per-file saving under `-n` has no kept test.** VM runs always use `-n 2`. My try (injecting `-n 2` into a scratch copy of the crashed-run test) failed at its first assertion and proved nothing either way. Reading shows the worker-report path is consistent with the end-of-run results, and a fault there fails safe (saving stops, the end of the run decides). Closes it: one kept port test with `-n 2` that sees a green file saved while a later file still runs.
2. **The teardown-failure path has no test.** Nothing shows the end-of-run fold overwrites an earlier live pass with the failure (plan-review finding 5 asked to confirm `merge_outcomes`). Closes it: a small test, or the closeout says unverified.
3. **`root_files` left the fingerprint with no recorded check.** The plan and plan-review finding 18 asked for the check against `select_tests`. Reading `_kind` shows `root_files` decides which root files are read, so a change alters the snapshot ids; that looks safe. The clerical-settings test covers only `unread_files`. Closes it: one assertion for a `root_files` edit.
4. **`dev/rules/testing.md` says only "approval of the file count"; "from the Maintainer's message, not the preview" is in `tests/README.md` alone.** Plan-review finding 14 named both. Closes it: accept (the rule links to the README) or add the words.
5. A stated N is refused when wrong even for a run under the routine limit; stricter than the plan, harmless. `vm.graph` counts the preview's files while the runner counts the union with earlier launches and `--retry`; a mismatch refuses safely.

Not checked: any graph run, per-file save cost on the VMs or a full board, Windows, and whether `merge_outcomes` replaces a pass with a later fail.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| revise-code | claude-opus-5-5 | high | 8 | 662722.2 | unknown |
| implement | claude-opus-5-5 | high | 96 | 7078071.6 | unknown |
| code-review | claude-sonnet-5-5 | medium | 2 | 39030.2 | unknown |
| plan-review | claude-sonnet-5-5 | medium | 12 | 413020.8 | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
