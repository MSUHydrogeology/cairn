# Explain who supplies the test count

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-16
**Reviews**: none yet
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Have the command tell agents to obtain direct permission to exceed the routine limit and use the preview for the count. Keep every launch check.

## Context

The Maintainer directly approved exceeding ten on each platform. I had to ask again for three exact numbers because the previous rule assigned the count to the Maintainer. The Maintainer has directed a change to that rule. The command still tells the agent to ask for exact numbers.

## Proposal

Align help, refusal messages, and resume instructions with the new rule. For example, when a preview shows 78 files on Linux, an agent with direct permission to exceed ten for that work on Linux can use `--maintainer-approved 78`. If the count changes, check what changed and use the new count within the same permission. Ask before going outside it. A request to finish a task alone grants no such permission.

Leave the existing flag, exact comparison, saved scopes, host checks, canary accounting, and whole-graph requirements alone. On resume, use the same count that the launch check computes when canaries are present. The runner checks numbers. The agent must check the Maintainer’s words.

## Rationale

An agent following the command should reach the same answer as one reading the testing rule.

## Alternatives considered

Leaving old prompts in place invites another redundant question. Removing the count check would let an unexpected expansion start.

## Documentation / doctrine surface

The testing rules, graph guide, and human instructions carry the Maintainer’s rule edit. This companion changes guidance in `dev/tools/_test_graph/core/cli.py` and `dev/tools/_test_graph/core/run.py` and their installed copies under `templates/modules/default-on/`. Refresh their lock entries. No change to selection, test acceptance, or pytest controls.

## Evidence / verification plan

Read command help. Use a disposable project to preview a run above ten and check refusal without the flag and on a mismatch. Verify that the resume instruction uses the launch count, including after a canary. Compare both pairs, and run prose checks and `quality_check.py --sub neutrality`.

## Signals the change is wrong

An agent treats a routine task request as permission, asks for new numbers inside the approved work, or launches more than the preview covered.

## Scope delta

Preserved.

## Review -- Codex (independent Proposal Reviewer) -- 2026-12-16

**Tier**: usual

The command should tell the agent to get the Maintainer's direct permission to exceed the routine limit for the work on that host. The preview supplies the number the command checks.

1. **Should this happen as framed?** Updating command guidance lets the Maintainer approve the work once and lets the runner catch a stale count.
2. **How does it fit the project?** Reuse `run --preview`, the existing `--maintainer-approved` flag, and the saved recipe. Keep the separate requirement for the Maintainer to call for a whole-suite run.
3. **Best alternative.** Publish the new rule alone. That costs fewer edits, but the old refusal and resume messages would still send agents back to the Maintainer for a number.
4. **What would show it wrong.** The command asks for an exact count from the Maintainer, omits the need for direct permission, or gives a count a current resume preview would refuse.

**Does any rule weaken or disappear?** The Maintainer's stated direction removes their duty to supply the count. The direct permission, host and work limits, and launch checks still apply.

**Finding.** Specify that the resume hint must agree with `run --resume --preview` on the saved scope. In `dev/tools/_test_graph/core/run.py`, lines 914–949 rebuild a valid resume with no new canary batches and include the earlier launched files. The interrupted run can still count its graph-added canary separately. Applying that interrupted run's `_approval_count` to the hint could therefore give a number the resumed run rejects. Keep the hint tied to the saved resume total and compare it with the public resume preview after a graph-added canary.

I traced preview, refusal, and resume in the committed source. I did not run the graph or permanent tests.
