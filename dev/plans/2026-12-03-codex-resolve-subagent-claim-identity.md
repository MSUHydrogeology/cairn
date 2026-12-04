# Plan: Match delegated claims to the Git hooks

**Source proposal**: dev/proposals/archive/2026-12-03-codex-resolve-subagent-claim-identity.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Build summary

Use the same verified child identity through claim creation, pre-commit checks and post-commit release.

## What exists

Claim creation and both hooks use the current work-intent identity resolver. The session-token helper resolves separately. Meter stage attribution has a different transcript fallback. The original mismatch in issue #110 remains unconfirmed on this branch.

## The work

- Trace issue #110's Claude Code child claim and Git commit across separate invocations in a disposable repo. Record the identity sources and whether the claim owner, pre-commit identity and session token, and post-commit release identity all derive from the same child. Keep native identifiers, transcript content and credentials out of the record. If the reported route cannot supply verified child identity consistently, record the unsupported route and keep existing overlap and release behavior there.
- In `dev/tools/_intent/identity.py`, reuse the existing identity/token derivation for a stable child identity only when it is supported and bound to the same parent context. Use the verified child consistently in `cli.py` and `conflict.py` if a caller needs a change. Avoid widening the transcript reader or treating a parent session, display name or a guessed child as a confirmed claimant. Keep current configuration, stored IDs and hook policy. A recognized but ambiguous delegated route cannot silently gain own-claim suppression or release another agent's claim.
- Keep matching copies in `templates/modules/team-gated/_intent/`. For unresolved or ambiguous ownership, tell the caller that the child cannot be verified and point to the existing isolated-worktree recovery. Record the same guidance in the existing intent documentation. Keep stage metering and governing instructions as they are.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Use the existing public intent-hook fixture in `tests/test_intents.py`. Test a delegated claim and explicit Git commit in separate shell processes, release of only the matching claim, ordinary non-delegated commit, and sibling overlap. Check a claimed identity with no matching child token. Ambiguity must preserve the overlap response and another writer's claim and give the recovery diagnostic. Verify the reported route before claiming #110 closed. Use synthetic identity data in fixtures and compare the installed copies.

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan needs three corrections before implementation. I read the committed plan, accepted proposal, intent identity and hook call sites, existing intent tests and work-intents guidance. I did not run the tests or reproduce the reported harness route.

1. **Finding — the trace can miss the reported route.** The accepted proposal's response calls for tracing the reported Claude Code harness; the plan permits any supported delegated harness. A successful trace of a different harness would not explain issue #110. Name the reported route as the trace target, and record it as unsupported if its identity cannot be established.
2. **Finding — pre-commit token agreement is not an acceptance check.** `dev/tools/_intent/conflict.py` checks `resolve_session_token()` separately from `resolve_agent_identity()` before suppressing an own claim. The accepted response requires the token and identities to reflect the same verified child. Name the token in the trace and verification, including a case where the identity appears resolved but the token is absent or belongs to another context.
3. **Finding — recovery is omitted.** The accepted proposal requires a diagnostic and supported recovery when identification fails; the plan makes documentation conditional and names no diagnostic. Specify the diagnostic and recovery for the unresolved or ambiguous route and verify it through the public hook or command. Preserve the existing overlap policy.

**Foundations**:

1. **What already exists?** `dev/tools/_intent/identity.py` resolves identity and session tokens; `tests/test_intents.py` exercises claims and hooks in a disposable repository.
2. **Is the arc complete?** The plan includes both hooks and the shipped twin, but needs the token, reported route and recovery corrections above.
3. **Is there a simpler set of changes?** Reuse the current resolver and fixture as planned; the trace may show that documentation and a supported override are the only safe outcome for an unsupported route.
