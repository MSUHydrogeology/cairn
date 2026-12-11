# Cairn — development board

One line or row per item. Keep evidence, history, measurements and quotes in linked records. Keep completed release rows until the cut. **Keep this page under 2,000 words.**

`python dev/tools/board.py` lists open proposals and plans; `--maintainer` lists the lines below that start with **Waiting on Maintainer**. How to keep this board, the Maintainer's standing directions and the working rules not stated elsewhere: [`rules/planning-board.md`](rules/planning-board.md).

## Where Cairn stands

- **Latest release:** Cairn [0.11.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.11.0) came out on 2026-12-10, DOI [10.5281/zenodo.25076341](https://doi.org/10.5281/zenodo.25076341). Earlier releases are described in the [changelog](../CHANGELOG.md), and their DOIs are in [`CITATION.cff`](../CITATION.cff).
- **Now:** v0.11.1, a bugfix release, is active on `0.11.1-dev`. v0.12 follows on `0.12-dev` and focuses on unattended operation and the monitoring Dashboard. Work that waits on an outside event is under "Deferred follow-ups" below.

## Waiting on you

- **Waiting on Maintainer**: Resume work on the accepted [Meter handoff and coverage proposal](proposals/2026-12-10-codex-meter-handoff-and-coverage.md) when ready.
- **Waiting on Maintainer**: Approve the [Consumer trial on Cairn](measurement/consumer.md) after the v0.11.0 tag.
- **Waiting on Maintainer**: Name the second adopter and its starting date, and approve that [Consumer trial](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md).

## v0.11.1

A bugfix release: defects and repairs of existing capabilities (Maintainer, 2026-12-11). Work on `0.11.1-dev`.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | ~~Test graph: a strict xfail that fails as expected stores its traceback as the skip reason, so the whole run records nothing; the refusal drops its reason.~~ | done; fixed at `909b31246`, `tests/test_test_graph_port.py` green in the graph (169 passed, Python 3.13.13, Mac). | [#117](https://github.com/MSUHydrogeology/cairn/issues/117) |
| 1 | ~~Test graph on Windows: a CRLF working copy never matches its LF blob, so a clean tree refuses every run ("commit the test inputs"); LHM patched it locally.~~ | done; fixed at `7e7361318`, `test_test_graph_port.py` and `test_test_graph_git_reads.py` green in Mac graph (`202` passed), direct Windows VM CRLF check passed (`Python 3.13.17 ARM64`). | [Plan](plans/archive/2026-12-11-graph-crlf-working-copies.md) · [Proposal](proposals/archive/2026-12-11-claude-graph-crlf-working-copies.md) · [#126](https://github.com/MSUHydrogeology/cairn/issues/126) |
| 2 | Test graph speed: MATLAB's link completion re-derives every link on every command, so `certify` took 29 minutes on LHM (120 s with LHM's patch); the issue also asks the graph to store its links by blob id and to check every language reader for the same pattern. | Plan 1 opened (linear linking + command memo); awaiting plan review. Plan 2 (`facts.json` cache) follows. | [Plan 1](plans/2026-12-11-graph-linear-linking-and-command-memo.md) · [Proposal](proposals/archive/2026-12-11-claude-graph-link-speed.md) · [#130](https://github.com/MSUHydrogeology/cairn/issues/130) |
| 3 | Upgrade: the 0.11 layout migration refuses at each step without naming the next one, refuses the lock's own revision and its own lockfile, and the scaffold writes bytecode into Cairn's checkout. | Accepted at heavy tier; write the plan. | [Proposal](proposals/2026-12-11-claude-layout-migration-next-steps.md) · [#118](https://github.com/MSUHydrogeology/cairn/issues/118) |
| 4 | Adopter messages tell the user to run `install/`, which adopters lack; an upgrade leaves no environment record. | Accepted at heavy tier as revised; write one plan with #123 and #128. | [Proposal](proposals/2026-12-11-claude-adopter-environment-record.md) · [#120](https://github.com/MSUHydrogeology/cairn/issues/120) |
| 4 | Environment record: no page explains the five folder entries, and on Windows every folder value is refused because the root holds `:`. | Accepted at heavy tier; in the plan with #120 and #128. | [Proposal](proposals/2026-12-11-claude-environment-folders.md) · [#123](https://github.com/MSUHydrogeology/cairn/issues/123) |
| 4 | Test graph: a native test run (MATLAB) cannot see the project's recorded interpreters, so tests that call the project's Python fail in setup; LHM patched it by reading Cairn's environment file. | Accepted at heavy tier as revised; in the plan with #120 and #123. | [Proposal](proposals/2026-12-11-claude-native-runs-see-the-project-python.md) · [#128](https://github.com/MSUHydrogeology/cairn/issues/128) |
| 5 | Upgrade leaves references to renamed and retired tools, retired module blocks and duplicate onboarding items, and the guide stops before presenting new offers. | Accepted at heavy tier; write the plan. | [Proposal](proposals/2026-12-11-claude-upgrade-leftovers.md) · [#119](https://github.com/MSUHydrogeology/cairn/issues/119) |
| 6 | `RULES.md` still ships and is still called the rules router, though the layout no longer has one. | Accepted at heavy tier; write the plan. | [Proposal](proposals/2026-12-11-claude-retire-rules-md.md) · [#124](https://github.com/MSUHydrogeology/cairn/issues/124) |
| 7 | Seven messages misstate the problem or give an incomplete fix (remote, test graph, Meter, environment, security verification). | Messages accepted at light tier (implement after #120 settles); content check accepted at heavy tier, write its plan. | [Messages](proposals/2026-12-11-claude-messages-that-misstate.md) · [Content check](proposals/2026-12-11-claude-content-check-names-the-gap.md) · [#121](https://github.com/MSUHydrogeology/cairn/issues/121) |
| 7 | Test graph: `run -n` without pytest-xdist in the project's Python fails after the full analysis with a misleading "targets did not match" refusal. | Accepted at light tier; implement after the #126 plan. | [Proposal](proposals/2026-12-11-claude-workers-need-xdist.md) · [#131](https://github.com/MSUHydrogeology/cairn/issues/131) |
| 8 | Remote: hosts for several projects, and per-host environment variables. | Accepted at heavy tier with both revisions; write the plan. | [Proposal](proposals/2026-12-11-claude-remote-shared-hosts-and-env.md) · [#122](https://github.com/MSUHydrogeology/cairn/issues/122) |
| 9 | Meter and intents: a declared plan step cannot be ended, so a long session charges all later work to that plan; the status line reads like a fault. | Accepted at standard tier; write one plan with #129. | [Proposal](proposals/2026-12-11-claude-end-a-declared-step.md) · [#127](https://github.com/MSUHydrogeology/cairn/issues/127) |
| 9 | Work intents: archiving a plan from another session leaves claims held until that plan's archive open (20 in the v0.11 closeout). | Accepted at standard tier; in the plan with #127. | [Proposal](proposals/2026-12-11-claude-release-held-claims-at-any-archive.md) · [#129](https://github.com/MSUHydrogeology/cairn/issues/129) |
| 9 | Print the daily Meter report at handoff and count verified subagent replies consistently across refreshes. | Accepted at heavy tier. Implementation is on hold. | [Proposal](proposals/2026-12-10-codex-meter-handoff-and-coverage.md) |
| 10 | Consumer: a pass left uncommitted edits outside its worktree, and its new text named tools the next upgrade retired. | Accepted at light tier; implement before the v0.12 Consumer run. | [Proposal](proposals/2026-12-11-claude-consumer-leaves-the-checkout-clean.md) · [#125](https://github.com/MSUHydrogeology/cairn/issues/125) |
| 11 | Session start: shorten the skill dramatically and make its setup offers obvious, such as setting up the rules re-read after context compaction. Today the skill is 3,743 words and that offer is one paragraph near its end. | Accepted at heavy tier. Maintainer, 2026-12-11: "I think we need to make the session-start more obvious in its offers to set up things like the autocompaction rules-reread" and "Wow, yeah that session start skill needs to get dramatically shortened!" Plan opened; awaiting plan review with Security Review. | [Plan](plans/2026-12-11-shorter-session-start.md) · [Proposal](proposals/archive/2026-12-11-claude-shorter-session-start.md) · [Session-start skill](../templates/skills/session-start/SKILL.md) |
| 12 | Audit test selection for every file covered by Cairn’s tests. | Use the same representative edit to each covered file before and after the audit. Target a median of at most three selected test files per edit, and report which edits select the most. Substantially reduce whole-file guards by narrowing them to the promises and inputs the tests rely on. Record the before and after counts and justify each whole-file guard that remains. One input is the unsupported `tests/security/test_git_read_routes.py` guard on `templates/skills/_lib/tool_startup.py`: its fixture copies the self-hosted startup helper into both destinations. | [v0.11 audit](plans/archive/2026-12-09-test-runtime-and-guards.md) |
| 13 | Improve the ranking in Code Map’s existing `--recommend` command. | Compare against the v0.11 result: the known helper appeared in the top five for 1 of 7 historical jobs. | [Replay record](plans/archive/2026-12-09-architecture-outline-and-comparison.md#maintainer-decision-on-the-replay--2026-12-09) |
| 13 | Use the existing display encoder for Code Map’s older `--changed` and `--release` summary outputs. | Fix in the same pass as step 13. | [Residual in the Code Map plan](plans/archive/2026-12-09-architecture-outline-and-comparison.md#shown-working) |

## v0.12

Focus (Maintainer, 2026-12-07): unattended operation and the monitoring Dashboard, moved from v0.11. The Consumer runs wait for v0.12 (Maintainer, 2026-12-11).

| Step | Item | Next | Record |
|---|---|---|---|
| 0 | Run the Consumer's pass after the v0.11.0 tag | Await Maintainer approval for the Cairn trial with the strengthened module and its planted bad cuts. | [Consumer record](measurement/consumer.md) · [module](modules/consumer.md) · [proposal](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md) |
| 1 | A cooperative budget guard and unattended loop. | Write the plan for the accepted proposal after the Meter work in v0.10.1 and v0.11. | [Proposal](proposals/2026-11-05-codex-budgeted-unattended-work.md) |
| 2 | Cairn Dashboard: build the local release-board reader, then run its four-view visual pilot. | Write the plan for the accepted proposal. | [Proposal](proposals/2026-12-03-codex-local-dashboard-first-view.md) |
| 3 | Design test examples for each Cairn module. | Each example should give an adopter's agent a task to try and an expected result to check. Reuse the reference models where they fit. Needs a proposal. | [Module roster](../docs/templates.md) |
| 3 | Retire modules, or make them useful. First targets: the legacy module ([`legacy-agent`](../templates/modules/team-gated/legacy-agent.md)) and the specialist module ([`domain-agents`](../templates/modules/team-gated/domain-agents.md)). | Needs a proposal. Maintainer, 2026-12-11: "In our v0.12 I would like to look at retiring some of our modules, or making them useful. First targets are the legacy module and the specialist module." | [Module roster](../docs/templates.md) |
| 4 | An install option with no Python at all: Cairn as pure Markdown, for projects that want the methodology without its tools. | Needs a proposal. | [Maintainer's direction](https://github.com/MSUHydrogeology/cairn/commit/127c630a06a5fc2df2927d867da64557b0546e28) |
| 5 | Consumer trial on a second adopter with the planted bad cuts. | Await the Maintainer's choice of adopter (LHM suggested), starting date and run approval for the first pass. | [Proposal](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md) |

## Deferred follow-ups

Not scheduled; each returns when its trigger fires.

- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end.
- Try the [benchmarking guide](../templates/modules/team-gated/benchmarking.md) on an adopter project. Resume when an adopter uses the guide to design a benchmark or update a baseline.
- Try the [verification and validation guide](../templates/modules/team-gated/validation.md) on an adopter project. Resume when an adopter uses the guide to design a known-answer check or assess fit against observations.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
- Move the architecture analysis tools out of the test graph and into the architecture module's toolset, so the code map does not need the test graph. The Maintainer, 2026-12-09: "Mark as a deferred follow-up that the architecture analysis tools should be moved out of the test graph and into the architecture module toolset." And: "For architecture analysis tools, I mean both the parts that explain the language to the core, but also a core that maps the functional relationships in a comprehensible way." Returns when a project wants the architecture module without the test graph, or on the Maintainer's word. [Proposal](proposals/archive/2026-12-09-claude-strengthen-the-architecture-module.md). It touches the same readers as the v0.11 step 4 row "One reader interface for every language": whoever writes either proposal reads the other first.
