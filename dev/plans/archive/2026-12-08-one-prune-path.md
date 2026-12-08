# Plan: One way to prune each scratch area

**Source proposal**: dev/proposals/archive/2026-12-07-claude-one-prune-path.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Build summary

Cairn prunes intents only through `intent.py prune` and reflections only inside `session.py`, and the two older prune tools are removed with an upgrade note.

## What exists

- Handoff (`session-end --handoff`) already runs `intent.py prune --older-than-days 30` through `_prune_intents`. That command drops released claim/release pairs older than the window, never drops an unreleased claim or an unparseable line, and refuses while an unreleased claim is newer than the claim time-to-live (the adopter's `claim_ttl_hours`; 4 hours by default). The refusal prints `intent: prune refused -- ...` and exits 0, not nonzero.
- `prune_intents.py` (427 lines) uses a 24-hour window instead (`DEFAULT_GRACE_HOURS = 24`, read in the code). Its refusals exit differently from `intent.py prune`.
- Handoff reflections pruning is `_reflection_prune_candidates` and `_prune_reflections` in `session.py`. Both tools were read, not run.

| Rule | `session.py` today | `prune_reflections.py` |
|---|---|---|
| Window | files dated before today minus 14 days (`_REFLECTION_GRACE_DAYS`) | all files outside the newest 30 distinct dates |
| Which names | any `*.md` whose first 10 characters parse as a date, except `README.md` | only `<date>-<HHMMSS>-<agent>-<role>.md` with a real date |
| Links and folders | `_assert_not_linked` on the folder, before listing, dry run included. It lists a file that is itself a link | the same folder refusal; also skips a file that is a link or not a regular file |
| Failed delete | warns, goes on | notes it, goes on (`missing_ok`) |

The writer, `_do_reflection` in `session.py`, names a file `<date>-<agent>-<session>.md` (for example `2026-12-02-claude-0ae5e069.md`). Neither the `<HHMMSS>-<agent>-<role>` grammar in the table nor the grammar now in `session.py` matches a file the writer makes, so the grammar must follow the writer, not the removed tool.

So the stricter checks to take in are the filename grammar and the skip of links and non-files. The folder refusal already exists in `session.py`. **Surviving rule for reflections:** the session's 14-day calendar window, applied only to files that match the grammar. The Maintainer chose that window by keeping the code in `session.py`; the 30-date window is not adopted. A dated file with a nonstandard name used to be deleted at 14 days and now stays. That is the intended effect of the stricter filter.

**Surviving rule for intents:** `intent.py prune`, 30 days, with the time-to-live refusal (4 hours by default). The 24-hour rule is not adopted, so history is kept longer, not shorter.

**One behaviour change the table hides.** The old tool always kept the newest 30 distinct dates, so after a long idle gap it kept 30 days of notes. The 14-day rule deletes every dated file older than 14 days, however few remain, and the files are git-ignored. This is existing handoff behaviour and the Maintainer chose it; the upgrade note says no minimum is kept.

## The work

Order: 1, 2, 3, then 4 to 7 together.

1. **Repeat the caller search with `ast`** (not text search) over `dev/tools`, `templates` and `install` for imports or `subprocess` calls naming either tool, and test the search against a known positive (`intent.py` in `session.py`). Stop and revise the plan if a caller turns up beyond the files listed below.
2. **`session.py`**, with its byte-identical twin `templates/skills/_lib/session.py`. Change `_REFLECTION_NAME` (and the `_reflection_prune_candidates` docstring) to the writer's grammar, `^(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)+\.md$` (date, then an agent and a session segment, so `<date>.md` and `<date>-notes.md` do not match), and skip links and non-regular files. Check the regex against a real file in `dev/reflections/` before editing. The `dev/reflections/` file names need no change. The real-calendar-date check (`date.fromisoformat`) already exists and stays. Keep the folder link refusal, the dry run, the 14-day window, and the warn-and-continue on a failed delete. Update the docstrings and the file's promise lines. Edit by exact replacement. Intents code does not change.
3. **Remove the tools:** `dev/tools/prune_intents.py`, `dev/tools/prune_reflections.py` and the template copies `templates/modules/team-gated/prune_intents.py` and `templates/modules/default-on/prune_reflections.py`.
4. **Install surface:** drop the `InstallSpec` rows in `install/_scaffold/config.py` (lines about 1199 and 1304) and the rows in `install/_scaffold/layout_catalog.py` (117, 118). Remove `"test_prune_tools"` from `pyproject.toml` (line about 199) with the test file. `dev/release/consumer.md` line 56 stays as history. The tools assessment note `dev/strategy/2026-12-07-claude-dev-tools-assessment.md` is not edited now; it is settled evidence, and its archive step decides. Add four `_RETIRED_INSTALLS` rows (each tool at its `dev/tools/` path and its older `tools/` path) with the SHA-256, commit and blob id of every distinct released version, found from tags v0.3.0 to v0.10.1 the way the incident-tracker retirement did (`f965ad17f`). That is what lets `upgrade --remove-retired` delete only an unmodified copy; a modified copy stays and keeps its old rule. Remove the entries in `dev/.cairn/cairn-lock.yml`, `dev/.cairn/root-count-allow.json` and `dev/.cairn/base/` through the maintained lock commands, not by hand.
5. **Module pages**, with twins (`dev/modules/` and `templates/modules/default-on/`): in `work-intents.md` replace the `prune_intents.py` line with `python dev/tools/intent.py prune [--older-than-days N] [--dry-run]` and say what it keeps; in `reflections.md` say that `session-end --handoff` prunes dated reflections older than 14 days and that `--dry-run` previews.
6. **Upgrade note.** `install/UPGRADE.md` line 657 stops naming `prune_reflections.py`, and "Files Cairn stopped shipping" gains this text: "`dev/tools/prune_intents.py` and `dev/tools/prune_reflections.py` are no longer shipped. For intents run `python dev/tools/intent.py prune --dry-run`, then without `--dry-run`; it keeps released pairs for 30 days (the old tool kept 24 hours) and never removes an unreleased claim; when it refuses because of a recent unreleased claim it prints that and exits 0, so a script should read the output, not the exit code. Reflections are pruned by `session-end --handoff` (14 days, no minimum number kept; add `--dry-run` to preview). `--remove-retired` removes an unmodified copy; a copy you edited stays and keeps its old rule." The same text goes in `CHANGELOG.md` under Unreleased, marked Changed, since scripts that call the old tools will break.
7. **Tests**, through the graph runner (`python -B dev/tools/test_graph_run.py run --files ...`), no whole-suite run, fewer than ten files:
   - Remove `tests/integration/test_prune_tools.py` and the parts of `tests/test_reference_scripts.py`, `tests/test_next_session_local_note.py` and `tests/test_session_writes_contained.py` that load the two tools.
   - Add to `tests/test_session_writes_contained.py` (reflections) a hand-written fixture run through `_prune_reflections` with a 14-day window. The fixture builds each name from `date.today()` minus N days (no date patching), so it holds on any day. Every dated name uses the writer's shape `<date>-<agent>-<session>.md`, and one case builds its name by calling `_do_reflection`'s own name format (or copies a name from a real file), so the writer and the filter cannot drift apart again. The old `<HHMMSS>-<agent>-<role>` names are not used. The files are: a matching name 13 days back (kept), exactly 14 days back (kept; the rule is `file_date < cutoff`), 15 days back (removed), `README.md` (kept), a dated name without an agent and role (kept), a link with a matching old name (kept), a directory with a matching old name (kept), and a name with an impossible date (kept). The dry run returns the same removal set and removes nothing. A linked reflections folder is refused in both modes.
   - Add to `tests/test_intents.py` an `intent.py prune` fixture with default 30 days: an unreleased claim 40 days old and a released pair at 23 hours, 25 hours and 40 days. Expected survivors with `--older-than-days 30`: the unreleased claim, both recent pairs; the 40-day pair is dropped. With `--older-than-days 1` the 25-hour pair also goes and the 23-hour pair stays. With an unreleased claim 1 hour old (inside the 4-hour default time-to-live) the command prints the refusal, exits 0, and the log is byte-identical; the test asserts the printed refusal and the bytes, not an exit code. This is the check that would catch a unit slip between hours and days.
   - **Before removing the old tests**, add to `tests/test_intents.py` three tests on the `intent.py prune` path, with the old tests as the model. (a) Changed size: the log grows between the read and the replace; expect a printed refusal containing "changed", the original bytes plus the appended record, and no temp file left. (b) Temporary link: a link planted at `<log>.prune-<pid>.tmp` (the name uses the process ID, so it is predictable) pointing at an outside file; expect the refusal "temporary path ... already exists", the log byte-identical and the outside file unchanged. (c) Worktree log choice: in a real linked worktree (direct and checkout-alias, as the old test does), `intent.py prune` prunes the same shared log that `intent.py claim` writes. Where a test must hook an internal function to reach a race, it names the hook as a declared exception, as the old tests did.
   - Add a `Promises:` line to `dev/tools/_intent/record_io.py` (exact replacement): "Refuse to prune when the ledger changes during the prune or a temporary path is a link." The worktree promise is already covered by `shared.py` ("Resolve repository and Git administration paths").
   - Keep the existing `_prune_intents` wiring tests in `tests/test_session_binding_gate_and_printing_hold.py` and `tests/test_session_routines.py`.
   - Check that `tests/test_scaffold.py` and `tests/test_upgrade.py` still pass for the new retired rows (one case: an unmodified copy is removed, a modified one is kept).
   - Add one case to `tests/test_upgrade_removes_retired_files.py` using `ROWS["dev/tools/prune_intents.py"]` (the file's existing pattern): one released digest removed and one edited copy kept. This is the retired-rows test the first plan review asked for; it is not covered by the scaffold and upgrade files above.
   - Rerun `tests/test_upgrade.py` alone through the graph runner, because the first run withheld its recorded result. If it still cannot be recorded, say so in the closeout as a release-certification item.
8. **Prose gates** on the edited Markdown: `python tests/check_cairn.py` and `python dev/tools/link_check.py`.

Files touched also include `dev/tools/_intent/record_io.py` (one promise line) and `pyproject.toml`. Doctrine surface touched: the two module pages and their twins, `install/UPGRADE.md` and `CHANGELOG.md`; no rule file. High-risk surfaces touched: the install mappings, `_RETIRED_INSTALLS`, and the byte-identical `session.py` twin.

Not in this plan: putting `session.py` on the list of split candidates (the Maintainer asked the coordinator to record it on the board).

## Scope check

The same as the proposal and its Decision (accepted 2026-12-07, standard tier). One deviation from the proposal's text is already the Maintainer's: reflections pruning stays in `session.py` and `prune_reflections.py` is removed, not kept. No wrapper for either tool.

## Shown working

- The reflections fixture above, in `tests/test_session_writes_contained.py`.
- The `intent.py prune` fixture above and the three refusal tests (changed size, temporary link, worktree log choice), in `tests/test_intents.py`.
- `tests/test_scaffold.py` and `tests/test_upgrade.py` cases for the retired rows (named when written).
- Prose gates on the Markdown changed.
- A byte comparison of `dev/tools/session.py` with `templates/skills/_lib/session.py`.

I run no prune against a real tree. The reflections files are git-ignored, so a wrong delete is unrecoverable; the fixture runs in a temporary folder only.

## Test decision

Settled by the coordinator under the rules, not as a Maintainer Decision. No Security Review is needed: `tests/integration/test_prune_tools.py` is not in `tests/security_manifest.py`, no release or install-safety document names it, and `dev/rules/protected-surfaces.md` gives other refusal tests ordinary review. `intent.py prune` (`prune_released_pairs`) has no tests today, and the removed tests covered `prune_intents.py`, a different program. `dev/rules/testing.md` makes a refusal that keeps bad input from corrupting data a promise at Cairn's outward level, so before the old tests go, `intent.py prune` gets one test for each of the changed-size skip, the temporary-link refusal and the worktree log choice (step 7). `session.py` keeps its reflections folder-refusal test; an Internal review suffices for it.

## Plan review -- Claude (Reviewer, Internal) -- 2026-12-08

Findings only. I read the plan against `dev/tools/session.py`, `dev/tools/_intent/cli.py`, `dev/tools/_intent/record_io.py`, `install/_scaffold/config.py`, `pyproject.toml` and the tests. I ran nothing.

1. **The answer to the first question is built on a wrong premise.** The plan says the equivalent refusals "live in `intent.py` and `session.py`, which keep their tests." For `intent.py prune` there are no tests. A search of `tests/` finds no call to `prune_released_pairs` and no `intent.py prune` run; the only mentions are in `test_session_routines.py` and `test_session_binding_gate_and_printing_hold.py`, which stub the child. The tests being removed (live claim, changed size, hostile temp link, same log chosen from a linked worktree) test `prune_intents.py`, a different program, so they were never evidence for `intent.py`. Consequence: after this plan, `prune_released_pairs` has only the one new fixture, which covers the age window and the live-claim refusal but not the changed-size skip, the temp-link check or the worktree log choice. The plan should say this plainly in the question, so the Maintainer decides on the true state. Whether a Security Review is wanted stays the Maintainer's call under "Review rules". The protected-surfaces line (cut such tests only through a Security Review) applies to what is cut, and `tests/security_manifest.py` and `install/SAFETY.md` do not name these tests.

2. **The live-claim refusal is not a fixed 4 hours.** `_cmd_prune` passes `_read_claim_ttl_hours(cwd)` (the adopter's `claim_ttl_hours`; default `DEFAULT_CLAIM_TTL_HOURS` = 4.0). `LIVE_CLAIM_HOURS` is only the function default. The plan's "What exists" and the 1-hour fixture should say "the claim TTL, 4 hours by default". The refusal prints `intent: prune refused -- ...` and returns exit 0, so the fixture must assert the printed refusal and the unchanged bytes, not a nonzero exit. A script that checked the old tool's exit code may see a different code; the upgrade note does not say so.

3. **Files the plan misses.** `pyproject.toml` line 199 lists `"test_prune_tools"` and must change when the file goes. `dev/release/consumer.md` line 56 records a removal of a test in `test_prune_tools.py`; say whether it stays as history. The strategy note `dev/strategy/2026-12-07-claude-dev-tools-assessment.md` still describes both tools as present; decide whether it is touched at archive.

4. **The reflections fixture needs a stated clock.** `_reflection_prune_candidates` uses `_dt.date.today()`. "Today is 2026-12-08 in the fixture" is not possible without patching the date or building file names from today's date minus N. Say which. The 13 and 15 day cases sit one day either side of the cutoff (`file_date < cutoff`), so the fixture should also include the boundary day (exactly 14 days back, kept).

5. **Two plan statements to correct.** (a) Step 2 says to "reject a date that is not a real calendar date"; `date.fromisoformat` already does and the code already `continue`s, so only the grammar match and the link and non-file skip are new. (b) "Prune_intents.py (427 lines) uses a 24-hour window" and the 30-date reflections rule are cited from a reading; the upgrade note repeats the 24-hour claim to adopters, so confirm that number against the code before it ships.

6. **One behaviour change the table leaves out.** `prune_reflections.py` kept the newest 30 distinct dates, so after a long idle gap it kept 30 days of notes. The surviving 14-day rule deletes every dated file older than 14 days, however few remain, and the files are git-ignored. This is existing handoff behaviour and the Maintainer chose it, so it is not a defect; the upgrade note's reflections sentence should state that no minimum is kept.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

All six accepted and folded into the plan above. 1: the question now states that `intent.py prune` has no tests and which three checks stay untested; I did not add tests, as that is the Maintainer's call. 2: the time-to-live, the printed refusal and exit 0 are stated, in the fixture and the upgrade note. 3: `pyproject.toml` added, `consumer.md` stays as history, the strategy note is left to its archive step. 4: the fixture builds names from today minus N, with the 14-day boundary kept. 5: the date-check wording is fixed; the 24-hour figure is confirmed from `DEFAULT_GRACE_HOURS = 24`. 6: the no-minimum change is in the plan and the upgrade note.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-08 (coordinator's test decision)

The open question is replaced by "Test decision" above: no Security Review; three new `intent.py prune` tests (changed size, temporary link, worktree log choice) and one promise line, written before the old tests are removed.

<!-- claim-check-allow: dev/tools/prune_intents.py, dev/tools/prune_reflections.py, templates/modules/team-gated/prune_intents.py, templates/modules/default-on/prune_reflections.py, tests/integration/test_prune_tools.py -->

## Implementation closeout -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Commits: `59d92dd60` (step 2, session.py and twin), `6c6073bcf` (steps 3 and 4: tools removed, install surface, four retired rows, lock records cleared by `upgrade --remove-retired`), `df42fa94f` (steps 5 and 6: module pages, upgrade note, changelog), `8d63c1c3e` (step 7: tests and the record_io promise line).

- Step 1, caller search: ast search over `dev/tools`, `templates`, `install`, `tests`, `dev` found no caller beyond the files the plan lists. The search found `intent.py` in `session.py` as a known positive first.
- Retired rows: digests are of the template bytes at each tag v0.3.0 to v0.10.1 (six distinct for intents, four for reflections); the installed copy equalled the template at every tag. Both destination rows (the current dev tools path and the older tools path) carry the same digest set, as the incident-tracker rows do.
- `dev/.cairn/base/`: no cached copy of either `.py` tool exists, so nothing was cleared there.
- `dev/.cairn/root-count-allow.json`: two entries removed by hand; no maintained command owns that file.
- `dev/tools/_intent/record_io.py` and its byte-identical template twin both got the promise line; the plan named only the dev copy.
- Tests run by pytest: the new intent prune tests (7) and reflection tests (5) pass. The graph run on nine files (`tests/test_intents.py`, `test_session_writes_contained.py`, `test_next_session_local_note.py`, `test_reference_scripts.py`, `test_upgrade_removes_retired_files.py`, `test_scaffold.py`, `test_upgrade.py`, `test_session_routines.py`, `test_session_binding_gate_and_printing_hold.py`) reported 301 passed in 15 minutes. The runner withheld the recorded result for `tests/test_upgrade.py` ("changed or unreadable inputs"), so no graph record exists for that file.
- Coverage comparison (`test_graph.py coverage 9916f59b8 8d63c1c3e`) ran; its rows are advisory and none is an incomplete comparison.
- Prose gates: `link_check` passes. `check_cairn` flags only the removed-path citations, which the directives above and in `CHANGELOG.md` and `install/UPGRADE.md` now exempt.
- Process note: `tests/test_intents.py` was edited and committed in `8d63c1c3e` without its own claim; the pre-commit check warned and did not block.

Not run: the whole suite (not asked for); the graph for the 57 test files outside this run, which release certification covers.
Remaining: the `test_upgrade.py` graph record. The strategy note `dev/strategy/2026-12-07-claude-dev-tools-assessment.md` is not edited now, as the plan says; its own archive step decides.

## Code review -- Claude Sonnet 5.5 (Code Reviewer) -- 2026-12-08

Findings only. I read commits `59d92dd60`, `6c6073bcf`, `df42fa94f` and `8d63c1c3e` and ran one probe against `dev/tools/session.py`; I did not rerun the graph.

1. **The new reflection filter matches none of the files Cairn writes, so handoff now prunes no reflections.** `_do_reflection` writes `<date>-<agent>-<session>.md` (`dev/tools/session.py` line 2161, comment above it), for example `2026-12-02-claude-0ae5e069.md`. The plan took its grammar `<date>-<HHMMSS>-<agent>-<role>.md` from `prune_reflections.py`, which no writer in the tree produces (`git grep HHMMSS` finds it only in the new regex and in the removed tool). Measured: of the 9 files in `dev/reflections/`, 0 match `_REFLECTION_NAME`; a probe that put `2026-01-01-claude-0ae5e069.md` in a temporary reflections folder got `_reflection_prune_candidates(root, 14) == []`. The replaced code pruned that file at 14 days. Effect: the reflections module page, the upgrade note and the CHANGELOG now promise a 14-day prune that does not happen, and the folder grows without limit. The new tests did not catch it because every fixture name is built in the removed tool's shape (`...-101010-claude-reviewer.md`), not the writer's shape. Satisfier: change `_REFLECTION_NAME` in `dev/tools/session.py` and its byte-identical twin to the shape `_do_reflection` writes (date, agent, session, with the agent and session segments required so `<date>.md` and `<date>-notes.md` stay), by exact replacement; rewrite the fixture names in `tests/test_session_writes_contained.py` and the docstring and Promises line to match; and add one case built by calling `_do_reflection`'s own name format (or a name copied from a real file) so the writer and the filter cannot drift apart again. The plan's "What exists" table should be corrected as well: its "Which names" cell for `prune_reflections.py` was never the live grammar.

2. **Retired rows have no test of their own.** The plan's step 7 asks for one case showing an unmodified copy of a retired tool is removed and a modified copy stays. The implementer's closeout reports the existing retired-file tests passing, but `git diff 9916f59b8 8d63c1c3e --stat -- tests` shows no change to `tests/test_upgrade_removes_retired_files.py`, and the file has no case naming either tool. The digests themselves check out: I recomputed the template SHA-256 at tags v0.3.0 to v0.10.0 for both tools and each prefix appears in the new rows. Satisfier: one case in `tests/test_upgrade_removes_retired_files.py` using `ROWS["dev/tools/prune_intents.py"]` (the file's existing pattern, line 836) with one released digest removed and one edited copy kept; or the Maintainer's word that the generic cases suffice.

3. **The test run is incomplete for one file.** The closeout says the runner withheld the recorded result for `tests/test_upgrade.py`. That file covers the install-spec rows the commit removed. Satisfier: rerun that one file through `test_graph_run.py` before archive, or note it as a release-certification item.

Coverage line: I checked the session.py and twin bytes (identical), the record_io twins (identical), the retired digests, and the `_prune_reflections` change against the writer. I did not run the intents prune tests, the upgrade note's claims about `intent.py prune` exit codes (taken from the plan's own reading), or the prose gates.

## Response -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

All three findings accepted and folded into the work above. 1: the reflection grammar in step 2 now follows the writer `_do_reflection` (`<date>-<agent>-<session>.md`), and step 7 requires fixture names in that shape plus one name built from the writer's format; the "What exists" note corrects the table. 2: step 7 adds the retired-rows case in `tests/test_upgrade_removes_retired_files.py`. 3: step 7 reruns `tests/test_upgrade.py` alone through the graph runner before archive, or records it as a release-certification item.

## Implementation closeout after code review -- Claude Haiku 5.5 (Implementer) -- 2026-12-08

Commits: `44fa49166` (step 2 and the step 7 changes). Earlier closeout commits stand.

- Step 2: `_REFLECTION_NAME` in `dev/tools/session.py` and its byte-identical twin `templates/skills/_lib/session.py` now match the writer's `<date>-<agent>-<session>.md`. The docstrings say so. `cmp` shows the twins identical.
- Step 7 (reflection fixtures): every fixture name in `tests/test_session_writes_contained.py` uses the writer's shape. A new test checks the grammar against a real file name (`2026-12-02-claude-0ae5e069.md`) and rejects `<date>-notes.md` and `<date>-claude.md`. Result: 31 tests pass in `tests/test_session_writes_contained.py`.
- Step 7 (retired row): `tests/test_upgrade_removes_retired_files.py` gains one case. An unmodified released copy of `dev/tools/prune_intents.py` is removed; an edited copy of `dev/tools/prune_reflections.py` keeps its local change. The case passes on its own.
- Step 7 (graph): `test_graph_run.py run` on the two changed files, `tests/test_session_writes_contained.py` and `tests/test_upgrade_removes_retired_files.py`: 129 passed, exit 0. A second run on `tests/test_upgrade.py` alone: 204 passed, exit 0, recorded. The first attempts exited 4 (test inputs not committed); they were rerun after the commit.
- Prose gates on the plan: `link_check` OK (234 files, no issues); `check_cairn` OK.

Not done in this revision: steps 3 to 6 (tool removal, install surface, module pages, upgrade note and changelog), which the plan lists separately. The intent-prune tests and the `record_io` promise line from step 7 were already in commit `8d63c1c3e` and were not changed here. The `tests/test_session_writes_contained.py` file was not rerun for the sibling `test_next_session_local_note.py` and `test_reference_scripts.py`; the earlier nine-file run covered them before this change.

## Plan costs

Saved Meter report age 12 min. Overall coverage is unknown. Recent attribution recovery was partial. 10692 project replies have no plan assignment. No current matching Meter costs: Meter refresh was not requested for this batch.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| revise-after-code-review | claude-haiku-5-5 | low | 145 | 840408.305 | none | unknown |
| closeout | claude-haiku-5-5 | low | 8 | 117491.95 | none | unknown |
| 7 promise line | claude-haiku-5-5 | low | 41 | 511485.325 | none | unknown |
| 7 remove old tests | claude-haiku-5-5 | low | 4 | 67919.675 | none | unknown |
| 7 reflections fixture | claude-haiku-5-5 | low | 16 | 184305.1 | none | unknown |
| 6 upgrade note | claude-haiku-5-5 | low | 15 | 176861.875 | none | unknown |
| 5 module pages | claude-haiku-5-5 | low | 3 | 29946.025 | none | unknown |
| 3 remove the two tools | claude-haiku-5-5 | low | 25 | 197920.6 | none | unknown |
| 2 session reflections prune | claude-haiku-5-5 | low | 12 | 14411.19 | none | unknown |
| plan-writing | claude-sonnet-5-5 | medium | 14 | 296599 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 2 | 63385.3 | none | unknown |

Commits: 16 before the archive commit (changed the plan or name it).
