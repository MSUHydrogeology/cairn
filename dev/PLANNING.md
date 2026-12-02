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

A rollup patch release: every problem the three adopter projects meet while upgrading to 0.9.0 goes in (Maintainer, 2026-12-01). Reports so far: [#107](https://github.com/MSUHydrogeology/cairn/issues/107) (two projects) and [#108](https://github.com/MSUHydrogeology/cairn/issues/108). Work happens on `0.9.1-dev`. Triaged 2026-12-01: cheap defect fixes go straight in; everything else rides one of the proposals below, in this order.

**Push order (Maintainer, 2026-12-02, chat: "Go ahead and push").** Actor: the coordinating Claude session. Source: the commit that records this order, on `0.9.1-dev`. Remote: origin (github.com/MSUHydrogeology/cairn). Destination: `refs/heads/0.9.1-dev`, a new branch. Limits: no force, no tag, no other ref.

Finished and archived 2026-12-02: 14 rows (plans and proposals in `plans/archive/` and `proposals/archive/`; closing runs recorded green on the Mac graph at b0b674902, and for #109 (the meter's Windows workdir mapping) at b8d56fc9f; Linux and Windows run at certify).

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | Audit every test's guards, assuming each is too broad until its test and purpose justify it: narrow whole-file and folder guards to the promise blocks or functions the test checks; split a file only where its tests share no setup and check unrelated promises; tests and guards name public promises only (Maintainer, 2026-12-01) | [plan](plans/2026-12-02-v091-test-guard-audit.md): batches 1 to 6 done or in review; next a retro pass over batches 1 to 4 and every remaining test file (Maintainer, 2026-12-02); 44-item comparison done (594 to 450 selected tests) | [design note](strategy/2026-11-30-claude-the-promise-graph.md) |
| 2 | One function, repo_root.py in dev/tools, knows where it is installed and returns the project root; tools stop counting parent folders. Symlink tests outside `tests/security/` skip on Windows without the privilege; `archive.py` stops editing archived files (accepted, standard, Maintainer 2026-12-02); the parent-counting check covers installed tools only (Maintainer, 2026-12-02) | [plan](plans/2026-12-02-root-function-and-windows-frictions.md): answering its plan review | [#90](https://github.com/MSUHydrogeology/cairn/issues/90), [#91](https://github.com/MSUHydrogeology/cairn/issues/91) |
| 3 | Before the cut, repair Cairn's own lockfile: 16 files behind and reporting format 0.3; add the record for repo_root.py, which `--finalize` cannot create (2026-12-02) | not started | `install/verify_integrity.py --target .` |
| 4 | LHM's first test-graph wave (forwarded by the Maintainer, 2026-12-02): `test_coupling.py` misses private reach through declared package roots and scans tools named `test_*`; `select` is silent on an edited promised function nothing guards | defect repairs in progress; a bare-name alias list for runtime-registered imports is out of scope | LHM Strategy session message, 2026-12-02 |

## v0.10

Focus: code architecture and scientist use, not testing; testing work goes to v0.9.1 (Maintainer, 2026-12-01). Steps in order (Maintainer, 2026-12-02).

**Step 1. The Consumer.**

- The post-tag pass, which now also removes archived plans no live document names ([module](modules/consumer.md)).
- Test the Consumer end to end on rules and test removals across current models, checking adherence, retained promises, outcome quality, and effort. Then decide whether to ship it as an optional adopter module. [Prototype decision](proposals/archive/2026-11-27-codex-consumer-prototype.md), [pilot](plans/archive/2026-11-25-consumer-rule-trial-pilot.md).

**Step 2. Foundations: anything that moves files waits on these.**

- Remove lifecycle citations from shipped files, code and tests (about 60 shipped and 45 test files: dated proposal or plan names, and labels such as "Chunk F" or "Stage N"), per `dev/rules/conventions.md` (Maintainer, 2026-12-01).
- Move `release/` (the release procedure and its scripts) into `dev/release/`, and the records now there into an evidence folder inside it, so how Cairn releases and what releasing produced live together (Maintainer, 2026-12-01). After #90 and #91 (v0.9.1 step 2).
- Extend the no-parent-counting check from installed tools to `tests/` (44 files; they have their own root helper), `install/` and `release/` (8 files), moving each onto a root helper (Maintainer, 2026-12-02: "Installed tools now").

**Step 3. Code architecture.**

- One strategy note first: what the `architecture-review` module, the code-evolution map, the layout page and promise blocks are each for, and what a trial on a real project should show. The four-view comparison on Cairn's code map feeds it (long board, v0.10 table). Then move the architecture review into `dev/measurement/`: [proposal](proposals/2026-12-01-claude-move-architecture-review-to-measurement.md), revising after its review.
- A layout page for each project's code, built after the trial: [proposal](proposals/archive/2026-11-20-claude-code-layout-page.md). The [trial](plans/2026-11-20-layout-page-trial.md) is parked here (2026-12-01): its draft, tasks and key are not on the Mac, so it needs a new draft, and the Maintainer's correction check moves with it. The trial also tests whether the layout page is the cheap form of architecture review for smaller code.
- Turn architecture findings into verified improvements. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#architecture-improvement).

**Step 4. Adoption levels**, in the [note's](strategy/2026-12-02-claude-adoption-levels.md) order: the page, a real level 1, presets become levels, then triggers.

- Clarify what Cairn adds, what it installs, and how to try it, including one page on what a project needs at each size. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#adopter-documentation); levels and order of work: [adoption levels](strategy/2026-12-02-claude-adoption-levels.md).
- Offers when something passes its budget. Session start already offers the rules module once `dev/rules/` passes a word count. Add the same offer for three more budgets a tool can read from the project: the test run's time, the rule text one kind of task reads, and the review commits on one plan. Add one at a time and record whether each offer was taken. The test graph's trigger comes first. [Source](strategy/archive/2026-11-19-claude-v08-strategic-review.md#4-controls-that-report).
- A release module for adopters that ship software, offered by trigger: [#82](https://github.com/MSUHydrogeology/cairn/issues/82), [#83](https://github.com/MSUHydrogeology/cairn/issues/83); it reuses v0.9 step 6's keep list.

**Step 5. Scientific-software dimensions and governance:** [#19](https://github.com/MSUHydrogeology/cairn/issues/19); more work to come (Maintainer, 2026-12-02). A stronger Operator, with the CLI and validation commands: [strategy note](strategy/2026-12-02-claude-operator-role.md).

**Step 6. The Cairn Dashboard**, the local oversight website: [strategy note](strategy/2026-11-10-claude-local-oversight-website.md) and its [tabs](strategy/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).

**Step 7. Learning from use** (Maintainer, 2026-12-02): [strategy note](strategy/2026-12-02-claude-learning-from-use.md).

- Encourage a session end at the close of each real work day. Cairn's last handoff was 2026-11-22; LHM's and modflow_tools' were 2026-11-13.
- Five problems seen once each in August 2026, to count if they recur: feature lists on entry pages go stale; withdrawal records lose their reasoning; pre-reviewing a revision cut accepted scope; revisions silently drop sections; review dispositions go stale between commits (moved from the deferred list, 2026-12-02; detail: long board, "Deferred follow-ups").
- More ways for Cairn to learn from its use: lessons from reflections and the Maintainer's corrections reach shared rules, not only one agent's private memory.

## v0.11

Moved from v0.10 by the Maintainer, 2026-12-02.

- A cooperative budget guard and unattended loop: [proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md).
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84).
- Outside adopter interview and testimonial: [strategy note](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial: long board, "Outside correctness trial".

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Look up known vulnerabilities in conda-forge packages (Basilisk): parked 2026-12-02 until Basilisk matures; returns when it offers a batch request, smaller responses, or a complete result for a named artifact in one request (one sample took 12.9 s and 2 MB and came back incomplete). [Plan](plans/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
- Remove `upgrade --documentation-plan-moved`: in v0.11, which under the two-release upgrade rule (v0.9.1 step 10) no longer upgrades from 0.8.