# Rewrite every guard to follow the current guard rule

**Author**: Claude Opus 5.5 (claude-e4f56026)
**Status**: awaiting-review
**Proposed tier**: standard, with one Security Review of the protected-test batch
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Every `Guards:` list in Cairn's own tests is rewritten to follow the guard rule now in `dev/rules/testing.md` > "Link the check to what it guards". The work runs overnight on 2026-12-12, by agents, through the usual plan, reviews, closeout and archive.

- **Scope.** All 165 Python test files under `tests/`, module-level and per-test lists alike. Each guard line is kept only if it names what the test checks: a function whose own behavior an assertion depends on, a table whose row the test checks, or a file the test reads as data, runs as a program or loads by path, with a fitting whole-file label. Setup-only and read-back-only guards are removed. A checked function the list does not name is added.
- **Not in scope.** The rule text, the selector code and the 45 reference-model test files in other languages. The reference model's second plan rewrites those under the same rule when it gives each test function its own guards.
- **Undecided links stay.** A link the agent cannot decide from the test's assertions keeps its guard and is listed in the closeout.
- **One graph run.** The Maintainer approves running, once, every test file left out of date when the pass and today's other landed work are done, whatever that count is. Today it is 150 files at `2fc81e472`; after the pass it may be most of the graph's files. Failures are fixed or reported in the closeout. No second whole run.

Proposed paths: none new.

## Context

The Maintainer, 2026-12-12: "What I want is for all guards to be written following our current rules. I need to go to bed, but I want that done overnight."

The first pass, [the guard proposal](archive/2026-12-12-claude-guard-what-tests-check.md), audited only the 19 functions guarded by more than ten test files: 422 links, of which 258 were setup only. It settled the rule and cut those 19 functions' selection from 350 test files to 179. It closed with "Remaining: none", but the other guards were never audited. Measured at `ae76a1401` from module-level lists: 1,837 guard lines in 165 test files name 1,007 names; 6 names are still guarded by more than ten files and 48 by six to ten. Nearly all were written under the old "uses directly" rule. A read-only audit of the names guarded by six or more files, plus the first pass's 28 undecided links, started late on 2026-12-12; the plan uses its list.

## Proposal

1. **Plan.** One plan, reviewed internally. It splits the 165 files into batches by folder, names who does what, and sets the landing order with the two implementations running now (function-promise readers; protect the selection rules), which edit some of the same test files.
2. **Pass.** For each test file an agent reads the assertions, applies the rule, and edits only the `Guards:` lists and `Whole-file guard reasons:` lines. No test code changes. Work happens in a worktree and lands on `0.11.1-dev` by explicit paths.
3. **Security Review.** The protected test files the pass edits get one Security Review as a batch, as the first pass did. A guard whose removal would let a security check stop rerunning for a change to the code it checks is restored.
4. **Run.** After the pass and the two implementations land, run the out-of-date set once (Decision item above).
5. **Code review, closeout, archive.** The closeout records the before-and-after guard lines, the six-or-more counts, the undecided list and the run result.

## Rationale

The rule only helps if the guards follow it. Guards written for setup make an installer edit rerun tests that do not check the installer, and they claim coverage those tests do not give. One whole pass now costs less than finding the rest one function at a time.

## Alternatives considered

- **Only names guarded by six or more files.** Cheaper, but leaves most guard lines unchecked, which is not what the Maintainer asked.
- **Include the reference-model tests now.** Their guards change shape in the reference model's second plan; rewriting them twice wastes the work.

## Documentation / doctrine surface

None. `CHANGELOG.md` gets one line at closeout.

## Evidence / verification plan

The audit list per link, the Security Review, the one graph run with its interpreter (the project interpreter from `local-env.json`), and `select` counts for the 54 most-guarded names before and after.

## Signals the change is wrong

A test stops rerunning for a change to the code it checks and a later bug ships through it; or reviewers disagree on many links, meaning reading cannot apply the rule.
