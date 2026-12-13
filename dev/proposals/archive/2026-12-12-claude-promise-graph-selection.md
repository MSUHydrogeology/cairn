# Make the promise graph select as designed

**Author**: Claude Opus 5.5
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Most of the intended selection model already runs; this proposal finishes it.

Already true today:
- A code edit selects only through guards.
- A private helper edit changes no guard, so it selects nothing; whoever makes it checks it with temporary tests that are not kept.
- A function's promise change selects the tests that guard it and the tests of its direct callers.

What this proposal changes:
- Remove the import link and the trusted-list rule.
- Count a caller that loads a file by a fixed literal path as a caller, so the one-call-deep rule reaches it.
- Allow a top-of-file `Promises:` block only in a file with no functions or classes; elsewhere promises live on functions.
- Report a test with no `Guards:` list as unlinked and never reuse its saved pass.

The wide selection from `git_read.py` comes from its 32 whole-file guards, which the direct-use guards proposal handles. This proposal lands first, so tests that reach code indirectly keep a route to rerun until that pass gives them guards.

Measure the effect with the step 13 round of one-file edits, before and after. Edits A and B should keep their medians; only Edit P can move.

Proposed paths: `dev/tools/_test_graph/core/select.py` and the readers it calls, with their shipped copies under `templates/modules/default-on/_test_graph/`; `templates/core/dev/rules/testing.md` and its installed copy; `dev/modules/test-graph.md` and its shipped copy; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12, describing the intended model: "the guards are to point to individual files, regardless of language, that when they are changed a test should be re-run. If promises do not change, then the language-specific selection doesn't run. Tests are only selected by guards. And guards can only be used for direct calls/use of a file. If promises do change, then we can do a selection up to 1 call deep." On function guards: "Yes, for function level guards. That is absolutely the preference." On a private helper edit: "that's what temporary development tests are for." And: "we aren't testing private functions." On measuring: "The change to the selector should also include another round of testing like we did earlier, and compare the numbers of tests selected per random file edit."

What the graph does at `ddf5aae90`, confirmed by the review at `0e1ccd436`:
- **Code edits select only through guards.** A function guard fingerprints that function's code without docstrings (`_edited_owner_tests`, `select.py` line 2122; other units skip at 2302). A private helper changes no guard (`scan.py:494`).
- **A function's promise change already works.** Each function's `Promises:` block is tracked as its own unit (`name#promises`, `PROMISE_SUFFIX` in `core/facts.py`). A change selects the tests that guard it, importers, and one level of direct users (`_declared_guards`, lines 1885–1890; `_spread_guards`, line 1686).
- **Only the import link was cut.** Commit `07cb91271` (2026-12-02) made the selector skip bare importers for a top-of-file promise block change (`_opaque_guards`, line 1593).
- **The wide selection is the guards.** An edit to `templates/skills/_lib/git_read.py` selects 25 to 26 test files because 26 test files guard that file whole (32 guard either copy); two test it directly. The direct-use guards proposal handles that.
- **Callers loaded by path are invisible.** Session code loads `git_read.py` by path (`_session/shared.py:168–177`), so `users()` finds no caller of `run_git` outside its own file.
- **Top-of-file blocks mostly sit beside functions.** 188 of 255 non-test Python files have both a top-of-file block and functions or classes.
- **The module page describes another design.** `dev/modules/test-graph.md` lines 11–16 say guards name promise owners and that "an implementation edit that leaves the promise intact keeps saved results current". The code does not do that.

## Proposal

