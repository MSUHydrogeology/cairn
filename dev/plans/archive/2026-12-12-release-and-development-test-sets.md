# Plan 1: The release folder and the graph port test

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-release-and-development-test-sets.md](../../proposals/archive/2026-12-12-claude-release-and-development-test-sets.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`

## Build summary

The graph port test moves to a new `tests/release/` folder as a release-only file, after each of its 87 tests is read and the ones that check one step are rewritten as fast development tests; the roster check gains the folder rule.

## Plans in this step

The three plans cover 32 files and 794 original test definitions. The case inventories count 87 here, 489 in Plan 2 and 218 in Plan 3:
- **Plan 1, this one:** the folder, the roster refusals, the written rule, and the graph port test now at `tests/release/test_test_graph_port.py`. This is the largest single saving: 1,682 s at its last pass, at `6568bf6af`.
- **Plan 2:** the 22 install and upgrade files, `test_upgrade.py` first. It adds the second host group and removes the five Mac-only entries from `system_independent`, as the proposal's Response finding 2 requires.
- **Plan 3:** the read-through of the nine files that are already release-only, their move into the folder, and the second roster refusal (a placed file outside the folder), which can only hold once every release-only file is inside it.

Plan 2 opens when this plan is accepted, so it builds on a reviewed folder rule. Plan 3 opens after Plan 2.

## What exists

**The roster.**
- `release_only_problems` in `dev/tools/_test_graph/core/roster.py` (line 325) refuses three things: a pattern that places no file, a file two groups place, and a file on both `release_only` and `system_independent`.
- Patterns match file stems, so a file keeps its patterns when it moves folders. `tests/contract/`, `tests/security/`, `tests/unit/` and `tests/integration/` already hold test files.
- `roster.py` has a byte-identical shipped twin under `templates/modules/default-on/_test_graph/core/` and a lock row.

**The port test.**
- At the start of this plan, the port test at “tests/test_test_graph_port.py” had 87 tests in 3,295 lines and guarded 18 graph files whole.
- Most tests build a project with the `graph_root` fixture (line 180), which copies the graph's code into it. They then run `dev/tools/test_graph.py` as a separate process through `_test_graph` (line 162), and that process starts its own pytest. That is where the time goes.
- Some tests already call graph modules in process: the key tests near line 2519 use `_key_inputs` and `_key_stale`.

**Development graph tests that call modules in process.** These are the homes for moved tests where the subject matches:
- `tests/test_test_graph_store.py`: 6 tests, under 1 s;
- `tests/test_test_graph_matlab_reader.py`: 16 tests, 1 s;
- `tests/contract/test_test_graph_roster.py`: 25 tests, under 1 s.

**The secret-scan allowlist.** `dev/release/portable_security_policy.json` line 51 lists the cut-tree path `.../tests/test_test_graph_port.py:generic-api-key:2198`. Lines 24, 28 and 29 name the same file at past commits for the history scan; they stay as they are. The team-gated twin has no entry for this file.

**Live references to the old path.**
- `pyproject.toml` line 150 is a tier pattern, a stem, so it is unchanged.
- `dev/plans/2026-12-11-test-selection-audit.md` line 74 is the step 13 plan; its path changes.
- `dev/plans/_example.md` line 72 is a frozen example record; it stays.
- Archived records stay as they are.

**Path lookup.** `repository_root` in `tests/_repo_root.py` walks up from its start through every parent, so it resolves from `tests/release/` as from `tests/`.

**A testing rule that constrains the moves.** `dev/agent_collaboration.md` > "Verification" says permanent tests guard promises through public entries, and that private-helper tests and wording pins are not kept.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_RELEASE_FOLDER` in `roster.py` | New private constant: the folder name, `release`, under the test folder. New because no folder rule exists. |
| `release_only_problems` | Extended: also refuses a file under `tests/release/` that no group places. Its docstring's list of refusals grows by that one. Plan 3 adds the outside-folder refusal. |
| `core.cli._selector_command` | Extend the existing command handler. Use the same release-only roster as ordinary runs when printing the development selection. Leave coverage and explicit release runs on their existing routes. |
| `tests/_graph_fixture.py` | New private test-support module. It holds only the port test's fixture writers that both the release file and the new development tests call, so neither copies the other: today `_git`, `_commit_fixture`, `_test_body`, `_guarded`, `_promised`, `_key_files`, `_key_inputs` and `_key_stale`. A writer only one side calls stays where it is. The ten other test files' own `_git` copies are outside this plan. |

No new public symbol.

## The work

**R. Read-through.** Read each of the 87 tests and record one of three outcomes:
- *stays:* the claim needs the graph command to run a real pytest in a fixture project. Examples: runs, resumes, workers, crash recovery, writer locks across processes, the release verdict end to end, and cross-host roster runs.
- *moves:* the claim is about what the selector, keys, coverage, store or facts compute from given inputs. Likely examples: `test_select_picks_only_files_whose_key_changes`, `test_comment_and_blank_line_edits_leave_a_python_key_unchanged`, the guard and promise selection tests at lines 1731 to 1801, `test_every_line_of_a_support_file_is_in_exactly_one_entry`, and the facts-cache tests at lines 3106 and 3185. The read decides, not this list.
- *drops:* only a test the Verification rule says not to keep, with that clause quoted.

The table of 87 rows goes in this plan's Implementation closeout.

**D. Development tests**, in chunks of about 10 to 15 moved tests, one commit each.
- Each moved test is rewritten to call the module's function in process on a small built tree. A Git repository in `tmp_path` is fine; a nested pytest is not.
- Its `Guards:` entry names the code it exercises, as an owner guard where one definition is enough.
- Moved tests go to the existing file for their subject, or to `tests/unit/test_test_graph_select.py` for selector and reader rules.
- Shared fixture writers move to `tests/_graph_fixture.py` in the first chunk.
- In a throwaway worktree, plant one fault per subject file the moved tests exercise (for example one in `select.py`, one in `store.py`), and record that a development test fails on it. The fault is never committed.

**M. Move and mark**, in one commit:
- `git mv` the port test to `tests/release/test_test_graph_port.py` and delete every *moves* and *drops* test from it, so no test runs in both sets.
- Add a `release_only` group to `pyproject.toml`: hosts mac, linux and windows, pattern `test_test_graph_port`, and the reason "the graph command end to end in a fixture project".
- Add the first refusal to `roster.py`, copy it to its twin, and finalize the lock row with `install/scaffold.py upgrade --target . --finalize`.
- Reconcile the current-tree allowlist with the reported fixture. The digest it named was removed in `efa22bc1a`. Remove the unused exact entry if the portable scan confirms the fixture is absent, and keep the historical entries.
- Repoint the step 13 plan's reference.

**W. Written rule.**
- `tests/README.md` gains the rule in Response finding 4's wording: what makes a test release, that focused security tests stay in development, the folder, and the two new refusals in the release-only paragraph.
- `dev/rules/testing.md` gains one sentence: a new test joins the development set unless it drives a whole product through its public command; it links to `tests/README.md`.
- `dev/modules/test-graph.md` is unchanged. Its line 426 describes release-only files in certification, which still holds.

**Doctrine surface.** `dev/` and the maintainer-only part of `tests/README.md`; no methodology change. Doc tier: `dev/`.

**Coordination.** Board step 13, the test-selection audit, edits the port test's guards. It runs after this plan and works on the new path.

## Scope check

The same as the proposal. Splitting it into three plans follows the plan rule in `dev/agent_collaboration.md` > "Plans".

## Shown working

- **Roster check:** `tests/contract/test_test_graph_roster.py` gains one case for the new refusal: a fixture file under `tests/release/` that no group places is refused, and the same file placed by a group passes, as the known positive.
- **Moved tests:** each one passes in its development file through the graph, and each subject file's planted fault is recorded.
- **Real tree:** `python -B dev/tools/test_graph.py roster check` passes after step M.
- **Selection:** after step M, `select` for a code edit in `dev/tools/_test_graph/core/store.py` lists development files and not `tests/release/test_test_graph_port.py`.
- **Coverage:** `coverage --current` shows that each of the 18 graph files the port test guards is guarded by at least one development file. A file with none gets a development test before step M.
- **Secret scan:** `python dev/tools/portable_security_sweeps.py` after step M reports no new finding.
- **The release file itself:** one graph run naming `tests/release/test_test_graph_port.py` on the Mac is green.
- **The saving:** the new development tests' graph time is measured and set against the 1,682 s removed.

A run of more than ten test files needs the Maintainer's approval of the count.

## Plan review -- Claude Reviewer (Sonnet 5.5) -- 2026-12-12

I read the plan against the roster code, `pyproject.toml`, the port test and the allowlist at `82a87affc`. I ran `python -B dev/tools/test_graph.py roster check`, which passes today (154 files, 5 tiers). I ran nothing else.

1. **The second refusal breaks the real tree in Plan 1.** Step M adds "refuse a placed file outside `tests/release/`", and Shown working says `roster check` passes afterward. The nine existing release-only files (`test_reference_model_graph`, the four `test_quality_gate_*`, `test_check_release_publication`, `test_release_members_contract`, `test_portable_security_sweeps`, `test_security_check`) sit in `tests/` until Plan 3 moves them. So the check fails after M and stays failing until Plan 3. Fix: add only the "file under `tests/release/` that no group places" refusal now, and add the outside-folder refusal in Plan 3's move commit. Or have Plan 1 own all the moves, which undoes the split.
2. **Reuse of `_git` and `_commit_fixture`.** The plan moves the port test's copies into a new `tests/_graph_fixture.py`. Ten other test files define their own `_git` (for example `test_test_graph_coupling.py`, `test_interpreted_rows.py`, `test_manifest.py`). Check whether one of them, or an existing helper such as `tests/_session_tree.py`, already does the job. The planned-symbols list gives no reuse reason for these two. `_key_stale` (line 2497) is used by the key tests but is not on the move list.
3. **Graph files that lose routine coverage.** A release-only file is skipped by `select`. The Coverage check says a graph file guarded only by the port test is "listed with a reason", but not who accepts that reason. Name the rule: such a file goes in the closeout as `Remaining:` for the Maintainer to see, since runner, lock and crash-recovery code would then be tested only at release.
4. **Simpler set (fewer tests).** One planted fault per chunk across about six chunks is more than the Verification rule asks. One per subject file (store, roster, select) delivers the same, if you prefer.
5. **Smaller points.** Say who removes the moved tests from the port file (M, from the R table) so no test runs in both places after M. Confirm `repository_root(Path(__file__))` still resolves from `tests/release/`; the port test uses it at line 133.

**Foundations:**

1. **What already exists?** The roster, store, matlab and roster-contract homes are right; finding 2 is the miss.
2. **Is the arc complete?** Not as written: finding 1. The twin, lock row, allowlist and step 13 reference are covered.
3. **Is there a simpler set of changes, including fewer tests?** Finding 4; otherwise no.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-12

All five findings are accepted and folded into the plan above.

1. **The outside-folder refusal.** The nine existing release-only files stay in `tests/` until Plan 3, so that refusal would fail the real tree. Plan 1 adds only the refusal for an unplaced file under `tests/release/`; Plan 3 adds the other in its move commit.
2. **The shared helper module.** It now holds only the writers both sets call, listed by name, `_key_stale` and `_key_files` included; a writer one side calls stays in that side's file. The reason is one copy instead of two. The ten other `_git` copies in other test files predate this plan and are not its subject.
3. **No exception for coverage.** The "or lists it with a reason" escape is removed. Every graph file the port test guards gets at least one development guard before step M, as the proposal promised.
4. **Planted faults.** One per subject file the moved tests exercise, not one per chunk.
5. **Small points.** Step M deletes the *moves* and *drops* tests from the release file. `repository_root` walks every parent, so it resolves from `tests/release/`; I read `tests/_repo_root.py` lines 7 to 14.

## Implementation note -- Codex -- 2026-12-12

The `select` command reported release-only tests because only the run command read the release roster. The selection check in this plan requires the command to omit them. Reuse the run command's roster reader in `core.cli` and apply it to the printed selection. The Maintainer asked to group graph tests by Step. Run the committed development checks together before marking their originals, then run the named release-set proof.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 2 | 47287.2 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 1 | 21406 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 4 | 95278.4 | none | unknown | none |
| record-implementation-evidence | gpt-6.2-sol | high | 1 | 20258.4 | none | unknown | none |
| implement-move | gpt-6.2-sol | high | 11 | 931571.4 | none | unknown | none |
| implement | gpt-6.2-sol | high | 218 | 9983434.6 | none | unknown | none |
| plan-response | claude-opus-5-5 | high | 8 | 633019.2 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 7 | 498001.2 | none | unknown | none |
| plan-review | claude-sonnet-5-5 | medium | 5 | 92762.4 | none | unknown | none |
| plan | claude-opus-5-5 | high | 6 | 353080.6 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-release-and-development-test-sets.md&#58; response | claude-opus-5-5 | high | 1 | 72152.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-12-claude-release-and-development-test-sets.md&#58; draft | claude-opus-5-5 | high | 4 | 269634.8 | none | unknown | none |

Commits: 14 before the archive commit (changed the plan or name it).

## Implementation evidence -- Codex (Implementation) -- 2026-12-12

I recorded the graph port cases below. Of the 87 original cases, 39 moved to development files, 45 remain in the release workflow, and three private-helper cases were dropped. The public promises covered by those three still have tests. The shared fixture supplies only setup used by both sets.

- The Mac graph recorded the three focused port files green in the grouped development run at `11f7e4e060`. Their recorded test durations sum to 117.41 seconds on Cairn Python 3.13.13. The former port file took 1,682 seconds at `6568bf6af`. The 117.41 seconds cover the development files only.
- Disposable changes to 15 subject files each made a focused check fail. The final guard lookup named development coverage for all 18 graph sources guarded by the release port file.
- The move in `b1ea48ca7` retained 45 release cases. The portable sweep in an isolated checkout at that commit reported CLEAN for both the current tree and history after updating the current-tree location. The three historical exceptions remain.
- The real roster check passed after the moves. A disposable edit to the graph store's `read_board` selected the named development checks and omitted the port release file. The standalone selection command now reads the same release-only roster as the run command.

The named release port file passed on Mac at `2fd8ad9476` with Cairn Python 3.13.13. The graph stored 1,360.18 seconds for the file. That release workflow remains in the release set.

### Focused fault evidence

Each temporary pytest check below selected the named node on Mac with Cairn Python 3.13.13. The disposition table records the final filenames. The runner interface has no body to fault.

```text
detected | core/select.py | tests/unit/test_test_graph_select.py::test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes | Compare the old tree to itself.
detected | core/cli.py | tests/unit/test_test_graph_select.py::test_coverage_inspection_separates_guards_from_imports_without_a_store | Send coverage to the wrong command handler.
detected | core/coverage.py | tests/unit/test_test_graph_select.py::test_coverage_inspection_separates_guards_from_imports_without_a_store | Suppress the current coverage inventory.
detected | core/store.py | tests/test_test_graph_store.py::test_the_board_read_follows_a_linked_store_folder_but_refuses_a_linked_file | Ignore saved results on a read.
detected | core/certify.py | tests/test_test_graph_store.py::test_a_green_survives_more_runs_than_the_old_snapshot_cap | Classify an applicable pass as stale.
detected | core/facts.py | tests/unit/test_test_graph_select.py::test_facts_cache_hits_for_every_summarize_reader | Treat ordinary source files as too large to read.
detected | languages/__init__.py | tests/unit/test_test_graph_select.py::test_facts_cache_hits_for_every_summarize_reader | Ignore the attached facts cache.
detected | languages/scan.py | tests/unit/test_test_graph_select.py::test_every_line_of_a_support_file_is_in_exactly_one_entry | Omit the unowned lines from source partitioning.
detected | languages/python/reader.py | tests/unit/test_test_graph_select.py::test_comment_and_blank_line_edits_leave_a_python_key_unchanged | Hash otherwise harmless comments.
detected | languages/markdown/reader.py | tests/unit/test_test_graph_select.py::test_a_whole_file_guard_names_a_file_with_a_promise_block | Treat a readable promise as absent.
detected | languages/python/plugin.py | tests/test_test_graph_store.py::test_a_worker_writes_its_report_through_the_session_kernel_and_refuses_a_missing_or_linked_tool_folder | Return an object with no report writer for a valid tool folder.
detected | languages/python/environment.py | tests/test_test_graph_store.py::test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence | Return an unusable import observation for the valid worker.
detected | languages/python/runner.py | tests/test_test_graph_store.py::test_pytest_start_makes_its_folder_under_the_process_temp_and_removes_it | Put the temporary report under the fixture project rather than its private temporary directory.
detected | languages/interpreted.py | tests/test_test_graph_store.py::test_native_report_requires_complete_case_outcomes[pass-pass] | Omit successful interpreted case rows from the result.
detected | languages/matlab/runner.py | tests/test_test_graph_store.py::test_native_report_requires_complete_case_outcomes[pass-pass] | Classify a reported MATLAB pass as a failure.
```

### Original graph port cases and final destinations

| Original case | Placement | Outcome retained |
|---|---|---|
| `test_a_worker_writes_its_report_through_the_session_kernel_and_refuses_a_missing_or_linked_tool_folder` | development: `tests/test_test_graph_store.py::test_a_worker_writes_its_report_through_the_session_kernel_and_refuses_a_missing_or_linked_tool_folder` | A real tools folder exposes the worker reader. Missing and linked tool folders are refused. | Python worker plugin refuses a missing or linked tool folder before loading the session kernel. |
| `test_native_report_requires_complete_case_outcomes` | development: `tests/test_test_graph_store.py::test_native_report_requires_complete_case_outcomes` | MATLAB report validation and runner folding use supplied report bytes and require no MATLAB process. |
| `test_init_writes_a_table_with_which_a_src_layout_selects_and_runs_green` | release | Graph init, select, a real pytest launch, and status succeed together for a src layout. |
| `test_a_package_imported_under_another_name_records_from_its_own_folder` | release | Only a real Python launch with a second importable copy proves the adopted package came from its own checkout. |
| `test_init_and_the_table_refuse_unsafe_or_incomplete_setups` | development: `tests/unit/test_test_graph_select.py::test_init_and_the_table_refuse_unsafe_or_incomplete_setups` | Public init and table loaders reject external configuration and leave the fixture unchanged. |
| `test_the_board_read_follows_a_linked_store_folder_but_refuses_a_linked_file` | development: `tests/test_test_graph_store.py::test_the_board_read_follows_a_linked_store_folder_but_refuses_a_linked_file` | Read-only board status accepts the linked folder while refusing a linked evidence file. |
| `test_an_empty_board_says_why_with_fixed_text` | development: `tests/test_test_graph_store.py::test_an_empty_board_reports_the_reason_without_disclosing_input` | Public board status can identify missing, malformed, old and newer evidence without exposing raw input. |
| `test_init_reads_the_one_testpaths_folder_and_refuses_others` | development: `tests/unit/test_test_graph_select.py::test_init_reads_the_one_testpaths_folder_and_refuses_others` | Public init resolves pytest's testpaths and refuses unsupported folders before writing. |
| `test_two_worker_run_requires_complete_worker_collections_and_records_outcomes` | release | A real two-worker collection and teardown produce result records. |
| `test_remote_graph_keeps_every_temporary_folder_in_the_private_root_and_records_results` | release | Remote launcher and real workers inherit the private temporary root and leave no scratch files. |
| `test_pytest_start_makes_its_folder_under_the_process_temp_and_removes_it` | development: `tests/test_test_graph_store.py::test_pytest_start_makes_its_folder_under_the_process_temp_and_removes_it` | The Python runner's public launch boundary creates and removes its report directory around one stubbed child. |
| `test_serial_graph_refuses_configured_workers_before_running_cases` | release | Actual pytest startup must refuse a configured worker count before loading a conftest or test. |
| `test_parallel_graph_refuses_when_pytest_does_not_load_xdist` | release | Actual pytest startup with xdist autoload disabled refuses the requested parallel mode. |
| `test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence` | development: `tests/test_test_graph_store.py::test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence` | Public Python folding rejects incomplete, foreign or inconsistent worker observations from supplied reports. |
| `test_a_replaced_xdist_worker_keeps_the_files_that_fully_passed` | development: `tests/test_test_graph_store.py::test_a_replaced_xdist_worker_keeps_the_files_that_fully_passed` | Public Python folding retains only complete passes after reported worker loss. |
| `test_strict_release_refuses_parallel_start_before_collection` | release | The release gate must reject xdist through a real pytest launch before collection. |
| `test_save_run_refuses_a_replaced_graph_whose_sequence_has_climbed` | release | A real run seeds evidence before the test checks a concurrent store replacement at publication. |
| `test_a_resume_recipe_without_the_token_or_with_another_is_not_used` | removed | The private incomplete recipes are replaced by malformed-generation cases through the public named-resume command. Verification: “Do not keep private-helper tests, change-specific pins or wording tests.” |
| `test_a_green_survives_more_runs_than_the_old_snapshot_cap` | development: `tests/test_test_graph_store.py::test_a_green_survives_more_runs_than_the_old_snapshot_cap` | Seed one pass through the writer, then verify older applicable per-file results survive later writes and become stale after an input edit. |
| `test_documented_release_verdict_reads_ordinary_results_and_saved_skips` | release | End-to-end release certification runs stale release-only files and resolves ordinary result and saved skip gaps. |
| `test_an_expected_failure_is_recorded_with_its_reason` | release | Actual pytest must record a strict expected failure and its reason in graph evidence. |
| `test_release_skip_requires_same_case_active_condition_and_phase` | development: `tests/test_test_graph_store.py::test_release_skip_requires_same_case_active_condition_and_phase` | The public candidate skip decision accepts only the same active case, matching phase, source, host and policy. |
| `test_release_spot_check_runs_only_the_rounded_seeded_sample` | release | A real release spot check must run exactly the seeded sample and leave the board untouched. |
| `test_release_preflight_refuses_untracked_code_before_imports` | release | Keep the release preflight guard's attempted initialization sentinel so it exercises the real entry point before imports. |
| `test_named_runs_reuse_passes_and_leave_uncertified_gaps` | release | Named runs launch real pytest and certify the recorded passes while reporting files that were excluded. |
| `test_coverage_inspection_separates_guards_from_imports_without_a_store` | development: `tests/unit/test_test_graph_select.py::test_coverage_inspection_separates_guards_from_imports_without_a_store` | In-process lookup and coverage distinguish declared guards, imports, missing promises and unreadable inputs. |
| `test_coverage_compares_two_commits_across_a_committed_rename` | development: `tests/unit/test_test_graph_select.py::test_coverage_compares_two_commits_across_a_committed_rename` | In-process coverage on small Git revisions follows a committed test rename. |
| `test_lost_public_promise_and_changed_test_helper_select_their_readers` | development: `tests/unit/test_test_graph_select.py::test_lost_public_promise_and_changed_test_helper_select_their_readers` | Compare in-memory trees with the public selector to verify export, helper and unreadable owner behavior. |
| `test_status_refuses_to_reuse_results_when_old_plain_source_is_oversized` | release | The current test verifies graph status transitions after storing evidence through the public run and changing historical source. |
| `test_markdown_edits_use_declared_inputs_and_keep_structural_discovery` | development: `tests/unit/test_test_graph_select.py::test_markdown_edits_use_declared_inputs_and_keep_structural_discovery` | Seed saved evidence and use public selection and status to verify Markdown and declarations without launching pytest. |
| `test_shipped_templates_select_declared_promises_and_actual_inputs` | release | Keep the protected selection checks on shipped templates together with the real graph passes and failed run on unreadable input. |
| `test_cross_platform_named_run_filters_the_files_and_the_canary` | release | Real cross-host named and ordinary execution exercises roster admission, release exclusion and canary filtering together. |
| `test_the_runner_refuses_roster_work_without_a_roster_table` | release | The CLI and runner both refuse cross-platform work before touching a store without a roster. |
| `test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint` | development: `tests/unit/test_test_graph_select.py::test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint` | Configured roster edits leave selection's settings hash and the runner's measured fingerprint unchanged. |
| `test_clerical_settings_keep_the_environment_and_result_settings_do_not` | release | The real runner reuses admission after clerical edits and stops when result settings change. |
| `test_a_crashed_run_keeps_the_files_that_finished_green` | release | A launched process exits during pytest while the graph records only finished, applicable green files. |
| `test_two_workers_save_a_green_file_while_a_later_one_runs` | release | Actual workers publish an early pass while a later file runs, with a subsequent final failure taking precedence. |
| `test_a_resumed_run_saves_one_file_after_another` | release | A real resumed run records each finished file and retains its recipe when another file crashes. |
| `test_the_summary_names_why_each_file_ran_and_the_stale_files_outside` | release | A real named run and rerun distinguish fresh, reused, failed and unrelated stale files in the public summary. |
| `test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets` | release | The canary itself changes tracked state and the real graph must refuse to start planned test files. |
| `test_preview_is_read_only_and_whole_graph_follows_the_routine_limit` | development: `tests/unit/test_test_graph_select.py::test_preview_is_read_only_and_whole_graph_follows_the_routine_limit` | Use graph preview and its public refusal status to verify the approval limit without starting pytest. |
| `test_partial_graph_launch_above_ten_needs_named_approval` | release | The correct named approval must permit a real run, where absent and mismatched counts refuse it. |
| `test_extra_pytest_target_is_refused_before_its_setup_runs` | release | Keep the real pytest-start probe and its untouched outside conftest sentinel. |
| `test_named_resume_validates_recipe_without_changing_the_board_format` | release | A real stopped and resumed run validates the original selection and clears the published recipe. |
| `test_a_changed_environment_stops_until_confirmed` | release | A real canary must run after explicit environment confirmation, and stay absent before confirmation. |
| `test_run_keeps_only_applicable_private_checkout_results` | release | A real private pytest checkout reads its starting bytes while concurrent caller changes affect result eligibility. |
| `test_named_graph_run_refuses_uncommitted_inputs_before_pytest` | release | The graph refuses a real named launch while inputs are uncommitted. |
| `test_unnamed_pass_cannot_displace_a_newer_failure` | release | A failure published during an actual pytest run takes precedence over that run's later pass. |
| `test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes` | development: `tests/unit/test_test_graph_select.py::test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes` | Public selection distinguishes semantic guard edits, harmless formatting, and simultaneous input changes. |
| `test_a_body_edit_of_an_unguarded_promised_owner_is_named_unguarded` | development: `tests/unit/test_test_graph_select.py::test_a_body_edit_of_an_unguarded_promised_owner_is_named_unguarded` | Public selection names an edited promised owner when it has no guard and clears the finding with a guard. |
| `test_a_folder_guard_selects_for_any_file_in_a_code_root_folder_and_coverage_agrees` | development: `tests/unit/test_test_graph_select.py::test_a_folder_guard_selects_for_any_file_in_a_code_root_folder_and_coverage_agrees` | Public selection and lookup agree on code and data covered by a declared folder guard. |
| `test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else` | development: `tests/unit/test_test_graph_select.py::test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else` | Public selection distinguishes explicit trusted guard lists, missing lists and unreadable declarations. |
| `test_a_late_positive_is_refused_after_a_board_restart_or_a_newer_failure` | removed | Its assertions exercise only the private late-positive helper. Verification: “Do not keep private-helper tests, change-specific pins or wording tests.” The replacement and concurrent-failure runs keep their public outcomes. |
| `test_newer_graph_store_is_left_intact_at_both_boundaries` | release | A live fixture pytest replaces the board with a newer format mid-run, and both admission and publication preserve it. |
| `test_a_failed_write_preserves_saved_evidence` | release | Keep the release-record rollback variant because that case launches the real runner before publication. Other variants use writer boundaries in the same test. |
| `test_a_leftover_writer_lock_does_not_block_a_write_and_stays` | release | Retain the lock lifecycle alongside timeout and concurrent writers as an operating-system writer-lock check. |
| `test_a_writer_that_cannot_lock_in_time_records_nothing` | release | A separately held OS writer lock blocks the writer and leaves previous evidence untouched. |
| `test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written` | release | Keep every hostile lock type and race variant at the existing OS writer boundary. |
| `test_overlapping_writers_serialize_publication` | release | Concurrent writers contend for actual OS locks, across both the same and separate board files, including rollback. |
| `test_fresh_repository_creates_only_the_new_store` | release | A fresh graph command must launch pytest and create just the supported new store. |
| `test_a_whole_file_guard_names_a_file_with_a_promise_block` | development: `tests/unit/test_test_graph_select.py::test_a_whole_file_guard_names_a_file_with_a_promise_block` | The real repository's whole-guard inventory and its scratch controls run no child pytest. |
| `test_planning_folders_are_not_read_by_the_graph` | development: `tests/unit/test_test_graph_select.py::test_planning_folders_are_not_read_by_the_graph` | Public worktree reading excludes planning paths while an enabled control sees those files. |
| `test_select_picks_only_files_whose_key_changes` | development: `tests/unit/test_test_graph_select.py::test_select_picks_only_files_whose_key_changes` | The public selector and result-key comparison agree across declared input classes in a small tree. |
| `test_keys_are_independent_of_the_python_version` | development: `tests/unit/test_test_graph_select.py::test_result_keys_do_not_depend_on_ast_dump` | Public result keys are unchanged when the version-dependent AST display changes, as the selector promises. |
| `test_key_comparison_names_each_difference` | development: `tests/unit/test_test_graph_select.py::test_key_comparison_names_each_difference` | Public key comparison exposes changed, added, removed and unresolved entries from supplied keys. |
| `test_read_revision_ignores_replace_refs` | development: `tests/test_test_graph_git_reads.py::test_read_revision_ignores_replace_refs` | Public revision reading ignores replace refs and refuses invalid SHA forms, using a small real Git fixture. |
| `test_every_line_of_a_support_file_is_in_exactly_one_entry` | development: `tests/unit/test_test_graph_select.py::test_every_line_of_a_support_file_is_in_exactly_one_entry` | The public Python reader's source-layout interface accounts for every line exactly once. |
| `test_plain_run_and_status_leave_out_files_not_flagged_for_the_host` | release | Real host-filtered graph runs and status exclude files outside the active roster. |
| `test_a_graph_run_appends_one_line_with_the_identity_it_ran_under` | removed | Direct private logger and formatter assertions give way to the actual run log and public graph outcomes in the named-run case. Verification: “Do not keep private-helper tests, change-specific pins or wording tests.” |
| `test_whole_file_guard_without_a_promise_block_keys_on_the_file` | development: `tests/unit/test_test_graph_select.py::test_whole_file_guard_without_a_promise_block_keys_on_the_file` | Public result key comparison detects changed whole-file content and fails closed on missing guards. |
| `test_a_passing_pytest_file_cannot_publish_with_an_unreadable_whole_file_guard` | release | A successful real pytest case cannot publish a pass with an unreadable guarded file, while its neighbor can publish. |
| `test_comment_and_blank_line_edits_leave_a_python_key_unchanged` | development: `tests/unit/test_test_graph_select.py::test_comment_and_blank_line_edits_leave_a_python_key_unchanged` | Public graph keys ignore Python comments and blank lines while retaining code, strings and docstrings. |
| `test_a_comment_free_hash_is_the_same_on_each_python_and_keeps_strings` | release | The cross-interpreter equality assertion needs real, separately invoked Python versions; its one-version behavior is also covered in development. |
| `test_a_whole_module_os_skip_leaves_the_file_out` | development: `tests/test_test_graph_store.py::test_a_whole_module_os_skip_leaves_the_file_out` | In-process run preview excludes active whole-module marks on LF and CRLF sources and verifies a recognized companion. |
| `test_a_disputed_skip_declaration_stays_listed` | development: `tests/test_test_graph_store.py::test_a_disputed_skip_declaration_stays_listed` | In-process run preview keeps ambiguous declarations in scope and checks every original refusal variant in one tree. |
| `test_skipping_disabled_by_addopts_leaves_no_companion_check` | development: `tests/test_test_graph_store.py::test_skipping_disabled_by_addopts_keeps_the_test_listed` | In-process run preview keeps a marked file when pytest’s skipping plugin is disabled. |
| `test_status_run_and_certify_leave_out_a_skipped_file` | release | A real ordinary run and saved-status certification agree about a platform-skipped file. |
| `test_a_named_left_out_file_is_deselected_not_refused` | release | A real named invocation deselects the platform-skipped file and launches its neighbor. |
| `test_a_canary_part_with_every_file_left_out_falls_back` | development: `tests/test_test_graph_store.py::test_a_canary_part_with_every_file_left_out_falls_back` | Graph preview can show the fallback for a canary part whose registered file is left out, without starting pytest. |
| `test_the_roster_decides_under_cross_platform` | release | The actual cross-platform runner follows the roster even for a platform-skipped file. |
| `test_a_release_required_file_the_mark_leaves_out_is_still_a_gap` | release | A real release command treats an ordinary omitted required file as a gap and refuses the spot check. |
| `test_the_accepted_files_list_reads_either_name_and_refuses_both` | development: `tests/test_test_graph_store.py::test_the_accepted_files_list_reads_either_name_and_refuses_both` | Public accepted-list reading verifies backward compatibility and invalid or conflicting files. |
| `test_a_native_mark_needs_a_roster_that_runs_its_file` | development: `tests/test_test_graph_store.py::test_a_native_mark_needs_a_roster_that_runs_its_file` | Public native-roster validation requires an applicable host for each marked file and retains both platform cases. |
| `test_crlf_working_copy_and_line_ending_refusals` | release | Real graph selection, pytest admission and status together check CRLF normalization, attributes and refusal boundaries. |
| `test_command_wide_summarize_memo` | development: `tests/unit/test_test_graph_select.py::test_command_wide_summarize_memo` | Public select output remains correct while one analysis per source is reused within each command. |
| `test_facts_cache_hits_for_every_summarize_reader` | development: `tests/unit/test_test_graph_select.py::test_facts_cache_hits_for_every_summarize_reader` | Public reader dispatch yields the same facts from the persisted cache for every supported code reader, without replaying Git history ten times. |
| `test_facts_cache_invalidates_and_fails_closed` | development: `tests/unit/test_test_graph_select.py::test_facts_cache_invalidates_and_fails_closed` | Public selection and result keys agree with their uncached answers after input and cache changes. Coverage leaves a malformed cache unchanged. |
## Code review -- Codex (independent Reviewer) -- 2026-12-12

I found no code defect in the portions checked. The named Mac graph run recorded the release port file green: 67 cases in 1,360.18 graph seconds at `2fd8ad9476`, according to the coordinator. Two other files in the batch failed outside Plan 1; the coordinator reports that both and `content_scan` passed the corrective batch at `8f4c3bd1d` (287 cases passed, one skipped).

I read the Plan 1 implementation at `2fd8ad9476`, the committed move and selector changes, the roster rule and contract test, and the supplied implementation evidence and 87-case disposition table. The evidence reports 39 cases moved, 45 retained and three removed; it reports a grouped Mac development graph pass, planted faults in 15 subject files, all 18 original graph guards represented in development, a roster check, selection probe and clean portable sweep. I compared all 87 original test names with the table and committed destinations: 39 development destinations, 45 retained release cases, and three removals. I compared the assertion expressions in all 39 moved cases and the four changed retained bodies with their originals. I found no lost outward outcome in that comparison; I did not independently execute every parameter or prove fixture equivalence. I did not run a graph or reproduce the planted faults. I did not independently run the release graph; I rely on the coordinator’s reported result. I have no independent timing measurement.

**Foundations:**

1. **What already exists?** The selector reuses the run command's release-only roster reader, and the shared Git fixture extracts the writers used by both test sets.
2. **Is the arc complete?** The roster, twin, scan policy, selection and development evidence are present in the implementation report. The coordinator reports the named Mac release file green; I did not independently run it.
3. **Is there a simpler set of changes, including fewer tests?** I found no smaller change that I can establish preserves the reviewed outcomes from the material I checked.

## Implementation closeout -- Codex (Implementation) -- 2026-12-12

The code review found no actionable defect. The development and release evidence above completes the named check. All 18 graph sources guarded by the release port workflow have development guards. The Mac graph recorded the released port file green and no further run of it was needed after the two other files were repaired.

Remaining: none.
