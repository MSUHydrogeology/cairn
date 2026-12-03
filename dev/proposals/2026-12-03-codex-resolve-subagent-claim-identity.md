# Match a subagent's claim to its later commit

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Let a delegated agent commit the files it claimed in an earlier shell call, with the same protection against overlapping work.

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
