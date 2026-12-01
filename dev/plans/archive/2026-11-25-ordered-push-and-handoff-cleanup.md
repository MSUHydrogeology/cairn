# Plan: State who can carry out an ordered push or handoff cleanup

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/working-agreements.md, dev/rules/protected-surfaces.md, dev/rules/planning-board.md

## Build summary

State how an agent verifies a specific push or cleanup order. Short pointers replace conflicting push wording. An authorized
order covers one named actor, operation, and exact target.

## Source proposal

Deliver authority guidance in item 4 and the Maintainer's recorded
delegation limits in the accepted Step 3 working-guidance proposal.

## Scope

Put the operating rule in the local and shipped collaboration guide.
Update the current entry, Cairn's root rule and its board rules to point
to that rule where they now describe authority. Keep adopter-owned
rules and their precedence. An expressly recorded order may allow a
named agent to perform a push the Maintainer has selected or a specific
remote handoff cleanup. Record the actor, action, limits, exact remote
and destination ref, and the full source commit or object selected by the
Maintainer. Before execution, verify the proposed update matches that
record and stop if the source object, remote or destination differs.
For cleanup, record the exact remote service or location and artifact.
Preserve applicable checks. The Maintainer retains Decisions, signing, re-anchoring,
merging and tagging. The procedure delegates no authority to choose a
target and creates no new tool or record.

Preserve the narrower stop in drain mode and the existing rule that
goodnight supplies no push authority. Update active explanatory wording
where it conflicts. This plan tests the guidance on examples with no
real remote operation or signing.

**Reuse.** Use the existing collaboration guides and the current
authorization and handoff records. Searches found the universal entry,
`RULES.md`, the local planning-board rule and session-start limits.

### Documentation / doctrine surface

The applicable universal rule stays in each entry file. Detailed
execution guidance belongs in the existing agent collaboration guide.
Carry the local and shipped guidance together; reuse existing install
routes.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | State the exact delegation and remove conflicting live wording | Completed ordinary and Security plan reviews | Local and shipped authority guidance |

## Acceptance criteria

**C1.** A reader can identify a specific authorized actor, operation,
target and limit. A matching scenario follows existing gates. A
missing instruction, changed source tip, another ref, cleanup of another artifact, signing,
re-anchoring, merge, tag or Decision remains outside the order. Drain
and goodnight impose their existing restrictions. Fresh install and
existing upgrade guidance lead to the same rule.

## Scope delta

Item 4 implements the exact accepted delegation. The entry migration,
installer and role routes follow their separately planned work.

## Verification

Walk one matching order and one refused order with unchanged refs and a
changed source tip, without an actual push, cleanup or signing. Read the installed and local routes for parity,
and use the narrow existing install guidance check only if its output
changes. Check the changed prose, links and claims. No release operation
or broad suite.

## Plan review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 45e8768e8133d48147ef7691766bec9957c9c0c2
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The named actor, action, exact target and limits preserve the accepted narrow delegation and reserve Decisions, signing, re-anchoring and merging. -- Scope; source item 4 and Decision.
2. **Best alternative.** Reuse local and shipped collaboration guides and existing records rather than add an authorization tool. -- Scope, Reuse.
3. **What would show it wrong?** An order used for a different ref or artifact, or treated as signing or Decision authority, would falsify the dry scenarios. -- C1; Verification.

**Rules weakened or lost?** Drain and goodnight restrictions remain explicitly in force; final prose and install/upgrade routes remain for implementation review.

**Coverage.** Static read of the plan and accepted source. No tests, remote action or Security Review.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 45e8768e8133d48147ef7691766bec9957c9c0c2
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, if the order identifies what the Maintainer chose to push. The accepted Decision retains that choice with the Maintainer.
2. **Best alternative.** Record the exact object and use the existing approved route. Scope already preserves signing, tagging, merging, re-anchoring, Decisions, drain and release checks.
3. **What would show it wrong?** A local ref could advance while the named remote and destination ref remain the same. An order for the previous object would then appear to authorize a different push.

**Blocking.** Replace the Scope sentences beginning “The order names” and
ending “before acting” with this text.

> Preserve applicable checks. Record the actor, action, limits, exact remote and destination ref, and the full source commit or object selected by the Maintainer. Before execution, verify the proposed update matches that record and stop if the source object, remote or destination differs. For cleanup, record the exact remote service or location and artifact.

In Verification, use a dry refusal example with the same remote and
destination ref but a changed source tip.

**Coverage.** Static read of the exact plan and accepted Decision. No tests,
implementation, or remote activity.


## Response -- Codex (plan author) -- 2026-11-25

Applied the Security Review's exact binding for the selected source
object, remote and destination. The refused walkthrough now includes an
unchanged ref with a different source tip. Cleanup names the exact remote
location and artifact. The plan uses the current one-summary format.

**Disposition**: ready-to-implement
**Elapsed**: unknown. **Tokens**: unknown.

## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 868841c40026d26a901dfaf539a70b71d0ebf994
```

**Reviewed range**: `80c27536..868841c4`
**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 2 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Both local and installed guidance require a recorded named actor, exact selected source and destination or cleanup artifact, with checks before action. -- Both `dev/agent_collaboration.md` ordered-action passages.
2. **Best alternative.** Point the existing entry and board rules to the same guidance rather than introduce a new authorization mechanism. -- `AGENTS.md`, `RULES.md`, `dev/rules/planning-board.md`.
3. **What would show it wrong?** An order used for a changed source, another ref or artifact, or a reserved signing or Decision action would falsify the rule. -- Ordered remote actions; plan C1.

**Rules weakened or lost?** Drain and goodnight restrictions and the Maintainer's reserved actions remain explicit; the accepted narrow execution delegation is the intended change.

**Coverage.** Static read of the exact prose diff and plan. No tests, remote operation, signing or Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 868841c40026d26a901dfaf539a70b71d0ebf994
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Both collaboration guides require a recorded Maintainer order for its named actor and bind the full selected source object, remote, destination and limits. Cleanup binds the exact location and artifact.
2. **Best alternative.** Have both entry files point to that common rule. Keep existing approval and release checks and the drain and goodnight restrictions.
3. **What would show it wrong?** Proceeding after a target or source mismatch, or treating an order as authority to make a Decision, sign, re-anchor, merge or tag, would violate both guides.

**Coverage.** Static comparison of the committed documentation range
`80c27536..868841c4`, including `9218901d`, against the reviewed plan.
No tests or remote activity.


## Implementation closeout -- Codex -- 2026-11-25

C1 held. In the walkthrough, a named agent with an order matching the
chosen source object, remote and destination reaches the existing
checks. The same order with an advanced source tip stops. Cleanup
requires the recorded service or location and artifact. The shared
guides keep Decisions, signing, re-anchoring, merging and tagging
with the Maintainer and retain narrower drain and goodnight rules.

The focused installer test delivered the entry file. Existing core
mappings carry the collaboration guide to the same installed location.
No live remote action, signing or upgrade test ran. Both code reviews
read the implementation at `868841c4` against Scope, Sequence,
Acceptance criteria and Verification. Claims and changed-guidance
links passed, and the root guidance stays below its word budget.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
