# Plan: Prepare pins during an authority transition

**Source proposal**: dev/proposals/archive/2026-11-24-terra-transition-pin-preparation.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/working-agreements.md
**In brief**: Prepare a reviewable installer lock and AST correction when release authority files have changed.

## Build summary

Extend the existing `repin` transaction, reader and reviewed-pin commands to work with authenticated prior authority. Preparation produces reviewable data. The Maintainer retains separate application, commit and signing approvals.

## Source proposal

The accepted proposal requires a correction bound to the exact candidate and authenticated prior authority, independent review of its contents, and unchanged signing and ref-movement boundaries.

## Scope

Add an explicit transition option and independently trusted signer fingerprint to the existing `package`, `apply-reviewed-pin` and `commit-reviewed-pin` routes. Reuse the bootstrap used by `transition-packet` and `prepare-reader`. Resolve the prior anchor and candidate as full commit IDs once and pass those IDs into the bootstrap. Verify that exact prior signature and closure before loading any prior tools. Require the running preparer to match committed candidate bytes. An independent reader verifies its digest against the reviewed candidate before invocation.

Permit changed authority only in that authenticated context. Reuse the prior anchor's byte-verified `tests/_ast_attest.py` in the isolated AST child for both passes. Reuse the byte-verified prior `release/repin.py` lock-correction function with the same committed candidate data. All candidate engine, fixture and lock inputs are data. Derive every proposed output from prior results and independently recompute it from the same inputs during reader preparation and before application. Refuse if prior tools cannot evaluate the candidate or exact outputs disagree. Candidate checker code cannot supply or suppress either AST pass. Preserve exact deletion and duplicate refusals.

Bind the prior anchor, candidate, signer and authority bytes to the existing packet, reader record and transaction digest. Before publishing evidence and after each Maintainer approval, recheck the prior anchor, candidate or record-child HEAD, and approved evidence. Before writing or committing, also recheck the relevant preimages and proposed outputs. Compare the packet, launcher, authority members, pinned files, net-change digest, transaction digest and sole-child reader record at their existing entry points. A wrong signer or changed anchor, candidate, member, transaction, record or preimage refuses. Preserve ordinary command behavior.

Preparation writes only to an external ceremony folder and leaves signing and refs alone. Keep separate Maintainer approvals for writing and committing the pin. Prepare fresh evidence after the pin commit. Keep the existing signing gate, including refusal when the normal-layout signing procedure cannot use the changed release driver. If it refuses, signing compatibility needs a separate Maintainer decision. Rehearse only in a disposable repository.

**Reuse.** Searching `release/repin.py` for `boot`, `build_transaction`, `prepare_reader_inputs` and `apply_reviewed_pin` found a prior-authority bootstrap and an existing transaction and reader record. Searching `tests/` for `repin` and `reanchor` found the preparation and ceremony fixtures. Reuse these routes, records and fixtures. If their formats cannot bind all named facts without ambiguity, stop and amend the plan.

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

Extend the existing `repin` fixtures for one valid transition and the named refusal families, with a passing control before refusals. Verify exact outputs and all bindings. Show that a changed candidate checker cannot influence either AST pass and that a prior evaluator unable to handle candidate data refuses before writing. Check unchanged ordinary-route behavior. Exercise the documented commands in a disposable repository without a real signer or trusted ref movement. Run applicable claim, link and scoped diff checks. Record elapsed time, tokens and coverage limits. Security Review remains independent. The real correction, signing and release certification are separate work.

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

## Plan review response -- Codex -- 2026-11-24

Both findings are reflected in Scope and Verification. They name the prior implementations for both AST passes and the lock correction, the fixed candidate and prior IDs, independent verification of the preparer, approval-boundary rechecks, and the two controls. The reuse search is recorded. The signing gate stays as it is. Elapsed and tokens unknown.

## Implementation evidence -- Codex -- 2026-11-24

`8252ec75` is the first review candidate. Two of three focused cases passed on Python 3.13.13, including the existing ordinary-route control. The third generated both outputs from prior authority and refused application without a reader record. Its assertion expected different refusal wording and stopped before the disposable apply and commit steps. The full suite, real correction and signing did not run. Total elapsed and tokens unknown.

