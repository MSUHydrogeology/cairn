# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.9.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.9.0) on 2026-12-01, DOI [10.5281/zenodo.24734513](https://doi.org/10.5281/zenodo.24734513), with its installable ZIP. Next is the v0.9.1 rollup, then v0.10, opening with the Consumer's post-tag pass.
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

## Waiting on you

- **Waiting on Maintainer**: v0.10 architecture and starter proposals.
- **Waiting on Maintainer**: v0.10 profiles, offers and release module.
- **Waiting on Maintainer**: v0.10 Steps 5 to 7 proposals.

## v0.9: shipped

v0.9.0 was tagged on `fe661f18` and published on 2026-12-01: green graphs on Mac, Linux and Windows, clean Bandit and secrets scans, and a verified ZIP (closed [#94](https://github.com/MSUHydrogeology/cairn/issues/94)). Its 68 items' records are in `plans/archive/` and the [changelog](../CHANGELOG.md).

## v0.9.1: the order of work

A rollup patch release: every problem the three adopter projects meet while upgrading to 0.9.0 goes in (Maintainer, 2026-12-01). Reports so far: [#107](https://github.com/MSUHydrogeology/cairn/issues/107) (two projects) and [#108](https://github.com/MSUHydrogeology/cairn/issues/108). Work happens on `0.9.1-dev`. Triaged 2026-12-01: cheap defect fixes go straight in; everything else rides one of the proposals below, in this order.

**Push order (Maintainer, 2026-12-02, chat: "And yes, go ahead and push and close").** Actor: the coordinating Claude session. Source: the commit that records this order, on `0.9.1-dev`. Remote: origin (github.com/MSUHydrogeology/cairn). Destination: `refs/heads/0.9.1-dev`, fast-forward only. Limits: no force, no tag, no other ref. Then close #90, #91 and #109 with the fixing commits.

Finished and archived 2026-12-02: 18 rows, with Cairn's own lockfile repaired (`verify_integrity` OK, 86 files; its version field still reads 0.3), with the root function and Windows frictions (#90, #91; about half the tools kept their own root code, Maintainer-accepted), the test guard audit (about 10% less test time per change, see its closeout) and LHM's three test-graph repairs (plans and proposals in `plans/archive/` and `proposals/archive/`; closing runs recorded green on the Mac graph at b0b674902, and for #109 (the meter's Windows workdir mapping) at b8d56fc9f; Linux and Windows run at certify).

| Step | Item | Next | Record |
|---|---|---|---|

## v0.10

Focus: code architecture and scientist use, not testing (Maintainer, 2026-12-01). Steps in order (Maintainer, 2026-12-02); step 0 comes right after 0.9.1 (Maintainer, 2026-12-03).

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | Cut `install/UPGRADE.md` (10,400 words) to the direct upgrades from the two previous minor releases plus its general reference, pointing older projects to each tag's own guide; give `install/BOOTSTRAP.md` a plain-language pass (old labels such as "R-F acceptance gate") | accepted; plan next | [proposal](proposals/2026-12-03-codex-shorter-install-guides.md) |
| 0 | Assess all of `install/` and `templates/onboarding/`: every page and script current, well structured and needed | accepted; plan next | [proposal](proposals/2026-12-03-codex-shorter-install-guides.md) |
| 0 | The graph runner keeps every green when tracked files change during a run, dropping only results whose own guarded inputs changed | accepted; plan next | [proposal](proposals/2026-12-03-codex-retain-graph-results-during-edits.md) · Maintainer, 2026-12-03 |
| 0 | Cairn's VM runs use a private pytest temp folder and clean only that, so they never delete another project's temp files on the shared VM account | accepted; plan next | [proposal](proposals/2026-12-03-codex-private-vm-test-temporaries.md) · modflow_tools, 2026-12-03 |
| 0 | A `vm.py check` subcommand that only reports a VM's checkout commit, running test processes and last run summary, and never cleans; using `run` to look triggered shared-temp cleanup during the v0.9.1 cut | include in VM plan | Maintainer, 2026-12-03 · [VM work](proposals/2026-12-03-codex-private-vm-test-temporaries.md) |
| 0 | Find why `test_upgrade.py::test_a_retired_module_leaves_the_inventory_block` fails on the Windows VM under load: the v0.7 installer it runs stops with "Git interpreter discovery failed" while other runs share the VM, and passes on an idle VM (twice, 2026-12-03) | focused Windows diagnosis | v0.9.1 cut, Windows certification |
| 0 | Fix the board advisory for heavy proposals that require Security Review at plan stage; recognize the architecture move's legacy review heading | queued | [review rules](agent_collaboration.md#review-rules) |
| 1 | The Consumer's post-tag pass, which now also removes archived plans no live document names | accepted; post-tag preflight | [proposal](proposals/2026-12-03-codex-consumer-post-tag-091.md) · [module](modules/consumer.md) |
| 1 | Test the Consumer end to end on rule and test removals across current models (adherence, retained promises, outcome quality, effort), then decide whether to ship it as an optional adopter module | accepted; after post-tag pass | [proposal](proposals/2026-12-03-codex-consumer-adopter-trial.md) |
| 2 | Remove lifecycle citations (dated proposal or plan names, labels such as "Chunk F" or "Stage N") from about 60 shipped files and 45 test files, per `dev/rules/conventions.md`; anything that moves files waits on step 2 | accepted; plan next | [proposal](proposals/2026-12-03-codex-remove-lifecycle-citations.md) |
| 2 | Move `release/` into `dev/release/`, and the records now there into an evidence folder inside it, so how Cairn releases and what releasing produced live together | accepted; after citation cleanup | [proposal](proposals/2026-12-03-codex-co-locate-release-procedure.md) |
| 2 | Extend the no-parent-counting check from installed tools to `tests/` (44 files, which have their own root helper), `install/` and `release/` (8 files) | accepted; after the release move | [proposal](proposals/2026-12-03-codex-extend-project-root-check.md) |
| 3 | Compare four architecture tools on one Cairn revision and define what a real-project trial should show. Then move the architecture review into `dev/measurement/`. | two decisions ready | [comparison](proposals/2026-12-03-codex-architecture-review-to-improvements.md) · [record move](proposals/2026-12-01-claude-move-architecture-review-to-measurement.md) |
| 3 | A layout page for each project's code, built after its trial, which also tests whether it is the cheap form of architecture review for smaller code | trial parked 2026-12-01; needs a new draft (the old draft, tasks and key are not on the Mac) | [proposal](proposals/archive/2026-11-20-claude-code-layout-page.md), [trial](plans/2026-11-20-layout-page-trial.md) |
| 3 | Turn architecture findings into verified improvements | after the comparison | [proposal](proposals/2026-12-03-codex-architecture-review-to-improvements.md) |
| 4 | Adoption levels, in the note's order: the page, a real level 1, presets become levels, then triggers; one page on what Cairn adds, what it installs, how to try it, and what a project needs at each size | decisions ready; guide first | [guide](proposals/2026-12-03-codex-adopter-starting-guide.md) · [minimal install](proposals/2026-12-03-codex-smallest-scientific-install.md) · [profiles](proposals/2026-12-03-codex-profiles-as-adoption-levels.md) |
| 4 | Offers when something passes its budget, like the rules-folder offer: the test run's time first, then the rule text one kind of task reads, then the review commits on one plan; one at a time, recording whether each offer was taken | Maintainer decision | [proposal](proposals/2026-12-03-codex-offer-help-at-budgets.md) |
| 4 | A release module for adopters that ship software, offered by trigger; it reuses v0.9 step 6's keep list | Maintainer decision | [proposal](proposals/2026-12-03-codex-adopter-release-module.md) · [#82](https://github.com/MSUHydrogeology/cairn/issues/82) · [#83](https://github.com/MSUHydrogeology/cairn/issues/83) |
| 5 | Scientific-software dimensions and governance; a stronger Operator, with the CLI and validation commands | Maintainer decision | [proposal](proposals/2026-12-03-codex-scientific-operator-module.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 6 | The Cairn Dashboard: local release board first, then its four-view visual pilot | Maintainer decision | [proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md) |
| 7 | Encourage a session end at the close of each real work day (Cairn's last handoff was 2026-11-22; LHM's and modflow_tools' 2026-11-13) | Maintainer decision | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |
| 7 | Count five problems seen once each in August 2026 if they recur: stale feature lists on entry pages, withdrawal records losing their reasoning, pre-reviewing a revision cutting accepted scope, revisions silently dropping sections, review dispositions going stale between commits | watch; tally decision ready | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |
| 7 | Lessons from reflections and the Maintainer's corrections reach shared rules, not only one agent's private memory | Maintainer decision | [proposal](proposals/2026-12-03-codex-promote-lessons-at-session-end.md) |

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
