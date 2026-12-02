# v0.9.1 test guard audit: narrow each test's guards to the promises it checks

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Go through every Cairn test file's `Guards:` list and treat each entry as too broad until the test and the promise it checks justify it: replace a whole-file or folder guard with the promise blocks or functions the test really exercises, give any file that stays guarded whole a promise block and a reason, and split a test file only where its tests share no setup and check unrelated promises. Tests and guards name public promises only. The aim is that one edit selects few tests; the audit changes no test's assertions and no shipped behavior. It is done in batches, with a rule to stop when a batch stops paying.

## Context

The Maintainer (2026-12-01) ordered step 4 of the v0.9.1 board. The [promise-graph note](../strategy/2026-11-30-claude-the-promise-graph.md) records why this is needed: Cairn's tests guard files, so one edit selects many tests (two lock-file edits and one shared helper selected 36 to 57 test files each), and a store that is hard to fill stays empty. The note also warns that its table found most of Cairn's guard pairs "must stay whole" because the tests are end-to-end installer runs. This proposal takes both statements seriously: narrow where the test does not need the whole file, and keep whole where it does, with a stated reason.

## Proposal

**What I measured** (read-only parse of each test module's docstring on `0.9.1-dev` at `8e5f6199`, Mac, Python 3.12 `ast`; no graph and no pytest run; a script of mine, not a repo tool). There are 130 test files and 666 guard entries; one file (`tests/test_module_board_offers.py`) has no `Guards:` list my parse could read. By kind: 397 name a Python file whole (95 distinct files), 130 name a Markdown file whole (62 distinct), 90 name a symbol, 42 name another data path, 7 name a folder. 95 test files name no symbol at all. The median file has 4 entries; the largest are `tests/test_reference_scripts.py` (43), `tests/test_review_stance_in_shipped_files.py` (16) and `tests/test_security_stack.py` and `tests/security/test_git_read_routes.py` (15 each). Four files take most of the fan-in: `install/scaffold.py` is guarded by 37 test files, `install/_scaffold/install.py` by 36, `install/_scaffold/upgrade.py` by 28, and `install/_scaffold/config.py` by 16. Of the 95 whole-guarded Python files, 87 have a module `Promises:` block and 8 do not (the check for the block was a docstring match, so a block outside the module docstring would show as missing). Of the 125 test files with whole-file entries, only 18 carry a `Whole-file guard reasons:` section, although the rule in `dev/rules/testing.md` asks for one. I did not measure how many tests would stop being selected after the audit; that is what the first batch measures.

**The method, per test file.** Read its test, its fixtures and the file it guards; then for each guard entry decide one of four outcomes:

1. **Narrow** to the symbol or promise block the test calls through a public entry (for `install/_scaffold/install.py`, the function the installer test drives, as the 90 existing symbol guards already do).
2. **Keep whole**, with the reason written under `Whole-file guard reasons:` and a promise block in the guarded file that states what the test checks. A whole guard is justified only when the test depends on the file's total behavior, such as a test that runs the entire installer or reads every line of a template. "It imports the file" is not a reason.
3. **Drop** an entry for a file the test only copies or names in text (rule already in `dev/rules/testing.md`: "never a file it only copies").
4. **Name the missing block.** Where narrowing needs a promise block that does not exist yet, add it to the owner file (a docstring `Promises:` list, or a `promises:` comment in Markdown). A new block states a promise a caller can rely on, not the test's steps.

A guard that is not narrowed is not an error. The test is the author's judgment; the audit's job is to make that judgment explicit and checkable.

**Splitting.** Split a test file only where its tests share no setup and check unrelated promises, so that an edit to one promise no longer reruns the other. A shared fixture, a shared installed tree or a shared helper means no split. I expect few splits, among the 3,000-line files first (`tests/test_portable_security_sweeps.py`, `tests/test_upgrade.py`, `tests/test_test_graph_port.py`); the plan lists each one with its reason before doing it.

**Public promises only.** A test and a guard name a public promise: a public function, a refusal, a CLI result, a shipped file's contract. A test of a private helper (`_name`) is rewritten to go through the public entry, or removed under the existing rule against private-helper tests, never kept with a guard on the helper. The audit adds no new tests; where it finds an owner with no guard, it records it in the plan closeout as an unguarded promise (advice only, as the note's item 9 says).

