# Plan: Verify Meter costs with real provider runs

**Source proposal**: dev/proposals/archive/2026-11-27-codex-meter-codex-subagents.md
**Status**: awaiting-code-review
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
formats, ledger identity, and shared cost formatter. For paginated children
only, require `source` to be an object with exactly the `subagent` key and
`source.subagent` to be an object with exactly `thread_spawn`. Inside
`thread_spawn`, require integer depth one and the same canonical parent UUID
as the header parent and session. The canonical child ID must differ.
Allow extra producer metadata only inside `thread_spawn`. Preserve the
stricter copied-history path and all turn, root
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
  Demonstrate Claude main and delegated assignments separately when consented
  native identity or verified delegation is available. For Antigravity, verify
  that a valid declaration chooses its verified checkout among competing
  configured candidates when consented evidence is available. Record
  unavailable evidence separately for each path and keep its status
  unassigned or unverified.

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

## Plan review -- Codex (Security Review) -- 2026-11-27

**Reviewed commit**: `a6a65324e632c7e4d2afe3efd2077f81f4421605`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Admit the real Codex producer metadata
   after specifying the exact boundary of the paginated header change and
   the accepted live assignment paths. The existing reader pins both variant
   wrappers, and the accepted proposal names the live provider paths.
2. **Best alternative.** Keep counted usage unassigned wherever the native
   link cannot be proved. The existing bounded reader and ordinary report
   already support this fallback and preserve prior evidence.
3. **What would show it wrong?** Accepting a second variant beside
   `thread_spawn`, accepting boolean depth, or assigning a parent's stage
   from the child claim alone would violate the retained checks.

**Blocking — paginated spawn boundary.** Replace the scope sentences
beginning “In the paginated Codex reader” and “Other fields” with:

> For paginated children only, require `source` to be an object with exactly
> the `subagent` key and `source.subagent` to be an object with exactly the
> `thread_spawn` key. Require `thread_spawn` to be an object whose
> `parent_thread_id` equals the canonical parent UUID in the header and
> session, and whose depth is an integer equal to 1. The canonical child
> UUID must differ from the parent's. Allow additional producer metadata
> only inside `thread_spawn`.

Extend the verification sentence ending “a mismatched parent” to require
refusal of a sibling variant and a boolean depth.

**Blocking — live assignment paths.** A single Claude session and an
Antigravity conversation with one inferred project would satisfy C2 while
leaving the accepted delegation and competing-project paths unverified.
Add to C2:

> For Claude, demonstrate main and delegated assignments separately where
> consented native identity or verified delegation is available. For
> Antigravity, demonstrate a valid declaration choosing its verified
> checkout among competing configured candidates where consented evidence
> is available. Record missing evidence separately for each path and keep
> its usage unassigned or unverified as applicable.

I read the committed corrective plan, prior plan, accepted proposal, and
Codex header and delegation checks. The plan preserves ordinary aggregate
publication, consent and prior amounts through its existing recovery rule.
I did not read private logs, run tests or verify live evidence availability.

## Response -- Codex (plan author) -- 2026-11-27

Accept both reviews. Scope now fixes the two wrapper keys and the required
identity and integer depth. C2 names the separate Claude cases and declared
Antigravity selection, with any missing consented evidence visible.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Implementation record

The scoped reader and copied-fork checks passed. A contained read of the four
original reviewer logs recognized all 85 usage records and their projects at
a30c662f. This proves reader recognition. Historical plan attribution still
requires a stage declaration or corroborated launch.

## Code review -- Codex (Reviewer) -- 2026-11-27

**Reviewed commit**: `a30c662ff106354db6196363d044e40f553b0efd`
**Obligation**: Code review
**Tier**: Internal
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Recognizing producer metadata inside a validated paginated spawn recovers real reviewer records while preserving the identity and corroboration checks.
2. **Best alternative.** Leave these records unassigned; that preserves caution but misses the supported native format this plan addresses.
3. **What would show it wrong?** Accepting a conflicting parent, boolean depth, sibling variant, or uncorroborated launch would break the intended boundary. The integration check exercises these refusals and metadata variation.

