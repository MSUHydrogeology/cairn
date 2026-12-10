# Organize the Meter's tests by component

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Move the 10 tests of `tests/test_meter.py` that reach one `_meter/` component directly into small component test files, with guards narrowed to that component, and keep the other 37 tests, which drive the whole command, in `tests/test_meter.py` with its full guard list. Shared setup moves to `tests/meter_support.py`.

Proposed paths: `tests/meter_support.py`, `tests/test_meter_config.py`, `tests/test_meter_ledger.py`, `tests/test_meter_readers.py`, `tests/test_meter_report.py`, `tests/test_meter_stages.py`.

## Context

The board row "Organize the tests by component" left the Meter's tests until the shared-helpers work was archived; group 3 is archived. The Maintainer, 2026-12-09: "the Meter's tests: ... as a light proposal: regroup them by component and apply the testing rule." The precedent is `dev/plans/archive/2026-12-08-organize-session-tests-by-component.md`.

Measured 2026-12-09 with `ast`; nothing run:

* `meter.py` is a launcher over `templates/skills/_lib/_meter/` (nine files, 6,389 lines). `tests/test_meter.py` has 47 tests (1,295 lines) and `tests/test_meter_split.py` 15 (launcher loading and layout; unchanged here).
* The module's own docstring says it is "exercised through its command line", and its `Whole-file guard reasons` say every component is guarded because every test goes through it. The first draft proposed splitting all 47 by component; the review found that 40 of 47 run the whole command, so most would land in a launcher file, which is this proposal's own "signal it is wrong". This revision takes the review's first cheaper alternative.
* The promise level here is outward: a person runs the command and reads the files it writes.

**Step 1 table** (test, component it reaches, by what it calls; line numbers in `test_meter.py` at `16e991aae`):

| Tests | Reaches | Calls |
|---|---|---|
| 360 `a_plan_is_named_the_same_whether_bare_or_archived...` | `report.py` | `build_report`, `render_report` |
| 554 `reader_settings_come_from_the_consent_file...`, 702 `a_bad_workdir_map_makes_the_whole_config_invalid`, 1241 `the_ledger_is_read_through_a_linked_account_folder` | `config.py` | `validate_config_bytes`, `_kernel` |
| 1223 `the_ledger_lock_is_busy_for_a_live_holder...` | `ledger.py` | `_take_lock`, `_release_lock`, `_beat` |
| 571, 579 (`a_delegated_reply_ties...`, `a_parent_step_change...`), 1254, 1276 (`the_stage_read_follows_a_linked_project_root...`, `an_append_to_the_work_log...`) | `stages.py` | `_tie_record`, `capture_project_stages` |
| 660 `a_mapped_label_in_a_record_from_an_unapproved_root...` | `readers.py` | `read_records` |
| the other 37 (all provider, refresh, report-command, ledger-schema, price-file and delegation tests, and 388, which calls both `ledger.py` and `report.py`) | the whole command | `run_meter`, `read_export`, `refresh_after_work` or `runpy` on the launcher |

So 10 of 47 move; the command bucket is 37 of 47 and stays in place. The five price-file tests use `_ratio`, which runs `refresh`, so they stay.

## Proposal

One step at a time, each commit by explicit path, no plan (light):

