# Plan: Match delegated claims to the Git hooks

**Source proposal**: dev/proposals/archive/2026-12-03-codex-resolve-subagent-claim-identity.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Build summary

Use the same verified child identity through claim creation, pre-commit checks and post-commit release.

## What exists

Claim creation and both hooks use the current work-intent identity resolver. The session-token helper resolves separately. Meter stage attribution has a different transcript fallback. The original mismatch in issue #110 remains unconfirmed on this branch.

## The work

- Trace issue #110's Claude Code child claim and Git commit across separate invocations in a disposable repo. Record the identity sources and whether the claim owner, pre-commit identity and session token, and post-commit release identity all derive from the same child. Keep native identifiers, transcript content and credentials out of the record. If the reported route cannot supply verified child identity consistently, record the unsupported route and keep existing overlap and release behavior there.
- In `dev/tools/_intent/identity.py`, reuse the existing identity and token derivation for a stable child identity only when it is supported and bound to the same parent context. Use the verified child consistently in `cli.py` and `conflict.py` if a caller needs a change. Keep the existing overlap policy's independent session evidence even if child ownership cannot be proven. In that case grant neither own-claim suppression nor automatic release of another claim. Avoid widening the transcript reader or treating a parent session, display name or a guessed child as a confirmed claimant. Keep current configuration and stored IDs.
- Keep matching copies in `templates/modules/team-gated/_intent/`. For unresolved or ambiguous ownership, tell the caller that the child cannot be verified and point to the existing isolated-worktree recovery. Record the same guidance in the existing intent documentation. Keep stage metering and governing instructions as they are.

## Scope check

Preserves the accepted proposal and its review response.

## Shown working

Use the existing public intent-hook fixture in `tests/test_intents.py`. Test a delegated claim and explicit Git commit in separate shell processes, release of only the matching claim, ordinary non-delegated commit, and sibling overlap. Exercise a child identity with no matching token or with the wrong parent through Git. Verify that a separately established overlap still blocks when required, and that a commit under the existing warning policy leaves the other writer's claim held. Check the unresolved identity diagnostic. Verify the reported route before claiming #110 closed. Use synthetic identity data in fixtures and compare the installed copies.

### Trace of issue #110

On macOS with Python 3.13.13, a synthetic parent and two child contexts resolved to the same claim identity and token when they supplied the same parent session. This verifies that the existing claim resolver ignores the child-only field in that route. It does not explain why the issue reporter saw different claim and commit identities. The Claude Code command is unavailable in this shell. The vendor documents a child identifier in its own hook payload, with no documented child-identity binding inherited by the Git hooks. Verify the native claim and commit calls before changing how either hook grants ownership. Overlap behavior and hook code remain unchanged. Issue #110 is open. [Claude Code hook input](https://code.claude.com/docs/en/hooks#common-input-fields)

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan needs three corrections before implementation. I read the committed plan, accepted proposal, intent identity and hook call sites, existing intent tests and work-intents guidance. I did not run the tests or reproduce the reported harness route.

1. **Finding — the trace can miss the reported route.** The accepted proposal's response calls for tracing the reported Claude Code harness; the plan permits any supported delegated harness. A successful trace of a different harness would not explain issue #110. Name the reported route as the trace target, and record it as unsupported if its identity cannot be established.
2. **Finding — pre-commit token agreement is not an acceptance check.** `dev/tools/_intent/conflict.py` checks `resolve_session_token()` separately from `resolve_agent_identity()` before suppressing an own claim. The accepted response requires the token and identities to reflect the same verified child. Name the token in the trace and verification, including a case where the identity appears resolved but the token is absent or belongs to another context.
3. **Finding — recovery is omitted.** The accepted proposal requires a diagnostic and supported recovery when identification fails; the plan makes documentation conditional and names no diagnostic. Specify the diagnostic and recovery for the unresolved or ambiguous route and verify it through the public hook or command. Preserve the existing overlap policy.

**Foundations**:

