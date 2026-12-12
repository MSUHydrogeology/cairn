# Plan 1: The release folder and the graph port test

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-release-and-development-test-sets.md](../proposals/archive/2026-12-12-claude-release-and-development-test-sets.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/certifying-runs.md`

## Build summary

The graph port test moves to a new `tests/release/` folder as a release-only file, after each of its 87 tests is read and the ones that check one step are rewritten as fast development tests; the roster check gains the folder rule.

Proposed paths:
- `tests/release/`
- `tests/release/test_test_graph_port.py`
- `tests/_graph_fixture.py`
- `tests/unit/test_test_graph_select.py`

## Plans in this step

The proposal covers 32 files and 795 tests, too much for one read, so board step 11 has three plans:
- **Plan 1, this one:** the folder, the roster refusals, the written rule, and `tests/test_test_graph_port.py`. This is the largest single saving: 1,682 s at its last pass, at `6568bf6af`.
- **Plan 2:** the 22 install and upgrade files, `test_upgrade.py` first. It adds the second host group and removes the five Mac-only entries from `system_independent`, as the proposal's Response finding 2 requires.
- **Plan 3:** the read-through of the nine files that are already release-only, and their move into the folder.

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

**A testing rule that constrains the moves.** `dev/agent_collaboration.md` > "Verification" says permanent tests guard promises through public entries, and that private-helper tests and wording pins are not kept.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_RELEASE_FOLDER` in `roster.py` | New private constant: the folder name, `release`, under the test folder. New because no folder rule exists. |
| `release_only_problems` | Extended: also refuses a file under `tests/release/` that no group places, and a placed file outside that folder. Its docstring's list of refusals grows by those two. |
| `tests/_graph_fixture.py` | New private test-support module. The fixture writers that both the release file and the new development tests use (`_git`, `_commit_fixture`, `_test_body`, `_guarded`, `_promised`, `_key_inputs`) move here from the port test, so there is one copy. |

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
- In a throwaway worktree, each chunk plants one fault in a step its moved tests call and records that a development test fails on it. The fault is never committed.

**M. Move and mark**, in one commit:
- `git mv` the port test to `tests/release/test_test_graph_port.py`, without its moved tests.
- Add a `release_only` group to `pyproject.toml`: hosts mac, linux and windows, pattern `test_test_graph_port`, and the reason "the graph command end to end in a fixture project".
- Add the two refusals to `roster.py`, copy it to its twin, and finalize the lock row with `install/scaffold.py upgrade --target . --finalize`.
- Update allowlist line 51 to the new path and to the line the scan reports.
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

- **Roster check:** `tests/contract/test_test_graph_roster.py` gains one parameterized case for the two refusals. Each refusal has a fixture roster that it refuses, and a correct placement that passes, as the known positive.
- **Moved tests:** each one passes in its development file through the graph, and each chunk records its planted fault.
- **Real tree:** `python -B dev/tools/test_graph.py roster check` passes after step M.
- **Selection:** after step M, `select` for a code edit in `dev/tools/_test_graph/core/store.py` lists development files and not `tests/release/test_test_graph_port.py`.
- **Coverage:** `coverage --current` shows that each of the 18 graph files the port test guards is guarded by at least one development file, or lists it with a reason.
- **Secret scan:** `python dev/tools/portable_security_sweeps.py` after step M reports no new finding.
- **The release file itself:** one graph run naming `tests/release/test_test_graph_port.py` on the Mac is green.
- **The saving:** the new development tests' graph time is measured and set against the 1,682 s removed.

A run of more than ten test files needs the Maintainer's approval of the count.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
