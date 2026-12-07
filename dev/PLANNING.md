# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md).

## Where Cairn stands

- **Latest release:** Cairn [0.10.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.0) came out on 2026-12-05, DOI [10.5281/zenodo.24866156](https://doi.org/10.5281/zenodo.24866156). Earlier releases are described in the [changelog](../CHANGELOG.md), and their DOIs are in [`CITATION.cff`](../CITATION.cff).
- **Now:** v0.10.1 comes first: a testing tool LHM can use, the Meter's fixes and updates, and defect fixes. v0.11 follows. Each has its focus and its work list, in order, in its section below. Work for v0.10.1 is on `0.10.1-dev`. Work for v0.11 is on `0.11-dev`.
- **Future:** v0.12 takes up unattended operation and the monitoring Dashboard. Work that waits on an outside event is under "Deferred follow-ups" below: an outside adopter's interview and trial, the conda-forge vulnerability lookup, and the evaluation of Cairn Plain Language in late January 2027.

## Waiting on you

- Nothing waiting in this section.

## v0.10.1

Focus (Maintainer, 2026-12-07): a testing tool LHM can use, the Meter's fixes and updates, and defect fixes, the session-end handoff among them. Any other defect found before the cut joins this table.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | ~~Fix the graph runner refusing to record results when git-ignored files sit under any root it walks, test folders included; reported on 0.10.0 by LHM (macOS `.DS_Store`) and by a second adopter (ignored benchmark output)~~ | done | [#113](https://github.com/MSUHydrogeology/cairn/issues/113) · [second report](https://github.com/MSUHydrogeology/cairn/issues/113#issuecomment-7481538277) · `4639cb629` |
| 2 | ~~Add MATLAB to the existing promise graph through the same plugin interface as pytest~~ | done; Mac reference verification and native receipt checked | [#114](https://github.com/MSUHydrogeology/cairn/issues/114) · [reviewed plan](plans/archive/2026-12-07-native-test-graph-parity.md) · [starting note](strategy/archive/2026-11-30-claude-the-promise-graph.md) |
| 2 | ~~Build and verify the independent Python and MATLAB groundwater reference projects, including the Python graph~~ | done | [reviewed plan](plans/archive/2026-12-07-python-matlab-reference-model.md) |
| 2 | ~~Record a MATLAB graph pass for the groundwater reference project~~ | done; two green files in the standalone repository | [run evidence](plans/archive/2026-12-07-native-test-graph-parity.md#implementation-evidence) |
| 2 | ~~Reuse source analysis in `select` and `status`~~ | done | [reviewed plan](plans/archive/2026-12-07-reuse-graph-source-analysis.md) |
| 2 | ~~Compact saved graph keys, protect the size limit and retire old readers~~ | done | [reviewed plan](plans/archive/2026-12-07-compact-graph-store.md) |
| 3 | ~~Have the designated handoff owner read outstanding reflections across all dates and save useful lessons in the living note before the usual prune~~ | done | [Goodnight rule](rules/custom_session_routines.md#goodnight) · [proposal](proposals/archive/2026-12-07-codex-read-reflections-before-pruning.md) |
| 3 | ~~Review the closing steps of `session-end --handoff`, including the incident tracker check and the prompt to file improvements upstream~~ | done | [assessment](strategy/2026-12-07-codex-handoff-closing-steps.md) · run output in `a70acc9ce` |
| 3 | ~~Remove the generic upstream question and retire incident tracking in Cairn, new installs and adopter upgrades~~ | done | [reviewed plan](plans/archive/2026-12-07-retire-incident-tracking.md) |
| 3 | ~~Remove interactive work-intent commit confirmation and verify the remaining commit modes~~ | done | [reviewed plan](plans/archive/2026-12-07-retire-work-intent-confirm.md) |
| 4 | ~~Fix the changelog’s link to the Consumer release record so the release ZIP can be built~~ | done | [Changelog](../CHANGELOG.md) · `e5e707125` |
| 4 | ~~Make the Meter refuse cleanly when `pulse.py` is missing~~ | done | [reviewed fix](proposals/archive/2026-12-07-codex-handle-missing-meter-pulse.md) |
| 4 | ~~Refresh Meter before archive, include proposal work, correct recoverable tables and end archive-stage attribution after the commit~~ | done | [reviewed plan](plans/archive/2026-12-07-complete-plan-costs.md) · [#112](https://github.com/MSUHydrogeology/cairn/issues/112) |
| 4 | ~~Say in the measurement guidance, and in the copy adopters receive, that weighted tokens divided by 1,000,000 is about the list price in US dollars~~ | done | [measurement guidance](measurement/README.md) · [shipped copy](../templates/core/dev/measurement/README.md) · `24eaa7646` |
| 4 | ~~Have the goodnight usage report go into the reflection as two short tables, not the full JSON record~~ | done | [Goodnight rule](rules/custom_session_routines.md#goodnight) · [shipped skill](../templates/skills/session-end/SKILL.md) · the Maintainer's words in this row's commit |

## v0.11

Focus (Maintainer, 2026-12-07): make sure everything Cairn has built is well built and used as it should be. A few tools may be retired; that is not the aim. Step 0 is the Consumer's pass and step 1 the tool refinements. Steps 2, 3 and 4 are benchmarking, validation and security, and step 5 revisits the Consumer (Maintainer, 2026-12-07). `any` rows fit wherever there is room before the cut; the Maintainer wants the layout-page trial done in this release.

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | ~~Have the release procedure add the Consumer's post-tag pass to the next version's board at each tag~~ | done | [release procedure](release/RELEASE_PROCESS.md) · `eb3c755b3` · `dd0df0a08` |
| 0 | Run the Consumer's pass after the v0.10.1 tag; none was run after v0.10.0, and the Maintainer moved it behind v0.10.1 on 2026-12-07 | queued; an Implementation agent with an independent reviewer | [Consumer module](modules/consumer.md) · [record](release/consumer.md) · [release procedure](release/RELEASE_PROCESS.md) |
| 1 | Assess every tool in `dev/tools/`: whether it is used, whether it works, and whether it needs further investment; size is one part of that, not the main question | queued; an assessment note first, then a proposal for each change it finds | counts in `461b10751` |
| 1 | Revisit the Meter and the Pulse tool to make sure they are built carefully; they may need splitting into components | queued; with the assessment above | line counts and the Maintainer's words in `f97399497` |
| 2 | Benchmarking. Design it as a separate idea from unit testing and from validation: how well does the code perform? | design note drafted; the Maintainer's read is next; not part of the test graph | [design note, draft](strategy/2026-12-07-claude-benchmarking-and-validation.md) |
| 3 | Validation. Design it as a separate idea from unit testing and from benchmarking: does the code accomplish its scientific objectives? | design note drafted; the Maintainer's read is next; not part of the test graph | [design note, draft](strategy/2026-12-07-claude-benchmarking-and-validation.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 4 | Security: is the code secure? Host security tools as a second layer, never a replacement: turn them on for Cairn, tell adopters to do the same, measure overlap with Cairn's checks on real history, then audit the weight of Cairn's scanner wrappers | queued; turning them on is the Maintainer's repository settings | [Strategy note](strategy/2026-12-04-claude-host-security-tools.md) |
| 5 | Revisit whether to offer the Consumer after trying it on a larger adopter workflow | queued | [v0.10 trial](release/consumer.md#scientific-fixture-trial) |
| any | Add more language plugins through the existing test graph interface | choose the next languages | [#114](https://github.com/MSUHydrogeology/cairn/issues/114) · [MATLAB and Python parity](plans/archive/2026-12-07-native-test-graph-parity.md) |
| any | Adopter layout-page trial: prepare a new draft and matched trial tasks in the approved workspace | ready to implement | [Trial](plans/2026-11-20-layout-page-trial.md) |
| any | Remove `upgrade --documentation-plan-moved` once v0.8 leaves the two-release upgrade window | queued | none yet |

## v0.12

Focus (Maintainer, 2026-12-07): unattended operation and the monitoring Dashboard, moved from v0.11.

- A cooperative budget guard and unattended loop. Accepted; its plan is next, after the Meter work in v0.10.1 and v0.11. [Proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md)
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84).
- Cairn Dashboard: build the local release-board reader, then run its four-view visual pilot. Accepted; its plan is next. [Proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md)

## Deferred follow-ups

Not scheduled; each returns when its trigger fires.

- Adopter release inventory and reference check. Revisit when working on adopter release packaging. The corrected issue keeps the development-only pointers in the shipped agent entry file. [#75 correction](https://github.com/MSUHydrogeology/cairn/issues/75#issuecomment-6882522310).
- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
