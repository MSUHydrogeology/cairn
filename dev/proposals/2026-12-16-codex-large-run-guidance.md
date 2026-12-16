# Explain who supplies the test count

**Author**: Codex
**Status**: awaiting-decision
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-16
**Reviews**: proposal usual 3fb308f43 (Codex, 2026-12-16)
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Have the command tell agents to obtain direct permission to exceed the routine limit and use the preview for the count. Keep every launch check.

## Context

The Maintainer directly approved exceeding ten on each platform. I had to ask again for three exact numbers because the previous rule assigned the count to the Maintainer. The Maintainer has directed a change to that rule. The command still tells the agent to ask for exact numbers.

## Proposal

Align help, refusal messages, and resume instructions with the new rule. For example, when a preview shows 78 files on Linux, an agent with direct permission to exceed ten for that work on Linux can use `--maintainer-approved 78`. If the count changes, check what changed and use the new count within the same permission. Ask before going outside it. A request to finish a task alone grants no such permission.

Leave the existing flag, exact comparison, saved scopes, host checks, canary accounting, and whole-graph requirements alone. Keep the saved count in the resume hint. Use `run --resume --preview` to check it. A resumed run includes earlier launches, even a canary that the first preview counted separately. The runner checks numbers. The agent must check the Maintainer’s words.

## Rationale

An agent following the command should reach the same answer as one reading the testing rule.

## Alternatives considered

Leaving old prompts in place invites another redundant question. Removing the count check would let an unexpected expansion start.

## Documentation / doctrine surface

The testing rules, graph guide, and human instructions carry the Maintainer’s rule edit. This companion changes guidance in `dev/tools/_test_graph/core/cli.py` and `dev/tools/_test_graph/core/run.py` and their installed copies under `templates/modules/default-on/`. Refresh their lock entries. No change to selection, test acceptance, or pytest controls.

## Evidence / verification plan

Read command help. Use a disposable project to preview a run above ten and check refusal without the flag and on a mismatch. Compare the resume instruction with `run --resume --preview` on the saved scope after a graph-added canary. Compare both pairs, and run prose checks and `quality_check.py --sub neutrality`.

## Signals the change is wrong

An agent treats a routine task request as permission, asks for new numbers inside the approved work, or launches more than the preview covered.

## Scope delta

Preserved.

## Review outcomes

1. Taken. Keep the existing saved total and compare the hint with the resume preview. Applying the interrupted run’s canary deduction a second time would give the wrong number.
