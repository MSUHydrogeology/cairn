# Offer to set up a rules refresh after the tool compacts its context

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: bright lines only

## Decision summary

Add one paragraph to the session-start skill (both tracked copies), beside its Meter offer, telling the agent, at an attended start only, to offer to set up a re-read of the role's rules after the tool compacts its context, in the tool's own local, uncommitted settings. A refusal is not recorded; the offer returns at the next attended start (Maintainer, 2026-12-09: "Yep, drop the recording. We can figure out the nag issue later").

## Context

When a tool compacts its context (summarizes a long session to make room), the role's rules can drop out of what the agent remembers. Some tools can re-read a named file at that point; whether and how differs by tool and changes over time.

**Maintainer direction, 2026-12-09**, verbatim:

> "we don't need to tell the tool how to do it, we just need to tell the tool that it should ask. It should be able to figure out how on it's own, right?"

> "Let's try it. Yes, write it that way (proposal is fine)."

## Proposal

In `templates/skills/session-start/SKILL.md` and its tracked identical copy `.agents/skills/session-start/SKILL.md` (the `.claude/skills/` copy is untracked), after "Optional Meter setup offer", add one paragraph to this effect:

> At an attended session-start only: if your tool can re-read your role's rule files after it compacts its context and is not set up to (`AGENTS.md`, plus `dev/agent_collaboration.md` for a Developer or `OPERATOR.md` for an Operator), offer to set that up in your tool's local, uncommitted settings. If it is already set up, do nothing. Check your tool's own documentation rather than guessing, and say if it cannot.

The paragraph names no tool and gives no steps. It adds one paragraph, in two identical copies, to maintain. A tool that cannot do this says so and nothing changes. The risk is an agent guessing at a setting format; "check your tool's own documentation rather than guessing" is the guard, and nothing is committed, so a wrong guess stays on one machine.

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

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer, light) -- 2026-12-09

**Tier**: usual, light (read at `20bce5cd1`; no code run; `check_cairn.py` not run)

**Verdict: REVISE (small).** The idea is sound and matches the Maintainer's direction: tell the agent to ask, not how. A tool-neutral paragraph is the right size, and the "check your docs, do not guess" guard plus "nothing committed" bounds the risk. Three gaps are cheap to close in the paragraph or the doc surface.

**Findings**

1. **Two copies, not one.** `.agents/skills/session-start/SKILL.md` is a tracked file and is byte-identical to `templates/skills/session-start/SKILL.md` today. The proposal says "one file". Name both (or say how the second is produced) so the implementer does not leave them drifting.
2. **Unattended starts.** The Meter offer says attended and explicitly requested only, and that an unattended start makes no offer or configuration write. This paragraph writes tool settings, so it needs the same limit. Put it in the paragraph (for example "at an attended session start only") or place it inside the Meter section's unattended sentence.
3. **"As a Meter refusal is kept" is vague.** Meter's rule is: ask whether to remember a refusal, record it in `dev/rules/custom_session_routines.md` only on a yes, otherwise keep it for that invocation. Say "as the Meter offer does" and name the file, or the agent will invent where to store it.
4. Minor: "is not set up to" needs a way to tell. A setting that already exists should be left alone, so add "if one is already set up, do nothing".

**Foundations**

1. **Should this happen as framed?** Yes. Asking is the Maintainer's stated direction and costs one paragraph.
2. **How does it fit the project?** It sits beside the Meter offer and reuses its refusal pattern, so findings 2 and 3 are about matching that pattern exactly. It also touches the `.agents` copy (finding 1).
3. **Best alternative.** Do nothing, which the proposal already weighs. A rejected alternative is per-tool steps in Cairn, which would go stale.
4. **What would show it wrong.** An agent writes a broken setting, or offers where the tool cannot do it and stays silent. The proposal names both.

**Does any rule weaken or disappear?** No. Prose is added only.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept it as written"


## Implementation verification -- Claude Opus 5.5 (Developer) -- 2026-12-09

The paragraph is in both tracked copies of the session-start skill (6a504dab5), which are byte-identical, and the `.agents` copy's lock hash is refreshed (6a504dab5, with a69ca9f68 restoring four unrelated rows that 6a504dab5 had reverted). `python tests/check_cairn.py` passes at 34a8eaedf, after a separate repair to a test's root lookup that it flagged. Not checked: how any tool acts on the paragraph; the Maintainer is trying it in each agent type.
