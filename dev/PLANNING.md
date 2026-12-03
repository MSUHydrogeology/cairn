# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.9.1](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.1) on 2026-12-03, DOI [10.5281/zenodo.24783828](https://doi.org/10.5281/zenodo.24783828), with its installable ZIP; before it [0.9.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.0), DOI [10.5281/zenodo.24734513](https://doi.org/10.5281/zenodo.24734513). Next is v0.10, opening with step 0 and the Consumer's post-tag pass.
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

**Push order (Maintainer, 2026-12-03, question dialog: "Merge and push").** Actor: the coordinating Claude session. Source: the commit that records this order, on `0.10-dev`. Remote: origin (github.com/MSUHydrogeology/cairn). Destination: `refs/heads/0.10-dev`, fast-forward. Limits: no force, no tag, no other ref.

## Waiting on you

- **Waiting on Maintainer**: [subagent claim ownership](proposals/2026-12-03-codex-resolve-subagent-claim-identity.md).
- **Waiting on Maintainer**: [reviewer test ownership](proposals/2026-12-03-codex-keep-test-runs-with-implementers.md).
- **Waiting on Maintainer**: [board review routing](proposals/2026-12-03-codex-route-board-reviews-to-the-right-stage.md).
- **Waiting on Maintainer**: [Consumer retirement eligibility](proposals/2026-12-03-codex-protect-consumer-retirement-candidates.md).

## v0.9: shipped

