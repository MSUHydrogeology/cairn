# Make the promise graph select as designed

**Author**: Claude Opus 5.5
**Status**: awaiting-review
**Tier**: standard (proposed)
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Change which tests a change selects:
- A code change selects only the tests whose guards name the changed function or file, with no language analysis.
- A promise change also selects the tests one call deep.
- An edit to a private helper selects nothing; whoever makes it checks it with temporary tests that are not kept.
- A saved pass stays current on the same terms.

Measure the effect with the step 13 round of one-file edits, before and after.

Proposed paths: `dev/tools/_test_graph/core/select.py` and the readers it calls, with their shipped copies under `templates/modules/default-on/_test_graph/`; `templates/core/dev/rules/testing.md` and its installed copy; `dev/modules/test-graph.md` and its shipped copy; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12, describing the intended model: "the guards are to point to individual files, regardless of language, that when they are changed a test should be re-run. If promises do not change, then the language-specific selection doesn't run. Tests are only selected by guards. And guards can only be used for direct calls/use of a file. If promises do change, then we can do a selection up to 1 call deep." On function guards: "Yes, for function level guards. That is absolutely the preference." On a private helper edit: "that's what temporary development tests are for." And: "we aren't testing private functions." On measuring: "The change to the selector should also include another round of testing like we did earlier, and compare the numbers of tests selected per random file edit."

What the graph does at `ddf5aae90`:
- **Guards fire on code.** A function guard fingerprints that function's code without docstrings. Each function's `Promises:` block is tracked as its own unit (`name#promises`, `PROMISE_SUFFIX` in `core/facts.py`). A promise edit selects the tests that guard that function, the same tests a code edit selects (`select.py` near line 2005).
- **The promise link is off.** Commit `07cb91271` (2026-12-02) made the selector skip the promise link for any test whose `Guards:` list does not name the changed module. All 167 test files have such a list, so a promise change in a dependency reruns nothing through promises. To keep the dependency, agents guard it directly, which is why an edit to `templates/skills/_lib/git_read.py` selects 26 test files when two test it directly.
- **The module page describes another design.** `dev/modules/test-graph.md` lines 11–16 say guards name promise owners and that "an implementation edit that leaves the promise intact keeps saved results current". The code does not do that.

## Proposal

1. **A code change, no promise change.** Select the tests whose `Guards:` list names a changed function, or names the changed file for a file guard. Language readers find which functions changed. No import or call analysis runs for selection.
2. **A private helper.** An edit only to a function no guard names selects nothing. The testing rule says to check such an edit with temporary tests, and that temporary tests stay out of the repository.
3. **A promise change.** When a `Promises:` block changes or is removed, select the tests that guard that function. Also select the tests that guard any function which directly calls or uses it: one call deep, no further. A block added where none existed selects only the tests that guard that function, since nothing could rely on a promise that did not exist. This needs the readers to record which source functions call which. The plan confirms what the readers record today and adds the rest.
4. **Saved results.** A saved pass stays current while the code its guards name, and the promises one call deep from that code, are unchanged. The result key follows the same rule as selection, so "all green" means exactly that.
5. **Remove the old switch.** The "trusted list" rule from `07cb91271` goes, along with the import-based fallback for tests without guards.
6. **Words.** The testing rule's guard section and the module page describe this model in the same terms as the selector's promises. The sentence "An import of a module reruns a test when its module promise changes only if the test has no `Guards:` list…" is removed.

## Measurement round

Repeat the step 13 selector comparison ([plan](../plans/archive/2026-12-11-test-selection-audit.md), step 2) at the commit before this change and at the commit that completes it. Use the same covered files and the same edit rules. Each edit is a throwaway one-file commit made with Git plumbing, and `test_graph.py select` names the selected tests. No test starts.

- **Edit A:** a statement in the first public function.
- **Edit B:** a statement in the last top-level function, Python only.
- **Edit P (new):** one added sentence in the first `Promises:` block of each file that has one. This measures the one-call-deep selection.

For each edit kind, before and after, report:
- the median and mean of test files selected per edit;
- the count of edits selecting three or fewer, and more than ten;
- the 15 largest selections, each with the guards behind it.

Put the step 13 figures at S and F beside them. A short table of each edit kind's distribution goes in the archived plan.

## Rationale

This is the promise graph's original purpose. A test of a function reruns when that function changes. A test that relies on a function's promises reruns when those promises change. A test does not rerun for code it only reaches through others, because that code's own tests check it keeps its promises. Selection stays narrow for everyday edits and widens exactly when a contract changes. The measurement round shows whether that happened, in the same terms as step 13.

## Alternatives considered

- **By file, one call deep.** This reruns tests of any file that imports the changed one. It is simpler, but wider than the Maintainer's "1 call deep". The plan may use it where call analysis cannot resolve a call, and must list where.
- **Rerun at release whatever the changed files' direct tests cover.** The Maintainer asked what this would prevent. The answer is a narrow case a temporary test should catch, so it is not proposed.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards" and its shipped source; `dev/modules/test-graph.md` and its shipped copy. No `AGENTS.md` change.

## Evidence / verification plan

- The measurement round above.
- Scratch checks, nothing kept:
  - a code-only edit to a `git_read.py` function selects only the tests whose guards name it;
  - a private helper edit selects none;
  - a promise edit in `git_read.py` also selects the tests that guard functions in `session.py` that call it.
- The selector's existing test file: cases tied to the removed switch change to match. The protection proposal adds the cases that hold the model in place; this proposal adds none.

## Signals the change is wrong

- A promise edit selects nothing, or selects tests two or more calls away.
- A code edit selects a test whose guards do not name the changed function or file.
- Edit A's median does not fall. If so, the guards themselves are still too wide, and the direct-use guard proposal is the next lever.
