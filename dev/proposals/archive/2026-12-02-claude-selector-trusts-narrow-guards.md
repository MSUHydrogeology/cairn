# The selector trusts a test's Guards list over its imports

**Author**: Claude (Developer, proposal author)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: `dev/rules/testing.md`; `dev/rules/protected-surfaces.md` (the guard audit's fence on protected tests); `dev/agent_collaboration.md` > "Development lifecycle", "Review rules"

## Decision summary

When a module's own promise block changes, the graph's `select` command picks every test that imports the module, even a test whose Guards list names other things and not that module. Change that one route: a test with a written Guards list that does not name the module is no longer picked on the import alone. Tests with no Guards list, tests that name the module, and every other route stay as they are. On `install/scaffold.py`, 43 of the 71 tests picked by a promise-block edit would drop out, and `select` would print which ones it skipped. This adds a parenthesis to item 5 of the promise-graph note (the one-level direct-callers rule), which is the Maintainer's concept list: for a module whose tests carry written Guards lists, an import alone is no longer a caller. Tier standard, not heavy: test tooling is not a high-risk surface (`dev/agent_collaboration.md` > "Review rules"). The guard audit's Security Review fence is kept by a carve-out and a planted-edit probe, below.

## Context

Guard audit batch 2 (`839e4302`, `dev/plans/2026-12-02-v091-test-guard-audit.md`) narrowed 22 test files and measured 22 fewer selections against 40 expected. It blamed an import route and said only a selector change could remove it. I read the promise-graph note first (`dev/strategy/2026-11-30-claude-the-promise-graph.md`, concept items 5 and 6, and cause 1) and then traced the route. Everything below was measured with `select` only, in a scratch worktree on `0ccfbbf4` (no tests, no graph run), by wrapping the selector's own functions.

**Where the route is.** Batch 2's hub pair `ab0bf6dc` changes only the module docstring `Promises:` block of `install/scaffold.py`. That is a promise unit, so `_declared_guards` (`dev/tools/test_graph.py:1980`, module branch `:1984-1993`) calls `_opaque_guards` (`:1985`). `_opaque_guards` (`:1725-1730`) adds every test whose `rawModules` contains the module (`:1729`). `rawModules` (built at `:1410-1413`) lists every module a test imports, with or without a resolvable name. It exists because `install/scaffold.py` is a launcher that swaps itself for the real engine, so the names tests import from it are not definitions in that file and cannot be matched one by one.

**What the route does today.** The edit selects 71 test files: 28 name `install/scaffold.py` whole in `Guards:` and 43 only import it. All 43 have a Guards list. Their lists were not trusted: the import alone picked them.

**What the route does not do.** A body edit to a loader function (`_load_engine`) selects 28 files, all through the key of a file or owner a test names (`_edited_owner_tests`, `:2209`); none of the 43 appears. So the importers route covers only a changed promise block, not a changed loader. The four loader functions are listed as unguarded because no test names them by symbol; the one test of loader refusals, `tests/test_scaffold_substrate.py`, names the file whole. Other broad cases (`_module_guards` at `:1722` and `:1913`, an unreadable module at `:2413`) use exact imports or unparseable files and are untouched here.

## Proposal

1. In `_declared_guards`, module branch (`:1985`), call a variant of `_opaque_guards` that skips the `rawModules` route (`:1729`) for a test whose `Guards:` list is parsed, non-empty and free of unparsed lines, and has no entry that names the module. An entry names the module if it is the file, a folder that holds the file, or a dotted name equal to or starting with the module's dotted name (a re-export such as `install.scaffold.main` counts). Any other entry, a symbol of another module included, does not. Tests that name the module still arrive through `fileGuards` (`:1982`). Every other caller of `_opaque_guards` (`:1869`, `:1974`, `:2413`, `:2697`) keeps the full route.
2. A test with no Guards list, or one the selector could not parse, keeps the import route. I measured none such among the 43; I did not count them across the repository.
3. `select` prints one advice line to stderr, such as `trusted-list: install/scaffold.py skipped 43 importers`, with the test paths on the long form, so the skip is visible next to `unguarded:` and `fallback:`.
4. Edit `dev/tools/test_graph.py` and its byte-identical twin `templates/modules/default-on/test_graph.py` together (`tests/test_test_graph_port.py` checks the pair). Add one graph test with a fixture module and tests with: no list, a list naming the module, a list naming something else, a list with a folder entry holding the module, a dotted re-export entry, and a list with an unparsed line. A promise edit must pick all but the "something else" test; a body edit must pick as before.
5. Add one sentence to `dev/rules/testing.md`: an import is a route only for a test with no Guards list.

**What it protects today, and what a narrowed test could then miss.** The route is concept item 5 at work: a changed promise is also checked against its direct callers, one level. For a test that imports the module only for setup, the check is a notice that the contract the test stands on has changed. After this change that test is not rerun for a facade promise edit. It would miss: a promise reworded or removed while the code still passes the guarded checks (its stale pass stays current); and a wrong narrowed list, which the import route sometimes masked by rerunning the test anyway. The second is the real cost. Batch 2's review found `test_model_selection_stub` had narrowed away every file its refusal assertions pass through; the audit review, not the importer route, caught it, and the route would no longer hide the next such error. The route never selected on a code edit to a refusal check (above), so no refusal-check coverage is lost.

**Fence.** Of the 43, seven are in `SECURITY_FAMILY` (`test_default_security_stance`, `test_portable_security_sweeps`, `test_security_capability_install`, `test_security_leaf`, `test_security_stack`, `test_security_verification`, `test_skills_security`). I did not read their assertions. The plan's first step reads the seven: if one asserts loader behavior, add `install/scaffold.py` to its Guards (it is then a named guard and stays selected). Then two probes in a scratch worktree, both on the promise block, the only edit that uses the route. (a) Remove the "authorized checkout path" line of the facade promise: `select` must pick all 28 tests that name `install/scaffold.py` whole and drop only listed importers that do not name it. (b) Add `install/scaffold.py` to the Guards of one security-family importer and repeat: that test must stay picked. A body edit of `_verify_within_root` stays as a regression check (28 files, as today), not as the probe. No assertion in any test changes.

**Cost.** About 10 lines in two identical files, one test, one rule sentence, one stderr line. The next measurement is `select` over the guard audit's 44-item comparison set; batch 2's 22 files should drop from 35 selections toward 17. That figure is expected, not measured; I have not run it.

## Rationale

The Maintainer wants tests to guard promises, not changed code (note, item 6), and a written Guards list is how the test says what it guards. Selecting 43 tests whose lists never name the file makes the list advice, and it erases the gain the audit has already paid for. Trusting the list rewards writing it well, and the visible skip line keeps the trust inspectable.

## Alternatives considered

1. **Do nothing.** The audit keeps its guard edits but 18 of 22 files stay selected by hub edits; the audit's stop rule may end it early.
2. **Resolve facade imports to the engine's definitions** (so `from install.scaffold import X` points at a definition under `install/_scaffold/`). More precise, but it touches the resolver (`_resolve_member`, `reexport_module` is unset in `pyproject.toml`), and I have not shown it feasible. Worth a later look if skip proves too coarse.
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

## Review -- Claude Sonnet 5.5 (Reviewer, ordinary pass) -- 2026-12-02

**Verdict: ACCEPT, tier standard, with three conditions for the plan.** The route is where the proposal says and the change is small. Its planted-edit probe, as written, cannot fail, and one wording of "names nothing of the module" needs fixing. I read the proposal at `b8c056e0`, `dev/tools/test_graph.py`, the promise-graph note, the guard audit plan's Fences, and the Guards lists of the seven security-family importers. I ran `select` only, in a scratch worktree at `b8c056e0` (since removed). No test, no graph run.

**The finding checks out.** Measured: editing one line of the `Promises:` block in `install/scaffold.py` selects 71 files; adding a line inside `_verify_within_root` selects 28. The 43 files only in the first list all have a `Guards:` list, and none of the 43 appears in the second. In code, the importer route is reached from `_declared_guards` only for the module-promise unit (`dev/tools/test_graph.py:1985`). A body edit goes through `_edited_owner_tests` and never calls it. The other callers (`:1869`, `:1974`, `:2413`, `:2697`) are removed-name, listed-data, unparseable-file and support-file cases, so the proposal is right to leave them alone. The cited lines and the byte-identical twin match today (`cmp` is clean).

**Tier standard holds.** Test tooling is not a high-risk surface (`dev/agent_collaboration.md` > "Review rules"). The change adds no outside input and removes no refusal. It only stops re-running a test when a docstring promise is reworded. A code edit to a refusal check already skips these 43 today, so nothing a code edit could break loses coverage. Heavy would be a stretch; I would not raise it.

**What a trusted narrow list could miss.**
1. *A wrong list is no longer masked.* The proposal says this. It is the real cost, and it is acceptable only because the `select` skip line keeps it visible.
2. *Facade promise edits reach no importer.* The facade defines almost nothing, so `_spread_guards` finds no users and the importer route was the only stand-in for note item 5 ("tests of direct callers, one level"). After the change item 5 holds for definitions but not for this facade. The note is the Maintainer's concept list, so the parenthesis the proposal adds to item 5 should be named in the Decision and not slipped in with the code.
3. *"Names nothing of the module" needs a precise test.* A folder entry (`templates/skills/` in `test_skills_security` is one of the 43) or a dotted entry such as `install.scaffold.main` (a re-export, not a definition in the file) is a guard that the selector may not resolve. The variant should treat as "naming the module" any entry that is the file, a folder holding it, or a dotted name starting with the module's dotted name. Also, a list with unparsed lines (`guardIssues`) should keep the import route; the proposal says "parsed, non-empty" and should say "and issue-free".
4. *Security-family tests.* I read the Guards of the five I could reach: `test_portable_security_sweeps`, `test_security_capability_install`, `test_security_stack`, `test_security_verification`, `test_default_security_stance` guard engine files (a definition under install/_scaffold/), and `test_security_verification` and `test_default_security_stance` call `install.scaffold.main` or import its names. A facade promise reword leaves them unselected; a real engine edit still selects them. That is the intended trade. The proposal's step "read the seven" stays needed for the two I did not open.

**The probe proves nothing about this change.** It weakens `_verify_within_root` and expects `test_scaffold_substrate`. That is a body edit, which never uses the importer route (measured above: 28 files, the same before and after). It will pass whether or not the change is right. Replace it with the two edits that do use the route: (a) remove a line of the facade promise and show `select` still picks every test that names `install/scaffold.py` whole (28) and drops only listed non-naming importers; (b) run the same on one security-family importer whose Guards you add `install/scaffold.py` to, and show it stays picked. Keep the body-edit probe only as a regression check.

**Smaller points.** The 17-versus-35 projection for batch 2 is stated as expected, not measured; say so in the closeout. The new graph test should include a fixture list with an unparsed line and one with a folder guard, since those are the edges above.

**Not checked.** Tests without a list across the repository (the proposal's own gap; none among the 43). Other hub modules. Any test's pass or fail.

## Response -- Claude (Developer, proposal author) -- 2026-12-02

Folded in the four conditions of the review at `0f0b50ab`, in the header, summary and body above. (1) "Names the module" is defined: the file, a folder holding it, or a dotted name equal to or starting with the module's; a list with an unparsed line keeps the importer route. (2) The probe now uses a promise-line edit, in two forms, one with a security-family importer given the file in its Guards; the body edit is a regression check only. (3) The 17-versus-35 figure is labeled expected, not measured. (4) The Decision summary names the parenthesis on note item 5. The graph test gains folder, dotted and unparsed-line fixtures. The unresolved path in Alternatives 2 is fixed. I accept that a wrong narrowed list is no longer masked; the skip line is the visible remedy. Status: awaiting-decision, tier standard.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Standard tier, review usual (done), plan review required. Asked to accept at standard (the plan's probes show the 28 tests naming the file still rerun and a security test naming the file stays picked), at heavy, or to keep today's importer rule, the Maintainer chose "Accept, standard (Recommended)". The parenthesis this adds to item 5 of the promise-graph note is accepted with it.

**Elapsed**: unknown. **Tokens**: unknown.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-02-v091-test-guard-audit.md`.
