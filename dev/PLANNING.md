# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.10.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.0) on 2026-12-05 with GitHub source archives, DOI [10.5281/zenodo.24866156](https://doi.org/10.5281/zenodo.24866156). Earlier releases: [0.9.1](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.1) on 2026-12-03, DOI [10.5281/zenodo.24783828](https://doi.org/10.5281/zenodo.24783828), with its installable ZIP; before it [0.9.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.0), DOI [10.5281/zenodo.24734513](https://doi.org/10.5281/zenodo.24734513).
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

**Push order (Maintainer, 2026-12-03, question dialog: "Merge and push").** Actor: the coordinating Claude session. Source: the commit that records this order, on `0.10-dev`. Remote: origin (github.com/MSUHydrogeology/cairn). Destination: `refs/heads/0.10-dev`, fast-forward. Limits: no force, no tag, no other ref.

## Waiting on you

- Nothing waiting in this section.

## v0.9: shipped

v0.9.0 was tagged on `fe661f18` and published on 2026-12-01: green graphs on Mac, Linux and Windows, clean Bandit and secrets scans, and a verified ZIP (closed [#94](https://github.com/MSUHydrogeology/cairn/issues/94)). Its 68 items' records are in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.9.1: shipped

v0.9.1 was tagged on `6c3c3c9d` and published on 2026-12-03: the adopter upgrade fixes (#107, #108), the test guard audit, the root helper (#90, #91), the Meter's Windows workdir mapping (#109) and LHM's test-graph repairs. Green graphs on Mac, Linux and Windows; clean Bandit and secrets scans; the new upgrade check passed from v0.7.0, v0.8.0, v0.8.1 and v0.9.0. Records in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.10

Focus: code architecture and scientist use, not testing (Maintainer, 2026-12-01). Steps in order (Maintainer, 2026-12-02); step 0 comes right after 0.9.1 (Maintainer, 2026-12-03).

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | ~~Shorten the upgrade and bootstrap guides and point older projects to tagged instructions~~ | done | [plan](plans/archive/2026-12-03-codex-shorter-install-guides.md) |
| 0 | ~~Check every install and onboarding file for accuracy, structure and purpose~~ | done | [plan](plans/archive/2026-12-03-codex-shorter-install-guides.md) |
| 0 | ~~Keep applicable graph results when the editing checkout changes during a run~~ | done | [plan](plans/archive/2026-12-03-codex-retain-graph-results-during-edits.md) |
| 0 | ~~Give VM test runs their own temporary folder~~ | done | [plan](plans/archive/2026-12-03-codex-private-vm-test-temporaries.md) |
| 0 | ~~Read the VM checkout, test process count, and last graph run with `vm.py check`~~ | done | [plan](plans/archive/2026-12-03-codex-private-vm-test-temporaries.md) |
| 0 | ~~Report missing file and public-symbol promises, private declarations, and missing guards~~ | done | [plan](plans/archive/2026-12-03-codex-report-missing-promises-and-guards.md) |
| 0 | ~~Match a subagent's claim to its later commit~~ | done; #110 retired | [plan](plans/archive/2026-12-03-codex-resolve-subagent-claim-identity.md#maintainer-disposition-2026-12-04) · [#110](https://github.com/MSUHydrogeology/cairn/issues/110) |
| 0 | ~~Keep existing test runs with the implementer~~ | done; #111 closed | [proposal](proposals/archive/2026-12-03-codex-keep-test-runs-with-implementers.md) · [#111](https://github.com/MSUHydrogeology/cairn/issues/111) |
| 0 | ~~Run a focused Windows diagnosis of the retired-module upgrade test~~ | passed on Windows; capture Git outcome if it recurs | [VM plan](plans/archive/2026-12-03-codex-private-vm-test-temporaries.md#windows-diagnosis) |
| 0 | ~~Route board review advice to the right stage and fix the architecture move's legacy review heading~~ | done | [plan](plans/archive/2026-12-03-codex-route-board-reviews-to-the-right-stage.md) |
| 0 | ~~Preserve Antigravity and Claude subagent delegation across incremental Meter refreshes~~ | done | [plan](plans/archive/2026-12-04-codex-meter-delegation-parity.md) |
| 0 | ~~Restore Meter refresh by retiring provider-log timing~~ | done | [plan](plans/archive/2026-12-04-codex-retire-meter-provider-timing.md) |
| 1 | ~~Complete the Consumer's v0.9.1 post-tag pass~~ | done | [proposal](proposals/archive/2026-12-03-codex-consumer-post-tag-091.md) · [record](release/consumer.md) |
| 1 | ~~Check all live references before retiring archived plans and protect features, tests and rules added in the last two minor release lines~~ | done | [plan](plans/archive/2026-12-03-codex-protect-consumer-retirement-candidates.md) · [v0.9.1 pass](release/consumer.md) |
| 1 | ~~Match complete rule references in the Consumer checker~~ | done | [proposal](proposals/archive/2026-12-03-codex-match-complete-consumer-rule-references.md) |
| 1 | ~~Compare the Consumer on a scientific example across two model tiers~~ | done; recommend keeping it local | [plan](plans/archive/2026-12-04-codex-consumer-adopter-trial.md) · [result](release/consumer.md#scientific-fixture-trial) |
| 1 | ~~Report install-generated `AGENTS.md` differences accurately on first upgrade~~ | done | [plan](plans/archive/2026-12-03-codex-report-install-generated-upgrade-differences.md) |
| 1 | ~~Pilot coordinator-observed agent turnaround in plan cost tables~~ | done | [plan](plans/archive/2026-12-04-codex-pilot-agent-turnaround.md) |
| 1 | ~~Refresh graph results for completed Step 0 and turnaround work in batches~~ | done | [guide](plans/archive/2026-12-03-codex-shorter-install-guides.md) · [turnaround](plans/archive/2026-12-04-codex-pilot-agent-turnaround.md) · [VM checks](plans/archive/2026-12-03-codex-private-vm-test-temporaries.md) |
| 2 | ~~Replace expired lifecycle citations in shipped files and tests~~ | done | [plan](plans/archive/2026-12-04-codex-remove-lifecycle-citations.md) |
| 2 | ~~Move release tools and records under `dev/release/`~~ | done | [plan](plans/archive/2026-12-04-codex-co-locate-release-procedure.md) |
| 2 | ~~Extend the existing no-parent-counting check to tests, installer and release tools~~ | done | [plan](plans/archive/2026-12-04-codex-extend-project-root-check.md) |
| 3 | ~~Compare four architecture tools on one Cairn revision and define what a real-project trial should show~~ | done | [plan](plans/archive/2026-12-04-codex-compare-architecture-tools.md) |
| 3 | ~~Move the architecture review into `dev/measurement/`~~ | done | [plan](plans/archive/2026-12-04-codex-move-architecture-review.md) |
| 3 | ~~Turn architecture findings into verified improvements~~ | done | [plan](plans/archive/2026-12-04-codex-compare-architecture-tools.md) |
| 4 | ~~Give prospective adopters one clear starting guide~~ | done | [guide](../install/on-ramp/README.md) · [proposal](proposals/archive/2026-12-03-codex-adopter-starting-guide.md) |
| 4 | ~~Build the smallest scientific install~~ | done | [plan](plans/archive/2026-12-04-codex-smallest-scientific-install.md) |
| 4 | ~~Align presets and offers with adoption levels~~ | done | [plan](plans/archive/2026-12-04-codex-adoption-steps.md) |
| 4 | ~~Evaluate budget offers and add the measured test-time offer~~ | done | [plan](plans/archive/2026-12-04-codex-offer-test-graph-at-budget.md) |
| 4 | ~~Offer adopters a release guide and starter keep list~~ | done; #82 and #83 closed | [plan](plans/archive/2026-12-04-codex-adopter-release-guide.md) · [#75](https://github.com/MSUHydrogeology/cairn/issues/75) (starter templates and automatic check still open) |
| 5 | ~~Give scientific Operators run rules, private records and result checks~~ | done | [plan](plans/archive/2026-12-04-codex-scientific-operator.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) (wider scientific governance remains open) |
| 7 | ~~Encourage a reflection at the close of each work day~~ | done | [plan](plans/archive/2026-12-04-codex-session-end-lessons.md) |
| 7 | ~~Count confirmed repeats of the five watched lifecycle problems~~ | done | [count](measurement/lifecycle-recurrences.md) · [plan](plans/archive/2026-12-04-codex-session-end-lessons.md) |
| 7 | ~~Route lasting lessons and Maintainer corrections into shared records~~ | done | [plan](plans/archive/2026-12-04-codex-session-end-lessons.md) |
| 7 | ~~Remove two unused installer and prose helpers~~ | done | [proposal](proposals/archive/2026-12-04-codex-remove-unused-helpers.md) |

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
- Fix the changelog’s link to the Consumer release record so the v0.11 release ZIP can be built. [Changelog](../CHANGELOG.md)

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end. See "Outside correctness trial" on the long board.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
