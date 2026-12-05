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

Moved from v0.10 by the Maintainer, 2026-12-02.

- A cooperative budget guard and unattended loop: [proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md).
- Cairn Dashboard: build the local release-board reader, then run its four-view visual pilot. [Accepted proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md)
- Adopter layout-page trial: prepare a new draft and matched trial tasks in the approved workspace. [Trial](plans/2026-11-20-layout-page-trial.md)
- Remove `upgrade --documentation-plan-moved` once v0.8 leaves the two-release upgrade window.
- Host security tools as a second layer, never a replacement: turn them on for Cairn (Maintainer's settings), tell adopters to do the same, measure overlap with Cairn's checks on real history, then audit the weight of Cairn's scanner wrappers (Maintainer, 2026-12-04). [Strategy note](strategy/2026-12-04-claude-host-security-tools.md)
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84).
- Revisit whether to offer the Consumer after trying it on a larger adopter workflow. [v0.10 trial](release/consumer.md#scientific-fixture-trial)
- Record plan costs completely: refresh the Meter before archiving, rewrite stale archived cost tables, and include proposal-stage steps. [#112](https://github.com/MSUHydrogeology/cairn/issues/112)
- Revisit the Meter and the Pulse tool to make sure they are built carefully; they may need splitting into components. `dev/tools/meter.py` is 6,309 lines and `dev/tools/pulse.py` 1,878 (`wc -l` at `22ec4c4fc`): "near unmaintainable, even by AI" (Maintainer, 2026-12-05).
- Assess every tool in `dev/tools/` for its usefulness: whether it is used, whether it works, and whether it needs further investment. Size is one part of that, not the main question (43 Python files, 45,618 lines by `wc -l` at `fe78dc8a8`) (Maintainer, 2026-12-05). The Meter and Pulse row above is part of this.
- Make `session-end --prepare-handoff` make sure no reflection goes unread and no takeaway is lost: it names every reflection no handoff owner has read yet, whatever its date; the owner reads them before writing its own and moves each takeaway to a permanent tracked home before the prune. Home, started 2026-12-05: the [living takeaways note](strategy/2026-12-05-claude-reflection-takeaways.md) (Maintainer: "Like maybe a living reflections takeaways strategy note?"). Today only `dev/reflections/README.md` says to read them, the prune deletes them unopened, and v0.10 gave a home only to Maintainer corrections and [five watched problems](measurement/lifecycle-recurrences.md). Maintainer, 2026-12-05: "The prepare handoff should make sure no reflections go unread"; "takes those 'takeaways' and puts them somewhere permanent". Basis: [learning-from-use note](strategy/2026-12-02-claude-learning-from-use.md).
- Review the closing steps of `session-end --handoff`, which look little used: the tracker read by `dev/tools/evolution_infer.py` and the prompt to file improvements upstream. In the Maintainer's run of 2026-12-05, all four trackers it read showed no incident inside their windows, and it skipped six other `dev/measurement/` files as not trackers. Decide for each step whether to use it, change it or retire it (Maintainer, 2026-12-05). Part of the `dev/tools/` assessment above.
- Fix the changelog’s link to the Consumer release record so the v0.11 release ZIP can be built. [Changelog](../CHANGELOG.md)

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end. See "Outside correctness trial" on the long board.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
