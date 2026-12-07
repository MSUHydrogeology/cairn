# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.10.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.0) on 2026-12-05 with GitHub source archives, DOI [10.5281/zenodo.24866156](https://doi.org/10.5281/zenodo.24866156). Earlier releases: [0.9.1](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.1) on 2026-12-03, DOI [10.5281/zenodo.24783828](https://doi.org/10.5281/zenodo.24783828), with its installable ZIP; before it [0.9.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.0), DOI [10.5281/zenodo.24734513](https://doi.org/10.5281/zenodo.24734513).
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

## Waiting on you

- Nothing waiting in this section.

## v0.9: shipped

v0.9.0 was tagged on `fe661f18` and published on 2026-12-01: green graphs on Mac, Linux and Windows, clean Bandit and secrets scans, and a verified ZIP (closed [#94](https://github.com/MSUHydrogeology/cairn/issues/94)). Its 68 items' records are in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.9.1: shipped

v0.9.1 was tagged on `6c3c3c9d` and published on 2026-12-03: the adopter upgrade fixes (#107, #108), the test guard audit, the root helper (#90, #91), the Meter's Windows workdir mapping (#109) and LHM's test-graph repairs. Green graphs on Mac, Linux and Windows; clean Bandit and secrets scans; the new upgrade check passed from v0.7.0, v0.8.0, v0.8.1 and v0.9.0. Records in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.10: shipped

v0.10.0 was tagged at `22ec4c4f` and published on 2026-12-05 with GitHub source archives. The 35 completed rows are in `git show 69e2c4545:dev/PLANNING.md`, with lasting records in [archived plans](plans/archive/) and the [changelog](../CHANGELOG.md).

Open follow-ups are the [scientific governance item](https://github.com/MSUHydrogeology/cairn/issues/19) and [adopter release automation](https://github.com/MSUHydrogeology/cairn/issues/75).

## v0.11

Focus (Maintainer, 2026-12-07): first make sure everything Cairn has built is well built and used as it should be, then unattended operation and the monitoring Dashboard. A few tools may be retired; that is not the aim. Step 0 comes first (the Consumer's pass after the v0.10.0 tag, and the fix that unblocks the release ZIP), steps 1 and 2 run in order, and `any` rows fit wherever there is room before the cut.

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | Run the Consumer's pass after the v0.10.0 tag; the release procedure puts it first after each tag, and none is recorded for v0.10.0 | queued; an Implementation agent with an independent reviewer | [Consumer module](modules/consumer.md) · [record](release/consumer.md) · [release procedure](release/RELEASE_PROCESS.md) |
| 0 | Have the release procedure add the Consumer's post-tag pass to the next version's board at each tag; no step does so today | queued | [release procedure](release/RELEASE_PROCESS.md) |
| 0 | Fix the changelog’s link to the Consumer release record so the v0.11 release ZIP can be built | queued | [Changelog](../CHANGELOG.md) |
| 1 | Assess every tool in `dev/tools/`: whether it is used, whether it works, and whether it needs further investment; size is one part of that, not the main question | queued; an assessment note first, then a proposal for each change it finds | counts in `461b10751` |
| 1 | Revisit the Meter and the Pulse tool to make sure they are built carefully; they may need splitting into components | queued; with the assessment above | line counts and the Maintainer's words in `f97399497` |
| 1 | Record plan costs completely: refresh the Meter before archiving, rewrite stale archived cost tables, and include proposal-stage steps | queued; with the Meter row above | [#112](https://github.com/MSUHydrogeology/cairn/issues/112) |
| 1 | Make `session-end --prepare-handoff` make sure no reflection goes unread and no takeaway is lost: it names every reflection no handoff owner has read yet, and the owner reads them and moves each takeaway to the living note before the prune | queued; needs a proposal | [living takeaways note](strategy/2026-12-05-claude-reflection-takeaways.md) · [learning-from-use note](strategy/2026-12-02-claude-learning-from-use.md) · the Maintainer's words in `fd7c6fe23` |
| 1 | Review the closing steps of `session-end --handoff`, which look little used: the tracker check in `dev/tools/evolution_infer.py` and the prompt to file improvements upstream | queued; with the assessment above | run output in `a70acc9ce` |
| 1 | Host security tools as a second layer, never a replacement: turn them on for Cairn, tell adopters to do the same, measure overlap with Cairn's checks on real history, then audit the weight of Cairn's scanner wrappers | queued; turning them on is the Maintainer's repository settings | [Strategy note](strategy/2026-12-04-claude-host-security-tools.md) |
| 1 | Revisit whether to offer the Consumer after trying it on a larger adopter workflow | queued | [v0.10 trial](release/consumer.md#scientific-fixture-trial) |
| 2 | A cooperative budget guard and unattended loop | accepted; plan next, after the Meter row in step 1 | [proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md) |
| 2 | How the Maintainer delegates decisions, with the unattended work above | queued | [#84](https://github.com/MSUHydrogeology/cairn/issues/84) |
| 2 | Cairn Dashboard: build the local release-board reader, then run its four-view visual pilot | accepted; plan next | [Accepted proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md) |
| any | Adopter layout-page trial: prepare a new draft and matched trial tasks in the approved workspace | ready to implement | [Trial](plans/2026-11-20-layout-page-trial.md) |
| any | Remove `upgrade --documentation-plan-moved` once v0.8 leaves the two-release upgrade window | queued | none yet |

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end. See "Outside correctness trial" on the long board.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
