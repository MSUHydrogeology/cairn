# Plan: The selector trusts a test's Guards list over its imports

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-selector-trusts-narrow-guards.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md (the guard audit's fence on protected tests), dev/rules/conventions.md

## Build summary

When a module's promise block changes, `select` stops picking tests that only import the module and carry a written Guards list that does not name it.

## What exists

- `_declared_guards` (`dev/tools/test_graph.py:1980`) reaches `_opaque_guards` (`:1725`) for a module promise unit at `:1985`; `:1729` adds every test whose `rawModules` holds the module. Four other callers (`:1869`, `:1974`, `:2413`, `:2697`) stay as they are.
- `_test_guards` (`:1205`) parses a Guards list and records unparsed lines only when handed an `issues` set. `_summarize` passes one, and stores `guardIssues`, only when `declarations` is true (`:1414-1417`), which is the `coverage` and `lookup` verbs (`:3623`). Under `select` it is false, so unparsed lines are dropped and a missing list looks like a list of only bad lines.
- The byte-identical twin `templates/modules/default-on/test_graph.py`; `tests/test_test_graph_port.py` checks the pair and holds the `select_tests` tests, so the new test goes there.
- `select` already prints `unguarded:` and `fallback:` lines to stderr (`:3765-3768`); the new line sits beside them.

## The work

1. `dev/tools/test_graph.py` and its twin, edited together. First the widening: `_summarize` records `guardIssues` for every test, whatever the verb. The new key is read only by the variant below. Nothing else compares summaries: the only summary cache is the in-process one in `test_graph_coverage.py:302-309`, which already builds with `declarations=True`, so the index cache and every summary comparison are untouched. Then `_opaque_guards` gains a flag that `_declared_guards` sets only in its module branch. With the flag, a test is left out of the `rawModules` route when its Guards list is parsed, non-empty and has no unparsed line, and no entry names the module. An entry names the module if it is the file, a folder that holds the file, or a dotted name equal to or starting with the module's dotted name (so `install.scaffold.main` counts). Tests with no list, an unparsed line, or an entry that names the module keep the route. Tests naming the file still arrive through `fileGuards`.
2. `select` prints `trusted-list: <module> skipped <N> importers` to stderr, with the paths on the long form.
3. `tests/test_test_graph_port.py`: one graph test with a fixture module and tests with: no list, a list naming the module, a list naming something else, a folder entry holding the module, a dotted re-export entry, and a list with an unparsed line. A promise edit must pick all but the "something else" test. A body edit must select as before. The unparsed-line case is the one that proves the widening: without item 1's first step it is wrongly skipped and the test fails.
4. `dev/rules/testing.md`: one sentence, an import is a route only for a test with no Guards list (or one that names the module or has an unparsed line).
5. Promise-graph note (`dev/strategy/2026-11-30-claude-the-promise-graph.md`): a parenthesis on item 5 naming the exception. The Maintainer accepted it with the proposal.

Doctrine surface: `dev/rules/testing.md` and the note above (deliberation layer). No `docs/methodology/` change.

**Security-family step (first, before any probe).** Read the Guards and assertions of the seven security-family importers of `install/scaffold.py` (`test_default_security_stance`, `test_portable_security_sweeps`, `test_security_capability_install`, `test_security_leaf`, `test_security_stack`, `test_security_verification`, `test_skills_security`). The review read five; two are unread. If one asserts loader behavior, add `install/scaffold.py` to its Guards in the same commit, with a reason line. That changes the 28 and 43 counts the probes use, so the probes run after it.

## Scope check

The same as the proposal, accepted at standard (Maintainer, 2026-12-02: "Accept, standard (Recommended)"), with the four review conditions (`0f0b50ab`): the definition of "names the module", two probes that can fail, the 17-versus-35 figure called expected, and the note item 5 parenthesis in the Decision. No scope delta.

## Shown working

- The new graph test (item 3) and `tests/test_test_graph_port.py` (twin parity). These run by name, never the whole suite, and not until implementation.
- **Probe (a)**, scratch worktree, `select` only: remove the "authorized checkout path" line of the `install/scaffold.py` promise. Expected: 71 selections fall to 28 (the tests naming the file whole) plus the importers that keep the route (an unparsed line, or a folder or dotted entry naming the module), which the closeout lists by name. A result of 71, or fewer than 28, fails the probe.
- **Probe (b)**, a pair, on a scratch base that already has the Guards edit committed: give one security-family importer `install/scaffold.py` in its Guards and commit that. On top of that base make only the promise edit of (a). Without the entry the test is skipped; with the committed entry it stays picked. Both results are recorded. The Guards edit is never in the same diff as the promise edit, since an edited test is picked by its own change.
- **Regression check**: a body edit of `_verify_within_root` selects 28 files, as today.
- **Comparison**: `select` over the guard audit's 44-item set, to check the batch 2 files drop from 35 selections toward 17. This is an expectation, not a measurement. It is a run over ten files, so it needs the Maintainer's approval of host, file list and time first. No graph run.
- Not covered: other hub modules, and tests without a list across the repository (none among the 43).
- Prose gate for the rule and note edits: `python tests/check_cairn.py`.

## Plan review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

**Verdict: REVISE.** Two gaps and one wrong probe; each is a short edit. I read the plan at `49a87582`, the accepted proposal and its four conditions, and `dev/tools/test_graph.py`. No test, no graph, no worktree edit.

1. **`guardIssues` is not recorded for the tests this change reads.** `_summarize` sets `issues = set() if declarations else None` (`dev/tools/test_graph.py:1414`) and stores `guardIssues` only `if declarations` (`:1416`). `declarations` is true only for the `coverage` and `lookup` verbs (`:3623`), so under `select` it is false. With `issues` None, `_test_guards` (`:1205-1235`) drops unparsed lines without a trace, and a missing list and a list of only bad lines both come back as two empty sets. So "no unparsed line" cannot be tested as the plan writes it. The plan says the work "finds out" and "widens it if not"; I found out: it does not cover `select`. Make the widening an explicit step in item 1: record `guardIssues` for every test in `_summarize` (or a separate flag read only by the new variant), in both twins, and say whether the index cache or any summary comparison is touched by the new key. The graph test's unparsed-line case then fails if this is missed, which is good; name it as the case that proves the widening.

2. **Probe (b) cannot fail as written.** Adding `install/scaffold.py` to a test's Guards edits that test file, and the selector picks an edited test by its own key change (the guard-edit test at `tests/test_test_graph_port.py:1555` says as much). With the Guards edit and the promise edit both in the worktree, the test is picked whether or not the new rule works; it is also picked by the import route today. Fix: commit the Guards edit in the scratch base, then make only the promise edit on top, and run (b) as a pair: without the entry the test is skipped, with the entry (committed) it stays picked.

3. **Probe (a) states no expected count.** "Only importers that do not name it drop" passes at 71 selections (nothing dropped) only if read loosely, and the 28 naming tests arrive by `fileGuards` regardless of the new flag, so that half of the probe cannot fail. State the expectation that can fail: 71 falls to 28 plus the importers that keep the route (unparsed line, folder or dotted entry naming the module), and list those by name in the closeout; if the result is 71 or lower than 28, the probe fails.

Smaller: the plan is 703 words, under the 1,000 target, and cites only existing paths. The 17-versus-35 figure is labelled expected; keep it so. The security-family reading step is right and should finish before the probes, since a found loader assertion changes the 28 and 43 counts.

**Not checked:** other hub modules; tests without a list across the repository; any pass or fail.


## Response -- Claude (Developer, plan author) -- 2026-12-02

All three findings are folded in above. (1) Item 1 now starts with the explicit `guardIssues` widening for every test, in both twins. The index cache and summary comparisons are untouched: the only summary cache is the in-process one in `test_graph_coverage.py`, already built with declarations on. The unparsed-line graph case proves the widening. (2) Probe (b) is a pair on a base with the Guards edit already committed, with the promise edit alone on top. (3) Probe (a) states its failing expectation: 71 falling to 28 plus the named importers that keep the route; 71, or fewer than 28, fails. The security-family read now comes first. No blocking finding is open; status ready-to-implement.

## Code review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

**Verdict: ACCEPT.** I read commit `07cb9127` in a scratch worktree (removed after), ran `select` and two named tests by `-k` with the cairn env's python, and ran no graph. The two findings below are small and need no second pass.

**Probe (a): 12 instead of 28 is explained by the guard audit.** I counted tests whose Guards name `install/scaffold.py` whole, at four commits, by parsing each test with the selector's own `_summarize`: 37 before batch 2 (`839e4302^`), 28 after batch 2 (`839e4302`), 20 after batch 3 (`da602732`), 12 after batch 4 (`c129f326`, and still 12 at `07cb9127`). The plan's 28 is the batch 2 state. Batches 3 and 4 replaced the whole-file guard with narrower ones: for example `839e4302` changed `tests/test_hardening.py` from `install/scaffold.py` to `install._scaffold.security._assert_safe_write`, and the batch 4 diffs name `install/_scaffold/*.py` files. Probe (a) as run: I removed the "authorized checkout path" bullet of the `install/scaffold.py` promise and ran `select`. It picks 12 files, all of them tests that name the file whole, and prints `trusted-list: install/scaffold.py skipped 58 importers`. 12 + 58 = 70, against the plan's 71 before the change (I did not measure the 71 on the parent; the one-off may be a test counted in both lists). No selected test keeps its route through an unparsed line or a folder or dotted entry: none of the repository's tests has one for this module. The probe's fail conditions (71, or fewer than 28) were written for the batch 2 tree; on this tree the right check is "picked = tests naming the file whole, and picked plus skipped = importers", which holds. The closeout should say so and list the 12.

**Probe (b), run as the plan's pair.** On a scratch base I committed `install/scaffold.py` into the Guards of `tests/test_security_leaf.py`, then made only the promise edit. Without the entry: not selected (0 matches). With the committed entry: selected (1 match). Both results were as the plan expects, so the rule can fail in either direction. The commit message records neither probe, the regression check nor the comparison; the closeout must (Finding 1).

**Does anything the audit dropped need the import route back?** The tests that assert the loader's own behavior (`_verify_within_root`, `_load_engine`, the authorized-path rule) are `tests/test_scaffold_substrate.py` and `tests/test_engine_copy_fallback_contained.py`; both are among the 12. The one other test that calls a `_load_engine` is `tests/test_facade_loader_cleanup.py`, which loads the `intent.py` facades and not `install/scaffold.py`. So the skip loses no loader assertion I could find. This is a name search, not a proof for every behavior.

**`select --long`: keep it.** The plan item 2 says "with the paths on the long form" but never names a flag, so the flag is the plan's long form, not new scope. It is five lines, prints only to stderr, changes no selection, and the 58 names are what let a reader check a skip (I used it for the 58). Removing it would leave a count nobody could audit. Finding 2 is that the printing path has no assertion.

**`guardIssues` widening changes no stored key or cached comparison.** `grep guardIssues` over `dev` and `tests` finds three code sites: the write at `dev/tools/test_graph.py:1416`, the new read at `:1738`, and the old read `dev/tools/test_graph_coverage.py:115`, which already had the key (`coverage` and `lookup` build with `declarations=True`, `:302-309`). `_test_guards` returns the same two sets with or without an `issues` set (the `issues` branches only add to it), so `promises` and `fileGuards`, the values that feed result keys, are unchanged. A test with no Guards section gets `{''}` and so keeps its route, which is the plan's "no list" rule. The `_summarize` result is not serialized: the only cache I found is a comment-stripping cache keyed by file bytes (`:151`). Twins are byte-identical (`diff` empty).

**What the new graph test shows.** `test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else` and the existing `test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes` pass (2 passed, `-k`). The unparsed-line case picks `test_unparsed`, and the body-edit half confirms an empty `trusted` map. I did not run the other 43 tests the commit reports; I take that figure from the commit message, unverified.

**Findings**

1. **Closeout owes the measured results.** Satisfier: append the closeout with probe (a) (12 picked, 58 skipped, the 12 named), probe (b) (0 without the entry, 1 with it), the body-edit count, and the comparison run only if the Maintainer approves it. The commit message names none of them. Doc.
2. **`--long` output is untested.** The new test reads `verdict["trusted"]` but never calls `_print_selection`. A wrong path list on the long form would pass. Satisfier: one assertion in the same test that `_print_selection(verdict, out, err, config, long=True)` writes an indented line naming the fixture tests/test_other.py to `err`, or a note in the closeout that this was waived. Guard.

**Not checked:** other hub modules; the `docs/methodology/` surface (the plan says none changes); the 44-item comparison (needs Maintainer approval); the other 43 selector tests; any graph run.


## Closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-02

Implemented in `07cb9127`; code review ACCEPT at `9d2e7608`. Security-family read: none of the seven importers of `install/scaffold.py` asserts loader behavior, so no Guards edit. Measured, in scratch worktrees, `select` only, no graph:

- **Probe (a)**: with the "authorized checkout path" bullet removed, the old selector picked 70 and the new one 12, with `trusted-list: install/scaffold.py skipped 58 importers` (12 + 58 = 70). The 12 are the tests naming the file whole: `tests/contract/test_scientific_check_guidance_ships.py`, `tests/contract/test_stewardship_rules_ship.py`, `tests/contract/test_writing_rules_ship.py`, `tests/security/test_git_read_routes.py`, `tests/test_engine_copy_fallback_contained.py`, `tests/test_presets.py`, `tests/test_scaffold_substrate.py`, `tests/test_upgrade.py`, `tests/test_upgrade_lockfile_path_containment.py`, `tests/test_upgrade_refuses_hostile_project_data.py`, `tests/test_verify_ref.py`, `tests/unit/test_environment_canary.py`. No importer kept the route through an unparsed line, folder or dotted entry. The plan's 28 was the count after guard audit batch 2; the reviewer's counts of tests naming the file whole were 37 before batch 2, then 28, 20 and 12 after batches 2, 3 and 4, so the right check is picked = tests naming the file whole, and picked + skipped = importers, which holds.
- **Probe (b)**, pair on `tests/test_security_leaf.py`: not selected without the entry (0); selected with the entry committed in the base and only the promise edit on top (13 picked, 57 skipped).
- **Body edit** of `_verify_within_root`: 12 files, the same list as the selector before the change.
- Tests by -k: the new graph test passes (it now also checks the `select --long` output); 45 passed across the select, guard, template and new-test selection of `tests/test_test_graph_port.py`; `python tests/check_cairn.py` OK. Twins byte-identical.
- Not run: the 44-item comparison and any graph run (Maintainer approval at ship).


## 44-item comparison -- Claude Sonnet 5.5 (Implementer, measurement) -- 2026-12-02

Approved by the Maintainer on 2026-12-02 ("go ahead with the 44-item comparison"); the per-item table is in `dev/plans/2026-12-02-v091-test-guard-audit.md` under the same heading. Pinned to `7910f171c`; counts are test files selected by `select`, for the 44 items of that plan's Step 0.

- *Method.* Step 0's recorded set (40 pairs plus 4 hub edits) and overlay method, pinned to `7910f171c`: for each item a scratch worktree at the item's parent (`c^`) with the `tests/` and `dev/tools/test_*.py` of `7910f171c` overlaid and committed as the base, the item's non-test diff applied and committed as the head, then `select BASE HEAD`. All 44 applied and ran (rc 0). `select` only: no pytest, no graph. Run twice on the same base and head commits: once with the selector at `7910f171c`, once with `dev/tools/test_graph.py` taken from `07cb9127^` (the selector before the narrow-guard change). Worktrees removed afterwards; per-item output stays in the session scratchpad. The baseline column is Step 0's (taken at `60a5134c`, same method).
- *Totals (test files selected, 44 items).* Step 0 baseline 594 (median 7, max 73). Old selector on current tests 509 (median 6, max 69). Now 450 (median 6, max 37). Saving 144 of 594 (24%): 85 from the guard audit (baseline to old selector) and 59 from the selector change (old selector to now).
- *Where the selector saving is.* All 59 are one item: the `install/scaffold.py` hub edit, 69 to 10. The other 43 items are identical under both selectors. The guard audit's 85 is spread: largest drops `5960cb1d` 36 to 19, `fc30bead` 37 to 22, `52033b5d` 14 to 6, `7b6205e4` 41 to 34, `hub-install` 36 to 19, `hub-upgrade` 28 to 22, `4be80c08` 7 to 2, `hub-config` 16 to 13.
- *Caveats.* 14 items select one file more than the Step 0 baseline (for example `e76b522a` 36 to 37, `2285ae4a` 20 to 21, and a run of five-file pairs that went to six): the same one test appears in each. This is consistent with batch 4's recorded addition (`upgrade_removes_retired_files` selected through its new `config._RETIRED_INSTALLS` guard); I did not trace the 14 individually. The baseline was taken at `60a5134c` and the tests have changed since, so the guard-audit share also includes other test or tool changes between `60a5134c` and `7910f171c`; the old-selector column isolates the selector only. Pair `2285ae4a` has the Step 0 caveat (its baseline came from a different selector state). A count is a number of selected test files, not a measure of what is safe to skip.
- *Time.* About 47 minutes wall (2,836 s) for 44 items by two selectors run in parallel, with other sessions' `select` runs sharing the machine; roughly 1 minute per item per selector. Build of the 44 scratch commits about 5 minutes.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.

## Plan costs

Saved Meter report age 401 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 9 before the archive commit (changed the plan or name it).
