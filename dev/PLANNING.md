# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md).

## Where Cairn stands

- **Latest release:** Cairn [0.10.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.0) came out on 2026-12-05, DOI [10.5281/zenodo.24866156](https://doi.org/10.5281/zenodo.24866156). Earlier releases are described in the [changelog](../CHANGELOG.md), and their DOIs are in [`CITATION.cff`](../CITATION.cff).
- **Now:** v0.10.1 comes first: a testing tool LHM can use, the Meter's fixes and updates, and defect fixes. v0.11 follows. Each has its focus and its work list, in order, in its section below. Both are kept on the `0.11-dev` branch for now.
- **Future:** v0.12 takes up unattended operation and the monitoring Dashboard. Work that waits on an outside event is under "Deferred follow-ups" below: an outside adopter's interview and trial, the conda-forge vulnerability lookup, and the evaluation of Cairn Plain Language in late January 2027.

## Waiting on you

- **Waiting on Maintainer**: Turn on the security settings for Cairn's repository on GitHub (step 1 of the accepted host security proposal).
- **Waiting on Maintainer**: Decide the [review guidance proposal](proposals/2026-12-07-claude-review-guidance-no-graph-changes.md) (light tier).
- **Waiting on Maintainer**: Decide the [reference model proposal](proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md) (heavy tier).
- **Waiting on Maintainer**: Decide the [release scope check proposal](proposals/2026-12-07-claude-release-scope-check.md) (light tier), and whether its first pass reads the whole tree.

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

Focus (Maintainer, 2026-12-07): make sure everything Cairn has built is well built and used as it should be. A few tools may be retired; that is not the aim. Step 0 is the Consumer's pass. Step 1 is the audits, which are likely to bring more work. Step 2 is the refinements to tools and rules. Step 3 is the reference model in the other languages, so it is ready for the steps after it. Steps 4, 5 and 6 are benchmarking, validation and security. Step 7 is the adopter trials; the Maintainer wants the layout-page trial done in this release. Step 8 is the release steps, before the cut: the preflight, and a check of how promises and guards are scoped.

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | ~~Have the release procedure add the Consumer's post-tag pass to the next version's board at each tag~~ | done | [release procedure](release/RELEASE_PROCESS.md) · `eb3c755b3` · `dd0df0a08` |
| 0 | Run the Consumer's pass after the v0.10.1 tag | queued; an Implementation agent with an independent reviewer | [Consumer module](modules/consumer.md) · [record](release/consumer.md) · [release procedure](release/RELEASE_PROCESS.md) |
| 1 | Assess every tool in `dev/tools/`: is it used, does it work, does it need more investment | both proposals accepted; their plans are next | [assessment note](strategy/2026-12-07-claude-dev-tools-assessment.md) · [one prune path](proposals/2026-12-07-claude-one-prune-path.md) · [prose rule](proposals/2026-12-07-claude-prose-rule-matches-practice.md) |
| 1 | Audit `tests/security_manifest.py`: is each of its four lists still used as described, and is pinning 339 tests by exact name the best way to do that job; before the test reorganization | queued | [manifest](../tests/security_manifest.py) · the Maintainer's word in this row's commit |
| 2 | Revise the review guidance: a missing check is not a finding by itself, and a review does not change how the test graph works | reviewed; awaiting the Maintainer's decision | [proposal](proposals/2026-12-07-claude-review-guidance-no-graph-changes.md) · [review guidance](agent_collaboration.md) · [shipped copy](../templates/core/dev/agent_collaboration.md) · [testing rule](rules/testing.md) · the Maintainer's words in `f0fd47687` |
| 2 | Name `archive.py`, `test_coupling.py` and `push_signed_release.sh` in the records that should point to them | queued; trivial lane; the release-procedure line needs the Maintainer's word | [assessment note](strategy/2026-12-07-claude-dev-tools-assessment.md) |
| 2 | Split `session.py` into components that serve as Cairn's shared helpers; before the Meter rebuild | accepted at heavy tier; its plan is next, after the one-prune-path plan | [proposal](proposals/2026-12-07-claude-split-session-py.md) |
| 2 | Rebuild the Meter as one tool in components and retire Pulse | accepted at heavy tier; its plan follows the `session.py` split and the v0.10.1 cut | [proposal](proposals/2026-12-07-claude-meter-and-pulse-split.md) · [design note](strategy/2026-12-07-claude-meter-and-pulse-structure.md) |
| 2 | Organize the tests by component after each split: the tests that call `session.py` first, then the Meter's | accepted at standard tier, full regroup; its plan follows the manifest audit and the split | [proposal](proposals/2026-12-07-claude-split-session-tests.md) |
| 2 | Remove `upgrade --documentation-plan-moved` | accepted at light tier; ready to implement | [proposal](proposals/2026-12-07-claude-remove-documentation-plan-moved.md) |
| 3 | Reference model: add R, C++, Fortran, C, Julia, Java, Rust and JavaScript, with a graph plugin for each | reviewed; awaiting the Maintainer's decision; starts after `0.10.1-dev` merges here | [proposal](proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md) · [note](strategy/2026-12-07-claude-reference-model-in-many-languages.md) · [#114](https://github.com/MSUHydrogeology/cairn/issues/114) |
| 4 | Benchmarking guide: how well does the code perform? | accepted; its plan is next | [proposal](proposals/2026-12-07-claude-benchmarking-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) |
| 5 | Validation guide: does the code meet its scientific objectives? | accepted; its plan is next | [proposal](proposals/2026-12-07-claude-validation-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 6 | Host security tools as a second layer beside Cairn's own checks | accepted; its plan is next; the Maintainer turns the settings on and reads the alerts | [proposal](proposals/2026-12-07-claude-host-security-layer.md) · [strategy note](strategy/2026-12-04-claude-host-security-tools.md) |
| 7 | Run the Consumer on modflow_tools, then decide whether to offer it | accepted at light tier; the run waits for the Maintainer's yes on host, file count and time | [proposal](proposals/2026-12-07-claude-revisit-the-consumer-offer.md) · [v0.10 trial](release/consumer.md#scientific-fixture-trial) |
| 7 | Adopter layout-page trial | ready to implement | [trial](plans/2026-11-20-layout-page-trial.md) |
| 8 | Release preflight: cheap checks first, and an install from the ZIP before publishing | accepted at light tier; ready to implement | [proposal](proposals/2026-12-07-claude-release-preflight.md) · [note](strategy/2026-12-04-codex-v011-release-preflight.md) |
| 8 | Add a release step that checks promises and guards are scoped narrowly enough and are still useful | reviewed; awaiting the Maintainer's decision | [proposal](proposals/2026-12-07-claude-release-scope-check.md) · [testing rule](rules/testing.md) · [release procedure](release/RELEASE_PROCESS.md) · the Maintainer's words in this row's commit |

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
