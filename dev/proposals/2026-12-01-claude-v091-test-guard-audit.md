# v0.9.1 test guard audit: narrow each test's guards to the promises it checks

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy (Maintainer, 2026-12-02: choice (a))
**Plan review**: required
**Opened**: 2026-12-01
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Decision summary

Go through every Cairn test file's `Guards:` list and treat each entry as too broad until the test and the promise it checks justify it: replace a whole-file or folder guard with the promise blocks or functions the test really exercises, give any file that stays guarded whole a promise block and a reason, and split a test file only where its tests share no setup and check unrelated promises. Tests and guards name public promises only. The aim is that one edit selects few tests; the audit changes no test's assertions and no shipped behavior. The gain may come mostly from dropping path-text guards and writing reasons, not from narrowing: the design note found 501 of 528 guard pairs must stay whole, and the hub files may mostly stay whole. It is done in batches, with a rule to stop when a batch stops paying.

## Context

The Maintainer (2026-12-01) ordered step 4 of the v0.9.1 board. The [promise-graph note](../strategy/2026-11-30-claude-the-promise-graph.md) records why this is needed: Cairn's tests guard files, so one edit selects many tests (two lock-file edits and one shared helper selected 36 to 57 test files each), and a store that is hard to fill stays empty. The note also warns that its table found most of Cairn's guard pairs "must stay whole" because the tests are end-to-end installer runs. This proposal takes both statements seriously: narrow where the test does not need the whole file, and keep whole where it does, with a stated reason.

## Question for the Maintainer

The first batch starts at the files that guard `install/scaffold.py` and `install/_scaffold/`, which are protected surfaces; `dev/rules/protected-surfaces.md` allows cutting those tests' guards, and editing those files, only through a Security Review. Choose one:

- **(a) Heavy tier, one plan-stage Security Review** that covers narrowing guards on those tests and adding owner promise blocks in `install/`. **I recommend (a).** The hub files are where the audit pays most (37, 36, 28 and 16 test files each); fencing them out would leave the audit to the files where the gain is smallest. A narrowed guard on an installer test is the change that could hide an installer regression, so one independent look at the plan's list is proportionate.
- **(b) Standard tier, fence them out.** Batches exclude the protected tests and all edits under `install/`; a named follow-up returns to them when the Maintainer asks.

## Proposal

**Roster.** The audit covers the graph's own roster of test files, not a folder. My parse read `tests/**/test_*.py` only (130 files); the tree has 148 `test_*.py` files, and the graph-run tests `dev/tools/test_graph*.py` and `test_coupling.py` carry guards too. The design note counted 144 files and 760 entries on 2026-11-30. The plan's first step reconciles these with a recorded command (in the plan, not a new tool) and states the roster; "every" means that roster.