1. **What already exists?** `dev/tools/_intent/identity.py` resolves identity and session tokens; `tests/test_intents.py` exercises claims and hooks in a disposable repository.
2. **Is the arc complete?** The plan includes both hooks and the shipped twin, but needs the token, reported route and recovery corrections above.
3. **Is there a simpler set of changes?** Reuse the current resolver and fixture as planned; the trace may show that documentation and a supported override are the only safe outcome for an unsupported route.

## Plan Security Review -- Codex (Security Review) -- 2026-12-03

The plan needs one clarification before implementation. I read the committed plan, accepted proposal, identity resolver and both hook paths. I did not run a live harness trace or execute hook tests. The plan changes how the hooks recognize ownership, and the implementation must show that an identity from the wrong parent context leaves the other writer's claim protected.

**Finding — child ownership and the overlap policy need separate evidence.** In `dev/tools/_intent/conflict.py`, `_precommit_check_impl` uses the token both to recognize an own claim and to decide whether an opted-in block can be enforced. In `dev/tools/_intent/cli.py`, `_cmd_auto_release` compares the resolved owner with the held claim. If an ambiguous child loses a token that the current policy uses to enforce an independently established overlap, a commit that previously blocked could proceed with a warning. If the child instead inherits the parent's owner identity, the release hook could clear the parent's claim. Specify that the child ownership decision grants neither own-claim suppression nor release without matching caller and parent evidence, while the existing overlap policy continues to use its own valid session evidence. Name one synthetic wrong-parent case through the public hooks. Show that an existing block on a separately established overlap still blocks, and that when a commit can proceed under the existing policy, the other writer's claim remains held.

**Foundations**

1. **What already exists?** The intent resolver derives a session identity and token, and the public Git hook fixture can check the warning, enforcement decision and live claims.
2. **Is the arc complete?** Both hooks and the shipped copies are in scope. The plan needs an explicit distinction between evidence of child ownership and evidence used by the current overlap policy.
3. **Is there a simpler set of changes?** If the trace finds no stable child identity bound to the caller and parent, preserve the existing policy and use the planned diagnostic and isolated-worktree recovery for that route.

## Native Claude Code trace -- Claude Opus 5.5 (coordinator) -- 2026-12-04

Run in a throwaway clone of `0.10-dev` with both intent hooks installed, by a real background subagent of a Claude Code desktop-app session (version 2.1.331, macOS), each step in its own Bash call; no `CAIRN_AGENT`, no bypass variable. Identifiers were compared, never recorded.

- The subagent's shell had `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CODE_CHILD_SESSION`, and no `CLAUDE_CODE_AGENT_ID`.
- `whoami` and `whoami --session-token` gave the same values before and after the claim.
- `claim`, then `git commit -- <file>` in a later call: the pre-commit check passed, the commit succeeded, and the post-commit hook released the claim.
- The claim's `agent` equals the parent session's `whoami`: in this harness a subagent resolves to its parent's identity, consistently, so claim and commit agree.

So issue #110 does not reproduce on this route. Its report records the claimant as a display name (`agent='Claude Sonnet 5.5'`), which these session variables do not produce, so the reported route differs (another harness or version, or an agent name configured outside them). On this route sibling subagents share one identity, so claims cannot separate them; that is the existing overlap limit, not a new defect.

## Maintainer disposition, 2026-12-04

“Just retire #110 and call it done.” The native trace is the final evidence
for this item. Retire the remaining implementation and verification and
close the issue as not planned.

## Plan costs

Saved Meter report age 212 min. Overall coverage is unknown. Recent attribution recovery was partial. 8294 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| trace | gpt-6.2-sol | high | 13 | 945739.2 | 3225.9 s | unknown |
| revise-plan | gpt-6.2-sol | high | 4 | 260062.4 | none | unknown |
| security-plan-review | gpt-6.2-sol | high | 15 | 900764.8 | none | unknown |
| plan-review | gpt-6.2-sol | high | 13 | 818587.2 | none | unknown |

Commits: 9 before the archive commit (changed the plan or name it).
