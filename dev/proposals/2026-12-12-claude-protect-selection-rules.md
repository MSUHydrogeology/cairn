# Protect the selection rules from quiet change

**Author**: Claude Opus 5.5
**Status**: draft
**Tier**: standard (proposed)
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Make the rules for which tests a change selects hard to change by accident. A change to them must fail a named test, need a proposal and Maintainer Decision, and show up in a number.

The [promise-graph plan](../plans/archive/2026-12-12-promise-graph-selection.md) has landed and is archived. It built the model and wrote it down in the same terms in the testing rule, `dev/modules/test-graph.md` and the `select_tests` promise. So the "one description" part of this proposal is done. It added no test that checks exactly which tests each route selects. Three parts remain:
- **(a) One test of the selection routes**, in `tests/unit/test_test_graph_select.py`. A route is one way an edit reaches a test, such as a guard naming the edited function. The test reuses the file's existing parity fixture (the small set of files its select-versus-saved-key cases already edit). It checks the exact selection for six existing edits and one new one. Two files join the fixture so that a caller that loads a file by path is covered.
- **(b) A protected surface.** The selection functions and the three tests that check exact selections join the high-risk list in `dev/rules/protected-surfaces.md`.
- **(c) A number that shows drift.** `status` or `coverage` prints how many tests are linked through promises, and the 15 most-guarded files and functions with their test counts.

Proposed paths: `tests/unit/test_test_graph_select.py`; `dev/rules/protected-surfaces.md`; the report code that prints the numbers (`dev/tools/_test_graph/core/status.py` or `coverage.py`) and its byte-identical copy under `templates/modules/default-on/_test_graph/core/`.

## Context

The Maintainer, 2026-12-12: "we need to figure out a way to protect this code from changing like this again."

On 2026-12-02, commit `07cb91271` made a test's `Guards:` list switch off the promise link. All 167 test files have such a list, so promise changes stopped selecting anything through promises. Nothing failed, and nobody saw it for ten days. The [promise-graph proposal](archive/2026-12-12-claude-promise-graph-selection.md) describes the effect in its Context: one edit to `git_read.py` selected 26 test files, and two of them test it.

Three things let it pass:
- No test said what the selector promises, so no test failed.
- Nothing marked the selection rules as high risk, so the change took ordinary review.
- No report showed how many tests the promise link reaches, so the drop to zero never appeared.

**What the promise-graph work closed and left.** Read at `6b68eac7f`.
- Closed: the testing rule, the module page and the `select_tests` promise now state the same model (plan item 7 and the behavior-check fixes).
- Closed for two routes: `test_a_top_of_file_promise_edit_selects_tests_whose_list_names_the_file_or_that_have_no_list` checks the exact selection for a top-of-file change and a body edit. `test_a_calls_edit_changes_its_promise_key` in `tests/test_test_graph_matlab_reader.py` checks the MATLAB `% Calls:` route.
- Left open: the parity test `test_select_picks_only_files_whose_key_changes` checks only that selection and saved keys agree. A change that narrows both together, as `07cb91271` did, still passes. No test checks a Python caller that loads a file by a literal path; the plan checked it only in scratch repositories.
- Left open: nothing in `dev/rules/protected-surfaces.md` names selection.
- Left open: no report prints the promise-link count or the most-guarded list. The plan's measurement round produced them once, with a script kept in scratch.

## Proposal

<!-- claim-check-allow: dev/component.py, dev/loader.py, tests/test_loader.py -->

The paths in item 1 are files of the test's in-memory fixture, not of this repository.

1. **One test of the selection routes.** Add one test function, run once per route, to `tests/unit/test_test_graph_select.py`. It reuses `_key_files`, `_KEY_CASES` and `_key_stale` and asserts that `select` names exactly the expected tests. Measured at `6b68eac7f` by running `_key_stale` on each case:

   | Route | Case | Selected now |
   |---|---|---|
   | A code edit selects the tests whose guards name the function or file | `owner-body` | `test_target`, `test_facade` |
   | An edit to an unguarded private helper selects nothing | new `private-body` (edits `_private` in `dev/component.py`) | none |
   | A promise change also selects its direct callers' guards, one call deep | `promise-edit` | `test_target`, `test_caller`, `test_facade`; not `test_outer`, two calls away |
   | An added block selects only the function's guards, plus tests with no list that reach it | `promise-added` | `test_plain`, `test_importer` |
   | A top-of-file change selects the lists that name the file | `module-block` | `test_whole` |
   | A document edit selects the tests that guard it | `markdown-prose` | `test_prose` |

   Add two fixture files: `dev/loader.py`, which loads `dev/component.py` with `spec_from_file_location` and calls `result`, and `tests/test_loader.py`, which guards it. `promise-edit` then also expects `test_loader`. That row is not measured yet. The parity cases see the new files too; any changed expectation there is listed in the commit. No other test is added or changed.
2. **A protected surface.** Add to the high-risk list in `dev/rules/protected-surfaces.md`: the public functions in `dev/tools/_test_graph/core/select.py` whose promises state the model (`select_tests`, `result_keys`, `guards`, `users`, `failure_spread`) and their shipped copy; the new route test; and the two existing tests named in Context. Changing which tests a change selects then needs a proposal and a Maintainer Decision. Editing an expected selection in those tests counts as such a change. `templates/core/dev/rules/` holds no copy of this file, and the lock does not list it, so there is one file to edit.
3. **A number that shows drift.** `test_graph.py status` (or `coverage`; the plan picks the one the Maintainer already reads) prints two lines:
   - how many tests are linked through promises;
   - the 15 most-guarded files and functions, each with its test count.

   The first falls to zero if the promise link is switched off. The second rises if guards spread again. Anyone reading the report sees either.

The promise-graph work already wrote the model into the testing rule and the module page, so this proposal changes neither.

## Rationale

A rule that no test states, no review list names and no report counts can change without anyone deciding to change it. Each layer closes one of those gaps. The test makes the change fail. The protected surface sends it to a Maintainer Decision. The number shows a change that slipped past both. Reusing the parity fixture adds one test function and two small files instead of a new scratch repository; its edits already cover every route but one.

## Alternatives considered

- **Four new cases, each with its own scratch repository** (this proposal's first draft). The parity fixture already makes these edits; only the exact assertion is missing.
- **Add an expected-selection column to every parity case.** That would protect all 36 cases, most of which test keys, not routes.
- **More cases per promise.** Rejected by the Maintainer's rule that tests guard external promises only. One case per route.
- **A protected surface with no test.** The list would name the code, but a quiet edit would still pass the checks. Review is the only guard then.
- **A test that pins selection counts for real files.** Counts change with every edit to guards, so the test would fail for good reasons and be loosened.

## Documentation / doctrine surface

`dev/rules/protected-surfaces.md`. No `AGENTS.md`, testing rule or module page change.

## Evidence / verification plan

- Run the selector test file once. Each route case fails when its rule is broken: undo the matching selector line in a scratch copy, run the case, see it fail.
- Run `status` (or `coverage`) once on this repository and read the two new lines. Report the numbers.
- Check that the report code's twins compare equal and `verify_integrity` passes.
- Not run: the full graph.

## Signals the change is wrong

- A route case passes after its rule is broken in a scratch copy.
- Adding the two fixture files changes what a parity case expects in a way the commit cannot explain.
- The promise-link count reads zero on a repository that has promises.
- The most-guarded list is empty or longer than 15.
- The protected list names a function or test that no longer exists.
