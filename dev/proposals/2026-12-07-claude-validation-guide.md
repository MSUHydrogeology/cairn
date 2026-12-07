# Validation guide: does the code meet its scientific objectives?

**Author**: Claude Sonnet 5.5 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: bright lines only

## Decision summary

Cairn adds one short shipped guide for validation: a project keeps a list of its scientific objectives, the check that judges each, and the reference for it. The guide names three checks (solved right, unchanged, right science) and ships as text, not as a tool, a pass-or-fail gate, or part of the test graph.

Proposed paths: `templates/modules/team-gated/validation.md` (the module and its install wiring are the plan's to name).

## Context

The Maintainer, 2026-12-07: "'unit testing' 'benchmarking' and 'validation' are three separate ideas." Issue [#19](https://github.com/MSUHydrogeology/cairn/issues/19) asks for the same gap to be closed. The strategy note [Benchmarking and validation](../strategy/2026-12-07-claude-benchmarking-and-validation.md) read LHM and modflow_tools and found:

- Both already treat "solved right" as code: LHM checks a water balance each hour and five exchange identities each day; modflow_tools' `diagnose` judges a run's mass-balance error against a limit.
- Known-solution cases are missing in both: LHM lists five analytic solutions and two intercomparisons, all to-do; I found none in modflow_tools (search incomplete).
- "Did the answer change?" is solved and shipped: the scientific-operator guide's result check, with tolerance and allowed differences.
- Scoring against observations is a scorecard a scientist reads (LHM's `postprocess --snow`), not a test.

What no project is asked to do today is state its scientific objectives.

## Proposal

One guide, about 500 words, built on the three checks:

1. **Solved right (verification).** Conservation and bound checks in the code, plus small known-solution cases. Reference: the equation's own answer. A miss is a defect.
2. **Unchanged (regression).** A pointer to the shipped result check. No new text.
3. **Right science (fit).** A scorecard against observations. Metrics and thresholds are stated before the run; several thresholds are scored where the choice is arbitrary; missing data count as missing; data used to fit the model are kept apart from data used to judge it. That last point is standard practice and I did not see it in either adopter. Raw scores stay in the private run location; a tracked summary carries only approved non-private facts. A scientist, not an agent, accepts a poor fit.

**The objectives list.** One short table in the project's own records: objective, the check that judges it, the reference, who accepts a miss. The guide supplies the table shape; the content is the project's.

**Offer trigger.** The guide is offered when the scientific-operator guide is in use, or observation data or a comparison command exists.

**Not in the test graph.** A validation run touches most of the code, takes minutes to days, and is judged against a reference that goes stale when observations change. The graph stores pass or fail for a few selected tests and cannot see that. Small known-solution cases that run in seconds may still be ordinary tests guarding a promise such as "conserves mass"; whether they may is decision 2 below.

**What it touches.** One new template, the module list, and a pointer in the scientific-operator guide. No Python. **Cost to keep:** one page; the risk is that the objectives list becomes paperwork, so the guide asks for one line per objective.

## Rationale

A wrong number is science's main risk, so validation goes first. Naming the three checks lets a project say which one it lacks, and the objectives list makes "does it do what we said" a thing that can be asked.

## Alternatives considered

- **Do nothing.** The Operator guide covers regression only; nothing asks for objectives.
- **Pass-or-fail gates on scores.** Rejected: a fixed threshold becomes a target to tune against (LHM's snow design guards against exactly this).
- **A validation tool.** Rejected for now; two adopters need to want the same one first.
- **Put it in the test graph.** Rejected: see above.
- **One framework with benchmarking.** Rejected: they share the run record only.

## Documentation / doctrine surface

A new shipped template, module list entry, install manifest and fidelity manifest change (hence standard), and one pointer line in the scientific-operator guide. No change to `AGENTS.md`, rationale or rule files. Routing per [`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md).

## Evidence / verification plan

Numbers above are the strategy note's, which read documents and ran nothing. The plan will recheck each adopter fact against the source it cites, and run `tests/check_cairn.py` and the scaffold `--manifest` dry run. No test suite for text. One scientific check belongs in the guide's own worked example: a known-solution case compared with a value the code did not compute, which would catch a reversed sign or a unit slip. The guide must state that example, not claim it works until an adopter runs it.

## Signals the change is wrong

- A project writes the objectives list once and never opens it again.
- A third adopter's checks fit none of the three categories.
- Scientists read "solved right" as "validated".

## Decisions the Maintainer must make

1. **Words** (note, question 1): adopt LHM's split, where "verification" means solved right and "validation" means right science, or use "validation" for all three? Recommendation: LHM's split, since it is the established usage.
2. **Known-solution cases** (question 2): may small ones sit in the test graph as promises, or must every one stay outside? Recommendation: fast ones may, long ones run as Operator runs.
3. **Acceptance** (question 4): who records a scientist's acceptance of a poor fit, and does a release state its validation status in its notes? Recommendation: the scientist records it with the run; release notes state it only for a release that claims skill.
