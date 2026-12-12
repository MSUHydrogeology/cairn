# Plan 1: The release folder and the graph port test

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-release-and-development-test-sets.md](../proposals/archive/2026-12-12-claude-release-and-development-test-sets.md)
**Status**: implementing
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`

## Build summary

The graph port test moves to a new `tests/release/` folder as a release-only file, after each of its 87 tests is read and the ones that check one step are rewritten as fast development tests; the roster check gains the folder rule.

Proposed paths:
- `tests/release/`
- `tests/release/test_test_graph_port.py`

## Plans in this step

The proposal covers 32 files and 795 tests, too much for one read, so board step 11 has three plans:
- **Plan 1, this one:** the folder, the roster refusals, the written rule, and `tests/test_test_graph_port.py`. This is the largest single saving: 1,682 s at its last pass, at `6568bf6af`.
- **Plan 2:** the 22 install and upgrade files, `test_upgrade.py` first. It adds the second host group and removes the five Mac-only entries from `system_independent`, as the proposal's Response finding 2 requires.
- **Plan 3:** the read-through of the nine files that are already release-only, their move into the folder, and the second roster refusal (a placed file outside the folder), which can only hold once every release-only file is inside it.

Plan 2 opens when this plan is accepted, so it builds on a reviewed folder rule. Plan 3 opens after Plan 2.

## What exists

**The roster.**
- `release_only_problems` in `dev/tools/_test_graph/core/roster.py` (line 325) refuses three things: a pattern that places no file, a file two groups place, and a file on both `release_only` and `system_independent`.
- Patterns match file stems, so a file keeps its patterns when it moves folders. `tests/contract/`, `tests/security/`, `tests/unit/` and `tests/integration/` already hold test files.
- `roster.py` has a byte-identical shipped twin under `templates/modules/default-on/_test_graph/core/` and a lock row.

**The port test.**
- `tests/test_test_graph_port.py` has 87 tests in 3,295 lines and guards 18 graph files whole.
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

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
