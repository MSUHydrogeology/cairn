# Offer to set up a rules refresh after the tool compacts its context

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only

## Decision summary

Add one paragraph to the session-start skill, beside its Meter offer, telling the agent to offer to set up a re-read of the role's rules after the tool compacts its context, in the tool's own local, uncommitted settings, and to remember a refusal as a Meter refusal is kept.

## Context

When a tool compacts its context (summarizes a long session to make room), the role's rules can drop out of what the agent remembers. Some tools can re-read a named file at that point; whether and how differs by tool and changes over time.

**Maintainer direction, 2026-12-09**, verbatim:

> "we don't need to tell the tool how to do it, we just need to tell the tool that it should ask. It should be able to figure out how on it's own, right?"

> "Let's try it. Yes, write it that way (proposal is fine)."

## Proposal

In `templates/skills/session-start/SKILL.md`, after "Optional Meter setup offer", add one paragraph to this effect:

> If your tool can re-read the role's rules after it compacts its context and is not set up to, offer to set that up in your tool's local, uncommitted settings. Check your tool's own documentation rather than guessing, and say if it cannot. If the person declines, remember a refusal as a Meter refusal is kept.

The paragraph names no tool and gives no steps. It touches one file and adds one paragraph to maintain. A tool that cannot do this says so and nothing changes. The risk is an agent guessing at a setting format; "check your tool's own documentation rather than guessing" is the guard, and nothing is committed, so a wrong guess stays on one machine.

## Rationale

The agent knows its own tool better than a Cairn paragraph could. Per-tool steps would go stale as tools change and would break vendor neutrality.

## Alternatives considered

Doing nothing leaves the rules to fade after compaction. Per-tool setup instructions in Cairn were rejected by the Maintainer, as above.

## Documentation / doctrine surface

Only the session-start skill template, as an operational prose paragraph (governing layer). No `docs/methodology/` change.

## Evidence / verification plan

Nothing measured. Prose-only change, so no test is added; the check is that `python tests/check_cairn.py` still passes after the paragraph lands.

## Signals the change is wrong

Agents write settings that break their tool, or offer when the tool has no such feature and do not say so.

## Scope delta

None; nothing was dropped.
