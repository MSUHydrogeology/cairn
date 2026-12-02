# Plan: v0.9.1 test guard audit

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-01-claude-v091-test-guard-audit.md)
**Status**: awaiting-plan-review
**Plan review**: required
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/conventions.md

## Build summary

Each test file's `Guards:` list will name only what its tests check, so one edit selects fewer tests, and every guard left whole will carry a written reason.

Terms. A *guard* is a path or symbol in a test's `Guards:` list; an edit to it reruns the test. A *hub* is one of four files many tests guard: `install/scaffold.py` (37 test files), `install/_scaffold/install.py` (36), `install/_scaffold/upgrade.py` (28), `install/_scaffold/config.py` (16). Heavy tier (Maintainer, 2026-12-02, choice (a)): one plan-stage Security Review covers narrowed guards on protected installer tests and owner promise blocks added under `install/`. Board step 4. No assertion in any test changes and no shipped behavior changes.

## What exists

- The rule: `dev/rules/testing.md` ("Link the check to what it guards") already says a guard names a function before a file, never a file the test only copies, and that a whole-file guard needs a `Whole-file guard reasons:` section and an owner promise block. The audit applies it; it adds no rule text unless batch 1 shows a gap.
- The selector: `python -B dev/tools/test_graph.py select BASE HEAD` reads files and runs no test. It is the only measuring tool; nothing new is built.
- Measured by the proposal (read-only `ast` parse, not a repo command): 130 test files under `tests/`, 666 guard entries (397 whole Python files, 130 whole Markdown files, 90 symbols, 42 other data paths, 7 folders); 18 of 125 files with whole guards have the reasons section. The design note found 501 of 528 guard pairs must stay whole, so much of the gain may be dropped path-text guards and written reasons, not narrowing.

## The work

Edited: test-file docstrings (`Guards:` and `Whole-file guard reasons:`), a few owner promise blocks, and at most a few file splits. Doctrine surface: none; `dev/rules/testing.md` changes only if batch 1 shows a gap.

**Step 0, set-up (nothing is edited until it is done).**
- *Roster.* Record the command that lists the graph's own roster of test files (the graph's roster, not a folder: `tests/` has 130, the tree 148, the design note 144) and write the roster and the reasons for any gap into the plan. "Every test file" means that roster.
- *Which side `select` reads.* Check with a known case whether `select BASE HEAD` takes guards from the old tree or the new one; the before-and-after comparison means nothing if it reads the wrong side. Record the answer.
- *Comparison set.* Fix once: the design note's 38 commits (two lock-file edits and one shared test helper selected 36 to 57 files each) plus a stated list of edits to each hub file. Record the list as base and head commit pairs. Batch commits are not in it, since they edit docstrings and would show almost nothing.
- *Baseline.* Run `select` over the set and record files selected per pair. This is the "before".
- *Stale count.* Count, from the same set, how many tests the planned owner promise blocks will make stale (a changed block stales every test that guards it). The Maintainer approves that one count before batch 1, not a larger one at closeout.

**Per test file** (read the test, its fixtures and the guarded file; decide each entry):
1. *Narrow* to the symbol or promise block the test reaches through a public entry.
2. *Keep whole*, with the reason under `Whole-file guard reasons:` and a promise block in the guarded file stating what the test checks. Whole is justified when the test depends on the file's total behavior (it runs the whole installer, or reads every line of a template); "it imports the file" is not a reason.
3. *Drop* an entry for a file the test only copies or names in text.
4. *Add the missing block* to the owner (a `Promises:` list in a docstring, or a `promises:` comment in Markdown) where narrowing needs one. A block states what a caller can rely on, not the test's steps.
A guard left whole is not an error; the audit makes the judgment written and checkable.

**Splitting.** Split a test file only where its tests share no setup, fixture, installed tree or helper and check unrelated promises. Candidates, by size: `tests/test_portable_security_sweeps.py`, `tests/test_upgrade.py`, `tests/test_test_graph_port.py`. The plan lists each split with its reason before it is made; expect few.

**Public promises only.** A test of a private helper (`_name`) goes through the public entry or is removed under the existing rule; it is never kept with a guard on the helper. On an unprotected file, removal takes ordinary review. On a protected file it is inside this plan's Security Review, or is left alone and listed. The named case is `tests/test_module_board_offers.py`, which has no `Guards:` list and imports `_apply_board_offers` and `_insert_board_blocks` from `install/_scaffold/upgrade.py`; the plan lists it with its disposition before batch 1.

**Batches.** About ten test files each. Batch 1 is the files that guard the four hubs (the protected ones); then the rest by fan-in. Before each batch, write the number of selections it should remove from the comparison set. After it, run `select` over the same set and report before and after per pair. **Stop** when a batch removes under a fifth of its stated number, and record the remainder as not worth doing.

**Fences.** A narrowed guard on a protected test stays at least as wide as the surface the test refuses on. Tests in `tests/security_manifest.py` change no assertion. A hash-pinned or protected owner file that needs a block is named in the plan and waits for the Security Review, not edited ahead of it. An owner with no guard is recorded as an unguarded promise in the closeout (advice only).

**One graph refresh with step 3.** The [step 3 proposal](../proposals/archive/2026-12-01-claude-v091-graph-fixes.md) (graph fixes) changes every saved key once, so every result is stale once. Neither plan refreshes the store alone: the refresh runs once, on each host, after the later plan's last edit, and each closeout names it.

## Scope check

The same as the proposal, tier heavy by the Maintainer's 2026-12-02 choice (a) ("Heavy, one Security Review"). No scope delta.

## Shown working

- No test runs per batch; `select` over the fixed set shows the removal, and the prose gates check the edited documents.
- Known-positive for any negative search ("no test guards this file"): run it first on a file known to be guarded.
- At the end: the selector's graph run of the test files the plan edited, on the hosts available, with the Maintainer's approval of the exact file count and host first; I expect more than ten across batches, so the file list is asked for per batch. Plain `pytest` over ten files is never run.
- `python tests/check_cairn.py` and `python dev/tools/claim_check.py` on each edited document.

Signals the audit is wrong: a narrowed test that later fails when an edit outside its new guards should have reran it (investigate the guard); a batch that removes little; a block written to fit a test, not a caller; a split that copies a fixture.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Pending: the plan-stage Security Review (heavy tier).

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Pending.