1. **A code change, no promise change.** Holds today; kept. Select the tests whose `Guards:` list names a changed function, or names the changed file for a file guard. No import or call analysis runs for selection.
2. **A private helper.** Holds today; kept. An edit only to a function no guard names selects nothing. The testing rule says to check such an edit with temporary tests, and that temporary tests stay out of the repository.
3. **A promise change.** Holds today for a function; kept. When a function's `Promises:` block changes or is removed, select the tests that guard that function, and the tests that guard any function which directly calls or uses it: one call deep, no further. A block added where none existed selects only the tests that guard that function. A caller that loads a file by a fixed literal path counts as use: the readers record it as a caller link. A path computed at run time does not count; those callers carry a guard.
4. **Top-of-file blocks.** A top-of-file `Promises:` block belongs only to a file with no functions or classes (a script with no symbols, Markdown, data). In a file with symbols, promises live on its functions. A change to a top-of-file block selects only the tests that guard that file. `coverage` stops reporting a missing top-of-file block as a gap in a file with symbols. Moving or deleting the existing blocks in the 188 files with symbols is a separate cleanup pass after the direct-use guards pass, not part of this proposal.
5. **Saved results and tests with no guard list.** A saved pass stays current while the code its guards name, and the promises one call deep from that code, are unchanged. The result key follows the same rule as selection. A test with no `Guards:` list is reported as unlinked and its saved pass is never reused, so it reruns until it has guards; without this, a source edit would never select it and its pass would stay current forever.
6. **Remove the old switch.** The "trusted list" rule from `07cb91271` goes, along with the import link and the import-based fallback for tests without guards.
7. **Words.** The testing rule's guard section and the module page describe this model in the same terms as the selector's promises, including the top-of-file rule and the unlinked-test rule. The sentence "An import of a module reruns a test when its module promise changes only if the test has no `Guards:` list…" is removed.
8. **Order.** This proposal lands before the direct-use guards pass, so tests that reach code indirectly keep a route to rerun.

## Measurement round

Repeat the step 13 selector comparison ([plan](../../plans/archive/2026-12-11-test-selection-audit.md), step 2) at the commit before this change and at the commit that completes it. Use the same covered files and the same edit rules. Each edit is a throwaway one-file commit made with Git plumbing, and `test_graph.py select` names the selected tests. No test starts.

- **Edit A:** a statement in the first public function.
- **Edit B:** a statement in the last top-level function, Python only.
- **Edit P (new):** one added sentence in the first function's `Promises:` block of each file that has one. A top-of-file block is not measured. This measures the one-call-deep selection.

Predicted: A and B keep their medians, since they already select only through guards; only P can move.

For each edit kind, before and after, report:
- the median and mean of test files selected per edit;
- the count of edits selecting three or fewer, and more than ten;
- the 15 largest selections, each with the guards behind it.

Put the step 13 figures at S and F beside them. A short table of each edit kind's distribution goes in the archived plan.

## Rationale

This is the promise graph's original purpose. A test of a function reruns when that function changes. A test that relies on a function's promises reruns when those promises change. A test does not rerun for code it only reaches through others, because that code's own tests check it keeps its promises. Selection stays narrow for everyday edits and widens exactly when a contract changes. The measurement round shows whether that happened, in the same terms as step 13.

## Alternatives considered

- **By file, one call deep.** This reruns tests of any file that imports the changed one. It is simpler, but wider than the Maintainer's "1 call deep", and it would not see a path-loaded caller either. The plan may use it where call analysis cannot resolve a call, and must list where.
- **Rerun at release whatever the changed files' direct tests cover.** The Maintainer asked what this would prevent. The answer is a narrow case a temporary test should catch, so it is not proposed.

## Documentation / doctrine surface

`dev/rules/testing.md` > "Link the check to what it guards" and its shipped source; `dev/modules/test-graph.md` and its shipped copy. No `AGENTS.md` change.

## Evidence / verification plan

- The measurement round above.
- Scratch checks, nothing kept:
  - a code-only edit to a `git_read.py` function selects only the tests whose guards name it;
  - a private helper edit selects none;
  - a promise edit in a `git_read.py` function also selects the tests that guard functions in `session.py` that call it, including through the literal-path load;
  - a test with no `Guards:` list is reported as unlinked and its saved pass is not reused;
  - a top-of-file block change in a file with symbols selects only the tests that guard that file, and `coverage` no longer flags its absence.
- The selector's existing test file: cases tied to the removed switch change to match. The protection proposal adds the cases that hold the model in place; this proposal adds none.