1. **Move unchanged**, one commit per new file: `test_meter_config.py` (3 tests), `test_meter_stages.py` (4), `test_meter_ledger.py` (1), `test_meter_report.py` (1), `test_meter_readers.py` (1). Bodies, decorators and parametrization are cut and pasted. `Setup` and the log helpers (lines 65-206) are used by nearly every test, so `tests/meter_support.py` is certain: they move there once and both `test_meter.py` and the new files import them (the remaining 37 tests still need them). `test_meter.py` keeps its name, its 37 tests and its full `Guards:` list. The `pyproject.toml` roster (lines 206-207) gains each new file next to `test_meter`, in the same commit as the file; the `win32` row in `tests/graph_accepted.txt` stays on `test_meter.py` and gets a copy for a new file only if that file carries the POSIX skip.
2. **Narrow the guards of the new files only**: each names its one component, plus the launcher `dev/tools/meter.py` and its installed twin where the test loads it with `runpy`, and `dev/.cairn/meter-models.json` only if the test reads it. `Whole-file guard reasons:` follow.
3. **Apply the testing rule** to the six tests in the table that pin a private name, a count or wording: 1223 (`_take_lock`, `_release_lock`, `_beat`, `_LEASE`), 1241 (`_kernel`, the kernel's own refusal), 571 and 579 (`_tie_record`), 388 (`_session_block`) and 1276 (replaces `_kernel().read_regular_bytes` and asserts a call count of 2). For each: if a command-level test already shows the same outcome, delete the private one; otherwise keep it with a `Promises:` line in its component file that names the outcome a caller relies on (lock busy refusal, linked-file refusal, parent-step tie). Refusal tests that guard data or security stay. No other test body changes. Each such edit is its own commit.
4. **Check once**: an `ast` before-and-after record (same tests, source equal except step 3); `test_graph.py select` for an edit in each component names the command file and its own small file; `coverage --current` against a saved baseline shows nothing new.

Cost: about six small commits; no code under `_meter/` changes; no new tests for prose.

## Rationale

The saving is small and the proposal says so. An edit to a component still reruns `test_meter.py`, because 37 tests truly depend on every component and keep every guard. What changes is the rerun size: before, any `_meter/` edit reran all 47 tests; after, an edit to `config.py` reruns 37 + 3 = 40, `stages.py` 41, `ledger.py`, `report.py` or `readers.py` 38. That is 6 to 9 tests fewer (13 to 19 percent), and the 10 moved tests get an accurate, narrow guard list. If the Maintainer judges that too little to be worth six commits, the alternative of leaving the file and adding a promise statement to its docstring is the better choice.

## Alternatives considered

* Do nothing: no cost, no saving, and six tests keep guarding a wider set than they need.
* Split all 47 by component (the first draft): rejected, since 37 of 47 reach every component, so their narrowed guards would be false and a component edit could skip tests that read its output.
* Leave the file and add one promise statement to its docstring: cheapest; gives no rerun saving.

## Documentation / doctrine surface

No rule text changes. `tests/README.md` or `dev/modules/` pages naming a moved test, if any, are repointed. Routing per [`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Step 4 above. One recorded graph run of the touched files (host, file count and time shown to the Maintainer first if over ten files). Not a scientific result, so no expected-value check.

## Signals the change is wrong

The 37-test command file's guards turn out to need pruning (they should not: each test reaches every component); a moved test fails that passed before; an `ast` comparison shows a lost test, mark or skip; or the Maintainer finds the 6 to 9 test saving not worth the files.

## Scope delta

**Scope delta**: degraded. The first draft's full regroup (one file per component for all 47 tests, plus a launcher file) is reduced to the 10 single-component tests; **disposition**: accept (the review's finding 1 and 2 show the full regroup would make guards false).

## Review -- claude-reviewer -- 2026-12-09

**Tier**: usual (light)

**Conclusion: REVISE.** The aim is sound: a 1,295-line file that guards the whole package reruns for every Meter edit. But the proposal's own "signal the change is wrong" fires on a count I took from `4173ae44c`, so the split by component has to be justified or reshaped before acceptance.

What I did. I read the proposal, the committed `tests/test_meter.py` and `tests/test_meter_split.py`, `pyproject.toml` lines 206-207 and the `graph_accepted.txt` row. With `ast` on a copy of that commit's file, I counted which tests reach the code only through the whole command. I did not run any test, the graph or `coverage`, and I did not read the session precedent plan.

Measured:
- `tests/test_meter.py` has 47 tests. 40 of them use `run_meter`, `read_export`, `refresh_after_work` or `runpy`, which all drive the whole command. The module docstring says the same ("exercised through its command line"). Only about 7 tests could be assigned to one component by what they call.
- The file's `Whole-file guard reasons` say each component is guarded because "every test" goes through it (`scan`, `ledger`, `stages`, `linereader`, `config`, and `readers` for every provider test).
- The `test_meter_split.py` count (15) and the pyproject and `graph_accepted.txt` details match the proposal.

**Foundations**

1. **Should this happen as framed?** Not as framed. Step 1 says tests that go through the whole command go to `test_meter_launcher.py`. By my count that is about 40 of 47, so the launcher file would hold most of the tests, which is the proposal's own "signals the change is wrong". The component files would be small (a handful of tests each) and the launcher file would still rerun for every Meter edit.
2. **How does it fit the project?** The promise level here is already outward (a person runs the command and reads its files). The session tests were different if their tests called `session.py` pieces directly; the proposal should say whether that is so here. Splitting end-to-end tests by "what they call" would also make the narrowed `Guards:` lists untrue: each of those tests really does depend on the other components, so a per-component guard would let an edit to `ledger.py` skip tests that read the ledger. That loses selection safety for a rerun saving.
3. **Best alternative.** Keep the end-to-end tests in one `test_meter_command.py` (or leave `test_meter.py`), with a full guard list. Move out only the roughly 7 tests that really reach one component, and give them component-specific guards. Or do nothing and add a short promise statement to the existing docstring. Either costs less and does not shrink any guard list.
4. **What would show it wrong.** The step 1 table: if the launcher bucket holds over half the tests, withdraw or reshape. My count already says it does.

**Findings**

1. **The signal is already met.** Satisfier: put the step 1 table (test, component, by what it calls) into the proposal now, before acceptance, or narrow the scope to the tests that reach one component.
2. **Guards would become false.** Satisfier: state that a test reaching a component only through `refresh` keeps that component in its `Guards:`, so the saving is smaller than the Rationale says. Say what rerun reduction is expected, in number of tests per edited component.
3. **Step 4 is vague.** Satisfier: name a few tests that pin a private name, count or wording, or say none do. Without that, "apply the testing rule" has no checkable scope.
4. **Shared setup.** `Setup`, `run_meter` and the log helpers (lines 65-206) are used by nearly every test, so `tests/meter_support.py` is certain, not conditional. Say so, and say whether the 40 tests in one file would then still need it.
5. **Tier.** Light fits: no code under `_meter/` changes and no input path is added.

Not run: tests, graph selection, coverage. Does any rule weaken or disappear? Not in prose; the risk is the narrowed guard lists in finding 2.

## Response -- claude -- 2026-12-09

1. **Signal already met (finding 1): accepted.** I measured the same 40 of 47 and put the step 1 table in the Context. The scope is now the 10 tests that reach one component; the command tests stay in `test_meter.py`.
2. **Guards would become false (finding 2): accepted.** The command file keeps the full guard list. The expected rerun saving is stated in the Rationale: 6 to 9 tests per edited component (config 7, stages 6, ledger/report/readers 9), and the proposal says it is small.
3. **Step 4 is vague (finding 3): accepted.** Step 3 now names the six tests that pin a private name or count (1223, 1241, 571, 579, 388, 1276) and says what happens to each. The `_ratio`, `_out`, `_kinds` and `_skipped` names are local variables or helpers inside the tests, not pins.
4. **Shared setup (finding 4): accepted.** `tests/meter_support.py` is certain, and the 37 remaining tests import from it.
5. **Tier (finding 5): no change.** Light still fits.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim, answering "Do you accept the Meter tests proposal as written?" at c0007cbde:

> "Accept the meter test proposal"

## Implementation -- Claude Sonnet 5.5 (Implementer) -- 2026-12-09

Done in the order of the proposal; each commit by explicit path, `claim_check.py` returning 0 on this file before each.

* **Step 1, moves.** `e3eef5690` `tests/meter_support.py` (the constants, `Setup` and the log and run helpers, cut and pasted); then one commit per file: `e9a346c23` `test_meter_config.py` (3 tests; `LABEL` and `MAP` also moved to the support file because `test_meter.py`, config and readers all use them), `710ab0497` `test_meter_stages.py` (4), `ce4dc6e64` `test_meter_ledger.py` (1), `b789d43e7` `test_meter_report.py` (1), `735600200` `test_meter_readers.py` (1). Each commit adds its roster name next to `test_meter` in `pyproject.toml` and a `win32` row to `tests/graph_accepted.txt`: every new file keeps the file-level POSIX skip the old module carried, so each gets the same row.
* **Step 2, guards.** Folded into the step 1 commit of each file (a file with no `Guards:` list would be guarded by import, so narrow lists were written when the files were created). Each names its one `dev/tools/_meter/` component and `dev/tools/meter.py` (the tests load it with `runpy`); `meter-models.json` is not read by any moved test. `test_meter.py` keeps its 54 tests (counting parametrization) and its full `Guards:` list. The shared support file is guarded by none of the lists: it holds helpers, not a promise.
* **Step 3, the testing rule on the six tests.** Command tests already show the outcome of 571 (a delegated reply ties to the parent's earlier step: `test_a_child_reply_is_tied_to_the_parent_step_when_both_carry_the_mapped_label` and the Claude and Antigravity append tests), so it was deleted (`6128c9641`). The other five show an outcome no command test shows, so each kept its body and gained a `Promises:` docstring, one commit each: 579 parent step change leaves a sub-agent reply untied (`c5cce6a69`), 1276 an append to the work log during the read does not drop the stage capture (`3509f51d5`; its call-count assertion stays, since the proposal says no other body changes), 1223 ledger lock busy for a live holder and renewed (`1dbb305b6`), 1241 ledger read through a linked account folder (`4719df47c`), 388 this-session block counts sub-agents and names unnamed replies (`0e72ab086`, stays in `test_meter.py`).
* **Step 4, checks.** (a) `ast` before and after, docstrings stripped: the only test missing is the deleted 571; none changed or added. Collected tests: 74 before in the six files, 73 after. (b) `test_graph.py select` on a probe edit to each of `config.py`, `ledger.py`, `readers.py`, `report.py` and `stages.py` (in a throwaway worktree) names `test_meter.py` and that component's own file, nothing else. (c) `coverage --current` before (at `e1fb7c793`) against now: the first run showed one new row, `uncovered tests/meter_support.py`, caused by a `Promises:` block in its docstring; the block was replaced by plain prose (`2df80455b`) and the row is gone. No other Meter row differs. (d) One graph run of the six files, `/Users/kendal30/conda_envs/cairn/bin/python`, this Mac: 6 files passed, 0 failed (73 tests, 1.5 s).
* **Not done.** The Windows run (the `win32` rows are unconfirmed there). `dev/PLANNING.md` and the archive of this proposal are the caller's. `tests/README.md` and `dev/modules/` name no moved test.
* **Side effect for the caller.** The five `pyproject.toml` roster rows were committed by building a commit from `HEAD` plus only the one roster line, because the working copy of `pyproject.toml` holds other uncommitted work. The post-commit hook auto-released three claims (the `ship-vm-tool` claims that name `pyproject.toml`) when the first of these commits landed.

## Review -- claude-reviewer -- 2026-12-09 (implementation)

**Tier**: usual (light)

**Conclusion: ACCEPT-WITH-CHANGES.** The split was done as accepted and I found nothing broken. One guard gap could let a `config.py` edit skip tests that depend on it; one promise says more than its test shows.

What I did. I read the six new files, `tests/meter_support.py`, the `pyproject.toml` roster and `tests/graph_accepted.txt` rows, and the import lines of the five `_meter/` components. I ran `pytest` on `test_meter.py`, the five new files and `test_meter_split.py`: 89 passed, 9.6 s, this Mac. I did not re-run the implementer's `ast` before-and-after record, the `test_graph.py select` probes or `coverage --current`; I rely on the implementation note for those. I did not run Windows.

Measured:
- Roster, `win32` rows and file-level POSIX skips match the proposal; the shared support file carries no `Guards:` list and no promise.
- Deleting the old 571 test is consistent with the proposal's step 3 (command tests cover the tie).

Findings:

1. **Narrow guards leave out components the tests import through.** Each new file names one `_meter/` file plus `meter.py`. But `stages.py`, `ledger.py` and `readers.py` import from `config.py` (`_kernel`, `Unavailable`, limits), and `readers.py` also imports `linereader`, `stages`, `pricing` and `ledger`. The stage-append test patches the `_kernel` that `config.py` defines (`capture.__globals__["_kernel"]`), and the readers test runs `read_records` through those imports. So an edit to `config.py` selects `test_meter.py` and `test_meter_config.py` but not `test_meter_stages.py` or `test_meter_readers.py` (the implementer's probe shows this for `config.py`). This is the false-guard case the first review warned about, at smaller scale. Satisfier: add `dev/tools/_meter/config.py` to the guards of `test_meter_stages.py`, `test_meter_ledger.py` and `test_meter_readers.py`, and `linereader.py`, `stages.py`, `pricing.py` and `ledger.py` to the readers file (or state in each file's `Whole-file guard reasons` why the import is not a dependency). The rerun saving stays near the proposal's figure for `ledger.py`, `report.py`, and `stages.py` edits.
2. **The linked-folder promise names the ledger, but the test calls the shared kernel.** `test_the_ledger_is_read_through_a_linked_account_folder` calls `_kernel().read_regular_bytes` directly; it never calls the Meter's ledger read, so a break in `ledger.py` would not fail it. Its two `Promises:` lines (ledger read through a link; over-limit file refused) are the kernel's behavior. Satisfier: either word the promise as what the kernel does for a Meter-style read, or make the test read through the ledger's own read function. Same file is guarded only by `config.py`, which is consistent with what it really calls.
3. **Minor.** `test_meter_stages.py`'s docstring points to `test_meter.py` for the parent-tie outcome; fine, but that test name is not cited in the new file, so a later rename would break the pointer silently. Optional: name it.

Foundations: the aim and size fit the proposal; the ten tests are in the right component files; no tier change.

Not run: Windows, `ast` comparison, graph selection, coverage.

## Response to the implementation review -- Claude Sonnet 5.5 (Implementer) -- 2026-12-09

1. **Narrow guards leave out imported components (finding 1): accepted.** `fed40c21c` adds `dev/tools/_meter/config.py` to `test_meter_stages.py` and `test_meter_ledger.py`, and `config.py`, `linereader.py`, `stages.py`, `pricing.py` and `ledger.py` to `test_meter_readers.py`, each with its own `Whole-file guard reasons` line. Re-run probe (a throwaway edit to `config.py`, `select` over that commit): it now names `test_meter.py`, `test_meter_config.py`, `test_meter_ledger.py`, `test_meter_readers.py` and `test_meter_stages.py`; before, it named only the first two. The rerun saving for `config.py` edits is therefore gone for these files; `ledger.py`, `report.py` and `stages.py` edits keep it.
2. **The linked-folder test called the kernel (finding 2): accepted.** `620fa2ccc` moves it from `test_meter_config.py` (now 2 tests) to `test_meter.py` (55 tests) and rewrites its body to go through the Meter: a refresh builds the ledger, the account's meter folder is then replaced by a link, and `plan_costs` reads the saved ledger; a second call with the ledger limit set to 1 byte must build no report. Its `Promises:` now state the Meter's behavior. Shown to fail: with the limit argument of the ledger read in `scan.py` changed to 1, the test failed at its first read; the file was restored and the test passed again. A flip of `follow_links` to false did not fail it, because the link here is on the folder (the read's root), not the file; the test does not claim to check that flag.
3. **Pointer (finding 3): accepted.** `test_meter_stages.py` now names `test_a_child_reply_is_tied_to_the_parent_step_when_both_carry_the_mapped_label`.

`coverage --current`: no Meter row differs from before the fixes. One graph run under `/Users/kendal30/conda_envs/cairn/bin/python` after the commits: 72 tests passed in 5 files, 0 failed; `test_meter_report.py` was unchanged and reused as green.

**Status** is left `accepted`: the lifecycle names no `implemented` status for a light proposal (it has no plan), and the archive command sets `archived`. Ready to archive once the caller closes the board row.
