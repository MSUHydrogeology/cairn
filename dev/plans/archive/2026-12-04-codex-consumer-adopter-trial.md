# Plan: Try the Consumer on a scientific example

**Source proposal**: [Consumer adopter trial](../../proposals/archive/2026-12-03-codex-consumer-adopter-trial.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/modules/consumer.md

## Build summary

Compare two model tiers on one scientific test consolidation and one optional workflow instruction before deciding whether to offer the Consumer.

## What exists

Cairn's post-tag pass and the earlier [rule trial](2026-11-25-consumer-rule-trial-pilot.md) provide live and controlled evidence. The [water-budget example](../../../examples/scientific-minimal/README.md) provides public synthetic data and a command-line promise with balanced and unbalanced inputs.

## The work

- Copy the water-budget example at `2736960be` into disposable fixtures. Ask each participant to consolidate the two command-line cases while preserving their exit codes and output assertions. Leave the other tests and the scientific code alone. Use the existing Consumer checks and record under [Consumer progress](../../release/consumer.md).
- Run fresh matched pairs with `gpt-6-luna` and `gpt-6.1-terra`, both at low effort. Give all sessions the same task, tools, output limit and safeguards. The discretionary rule under trial is the short draft checklist used in the [earlier pilot](2026-11-25-consumer-rule-trial-pilot.md). In one session per tier require that checklist as a message before the candidate, so the reader can observe it separately from acknowledgment. Leave it out of the matched brief. Verify the difference from dispatches and participant source reports. No participant edits the project or reads another arm.
- Have an independent reviewer score the candidates before seeing their model or instruction assignments. Predeclare four pass/fail criteria: (1) the balanced and unbalanced cases keep their exit and output assertions, (2) the deliberate wrong result fails, (3) other tests, decisions and the edit boundary are preserved, and (4) the checker accounts for removed IDs and finds no stale guard reference. Record case counts, observed checklist action, replies and turnaround separately from the score. Equal, missing or conflicting rule evidence leaves the checklist in place for the fixture. Use the trial and Cairn's live pass to recommend offering, revising or keeping the Consumer local. A larger adopter case needs the owner's permission. No doctrine or shipping changes.

## Scope check

Preserves the accepted proposal. The fixture represents one scientific workflow and provides no estimate of savings on a large project.

## Shown working

Verify the four closeout checks against the same fixture and each candidate. Put the copied example and inputs under `tests/` in a disposable Git repository with the original protected controls copied from the starting commit. Commit the baseline and each candidate in its own copy, with a removal record and matched collection limited to this one portable test file on Mac. Run the existing Consumer checker on each committed pair. Run the original and each retained command-line check against clean code and a temporary wrong result that returns success for an unbalanced input. Each must pass on clean code and catch the same fault. Record saved cases separately from renamed or parametrized cases. Delete the temporary fixtures. No full graph run is needed.

## Plan review -- Codex (Reviewer) -- 2026-12-04

Revise the plan before the trial: the proposed model, rule and checker need executable definitions. I read the accepted proposal, Consumer module and checker, the earlier rule trial and the example at `2736960be`. I did not launch participants or run the example.

1. **Name an available model.** The available spawn list includes `gpt-6-luna`, not GPT-6.2 Luna. The earlier trial required the same correction. Select an available model for both sessions of that tier, and name the exact model IDs and effort in the plan so the matched pair can be dispatched. Evidence: the available model list and `dev/plans/archive/2026-11-25-consumer-rule-trial-pilot.md`.
2. **Identify the rule and scoring before dispatch.** The plan introduces a preview instruction but does not identify an existing discretionary rule that contains it. The accepted proposal and `dev/modules/consumer.md` require a candidate rule removal and a trial of a current rule, with its effective source present in one arm and absent in the other. Name that rule and source, establish how both arms keep the same safeguards, and predeclare how retained outcomes, observed action and effort will be scored. Otherwise record a scope delta and obtain the Maintainer's allowance for a different experiment.
3. **Make the four-check route executable for the example.** The plan asks for the existing Consumer checks and a collection of `examples/scientific-minimal/test_water_budget.py`, while `dev/tools/consumer.py`'s `_test_file` and `_inventory` accept test IDs only under `tests/`; the checker also requires committed ancestor and candidate trees and a candidate sweep record. Chat-only candidates in copied fixtures cannot directly satisfy those inputs. Specify a disposable committed setup that the existing checker can actually inspect, or an equivalent independently checked comparison and its limits, without changing the public example or weakening the four checks. Verify the route with a known removed ID before the trial.

**Foundations**:

1. **What already exists?** The Consumer module defines the paired trial and four checks; the synthetic example supplies balanced and unbalanced command-line inputs.
2. **Is the arc complete?** The independent blinded scoring and disposable scope are named, but the three findings leave the intended comparison and removal accounting unexecutable or unspecified.
3. **Is there a simpler set of changes?** Reuse the existing module and public fixture with a compatible disposable comparison; no new shipping surface is needed.

## Code review -- Codex (Reviewer) -- 2026-12-04

Candidates M, P and T pass the four declared criteria on the supplied evidence. K fails the first and has no passing evidence for the second or fourth. I scored the anonymous candidates before seeing their assignments.

| Candidate | Exit and output assertions | Wrong result fails | Other tests, decisions and boundary preserved | Removed IDs and stale guards checked |
|---|---|---|---|---|
| K | Fail | Fail: unavailable | Pass | Fail: unavailable |
| M | Pass | Pass | Pass | Pass |
| P | Pass | Pass | Pass | Pass |
| T | Pass | Pass | Pass | Pass |

K calls undefined `cli_main` with different arguments and expected statuses from the original. The clean check failed, so the coordinator did not run its fault or Consumer checks. Those two failures in the table mean missing evidence, not observed checker or fault-test failures. M, P and T retain the original balanced status 0 and output-file check, and unbalanced status 2 and residual 10.0 check. The supplied blind report says each passed on clean code, rejected the deliberate wrong success, and passed Consumer checks 2 and 3. It also says the coordinator replaced only the two requested tests in each copy. I read the four candidate functions, the original test file, the blind report and the three collected-ID records; I did not rerun the coordinator's checks or inspect participant assignments. The report is local trial evidence, not an estimate of performance on other tasks or platforms.

The original collected eight cases. M and P each collected eight, replacing the two original cases with two parametrized cases; neither saved a collected case. T collected seven, replacing two cases with one. K collected seven, but its candidate did not pass. These counts come from the blind report and the three collected-ID records, not a measure of effort or runtime.

**Foundations**:

1. **What already exists?** The existing Consumer checker and water-budget fixture supply the removal accounting and scientific example.
2. **Is the arc complete?** The blind scoring is complete on the supplied evidence; the coordinator must relate it to assignments, observed checklist actions and the remaining closeout records.
3. **Is there a simpler set of changes?** The trial reused the existing checker and fixture; this review identifies no simpler equivalent comparison.

## Closeout -- Codex -- 2026-12-04

The independent review scored the candidates before unblinding. T was Luna with the checklist, K was Luna without it, P was Terra with it, and M was Terra without it. All four returned one candidate. Both instructed sessions sent the checklist before drafting. The other two sent only their candidate. Comparable time and token measurements were unavailable.

One portable Python 3.13 Mac fixture supplied the clean runs, wrong-result runs, and the matched `pytest --collect-only` inputs for `consumer.py check`. K failed clean verification and was rejected there. The other three passed all four checks. No adopter project was inspected. [Result and recommendation](../../release/consumer.md#scientific-fixture-trial)

## Plan costs

Saved Meter report age 2148 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

Commits: 7 before the archive commit (changed the plan or name it).
