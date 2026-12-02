# Proposal: Make select honor a folder guard for every file in the folder

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

An edit to a Python file inside a folder that a test lists under `Guards:` should select that test, the way the rule in dev/rules/testing.md already says. Today select does this only for Markdown files and for files under `templates/`; the staleness keys already hash every file in the folder, so the two disagree. The change replaces six exact-match lookups in dev/tools/test_graph.py with the ancestor-folder match that `_declared_path_guards` already uses. The Maintainer chose this fix on 2026-12-02 ("Fix the selector (Recommended)").

## Context

The batch 6 review of the test guard audit (dev/plans/2026-12-02-v091-test-guard-audit.md, commit 6cc542ba4) found that `dev/tools/_intent/` in tests/test_intents.py does not select the test when a file in that folder changes. dev/rules/testing.md says a folder guard is for a test that checks every file in the folder.

What I measured (scratch worktree at 6cc542ba4, one appended function per run, `select HEAD WORKTREE`; no graph run, no pytest):

| Edited file | Tests selected | Folder-guarding test picked? |
|---|---|---|
| dev/tools/_intent/cli.py | none | no |
| dev/tools/intent.py (exact guard, control) | four tests including tests/test_intents.py | yes |
| install/_scaffold/__init__.py | tests/test_scaffold_substrate.py | no; tests/test_python_floor.py missed |
| templates/modules/default-on/archive.py | three templates/ tests | yes |

Why. `_test_guards` keeps a folder entry as a string with its trailing slash. `_data_guards` (test_graph.py:1970-2000) matches ancestor folders, but only for Markdown or for a declared root such as templates/. A `.py` file in a code root (`dev/`, `install/`) takes the source routes, which test `path in summary['fileGuards']`, an exact match. `result_keys` (hash helper near test_graph.py:2800-2840) hashes a folder entry as the sorted (path, blob id) pairs of its tracked files, so a saved pass goes stale on a member edit while select does not pick the test.

## Proposal

Add one small helper beside `_declared_path_guards` (test_graph.py:2171): given the index and a changed path, return the tests whose `fileGuards` hold the path or any ancestor folder written with a trailing slash. Use it at each exact lookup:

1. test_graph.py:1900, in `_unit_guards` when an import was removed: `path in found['fileGuards']`.
2. test_graph.py:1907, in `_unit_guards` for a module promise: `path in testSummary['fileGuards']`.
3. test_graph.py:2015, in `_declared_guards`: the first line of the function.
4. test_graph.py:2112, in the export-change route: `path in summary['fileGuards']` over the old index.
5. test_graph.py:2451, in the opaque-module route: `path in summary['fileGuards']`.
6. test_graph.py:2729, in the source-layout route: `fileGuards`, and the `possible` set at 2738 and 2166 that repeat the same test.

Same pattern, found in passing and to be changed with them: 2166 and 2738 (the `possible` sets) and 2790. Not changed: 1738 and 1726, which already match folders. The coverage command builds its own edges (`coverage._index_guards`); I will read it and apply the same match if it also matches exactly, so `select` and `coverage` agree.

Effect on selection:

- The five templates/ folder tests (tests/contract/test_cairn_prefix_links.py, tests/test_security_lint.py, tests/test_module_roster.py, tests/test_review_stance_in_shipped_files.py, tests/test_skills_security.py): nothing added. templates/ is a declared root and they already work.
- The three code-root tests gain selection on any Python or data edit inside the folder: tests/test_intents.py and tests/test_board.py on dev/tools/_intent/, and tests/test_python_floor.py on install/_scaffold/. test_python_floor.py is the widest: its only guard is the folder, which holds 13 Python files, so any edit there will now rerun it. That is what its reason line says it needs (vermin reads every file in the folder).

Cost: a folder guard now selects more, as the rule already warns ("a broad one wastes test time"). Nothing else changes. A guard-list edit still selects only its own test.

## Rationale

The rule in dev/rules/testing.md is the contract authors wrote against, and batch 2 and later batches cut whole-file guards for folder guards on that basis. Making select match the rule and the staleness keys is smaller than finding and restoring every swapped guard, and it leaves the rule true as written.

## Alternatives considered

- Restore one whole-file guard per Python file in the three tests and add a sentence to testing.md saying folder guards select only for Markdown and templates/. Rejected by the Maintainer.
- Do nothing: the three tests silently miss Python edits in their folders.

## Documentation / doctrine surface

dev/tools/test_graph.py (the header comment near lines 46-50 should say folder guards select for any file under the folder). dev/rules/testing.md needs no change. The test graph is test tooling, not a high-risk surface (dev/agent_collaboration.md, "Review rules").

## Evidence / verification plan

Measured above. Verification after implementation: a temporary test (deleted before the change closes) builds a small repository with a code-root folder, a test listing that folder, and a `.py` edit inside it, and checks that `select` picks the test; the same with the test listing a different folder, which must not be picked. The runner's own tests, `dev/tools/test_graph*.py`, run with plain pytest as testing.md says, and the plan-close graph run covers the edited behavior. Not claimed: that no other lookup in the tool matches exactly; I will search the `fileGuards` uses with `ast`, checked against these known six.

## Signals the change is wrong

A folder-guarded test that selected before no longer selects; the selected count for the 44-item comparison (450) rises by more than the three tests and their members explain; `select` and `coverage` disagree on a folder guard.

## Scope delta

**Scope delta**: preserved
