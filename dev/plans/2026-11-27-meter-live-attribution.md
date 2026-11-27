# Plan: Verify Meter costs with real provider runs

**Source proposal**: dev/proposals/archive/2026-11-27-codex-meter-codex-subagents.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Fix the Codex reader's rejection of real reviewer records and show that
current Codex, Claude and Antigravity usage reaches the right Cairn plan.

## Source proposal

This corrective plan completes the original [accepted outcome](../proposals/archive/2026-11-27-codex-meter-codex-subagents.md).
The previous [implementation plan](archive/2026-11-27-meter-provider-attribution.md)
closed with a controlled test of the launch format and missed the format in
the four actual reviewer logs. The logs contain 81 direct usage records in
the two review windows. All four headers identify the expected parent and
launch depth. Additional metadata made the whole-header comparison fail.
The Maintainer directed work to continue, using separate plans if needed.

## Scope

Keep the existing consent, reader bounds, checkout checks, stage and report
formats, ledger identity, and shared cost formatter. In the paginated Codex
reader, verify the outer spawn variant, typed depth one and the exact parent ID
across required fields. Other fields within the spawn record are not evidence
of identity. Preserve the stricter copied-history path and all turn, root
and corroborated parent-launch checks. Apply the same change to the shipped
reader. Establish new stage evidence through the existing intent command
before provider calls. Keep historical conflicts and gaps visible unless
the existing recovery rule proves a match.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Repair the Codex paginated reviewer reader | Focused reader check and independent code reviews | Existing Meter and shipped reader |
| C2 | Verify real plan assignments for all three providers | One joined ordinary refresh and the saved plan rows | Existing report and plan cost table |

## Acceptance criteria

- C1. Accept the current paginated child header when the required identity
  and depth agree. Refuse a conflicting identity, wrong depth or variant.
  With the existing consented reader, verify the four real reviewer logs
  produce scoped child records. Acceptance of a child's header alone never
  proves a parent's plan. Preserve the existing copied-history proof.
- C2. Produce one positive plan assignment from real usage from each
  provider, using the configured logs and current-identity declaration or
  existing verified delegation in Cairn's checkout. The Codex sample is a
  delegated reviewer. Publish a matched aggregate with the observed provider,
  scope and model evidence. Keep old archived amounts unless verified
  replacement data preserves the earlier amounts. A provider still missing
  its accepted result remains open and gets a specific next action.

## Scope delta

Preserved. This plan completes a missed native format and real-use proof
under the accepted proposal. No new provider or collection authority.

## Verification

Extend the existing Codex child layout check with variable producer metadata
and a mismatched parent. Read only the four known eligible local reviewer
logs with the contained reader, outputting aggregate counts. Use short,
read-only provider calls and existing stage capture. Publish one ordinary
refresh after the calls and read only matching aggregate rows. Keep raw
identifiers, local source paths and contents private. Record gaps and any
provider-specific correction separately. Use scoped checks only.

## Plan review -- Codex (Reviewer) -- 2026-11-27

**Reviewed commit**: `a6a65324e632c7e4d2afe3efd2077f81f4421605`
**Obligation**: Plan review
**Tier**: Internal
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Fix the native Codex child header and demonstrate real attribution across all three providers while preserving prior evidence. The build summary states this clearly.
2. **Best alternative.** Keep usage unassigned and report the gap where provider identity or corroboration is unavailable. C2 already preserves that fallback.
3. **What would show it wrong?** A conflicting child header accepted, or a real provider row assigned without the required evidence, would defeat the intended result. C1 and C2 specify those checks.

**Findings**: None.

I read the committed corrective plan, the accepted proposal and the previous plan. I did not inspect private logs or run tests. I cannot establish that live evidence is available for every provider; the plan requires a named gap and next action if it is missing. The accepted proposal makes live demonstrations conditional on available evidence and retains focused positive controls for supported paths.
