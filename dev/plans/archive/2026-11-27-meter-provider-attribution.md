# Plan: Count and attribute usage across all three Meter providers

**Source proposal**: dev/proposals/archive/2026-11-27-codex-meter-codex-subagents.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Give Codex, Claude, and Antigravity one reliable way to tie recorded usage to a plan. Use the existing stage and refresh commands to show missing evidence and recover recent totals where the source still proves them.

## Source proposal

The [accepted proposal](../../proposals/archive/2026-11-27-codex-meter-codex-subagents.md) follows the completed [test graph work](2026-11-27-sync-test-graph-updates.md). It extends the [v0.9 cost-per-plan path](2026-11-23-cost-per-plan.md).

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

### Binding and recovery details

**C1.** Hash the JSON tuple `["run-v2", provider, native_kind, native_id, parent_session_or_null]` in the existing stage record's run field. The native kinds are Codex thread, Claude session or agent, and Antigravity conversation. The existing stage command accepts `--provider`, `--run-kind`, `--run` and `--parent-session` for explicit native identity. Its automatic route uses one supported provider's native environment, never an Antigravity trajectory ID. A Claude child must have its agent ID and parent-session ID, so it cannot fall back to the parent session. Add a nullable scoped digest to retained usage and waits. Migrate older ledgers with the digest absent and preserve their previous reported assignments. Scoped rows never look up an unscoped declaration.

**C2.** For Codex paginated children, verify the native spawn metadata and require each direct usage row's thread, session, turn and root to match its child header and turn context. The child's turn can differ from its root. Keep its selected model. A provider-generated parent spawn record must name the exact child, the child must corroborate the parent, and both must independently resolve to the same configured project. A stage can apply through that link only if one plan and stage applies from the native launch to the reply or wait. Prefer an exact child declaration when it already applies. If the required provider fields or time are unavailable, leave the usage unassigned. Claude uses structured delegation records and a parent-scoped agent ID for the same check. For Antigravity, choose one scoped local project declaration only from candidates identified in the unchanged bounded conversation search and verify that checkout before assignment.

**C3.** Add one explicit `refresh --recover-recent` option. Under the existing Meter lock, re-read eligible retained sources with the current bounds and recorded cursors for the existing retained window. Join by the existing provider event or wait key, deduplicate sources, and require matching direct counts or wait facts. Upgrade only missing or previously refused attribution and model provenance when the new reader proves them. Keep known counts, weights, proved assignments and folded totals. Missing, contradictory or potentially folded identities are reported as partial and never added. Keep the regular scan and atomic publication path. Project exports, Pulse and archive costs expose only counts and coverage, with no source paths, transcript content, or identifiers. Apply the same cost formatter to reconciled rows for the drain preview, Consumer prototype, Consumer safeguards, release ZIP, and archive tool.

## Scope delta

**Scope delta**: preserved.

## Verification

Use focused tests in `tests/integration/test_meter.py`, `tests/test_meter_claude_usage.py` and `tests/test_intents_tool.py`, plus affected Pulse or archive cases. Cover all three native identity paths, intervening stage changes, ambiguous or wrong parent and project, actual token counts versus model weights, duplicate source copies, two recoveries of the same evidence, folded overlap and sanitized output. Verify older ledger, stage and report data remain usable. Use one bounded check of available consented records per provider and record gaps without exposing names, paths or transcript text. Run scoped prose gates. No whole-suite run or release operation.

## Implementation record

Focused checks exercised current Codex child records and copied older forks,
Claude parent-scoped identities, Antigravity project ambiguity, v6–v8 ledger
migration, repeated recovery, watermarks, folded totals, Pulse, and cost
archival. Local and shipped tools match. The bounded provider samples
confirmed direct counters in all three sources. They did not establish a
parent launch for older Codex or Claude records lacking that witness.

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

## Response -- Codex (plan author) -- 2026-11-27

The plan now fixes the stage, captured record and retention contracts.
It requires a native parent link, two project checks and one applicable
stage for delegation. Recovery uses existing record identities and counts,
keeps unresolved overlap visible, and exposes aggregates only. A bounded
read of the four consented Codex samples confirmed matching child, session,
turn and root for their 65 direct records.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-11-27

