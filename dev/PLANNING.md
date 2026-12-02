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

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | Upgrade path: a v0.7 layout blocks the direct upgrade after the module renames (#108); stale intent hooks block the upgrade's own commits (s1); retired modules stay in the inventory (s7); filled slots keep the old documentation-plan path (s8); file lists cut short (s6); the old `.claude/skills` link has no migration (s10); a list of rules that changed home (s5); the moved documentation plan's lockfile record keeps its 0.8 base, so the next upgrade merges against old text (s15) | [plan](plans/archive/2026-12-02-v091-upgrade-path-fixes.md) ready-to-archive (three code-review rounds; last fix 08568d1b); closing runs at ship | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 1, 5 to 8, 10, 15; [#108](https://github.com/MSUHydrogeology/cairn/issues/108) |
| 2 | The graph works with platform-specific tests: leave out a file whose module-level skip mark skips it here, list left-out paths in `certify`, then document the skip mark, `tests/graph_accepted.txt` and what the host roster does not do | [plan 2](plans/archive/2026-12-01-bring-modflow-tools-graph-features-into-cairn-plan-2.md) code done and reviewed; C4 closing runs at ship | [proposal item 4](proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md), [plan 1's pointer](plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md#plan-2-item-4-pointer-not-a-chunk), [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 14 |
| 3 | Graph fixes: keep results from surviving xdist workers (s12); say why a stored board was refused (s13); `init` with tests outside `tests/` (s3); a generation token for restarted graphs (#106); hash keys without comments and blank lines; remove the dead blob-writing code (`write_blob`, `guard_history_may_overlap`, the v0.9.0 waiver); generous test time limits | [plan](plans/archive/2026-12-02-v091-graph-fixes.md) code done and reviewed (fixes 399a02ed); closing runs at ship, with one per-host refresh after step 4 | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 3, 12, 13; [#106](https://github.com/MSUHydrogeology/cairn/issues/106) |
| 4 | Audit every test's guards, assuming each is too broad until its test and purpose justify it: narrow whole-file and folder guards to the promise blocks or functions the test checks; split a file only where its tests share no setup and check unrelated promises; tests and guards name public promises only (Maintainer, 2026-12-01) | [plan](plans/2026-12-02-v091-test-guard-audit.md): batches 1 to 6 done or in review; next a retro pass over batches 1 to 4 and every remaining test file (Maintainer, 2026-12-02); 44-item comparison running | [design note](strategy/2026-11-30-claude-the-promise-graph.md) |
| 5 | Promise comments trip the content scan (s4); a claim on a folder does not cover its files (s9) | [plan](plans/archive/2026-12-02-v091-promise-comments-and-folder-claims.md) code done and reviewed; closing runs at ship | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) sections 4, 9 |
| 6 | Look up known vulnerabilities in conda-forge packages (Basilisk); moved from v0.10 by the Maintainer, 2026-12-02 | [plan](plans/2026-12-02-basilisk-conda-forge-audit.md) ready to implement (heavy; key in ~/.cairn/credentials); C1 waits on the Maintainer's key file and one timed sample | the proposal |
| 7 | Remove existing tests that pin a file's hash or exact bytes, per the new testing rule; keep hashes that code verifies or that keep twins byte-identical; protected tests only through a Security Review (Maintainer, 2026-12-02) | three cuts done (efa22bc1, 09964c5c, 04126f4d); closing runs at ship | [rule proposal](proposals/archive/2026-12-02-claude-no-file-hash-tests.md) |
| 8 | The install report counts only slots the project must fill: a basic install shows 20, not 20 plus 2 (moved from the deferred list by the Maintainer, 2026-12-02) | [plan](plans/archive/2026-12-02-install-report-and-upgrade-span.md) ready-to-archive (C1 to C3 reviewed, 1e0a802a); closing runs at ship | [plan](plans/archive/engine-batch-f8-slots.md), Scope delta |
| 9 | Upgrades go directly from either of the two previous minor releases (0.9.x from 0.7 or 0.8); an older project upgrades one release at a time. Write the rule where adopters read it, and have `upgrade` say so to an older project (Maintainer, 2026-12-02) | with row 8: done | Maintainer, 2026-12-02 |
| 10 | Say "graph", never "board", for the test graph: its printed messages, docs and file names (graph-<platform>.json and tests/graph_accepted.txt, old names still read); internal names stay (Maintainer, 2026-12-02) | [plan](plans/archive/2026-12-02-graph-not-board.md) ready-to-archive; closing runs at ship | Maintainer, 2026-12-02 |
| 11 | A partial meter refresh at session end skips both prune steps and says the meter was unavailable; a partial refresh still saves what the prune would delete (Maintainer's handoff note, 2026-12-02) | [proposal](proposals/archive/2026-12-02-claude-partial-meter-lets-prune-run.md) implemented (45a89cc2); closing runs at ship | Maintainer, 2026-12-02 |
| 12 | Inside a Claude Code subagent, `intent.py stage` records the parent session (the subagent's shell has no agent id), so the meter charges a subagent's work to its parent and leaves the subagent's replies untied (LHM, 2026-12-02) | [proposal](proposals/archive/2026-12-02-claude-subagent-stage-identity.md) implemented (315dd792); closing runs at ship | [#107](https://github.com/MSUHydrogeology/cairn/issues/107) section 17 |
| 13 | The protected replay script tests/replay_ordinary_c2_mutants.py looks for its fixture in a folder that does not exist, so its digest check has never run: fix or retire it (Maintainer, 2026-12-02) | retired (3ee408ea, 82602265); closing runs at ship | [sweep proposal](proposals/archive/2026-12-02-claude-hash-test-sweep.md) |
| 14 | The graph's selector reruns every importer of a module whose promise text changed, even when a test's guards name what it checks (Maintainer, 2026-12-02) | [plan](plans/archive/2026-12-02-selector-trusts-narrow-guards.md) ready-to-archive (810e0a04); closing runs at ship | guard audit batch 2 |
| 15 | A folder guard reruns its test only for Markdown and templates/ files, not for a Python file edited under dev/ or install/, though the graph's staleness check does count every member; make select agree (Maintainer, 2026-12-02) | [proposal](proposals/archive/2026-12-02-claude-folder-guards-select-members.md) reviewed; Decision waits for the guard audit cost step (Maintainer, 2026-12-02); the three affected tests have per-file guards meanwhile | guard audit batch 6 review |

## v0.10

Focus: code architecture and scientist use, not testing; testing work goes to v0.9.1 (Maintainer, 2026-12-01). Steps in order (Maintainer, 2026-12-02).

**Step 1. The Consumer.**

- The post-tag pass, which now also removes archived plans no live document names ([module](modules/consumer.md)).
- Test the Consumer end to end on rules and test removals across current models, checking adherence, retained promises, outcome quality, and effort. Then decide whether to ship it as an optional adopter module. [Prototype decision](proposals/archive/2026-11-27-codex-consumer-prototype.md), [pilot](plans/archive/2026-11-25-consumer-rule-trial-pilot.md).

**Step 2. Foundations: anything that moves files waits on these.**

- Find the repository root by a marker ([#90](https://github.com/MSUHydrogeology/cairn/issues/90)) and repoint live links when archiving ([#91](https://github.com/MSUHydrogeology/cairn/issues/91), part 3: `archive.py` shipped in v0.9 does this, but also edits archived files, which the issue asked it not to). [Release decision](proposals/archive/2026-11-20-claude-v09-defect-arc.md).
- Remove lifecycle citations from shipped files, code and tests (about 60 shipped and 45 test files: dated proposal or plan names, and labels such as "Chunk F" or "Stage N"), per `dev/rules/conventions.md` (Maintainer, 2026-12-01).
- Move `release/` (the release procedure and its scripts) into `dev/release/`, and the records now there into an evidence folder inside it, so how Cairn releases and what releasing produced live together (Maintainer, 2026-12-01). After #90 and #91.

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

- Evaluate Cairn Plain Language: late January 2027.
- Remove `upgrade --documentation-plan-moved`: in v0.11, which under the two-release upgrade rule (v0.9.1 step 10) no longer upgrades from 0.8.