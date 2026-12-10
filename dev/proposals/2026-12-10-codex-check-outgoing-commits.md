# Check outgoing commits before pushing

**Author**: Codex Sol (proposal author)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md` and `dev/agent_collaboration.md` under “Review rules” and “Working tree and commits”.

## Decision summary

The Maintainer approved correcting the pre-push confidentiality check to cover each outgoing commit.

## Context

The [accepted push rule](archive/2026-12-08-claude-simplify-the-push-rule.md) asks agents to confirm that pushed commits hold no credentials or private data. Sweep B on commit `3b62af674e654cba537c14c73414a8adffaebca3` found that the specified `git diff <upstream>..HEAD --stat` reports file names and counts, and shows only the net difference between the two trees.

## Proposal

In “Ordered remote actions” in both collaboration files named below, replace the one sentence beginning “Before pushing, run the applicable pre-commit checks” with these two sentences:

> Before pushing, run the applicable pre-commit checks. Privately review each commit the push would send for credentials or private data, including changes removed by a later commit.

Keep the existing push authorization, branch rules and prohibitions. This is light work because it corrects a prose instruction for the existing check, without changing enforcement or who may push.

## Rationale

A push sends commits, so a file added and then removed can still appear in the history that leaves the machine. Reading each commit gives the agent evidence for the check the Maintainer already accepted.

## Alternatives considered

Keeping the diffstat leaves the check unable to see contents. Reading one full diff between the same two endpoints shows content still present but still misses content removed by a later commit.

## Documentation / doctrine surface

Make the same exact replacement in [`dev/agent_collaboration.md`](../agent_collaboration.md#ordered-remote-actions) and [`templates/core/dev/agent_collaboration.md`](../../templates/core/dev/agent_collaboration.md#ordered-remote-actions). The self-hosted and installed instructions each state the pre-push check where the agent follows it.

## Evidence / verification plan

I created two outgoing commits in a local fixture. The first added a harmless marker and the second removed it. The net diffstat was zero bytes, and the per-commit patches showed the marker. After the edit, compare both rule paragraphs with their prior versions to confirm the exact replacement, then run the applicable prose gates and the clean-candidate Sweep B checks.

## Signals the change is wrong

A reader can satisfy the wording by checking only the tip or the net changes, or the edit changes who can authorize a push.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-10

**Tier**: usual

The proposal makes the existing confidentiality check cover the history a push sends. I read the proposal at `17272a928`, both current push-rule paragraphs and the accepted push-rule Decision. I ran no fixture or push. I found no actionable defect in the proposed wording. The author's fixture is reported evidence, not a run I repeated.

**Foundations**:

1. **Should this happen as framed?** Yes. A tip-to-upstream diffstat cannot show a value added and removed in separate outgoing commits; the proposal requires reviewing each outgoing commit instead.
2. **How does it fit the project?** The replacement sits in the existing pre-push rule in both collaboration files and retains the existing authorization and branch limits.
3. **Best alternative.** A full endpoint diff is simpler but still omits a value removed by a later commit.
4. **What would show it wrong.** The edit is wrong if it permits checking only the endpoint, exposes private findings, or changes who authorizes a push.

**Does any rule weaken or disappear?** The specified replacement preserves the pre-commit checks and strengthens the existing confidentiality check. It leaves the surrounding push and cleanup limits in place. The final diff and prose gates remain implementation verification; I did not inspect an implementation.

## Decision -- Maintainer -- 2026-12-10

**Tier**: light

**ACCEPTED.** The Maintainer selected the first option, “Approve the narrow wording repair,” in the chat dialog about privately checking the outgoing commits. Their exact reply was:

> 1
