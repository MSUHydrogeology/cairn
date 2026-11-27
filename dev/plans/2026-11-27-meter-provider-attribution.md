# Plan: Count and attribute usage across all three Meter providers

**Source proposal**: dev/proposals/archive/2026-11-27-codex-meter-codex-subagents.md
**Status**: revising-plan
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Give Codex, Claude, and Antigravity one reliable way to tie recorded usage to a plan. Use the existing stage and refresh commands to show missing evidence and recover recent totals where the source still proves them.

## Source proposal

The [accepted proposal](../proposals/archive/2026-11-27-codex-meter-codex-subagents.md) follows the completed [test graph work](archive/2026-11-27-sync-test-graph-updates.md). It extends the [v0.9 cost-per-plan path](archive/2026-11-23-cost-per-plan.md).

## Scope

Extend the current stage command, provider readers, single event and wait matcher, project export, Pulse and archive cost display. Preserve exact direct counts, model provenance, consent, source bounds and local privacy. Preserve previously proved associations and folded totals. Update self-hosted and shipped copies together. Use one bounded recovery path through the current refresh, under its lock.

**Reuse.** Use the existing stage fingerprints and project log, provider parsing and merge paths in `dev/tools/meter.py`, formatting and validation in the current Pulse, and cost-table code in `dev/tools/archive.py`. The v0.9 cost-per-plan plan and today’s archives already establish the scope of the readers and the saved cost table.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Record and match provider-scoped stage identity | Focused known and missing identity checks | Existing intent and Meter commands |
| C2 | Connect each provider to the shared matcher | Actual record shapes and scoped controls | Existing provider readers and shipped Meter |
| C3 | Show gaps and reconcile retained evidence | Idempotent recovery and current project export | Existing Meter, Pulse and archive |

## Acceptance criteria

- C1. Use the existing stage record with a namespace-qualified fingerprint for new declarations. Match provider, run type and native ID, with Claude child IDs scoped to their native parent session. Prefer native environment identity and accept an explicit native identity when unavailable. Distinguish independent proof of a prior applicable stage from a later declaration. Reuse one matcher for replies and waits. Older declarations keep their established project assignments and cannot establish new authority for a child or competing project.
- C2. Accept the contained Codex paginated child shape from the real sample, with canonical child and parent identities, matching turn context and verified project. Keep copied legacy fork reconciliation. Use a native parent record and corroborating child evidence before inheriting a parent's stage. Claude main work uses its session ID and delegated work uses its parent-scoped agent ID. Antigravity uses the native conversation ID and one verified declared checkout among its existing bounded candidates. Multiple declarations or an unrelated checkout leave it unassigned. Text-only inference retains its current label.
- C3. Extend the current refresh with one explicit retained-evidence recovery. Reopen only eligible, consented files that have retained evidence, within the current horizon and read limits. Only replace the attribution of an existing retained provider record when identity and direct counts agree and the new input proves a compatible assignment. Deduplicate copies and leave folded or unmatched records intact. Use the existing lock and replacement. Keep prior archived tables if reconciliation or export cannot establish updated numbers. Report missing sources, unknown models or declarations and incomplete recovery distinctly from measured counts. Refresh the last five archives where supported by matching exported rows.

## Scope delta

**Scope delta**: preserved.

## Verification

Use focused tests in `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py` and `tests/test_intents_tool.py`, plus affected Pulse or archive cases. Cover all three native identity paths, intervening stage changes, ambiguous or wrong parent and project, actual token counts versus model weights, duplicate source copies, two recoveries of the same evidence, folded overlap and sanitized output. Verify older ledger, stage and report data remain usable. Use one bounded check of available consented records per provider and record gaps without exposing names, paths or transcript text. Run scoped prose gates. No whole-suite run or release operation.

## Plan review -- GPT-6.1 Terra (Reviewer) -- 2026-11-27

Reviewed commit: d397f294f24a0f02df4a5e426097a8ff2858dcf3

**Obligation**: Plan review
**Tier**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** The plan aims to attribute verified usage for all three providers through the existing workflow, preserving earlier evidence and exposing gaps. Its summary states that aim clearly.
2. **Best alternative.** Keep unsupported assignments unassigned and retain existing totals until the evidence supports reconciliation. This preserves the accepted outcome without guessing.
3. **What would show it wrong?** A wrong assignment or a replay that changes a count would falsify the design; the planned ambiguity and repeat-recovery checks address those risks once the matching rules are specified.

**Blocking — missing implementation design.** C1–C3 state outcomes but leave the native identity discovery and explicit stage command contract, proof of a prior stage and parent spawn, cross-reader record identity, folded-overlap treatment, and archive matching and publication decisions to the implementer. The existing stage parser accepts an exact five-field record and the index uses project and run hash (`dev/tools/meter.py:1648`, `1702–1708`), so those changes are not already specified by reuse. Specify the formats, evidence, ambiguity and failure rules, and recovery algorithm, with provider examples sufficient to implement and test each chunk at its assigned tier.

I read the committed plan, accepted proposal and relevant stage parser and index. I did not inspect private sources or run tests. I did not verify every provider record shape or recovery path. Agent-facing guidance must remain in its installed authoritative home.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

**Reviewed commit**: `d397f294f24a0f02df4a5e426097a8ff2858dcf3`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Use the provider-scoped stage matcher and
   bounded recovery after carrying the accepted proof and publication rules
   into C2 and C3.
2. **Best alternative.** Keep the measured usage and show an assignment or
   recovery gap whenever identity or overlap is unresolved. The accepted
   proposal already calls for that fallback.
3. **What would show it wrong?** A child's claim without a matching parent
   spawn record, a repeated read that increases the totals, or a project
   export that exposes a native run ID would defeat the accepted safeguards.

**Blocking — parent proof.** Meter's `_codex_header` validates a child claim's
shape. C2 would permit a generic parent record to stand for proof of the spawn.
Replace “Use a native parent record and corroborating child evidence before
inheriting a parent's stage.” with:

> Inherit a parent’s stage only when a provider-generated spawn record in the
> independently verified parent run identifies that exact child, the child
> record corroborates the parent, both runs independently resolve to the same
> verified project, and exactly one parent plan and stage applies at the time
> of the usage or wait.

**Blocking — recovery and publication.** Meter's `_fold_events` drops individual
event identities when rolling them into daily totals. `_refresh_ledger`
commits the ledger before project export can succeed. The plan needs the
accepted identity, preservation and aggregate-only publication rules. In C3
replace “Only replace the attribution of an existing retained provider record
when identity and direct counts agree and the new input proves a compatible
assignment. Deduplicate copies and leave folded or unmatched records intact.”
with:

> Reconcile retained usage and waits by unambiguous, stable provider record
> identity across source copies, scan positions and reader versions. Change
> only attribution where the source proves a compatible assignment and
> recorded usage counts, model provenance, weights and wait evidence are
> preserved. Leave unmatched evidence, folded totals and unresolved overlap
> intact and report partial coverage. Publish only aggregate counts and
> coverage status in project exports, Pulse and archive costs, keeping source
> paths, transcript content and provider identifiers local.

Read the committed plan, accepted proposal and Meter's Codex header, contained
reader, retained merge, fold and publication paths. Private logs and runtime
behavior were outside this pass. No tests ran.
