# Count and attribute usage across all three Meter providers

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Make Codex, Claude, and Antigravity usage reach the right project and plan.
Meter misses Codex reviews, has no plan matches for Claude in Cairn, and leaves
most Antigravity usage unassigned. Fix all three in the existing Meter
workflow and recover recent costs where the logs support it.

## Context

The v0.9 branch already has [run-based cost attribution](../../plans/archive/2026-11-23-cost-per-plan.md)
and [archive cost capture](../../plans/archive/2026-11-26-explicit-file-archive.md).
They build on the [provider and model adapters](../../plans/archive/2026-11-22-config-driven-meter-tiers-and-antigravity.md).

The [drain intake archive](../../plans/archive/2026-11-27-drain-issue-intake.md)
shows 32 Sol replies and no Terra usage. In the consented logs for its review
window, the two Terra and two Sol review logs held 65 direct usage records.
Meter's reader rejects their current subagent header. Two stage declarations
also used collaboration names where the meter expects the provider's run ID.
A correct stage declaration on one Terra review still produced no Terra row.
These are source-record counts, before validation or weighting.

Consent-based spot checks matched a Claude subagent and an Antigravity
session to their stored counts and models. Of 892 Claude records in the saved
Cairn report, none match a stage declaration. Antigravity has 73 plan-assigned
and 1,000 unassigned records in that report. A further 74 Antigravity records
in the retained ledger lack project assignment because multiple projects
matched.

## Proposal

- **Codex.** Accept the current subagent format after verifying the child
  identity and project. Count its direct usage once and weight it by the model
  selected for that turn.
- **Claude.** Make the existing stage command capture the native session ID
  for main work and the native agent ID for delegated work. Use the supported
  log identity that Meter reads for each. Where the child cannot retrieve that
  ID, connect the coordinator's stage through a verified provider record of
  the delegation. Demonstrate a plan assignment for both kinds of work.
- **Antigravity.** Match the stage to the native conversation ID that Meter
  reads. Use a matching local declaration to identify the configured project
  when the contained native conversation mentions several configured projects.
  The declared checkout must be a verified candidate from that conversation's
  existing bounded project search. Conflicting declarations remain unassigned.
  Conversations without a declaration may use the existing labelled project
  inference. Demonstrate an assignment when a valid declaration resolves the
  competing project references.

Reuse the existing stage command, refresh and archive workflow. Resolve native
IDs automatically when available. Match by provider, run kind and native
identity, including the parent session for child IDs unique only within a
session. A parent assignment requires corroborating provider records, the
same verified project, and one plan and stage. Usage and waits follow the
stage that covers their time. Earlier usage needs evidence that the stage
already applied. An older declaration with unproven scope cannot
establish a new assignment. Show missing or mismatched declarations. Keep
consent, limits and privacy.

Extend the existing provider readers and share one stage-matching path for
replies and waits. Keep the ledger, project export, Pulse and archive on that
path. Any necessary format change must read existing records and preserve
their counts, weights and proven assignments. Use the current lock and
publication path for recovery.

Show known gaps in the existing report and archive cost display. Use one
bounded reread within existing consent and scan limits. Reconcile usage and
waits by stable provider record identity across log copies and reader
versions before replacing retained evidence. Keep prior totals when overlap
cannot be resolved, including folded history, and report the gap. Update the
last five archived cost tables only from successfully reconciled and exported
aggregates. Export counts and coverage status while keeping private data local.

## Rationale

All three logs supply direct counts. The existing readers and stage records
can join them once each uses the provider's actual run identity. The same
report can expose gaps without another routine or a step for each review.

## Alternatives considered

Keep the current project totals and manually label plan costs. That leaves
review usage missing and depends on ongoing reconciliation by the coordinator.

## Documentation / doctrine surface

Update Meter and its shipped twin, the existing stage command, and their
guidance. Update the existing report and archive cost display. The current
workflow handles any recoverable recent cost tables.

## Evidence / verification plan

### Tests required

Use the existing refresh and report to prove counts, models, plan assignment
and visible gaps for each provider. Check Codex parent and child models,
Claude main and delegated identities, and an Antigravity conversation that
mentions two projects. Reject missing and conflicting evidence, including
wrong parents and projects. Preserve prior attribution through stage changes,
deduplicate copied records, and repeat recovery with retained and folded
history. Preserve existing privacy and legacy checks.

### Examples / smoke checks

Run one bounded check per provider against available consented evidence.
Compare counts, models and assignment. Use the drain reviews for Codex,
main and delegated work for Claude, and a competing-project conversation
for Antigravity. A missing live identity or corroborating record is a named
gap and leaves the usage unassigned. The focused tests still have to prove
each supported assignment path. Report which recent archives can be repaired.
Run scoped prose checks.

