# The selector trusts a test's Guards list over its imports

**Author**: Claude (Developer, proposal author)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (the guard audit's fence on protected tests); `dev/agent_collaboration.md` > "Development lifecycle", "Review rules"

## Decision summary

When a module's own promise block changes, the graph's `select` command picks every test that imports the module, even a test whose Guards list names other things and not that module. Change that one route: a test with a written Guards list that does not name the module is no longer picked on the import alone. Tests with no Guards list, tests that name the module, and every other route stay as they are. On `install/scaffold.py`, 43 of the 71 tests picked by a promise-block edit would drop out, and `select` would print which ones it skipped. Tier standard, not heavy: test tooling is not a high-risk surface (`dev/agent_collaboration.md` > "Review rules"). The guard audit's Security Review fence is kept by a carve-out and a planted-edit probe, below.

## Context

Guard audit batch 2 (`839e4302`, `dev/plans/2026-12-02-v091-test-guard-audit.md`) narrowed 22 test files and measured 22 fewer selections against 40 expected. It blamed an import route and said only a selector change could remove it. I read the promise-graph note first (`dev/strategy/2026-11-30-claude-the-promise-graph.md`, concept items 5 and 6, and cause 1) and then traced the route. Everything below was measured with `select` only, in a scratch worktree on `0ccfbbf4` (no tests, no graph run), by wrapping the selector's own functions.

**Where the route is.** Batch 2's hub pair `ab0bf6dc` changes only the module docstring `Promises:` block of `install/scaffold.py`. That is a promise unit, so `_declared_guards` (`dev/tools/test_graph.py:1980`, module branch `:1984-1993`) calls `_opaque_guards` (`:1985`). `_opaque_guards` (`:1725-1730`) adds every test whose `rawModules` contains the module (`:1729`). `rawModules` (built at `:1410-1413`) lists every module a test imports, with or without a resolvable name. It exists because `install/scaffold.py` is a launcher that swaps itself for the real engine, so the names tests import from it are not definitions in that file and cannot be matched one by one.

**What the route does today.** The edit selects 71 test files: 28 name `install/scaffold.py` whole in `Guards:` and 43 only import it. All 43 have a Guards list. Their lists were not trusted: the import alone picked them.

**What the route does not do.** A body edit to a loader function (`_load_engine`) selects 28 files, all through the key of a file or owner a test names (`_edited_owner_tests`, `:2209`); none of the 43 appears. So the importers route covers only a changed promise block, not a changed loader. The four loader functions are listed as unguarded because no test names them by symbol; the one test of loader refusals, `tests/test_scaffold_substrate.py`, names the file whole. Other broad cases (`_module_guards` at `:1722` and `:1913`, an unreadable module at `:2413`) use exact imports or unparseable files and are untouched here.

## Proposal

1. In `_declared_guards`, module branch (`:1985`), call a variant of `_opaque_guards` that skips the `rawModules` route (`:1729`) for a test that has a parsed, non-empty `Guards:` list naming nothing of the module (no whole file, no definition in it). Tests that name the module still arrive through `fileGuards` (`:1982`). Every other caller of `_opaque_guards` (`:1869`, `:1974`, `:2413`, `:2697`) keeps the full route.
2. A test with no Guards list, or one the selector could not parse, keeps the import route. I measured none such among the 43; I did not count them across the repository.
3. `select` prints one advice line to stderr, such as `trusted-list: install/scaffold.py skipped 43 importers`, with the test paths on the long form, so the skip is visible next to `unguarded:` and `fallback:`.
4. Edit `dev/tools/test_graph.py` and its byte-identical twin `templates/modules/default-on/test_graph.py` together (`tests/test_test_graph_port.py` checks the pair). Add one graph test with a fixture module and three tests: no list, list naming the module, list naming something else. A promise edit must pick the first two and not the third; a body edit must pick as before.
5. Add one sentence to `dev/rules/testing.md`: an import is a route only for a test with no Guards list.

**What it protects today, and what a narrowed test could then miss.** The route is concept item 5 at work: a changed promise is also checked against its direct callers, one level. For a test that imports the module only for setup, the check is a notice that the contract the test stands on has changed. After this change that test is not rerun for a facade promise edit. It would miss: a promise reworded or removed while the code still passes the guarded checks (its stale pass stays current); and a wrong narrowed list, which the import route sometimes masked by rerunning the test anyway. The second is the real cost. Batch 2's review found `test_model_selection_stub` had narrowed away every file its refusal assertions pass through; the audit review, not the importer route, caught it, and the route would no longer hide the next such error. The route never selected on a code edit to a refusal check (above), so no refusal-check coverage is lost.

**Fence.** Of the 43, seven are in `SECURITY_FAMILY` (`test_default_security_stance`, `test_portable_security_sweeps`, `test_security_capability_install`, `test_security_leaf`, `test_security_stack`, `test_security_verification`, `test_skills_security`). I did not read their assertions. The plan's first step reads the seven: if one asserts loader behavior, add `install/scaffold.py` to its Guards (it is then a named guard and stays selected). Then one planted-edit probe in a scratch worktree: remove the "authorized checkout path" line of the facade promise and weaken `_verify_within_root`; `select` must still pick `test_scaffold_substrate`. No assertion in any test changes.

**Cost.** About 10 lines in two identical files, one test, one rule sentence, one stderr line. The next measurement is `select` over the guard audit's 44-item comparison set; batch 2's 22 files should drop from 35 selections toward the 17 the audit expected, and I have not run that.

## Rationale

The Maintainer wants tests to guard promises, not changed code (note, item 6), and a written Guards list is how the test says what it guards. Selecting 43 tests whose lists never name the file makes the list advice, and it erases the gain the audit has already paid for. Trusting the list rewards writing it well, and the visible skip line keeps the trust inspectable.

## Alternatives considered

1. **Do nothing.** The audit keeps its guard edits but 18 of 22 files stay selected by hub edits; the audit's stop rule may end it early.
2. **Resolve facade imports to the engine's definitions** (so `from install.scaffold import X` points at `install/_scaffold/...`). More precise, but it touches the resolver (`_resolve_member`, `reexport_module` is unset in `pyproject.toml`), and I have not shown it feasible. Worth a later look if skip proves too coarse.
3. **Trust only listed modules** (a settings key naming `install/scaffold.py`). Smaller reach, one more table to maintain, and agents would learn to add names to it.
4. **Skip the route for every promise edit and every module.** Wider than I measured; only one hub is measured here.

## Documentation / doctrine surface

`dev/rules/testing.md` (one sentence). The promise-graph note is a living reference; its concept item 5 ("tests of direct callers, one level") gets a parenthesis naming the exception. No `docs/methodology/` change. The installed `test_graph.py` twin ships to adopters through `templates/modules/default-on/`, with the same one-line note.

## Evidence / verification plan

Measured (scratch worktree at `0ccfbbf4`, `select` only): promise-line edit of `install/scaffold.py` selected 71 files, 66 import it, 28 name it whole, 43 import only, 0 of the 43 lack a Guards list; body edit of `_load_engine` selected 28 and none of the 43; 7 of the 43 are security-family tests. Not measured: other modules, tests without lists across the repository, any test's pass or fail. No tests or graph runs were done. Plan checks: the new graph test, the port-twin test, the planted-edit probe, then the 44-item `select` comparison (needs the Maintainer's approval for a run over ten files). No scientific quantity is involved.

## Signals the change is wrong

A fresh failure in a skipped importer that a promise edit should have caught. The skip line listing a test whose assertions rely on the module's promise. A comparison that removes few selections.

## Scope delta

None.
