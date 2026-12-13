# Protect the selection rules from quiet change

**Author**: Claude Opus 5.5
**Status**: draft
**Tier**: standard (proposed)
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Make the rules for which tests a change selects hard to change by accident. A change to them must fail a named test, need a proposal and Maintainer Decision, and show up in a number.

Four parts:
- **(a) Four tests of the selector's own promises**, in `tests/unit/test_test_graph_select.py`, using a tiny scratch repository.
- **(b) A protected surface.** The selection functions and those four tests join the high-risk list in `dev/rules/protected-surfaces.md`.
- **(c) A number that shows drift.** `status` or `coverage` prints how many tests are linked through promises, and the 15 most-guarded files and functions with their test counts.
- **(d) One description.** The testing rule and `dev/modules/test-graph.md` say the same thing as the selector's promises.

This depends on the [promise-graph proposal](archive/2026-12-12-claude-promise-graph-selection.md) landing first. It adds no tests beyond the four cases.

Proposed paths: `tests/unit/test_test_graph_select.py`; `dev/rules/protected-surfaces.md`; the selection functions in `dev/tools/_test_graph/core/select.py` and the report code that prints the numbers, with their shipped copies under `templates/modules/default-on/_test_graph/`; `templates/core/dev/rules/testing.md` and its installed copy `dev/rules/testing.md`; `dev/modules/test-graph.md` and its shipped copy; `dev/.cairn/cairn-lock.yml`.

## Context

The Maintainer, 2026-12-12: "we need to figure out a way to protect this code from changing like this again."

On 2026-12-02, commit `07cb91271` made a test's `Guards:` list switch off the promise link. All 167 test files have such a list, so promise changes stopped selecting anything through promises. Nothing failed, and nobody saw it for ten days. The [promise-graph proposal](archive/2026-12-12-claude-promise-graph-selection.md) describes the effect in its Context: one edit to `git_read.py` selected 26 test files, and two of them test it.

Three things let it pass:
- No test said what the selector promises, so no test failed.
- Nothing marked the selection rules as high risk, so the change took ordinary review.
- No report showed how many tests the promise link reaches, so the drop to zero never appeared.

## Proposal

1. **Tests of the selector's promises.** Add exactly four cases to `tests/unit/test_test_graph_select.py`. Each builds a tiny scratch repository, makes one edit and checks which tests the selector names:
   - a code edit selects only the tests whose guards name the edited function or file;
   - an edit to an unguarded private helper selects nothing;
   - a promise edit also selects the tests one call deep;
   - an edit to a document selects the tests that read it.

   These four are the model, written as checks. Cases already in that file that test the removed switch change or go, as the promise-graph proposal says.
2. **A protected surface.** Add to the high-risk list in `dev/rules/protected-surfaces.md`: the selection functions in `dev/tools/_test_graph/core/select.py` and their shipped copy, and the four cases above. Changing which tests a change selects then needs a proposal and a Maintainer Decision. Editing the four cases counts as such a change. `templates/core/dev/rules/` holds no copy of this file, so there is one file to edit.
3. **A number that shows drift.** `test_graph.py status` (or `coverage`; the plan picks the one the Maintainer already reads) prints two lines:
   - how many tests are linked through promises;
   - the 15 most-guarded files and functions, each with its test count.

   The first falls to zero if the promise link is switched off. The second rises if guards spread again. Anyone reading the report sees either.
4. **One description.** The testing rule's guard section and `dev/modules/test-graph.md` describe the model in the same words as the four cases. Each is rewritten by exact replacement. The promise-graph proposal already rewrites the guard section; this one only makes the wording match the four case names.

## Rationale

A rule that no test states, no review list names and no report counts can change without anyone deciding to change it. Each layer closes one of those gaps. The test makes the change fail. The protected surface sends it to a Maintainer Decision. The number shows a change that slipped past both. Four cases is the smallest set that covers the four ways the selector picks a test.

## Alternatives considered

- **More cases per promise.** Rejected by the Maintainer's rule that tests guard external promises only. Four cases, one per selection route.
- **A protected surface with no test.** The list would name the code, but a quiet edit would still pass the checks. Review is the only guard then.
- **A test that pins selection counts for real files.** Counts change with every edit to guards, so the test would fail for good reasons and be loosened.

## Documentation / doctrine surface

`dev/rules/protected-surfaces.md`; `dev/rules/testing.md` and its shipped source; `dev/modules/test-graph.md` and its shipped copy. No `AGENTS.md` change.

## Evidence / verification plan

- Run the new test file once. Each case fails when its rule is broken: undo the matching selector line in a scratch copy, run the case, see it fail.
- Run `status` once on this repository and read the two new lines. Report the numbers.
- Check that the twins compare equal and `verify_integrity` passes.
- Not run: the full graph.

## Signals the change is wrong

- A case passes after its rule is broken in a scratch copy.
- The promise-link count reads zero on a repository that has promises.
- The most-guarded list is empty or longer than 15.
- The protected list names a function that no longer exists.
