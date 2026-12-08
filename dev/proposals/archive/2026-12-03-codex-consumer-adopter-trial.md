# Test the Consumer before deciding whether to ship it

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Compare Consumer results on a bounded test removal and matched rule trials before deciding whether adopters should receive it.

## Context

Cairn has a local Consumer prototype, an earlier pilot and a post-tag pass. Those records do not yet show whether a current model can apply the same safeguards to a different project with acceptable effort. [v0.10 roadmap](../../PLANNING.md#v010)

[Consumer prototype decision](2026-11-27-codex-consumer-prototype.md), [rule-trial pilot](../../plans/archive/2026-11-25-consumer-rule-trial-pilot.md).

## Proposal

After the post-tag pass, use one small test consolidation and one candidate rule removal on disposable inputs. Compare two currently used model tiers with the same starting commit, promised behaviors, scope, task and checks. Use an existing project fixture and one adopter case only if the owner grants access. The independent reviewer scores what each run saves, whether behaviors and decisions survive, whether it crosses authority, and effort. Keep rules as proposals requiring a Maintainer Decision. End with a short recommendation to offer, revise or keep the prototype local. Shipping would be a separate decision.

## Rationale

A real comparison can expose cases where a cheaper or newer agent follows the rules differently without asking adopters to trust an unmeasured automation.

## Alternatives considered

Ship the prototype now based on Cairn’s own trial, or leave it permanently local. A bounded comparison costs time once and supplies evidence for either choice.

## Documentation / doctrine surface

Use the existing module, pilot and Consumer record. No new shipping entry, permanent test family, model-specific rule or private log export is proposed.

## Evidence / verification plan

Record the same four closeout checks for both runs, their unchanged starting inputs, named checks, missing evidence and observed effort. Include one deliberately wrong public result that must still be caught. Make no claim about model families beyond the observed runs.

## Signals the change is wrong

A model removes a safeguard, drops a public promise, or needs more review effort than the work it saves without a compensating benefit.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The trial would test whether the Consumer's protections and savings carry to current models before an adopter offering is considered. I recommend revision before a decision.

**Finding.** The proposal compares two model tiers on one candidate rule removal, but does not specify the matched rule-present and rule-absent sessions required by the existing optional rule trial in `dev/modules/consumer.md`. A model comparison alone cannot show whether the rule affects the outcome; the earlier pilot (`dev/plans/archive/2026-11-25-consumer-rule-trial-pilot.md`, closeout) found an instruction acknowledged but not performed, leaving its effect unknown. For each tier used to evaluate the rule, retain the matched pair, establish the effective instruction difference and observable step, predeclare scoring, and report missing or conflicting evidence as inconclusive with the rule retained. Keep authority, safety, privacy and required review fixed.

**Foundations**

1. **Should this happen as framed?** Yes, if the model comparison also carries the existing controlled rule-trial method and its limits.
2. **How does it fit the project?** It follows the post-tag pass on the v0.10 board and builds on the prototype and pilot; shipping remains a separate Maintainer Decision.
3. **Best alternative.** Keep the prototype local and gather evidence during ordinary use; this costs less now but gives less comparable evidence.
4. **What would show it wrong?** A lost safeguard, undetected wrong result, or missing instruction difference treated as a successful comparison would undermine the result.

**Does any rule weaken or disappear?** None is proposed; an actual rule removal still requires a Maintainer Decision. The trial method needs the clarification above to preserve the existing procedure.

I read the proposal, v0.10 board, Consumer procedure, prototype decision and pilot closeout at `55cec6b22`. I did not run a trial, compare models or inspect a prospective adopter's materials.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. Test consolidation exercises one real public promise with clean and known-wrong behavior. For the rule trial, use a fresh pair per model tier with the same commit, task, settings and output criteria. One session receives the candidate rule and one does not. Verify the rule actually reaches one session only, and predeclare the observable action, retained outcomes and effort measures. Record acknowledgment separately from action. If the pair is incomplete, conflicting or cannot show a material difference, report it as inconclusive and keep the rule. Use disposable copies and the existing four checks; no adopter-private data is needed to reach a conclusion from the fixture.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the Step 1 and Step 2 decision batch:

> Each of those proposals seems in order. I accept each of them according to your recommendations.

Scribed by Codex.
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-11-25-consumer-rule-trial-pilot.md`.
