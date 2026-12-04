# Run Cairn’s post-tag Consumer pass for v0.9.1

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: N/A (light)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md

## Decision summary

Use the existing short Consumer pass after v0.9.1, and retire only unreferenced archived plans recoverable at that tag.

## Context

The `v0.9.1` tag exists locally, and `dev/modules/consumer.md` already defines the procedure and archive-retirement scope. Work needs a clean starting commit and the module’s safeguards and checks. [v0.10 roadmap](../../PLANNING.md#v010)

[Consumer procedure](../../modules/consumer.md).

## Proposal

Use the approved module procedure, with `v0.9.1` as the archive reference. Review only eligible tests and records. Keep the archived plan at its live path if a live reader refers to it, and preserve access through the release tag for retired records. Keep the change in a reversible local commit sequence. If a check or required source is missing, leave that candidate untouched. Any governing rule removal still needs its own Maintainer Decision.

## Rationale

The first post-tag pass can show genuine weight reduction while leaving the release and its decision record readable.

## Alternatives considered

Wait another release and keep the extra files, or take on a new retirement mechanism now. The existing procedure already specifies the unit, reference check and closeout.

## Documentation / doctrine surface

Use `dev/modules/consumer.md` as the source and `dev/release/consumer.md` for the record. Update only links that the approved retirement changes. Existing required Security Review for protected changes still applies.

## Evidence / verification plan

Use the four existing closeout checks. Check one known live reference and one eligible candidate against the tag and current tree before any retirements. Reuse passing graph evidence and run only affected checks. The proposal verifies an existing routine, with no new tools or permanent tests.

## Signals the change is wrong

A live link breaks, a removed artifact cannot be found at the tag, or a surviving public promise loses its passing check.

## Scope delta

**Scope delta**: preserved.

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The pass would remove eligible excess while retaining access to archived records and protecting live references. I recommend revision before a decision.

**Finding.** The procedure's archive unit must exist at both the tag and `HEAD`, but the command in `dev/modules/consumer.md` under “Retire archived plans” enumerates only `HEAD` before producing `REMOVE` lines. An unreferenced plan archived after `v0.9.1` can therefore enter the deletion list, contrary to the stated unit. Before using that list, require an intersection with the tag's units and a known-positive check of a post-tag archive; correct the governing procedure through its required change process or leave affected candidates untouched until corrected.

**Foundations**

1. **Should this happen as framed?** Yes, if the tagged-unit boundary is enforced and the existing safeguards and independent checks remain available.
2. **How does it fit the project?** It follows the v0.10 board and the local Consumer module; its record belongs in `dev/release/consumer.md`.
3. **Best alternative.** Defer archive retirement and run eligible test consolidation alone; that avoids the identified boundary until the procedure is corrected.
4. **What would show it wrong?** Removing a post-tag or live-referenced plan, losing a public check, or an unresolved closeout check would invalidate the pass.

**Does any rule weaken or disappear?** None is proposed. The result depends on each candidate and cannot be established before the pass.

I read the proposal, the v0.10 board, the Consumer procedure and record at `55cec6b22`, and confirmed a local `v0.9.1` tag name exists. I did not execute the pass, validate the tag's identity, enumerate candidates, or run tests.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. The archive command that lists current files is a name search, not sufficient authority to remove a file. Establish the removal set from units present both in the verified local v0.9.1 tag and in the current committed tree, with no live references. Keep a unit if its current contents cannot be recovered from the tag, including archive additions or edits made after it. Before considering deletion, show a known unreferenced post-tag archive and a live referenced archive both stay, and an unreferenced equivalent tagged unit is eligible. Do this as a read-only preflight using the module’s written unit rule, without editing the safeguards or the Consumer procedure in the pass. If the eligible set cannot be proved, leave the archive alone and record the stop.

## Decision -- Maintainer -- 2026-12-03

**Tier**: light

**ACCEPTED.** Maintainer, in chat responding to the Step 1 and Step 2 decision batch:

> Each of those proposals seems in order. I accept each of them according to your recommendations.

Scribed by Codex.
