# Plan: Prepare pins during an authority transition

**Source proposal**: dev/proposals/2026-11-24-terra-transition-pin-preparation.md
**Status**: revising-plan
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

## Plan review -- Codex -- 2026-11-24

Reviewed commit: adb78403d73fc623b0472053529b485d4540a7e1

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The existing route serves the accepted correction, but the plan omits trusted output derivation and its required controls -- proposal Proposal and Evidence.
2. **Best alternative.** Reuse the existing packet and transaction while preserving that obligation -- plan Reuse; `release/REANCHOR_RUNBOOK.md` reviewed-pin route.
3. **What would show it wrong.** A candidate checker suppressing an owed correction or prior authority unable to evaluate the candidate without refusal would disprove delivery -- proposal Evidence.

**Blocking finding.** The plan does not require prior authority to derive or independently verify the exact outputs, or the accepted controls for a changed checker and a prior checker unable to evaluate the candidate. Add to Scope after the sentence ending “authenticated transition context”: “Use authenticated prior authority to derive or independently verify the exact lock and AST outputs from committed candidate data; refuse if it cannot evaluate the candidate. A changed candidate checker must not supply or suppress evidence used for application.” Add to Verification after its first sentence: “Show that a changed candidate checker cannot supply or suppress owed evidence, and that prior authority unable to evaluate the candidate refuses.”

**Reuse record.** The template requires the actual near-duplicate search and findings; add the query or path and what it found.

**Functional prose.** No existing rule expressly weakens; preserve the runbook limits stated in Scope.

**Coverage.** Read the plan, accepted proposal, template, relevant runbook and command dispatch; no tests, independent security review or full source audit. Elapsed: unknown. Tokens: unknown.

## Plan review -- Codex Security Review -- 2026-11-24

Reviewed commit: adb78403d73fc623b0472053529b485d4540a7e1

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Proceed after specifying trusted derivation and rechecks. `boot` loads prior tools, but `ast_view` imports the candidate checker.
2. **Best alternative.** Reuse prior AST and lock logic with raw candidate data. The local anchor contains both helpers.
3. **What would show it wrong.** Prior-tool failure allowing a correction, or an anchor change passing authorization. `main` verifies an ID that `boot` resolves again, and the write and commit rechecks cover HEAD.

**Scope correction.** Add: “Resolve the prior anchor and candidate as full IDs. Authenticate that exact prior commit before loading its tools. Verify the authorized preparer digest independently before running it. Derive or independently reproduce every proposed byte with the prior commit’s AST checker and lock-correction logic using committed candidate data. Use the prior checker for both AST passes. Refuse if the prior tools cannot evaluate the candidate or their exact outputs disagree. Before publishing evidence and after each Maintainer approval, recheck the anchor, candidate or record-child HEAD, and approved evidence.”

**Verification correction.** Add: “Show that a changed candidate checker cannot influence either AST pass and that prior-tool inability to evaluate the candidate refuses.”

**Functional prose.** Preserve the signing gate. Add: “Fresh evidence is preparation only. If the existing signing procedure refuses the changed `release/repin.py`, stop for a separate Maintainer Decision.” `run_ceremony` requires anchored driver bytes outside the reviewed layout path.

**Coverage.** Static plan and entry-point review. No implementation, rehearsal, signature verification or tests. Elapsed: unknown. Tokens: unknown.
