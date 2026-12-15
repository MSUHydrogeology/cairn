<!-- cairn-internal-ref-allow: docs/methodology/rationale.md docs/methodology/lifecycle.md docs/methodology/dual-review.md reason=methodology reference — a reference to Cairn's published methodology, not an installed local file -->

Agents: read `AGENTS.md`, then use this guide for the project.

# Cairn

<!-- promises: Explains Cairn’s purpose and routes readers to a first install, the worked guide, or the project rules. -->

![Cairn — stacked stones trail-marker logo with project tagline](docs/assets/cairn-banner.svg)

[![DOI](https://zenodo.org/badge/1244751141.svg)](https://doi.org/10.5281/zenodo.23500751) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![Language: Python](https://img.shields.io/badge/Language-Python_3.12%2B-blue.svg)](https://www.python.org/) [![Documentation: GitHub Pages](https://img.shields.io/badge/Documentation-GitHub_Pages-blue.svg)](https://msuhydrogeology.github.io/cairn/)

Cairn helps scientists develop software with AI coding agents and keep the reasoning behind the code. You decide which changes to make. Your project keeps the proposals, reviews, decisions and checks in Git alongside the work.

Six months from now, a colleague might ask, *“Why did we exclude ice-affected days from the streamflow comparison?”* With Cairn, they can find the reviewer’s question, your decision and the evidence behind it, even if they use a different AI tool.

[Try one change](docs/quickstart.md) · [Explore a water budget](examples/scientific-minimal/README.md#running-the-example) · [Install Cairn](install/BOOTSTRAP.md) · [Browse the guides](docs/README.md)

![Chats end; the repository keeps the record. An agent session today, a different AI tool next week and a new colleague next year all read and write the same files: the project's rules for agents, the proposals recording what was decided and why, the plans recording how it was checked, and the code with its tests.](docs/assets/shared-record-across-sessions.svg)

## What it provides

- **A second look before you build.** A fresh reviewer questions the assumptions in a proposal while you can still change the design. [Cairn Plain Language](docs/plain-language.md) asks the agent to tell you what it measured, what it assumed and what it left unchecked.
- **A way to catch a shared mistake.** An agent can reverse a sign in both a formula and its test. The [water-budget example](examples/scientific-minimal/) shows how a hand calculation and a deliberately wrong input expose errors that agreement alone can miss.
- **A record of which tests still count.** Code declares the behavior it promises. Tests name the promises they guard. The optional [test graph](docs/testing.md) uses those links across ten languages to select affected tests and reuse results whose inputs still match.
- **Feedback on how you work.** With your consent, [Meter](docs/measuring-costs.md) estimates agent usage by plan step and shows how much it could assign. [Session handoffs](docs/learning-from-sessions.md) let the team spot recurring problems across agents and decide which ones warrant a change.

You can [read the method](docs/methodology/) on its own or install editable instructions and local tools in your project. The files stay with you when you switch agents. The [quickstart](docs/quickstart.md) includes PowerShell steps for Windows.

## How the work moves

After installing Cairn, you can start the [streamflow example](#a-toy-example-asking-for-a-new-feature) with a request like this.

> Propose a way to compare our model with daily stream-gauge records. Show me how you'd handle missing days and different units, and how we'd catch a wrong conversion. Stop before writing code.

Look for the assumptions you need to judge and a check with a known answer. A typo can go straight to a fix. For a substantive change, you choose how much review it needs under the project's rules.

![Three lifecycle paths: trivial work takes the direct path; light work keeps implementation and final verification on its accepted proposal; standard and heavy work retain plan triage and required reviews, checks and fences. Heavy adds one Security Review, at the plan stage. A change gets the heavy tier when it alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not. When in doubt, take the lighter lane and say why. Ordinary uncertainty takes the lighter lane with a reason; stop on a newly discovered trust boundary. Every step is a commit.](docs/assets/three-lanes-of-change.svg)

For a substantive change, the agent and the human responsible for the project (the Maintainer) share the work.

1. The agent proposes the change, explains alternatives and names what would show the design is wrong.
2. A fresh reviewer questions the design. The author records how each concern was handled.
3. You decide whether to proceed and choose a review tier. Light work stays on the proposal. Non-trivial standard and heavy changes get a plan with acceptance criteria.
4. The agent implements the change and records the checks, failures and omissions. Light work records verification on the proposal. Standard and heavy work follow the plan's review requirements.
5. The agent archives the completed record. You can follow the decision and review history in Git.

Security-sensitive work has additional requirements. The [lifecycle](docs/methodology/lifecycle.md) explains how Cairn sorts changes and where those boundaries apply.

Review is by a fresh reviewer who did not write the work. A fresh session of the same AI tool is sufficient. The Maintainer can request another model or a person for a particular review. Each review records who wrote it and the evidence it considered. The [review guidance](docs/methodology/dual-review.md) gives the questions to ask at each stage.

![One review at every stage, by a reviewer who did not write the work and who questions its foundations in writing. A different model or a person adds more distance only when the Maintainer asks, and every review names its reviewer, so that distance is on the record.](docs/assets/dual-review-independence.svg)

The written record is useful in its own right. It lets you revisit a decision, pick up unfinished work, or understand a scientific assumption without needing the original chat. It is also work to maintain: if the process obscures the change or costs more attention than it saves, it needs to be simplified.

## A toy example: asking for a new feature

In this illustration, the team wants to compare simulated streamflow with observations. You choose the standard tier so the team can review the plan for matching gauges and checking the calculations.

| Step | Who | What happens |
| --- | --- | --- |
| **1. Proposal** | The agent, before any code | Writes one short file. **Why:** validation is done by hand in a notebook today, so it is rarely rerun after the model changes. **The change:** read daily discharge records for each gauge, match each gauge to its model stream reach, and report the fit (Nash–Sutcliffe efficiency and percent bias) for each one. **The assumptions, stated:** gauges report cubic feet per second and the model cubic metres per second; missing days are skipped, never treated as zero. **Rejected:** keeping the notebook, because its results cannot be repeated after each change. **How a mistake would show up:** see step 5. |
| **2. Review** | A fresh agent session that did not write it | Asks: *"Gauge records flag days as ice-affected or estimated. Are those compared as if they were measured?"* The author revises: flagged days are left out of the fit, and the report says how many were left out. |
| **3. Decision** | You | Accept, and add one requirement from your own experience: the report also lists the date range each gauge covers, so a short record is never mistaken for a good fit. |
| **4. Plan** | The agent, then a fresh reviewer | Splits the work into steps (reader, matching, statistics, report) with how each will be checked. The reviewer confirms the plan delivers what you accepted, including your added requirement. |
| **5. Build** | The agent | Checks the arithmetic on a synthetic series with varying flow. Comparing it with itself should give an efficiency of 1 and zero bias. Predicting the observed mean every day should give an efficiency of 0. The agent also checks that 35.3147 cubic feet per second converts to about 1 cubic metre per second, then deliberately skips conversion to show the check fails. |
| **6. Code review** | A reviewer who did not build it | Tries to break it with a record that has gaps, a record that starts before the model run, and two gauges on one reach, and records what was tried and what happened. |

Next spring, ask a new agent, *“Find the decision about ice-affected days. Show me the record and tell me how many days the report excluded.”* The agent can trace the reason to the proposal and its review history. It needs the actual report to give you a count.

For a runnable scientific example, see the [water budget](examples/scientific-minimal/). Its illustrative proposal and plan show how to check a calculation against conservation of mass.

## Engineering practice and scientific judgment

Cairn gives agents a common set of working instructions: test the behavior being changed, check claims against the files and results, keep changes reviewable, and ask for a human decision where one is required.

For scientific software, those instructions also need the project's domain knowledge. A passing test does not establish that a model represents the right physical process. Units, conservation laws, reference data, numerical tolerances, and the limits of an interpretation need explicit checks and explanation.

So a change that touches a scientific assumption, such as a governing equation, a unit or sign convention, a boundary condition or a parameter default, names one check whose expected answer does not come from the code or from a test written from the same understanding. The implementer then makes the feared mistake on purpose and records that the check fails. The [proposal template](templates/core/dev/proposals/_template.md) sets out what the check must state.

![A test written from the same understanding as the code can share its mistake: with an outflow sign reversed in both, they agree and the test passes. One check whose expected answer comes from elsewhere, such as an analytical solution, a conservation law aimed at the risk, a trusted observation, an independent implementation or an expert's expectation written down first, disagrees with the code and shows the mistake.](docs/assets/independent-scientific-check.svg)

The [scientific example](examples/scientific-minimal/) shows the workflow around a mass-balance test. [The rationale](docs/methodology/rationale.md) explains the research and experience behind the method, including its limitations.

## Adapt it to your project

Start with [Scientific Starter](install/profiles/scientific-starter.yml) for a notebook or script, [Scientific Project](install/profiles/scientific-project.yml) for the full development process or [Scientific Team](install/profiles/scientific-team.yml) for concurrent work. Preview the modules before deciding.

Your project conventions and local instructions remain yours to change. Updates use a three-way merge so local customizations are retained, with conflicts resolved explicitly.

See [the on-ramp](install/on-ramp/README.md) for choosing a profile, [tool usage](docs/tool-usage.md) for the command-line helpers, and [the glossary](docs/glossary.md) for unfamiliar terms. Useful adaptations can be proposed back to Cairn.

## Getting started

**What you need:** Python 3.12+, Git, and any AI coding agent that can read and write files in a directory. Cairn uses only the Python standard library (zero third-party packages).

**Try it on a disposable repository.** The [quickstart](docs/quickstart.md) walks through one small change with one human and one agent. [Getting started](docs/getting-started.md) shows what to ask at each step and how to inspect the result.

Then choose how much to adopt:

- **Read the guidance.** Use [the methodology](docs/methodology/) as a handbook without installing anything.
- **Install into a project.** Follow the [Install Guide](install/BOOTSTRAP.md). Choose and verify a release before running its code. Review the proposed profile and file list with your agent before installing. Verify the installed files before customizing them.

For an existing scientific codebase, the [readiness report](install/codebase-readiness-report.md) helps identify gaps in tests, data handling, reproducibility, and scientific assumptions before choosing a configuration.

## Status and limits

Cairn is in active development. This checkout is version **0.12.0** (2026-12-15). See [the changelog](CHANGELOG.md) for its changes.

Cairn was developed by Anthony Kendall through work on [modflow_tools](docs/case-studies/modflow_tools.md) and [LHM](docs/case-studies/lhm.md), and this repository uses the method for its own development. These are deployments by the same human maintainer, not independent adoptions.

There is no controlled study showing that Cairn improves development outcomes. An adoption by someone outside its development remains an outstanding test; no outside project has run the install yet. The method draws on established practices, but its benefits and costs need to be judged in use. [Related practices](docs/related-practices.md) describes the overlap with decision records, lab notebooks, pre-registration, and code review.

## Safety

AI coding agents can read files, run commands, and send repository content to their model provider. Keep secrets, credentials, private paths, embargoed datasets, and unpublished results out of agent-readable material. Check the permissions and data-handling terms of the agent you use.

Cairn's scanners and integrity checks have limits; a clean result is not proof that a file or operation is safe. Read [the security statement](SECURITY.md) before installing third-party instructions or running agents on sensitive work.

[Contribute](https://github.com/MSUHydrogeology/cairn/blob/master/CONTRIBUTING.md) · [Documentation plan](https://github.com/MSUHydrogeology/cairn/blob/master/dev/DOCUMENTATION_PLAN.md) · [Project site](https://msuhydrogeology.github.io/cairn/)

## Repository guide

| Directory | Contents |
| --- | --- |
| [docs/methodology/](docs/methodology/) | The methodology: decisions, review, roles, session continuity, and rationale. |
| [templates/](templates/) | Instructions, document templates, and optional modules installed into a project. |
| [install/dimensions/](install/dimensions/) | How the configuration varies with the codebase and team. |
| [install/](install/) | Installation, upgrades, and integrity checks. |
| [tests/](https://github.com/MSUHydrogeology/cairn/tree/master/tests) | Cairn tests and their supporting tools. |
| [dev/release/](https://github.com/MSUHydrogeology/cairn/tree/master/dev/release) | Release machinery. |
| [docs/](docs/README.md) | Start here: a map of the guides. |
| [examples/](examples/) | Small repositories showing the workflow. |
| [docs/case-studies/](docs/case-studies/) | Accounts of using Cairn in research-software projects. |

## License and citation

All of Cairn (code, prose, templates, diagrams and the brand mark) is [MIT licensed](LICENSE) from release 0.9.0 on. Releases before 0.9.0 keep the licenses they shipped with.

If you use Cairn, see [CITATION.cff](CITATION.cff) for citation details. Cite using the DOI ([10.5281/zenodo.23500751](https://doi.org/10.5281/zenodo.23500751)) or the version and repository URL.