v0.9.0 was tagged on `fe661f18` and published on 2026-12-01: green graphs on Mac, Linux and Windows, clean Bandit and secrets scans, and a verified ZIP (closed [#94](https://github.com/MSUHydrogeology/cairn/issues/94)). Its 68 items' records are in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.9.1: shipped

v0.9.1 was tagged on `6c3c3c9d` and published on 2026-12-03: the adopter upgrade fixes (#107, #108), the test guard audit, the root helper (#90, #91), the Meter's Windows workdir mapping (#109) and LHM's test-graph repairs. Green graphs on Mac, Linux and Windows; clean Bandit and secrets scans; the new upgrade check passed from v0.7.0, v0.8.0, v0.8.1 and v0.9.0. Records in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.10

Focus: code architecture and scientist use, not testing (Maintainer, 2026-12-01). Steps in order (Maintainer, 2026-12-02); step 0 comes right after 0.9.1 (Maintainer, 2026-12-03).

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | Cut `install/UPGRADE.md` (10,400 words) to the direct upgrades from the two previous minor releases plus its general reference, pointing older projects to each tag's own guide; give `install/BOOTSTRAP.md` a plain-language pass (old labels such as "R-F acceptance gate") | ready to implement | [plan](plans/2026-12-03-codex-shorter-install-guides.md) |
| 0 | Assess all of `install/` and `templates/onboarding/`: every page and script current, well structured and needed | ready to implement | [plan](plans/2026-12-03-codex-shorter-install-guides.md) |
| 0 | The graph runner keeps every green when tracked files change during a run, dropping only results whose own guarded inputs changed | ready to implement | [plan](plans/2026-12-03-codex-retain-graph-results-during-edits.md) · Maintainer, 2026-12-03 |
| 0 | Cairn's VM runs use a private pytest temp folder and clean only that, so they never delete another project's temp files on the shared VM account | ready after graph runner work | [plan](plans/2026-12-03-codex-private-vm-test-temporaries.md) · modflow_tools, 2026-12-03 |
| 0 | A `vm.py check` subcommand that only reports a VM's checkout commit, running test processes and last run summary, and never cleans; using `run` to look triggered shared-temp cleanup during the v0.9.1 cut | in VM plan | Maintainer, 2026-12-03 · [VM plan](plans/2026-12-03-codex-private-vm-test-temporaries.md) |
| 0 | A promise check over the code roots: every functional file and every public functional symbol declares a promise, no private symbol (leading underscore) carries one, and every declared promise has a guarding test (`test_graph.py coverage --current` lists 93 unguarded today); advisory first, then decide which parts gate | not started | Maintainer, 2026-12-03: "not just functional files, but functional symbols (not private ones). Also, check that private functions don't have promises"; rough count 2026-12-03: 8 of 114 code-root Python files and 56 of 159 shipped and rule Markdown pages declare none |
| 0 | Match a subagent's claim to its later commit | Maintainer decision | [proposal](proposals/2026-12-03-codex-resolve-subagent-claim-identity.md) · [#110](https://github.com/MSUHydrogeology/cairn/issues/110) |
| 0 | Keep existing test runs with the implementer | Maintainer decision | [proposal](proposals/2026-12-03-codex-keep-test-runs-with-implementers.md) · [#111](https://github.com/MSUHydrogeology/cairn/issues/111) |
| 0 | Diagnose the intermittent Windows failure in the retired-module upgrade test | focused check passed. Capture the historical Git command outcome if it recurs | [VM plan](plans/2026-12-03-codex-private-vm-test-temporaries.md#windows-diagnosis) |
| 0 | Route board review advice to the right stage and fix the architecture move's legacy review heading | Maintainer decision | [proposal](proposals/2026-12-03-codex-route-board-reviews-to-the-right-stage.md) |
| 1 | The Consumer's post-tag pass, which now also removes archived plans no live document names | accepted; post-tag preflight | [proposal](proposals/2026-12-03-codex-consumer-post-tag-091.md) · [module](modules/consumer.md) |
| 1 | Check all live references before retiring archived plans and protect features, tests and rules added in the last two minor release lines | Maintainer decision | [proposal](proposals/2026-12-03-codex-protect-consumer-retirement-candidates.md) · [v0.9.1 pass](release/consumer.md) |
| 1 | `dev/tools/consumer.py check` treats a removed one-word rule line (the v0.9.1 pass removed a line that was only `binary`) as a name to search for, and matched an unrelated code comment; match whole rule lines or phrases instead | not started | v0.9.1 Consumer rule cuts, 2026-12-03 |
| 1 | Test the Consumer end to end on rule and test removals across current models (adherence, retained promises, outcome quality, effort), then decide whether to ship it as an optional adopter module | accepted; after post-tag pass | [proposal](proposals/2026-12-03-codex-consumer-adopter-trial.md) |
| 1 | Decide whether a stock install should report `AGENTS.md` as locally modified on its first upgrade (the module-merge pass rewrites it after install; the Consumer cut the test that recorded this) | not started | [Consumer record](release/consumer.md) |
| 2 | Remove lifecycle citations (dated proposal or plan names, labels such as "Chunk F" or "Stage N") from about 60 shipped files and 45 test files, per `dev/rules/conventions.md`; anything that moves files waits on step 2 | accepted; plan next | [proposal](proposals/2026-12-03-codex-remove-lifecycle-citations.md) |
| 2 | Move `release/` into `dev/release/`, and the records now there into an evidence folder inside it, so how Cairn releases and what releasing produced live together | accepted; after citation cleanup | [proposal](proposals/2026-12-03-codex-co-locate-release-procedure.md) |
| 2 | Extend the no-parent-counting check from installed tools to `tests/` (44 files, which have their own root helper), `install/` and `release/` (8 files) | accepted; after the release move | [proposal](proposals/2026-12-03-codex-extend-project-root-check.md) |
| 3 | Compare four architecture tools on one Cairn revision and define what a real-project trial should show. Then move the architecture review into `dev/measurement/`. | accepted; plan after Step 2 | [comparison](proposals/2026-12-03-codex-architecture-review-to-improvements.md) · [record move](proposals/2026-12-01-claude-move-architecture-review-to-measurement.md) |
| 3 | A layout page for each project's code, built after its trial, which also tests whether it is the cheap form of architecture review for smaller code | trial parked 2026-12-01; needs a new draft (the old draft, tasks and key are not on the Mac) | [proposal](proposals/archive/2026-11-20-claude-code-layout-page.md), [trial](plans/2026-11-20-layout-page-trial.md) |
| 3 | Turn architecture findings into verified improvements | after the comparison | [proposal](proposals/2026-12-03-codex-architecture-review-to-improvements.md) |
| 4 | Adoption levels, in the note's order: the page, a real level 1, presets become levels, then triggers; one page on what Cairn adds, what it installs, how to try it, and what a project needs at each size | accepted; guide first | [guide](proposals/2026-12-03-codex-adopter-starting-guide.md) · [minimal install](proposals/2026-12-03-codex-smallest-scientific-install.md) · [profiles](proposals/2026-12-03-codex-profiles-as-adoption-levels.md) |
| 4 | Offers when something passes its budget, like the rules-folder offer: the test run's time first, then the rule text one kind of task reads, then the review commits on one plan; one at a time, recording whether each offer was taken | accepted; queued | [proposal](proposals/2026-12-03-codex-offer-help-at-budgets.md) |
| 4 | A release module for adopters that ship software, offered by trigger; it reuses v0.9 step 6's keep list | accepted; queued | [proposal](proposals/2026-12-03-codex-adopter-release-module.md) · [#82](https://github.com/MSUHydrogeology/cairn/issues/82) · [#83](https://github.com/MSUHydrogeology/cairn/issues/83), [#75](https://github.com/MSUHydrogeology/cairn/issues/75) (what a release keeps; an agent entry sentence) |
| 5 | Scientific-software dimensions and governance; a stronger Operator, with the CLI and validation commands | accepted; queued | [proposal](proposals/2026-12-03-codex-scientific-operator-module.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 6 | The Cairn Dashboard: local release board first, then its four-view visual pilot | accepted; queued | [proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md) |
| 7 | Encourage a session end at the close of each real work day (Cairn's last handoff was 2026-11-22; LHM's and modflow_tools' 2026-11-13) | accepted; queued | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |
| 7 | Count five problems seen once each in August 2026 if they recur: stale feature lists on entry pages, withdrawal records losing their reasoning, pre-reviewing a revision cutting accepted scope, revisions silently dropping sections, review dispositions going stale between commits | accepted; tally with session-end work | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |
| 7 | Lessons from reflections and the Maintainer's corrections reach shared rules, not only one agent's private memory | accepted; queued | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |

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
- Remove two dead functions found by the v0.9.1 redundancy sweep: `_apply_module_discovery` in `install/_scaffold/upgrade.py` and `_checked_file` in `dev/tools/prose_diff.py` (and its template copy). The first is an installer engine change, which needs a proposal and a Security Review; returns with the next change to either file.
- A check for citations of a rule that moved home (#107 section 5): deferred by the Maintainer's Decision on the [upgrade-path plan](plans/archive/2026-12-02-v091-upgrade-path-fixes.md), 2026-12-02; returns when an adopter again finds a citation that still resolves by section name after its rule moved.
- Remove `upgrade --documentation-plan-moved`: in v0.11, which under the two-release upgrade rule (v0.9.1 step 10) no longer upgrades from 0.8.