#### Security preflight

S1. Consent defines readable roots. Provider records supply run identities
and counts. Existing local stage records and checkout verification supply
project and plan declarations. Transcript prose grants no assignment.

S2. Use a wrong provider, run kind or Claude parent, or supply an Antigravity
declaration from a noncandidate checkout. Reject each assignment. Conflicting
Antigravity declarations also leave it unassigned. Valid usage counts once on
replay.

S3. The existing Meter refresh reads only configured sources. Its help will
say, “Meter assigns usage only when it can verify the run and its plan.”
Each provider's focused refresh and export check exercises that promise.

S4. Ambiguous identity or stage leaves work unassigned or unverified. An
unreconciled repair keeps the prior ledger, and an export failure leaves
archive tables untouched.

S5. Someone who can rewrite consistent metadata in the consented logs and
local stage records could alter measured figures. These figures remain local
estimates of weighted cost and grant no authority.

### Independent scientific check

N/A. No scientific claim changes.

## Signals the change is wrong

A supported review or conversation is still absent from its plan, work lands
in the wrong project, or replay adds the same usage again.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. The reader admits a new shape of provider
metadata and repairs previously stored attribution.

## Review -- Codex (Reviewer) -- 2026-11-27

Reviewed commit: f952aa6996bb88f2df5cc6bf1a62ca319f6d2d52

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** Recover verified child usage and expose gaps; first resolve the attribution assumption below. The proposal's tests check duplicate and conflicting bindings.
2. **Best alternative.** Leave early child usage unassigned until evidence proves its stage; guessing from the first later declaration can charge an earlier plan incorrectly. See Proposal.
3. **What would show it wrong.** Evidence that the provider cannot distinguish direct child usage from copied records would defeat the proposed once-only count. See Evidence / verification plan.

**Blocking**: The first valid stage does not by itself prove that earlier child work belongs to that stage. Assign earlier work only when evidence establishes its ownership; otherwise leave it unassigned. Add that rule and a case where the child's work changes plans before its first declaration. See Proposal.

**Non-blocking**: The requested cross-vendor audit is not specified here. Meter supports three sources (`dev/tools/meter.py:38`), while the proposed sample covers Codex. Record a bounded, comparable audit of available consented evidence for each source, its positive controls and gaps; keep unsupported conclusions unverified. The Maintainer's separately requested audit can supply this evidence.

The summary is understandable without the body. I read the proposal and the stage and source handling in `dev/tools/meter.py`; I did not inspect private logs or run tests. No functional rule is proposed for removal; updated stage instructions must remain in their installed authoritative home. I cannot verify the source-record counts from the cited public archive alone.

## Review -- Codex (Security Review) -- 2026-11-27

```
Reviewed commit: f952aa6996bb88f2df5cc6bf1a62ca319f6d2d52
```

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Count verified child usage, after defining the independent evidence required to let a parent claim it -- the proposal's parent fallback and S1.
2. **Best alternative.** Ship verified child counting with unassigned totals wherever a stage link cannot be proved -- the proposal already provides this safe fallback.
3. **What would show it wrong?** A parent claim without corroboration assigns costs, or rereading folded evidence adds costs again -- Meter's header validation and event folding.

**Blocking — parent claims.** Meter's `_codex_header` validates record
shape. Agreement inside the child record cannot establish what the parent
spawned. Replace the sentence beginning “Where only the parent” with:

> Use a parent declaration only when a provider-generated spawn record in
> the independently verified parent run identifies that exact provider child
> run, the child record agrees on its parent, and both runs independently
> resolve to the same Cairn project. The declaration must name one
> unambiguous plan and stage in that project.

Add to S2: “A matching claim without a parent spawn record, or with a
different verified project, leaves usage unassigned.”

**Blocking — recovery.** Meter folds older detailed events and publishes the
ledger before exporting project summaries. Replace the sentence beginning
“Use a bounded reread” with:

> Use one reread within existing consent, source containment, and scan
> budgets. Match usage and waits by stable record identity across source
> copies, scan positions, and both reader versions before replacing retained
> evidence. Preserve unmatched prior evidence, including folded totals, and
> report partial coverage. Rewrite archive costs only after successful
> reconciliation and export, using aggregate counts and coverage status
> without transcript content, source paths, or provider identifiers.

Add to S2: “Repeat recovery with copied records and folded overlap. Total
usage stays unchanged on repeat, and unresolvable overlap stays partial.”

The proposed guidance preserves the consent rule. Read the committed
proposal and the shipped reader's header, merge, folding and publication
paths. Private logs, actual provider record availability, and runtime
behavior were outside this pass. No tests ran.

