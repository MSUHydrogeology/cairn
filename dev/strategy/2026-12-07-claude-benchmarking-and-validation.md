<!-- claim-check-allow: docs/theory/verification.rst, dev/rules/model_runs_for_plans.md, dev/rules/run_rules.md, tests/benchmarks/README.md, tests/benchmarks/baselines.md, docs/user_guide/verifiability.md, modflow_tools/review/diagnose.py -->
# Benchmarking and validation: two ideas beside unit testing

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-07
**Status**: draft
**Type**: design-exploration
**Surfaces this would feed**: the two v0.11 design rows in [`dev/PLANNING.md`](../PLANNING.md) (benchmarking; validation); [#19](https://github.com/MSUHydrogeology/cairn/issues/19); the shipped [`scientific-operator`](../../templates/modules/team-gated/scientific-operator.md) guide

## Summary

Cairn should offer benchmarking and validation as two short guides that help an adopter design its own benchmarking and its own validation. They are not a framework, not a tool, and not part of the test graph. Each guide is driven by the science: it draws on the published practice for its kind of check, gives a clear structure to design with, and centres on designing appropriate synthetic cases (small made-up inputs whose correct answer is known in advance). What a project needs depends on its science, data, machines and budget, so the guides pose the design questions and decide none of them. **Benchmarking** asks "how fast and how large?" against the code's own earlier numbers. **Validation** asks "does the code meet its scientific objectives?" against known answers or observations, through three checks: solved right, unchanged, right science. Both reuse the run record the Operator guide already ships. No Cairn tool until two adopters need the same one. Cairn develops both guides against its small reference model, where every right answer is known. This note authorizes no work.

## The question

The Maintainer, 2026-12-07: "We now need to expand our lens to focus on two new questions: 'How well does the code perform?' and 'Does the code accomplish its scientific objectives?'" On the graph: "Do we really need the graph for this? This seems really pretty different." And: "'unit testing' 'benchmarking' and 'validation' are three separate ideas."

Later the same day, on the benchmarking guide: "This should help adopters design benchmarking. What they need depends on a lot of factors. None of those decisions are something to make here." And: "This should be focused around designing appropriate synthetic tests, for instance." Asked whether the validation guide should likewise help adopters design their validation: "Yes, the validation guide should be exactly that. Both it and the benchmarking guide should be driven by the science. They should be well-researched and offer clear structures to help the adopters design their own implementations, and identify appropriate cases to develop,"

This revision follows that direction. Choices the first draft made for adopters (case sizes, triggers, which machine, whether small cases enter the graph, release-note status) are now questions each guide poses.

## Method

I read, at Cairn `21209ab12`: the [Operator](2026-12-02-claude-operator-role.md), [promise-graph](archive/2026-11-30-claude-the-promise-graph.md) and [adoption-levels](2026-12-02-claude-adoption-levels.md) notes, the archived [scientific-operator plan](../plans/archive/2026-12-04-codex-scientific-operator.md), the shipped guide, `templates/core/OPERATOR.md`, #19 and #113. In LHM at `9e8e2e977`: `RULES.md`, `dev/rules/run_rules.md`, `dev/rules/model_runs_for_plans.md`, `docs/theory/verification.rst`, the user guide's timing options, and the openings of the run-comparison, snow-evaluation, exchange-timing and benchmark-case documents. In modflow_tools at `11e1129f`: `tests/benchmarks/README.md`, `tests/benchmarks/baselines.md`, the pytest settings, `docs/user_guide/verifiability.md`, the CLI reference and its mass-balance check.

For "How Cairn develops the guides" (added later on 2026-12-07 by Claude Fable 5.2) I read the [reference-model note](2026-12-07-claude-reference-model-in-many-languages.md), the two guide proposals' evidence plans, and the Python and MATLAB reference-projects proposal with its second review at `62caebc76` on `0.10.1-dev`.

Not done: I ran nothing, and read docs, not the comparison or scoring code. I did not search modflow_tools' tests for analytic cases, or look for LHM timing records outside Git. For the published sources under "Research the guides draw on", I checked each one's publisher or index record (authors, venue, volume, pages, DOI) and its abstract or table of contents, but did not read the full texts. The recommendation is wrong if a third adopter's checks fit none of these categories.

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
| Synthetic case | size is a dial the project controls; the known answer only guards against a "faster" wrong run | the known answer is the point: the case is built so a plausible error shows |
| A miss means | a trade-off the project weighs | a defect (solved wrong), a finding (changed), or the scientist's judgement (fit) |
| Out of date when | the machine, environment or case changes | the reference, observations, period or physics change |
| Typical trigger (each project chooses) | a change claims or risks speed or memory | a change touches numerics or physics |

**Shared:** the run record (commit, environment, inputs, command, numbers), the private run location, and the rule that case, reference and tolerance are fixed before the run. **Not shared:** the reference, noise handling, who judges a miss, and the trigger.

## Options

1. **Do nothing.** The Operator guide covers regression checks, but nothing asks a project to state its scientific objectives or to time anything.
2. **Two short design guides (recommended).** Text only, each offered by its own trigger; each gives a structure and asks questions, and sets no project's answers.
3. **Guides plus a benchmark-compare tool.** Rejected for now: only one adopter has one.
4. **Put them in the test graph.** Rejected: finding 7, and finding 6 shows the cost.
5. **One combined framework.** Rejected: they share only the run record, which ships.
6. **Cairn-set pass-or-fail gates on validation scores.** Rejected: a fixed threshold becomes a target to tune against (LHM's snow design guards against exactly this). The guide explains that risk; whether a project gates anything is its own call.
7. **Guides that prescribe answers** (fixed sizes, metrics, tolerances, triggers). Rejected by the Maintainer, 2026-12-07: what a project needs depends on too many factors.

## Recommendation

Two design guides, each with the same shape: what the check is for, a structure to design with, how to design synthetic cases, and the questions the project answers for itself. Cairn sets the structure; the project sets every value. Their order on the board is the board's.

**The validation guide.** Structure: list each scientific objective, the check that judges it, and its reference, across three checks.

- **Solved right (verification).** The centre of the guide. It helps a project pick case types whose exact answer the code did not compute, and says what each catches and cannot: an analytic solution; a manufactured solution (choose the answer, derive the source term that produces it, check the code recovers it); a conservation, symmetry or bound identity; a limiting or degenerate case; a convergence test (refine the grid or step and check the error falls at the method's stated order); a metamorphic relation (a known change to the input, such as doubling a domain or swapping two axes, that must change the output in a known way, for code with no exact answer); and comparison with another code. For each case the project names the plausible error it would catch (a reversed sign, a unit slip, an off-by-one boundary), uses the smallest size that exercises that error, fixes the tolerance before the run with its basis (round-off or the method's order), and shows the case can fail by breaking the code on purpose once.
- **Unchanged (regression).** Point to the shipped result check.
- **Right science (fit).** Shorter, as design questions: which metrics, stated before the run; several thresholds where one would be arbitrary; how missing data counts; how data used to fit the model is kept apart from data used to judge it; who accepts a poor fit and where that is recorded. The record and raw scores stay in the private run location.

**The benchmarking guide.** Structure: the claim the number supports (speed, memory, scaling), the case, the method, the comparison, where results live.

- **Synthetic cases, the centre.** A size parameter the project controls; content fixed or generated from a recorded seed; sizes that show the scaling the claim is about; a check that each run still gives the case's known answer, so a faster run is not a wrong one; a stated boundary of what the timer includes. The guide says what such cases cannot show (behaviour on real data).
- **Method.** Warm-up, repeats, noise measured before any threshold is set, the spread reported and not only the best run, machine and environment recorded, no overlapping runs.
- **Results.** Raw outputs outside Git and every test folder (finding 6); a tracked summary names commit and machine.

**Questions each guide poses and does not answer.** Validation: which objectives matter; which case types fit the equations; whether small known-solution cases become ordinary tests that guard a promise in the graph; whether a release states validation status. Benchmarking: whole-model runs or components; which machine is the reference; what triggers a run; who weighs a slowdown. Both: when the check runs.

**Offer triggers.** Validation: the scientific-operator guide, observation data or a comparison command exists. Benchmarking: a benchmark folder or marker exists, or a change claims a speed or memory effect.

**Residual risk.** The objectives list can become paperwork; a long catalogue of case types can read as a checklist to complete rather than a menu to choose from.

## How Cairn develops the guides

The reference model is a one-dimensional groundwater model that Cairn keeps for its own development and does not ship. Its specification fixes every right answer, including which checks ought to exist. Cairn uses the Python and MATLAB copies in four ways. All four wait on the reference-projects proposal, which is awaiting the Maintainer's Decision on `0.10.1-dev`.

1. **Work each guide's design once.** Cairn fills in the validation guide's list (each objective, the check that judges it, its reference) and the benchmarking guide's five parts for the reference model. The validation proposal says its worked example must be run before the guide claims it works; Cairn can now run it without waiting for an adopter.
2. **Measure what each case type catches.** Plant one known defect at a time in a copy: a reversed pumping sign, a wrong conductance at the join between zones, a cell index off by one, a wrong time-step factor, a unit slip. Record which cases fail. The guide's statements of what each case type "catches and cannot" then rest on a measured table as well as the literature. The first row exists: in the review's probe, a parabola-shaped answer gave only round-off error (2e-15 to 7e-14) on every grid, so it cannot measure a convergence rate. For benchmarking, plant a slowdown whose cost grows with the square of the size, and a faster change that gives a wrong answer. Record whether the designed benchmark shows the first and refuses the second.
3. **Try the guide on a fresh agent.** Give an agent that has not seen the specification one copy of the model without its tests, with the guide, and ask it to design the checks. Compare its design with the specification: the case types it found, those it missed, and any case that cannot fail. Repeat with the MATLAB copy to see whether the guide depends on the language. Revise the guide where the design went wrong.
4. **Measure the benchmarking method's own advice.** On the Mac, in each language, record how many warm-up runs pass before times settle and how much repeats differ. The guide's advice on warm-up, repeats and noise then has one measured example per language.

**What the reference model cannot show.** It is one small model with one kind of physics on one processor. It says nothing about memory at real size, reading and writing large files, or parallel runs. Its synthetic observations show the validation procedure, not skill against a real system. So each guide is also read against one real project: modflow_tools' baselines page for benchmarking, as the proposal says, and LHM's verification page for validation. Only counts and findings from those enter Cairn's record.

**Residual risk.** A list of planted defects becomes a target. A guide revised until its designs catch every one is fitted to this model. Keep some planted defects from the guide's author until the end, which is the same split the validation guide teaches.

## Research the guides draw on

Checked 2026-12-07 against publisher, OSTI, Crossref or index records and each work's abstract or table of contents. I did not read the full texts. The guide author reads each one in full before the guide relies on a specific passage. Each entry says what the record supports.

- **Verification and validation:**
  - Oberkampf and Roy, *Verification and Validation in Scientific Computing*, Cambridge University Press (2010). It has parts on code verification, solution verification, and validation and prediction. A second edition, retitled *Verification, Validation, and Uncertainty Quantification in Scientific Computing*, appeared in 2025.
  - Roache, *Verification and Validation in Computational Science and Engineering*, Hermosa Publishers (1998). A book on verifying and validating computer codes.
  - Salari and Knupp, *Code Verification by the Method of Manufactured Solutions*, Sandia report SAND2000-1444 (2000), doi:10.2172/759450. It sets out the manufactured-solution procedure, and its blind tests show which coding mistakes the method can and cannot expose.
  - Refsgaard and Henriksen, *Advances in Water Resources* 27(1):71-82 (2004), doi:10.1016/j.advwatres.2003.08.006. A consistent vocabulary (verification, validation, domain of applicability) and quality-assurance framework for water models.
- **Testing code with no exact answer:**
  - Kanewala and Bieman, *Information and Software Technology* 56(10):1219-1232 (2014), doi:10.1016/j.infsof.2014.05.006. A review of 62 studies; it names the oracle problem (no exact answer to compare with) as a central difficulty.
  - Chen et al., *ACM Computing Surveys* 51(1), article 4 (2018), doi:10.1145/3143561. A review of metamorphic testing as an answer to the oracle problem.
- **Judging fit:**
  - Klemeš, *Hydrological Sciences Journal* 31(1):13-24 (1986), doi:10.1080/02626668609491024. A hierarchy of tests that generalises the split-sample test. Passing is necessary, not sufficient, for a model to be adequate.
  - Bennett et al., *Environmental Modelling & Software* 40:1-20 (2013). A review of numerical, graphical and qualitative performance methods, with a five-step evaluation procedure.
- **Benchmarking:**
  - Hoefler and Belli, SC15 (2015), doi:10.1145/2807591.2807644. Twelve rules for reporting performance. A survey of 120 papers found reporting inadequate.
  - Georges, Buytaert and Eeckhout, OOPSLA (2007):57-76, doi:10.1145/1297105.1297033. Statistically sound timing in the presence of non-determinism.
  - Mytkowicz et al., ASPLOS (2009):265-276, doi:10.1145/1508244.1508275. Measurement bias from small setup changes; it proposes randomising the setup.
  - Kalibera and Jones, ISMM (2013):63-74, doi:10.1145/2464157.2464160. How many repeats a target precision needs, at each level from build to iteration.

## Open questions

1. Is the development work above added to the two accepted proposals? It is more evidence work than their evidence plans name, so it is the Maintainer's to add.
2. May a shipped guide's worked example describe the reference model in words, given that adopters do not receive the model?

The word choice is settled: the Maintainer chose the standard split on 2026-12-07 ("verification" means solved right, "validation" means right science). The earlier questions 2 to 5 (graph placement of small cases, whole-model or component benchmarks, recording a poor-fit acceptance and release status, the reference machine) are now each adopter's, posed in the guides above.

## Fold-up note

N/A: this note is about Cairn's own design; its sources are two adopters.
