# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md).

## Where Cairn stands

- **Latest release:** Cairn [0.10.1](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.10.1) came out on 2026-12-07, DOI [10.5281/zenodo.24956958](https://doi.org/10.5281/zenodo.24956958). Earlier releases are described in the [changelog](../CHANGELOG.md), and their DOIs are in [`CITATION.cff`](../CITATION.cff).
- **Now:** v0.11 is active on `0.11-dev`: make sure everything Cairn has built is well built and used as it should be. Its focus and work list are in order in its section below.
- **Future:** v0.12 takes up unattended operation and the monitoring Dashboard. Work that waits on an outside event is under "Deferred follow-ups" below: an outside adopter's interview and trial, the conda-forge vulnerability lookup, and the evaluation of Cairn Plain Language in late January 2027.

## Waiting on you

- **Waiting on Maintainer**: Turn on the security settings for Cairn's repository on GitHub (step 1 of the accepted host security proposal).
- **Waiting on Maintainer**: Two one-time checks from the release-preflight note: is GitHub's release immutability on for Cairn, and does Zenodo's v0.10.1 record preserve the release ZIP?
- **Waiting on Maintainer**: A yes on host, file count and time for the Consumer run on modflow_tools (Step 8 row).
- **Waiting on Maintainer**: Apply Cairn's label manifest: `python dev/tools/bootstrap_github_labels.py` (`--force-update` also rewrites three descriptions; dev/tools deeper pass, finding 5).

## v0.11

Focus (Maintainer, 2026-12-07): make sure everything Cairn has built is well built and used as it should be. A few tools may be retired; that is not the aim. Step 0 is the Consumer's pass. Step 1 is the rule fixes that come before the audits, and the release steps: the check of how promises and guards are scoped and the preflight (Maintainer, 2026-12-08). Step 2 is the audits, which are likely to bring more work. Step 3 is the refinements to tools and rules. Step 4 is the reference model in the other languages, so it is ready for the steps after it. Steps 5, 6 and 7 are benchmarking, validation and security. Step 8 is the adopter trials; the Maintainer wants the layout-page trial done in this release.

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | ~~Have the release procedure add the Consumer's post-tag pass to the next version's board at each tag~~ | done | [release procedure](release/RELEASE_PROCESS.md) · `eb3c755b3` · `dd0df0a08` |
| 0 | ~~Run the Consumer's pass after the v0.10.1 tag~~ | done | [Consumer module](modules/consumer.md) · [record](release/consumer.md) · [rule-cuts proposal](proposals/archive/2026-12-08-claude-consumer-rule-cuts-v0101.md) · `c9c96e171` |
| 1 | ~~Simplify the push rule ("Ordered remote actions"): replace the five-field recorded-order requirement with plain `git push` semantics on non-release branches when asked in chat, while keeping `master`, tags, force-pushes and unattended runs off-limits~~ | done; the push rule follows a chat request | [proposal](proposals/archive/2026-12-08-claude-simplify-the-push-rule.md) · [AGENTS.md](../AGENTS.md) · [collaboration rules](agent_collaboration.md#ordered-remote-actions) · [shipped AGENTS.md](../templates/core/AGENTS.md) · [shipped collaboration rules](../templates/core/dev/agent_collaboration.md) · the Maintainer's words in this row's commit |
| 1 | ~~Revise the review guidance: a missing check is not a finding by itself, and a review does not change how the test graph works~~ | done | [proposal](proposals/archive/2026-12-07-claude-review-guidance-no-graph-changes.md) · `4dde15104` · `226063120` |
| 1 | ~~Name `archive.py`, `test_coupling.py` and `push_signed_release.sh` in the records that should point to them~~ | done; the assessment note is archived | [assessment note](strategy/archive/2026-12-07-claude-dev-tools-assessment.md) · `f95dbbaeb` |
| 1 | ~~Guidance on how tightly to write promises, with one promise level per project: outward by default, strict where the Maintainer sets it~~ | done | [proposal](proposals/archive/2026-12-08-claude-promise-tightness.md) · `741026682` |
| 1 | ~~Add a release step that checks promises and guards are scoped narrowly enough and are still useful~~ | done | [proposal](proposals/archive/2026-12-07-claude-release-scope-check.md) · `a7e40a51c` · `928b3daa` · [testing rule](rules/testing.md) · [release procedure](release/RELEASE_PROCESS.md) · the Maintainer's words in this row's commit |
| 1 | ~~Release preflight: cheap checks first, and an install from the ZIP before publishing~~ | done; the first v0.11 cut confirms the try-out commands; two one-time checks wait on the Maintainer | [proposal](proposals/archive/2026-12-07-claude-release-preflight.md) · [note](strategy/archive/2026-12-04-codex-v011-release-preflight.md) · `2feb73286` · `2a7e05ec` |
| 1 | ~~Have the release procedure open each changelog section with a short paragraph on what the release is for, with the emphasis settled with the Maintainer~~ | done | [release procedure](release/RELEASE_PROCESS.md) · the Maintainer's words in this row's commit |
| 1 | ~~Keep a work claim until its item is archived, so the closeout, archive and board commits after the main commit are not reported as unclaimed~~ | done; `aeaec7299` builds it, `2cb8b27ab` closeout | warnings at `0b4ad307a`, `3035efc18` and `39454254e` · [post-commit release](tools/_intent/cli.py) · the Maintainer's word in this row's commit · [proposal](proposals/archive/2026-12-08-claude-hold-a-claim-until-archive.md) |
| 1 | ~~Have `archive.py` repoint relative links inside the documents it moves, not only links to them~~ | done | links repaired by hand after archiving at `87d69d483` and `d0d2b9b34` · [archive tool](tools/archive.py) · [archive tests](../tests/test_archive.py) · this row's commit |
| 2 | ~~Assess every tool in `dev/tools/`: is it used, does it work, does it need more investment~~ | done; both notes archived with a disposition for each finding and open question | [assessment note](strategy/archive/2026-12-07-claude-dev-tools-assessment.md) · [deeper pass](strategy/archive/2026-12-08-claude-dev-tools-deeper-pass.md) · [one prune path](proposals/archive/2026-12-07-claude-one-prune-path.md) · [prune plan](plans/archive/2026-12-08-one-prune-path.md) · [prose rule](proposals/archive/2026-12-07-claude-prose-rule-matches-practice.md) · [prose rule plan](plans/archive/2026-12-08-claude-prose-rule-matches-practice.md) |
| 2 | Retire `verify_stems.py` and the stem citation style | accepted at standard tier; its plan awaits review | [plan](plans/2026-12-08-retire-verify-stems.md) · [proposal](proposals/archive/2026-12-08-claude-retire-verify-stems.md) |
| 2 | Install only the configured forge's label tool, and have the install and upgrade guides set the forge | accepted at standard tier; its plan follows the verify_stems retirement (both edit the install rows) | [proposal](proposals/2026-12-08-claude-install-label-tool-for-configured-forge.md) |
| 2 | ~~Audit `tests/security_manifest.py`: is each of its four lists still used as described, and is pinning 328 tests by exact name the best way to do that job; before the test reorganization~~ | done; marks in test source, shown on Mac and Windows; Linux at release certification | [plan](plans/archive/2026-12-08-native-marks-in-test-source.md) · [proposal](proposals/archive/2026-12-08-claude-native-marks-in-test-source.md) · [audit note](strategy/archive/2026-12-08-claude-security-manifest-audit.md) · [manifest](../tests/security_manifest.py) · the Maintainer's word in `fe143e7b2` |
| 2 | ~~Keep test-graph results in each host's shared store: certify in the main checkout or a worktree, check clones before deleting them, and have the runner convert the previous store format itself~~ | done | [proposal](proposals/archive/2026-12-08-claude-keep-graph-results-in-the-shared-store.md) · `db3faf5d8` |
| 2 | ~~Have the Consumer sort each test it lists against the testing rule: checks a stated promise; pins wording, a hash, a count or an order; follows a past bug's path; or tests a private function's internals~~ | done; the first pass after the v0.11 tag reads its signals | [proposal](proposals/archive/2026-12-08-claude-consumer-sorts-tests-by-the-testing-rule.md) · [testing rule](rules/testing.md) · [Consumer step 3](modules/consumer.md) · `5bbfa1abd` · `test_coupling.py` now skips nested worktrees at `f03e788e4` · the Maintainer's words in this row's commit |
| 2 | ~~Remove `upgrade --documentation-plan-moved`~~ | done; older projects use the tagged v0.10.1 guide | [proposal](proposals/archive/2026-12-07-claude-remove-documentation-plan-moved.md) · `b218efc09` · `47d78667e` |
| 3 | Have every tool find its folder and the project root through `repo_root.py`; drop the pre-0.8 `tools/` fallback | accepted at light tier; implementation follows the `session.py` split, which adds `tool_dir()` | [proposal](proposals/2026-12-08-claude-every-tool-uses-repo-root.md) |
| 3 | Split `session.py` into components that serve as Cairn's shared helpers; before the Meter rebuild | accepted at heavy tier; its plan is ready to implement | [plan](plans/2026-12-08-split-session-py.md) · [proposal](proposals/archive/2026-12-07-claude-split-session-py.md) |
| 3 | Rebuild the Meter as one tool in components, retire Pulse, and print the usage report table in the terminal at `session-end --handoff` | accepted at heavy tier; its plan follows the `session.py` split | [proposal](proposals/2026-12-07-claude-meter-and-pulse-split.md) · [design note](strategy/2026-12-07-claude-meter-and-pulse-structure.md) · the Maintainer's words in this row's commit |
| 3 | Organize the tests by component after each split: the tests that call `session.py` first, then the Meter's | accepted at standard tier, full regroup; its plan follows the manifest audit and the split | [proposal](proposals/2026-12-07-claude-split-session-tests.md) |
| 3 | Restructure the test graph into a language-neutral core with a plugin per language, as one `test_graph.py` command; MATLAB at parity with Python | accepted at standard tier; plan 1a awaits its review; plans 1b and 2 after the `session.py` split | [plan 1a](plans/2026-12-08-test-graph-package-and-one-command.md) · [proposal](proposals/2026-12-08-claude-language-neutral-test-graph-core.md) · [#116](https://github.com/MSUHydrogeology/cairn/issues/116) |
| 4 | Reference model: add R, C++, Fortran, C, Julia, Java, Rust and JavaScript, with a graph plugin for each | accepted at heavy tier; plan (a) moved into the test-graph core restructure; plans (b) to (d) follow it, each plugin at parity | [proposal](proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md) · [note](strategy/2026-12-07-claude-reference-model-in-many-languages.md) · [#114](https://github.com/MSUHydrogeology/cairn/issues/114) · [MATLAB and Python parity](plans/archive/2026-12-07-native-test-graph-parity.md) |
| 5 | Benchmarking guide: how well does the code perform? | accepted; its plan is next | [proposal](proposals/2026-12-07-claude-benchmarking-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) |
| 6 | Validation guide: does the code meet its scientific objectives? | accepted; its plan is next | [proposal](proposals/2026-12-07-claude-validation-guide.md) · [design note](strategy/2026-12-07-claude-benchmarking-and-validation.md) · [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 7 | Host security tools as a second layer beside Cairn's own checks | accepted; its plan is next; the Maintainer turns the settings on and reads the alerts | [proposal](proposals/2026-12-07-claude-host-security-layer.md) · [strategy note](strategy/2026-12-04-claude-host-security-tools.md) |
| 8 | Run the Consumer on modflow_tools, then decide whether to offer it | accepted at light tier; the run waits on the Maintainer (see Waiting on you) | [proposal](proposals/2026-12-07-claude-revisit-the-consumer-offer.md) · [v0.10 trial](release/consumer.md#scientific-fixture-trial) |
| 8 | Adopter layout-page trial | ready to implement | [trial](plans/2026-11-20-layout-page-trial.md) |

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