**What I measured** (read-only parse of each test module's docstring on `0.9.1-dev` at `8e5f6199`, Mac, Python 3.12 `ast`; no graph and no pytest run; a script of mine, not a repo tool). There are 130 test files and 666 guard entries; one file (`tests/test_module_board_offers.py`) has no `Guards:` list my parse could read. By kind: 397 name a Python file whole (95 distinct files), 130 name a Markdown file whole (62 distinct), 90 name a symbol, 42 name another data path, 7 name a folder. 95 test files name no symbol at all. The median file has 4 entries; the largest are `tests/test_reference_scripts.py` (43), `tests/test_review_stance_in_shipped_files.py` (16) and `tests/test_security_stack.py` and `tests/security/test_git_read_routes.py` (15 each). Four files take most of the fan-in: `install/scaffold.py` is guarded by 37 test files, `install/_scaffold/install.py` by 36, `install/_scaffold/upgrade.py` by 28, and `install/_scaffold/config.py` by 16. Of the 95 whole-guarded Python files, 87 have a module `Promises:` block and 8 do not (the check for the block was a docstring match, so a block outside the module docstring would show as missing). Of the 125 test files with whole-file entries, only 18 carry a `Whole-file guard reasons:` section, although the rule in `dev/rules/testing.md` asks for one. I did not measure how many tests would stop being selected after the audit; that is what the first batch measures.

**The method, per test file.** Read its test, its fixtures and the file it guards; then for each guard entry decide one of four outcomes:

1. **Narrow** to the symbol or promise block the test calls through a public entry (for `install/_scaffold/install.py`, the function the installer test drives, as the 90 existing symbol guards already do).
2. **Keep whole**, with the reason written under `Whole-file guard reasons:` and a promise block in the guarded file that states what the test checks. A whole guard is justified only when the test depends on the file's total behavior, such as a test that runs the entire installer or reads every line of a template. "It imports the file" is not a reason.
3. **Drop** an entry for a file the test only copies or names in text (rule already in `dev/rules/testing.md`: "never a file it only copies").
4. **Name the missing block.** Where narrowing needs a promise block that does not exist yet, add it to the owner file (a docstring `Promises:` list, or a `promises:` comment in Markdown). A new block states a promise a caller can rely on, not the test's steps.

A guard that is not narrowed is not an error. The test is the author's judgment; the audit's job is to make that judgment explicit and checkable.

**Splitting.** Split a test file only where its tests share no setup and check unrelated promises, so that an edit to one promise no longer reruns the other. A shared fixture, a shared installed tree or a shared helper means no split. I expect few splits, among the 3,000-line files first (`tests/test_portable_security_sweeps.py`, `tests/test_upgrade.py`, `tests/test_test_graph_port.py`); the plan lists each one with its reason before doing it.

**Public promises only.** A test and a guard name a public promise: a public function, a refusal, a CLI result, a shipped file's contract. A test of a private helper (`_name`) is rewritten to go through the public entry, or removed under the existing rule against private-helper tests, never kept with a guard on the helper. Removing one on an unprotected file takes ordinary review; removing one on a protected surface takes the Security Review route in the Question above, or is left alone under (b). The named case is `tests/test_module_board_offers.py`, which has no `Guards:` list and imports `_apply_board_offers` and `_insert_board_blocks` from `install/_scaffold/upgrade.py`, a protected file. The audit adds no new tests; where it finds an owner with no guard, it records it in the plan closeout as an unguarded promise (advice only, as the note's item 9 says).

**Order and measuring.** The plan works in batches of about ten test files, starting with the files that guard the four high-fan-in sources above. Before batch 1 it fixes one comparison set: the design note's 38 commits (two lock-file edits and one shared helper selected 36 to 57 files each) plus a stated list of edits to the four hub files. After each batch it reports `python -B dev/tools/test_graph.py select BASE HEAD` per commit of that same set, before and after; `select` reads files and runs no test. A batch's own commits edit test docstrings and would show almost nothing, so they are not the set. The plan first checks which side (old or new tree) `select` reads guards from, using a known case, since the comparison means nothing if it reads the wrong side. Before each batch the plan writes the number of selections it expects to remove, from that set; it stops when a batch removes under a fifth of that number and records the rest as not worth doing.

**Stale count.** A changed promise block makes every test that guards that owner stale (design note, item 5). Before batch 1 the plan counts, from the same comparison set, how many tests the planned owner blocks will make stale, so the Maintainer approves one file count up front, not a large one at closeout.

**One graph refresh with step 3.** The [step 3 proposal](2026-12-01-claude-v091-graph-fixes.md) item 5 changes every saved key once, so every result is stale once. This audit also stales results. The two share one refresh: neither plan refreshes the store on its own; the refresh runs once, on each host, after the later of the two plans' last edits, and each plan's closeout names it. If step 4 lands first, step 3's key change adds no second run. Tests listed in `tests/security_manifest.py`, and tests of protected surfaces, are handled as the Question above decides. Under either choice no assertion in them is edited, and a guard on a promise in a security-surface file stays at least as wide as the surface the test refuses on.

**What could go wrong.** A narrowed guard misses an edit that does break the test; the test then stays green until someone reruns it. The note's rule 6 and the release's full graph run on each host are the backstop: a fresh failure that contradicts a green result is a miss, to be investigated as a wrong guard. A reasoned `Whole-file guard reasons:` is cheap insurance where the end-to-end installer tests need it. Another risk is that adding promise blocks to owners (item 4) edits shipped files, so each such file is a shipped change and takes the usual edit rules; for hash-pinned or protected files, the plan names them and stops for review.

**Continuing burden.** Fewer selected tests per edit, so lower run cost; every kept whole-file guard carries a written reason, so the next author sees why. No new tool, option or rule: the work is edits to test docstrings, a few owner promise blocks, and at most a few file splits. Owner blocks added under `install/` are covered by the Question above.

## Rationale