## Code review -- Codex -- 2026-11-24

Reviewed commit: 8252ec75e605800585ab895a23373777e3fe54b9

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** The transition route needs the accepted external-folder boundary enforced before it can deliver the plan -- Scope and `release/repin.py` `plain_folder`.
2. **Best alternative.** Reuse the existing external-path check used by reader preparation -- `prepare_reader_inputs`.
3. **What would show it wrong.** A checkout-local ceremony directory permits transition preparation to write in the repository -- `build_packet` and `store_txn`.

**Blocking finding.** `transition-packet` and `package --transition` accept a ceremony directory inside the checkout and write evidence there, contrary to Scope and criterion 2. Before either transition write, resolve the directory and refuse one equal to or inside the repository, including through symlinked ancestors; preserve the ordinary route. Check the public refusal with an outside-folder passing control.

**Rehearsal gap.** Extend the disposable rehearsal to show stale evidence refusing after the pin commit and fresh evidence prepared for the resulting candidate, or provide equivalent direct evidence.

**Functional prose.** The runbook retains the signing boundary and states the transition commands.

**Coverage.** Static review of the committed diff, plan, dispatch, write paths and reviewed-layout route. No tests, execution or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Security Review -- 2026-11-24

Reviewed commit: 8252ec75e605800585ab895a23373777e3fe54b9

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Revise. `authenticate_transition` verifies the exact prior signer, and `build_transaction` uses the prior checker and lock helper, but approval does not verify all the bound evidence.
2. **Best alternative.** Share validation across reader preparation, apply, and commit. Keep the existing transaction format: exact recomputation binds the immutable anchor, whose verified signature binds the signer.
3. **What would show it wrong.** An incorrect net-change digest passing apply or a successful ceremony reporting failure. Apply discards the digest, and dispatch checks the old anchor after signing.

**Required corrections.** Compare the packet and launcher with the exact candidate and authenticated prior template. Require the reader's prior-anchor row to match the verified commit, and compare its net-change digest with the recomputed one. Repeat those checks after approval and compare the commit stop record again. Remove the unused signer context field.

Resolve transition evidence folders without symlink components and require them outside the checkout. Recheck HEAD and the anchor before publishing. Keep candidate directories off the prior checker's import path. Refuse the transition pin option with layout evidence, where the prior pin tools are unavailable.

Limit the new prior preparer load and anchor rechecks to the authenticated preparation and pin routes. A successful signing ceremony intentionally moves the anchor.

**Functional prose.** The runbook retains separate approvals and the signing gate.

**Coverage.** Static review of the committed diff, plan, fixture, runbook, and trust entry points. No tests, rehearsal, or signing. Elapsed and tokens unknown.

## Code review response -- Codex -- 2026-11-24

`3cfc3069` checks the external folder, packet, prior anchor and net change before approving or writing. It rereads the stop record and keeps candidate directories off the prior checker's import path. The new options stay out of the signing and layout routes. `f1a96840` restores the ordinary missing-record refusal, and `574c70f8` verifies the transition commit's exact parent, files and blobs. Earlier pin changes remain covered by the exact transition review.

## Implementation closeout -- Codex -- 2026-11-24

The public rehearsal passed on `574c70f8` in 14.63 seconds under Python 3.13.13. It prepared the owed lock and AST bytes using prior authority, refused checkout-local output and changed evidence, required the reader record and two separate approvals, and rejected stale evidence for the new candidate. The wrong-signer and unsupported-source control, ordinary preparation and existing disposable signing control passed on their implementation commits. The runbook's claim, link and snippet checks passed. No real pins were applied or signed and no full suite ran. Total elapsed and tokens unknown.

Remaining: independently review and approve applying and signing the real candidate. Home: Step 2 signing on the planning board.

**Benefit versus cost**: worth it -- the existing commands now prepare both corrections from signed prior tools. The final handoff check took 14.63 seconds. Revisit the workflow if a future transition still requires a separate driver decision.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| 2 | gpt-6.2-sol | high | 1243 | 64873767 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
