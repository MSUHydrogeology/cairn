# Plan: Prepare pins during an authority transition

**Source proposal**: dev/proposals/2026-11-24-terra-transition-pin-preparation.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/working-agreements.md
**In brief**: Prepare a reviewable installer lock and AST correction when release authority files have changed.

## Build summary

Extend the existing `repin` transaction, reader and reviewed-pin commands to work with authenticated prior authority. Preparation produces reviewable data only; the Maintainer retains the separate application, commit and signing approvals.

## Source proposal

The accepted proposal requires a correction bound to the exact candidate and authenticated prior authority, independent review of its contents, and unchanged signing and ref-movement boundaries.

## Scope

Add an explicit transition option and independently trusted signer fingerprint to the existing `package`, `apply-reviewed-pin` and `commit-reviewed-pin` routes. Reuse the authenticated prior-authority bootstrap used by `transition-packet` and `prepare-reader`; require the running preparer to match committed candidate bytes. Permit the existing transaction builder to handle changed authority only in that authenticated transition context. Preserve its AST and lockfile outputs, exact deletion and duplicate refusals, and existing transaction format where its bindings suffice.

Bind the prior anchor, candidate, prior signer and changed candidate authority to the existing packet, reader record and transaction digest. Before preparing reader inputs or applying, recompute the transaction from the exact reviewed candidate and check the packet, launcher, authority members, pinned files, net-change digest, transaction digest and sole-child reader record. Recheck preimages and outputs at write and exact-path commit boundaries. A wrong signer, changed anchor, candidate, member, transaction or preimage refuses. Do not let a transition option weaken ordinary commands or let candidate code serve as prior authority.

Preparation writes only to an external ceremony folder and does not sign or move refs. Maintain separate Maintainer approvals for writing and committing the reviewed pin, and the existing transition signing ceremony. Prepare fresh ceremony evidence after the pin commit. Do not execute the actual correction or signing as implementation verification.

**Reuse.** Reuse `boot`'s authenticated prior-authority path, the existing transaction encoding, packet and reader record, reviewed-pin preconditions and transition signature check. If those formats cannot bind all named facts without ambiguity, stop and amend the plan rather than introducing a parallel packet.

### Documentation / doctrine surface

Update `release/REANCHOR_RUNBOOK.md` and command help to describe the transition options and fresh-evidence step. Preserve the AST runbook's self-service limits and existing authority boundaries.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| 1 | Extend existing preparation, reader and reviewed-pin routes | Plan review | Bound transition transaction and refusals |
| 2 | Document and verify the existing-route handoff | 1 | Focused fixture evidence and runbook |

## Acceptance criteria

**1.** A changed-authority fixture with owed AST and lock corrections prepares the existing transaction, binds it to the authenticated prior signer and exact candidate, and lets an independent reader inspect its outputs. A wrong signer or changed anchor, candidate, member, transaction, preimage or reader record refuses before writing. Missing or duplicate symbols retain their existing refusals. Ordinary behavior remains intact.

**2.** A disposable rehearsal shows separate Maintainer approvals for apply and exact-path commit and requires fresh evidence afterward. Preparation and reader inputs neither write repository files nor sign or move refs. The runbook states the boundary and the commands a reader and Maintainer use.

## Scope delta

**Scope delta**: preserved.

## Verification

Extend the existing `repin` fixtures for one valid transition and the named refusal families, with a passing control before refusals. Verify exact transaction outputs, receipt bindings and unchanged ordinary-route behavior. Exercise the documented commands in a disposable repository without a real signer or trusted ref movement. Run applicable claim, link and scoped diff checks. Record elapsed time, tokens and coverage limits. Security Review remains independent; actual correction, signing and release certification are separate Maintainer-controlled work.