The graph's design assumes a guard names what a test checks. In Cairn most guards name files, so a small edit reruns a large share of the suite and the store stays unfilled (the note's causes 1 and 5). The Maintainer chose the audit over a broader fix; it also reuses promises already declared instead of inventing a structure.

## Alternatives considered

Do nothing: selections stay broad, as measured in the note. Narrow mechanically by a script: guesses what a test checks; the note found the guard sets cannot be derived from imports in a repository with no package folder. Leave the end-to-end installer tests whole and audit the rest: this is the likely outcome for some files, but deciding it test by test is the audit. Split every large test file: splitting a file that shares setup costs more than it saves. Change how path text counts as a guard: the note puts that after a measurement on the other repository; it is not part of this step.

## Documentation / doctrine surface

`dev/rules/testing.md` may gain one sentence that a guarded-whole file carries the reason beside the list (already present); I propose no new rule text unless the first batch shows a gap. No doctrine under `docs/methodology/` changes. Promise blocks added to owners are in those owners. Doc tier home: deliberation in `dev/`; the graph's description stays in the module page.

## Evidence / verification plan

Measured, as above; the figures come from my parse and are not reproduced by a repo command, so the plan's first step is to make them with a checked-in or recorded command. Not measured: how many selections each narrowing removes; the number of files that must stay whole. Checks: after each batch, `select` over the fixed comparison set (no tests run) and the claim, link and prose gates on edited prose; the plan closes with the selector's graph run of the test files it edited, on the hosts available, approved by the Maintainer by exact file count (this audit edits many files, so I expect to ask for more than ten across batches, per file list). No scientific result is touched, so no expected-value check applies. A negative search in the audit (a file no test guards) is checked against a known guarded file first.

## Signals the change is wrong

A narrowed test that fails later when an edit outside its new guards should have reran it; a batch that removes few selections; a promise block written to fit a test instead of a caller; a split that duplicates a fixture.

## Scope delta

None; the board row's content is carried whole.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-01

**Verdict**: REVISE. The direction (narrow guards, keep whole with a reason) is taken as given and fits the Maintainer's 2026-12-01 board row. Two gaps would send the plan back: the first batch lands on protected surfaces without the review route the rules require, and the measurement cannot show what the proposal says it shows. I read the tree at `147f47ab`. I ran no test and no graph. I ran one read-only `ast` parse of `tests/**/test_*.py` (system Python 3.12, `-I`). It reproduced the proposal's counts: 130 files, 666 entries, one file with no list, and fan-in of 37, 36, 28 and 16 for the four hub files. I did not re-check the 87 of 95 and 18 of 125 counts.

**Findings** (evidence, then fix)

