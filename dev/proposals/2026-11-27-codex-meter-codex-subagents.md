# Count Codex reviewer usage in Meter

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Meter misses Codex subagent reviews even though their logs record token use.
Update the existing reader so verified reviewer usage reaches the right plan.
Show when evidence is missing and recover the recent costs the logs can prove.
The change uses the current Meter refresh and archive workflow.

## Context

The [drain intake archive](../plans/archive/2026-11-27-drain-issue-intake.md)
shows 32 Sol replies and no Terra usage. In the consented logs for its review
window, the two Terra and two Sol review logs held 65 direct usage records.
Meter's reader rejects their current subagent header. Two stage declarations
also used collaboration names where the meter expects the provider's run ID.
A correct stage declaration on one Terra review still produced no Terra row.
These are source-record counts, before validation or weighting.

## Proposal

Extend the existing Meter reader to validate the current Codex subagent log
format and count direct usage from the verified child run once. Use the model
selected in the child's turn. Count earlier replies in a verified child run
under its first valid stage, then use its later stages as the work changes.
Use the same rule for supported waits.

Resolve the provider's run ID automatically when the harness exposes it. Where
only the parent can establish the child's stage, use an explicit verified
parent-to-child record with an unambiguous stage. If neither source proves
plan ownership, show verified project usage as unassigned. Update the stage
instructions where agents see them so a collaboration name is never offered
as a substitute for a provider ID. Keep existing consent, bounds, and privacy.

Show when related usage could not be attributed in the existing report and
archive cost display. Make recorded totals visibly partial in that case.
Use a bounded reread of the already consented recent sources to repair the
affected retained evidence without double counting. Recover the last five
archived cost tables where supported by the logs and identify what remains
unavailable. No new service, periodic scan, or repeated closeout refresh.

## Rationale

The code already has the direct counts, model context and stage mechanism. It
needs to validate how the current provider links these records. This corrects
the small set of inputs at fault and avoids an additional step for each review.

## Alternatives considered

Require every coordinator to pass a run identifier by hand. This would still
leave the reader rejecting valid logs. Guessing from model names or time
overlap could charge the wrong plan when work overlaps.

## Documentation / doctrine surface

Update the Meter reader and its shipped twin, plus the existing stage help and
Meter guidance where needed. Update the archive cost display and affected
recent cost tables through the existing archive/report workflow.

## Evidence / verification plan

### Tests required

Exercise the existing reader and export with a parent and child using different
models, an explicit stage and a later stage, work before the first child
declaration, copied records, a missing or conflicting child binding, and a
repeat recovery. Check raw counts, weighted totals, plan assignment, and
visibility of unassigned work. Preserve existing privacy and legacy checks.

### Examples / smoke checks

Verify one ordinary and one Security Review against direct counts in an
already consented local sample, without exposing log text or identifiers.
Confirm what the same recovery can substantiate for the last five archives.
Run the scoped prose checks.

#### Security preflight

S1. The existing consent file defines readable roots. Provider records supply
run identities and counts. Project and stage evidence comes from Cairn's
existing verification and stage records.

S2. Alter the child's parent identity or introduce a conflicting stage in the
fixture. Neither can assign the child's usage to that plan. The matched
fixture must still count the child once.

S3. The existing Meter refresh reads only configured sources. Its help will
say, “Meter assigns reviewer usage only when it can verify the run and its
plan.” Focused reader and export tests exercise that promise.

S4. Ambiguous identity or stage leaves work unassigned or unverified. The
report marks any known gap, and a failed repair preserves the prior ledger.

S5. Someone who can rewrite consistent metadata in the consented logs and
local stage records could alter measured figures. These figures remain local
estimates of weighted cost and grant no authority.

### Independent scientific check

N/A. No scientific claim changes.

## Signals the change is wrong

A recorded Terra review disappears from a plan, a child is charged for its
parent's work, or repeating recovery adds the same usage again.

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