**Reviewed commit**: `60ee013163656bf417555a05d50b4eef621b3e74`
**Obligation**: Code review
**Tier**: Internal
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** The change preserves measured usage while recovering provider-scoped plan assignments from bounded evidence.
2. **Best alternative.** Leave unsupported assignments and archived totals unchanged until matching evidence is available.
3. **What would show it wrong?** A changed count on recovery, an unsupported assignment, or an archive left stale when matching exported rows exist would defeat the accepted outcome.

**Blocking — archive reconciliation.** C3 requires refreshing the last five archives where matching exported rows support it. The reviewed Meter has no archive update path; the change to `dev/tools/archive.py` adds a coverage note when archiving but does not revisit existing archives. Complete and verify the bounded refresh of the five supported archives, preserving prior tables where evidence is unavailable, or obtain the Maintainer's explicit scope decision.

I read the plan and implementation changes, including recovery and provider matching paths. The local and shipped Meter and Pulse files compare equal. I did not run suites, inspect private logs, independently establish provider record shapes, or verify all count-preservation and archive cases. This is a limited review, not proof of those behaviors.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

**Reviewed commit**: `60ee013163656bf417555a05d50b4eef621b3e74`
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes, with the accepted proof and read
   limits. Refresh already checks consent and takes the Meter lock
   (`dev/tools/meter.py:4381`).
2. **Best alternative.** Report incomplete coverage when a file or assignment
   lacks proof. The recovery join already leaves unmatched rows in place
   (`dev/tools/meter.py:4338`).
3. **What would show it wrong?** Reopening a skipped prefix or assigning a
   child through a parent turn that the reader has ruled ambiguous.

**Blocking — recovery read eligibility.** A retained row authorizes its whole
source alias. Any recent file with an advanced cursor then qualifies, even if
the file supplied no retained evidence. The piece reader starts again at byte
zero, including the prefix that the initial bookmark skipped. Checking the
cursor or filtering retained keys afterward cannot prevent the read
(`dev/tools/meter.py:3819–3829, 3947–3955, 3993–4000, 4403–4409`). Before
opening a replay, require retained evidence tied to that file and proof that
the read stays within its recorded consent start. Otherwise report partial.

**Blocking — parent turn proof.** The Codex reader accepts a spawn before it
finishes checking turn context. A later duplicate can invalidate that context
while the spawn remains eligible to attribute the child
(`dev/tools/meter.py:5584–5621, 6052–6058`). Require the final agreeing parent
turn and verified checkout before publishing the spawn as proof.

**Blocking — archive preservation.** The archive command rejects already
archived plans and can replace a saved table with unknown when no measured
row matches (`dev/tools/archive.py:45–55, 194–201`). Preserve existing tables
without verified replacements and apply the shared formatter to matching
exports for the last five archives.

I read the accepted proposal, reviewed plan, provider proof and replay code,
and aggregate publication paths. No functional-prose weakening was identified
in this pass. No private sources, runtime checks, or release operations.


## Response -- Codex (implementation) -- 2026-11-27

Accept both review dispositions. Recovery now requires a retained reply
linked to that file, or a retained Codex wait in the exact cursor generation.
It only reopens a whole file that the ordinary reader already admitted.
Delegation requires the final verified Codex turn or one consistent Claude
tool result. Cost writing keeps existing measurements when the file has
no supported replacement. Six focused correction cases passed at b6b36a7e.

One consented live refresh published a partial report. The five archived
plans had matching rows with 747 replies, 565 more than their previous
tables. The updated tables preserve prior measured rows. The report had
1,906 Cairn replies without a proved plan and no collapsed plan rows
(f1b0260f). Missing or contradictory source evidence, older logs with no
file-level proof, and folded history leave recovery partial. No issue was
assigned. No whole-suite run or release operation ran.

**Benefit versus cost**: The ordinary refresh remains incremental. A
separate, bounded recovery can update older measurements when the source
still proves them. Routine runtime change was not measured.

**Disposition**: ready-to-archive
**Elapsed**: unknown
**Tokens**: unknown

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C3 | gpt-6.2-sol | high | 107 | 2596941.2 | unknown |
| C2 | gpt-6.2-sol | high | 26 | 1695350.8 | unknown |

Commits: 12 before the archive commit (changed the plan or name it).