1. **The first batch cuts guards on protected surfaces, and the tier does not say so.** `dev/rules/protected-surfaces.md` lists `install/scaffold.py` and `install/_scaffold/` as high risk and says tests of those surfaces, the security-family files in `tests/security_manifest.py`, and tests a release document or `install/SAFETY.md` names are exempt from the promise-only cut: "Cut only through a Security Review". `dev/rules/testing.md` last line says the same for cutting an existing guard. The proposal starts with the four files that guard those four sources, so most of batch 1 narrows guards on tests of high-risk surfaces. It orders a Security Review only "if a batch would need to edit a security test's assertions". Adding a `Promises:` block to an `install/_scaffold/` module is also an edit to an engine file, which the same rule calls a Security Review matter even at one line (the cheap-defect carve-out in "Working tree and commits" does not cover it). Fix, either one: (a) set `Proposed tier: heavy` with the one plan-stage Security Review, and say it covers narrowing on those tests and the owner blocks in `install/`; or (b) fence the plan so batches 1 onward exclude the protected tests and the `install/` owner edits, and leave them to a named follow-up for the Maintainer. Say which; the Maintainer picks (a) or (b) at the Decision. A narrowed guard on those tests is the change that could hide a regression in the installer.
2. **The measurement does not measure fan-in.** The proposal runs `test_graph.py select BASE HEAD` "over the batch's own commits" and reports selected files per commit before and after. Those commits edit test docstrings, not `install/scaffold.py`; per the design note (item 5) a changed guard list refreshes that one test, so `select` over them shows nearly nothing. The effect the note measured is what an edit to a hub file selects. Fix: fix the comparison set before batch 1, for example the note's 38 commits (two lock edits and one helper selected 36 to 57 files) or a stated list of hub-file edits, and report selections per commit for that same set before and after each batch. Also state whether `select` reads guards at BASE or HEAD; I did not check, and the comparison is meaningless if it reads the wrong side. The stopping rule ("fewer than a fifth of the selections it was expected to") has no stated expectation; write the expected number per batch from that set before the batch starts, or the rule cannot fire.
3. **Scope is not the same population as the note's.** The proposal says "every Cairn test file" and counts 130 files and 666 entries; the note, measured 2026-11-30, says 144 files and 760 entries. The tree has 148 `test_*.py` files; `dev/tools/test_graph*.py` and `test_coupling.py` are graph-run tests too, and two outside `tests/` carry a `Guards:` list. Fix: state the roster the audit covers (the graph's roster, not a folder) and the reason for any gap against 144, so "every" is checkable. The first plan step should also record how the figures are reproduced; I suggest a recorded command in the plan, not a checked-in script, which keeps the "no new tool" line true.
4. **"Remove private-helper tests" is a cut with its own route, and the proposal's own example is one.** `tests/test_module_board_offers.py` has no `Guards:` list and imports `_apply_board_offers` and `_insert_board_blocks` from `install/_scaffold/upgrade.py`; the proposal's rule would rewrite or remove it. That test touches a protected surface (finding 1), so its removal goes through a Security Review; a private-helper test of an unprotected file takes ordinary review. Fix: add one sentence to "Public promises only" stating that split, and list this file as the named case.
5. **Owner promise blocks make their guards stale.** The note (item 5) says a changed promise block makes its guards stale. So each block added under method step 4 turns every test guarding that owner stale, and the audit's closing graph run grows with it. The proposal asks for approval by file count at the end; say before batch 1 how many tests the planned blocks will make stale, so the Maintainer is not asked for a large count at closeout. This is the same figure the finding 2 comparison set can give.
6. **Header.** `Plan review: required(Internal)`: finding 8 of the upgrade-path review (`2026-12-01-claude-v091-upgrade-path-fixes.md`) records "Internal" as retired vocabulary under the one-review rule. Fix: `required` with the tier you pick after finding 1.

**Observation, not a finding**: the note found 501 of 528 guard pairs must stay whole. The proposal allows that outcome, but it does not say what saving it expects, and the hubs may mostly stay whole. If so, the gain comes from dropping path-text guards and from writing reasons, not from narrowing; say that in the Decision summary so the Maintainer weighs the work against it.

**Checks I did not run:** any test or graph run, `claim_check` on the proposal, the 87-of-95 and 18-of-125 counts, and what `select` reads for guards.

## Response -- Claude Sonnet 5.5 (Developer) -- 2026-12-01

All six findings accepted and folded in above.

1. **Protected surfaces.** Added a Question for the Maintainer: (a) heavy with one plan-stage Security Review, or (b) standard with those tests and `install/` edits fenced out. I recommend (a) because the hubs are where the gain is. Header tier set to heavy as the recommendation; the Maintainer's Decision sets it.
2. **Measurement.** Replaced with a fixed comparison set (the note's 38 commits plus hub-file edits), the same set before and after each batch, a check of which tree `select` reads guards from, and an expected removal written before each batch so the stop rule can fire. I have not checked the guard side myself; `select_tests(oldTree, newTree, ...)` takes both, so the plan checks it with a known case.
3. **Roster.** Stated that the graph's roster governs; the plan reconciles 130, 148 and 144 with a recorded command, not a new tool.
4. **Private-helper removal.** Added the split by protected or not, and named `tests/test_module_board_offers.py` as the case.
5. **Stale count.** The plan counts the tests the owner blocks make stale before batch 1. I also coordinated with step 3: one shared graph refresh after the later plan's last edit. I did not edit the step 3 file; its author should add the same sentence to its documentation or verification section.
6. **Header.** `Plan review: required`.

Observation taken: the Decision summary now says the gain may come from dropping path-text guards and writing reasons rather than narrowing.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-02

**ACCEPTED.** Asked the Question for the Maintainer, the Maintainer chose "(a) Heavy, one Security Review (Recommended)": heavy tier, review usual (done), one Security Review at the plan stage covering narrowed guards on protected installer tests and owner promise blocks added under `install/`.

**Elapsed**: unknown. **Tokens**: unknown.
