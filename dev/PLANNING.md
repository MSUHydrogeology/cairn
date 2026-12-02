# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.9.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.0) on 2026-12-01, DOI [10.5281/zenodo.24734513](https://doi.org/10.5281/zenodo.24734513), with its installable ZIP. Next is the v0.9.1 rollup, then v0.10, opening with the Consumer's post-tag pass.
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

## Waiting on you

- Nothing waiting.

## v0.9: shipped

v0.9.0 was tagged on `fe661f18` and published on 2026-12-01: green graphs on Mac, Linux and Windows, clean Bandit and secrets scans, and a verified ZIP (closed [#94](https://github.com/MSUHydrogeology/cairn/issues/94)). Its 68 items' records are in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.9.1: the order of work

A rollup patch release: every problem the three adopter projects meet while upgrading to 0.9.0 goes in (Maintainer, 2026-12-01). Two projects have reported, in #107; the third has not yet. Each row needs triage: a defect repair, or a proposal.

| Item | Next | Record |
|---|---|---|
| Stale intent hooks block the upgrade's own preparation commits | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 1 |
| The ordinary provenance route still asks for the release commit ID | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 2 |
| `test_graph.py init` assumes a top-level `tests/` folder | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 3 |
| Promise comments trip the content scan | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 4 |
| Citations of a moved rule keep resolving after the merge | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 5 |
| `upgrade --plan` and `--stage` cut file lists short with no option for the full list | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 6 |
| The module inventory keeps retired modules after the upgrade | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 7 |
| Filled slots keep the old documentation-plan path | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 8 |
| A claim on a folder does not cover the files in it | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 9 |
| A pre-0.9 `.claude/skills` symlink has no migration path | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 10 |
| An ambiguous `Guards:` name reads as a changed definition forever | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 11 |
| A crashed xdist worker throws away the whole run | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 12 |
| A board from an earlier graph reads as empty, with no reason | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 13 |
| Document `tests/board_accepted.txt` for platform-only test files until plan 2 ships | triage | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 14 |

## Parked: the big picture

Kept until the Maintainer picks them up; none is authorized work. Detail: long board, "Parked: the big picture".

- The tightening must remove more than the defect arc added; nobody counts that yet.
- The meter's place: keep it and make it earn it. Does he read its totals?
- How heavy the supporting scripts are: about 62,000 lines outside the tests (2026-11-21).
- Cost data and how the work is run: [historical cost snapshot](release/README.md#historical-snapshot) (`agent-step-costs.md`).

## v0.10

Focus: code architecture (Maintainer, 2026-12-01). First, the Consumer's post-tag pass, which now also removes archived plans no live document names ([module](modules/consumer.md)).

- Remove lifecycle citations from shipped files, code and tests (about 60 shipped and 45 test files: dated proposal or plan names, and labels such as "Chunk F" or "Stage N"), per `dev/rules/conventions.md` (Maintainer, 2026-12-01).
- Move `release/` (the release procedure and its scripts) into `dev/release/`, and the records now there into an evidence folder inside it, so how Cairn releases and what releasing produced live together (Maintainer, 2026-12-01).
- Find the repository root by a marker ([#90](https://github.com/MSUHydrogeology/cairn/issues/90)) and repoint live links when archiving ([#91](https://github.com/MSUHydrogeology/cairn/issues/91), part 3: `archive.py` shipped in v0.9 does this, but also edits archived files, which the issue asked it not to). [Release decision](proposals/archive/2026-11-20-claude-v09-defect-arc.md).
- Code architecture, one strategy note first: what the `architecture-review` module, the code-evolution map, the layout page and promise blocks are each for, and what a trial on a real project should show. Then move the architecture review into `dev/measurement/`: [proposal](proposals/2026-12-01-claude-move-architecture-review-to-measurement.md), revising after its review.
- Audit every test's guards, assuming each is too broad until its test and purpose justify it: narrow whole-file and folder guards to the promise blocks or functions the test checks (Maintainer, 2026-12-01). Broad guards are what make graph selection broad. Narrow guards first; split a test file only where its tests share no setup and check unrelated promises, so that no setup or helper is duplicated (Maintainer, 2026-12-01). Private functions carry no promises, so they are not tested after development; tests and their guards name public promises (Maintainer). Hash Python files for keys with comments and blank lines removed, so a comment-only edit reruns nothing. Delete the dead graph functions `guard_history_may_overlap` and `write_blob` (and the tests that call `write_blob`), then drop them from `tests/quality_gate_unused_def_whitelist.py`. [Design note](strategy/2026-11-30-claude-the-promise-graph.md).
- Give tests generous time limits, so a busy machine cannot fail them (Maintainer, 2026-12-01). On 2026-12-01, with all three hosts sharing the Mac's 14 cores, two Windows files failed on time and passed when rerun alone: `tests/security/test_git_read.py` passes `timeout=3` to a check that is not about timing, and `tests/test_upgrade.py` runs v0.7 code that gives `git --version` 10 seconds. Where a test does not check a time limit, set a generous one; where old code fixes it, rerun rather than fail the host.
- The graph must work with platform-specific tests (Maintainer, 2026-12-01). Today a file that skips itself on one operating system shows as a gap in `certify` there until `tests/board_accepted.txt` names it, and the host roster cannot help: it runs every file on macOS and trims only Linux and Windows. Plan 2 of the modflow_tools graph features does this: leave out a test file whose own module-level skip mark skips it on this platform, and list the left-out paths in `certify`. Accepted as choice 4(a), heavy tier, with the Security Review's stricter recognizer; it was waiting on the roster plan, now archived. modflow_tools needs it on 0.9.0 for two Windows-only files (modflow_tools, 2026-12-01). Then document, where adopters read about the graph, how a platform-specific test is handled: the skip mark, `board_accepted.txt` for anything the mark cannot express, and what the host roster does and does not do. [Proposal item 4](proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md), [plan 1's pointer](plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md#plan-2-item-4-pointer-not-a-chunk).
- A layout page for each project's code, built after the trial: [proposal](proposals/archive/2026-11-20-claude-code-layout-page.md). The [trial](plans/2026-11-20-layout-page-trial.md) is parked here (2026-12-01): its draft, tasks and key are not on the Mac, so it needs a new draft, and the Maintainer's correction check moves with it.
- Turn architecture findings into verified improvements. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#architecture-improvement).
- Clarify what Cairn adds, what it installs, and how to try it, including one page on what a project needs at each size. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#adopter-documentation).
- Offers when something passes its budget. Session start already offers the rules module once `dev/rules/` passes a word count. Add the same offer for three more budgets a tool can read from the project: the test run's time, the rule text one kind of task reads, and the review commits on one plan. Add one at a time and record whether each offer was taken. [Source](strategy/archive/2026-11-19-claude-v08-strategic-review.md#4-controls-that-report).
- Outside adopter interview and testimonial: [strategy note](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial: long board, "Outside correctness trial".
- A release module for adopters that ship software: [#82](https://github.com/MSUHydrogeology/cairn/issues/82), [#83](https://github.com/MSUHydrogeology/cairn/issues/83); it reuses step 6's keep list.
- Test the Consumer end to end on rules and test removals across current models, checking adherence, retained promises, outcome quality, and effort. Then decide whether to ship it as an optional adopter module. [Prototype decision](proposals/archive/2026-11-27-codex-consumer-prototype.md), [pilot](plans/archive/2026-11-25-consumer-rule-trial-pilot.md).
- Scientific-software dimensions and governance: [#19](https://github.com/MSUHydrogeology/cairn/issues/19).
- A cooperative budget guard and unattended loop: [proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md).
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84). Moved from v0.9 step 3 by the Maintainer, 2026-11-30.
- Look up known vulnerabilities in conda-forge packages (Basilisk): [proposal](proposals/2026-11-28-codex-basilisk-conda-forge-audit.md), reviewed, awaiting the Maintainer's Decision.
- One local oversight website: [strategy note](strategy/2026-11-10-claude-local-oversight-website.md) and its [tabs](strategy/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).
- The four-view comparison on Cairn's code map: long board, v0.10 table.

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Review-load check: measure on 2026-11-30.
- Watch the new review header, and proposals written at medium tier: keep watching.
- Report only live install-report slots: with the next change to that test.
- Decision rights after the collaboration agreement's removal: when a real conflict reaches a decision.
- Naming sections and proving all were handled: when a second rule needs it.
- Stale feature lists, withdrawal records that lose their reasoning, pre-reviewed revisions, revisions that drop sections, stale dispositions: on a repeat.
- Evaluate Cairn Plain Language: late January 2027.
- Stage re-pins in a clean worktree; warn at session start when a pin is stale: if the trouble recurs.
- A quickstart that adapts to the project; more adopter-facing count checks: when adopters ask.
- Check instruction changes at pull-request merge: when such a pull request is about to merge.
- Remove `upgrade --documentation-plan-moved`: in the release that stops upgrades from 0.8 (the Maintainer names it).

## Onboarding

The reading and tour tasks below are not yet confirmed done. They ask for no
extra ceremony.

* Try the session-start skill; its implementation is `dev/tools/session.py`.
* Read `docs/methodology/lifecycle.md` for the proposal/plan lifecycle.
* Read `docs/methodology/coordination.md` for shared-tree coordination.
* Read `dev/modules/dual-review.md`; fresh independent review is the standing
  procedure, and an outside read is the Maintainer's call.
* Read `dev/modules/onboarding/dev-tour.md` for the worked lifecycle example.
* Review capability tiers and commit attribution with
  `dev/modules/onboarding/agent-team-onboarding.md`.