## Response -- Codex (proposal author) -- 2026-11-27

Accepted both attribution findings. Earlier work needs evidence of the
stage, and any parent declaration needs a matching provider spawn record
and an independently verified common project. Recovery preserves prior
evidence if overlap cannot be reconciled and updates archives only after a
successful export. Verification now includes comparable checks of all three
providers and visible gaps.

**Elapsed**: unknown
**Tokens**: unknown

## Scope revision -- Codex (proposal author) -- 2026-11-27

The Maintainer asked for the proposal to address all three platforms. The
operative scope now adds Claude plan assignment and explicit Antigravity
project and plan assignment. The Codex correction, visible coverage gaps
and bounded recovery remain. Review reopens for the added scope.

> The proposal needs to address all three platforms

**Elapsed**: unknown
**Tokens**: unknown

## Review of added scope -- GPT-6.1 Terra (ordinary Reviewer) -- 2026-11-27

Reviewed commit: d09061e1559a5ca935ff21fc3203db28867ea69c

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**:

1. **Should this happen as framed?** The strongest aim is to assign verified usage across all three providers through the existing workflow. The summary states that aim clearly; the evidence below limits the promised demonstrations.
2. **Best alternative.** Implement supported future assignments and keep unavailable historical or native-ID evidence visibly unassigned. This retains the coverage goal without guessing ownership.
3. **What would show it wrong?** A supported provider record that cannot establish the required identity or delegation, or an ambiguous conversation assigned to the wrong project, would defeat the proposed join.

**Blocking — deliverability.** The Claude and Antigravity spot checks establish counts and models, not the availability of delegation links, native IDs, or a usable ambiguous conversation within consent and scan limits. Yet the proposal asserts the records can join and requires demonstrations. Add verified, non-private evidence for those inputs, or make demonstrations dependent on available evidence and specify a visible unassigned gap when they are unavailable. Keep implementation and focused positive controls for supported future cases required; distinguish native-ID availability and historical recovery from those cases.

I read the committed added scope and first ordinary review. I did not inspect private logs or run tests. Agent-facing stage instructions must remain in their installed authoritative home. I cannot establish provider record availability from this brief.

## Review of added scope -- GPT-6.2 Sol (Security Review) -- 2026-11-27

Reviewed commit: d09061e1559a5ca935ff21fc3203db28867ea69c

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Use provider-verified identities to recover Claude main and delegated costs and settle ambiguous Antigravity references, once the declaration's scope is verified.
2. **Best alternative.** Keep verified usage visible and leave assignment unresolved when the provider or project evidence is incomplete, as S4 proposes.
3. **What would show it wrong?** If the same identifier from a different provider, run type, or parent session can assign a plan or redirect a conversation, the join is unsafe.

**Blocking — stage scope.** The stage command hashes the raw ID, and Meter
indexes stages by project and hash. A matching hash and a checkout check
cannot establish which provider run the declaration covers. Replace
“Resolve native IDs automatically where the harness supplies them” with:

> Resolve native IDs automatically where the harness supplies them. Match
> each stage declaration to provider-verified identity scoped by provider
> and run kind. Include the parent session where the provider scopes child
> IDs to it. A raw ID or an unscoped legacy declaration cannot override
> project attribution. For Antigravity, require a contained native
> conversation and a declared checkout among its verified configured
> project candidates.

Add to S2: “Reject a reused identifier in another provider, run kind or
parent session, and reject an override from a checkout outside the
conversation's verified candidates.”

I read the added scope, the stage command and index, both provider readers,
and the merge and export paths. The proposal preserves bounded reconciliation
and aggregate-only export. Private logs and runtime behavior were outside
this review. No tests ran.

## Response -- Codex (proposal author, added scope) -- 2026-11-27

The ordinary finding distinguishes required support and focused controls from
historical evidence that may be unavailable. The Security finding adds
provider, run-kind, parent-session and verified-project checks. Both findings
are addressed in the operative text.

**Elapsed**: unknown
**Tokens**: unknown

### Withdrawn / superseded commitments

Live demonstrations now depend on available consented evidence. Each
provider's supported assignment path still requires a focused positive test.

## Decision -- Maintainer -- 2026-11-27

**Elapsed**: unknown
**Tokens**: unknown
**Tier**: heavy
**ACCEPTED.**

> Please accept both proposals. Do the test graph first. Then the meter

Implement after the test graph work.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-22-config-driven-meter-tiers-and-antigravity.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-23-cost-per-plan.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-26-explicit-file-archive.md`.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-27-drain-issue-intake.md`.
