# Plan: The selector trusts a test's Guards list over its imports

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-selector-trusts-narrow-guards.md)
**Status**: ready-to-implement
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
