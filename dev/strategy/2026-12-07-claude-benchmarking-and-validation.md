<!-- claim-check-allow: docs/theory/verification.rst, dev/rules/model_runs_for_plans.md, dev/rules/run_rules.md, tests/benchmarks/README.md, tests/benchmarks/baselines.md, docs/user_guide/verifiability.md, modflow_tools/review/diagnose.py -->
# Benchmarking and validation: two ideas beside unit testing

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: the two v0.11 design rows in [`dev/PLANNING.md`](../PLANNING.md) (benchmarking; validation); [#19](https://github.com/MSUHydrogeology/cairn/issues/19); the shipped [`scientific-operator`](../../templates/modules/team-gated/scientific-operator.md) guide

## Summary

Cairn should offer benchmarking and validation as two short guides, not a framework, not a tool, and not part of the test graph. **Benchmarking** asks "how fast and how large?" and compares the code with its own earlier numbers on the same machine. **Validation** asks "does the code meet its scientific objectives?" and compares it with known solutions or observations. Validation splits into three checks: is the arithmetic right, did the answer change, and is the science right. Both reuse the run record the Operator guide already ships. Write validation first: a wrong number is science's main risk. No Cairn tool until two adopters need the same one. This note authorizes no work.

## The question

The Maintainer, 2026-12-07: "We now need to expand our lens to focus on two new questions: 'How well does the code perform?' and 'Does the code accomplish its scientific objectives?'" On the graph: "Do we really need the graph for this? This seems really pretty different." And: "'unit testing' 'benchmarking' and 'validation' are three separate ideas."

## Method

I read, at Cairn `21209ab12`: the [Operator](2026-12-02-claude-operator-role.md), [promise-graph](archive/2026-11-30-claude-the-promise-graph.md) and [adoption-levels](2026-12-02-claude-adoption-levels.md) notes, the archived [scientific-operator plan](../plans/archive/2026-12-04-codex-scientific-operator.md), the shipped guide, `templates/core/OPERATOR.md`, #19 and #113. In LHM at `9e8e2e977`: `RULES.md`, `dev/rules/run_rules.md`, `dev/rules/model_runs_for_plans.md`, `docs/theory/verification.rst`, the user guide's timing options, and the openings of the run-comparison, snow-evaluation, exchange-timing and benchmark-case documents. In modflow_tools at `11e1129f`: `tests/benchmarks/README.md`, `tests/benchmarks/baselines.md`, the pytest settings, `docs/user_guide/verifiability.md`, the CLI reference and its mass-balance check.

Not done: I ran nothing, and read docs, not the comparison or scoring code. I did not search modflow_tools' tests for analytic cases, or look for LHM timing records outside Git. The recommendation is wrong if a third adopter's checks fit none of these categories.

## Findings

1. **Both adopters already separate "solved right" from "right science".** LHM's verification page says verification "demonstrates that the numerical implementation correctly solves the governing equations", distinct from validation. Its checks run inside every model run: a water balance each hour (reported above 1e-8 m), and five exchange identities each day that stop an online run (tolerances 1e-9 and 1e-6). modflow_tools' `diagnose` judges a finished run's mass-balance discrepancy against a configured limit. In both, *verification* (a check that the code solves its equations correctly) is code, not a separate procedure.
2. **Known-solution cases are missing in both.** LHM lists five analytic solutions and two intercomparison benchmarks, all marked to-do; a November note found three of eight published cases usable. In modflow_tools I found none (search incomplete).
3. **"Did the answer change?" is solved and shipped.** LHM compares each stage's output with a Base run, names an allowance for every intended difference, and treats an unexplained difference as a finding ("never something to relax away"). modflow_tools writes provenance manifests and answers "why are today's results different from yesterday's?" with `verify` and `provenance diff`. Cairn's scientific-operator guide already ships this as the result check with tolerance, allowed differences and a private run record.
4. **Scoring against observations is a scorecard, not a test.** LHM's `postprocess --snow` reports bias, error and hit-and-miss counts, scores extra thresholds "so no one tunes T to the data", and leaves cloud days out rather than counting misses. No pass or fail; a scientist reads it. modflow_tools has `calibrate`, which sets up fitting to observations but does not score.
5. **Only modflow_tools has a benchmark practice.** An opt-in pytest marker, excluded by default, about 30 s in all, records wall time and peak memory to JSON. A compare tool flags a change over 25%, plus two hard limits. A tracked baselines page names commit and machine. MODFLOW's own run time is left out "by design". LHM records each CLI step's wall time with `--timings`, and forbids overlapping runs when wall time is measured, but has no baseline or comparison that I found.
6. **Benchmarks in the test tree already cost the graph.** On 2026-12-07 modflow_tools moved 76 ignored benchmark outputs out of `tests/`; they stopped the graph recording (#113).
7. **Why the graph does not fit (my reasoning).** The graph selects the few tests a promise edit touches and stores pass or fail. A model run touches most of the code, takes minutes to days, and answers a question a plan chose (LHM: "a run answers a question about the model; it is not a test"). Its result is a number judged against a reference that goes stale when observations or the machine change, which no promise hash sees.

## How the two differ

| | Benchmarking | Validation |
|---|---|---|
| Compared with | the code's own earlier numbers, same machine and environment | a known solution, a recorded known-good run, or observations |
| Result | a noisy measurement: needs repeats and a stated noise level | repeatable: a residual, a difference, or scores |
| Case | small, standard, public or synthetic; sizes chosen to show scaling | known-solution cases (synthetic); real regions and observations (often private) |
| A miss means | a trade-off the developer weighs with the Maintainer | a defect (solved wrong), a finding (changed), or the scientist's judgement (fit) |
| Out of date when | the machine, environment or case changes | the reference, observations, period or physics change |
| Runs when | a plan claims or risks speed or memory; before a release | a plan touches numerics or physics, per its run budget; a release that claims skill |

**Shared:** the run record (commit, environment, inputs, command, numbers), the private run location, and the rule that case, reference and tolerance are fixed before the run. **Not shared:** the reference, noise handling, who judges a miss, and the trigger.

## Options

1. **Do nothing.** The Operator guide covers regression checks, but nothing asks a project to state its scientific objectives or to time anything.
2. **Two short guides (recommended).** Text only, each offered by its own trigger.
3. **Guides plus a benchmark-compare tool.** Rejected for now: only one adopter has one.
4. **Put them in the test graph.** Rejected: finding 7, and finding 6 shows the cost.
5. **One combined framework.** Rejected: they share only the run record, which ships.
6. **Pass-or-fail gates on validation scores.** Rejected: a fixed threshold becomes a target to tune against (LHM's snow design guards against exactly this). The scientist judges fit.

## Recommendation

**A validation guide, first.** It names three checks and asks a project to keep one short list: each scientific objective, the check that judges it, and its reference.

- **Solved right (verification).** Conservation and bound checks inside the code, plus small known-solution cases. Reference: the equation's own answer. A miss is a defect. Small cases that run in seconds can be ordinary tests that guard a promise ("conserves mass"); long cases run as recorded Operator runs.
- **Unchanged (regression).** Point to the shipped result check.
- **Right science (fit).** A scorecard against observations: metrics and thresholds stated before the run, several thresholds where the choice is arbitrary, missing data counted as missing, and data used to fit the model kept apart from data used to judge it (standard practice, assumed, not seen in either adopter). The record and raw scores stay in the private run location; a tracked summary carries only approved non-private facts. A scientist, not an agent, accepts a poor fit, and the acceptance is recorded with the run.

**A benchmarking guide, second,** harvested from modflow_tools. Fixed cases at two or three sizes, each repeated, with the noise measured before a threshold is set. Record machine and environment; never time overlapping runs. Raw outputs stay outside Git and every test folder; headline numbers, commit and machine go in a tracked baselines page. The Maintainer weighs a reported slowdown.

**Offer triggers.** Validation: the scientific-operator guide, observation data or a comparison command exists. Benchmarking: a benchmark folder or marker exists, or a proposal claims a speed or memory change.

**Left to each project:** its cases, metrics, tolerances, observation data, scoring and comparison commands, and which machine is the reference.

**Residual risk.** The objectives list can become paperwork.

## Open questions

1. Word choice: adopt LHM's split, where "verification" means solved right and "validation" means right science, or keep "validation" for all three checks?
2. May small known-solution cases sit in the test graph as promises, or should every known-solution case stay outside it?
3. Does benchmarking cover whole-model runs (LHM's step timings) or only code components (modflow_tools excludes the solver)?
4. Who records a scientist's acceptance of a poor fit, and does a release state its validation status in its notes?
5. Which machine is a project's benchmark reference when agents work on several?

## Fold-up note

N/A: this note is about Cairn's own design; its sources are two adopters.
