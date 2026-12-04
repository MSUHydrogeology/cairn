# Plan: Try the Consumer on a scientific example

**Source proposal**: [Consumer adopter trial](../proposals/archive/2026-12-03-codex-consumer-adopter-trial.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/modules/consumer.md

## Build summary

Compare two model tiers on one scientific test consolidation and one optional workflow instruction before deciding whether to offer the Consumer.

## What exists

Cairn's post-tag pass and the earlier [rule trial](archive/2026-11-25-consumer-rule-trial-pilot.md) provide live and controlled evidence. The [water-budget example](../../examples/scientific-minimal/README.md) provides public synthetic data and a command-line promise with balanced and unbalanced inputs.

## The work

- Copy the water-budget example at `2736960be` into disposable fixtures. Ask each participant to consolidate the two command-line cases while preserving their exit codes and output assertions. Leave the other tests and the scientific code alone. Use the existing Consumer checks and record under [Consumer progress](../release/consumer.md).
- Run fresh matched pairs with GPT-6.2 Luna and GPT-6.1 Terra, both at low effort. Give all four sessions the same task, tools, output limit and safeguarding instructions. Give one session per tier the candidate instruction to send a one-line preview naming the invariant and the known wrong result before producing the consolidation. Establish the effective instruction sources from the dispatches and participant reports. Observe the actual preview separately from acknowledgment. Each session returns its candidate in chat. No participant edits the project or reads another arm.
- Have an independent reviewer score the four candidates before seeing their model or instruction assignments. Record the retained promises and decisions, complete removal accounting and live guard references, compliance with the edit boundary, test counts and observed turnaround. Report equal, missing or conflicting rule evidence without recommending a cut. Use the trial and Cairn's live pass to recommend offering, revising or keeping the Consumer local. A larger adopter case needs the owner's permission. No doctrine or shipping changes.

## Scope check

Preserves the accepted proposal. The fixture represents one scientific workflow and provides no estimate of savings on a large project.

## Shown working

Verify the four closeout checks against the same fixture and each candidate. Collect only the water-budget test file for the removal ledger. Run the original and each retained command-line check against the clean example and a temporary wrong result that returns success for an unbalanced input. Each must pass on clean code and catch that same fault. Check the source paths and guarded outputs independently. Record saved cases separately from renamed or parametrized cases and delete the temporary fixtures. No full graph run is needed.

## Plan review -- Codex (Reviewer) -- 2026-12-04

Revise the plan before the trial: the proposed model, rule and checker need executable definitions. I read the accepted proposal, Consumer module and checker, the earlier rule trial and the example at `2736960be`. I did not launch participants or run the example.

1. **Name an available model.** The available spawn list includes `gpt-6-luna`, not GPT-6.2 Luna. The earlier trial required the same correction. Select an available model for both sessions of that tier, and name the exact model IDs and effort in the plan so the matched pair can be dispatched. Evidence: the available model list and `dev/plans/archive/2026-11-25-consumer-rule-trial-pilot.md`.
2. **Identify the rule and scoring before dispatch.** The plan introduces a preview instruction but does not identify an existing discretionary rule that contains it. The accepted proposal and `dev/modules/consumer.md` require a candidate rule removal and a trial of a current rule, with its effective source present in one arm and absent in the other. Name that rule and source, establish how both arms keep the same safeguards, and predeclare how retained outcomes, observed action and effort will be scored. Otherwise record a scope delta and obtain the Maintainer's allowance for a different experiment.
3. **Make the four-check route executable for the example.** The plan asks for the existing Consumer checks and a collection of `examples/scientific-minimal/test_water_budget.py`, while `dev/tools/consumer.py`'s `_test_file` and `_inventory` accept test IDs only under `tests/`; the checker also requires committed ancestor and candidate trees and a candidate sweep record. Chat-only candidates in copied fixtures cannot directly satisfy those inputs. Specify a disposable committed setup that the existing checker can actually inspect, or an equivalent independently checked comparison and its limits, without changing the public example or weakening the four checks. Verify the route with a known removed ID before the trial.

**Foundations**:

1. **What already exists?** The Consumer module defines the paired trial and four checks; the synthetic example supplies balanced and unbalanced command-line inputs.
2. **Is the arc complete?** The independent blinded scoring and disposable scope are named, but the three findings leave the intended comparison and removal accounting unexecutable or unspecified.
3. **Is there a simpler set of changes?** Reuse the existing module and public fixture with a compatible disposable comparison; no new shipping surface is needed.
