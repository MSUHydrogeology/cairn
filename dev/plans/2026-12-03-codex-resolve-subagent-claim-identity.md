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

- Trace a claim and Git commit in a supported delegated harness across separate invocations. Record the identity source and agreement between the three entry points without logging native identifiers, transcript content or credentials. Use a disposable ordinary repo. If the harness cannot supply a verified child identity consistently, record the exact unsupported route and keep existing overlap and release behavior there.
- In `dev/tools/_intent/identity.py`, reuse the existing identity/token derivation for a stable child identity only when it is supported and bound to the same parent context. Use the verified child consistently in `cli.py` and `conflict.py` if a caller needs a change. Avoid widening the transcript reader or treating a parent session, display name or a guessed child as a confirmed claimant. Keep current configuration, stored IDs and hook policy. A recognized but ambiguous delegated route cannot silently gain own-claim suppression or release another agent's claim.
- Keep matching copies in `templates/modules/team-gated/_intent/`. Update recovery guidance in the existing intent documentation if needed. Keep stage metering and governing instructions as they are.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Use the existing public intent-hook fixture in `tests/test_intents.py`. Test a delegated claim and explicit Git commit in separate shell processes, release of only the matching claim, ordinary non-delegated commit, sibling overlap, and ambiguity preserving the overlap response and holding any other writer's claim. Verify the reported route before claiming #110 closed. Use synthetic identity data in fixtures and compare the installed copies.
