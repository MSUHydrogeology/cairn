# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md). "Long board" below means the board before this cleanup, kept in Git: `git show fd6a4388:dev/PLANNING.md` (v0.8: `9be9474c`; v0.7: `dbb83261`).

## Where Cairn stands

- Released: [0.8.1](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.8.1) on 2026-11-23, DOI [10.5281/zenodo.24481014](https://doi.org/10.5281/zenodo.24481014). Work continues on `0.9-dev`.
- Standing directions, in short: science projects first; ship good code, not perfect; Windows is an equal partner; run the fewest tests, once; v0.9 is a tightening release, defects first. Full text: [`rules/planning-board.md`](rules/planning-board.md) > Standing directions.

## Waiting on you

- **Waiting on Maintainer**: confirm the order of remaining v0.9 work (proposed 2026-11-23).
- **Waiting on Maintainer**: plan J's open question, whether a Codex reply is weighted by its turn's selected model ([plan J](plans/archive/2026-11-22-defect-arc-j-meter-weights-table.md)).

## v0.9: the order of work

A tightening release: the carried defects first, then the cost of testing (it saves time for everything after), the rules and the security tooling, with a signing after step 2 and another at the end for every change to a frozen file. Listing an item authorizes no work; each needs its proposal or plan.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | ~~#34: drain mode follows the project's own roadmap~~ | done | [#34](https://github.com/MSUHydrogeology/cairn/issues/34), [archived plan](plans/archive/2026-11-24-drain-project-roadmap.md), [proposal](proposals/archive/2026-11-23-argon-drain-project-roadmap.md) |
| 1 | ~~#97, fixes 2 and 3: check both quickstart columns; run the PowerShell column on Windows~~ | done | [#97](https://github.com/MSUHydrogeology/cairn/issues/97), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~A work claim that names many files is refused (record over 512 bytes)~~ | done | [plan F](plans/archive/2026-11-21-defect-arc-f-stale-comments.md), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~Two Windows release-check defects carried from v0.8.1~~ | done | [plan D1](plans/archive/2026-11-20-defect-arc-d-gate-and-windows-checks.md), [D2 reconciliation in the historical snapshot](release/README.md#historical-snapshot), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~A `Tests/` folder spelled with capitals is not line-scanned at signing~~ | done | [plan D1](plans/archive/2026-11-20-defect-arc-d-gate-and-windows-checks.md), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~Shipped `verify_counts.py` checks a different number than its comment says~~ | done | [read of six files](strategy/archive/2026-11-21-claude-read-of-six-unsigned-files.md), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~Cairn's own install lists four files as new and blocked~~ | done | [plan B](plans/archive/2026-11-20-defect-arc-b-upgrading.md), [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~The pre-commit check reports a conflicting claim when paths are only unclaimed~~ | done | `dev/tools/board.py` and its twin, [archived plan](plans/archive/2026-11-24-step1-carried-defects.md), [proposal](proposals/archive/2026-11-23-argon-step1-carried-defects.md) |
| 1 | ~~Ten strings in protected tools still name pre-0.8 folders (8 docstrings, a help text in two copies)~~; 4 labels optional (Option A kept), 2 kept on purpose | partial (**done**: 10 strings applied; remaining: step 2 signing) | [#104](https://github.com/MSUHydrogeology/cairn/issues/104), [proposal](proposals/2026-11-23-argon-step1-stale-tool-strings.md) |
| 1 | ~~Upgrade staging refuses Cairn's legacy module roster~~ | done | [archived plan](plans/archive/2026-11-24-stage-retired-modules.md) |
| 1 | ~~Ship the step-ordered board and document how to adopt it~~ | done | [archived proposal](proposals/archive/2026-11-24-codex-shipped-roadmap-layout.md) |
| 1 | ~~Cost per plan: the meter ties each agent run to a plan and step~~ | **done** (merged to 0.9-dev, archived) | [archived plan](plans/archive/2026-11-23-cost-per-plan.md), [proposal](proposals/archive/2026-11-22-claude-cost-per-plan.md) |
| 1 | ~~Detect and repair Cairn hooks left behind by the 0.8 layout move~~ | done | [#105](https://github.com/MSUHydrogeology/cairn/issues/105), [archived plan](plans/archive/2026-11-26-refresh-moved-intent-hooks.md) |
| 2 | ~~Promise declaration guide and first tool and test group~~ | done | [archived plan](plans/archive/2026-11-24-promise-declarations.md) |
| 2 | ~~Source-owned promises for functions, tools and Markdown, testing rules and focused cuts~~ | done | [archived inventory](plans/archive/2026-11-24-complete-promise-inventory.md), [#92](https://github.com/MSUHydrogeology/cairn/issues/92) |
| 2 | ~~Port the complete test graph with focused starts and pass reuse~~ | done | [archived port plan](plans/archive/2026-11-24-port-test-graph.md) |
| 2 | ~~Qualify parallel runs on each platform and check historical selection (#103, #81)~~ | done | [archived qualification](plans/archive/2026-11-24-qualify-test-graph.md), [#81](https://github.com/MSUHydrogeology/cairn/issues/81) |
| 2 | ~~Bring in the latest modflow_tools graph updates~~ | done | [archived plan](plans/archive/2026-11-27-sync-test-graph-updates.md) |
| 2 | The graph is how Cairn tests: lead the testing rules with it, drop the older selector | done on the Mac (closing results in the plan; 20 files passed in a run the store could not record); waits (owner: Cairn Developer session): Linux and Windows results; for the step 2 signing list: two stale manifest ids, and the marker test should read the parsed `Guards:` list | [archived plan](plans/archive/2026-11-30-the-graph-is-how-cairn-tests.md), [archived proposal](proposals/archive/2026-11-30-claude-the-graph-is-how-cairn-tests.md) |
| 2 | Fold the tier roster into the graph's settings file and retire the old tier inventory tool | done on the Mac (plain runs), code Security Review answered, ready to archive; waits: Linux and Windows; open decision for the Maintainer: a release-only roster entry can drop a security-tier file from Linux and Windows certification unnoticed | [plan](plans/2026-11-30-fold-the-tier-roster-into-the-graph.md) |
| 2 | Bring modflow_tools' graph features into Cairn's copy so the two copies match | lock, rollback and pruning done and archived (Mac); Linux and Windows runs of the lock tests wait (owner: Cairn Developer session); applicability opens after the roster plan | [archived plan](plans/archive/2026-11-30-bring-modflow-tools-graph-features-into-cairn.md) |
| 2 | Each graph result stores the hashes of the promise blocks it guards and is judged by them; a run drops only results whose hashes changed | plan 1 back in revision: the Maintainer ruled out stored tree states (2026-11-30), so results and release receipts hold a commit and hashes only; plan 2 (Markdown blocks, block report, named file sets) in plan review; the Mac store records nothing new until plan 1 lands | [plan 1](plans/2026-11-30-results-store-promise-block-hashes.md), [plan 2](plans/2026-11-30-results-store-promise-block-hashes-plan-2.md), [design note](strategy/2026-11-30-claude-the-promise-graph.md) |
| 2 | A promise block or a narrower guard for each of the 96 files Cairn's tests guard whole; disentangle the most-shared guards; stop watching pytest and path text; then fill the store on three hosts | table done: 501 of 528 guard pairs must stay whole, so the Maintainer cut plan 1 to the pytest setting, the rule sentence and the guard test (2026-11-30); ready to implement; plan 2 (folder guards, module blocks, store fill) reviewed twice and answered, ready to implement | [plan 1](plans/2026-11-30-promise-blocks-for-guarded-files-plan-1.md), [plan 2](plans/2026-11-30-promise-blocks-for-guarded-files-plan-2.md) |
| 2 | A linked `.claude` in a project is left alone with a clear warning; a Cairn-only test keeps Cairn's own harness folders from being links | done 2026-11-30 (Mac); one changed engine function and two frozen test files join the step 2 signing | [archived proposal](proposals/archive/2026-11-30-claude-linked-claude-folder-lenient-installer.md) |
| 2 | Hold a failed canary's results until its failed files pass; a release refuses a receipt from an environment that never passed | plan reviewed twice and answered; ready to implement after the roster and stored-hash plans, before the step 2 signing; takes store format 11 | [plan](plans/2026-11-30-hold-a-failed-canarys-results.md) |
| 2 | Narrow guards, cap runs and port guard history fixes | implementing | [plan](plans/2026-11-28-whole-file-guards-and-run-limit.md) |
| 2 | Wire release certification to the graph on Mac, Linux and Windows | stopped at its current code by the Maintainer (2026-11-30); its open items are carried by the release-receipts plan | [certification plan](plans/2026-11-24-graph-release-certification.md) |
| 2 | ~~Prepare installer lock and AST corrections using the prior signed tools~~ | done | [archived plan](plans/archive/2026-11-24-terra-transition-pin-preparation.md) |
| 2 | Certify the candidate from the graph and complete Step 2 signing | waits for the complete promise-graph implementation (Maintainer, 2026-11-30): the roster, stored-hash, failed-canary and promise-blocks plans with their second plans, applicability, then a three-host fill; then review current pin corrections, fill host gaps and resolve the changed signing driver | [certification plan](plans/2026-11-24-graph-release-certification.md), `release/REANCHOR_RUNBOOK.md` |
| 3 | ~~Rules by role: operator and developer guides, shorter entry, retired Cairn router~~ | done | [archived role-route plan](plans/archive/2026-11-25-role-entry-routes.md), [#79](https://github.com/MSUHydrogeology/cairn/issues/79) |
| 3 | ~~Copy vendor skills without overwriting local edits~~ | done | [archived skill-copy plan](plans/archive/2026-11-25-skill-copy-refresh.md) |
| 3 | ~~Refuse symlinks and Windows junctions in Cairn's checkout~~ | done | [archived gate plan](plans/archive/2026-11-25-cairn-checkout-no-links.md) |
| 3 | Existing local skill link with unverified ownership | checkout owner resolves before the gate can pass in that checkout | [accepted proposal](proposals/archive/2026-11-24-terra-step3-tightening.md) |
| 3 | ~~Who may carry out a push you ordered; who runs the handoff clean-up when you are remote~~ | done | [archived delegation plan](plans/archive/2026-11-25-ordered-push-and-handoff-cleanup.md) |
| 3 | ~~Issues close as part of the plan that completes them, not at a release~~ | done | [archived plan](plans/archive/2026-11-25-one-plan-summary-and-issue-closeout.md) |
| 3 | ~~The proposal and plan templates state the change several times before the work (an In brief line, a summary, then Context or Source proposal); keep one summary~~ | done | [archived plan](plans/archive/2026-11-25-one-plan-summary-and-issue-closeout.md) |
| 3 | ~~Retire Cairn's tracked vendor wrapper~~ | done | [archived wrapper plan](plans/archive/2026-11-25-retire-cairn-vendor-wrapper.md) |
| 3 | How the Maintainer delegates decisions | same proposal | [#84](https://github.com/MSUHydrogeology/cairn/issues/84) |
| 3 | ~~Fix Meter attribution across all three providers~~ | done | [archived plan](plans/archive/2026-11-27-meter-provider-attribution.md) |
| 3 | Verify live Meter attribution for Codex, Claude and Antigravity | Codex verified; remaining live provider checks open | [plan](plans/2026-11-27-meter-live-attribution.md) |
| 3 | Real-use meter comparisons and `Tokens` retirement | check real v0.9 closeouts, then retire in same proposal | [meter plan](plans/archive/2026-11-04-metered-cost.md), [cost-per-plan](plans/archive/2026-11-23-cost-per-plan.md) |
| 3 | ~~Archive named documents and record plan costs in one command~~ | done | [archived plan](plans/archive/2026-11-26-explicit-file-archive.md) |
| 3 | ~~Keep routine measurements local and give retained release records their own directory~~ | done | [archived measurements plan](plans/archive/2026-11-25-keep-measurements-local.md), [proposal](proposals/archive/2026-11-24-codex-local-measurements.md) |
| 3 | ~~Ship planning-board rules to adopters~~ | done | [archived guidance plan](plans/archive/2026-11-25-adopter-board-model-guidance.md) |
| 3 | ~~Help agents find and use installed modules during ordinary work~~ | done | [archived proposal](proposals/archive/2026-11-26-codex-find-and-use-installed-modules.md) |
| 3 | ~~Ship all four model tiers and frontier task mappings to adopters~~ | done | [archived guidance plan](plans/archive/2026-11-25-adopter-board-model-guidance.md) |
| 3 | The Consumer: a removal pass after each release | prototype done; first live pass after the tag | [archived plan](plans/archive/2026-11-27-consumer-prototype.md), [module](modules/consumer.md) |
| 3 | Have the Consumer compare current agent models on representative tasks with and without a rule. Use outcomes and effort to flag rules that still help, add work, or misdirect agents. | done, optional method added to the procedure | [archived pilot](plans/archive/2026-11-25-consumer-rule-trial-pilot.md), [accepted proposal](proposals/archive/2026-11-25-codex-consumer-rule-trials.md), [Consumer proposal](proposals/archive/2026-11-20-claude-consumer-removal-pass.md) |
| 3 | ~~Give drain a bounded GitHub issue preview~~ | done | [archived plan](plans/archive/2026-11-27-drain-issue-intake.md) |
| 4 | ~~Consolidate security tooling~~ | done | [policy plan](plans/archive/2026-11-26-split-release-scan-policy.md), [shared code plan](plans/archive/2026-11-26-share-network-security-helpers.md), [Git-reader plan](plans/archive/2026-11-26-share-prose-git-reader-pin.md) |
| 5 | ~~Simplify signing setup and reviewed routine pin updates~~ | done | [archived signing plan](plans/archive/2026-11-26-simplify-ordinary-signing.md) |
| 5 | Move the committed signing record | resolve changed-driver signing, then obtain separate approval for the fixed-path switch | [accepted proposal](proposals/archive/2026-11-26-codex-simplify-signing.md), [move decision](proposals/archive/2026-11-24-codex-local-measurements.md) |
| 6 | Add a short pre-cut step, "Consolidate `## Unreleased` for human readers": collapse multi-plan arcs, drop superseded bullets, keep internal test and ceremony changes out of adopter bullets (or in one brief maintainer note), check Major/Minor and Added/Changed/Fixed order | before the v0.9 cut; found at the 0.8.1 cut | `release/RELEASE_PROCESS.md`, `CHANGELOG.md` |
| 6 | A second signing, for every frozen-file change in steps 3 to 5 | refresh the native-test roster and clear whole-tree integrity | `release/REANCHOR_RUNBOOK.md` |
| 6 | Check whether the Maintainer can correct the trial layout page without opening code | manual check at the cut | [layout trial](plans/2026-11-20-layout-page-trial.md) |
| 6 | ~~Build and verify a Cairn ZIP without its `dev/` workspace~~ | done | [archived plan](plans/archive/2026-11-26-release-zip.md), [#75](https://github.com/MSUHydrogeology/cairn/issues/75) |
| 6 | Verify Cairn’s first installable release ZIP | close #94 once the published asset is verified | [#94](https://github.com/MSUHydrogeology/cairn/issues/94), [ZIP plan](plans/archive/2026-11-26-release-zip.md) |
| 6 | ~~Shuffled release spot check~~ | done | [plan](plans/archive/2026-11-28-shuffled-release-spot-check.md) |
| 6 | Check the published v0.8.0 tag through both routes in Windows Git Bash | any time | `install/PROVENANCE.md` |
| 6 | Recount review passes under the one-round rule | at the end | [proposal](proposals/archive/2026-11-20-claude-one-round-reviews.md) |

## Parked: the big picture

Kept until the Maintainer picks them up; none is authorized work. Detail: long board, "Parked: the big picture".

- The tightening must remove more than the defect arc added; nobody counts that yet.
- The meter's place: keep it and make it earn it. Does he read its totals?
- How heavy the supporting scripts are: about 62,000 lines outside the tests (2026-11-21).
- Cost data and how the work is run: [historical cost snapshot](release/README.md#historical-snapshot) (`agent-step-costs.md`).

## v0.10

- Find the repository root by a marker ([#90](https://github.com/MSUHydrogeology/cairn/issues/90)) and repoint live links when archiving ([#91](https://github.com/MSUHydrogeology/cairn/issues/91), part 3). [Release decision](proposals/archive/2026-11-20-claude-v09-defect-arc.md).
- A layout page for each project's code, built after the trial: [proposal](proposals/archive/2026-11-20-claude-code-layout-page.md).
- Turn architecture findings into verified improvements. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#architecture-improvement).
- Clarify what Cairn adds, what it installs, and how to try it. [Evidence](strategy/2026-11-27-codex-adopter-architecture-and-documentation.md#adopter-documentation).
- Outside adopter interview and testimonial: [strategy note](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial: long board, "Outside correctness trial".
- A release module for adopters that ship software: [#82](https://github.com/MSUHydrogeology/cairn/issues/82), [#83](https://github.com/MSUHydrogeology/cairn/issues/83); it reuses step 6's keep list.
- Ship the test graph and its guidance to adopters via the testing module: [Step 2 proposal](proposals/archive/2026-11-23-claude-faster-testing.md).
- Test the Consumer end to end on rules and test removals across current models, checking adherence, retained promises, outcome quality, and effort. Then decide whether to ship it as an optional adopter module. [Prototype decision](proposals/archive/2026-11-27-codex-consumer-prototype.md), [pilot](plans/archive/2026-11-25-consumer-rule-trial-pilot.md).
- Scientific-software dimensions and governance: [#19](https://github.com/MSUHydrogeology/cairn/issues/19).
- A cooperative budget guard and unattended loop: [proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md).
- One local oversight website: [strategy note](strategy/2026-11-10-claude-local-oversight-website.md) and its [tabs](strategy/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).
- The four-view comparison on Cairn's code map: long board, v0.10 table.

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Review-load check: measure on 2026-11-30.
- Watch the new review header, and proposals written at medium tier: keep watching.
- Report only live install-report slots: with the next change to that test.
- Decision rights after the collaboration agreement's removal: when a real conflict reaches a decision.
- Naming sections and proving all were handled: when a second rule needs it.
- Stale feature lists, withdrawal records that lose their reasoning, pre-reviewed revisions, revisions that drop sections, stale dispositions: on a repeat.
- Evaluate Cairn Plain Language: late January 2027.
- Stage re-pins in a clean worktree; warn at session start when a pin is stale: if the trouble recurs.
- A quickstart that adapts to the project; more adopter-facing count checks: when adopters ask.
- Check instruction changes at pull-request merge: when such a pull request is about to merge.
- Remove `upgrade --documentation-plan-moved`: in the release that stops upgrades from 0.8 (the Maintainer names it).

## Onboarding

The reading and tour tasks below are not yet confirmed done. They ask for no
extra ceremony.

* Try the session-start skill; its implementation is `dev/tools/session.py`.
* Read `docs/methodology/lifecycle.md` for the proposal/plan lifecycle.
* Read `docs/methodology/coordination.md` for shared-tree coordination.
* Read `dev/modules/dual-review.md`; fresh independent review is the standing
  procedure, and an outside read is the Maintainer's call.
* Read `dev/modules/onboarding/dev-tour.md` for the worked lifecycle example.
* Review capability tiers and commit attribution with
  `dev/modules/onboarding/agent-team-onboarding.md`.
