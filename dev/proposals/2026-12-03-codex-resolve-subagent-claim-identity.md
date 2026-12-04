# Match a subagent's claim to its later commit

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Let a delegated agent commit and release its own claims across shell calls, with the same protection against overlapping work.

## Context

In [#110](https://github.com/MSUHydrogeology/cairn/issues/110), two Claude Code subagents reported that the commit hook treated their own claims as another writer's. The report's workaround required an identity override. In the current code the delegated fallback in `dev/tools/_intent/identity.py` looks for an intent command in a transcript. Claim creation and a Git hook run as different commands. This is a plausible lead, and the failure has not been independently reproduced on the current branch. The [stage identity change](archive/2026-12-02-claude-subagent-stage-identity.md) addressed cost attribution.

## Proposal

Trace the identity that claim creation and the hook receive in separate shell calls in a supported delegated session. Make both use one resolver for claims. Prefer a stable harness-provided child identity when available. Where identity requires corroboration, require a unique match to the actual caller and parent context. Leave the present overlap behavior in place when identification fails. Explain that case in the diagnostic with a supported recovery. A sibling, parent, shared display name or recent transcript alone establishes no ownership.

Keep the existing opt-in around transcript reads, their bounds, and their local-only handling. Use the existing claim records and installed intent package. This work changes how ownership is recognized, which earns a plan Security Review. Meter attribution, claim formats and hook installation stay as they are.

## Rationale

Agents need to follow the ordinary claim-and-commit sequence across tool calls. Consistent ownership also keeps the pre-commit warning useful.

## Alternatives considered

Document the override as the normal method. That costs little but leaves a manual requirement on every affected subagent. Sharing the parent's claims would make commits easier by conflating independent writers.

## Documentation / doctrine surface

Update the affected parts of `dev/tools/_intent/` and the matching `templates/modules/team-gated/_intent/` files. If recovery guidance changes, use the existing intent documentation. No changes to governing instructions.

## Evidence / verification plan

Use the existing intent test fixtures in `tests/test_intents.py`. Verify a claim followed by an explicit Git commit in a new shell process, and confirm the current overlap response for another writer and ambiguous identity. Check an ordinary non-delegated commit and shipped parity. Verify the reported harness route before claiming the issue fixed. Use synthetic identity data in tests. No broad test run.

## Signals the change is wrong

The same child still needs an override, or a different writer is recognized as the claimant.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to let a child agent claim and commit across separate shell
calls while retaining overlap protection. I read the committed proposal,
`dev/tools/_intent/identity.py`, `cli.py`, `conflict.py`, and the work-intents
guidance. I did not reproduce the reported harness behavior or run tests.

1. **Finding — the stated lead is attached to the wrong path.**
   `_own_claude_agent_id` is called from `stage_identity`, whereas claim
   creation and both hooks use `resolve_agent_identity` (`identity.py`,
   `cli.py` and `conflict.py`). The transcript match therefore does not itself
   explain a claim and hook mismatch. Correct the context to distinguish
   stage attribution from claim ownership and keep the cause open until the
   actual claim and hook identities are traced.
2. **Finding — the release boundary needs explicit verification.**
   The post-commit hook releases matching claims using the resolved agent
   (`cli.py`, `_cmd_auto_release`); pre-commit also separately requires a
   session token (`conflict.py`, `_precommit_check_impl`). A child identity that
   is correct for one hook but aliases a parent or sibling at the other can
   release their claim, or fail to recognize its own. Add verification that a
   successful child commit releases only its own claim, that unresolved or
   ambiguous identity releases no other writer's claim, and that the token
   used for pre-commit ownership reflects the same proven child identity.

**Foundations**:

1. **Should this happen as framed?** Yes, provided ownership is proven at both hooks; otherwise an explicit per-session override remains safer.
2. **How does it fit the project?** It builds on the existing claim log, opt-in hooks and stage identity work; the latter is a separate consumer.
3. **Best alternative.** Keep the current resolver and document a distinct child-scoped override, accepting the manual step and its configuration risk.
4. **What would show it wrong.** A supported harness cannot provide a uniquely corroborated child identity across calls, or a sibling can be treated as the claimant.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted both findings. The transcript fallback serves Meter stage attribution. It does not run on the claim path. The cause of the adopter's mismatch remains open. Start by tracing the actual claim identity, pre-commit identity and session token, and post-commit release identity through separate shell calls in the reported harness. The three operations must agree on the same verified child. Confirm the existing opt-in and data boundaries. Leave stage attribution alone.

Use the public claim and Git commit routes to show that the child can commit and releases only its own claim. Verify that a sibling's claim remains held and that unresolved or ambiguous identity cannot claim that exception or release another writer's claim. If a supported harness supplies no way to establish a unique identity, keep present overlap behavior and report the unmet case instead of treating the parent or a display name as the child. Keep Security Review at the plan stage.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
