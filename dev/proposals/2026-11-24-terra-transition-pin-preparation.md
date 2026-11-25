# Prepare reviewed pins during an authority transition

**Author**: GPT-6.1 Terra
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/testing.md, dev/rules/working-agreements.md
**In brief**: Let the existing release tools prepare a reviewable pin correction when the release checkers themselves have changed.

## Decision summary

Allow the existing `repin` commands to prepare a proposed correction to the installer lock and AST baselines during a reviewed authority transition. An AST baseline records fingerprints of installer definitions; the lock records installed files. Preparation would authenticate the prior signed authority and bind the exact candidate and proposed bytes for independent review. The Maintainer would still approve application and signing. The tradeoff is a narrow change to release authority code and its review burden.

## Context

On candidate `d765fed3`, `transition-packet` and `prepare-reader` succeeded with the independently known prior signer fingerprint. Ordinary `status` and `package` refuse because authority members, including the AST checker, differ from the signed anchor. `build_transaction` separately refuses a changed authority closure. Thus the transition packet can be prepared, but the maintained ordinary command cannot prepare the owed combined correction. The forward AST route is not a substitute: it refuses lockfile debt and requires a separate Decision for exact candidate bytes.

## Proposal

Extend the existing transaction preparation and reviewed-apply commands to handle this transition using authenticated prior authority and an independently supplied signer fingerprint. Use that prior authority to derive or independently verify the exact lock and AST outputs from committed candidate data. A changed candidate checker cannot supply or suppress the evidence used for application. If the prior authority cannot evaluate the candidate, stop and return to the Maintainer. Bind the full prior anchor, candidate, authority bytes, transaction inputs, preimages, proposed output bytes and digest. The independent reader verifies those bindings and the actual changes before recording review. Preserve existing refusals for stale or mismatched inputs, unreviewed missing symbols and duplicate symbols. Application and exact-path commit remain separate Maintainer approvals. Signing and moving the anchor remain the existing transition ceremony. After any pin commit, prepare fresh evidence for the resulting candidate.

The Maintainer decides whether to authorize this change and its exact scope. This proposal does not authorize a correction, a new trust root, a signature or a ref move.

## Rationale

Reuse the existing transaction and reader records so the same correction can be inspected and applied with the established boundaries. Avoid adding another packet type or parallel release workflow.

## Alternatives considered

The maintained AST runbook permits a narrow self-service update only when its allowlist and dry-run preconditions hold; otherwise it calls for a Maintainer-run, dry-run-verified direct correction. A Maintainer can use that manual route where applicable and separately address the lockfile under its existing rules, then review the exact resulting changes. Applicability to the present debt has not been established. Doing nothing leaves preparation blocked; the forward-only baseline route has different authority and cannot resolve outstanding lockfile debt.

## Documentation / doctrine surface

Update `release/REANCHOR_RUNBOOK.md` and the `repin` command help with the supported transition preparation route. Keep the AST runbook's self-service limits and the existing Maintainer and reader boundaries. No doctrine change is proposed.

## Evidence / verification plan

Review the current and changed authority paths and demonstrate preparation against a small committed candidate with a changed authority member and owed AST and lock corrections. Independently inspect the proposed output and transaction binding. Show that a changed candidate checker cannot supply or suppress owed evidence, and that a prior checker which cannot evaluate the candidate stops the operation. Show that a wrong signer, changed candidate or authority, stale preimage, unreviewed deletion and duplicate symbol refuse without repository writes. Show that the unchanged ordinary path still works and that preparation and reader input leave signing and refs untouched.

### Tests required

Extend the existing `repin` fixtures for the successful transition and the named refusals; reuse their ordinary-path controls. No full suite is proposed here.

### Examples / smoke checks

Exercise the documented preparation and reader-input commands in a disposable repository; verify the resulting transaction digest and exact candidate. Run applicable claim and link checks for the updated runbook.

### Security preflight

Prior signed authority and the independently known signer fingerprint are the trust boundary; candidate bytes and proposed outputs are review inputs, not authority. A changed candidate, bad signature or stale preimage must stop rather than fall back to candidate authority. An attacker controlling the execution host or reviewer can still mislead the ceremony; the checks do not claim containment of candidate code or host compromise.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

Preparation accepts the wrong signer or candidate, hides a changed output, writes a repository file, or lets a review for one transaction authorize another. Any of these requires withdrawal or repair before use.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance.

## Ordinary review — Codex — 2026-11-24

The proposal addresses the observed gap in the release procedure with the existing transaction and reader record. Its decision summary identifies the change, the authority needed to review it, and the implementation cost. The proposed checks distinguish preparation from the Maintainer's application and signing decisions.

I compared the scope with the maintained packet and reader commands and their observed successful preparation. I did not review any implementation or rerun tests. Elapsed and tokens unknown.

## Security review response — Codex — 2026-11-24

The Security Review found that the current transaction calls the candidate's AST checker. The proposal now requires independently derived or verified outputs under authenticated prior authority. It adds refusal controls for a changed checker that supplies or suppresses evidence and for a candidate the prior authority cannot evaluate.

Sol accepted that correction after a static recheck of the revised proposal and the two refusal controls. No tests or implementation were reviewed. Elapsed and tokens unknown.

## Decision -- Maintainer (scribed by Codex) -- 2026-11-24

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer's authorization:

> Accept and implement (Recommended)
