# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md).

## Where Cairn stands

- **Latest release:** Cairn [0.10.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.0) came out on 2026-12-05, DOI [10.5281/zenodo.24866156](https://doi.org/10.5281/zenodo.24866156). Earlier releases are described in the [changelog](../CHANGELOG.md), and their DOIs are in [`CITATION.cff`](../CITATION.cff).
- **Now:** v0.10.1 comes first: a testing tool LHM can use, the Meter's fixes and updates, and defect fixes. v0.11 follows. Each has its focus and its work list, in order, in its section below. Both are kept on the `0.11-dev` branch for now.
- **Future:** v0.12 takes up unattended operation and the monitoring Dashboard. Work that waits on an outside event is under "Deferred follow-ups" below: an outside adopter's interview and trial, the conda-forge vulnerability lookup, and the evaluation of Cairn Plain Language in late January 2027.

## Waiting on you

- **Waiting on Maintainer**: Turn on the security settings for Cairn's repository on GitHub (step 1 of the accepted host security proposal).

## v0.10.1

Focus (Maintainer, 2026-12-07): a testing tool LHM can use, the Meter's fixes and updates, and defect fixes, the session-end handoff among them. Any other defect found before the cut joins this table.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | Fix the graph runner refusing to record results when git-ignored files sit under any root it walks, test folders included; reported on 0.10.0 by LHM (macOS `.DS_Store`) and by a second adopter (ignored benchmark output) | queued | [#113](https://github.com/MSUHydrogeology/cairn/issues/113) |
| 2 | Make the promise graph language-independent. It already reads promises from Python, Markdown and notebooks; its tests and its runner are Python and pytest only. MATLAB first, for LHM's model core | queued; a design note first, starting from the [promise-graph note](strategy/archive/2026-11-30-claude-the-promise-graph.md) | [#114](https://github.com/MSUHydrogeology/cairn/issues/114) |
| 3 | Make `session-end --prepare-handoff` make sure no reflection goes unread and no takeaway is lost: it names every reflection no handoff owner has read yet, and the owner reads them and moves each takeaway to the living note before the prune | queued; needs a proposal | [living takeaways note](strategy/2026-12-05-claude-reflection-takeaways.md) · [learning-from-use note](strategy/2026-12-02-claude-learning-from-use.md) · the Maintainer's words in `fd7c6fe23` |
| 3 | Review the closing steps of `session-end --handoff`, which look little used: the tracker check in `dev/tools/evolution_infer.py` and the prompt to file improvements upstream | queued | run output in `a70acc9ce` |
| 4 | ~~Fix the changelog’s link to the Consumer release record so the release ZIP can be built~~ | done | [Changelog](../CHANGELOG.md) · `e5e707125` |
| 4 | Record plan costs completely: refresh the Meter before archiving, rewrite stale archived cost tables, and include proposal-stage steps | queued | [#112](https://github.com/MSUHydrogeology/cairn/issues/112) |
| 4 | Fix the Meter showing a traceback when `pulse.py` is missing, where it promises a clean refusal; found by reading the code, not reproduced | queued | [Meter and Pulse note](strategy/2026-12-07-claude-meter-and-pulse-structure.md) |

## v0.11

Focus (Maintainer, 2026-12-07): make sure everything Cairn has built is well built and used as it should be. A few tools may be retired; that is not the aim. Step 0 is the Consumer's pass and step 1 the tool refinements. Step 2 is the reference model in the other languages, so it is ready for the steps after it. Steps 3, 4 and 5 are benchmarking, validation and security, and step 6 revisits the Consumer (Maintainer, 2026-12-07). `any` rows fit wherever there is room before the cut; the Maintainer wants the layout-page trial done in this release.

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | ~~Have the release procedure add the Consumer's post-tag pass to the next version's board at each tag~~ | done | [release procedure](release/RELEASE_PROCESS.md) · `eb3c755b3` · `dd0df0a08` |
| 0 | Run the Consumer's pass after the v0.10.1 tag; none was run after v0.10.0, and the Maintainer moved it behind v0.10.1 on 2026-12-07 | queued; an Implementation agent with an independent reviewer | [Consumer module](modules/consumer.md) · [record](release/consumer.md) · [release procedure](release/RELEASE_PROCESS.md) |
| 1 | Assess every tool in `dev/tools/`: whether it is used, whether it works, and whether it needs further investment; size is one part of that, not the main question | assessment note written; both its proposals are accepted (2026-12-07) and their plans are next | [assessment note](strategy/2026-12-07-claude-dev-tools-assessment.md) · [one prune path](proposals/2026-12-07-claude-one-prune-path.md) · [prose rule](proposals/2026-12-07-claude-prose-rule-matches-practice.md) |
| 1 | Name `archive.py`, `test_coupling.py` and `push_signed_release.sh` in the records that should point to them | queued; trivial lane; the release-procedure line needs the Maintainer's word | [assessment note](strategy/2026-12-07-claude-dev-tools-assessment.md) |
| 1 | Revisit the Meter and the Pulse tool to make sure they are built carefully; they may need splitting into components | accepted 2026-12-07 at heavy tier: one unified Meter with one store, Pulse, the project summary file and old ledger formats retired, split into components, the log readers moved as they are and not rewritten; its plan is next, with one Security Review, and work starts after the v0.10.1 cut | [Proposal](proposals/2026-12-07-claude-meter-and-pulse-split.md) · [design note](strategy/2026-12-07-claude-meter-and-pulse-structure.md) |
| 1 | `session.py` is a candidate to split into components; reflections pruning stays inside it for now | queued | the Maintainer's words in the [one-prune-path Decision](proposals/2026-12-07-claude-one-prune-path.md) |
| 2 | Build a small reference model in several languages: a one-dimensional groundwater flow model with a plot and one suite of verification, validation and benchmarking cases, the same in every language. It is a test bed for the language-independent graph and for developing the two guides. For Cairn development only, not shipped, on the Mac only. Python and MATLAB were built for v0.10.1 in `reference-model/`. v0.11 adds R, C++, Fortran, C, Julia, Java, Rust and JavaScript, and builds a graph plugin for each (Maintainer, 2026-12-07) | a proposal is next, written against the plugin interface v0.10.1 builds; starts after `0.10.1-dev` merges here | [Note](strategy/2026-12-07-claude-reference-model-in-many-languages.md) · [#114](https://github.com/MSUHydrogeology/cairn/issues/114) |
| 3 | Benchmarking. Design it as a separate idea from unit testing and from validation: how well does the code perform? | accepted 2026-12-07; its plan is next; not part of the test graph | [Proposal](proposals/2026-12-07-claude-benchmarking-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) |
| 4 | Validation. Design it as a separate idea from unit testing and from benchmarking: does the code accomplish its scientific objectives? | accepted 2026-12-07; its plan is next; not part of the test graph | [Proposal](proposals/2026-12-07-claude-validation-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 5 | Security: is the code secure? Host security tools as a second layer, never a replacement: turn them on for Cairn, tell adopters to do the same, measure overlap with Cairn's checks on real history, then audit the weight of Cairn's scanner wrappers | accepted 2026-12-07; its plan is next; the Maintainer turns the settings on and reads the alerts | [Proposal](proposals/2026-12-07-claude-host-security-layer.md) · [Strategy note](strategy/2026-12-04-claude-host-security-tools.md) |
| 6 | Revisit whether to offer the Consumer after trying it on a larger adopter workflow | accepted 2026-12-07 at light tier: run the whole Consumer pass on modflow_tools, then recommend; the run waits for the Maintainer's yes on host, file count and time | [Proposal](proposals/2026-12-07-claude-revisit-the-consumer-offer.md) · [v0.10 trial](release/consumer.md#scientific-fixture-trial) |
| any | Adopter layout-page trial: prepare a new draft and matched trial tasks in the approved workspace | ready to implement | [Trial](plans/2026-11-20-layout-page-trial.md) |
| any | Remove `upgrade --documentation-plan-moved` now that v0.8 leaves the two-release upgrade window: v0.11 upgrades directly from v0.9 and v0.10 only (Maintainer, 2026-12-07) | accepted 2026-12-07 at light tier; ready to implement | [Proposal](proposals/2026-12-07-claude-remove-documentation-plan-moved.md) |
| any | Decide the release preflight note's changes before the v0.11 cut: do the cheap checks before the slow ones, and try an install from the ZIP before publishing. The release procedure builds and verifies the ZIP but has no step that installs from it | needs a proposal; the note is a draft that no proposal carries | [Preflight note](strategy/2026-12-04-codex-v011-release-preflight.md) · [release procedure](release/RELEASE_PROCESS.md) |
| any | Revise the review guidance on checks so that a missing check is not a finding by itself. A reviewer asks for another check only when they can name a plausible failure that matters to the agreed outcome, or an existing required check; uses the simplest reliable check; and closes the review when the evidence is sufficient. A review does not change how the test graph works in order to close a test hole; that is a separate design decision. The Maintainer, 2026-12-07: "reviewers keep trying to change how the test graph itself works to tighten things, to close every test hole at any cost". In Cairn and the shipped copy (the Maintainer with Codex, 2026-12-07) | queued; needs a proposal | [Review guidance](agent_collaboration.md) (Boundary C) · [shipped copy](../templates/core/dev/agent_collaboration.md) · [testing rule](rules/testing.md) |

## v0.12

Focus (Maintainer, 2026-12-07): unattended operation and the monitoring Dashboard, moved from v0.11.

- A cooperative budget guard and unattended loop. Accepted; its plan is next, after the Meter work in v0.10.1 and v0.11. [Proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md)
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84).
- Cairn Dashboard: build the local release-board reader, then run its four-view visual pilot. Accepted; its plan is next. [Proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md)

## Deferred follow-ups

Not scheduled; each returns when its trigger fires.

- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
