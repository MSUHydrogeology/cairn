# Cairn — development board

Keep one row per item and put evidence in the linked record. Before the cut, check the completed rows against the changelog and remove the release table. **Keep this page under 2,000 words.**

Run `python dev/tools/board.py` for open proposals and plans. Add `--maintainer` for decisions awaiting the Maintainer. See the [board rules and standing directions](rules/planning-board.md).

## Where Cairn stands

- **Latest published release** [v0.12.0](https://github.com/MSUHydrogeology/cairn/releases/tag/v0.12.0) came out on December 16, 2026. See the [release notes](../CHANGELOG.md#0120--2026-12-16) and [archived installer ZIP](https://doi.org/10.5281/zenodo.25306585). [CITATION.cff](../CITATION.cff) lists earlier releases.
- **Next** on `0.13-dev`, improve Cairn’s internal architecture and simplify how teams install and maintain it.

## Waiting on you

- **Waiting on Maintainer**: Merge `master` into `0.13-dev` before starting v0.13. That branch still lists v0.11.0 as the latest release. Keep its records of [issue #129](https://github.com/MSUHydrogeology/cairn/issues/129) and the v0.12.0 version DOI.
- **Waiting on Maintainer**: Approve the [Consumer trial on Cairn](measurement/consumer.md).
- **Waiting on Maintainer**: Name the second adopter and its starting date, and approve that [Consumer trial](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md).

## v0.12

All 78 rows are complete. See the [v0.12.0 changelog](../CHANGELOG.md#0120--2026-12-16) and the final table at `e5844cf15`. Earlier records call this release v0.11.1.

## v0.13

Improve Cairn’s internal architecture. Review the tools and tests together, align modules and documentation with the code, and offer a pure Markdown installation. Simplify code, tests, and rules wherever they repeat the same work. Earlier decisions call this release v0.12.

| Step | Item | Next | Record |
|---|---|---|---|
| 1 | Run the Consumer’s pass on Cairn after the v0.12.0 tag. | Await Maintainer approval to test whether it catches the planted bad cuts. | [Consumer record](measurement/consumer.md) · [module](modules/consumer.md) · [proposal](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md) |
| 2 | Reorganize the full test suite by capability to reduce unrelated selections. Preserve public Promise checks. | Ground the proposal in published research and established practice. Trace tests to Promises, narrow Guards, share fixtures, and separate installer inventory, behavior, and end-to-end checks. Replay real edits including Step 37, plus one edit per tested file. Compare selections, automatic checks, and elapsed time. | Maintainer, 2026-12-15. Aim for a median of three or fewer test files per single-file edit. Step 37 on Mac went from 45 + 3 to 44 + 4. For per-file case times, see the local copy in *dev/scratch/2026-12-16-windows-linux-case-times.csv*. |
| 2 | Audit test selection across programming styles in all ten languages. | Compare the reference models and reader tests with the language features each plugin supports. Try edits to functions, methods, types, and shared data where applicable. Change a body and its Promise separately. Check which tests run for the edited symbol, its direct caller, and unrelated code. Distinguish missing examples from incorrect selections. | [Direct caller trials](plans/archive/2026-12-15-direct-caller-parity.md#implementation-evidence) · [Reference verifier](../reference-model/reference_cli.py) · Maintainer, 2026-12-16 |
| 2 | Review all shipped tools for shared functionality alongside the test review. | Compare the folder layout with a bottom-up account of the code, callers, and tests. | [Architecture assessment](measurement/architecture_review.md) |
| 2 | Review the architecture of all Cairn documentation. | Map the folders and reading paths for people and agents. Trace each workflow back to the rules, tools, and examples. Separate public guidance from internal records, and identify gaps, duplication, and misplaced material. | [Documentation plan](DOCUMENTATION_PLAN.md) · Maintainer, 2026-12-16 |
| 2 | Assess the release process from the sweeps through publication. | Use the v0.12 cut to identify slow steps, repeated work, and waits for decisions. Recommend which steps to automate, simplify, remove, or leave to human judgment. | [Release process](release/RELEASE_PROCESS.md) · Maintainer, 2026-12-16 |
| 2 | Review how `quality_check.py` and `_quality_check/` use shared components. | Trace calls to Session, Prose, Security, and the installer. Use v0.12 examples such as links to files omitted from the ZIP to decide which checks to reuse, add, or leave to reviewers. Weigh runtime and false alarms. | [Shared components](tools/_quality_check/source.py) · Maintainer, 2026-12-16 |
| 2 | Improve the Consumer’s detection of obsolete scripts and misleading usage instructions. | Check whole commands for live callers, working examples, and evidence of recent use. Distinguish test references and historical mentions from active workflows. Try the audit reporter and Windows binding script, alongside a rarely used but necessary tool. | [Consumer](modules/consumer.md) · Maintainer, 2026-12-16 |
| 2 | Streamline code, tests, and rules. | Identify repeated work and propose what to share, simplify, or remove while preserving the checks that matter. | Maintainer, 2026-12-15 |
| 2 | Add agent-instruction tests to the test graph. | Propose how to check an agent’s actions in a disposable project. For example, does it ask before recording a missing path? | Maintainer, 2026-12-15 |
| 3 | Design test examples for each Cairn module. | Each example should give an adopter's agent a task to try and an expected result to check. Reuse the reference models where they fit. Needs a proposal. | [Module roster](../docs/templates.md) |
| 3 | Align module names, documentation, and examples with the tools each module installs. | Propose how to improve or retire [legacy-agent](../templates/modules/team-gated/legacy-agent.md) and [domain-agents](../templates/modules/team-gated/domain-agents.md), then find a useful home for [claim-check](../templates/modules/default-on/claim-check.md) and its `archive.py`. | [Module roster](../docs/templates.md) |
| 3 | Ship `quality_check` to adopters. | Propose which checks projects can share, how they supply their own rules, and when their agents should run each check. Keep Cairn-specific rules local. | [Quality check proposal](proposals/archive/2026-12-16-codex-test-support-and-tools.md#decision-summary) · Maintainer, 2026-12-16 |
| 3 | Explore how Cairn’s modules and architecture reviews should reflect what a scientific project delivers and who maintains it. | Compare a coupled model with a modeling toolkit. Try checks for scientific validity, numerical tolerances, and traceable results. Identify what both can share and how stewardship affects review. | [#19](https://github.com/MSUHydrogeology/cairn/issues/19) |
| 4 | Offer a pure Markdown installation for teams that want the methodology alone. | Propose how to install and use it without Python. | [Maintainer’s direction](https://github.com/MSUHydrogeology/cairn/commit/127c630a06a5fc2df2927d867da64557b0546e28) |
| 5 | Consumer trial on a second adopter with the planted bad cuts. | Await the Maintainer's choice of adopter (LHM suggested), starting date and run approval for the first pass. | [Proposal](proposals/archive/2026-12-09-claude-strengthen-the-consumer.md) |

## Deferred follow-ups

Revisit each item when its trigger occurs.

- Revisit the [budget guard and unattended loop](proposals/archive/2026-11-05-codex-budgeted-unattended-work.md) when the Maintainer schedules unattended work.
- At v1.0, revisit upgrade support and file retirement.
- Outside adopter interview and testimonial. Resume when an outside adopter agrees to participate. [Survey strategy](strategy/2026-10-27-antigravity-adopter-survey-instrument.md#recommendation).
- Independent adopter feedback and the outside correctness trial. Resume when an outside science team agrees to try Cairn end to end.
- Try the [benchmarking guide](../templates/modules/team-gated/benchmarking.md) on an adopter project. Resume when an adopter uses the guide to design a benchmark or update a baseline.
- Try the [verification and validation guide](../templates/modules/team-gated/validation.md) on an adopter project. Resume when an adopter uses the guide to design a known-answer check or assess fit against observations.
- Look up known vulnerabilities in conda-forge packages (Basilisk). Deferred until Basilisk offers batch requests, smaller responses, or a complete result for a named artifact in one request. [Archived plan](plans/archive/2026-12-02-basilisk-conda-forge-audit.md).
- Evaluate Cairn Plain Language: late January 2027.