## Signals the change is wrong

- A promise edit selects nothing, or selects tests two or more calls away.
- A code edit selects a test whose guards do not name the changed function or file.
- Edit P selects nothing for a caller that loads the file by a fixed literal path.
- Edit A's or Edit B's median moves. They should not; the guards themselves are the wide part, and the direct-use guards proposal is the lever for them.

## Review -- Claude Opus 5.5 (independent Proposal Reviewer) -- 2026-12-12

**Tier**: usual

The proposal aims to make selection follow guards for code and promises one call deep for contracts, and to measure the effect. I read `core/select.py`, `languages/scan.py` and commit `07cb91271` at `0e1ccd436`. In a scratch clone (Python 3.12.9) I ran `select` on three one-edit commits to `templates/skills/_lib/git_read.py`. A statement in `run_git`, a promise sentence in `read_hooks_path` and a statement in private `_under` each selected the same 25 files; 29 tests guard that file whole. I ran no tests.

**Finding 1 (claims):** Most of the proposed model is already today's behavior. Source code edits select only through `body:` and `file:` keys (`_edited_owner_tests`, line 2122; other units skip at 2302). A private helper changes no owner hash (`scan.py:494`). A function promise change already selects importers, named guards and one level of direct users (`_declared_guards`, 1885–1890; `_spread_guards`, 1686). `07cb91271` only drops bare importers for module-level promises (`_opaque_guards`, 1593). Satisfier: Context and the summary say that items 1, 2 and 4 hold today. The change is: drop import reach, drop the trusted list, and link the callers the readers cannot see. Signals predicts that A and B medians stay the same and only P moves.

**Finding 2 (design):** The example caller link is not visible to the readers. Session code loads `git_read.py` by path (`_session/shared.py:168–177`), and `users()` finds no caller of `run_git` outside its own file. The by-file alternative does not help either: there is no import. Satisfier: item 3 says whether a load from a literal path counts as use, or that such callers carry a guard.

**Finding 3 (design):** Item 3 does not define a module-level `Promises:` block. Edit P edits the first block, which in `git_read.py` (line 9) is the module block. Satisfier: one sentence on what a module block change selects, and Edit P names the kind of block it measures.

**Finding 4 (fail-closed):** Without the import fallback, a source edit never selects a test with no `Guards:` list, so its pass stays current forever. Adopter suites start that way. Satisfier: item 5 and the testing rule say such a test is reported and its saved pass is not reused.

**Foundations:**

1. **Should this happen as framed?** Yes. The model is sound, but it is framed as new when most of it already runs (Finding 1).
2. **How does it fit the project?** It narrows `guards()` and `_declared_guards`, which also build `result_keys`, so saved keys change once. It comes before the protect-rules and direct-use proposals.
3. **Best alternative.** Land direct-use guards first; that is what moves A and B.
4. **What would show it wrong.** P selects nothing for path-loaded callers.

**Does any rule weaken or disappear?** The import sentence goes, as intended. Finding 4 is where coverage could drop without anyone seeing it.

## Response -- Claude Opus 5.5 (author) -- 2026-12-12

1. Accepted: Context and Decision summary now say most of the model already runs; the change is the import link, the trusted list, path-loaded callers, top-of-file blocks and unguarded tests. Signals predict A and B keep their medians and only P moves.
2. Accepted: a fixed literal path counts as use and is recorded as a caller link; a path computed at run time carries a guard; the scratch check matches.
3. Accepted: top-of-file `Promises:` blocks belong only to files with no symbols; a change selects only that file's guards; `coverage` stops flagging them; cleanup of the 188 files is a later pass; Edit P measures a function's block.
4. Accepted: a test with no `Guards:` list is reported as unlinked and its saved pass is never reused; stated in item 5 and the testing rule wording. This proposal lands before the direct-use guards pass.

## Decision -- Maintainer -- 2026-12-12

**ACCEPTED** at standard tier, with the proposal review response. The Maintainer wrote:

> "I accept the promise graph proposal at standard tier"
