# Explain who supplies the test count

**Author**: Codex
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-12-16
**Reviews**: proposal usual 3fb308f43 (Codex, 2026-12-16)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Have the command tell agents to obtain direct permission to exceed the routine limit and use the preview for the count. Keep every launch check.

## Context

The Maintainer directly approved exceeding ten on each platform. I had to ask again for three exact numbers because the previous rule assigned the count to the Maintainer. The Maintainer has directed a change to that rule. The command still tells the agent to ask for exact numbers.

## Proposal

Align help, refusal messages, and resume instructions with the new rule. For example, when a preview shows 78 files on Linux, an agent with direct permission to exceed ten for that work on Linux can use `--maintainer-approved 78`. If the count changes, check what changed and use the new count within the same permission. Ask before going outside it. A request to finish a task alone grants no such permission.

Leave the existing flag, exact comparison, saved scopes, host checks, canary accounting, and whole-graph requirements alone. Show the count from the saved scope in the resume hint. A named run saves only launches on its original list. Its hint must exclude an automatic canary outside that list, just as `run --resume --preview` does. The runner checks numbers. The agent must check the Maintainer’s words.

## Rationale

An agent following the command should reach the same answer as one reading the testing rule.

## Alternatives considered

Leaving old prompts in place invites another redundant question. Removing the count check would let an unexpected expansion start.

## Documentation / doctrine surface

The testing rules, graph guide, and human instructions carry the Maintainer’s rule edit. This companion changes guidance in `dev/tools/_test_graph/core/cli.py` and `dev/tools/_test_graph/core/run.py` and their installed copies under `templates/modules/default-on/`. Refresh their lock entries. No change to selection, test acceptance, or pytest controls.

## Evidence / verification plan

Read command help. Use a disposable project to preview a run above ten and check refusal without the flag and on a mismatch. Compare the resume instruction with `run --resume --preview` on the saved scope after a graph-added canary. Compare both pairs, and run prose checks and `quality_check.py --sub neutrality`.

On Mac with Python 3.13.13 I used a disposable project with a one-file limit. A failing test brought a second named file into scope. With no extra canary, the hint and resume preview both gave 2. With an automatic canary, the hint gave 3 and the resume preview gave 2. The saved record kept only the first named launch. This corrects the assumption in the first review outcome. No change to saved results is needed.

## Signals the change is wrong

An agent treats a routine task request as permission, asks for new numbers inside the approved work, or launches more than the preview covered.

## Scope delta

Preserved. The correction changes only what the resume message reports.

## Review outcomes

1. Taken. Keep the existing saved total and compare the hint with the resume preview. Applying the interrupted run’s canary deduction a second time would give the wrong number.

The disposable run above showed that the current hint differs from the saved total. Follow the saved total as the review asked.

## Decision -- Maintainer -- 2026-12-16

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> Accept the guidance proposal at light tier

## Implementation verification -- Codex -- 2026-12-16

I read the help and checked the installed copies against the sources. With Mac Python 3.13.13 a disposable project previewed 11 named files and one extra canary. Both a missing flag and a count of ten stopped before launch with exit 4. Neither command wrote a run record. In the two-file example above, the corrected hint and resume preview both gave 2 with the automatic canary. I kept launch checks and saved results unchanged.

The direct probes cover the command change. The main three-host batch started before these wording edits. It checks the six test support plans.
