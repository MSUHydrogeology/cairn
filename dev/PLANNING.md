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

A tightening release: defects first, then the cost of testing, the rules and the security tooling, with a signing after step 2 and one at the end. Listing an item authorizes no work.

Finished rows are removed: step 1: 12, step 2: 13, step 3: 15, step 4: 1, step 5: 1, step 6: 2 (44 items). Their records are in `plans/archive/` and the changelog.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | ~~Ten strings in protected tools still name pre-0.8 folders (8 docstrings, a help text in two copies)~~; 4 labels optional (Option A kept), 2 kept on purpose | partial (**done**: 10 strings applied; remaining: step 2 signing) | [#104](https://github.com/MSUHydrogeology/cairn/issues/104), [proposal](proposals/2026-11-23-argon-step1-stale-tool-strings.md) |
| 2 | Make the test graph work here as it does in modflow_tools | Mac store filled on 2026-11-30 (125 files); Linux and Windows fills running; then `certify` on each | [design note](strategy/2026-11-30-claude-the-promise-graph.md) |
| 2 | Linux and Windows have not run the 2026-11-30 graph work (graph rules, roster, store lock, linked `.claude`) | at certification | `plans/archive/` |
| 2 | Each platform's graph holds only the tests flagged for it; an unflagged test is ignored there by `run`, `status` and `certify` | make the plain commands read the roster's flags (`system_independent`, `release_only`), then review which prose-only tests are flagged for the Mac alone | `pyproject.toml` > `[tool.test_graph_roster]`; all 125 ran on every host on 2026-11-30 |
| 2 | One Linux test fails under workers and passes alone (`test_verify_ref.py`, the forger case; three times so far) | make it reliable under load | `tests/test_verify_ref.py` |
| 2 | Two session-binding test files skip whole on Windows, and `certify` lists a skip as not green | accepted list, or a Windows fix | `tests/test_session_binding_untracked.py`, `tests/test_session_binding_gate_and_printing_hold.py` |
| 2 | ~~Certify step 2 and sign~~ | done 2026-11-30: two ceremonies, anchor `a4511279`; publishing is the Maintainer's | `dev/ceremony-record.md` |
| 2 | Restore the two retirement records in Cairn's own lock (`CLAUDE.md`, `RULES.md`), dropped by the 2026-11-30 fingerprint and lock correction | `upgrade --retire-wrapper NAME` in Cairn's tree; check `upgrade --plan --target .` offers neither back | `dev/.cairn/cairn-lock.yml`; Maintainer, 2026-11-30: "Make sure that steps 2 and 3 make it up on the board" |
| 3 | Existing local skill link with unverified ownership | checkout owner resolves before the gate can pass in that checkout | [accepted proposal](proposals/archive/2026-11-24-terra-step3-tightening.md) |
| 3 | Verify live Meter attribution for Codex, Claude and Antigravity | Codex verified; remaining live provider checks open | [plan](plans/2026-11-27-meter-live-attribution.md) |
| 3 | Real-use meter comparisons and `Tokens` retirement | check real v0.9 closeouts, then retire in same proposal | [meter plan](plans/archive/2026-11-04-metered-cost.md), [cost-per-plan](plans/archive/2026-11-23-cost-per-plan.md) |
| 3 | The Consumer: a removal pass after each release | prototype done; first live pass after the tag | [archived plan](plans/archive/2026-11-27-consumer-prototype.md), [module](modules/consumer.md) |
| 5 | Move the committed signing record | resolve changed-driver signing, then obtain separate approval for the fixed-path switch | [accepted proposal](proposals/archive/2026-11-26-codex-simplify-signing.md), [move decision](proposals/archive/2026-11-24-codex-local-measurements.md) |
| 6 | Add a pre-cut step: consolidate `## Unreleased` for human readers | before the v0.9 cut | `release/RELEASE_PROCESS.md`, `CHANGELOG.md` |
| 6 | Doc drift left from 2026-11-30: rewrite the release-process receipt steps, the amendment diagram and status text in three method pages, and the dual-review table | before the cut | `release/RELEASE_PROCESS.md` > The cut |
| 6 | Teach the re-pin tool's lock check to keep `adopter_deleted` records; every signing drops them today | before the second signing | `release/repin.py`; found by the independent reader, 2026-11-30 |
| 6 | The Git reader's file read still compares parent folders' timestamps, so under load the intent commit check cannot read the staged list and allows the commit | use the reader's own folder rule in `_checked_bytes`, update its pins (about 19); before the second signing | `templates/skills/_lib/git_read.py`; found 2026-11-30, the same fault fixed in ten other tools that day (`2972e548`, `01fdfecb`, `52033b5d`) |
| 6 | A second signing, for every frozen-file change in steps 3 to 5 | refresh the native-test roster and clear whole-tree integrity | `release/REANCHOR_RUNBOOK.md` |
| 6 | Check whether the Maintainer can correct the trial layout page without opening code | manual check at the cut | [layout trial](plans/2026-11-20-layout-page-trial.md) |
| 6 | Verify Cairn’s first installable release ZIP | close #94 once the published asset is verified | [#94](https://github.com/MSUHydrogeology/cairn/issues/94), [ZIP plan](plans/archive/2026-11-26-release-zip.md) |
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
- How the Maintainer delegates decisions, with the unattended work above: [#84](https://github.com/MSUHydrogeology/cairn/issues/84). Moved from v0.9 step 3 by the Maintainer, 2026-11-30.
- Look up known vulnerabilities in conda-forge packages (Basilisk): [proposal](proposals/2026-11-28-codex-basilisk-conda-forge-audit.md), reviewed, awaiting the Maintainer's Decision.
- One local oversight website: [strategy note](strategy/2026-11-10-claude-local-oversight-website.md) and its [tabs](strategy/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).
- The four-view comparison on Cairn's code map: long board, v0.10 table.

## Deferred follow-ups

Not scheduled; each returns when its trigger fires. Detail and records: long board, "Deferred follow-ups".

- Review-load check: measure on 2026-11-30.
- A session-start marker for the meter: [held proposal](proposals/2026-11-22-claude-meter-session-marker.md); when the Maintainer asks, or when a delegated agent's usage is mislabelled again.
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