**Order and stopping.** The plan works in batches of about ten test files, starting with the files that guard the four high-fan-in sources above, since each narrowing there removes the most selections. After each batch it measures the effect with `python -B dev/tools/test_graph.py select BASE HEAD` over the batch's own commits, which reads files and runs no test, and reports selected files per commit before and after. It stops when a batch removes fewer than a fifth of the selections it was expected to, and records the rest as not worth doing. Security tests (those listed in `tests/security_manifest.py`) are audited like the others, because narrowing a guard cuts no check; but no assertion in them is edited, and a guard on a promise in a security-surface file stays at least as wide as the surface the test refuses on. If a batch would need to edit a security test's assertions, it stops for a Security Review.

**What could go wrong.** A narrowed guard misses an edit that does break the test; the test then stays green until someone reruns it. The note's rule 6 and the release's full graph run on each host are the backstop: a fresh failure that contradicts a green result is a miss, to be investigated as a wrong guard. A reasoned `Whole-file guard reasons:` is cheap insurance where the end-to-end installer tests need it. Another risk is that adding promise blocks to owners (item 4) edits shipped files, so each such file is a shipped change and takes the usual edit rules; for hash-pinned or protected files, the plan names them and stops for review.

**Continuing burden.** Fewer selected tests per edit, so lower run cost; every kept whole-file guard carries a written reason, so the next author sees why. No new tool, option or rule: the work is edits to test docstrings, a few owner promise blocks, and at most a few file splits.

## Rationale

The graph's design assumes a guard names what a test checks. In Cairn most guards name files, so a small edit reruns a large share of the suite and the store stays unfilled (the note's causes 1 and 5). The Maintainer chose the audit over a broader fix; it also reuses promises already declared instead of inventing a structure.

## Alternatives considered

Do nothing: selections stay broad, as measured in the note. Narrow mechanically by a script: guesses what a test checks; the note found the guard sets cannot be derived from imports in a repository with no package folder. Leave the end-to-end installer tests whole and audit the rest: this is the likely outcome for some files, but deciding it test by test is the audit. Split every large test file: splitting a file that shares setup costs more than it saves. Change how path text counts as a guard: the note puts that after a measurement on the other repository; it is not part of this step.

## Documentation / doctrine surface

`dev/rules/testing.md` may gain one sentence that a guarded-whole file carries the reason beside the list (already present); I propose no new rule text unless the first batch shows a gap. No doctrine under `docs/methodology/` changes. Promise blocks added to owners are in those owners. Doc tier home: deliberation in `dev/`; the graph's description stays in the module page.

## Evidence / verification plan

Measured, as above; the figures come from my parse and are not reproduced by a repo command, so the plan's first step is to make them with a checked-in or recorded command. Not measured: how many selections each narrowing removes; the number of files that must stay whole. Checks: after each batch, `select` over the batch commits (no tests run) and the claim, link and prose gates on edited prose; the plan closes with the selector's graph run of the test files it edited, on the hosts available, approved by the Maintainer by exact file count (this audit edits many files, so I expect to ask for more than ten across batches, per file list). No scientific result is touched, so no expected-value check applies. A negative search in the audit (a file no test guards) is checked against a known guarded file first.

## Signals the change is wrong

A narrowed test that fails later when an edit outside its new guards should have reran it; a batch that removes few selections; a promise block written to fit a test instead of a caller; a split that duplicates a fixture.

## Scope delta

None; the board row's content is carried whole.