**Findings**: None. I read the committed diff and the reader and integration-test paths. Both shipped readers have the same change; the legacy copied-history branch retains its exact spawn comparison and proof path. The existing integration test guards Meter's public entry and source. I did not run tests or inspect private logs; the implementation record reports two focused checks and recognition of 85 records.

## Code review -- Codex (Security Review) -- 2026-11-27

**Reviewed commit**: `a30c662ff106354db6196363d044e40f553b0efd`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: PASS
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. The paginated reader allows extra
   fields inside the spawn only after checking both wrapper keys, the
   canonical parent and child IDs, and integer depth one. The reader hashes
   the validated spawn fields so producer metadata does not change the
   header key. Header recognition still leaves plan attribution to the
   existing corroboration checks.
2. **Best alternative.** Keep unsupported usage unassigned. The reader
   retains this fallback when the identity, variant, or depth fails validation.
3. **What would show it wrong?** A conflicting header treated as the same
   owner, a child header alone establishing plan attribution, or a weaker
   copied-history proof would break the intended boundary.

**Findings**: None. I inspected the committed reader and test changes and
confirmed the two reader files have the same SHA-256 digest. The copied-history
branch retains its exact spawn comparison and proof path. I did not inspect
private logs or run tests. The implementation record reports 85 recognized
records from four reviewer logs.

## Response -- Codex (implementation) -- 2026-11-27

Accept both code reviews. They found no issues with the narrow paginated
reader correction. The live checks below record what is ready to close and
what remains to verify.

**Disposition**: Code reviewed. C2 remains open for live provider evidence.
**Elapsed**: unknown
**Tokens**: unknown

## Live verification

One ordinary refresh completed and published 74 scoped Codex replies to
this plan. That includes 54 replies across four actual reviewer runs.
The corresponding report had no plan-step overflow and records
1,334,318.8 weighted tokens across all 74 replies.

A read-only replay of consented records, with temporary declarations in
memory, matched 47 Claude main and five Claude delegated replies. An
Antigravity replay selected Cairn in a conversation whose saved files
named competing configured projects, matching 35 recorded replies.
The replay declarations and results were not published as usage.
The prior archived plan's cost table is unchanged.

C2 still needs genuine live declarations and a published plan row for
Claude main, Claude delegated and an Antigravity conversation. At the
Maintainer's direction, use existing evidence for Claude and avoid running
the client. The next normal provider sessions can supply those
declarations before their work. The Antigravity desktop controls timed
out during verification. No whole suite ran.

## Live verification, Claude -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer, chat, 2026-11-30: "You can go ahead with the meter work".

**Claude main: shown.** This session declared `C2-claude-main` with `intent.py stage`, which found the run identity itself. One ordinary `meter.py refresh --report --json` (the first answered `catching_up`; the next exited 0) published a row for this plan: step `C2-claude-main`, model `claude-fable-5-2`, 5 replies.

**Claude delegated: reaches the plan, but the step label is wrong.** A delegated Sonnet agent ran the same command with step `C2-claude-delegated`. Its declaration was recorded under the parent session's run identity, not its own. Result in the published summary: the agent's one reply (`claude-sonnet-5-5`) is on this plan under step `C2-claude-main`, and two of the parent's replies are under `C2-claude-delegated`. So a delegated agent's usage follows the parent's declaration, and a declaration made by the agent relabels the parent. The agent's shell had a child-session variable (`CLAUDE_CODE_CHILD_SESSION`) that the stage command does not use.

**Antigravity: still open.** It needs a declaration made inside an Antigravity conversation.

**Not checked.** Whether the weighted totals are right; only that rows appear with the expected plan, step and model. No tests were run.

