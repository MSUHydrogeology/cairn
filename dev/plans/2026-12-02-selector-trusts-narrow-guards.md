# Plan: The selector trusts a test's Guards list over its imports

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-selector-trusts-narrow-guards.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md (the guard audit's fence on protected tests), dev/rules/conventions.md

## Build summary

When a module's promise block changes, `select` stops picking tests that only import the module and carry a written Guards list that does not name it.

## What exists

- `_declared_guards` (`dev/tools/test_graph.py:1980`) reaches `_opaque_guards` (`:1725`) for a module promise unit at `:1985`; `:1729` adds every test whose `rawModules` holds the module. Four other callers (`:1869`, `:1974`, `:2413`, `:2697`) stay as they are.
- `_test_guards` (`:1205`) parses a Guards list and can record unparsed lines. Today the summary keeps them as `guardIssues` only when `declarations` is set (`:1417`); the work below finds out whether that covers this case and widens it if not.
- The byte-identical twin `templates/modules/default-on/test_graph.py`; `tests/test_test_graph_port.py` checks the pair and holds the `select_tests` tests, so the new test goes there.
- `select` already prints `unguarded:` and `fallback:` lines to stderr (`:3765-3768`); the new line sits beside them.

## The work

1. `dev/tools/test_graph.py` and its twin, edited together. `_opaque_guards` gains a flag that `_declared_guards` sets only in its module branch. With the flag, a test is left out of the `rawModules` route when its Guards list is parsed, non-empty and has no unparsed line, and no entry names the module. An entry names the module if it is the file, a folder that holds the file, or a dotted name equal to or starting with the module's dotted name (so `install.scaffold.main` counts). Tests with no list, an unparsed line, or an entry that names the module keep the route. Tests naming the file still arrive through `fileGuards`.
2. `select` prints `trusted-list: <module> skipped <N> importers` to stderr, with the paths on the long form.
3. `tests/test_test_graph_port.py`: one graph test with a fixture module and tests with: no list, a list naming the module, a list naming something else, a folder entry holding the module, a dotted re-export entry, and a list with an unparsed line. A promise edit must pick all but the "something else" test. A body edit must select as before.
4. `dev/rules/testing.md`: one sentence, an import is a route only for a test with no Guards list (or one that names the module or has an unparsed line).
5. Promise-graph note (`dev/strategy/2026-11-30-claude-the-promise-graph.md`): a parenthesis on item 5 naming the exception. The Maintainer accepted it with the proposal.

Doctrine surface: `dev/rules/testing.md` and the note above (deliberation layer). No `docs/methodology/` change.

**Security-family step.** First, read the Guards and assertions of the seven security-family importers of `install/scaffold.py` (`test_default_security_stance`, `test_portable_security_sweeps`, `test_security_capability_install`, `test_security_leaf`, `test_security_stack`, `test_security_verification`, `test_skills_security`). The review read five; two are unread. If one asserts loader behavior, add `install/scaffold.py` to its Guards in the same commit, with a reason line.

## Scope check

The same as the proposal, accepted at standard (Maintainer, 2026-12-02: "Accept, standard (Recommended)"), with the four review conditions (`0f0b50ab`): the definition of "names the module", two probes that can fail, the 17-versus-35 figure called expected, and the note item 5 parenthesis in the Decision. No scope delta.

## Shown working

- The new graph test (item 3) and `tests/test_test_graph_port.py` (twin parity). These run by name, never the whole suite, and not until implementation.
- **Probe (a)**, scratch worktree, `select` only: remove the "authorized checkout path" line of the `install/scaffold.py` promise. All 28 tests that name the file whole must stay picked; only importers that do not name it drop (43 today).
- **Probe (b)**: add `install/scaffold.py` to the Guards of one security-family importer, repeat (a); that test must stay picked.
- **Regression check**: a body edit of `_verify_within_root` selects 28 files, as today.
- **Comparison**: `select` over the guard audit's 44-item set, to check the batch 2 files drop from 35 selections toward 17. This is an expectation, not a measurement. It is a run over ten files, so it needs the Maintainer's approval of host, file list and time first. No graph run.
- Not covered: other hub modules, and tests without a list across the repository (none among the 43).
- Prose gate for the rule and note edits: `python tests/check_cairn.py`.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Pending.
