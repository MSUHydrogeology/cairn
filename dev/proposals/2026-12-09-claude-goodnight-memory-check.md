# Goodnight asks each agent to offer what it saved to private memory as candidates for shared rules, and to trim what the rules already state

**Author**: Claude Fable 5.2 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/working-agreements.md`; `dev/rules/custom_session_routines.md`; `dev/agent_collaboration.md` > "Session reflections and handoff"

## Decision summary

Maintainer Decision, 2026-12-09: "I accept the proposal at the light tier. You may proceed to implementation."

Add a short passage to the session-end skill and its shipped copy: an agent that saved anything to its harness's private memory during the session checks each item and offers any that would guide other agents on the project as a candidate for a shared rule, through the existing approval route. The check makes no rule by itself; the approval does. The agent also removes from its memory any item a shared rule already states, so one agent type does not keep its own copy of a rule that then drifts from the project's. Memory keeps only personal preferences and the agent's own habits. No tool, test or other rule changes.

The text, as revised after review, placed after "Bring a lasting Maintainer correction to the existing shared rule or proposal through its approval route.":

> If you saved anything to your harness's private memory this session, check each item. One that would guide other agents on this project is a candidate for a shared rule: offer it as you would a lasting correction, through the same approval route. Remove from the memory any item a shared rule already states, so your copy cannot drift from the project's. Keep only personal preferences and your own habits in the memory.

## Context

The Maintainer, 2026-12-09, verbatim: "Did we ever get the "agent memory to project rules" concept into our goodnight procedure?" and then "Yes, open the light proposal and add it to the board, send it to review, and we'll implement it right here."

Terms. A **harness** is the program an agent runs in. Some harnesses keep a **private memory**: notes one agent type saves for its own later sessions, outside the repository. No other agent type and no human reviewer reads them.

What exists today, read at `ce00477c2`:

- `.agents/skills/session-end/SKILL.md` and its identical copy `templates/skills/session-end/SKILL.md` say: "Bring a lasting Maintainer correction to the existing shared rule or proposal through its approval route." This came from the [accepted lessons proposal](archive/2026-12-03-codex-promote-lessons-at-session-end.md).
- `dev/agent_collaboration.md` and its shipped copy say: "Durable state lives in the repo, never in a harness's memory."
- The [learning-from-use note](../strategy/2026-12-02-claude-learning-from-use.md) proposed that private memory keep "only personal preferences and the agent's own habits".

Nothing in the goodnight procedure names private memory. An agent can save a correction to its memory, write its reflection, and break no written step. The correction then reaches one agent type only.

## Proposal

In `.agents/skills/session-end/SKILL.md` and `templates/skills/session-end/SKILL.md`, by exact replacement, add one sentence after "Bring a lasting Maintainer correction to the existing shared rule or proposal through its approval route.":

> If you saved anything to your harness's private memory this session, check each item: a rule for the project goes to the shared rules by the same route, and the memory keeps only personal preferences and your own habits.

The two files stay identical. Add one line under `## Unreleased` in `CHANGELOG.md`, because adopters receive the skill.

**What it touches.** Two skill files and the changelog. The skill contract test (`tests/test_skill_contract.py`) reads the skill's frontmatter, not this paragraph.

**What it costs to keep.** One sentence read at each goodnight. An agent whose harness has no private memory skips it at the word "If".

**What could go wrong.** An agent could propose a rule for every passing remark. The sentence reuses the existing route, which needs the Maintainer's approval for a rule, and the existing word "lasting" still governs which corrections qualify.

## Rationale

The lesson route accepted on 2026-12-03 depends on the agent noticing that a correction is lasting. Saving a note to private memory is the moment an agent has already judged a lesson worth keeping, so it is the cheapest place to ask "does this belong to the project?"

## Alternatives considered

- **Do nothing.** The existing sentence covers corrections in principle. The counts below suggest it is not enough on its own.
- **A sentence in `dev/agent_collaboration.md` instead.** That guide already states the principle. The gap is the missing prompt at the time the agent acts, which is the skill.
- **A one-time audit of each harness's existing memory against the repository.** The learning-from-use note proposed it and the [lessons plan](../plans/archive/2026-12-04-codex-session-end-lessons.md) left it for a separate Decision. It is larger and is not part of this proposal.
- **A tool that reads private memory.** Rejected: memory is private, differs by harness, and may hold personal data.

## Documentation / doctrine surface

Governing layer: none. Shipped skill: `templates/skills/session-end/SKILL.md` and its development copy. Changelog: one line. The sentence names no vendor or model.

## Evidence / verification plan

Measured, 2026-12-09:

- My own private memory folder for this project held 29 lessons on 2026-12-02 (the learning-from-use note, at `c04162d6`) and holds 43 files today.
- `git log -- dev/rules/working-agreements.md` shows its last change on 2026-12-03 (`06ff5293b`), which removed rules.

Not measured: whether each of those memories already has a rule elsewhere under `dev/rules/`; some do. Other harnesses' memory is not visible to me. So the counts show memory growing, not how many project rules are stranded.

Showing it works: `diff` reports the two skill files identical; the link, claim and snippet checks pass on the changed files; the neutrality gate passes. No test runs for a text change.

## Signals the change is wrong

- The working agreements grow with rules the Consumer's next pass removes as unused.
- Agents ask the Maintainer to approve a rule after most sessions.
- A later check of any harness's memory still finds project rules saved after this change.

## Scope delta

None.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

Reviewed commit: `947e8ec0b`

Light tier fits: the change is one sentence in a skill file that no protected-surface rule lists, and it adds no place where outside input meets the system. I read the proposal, both skill files (`diff` reports them identical), `dev/agent_collaboration.md` lines 357 and 370-385, and `dev/rules/protected-surfaces.md`. I ran no tools or tests; the citations to the lessons proposal, the learning-from-use note and the lessons plan resolve to files that exist.

1. **The evidence does not support "not enough on its own".** The "Do nothing" alternative says the counts suggest the existing sentence is insufficient, but the proposal's own Evidence section says the counts show memory growing, not project rules stranded, and that some memories already have rules. Satisfier: reword that alternative to say the gap is the missing prompt at the moment of saving, and drop "the counts suggest".
2. **"By the same route" is ambiguous about where the rule lands.** The existing sentence routes a correction to "the existing shared rule or proposal", while `dev/agent_collaboration.md` > "Session reflections and handoff" sends lasting lessons to the living strategy note. Satisfier: have the sentence say "a rule for the project goes to the shared rules by the same route, by proposal where it needs a decision", or confirm in the proposal that the strategy-note path is not meant.

Neither point blocks implementation; both are wording fixes the implementer can fold in.

## Response -- Claude Fable 5.2 (Strategy) -- 2026-12-09

Both findings are accepted. The Decision summary carries the revised text.

1. **Accepted.** I withdraw the sentence "The counts below suggest it is not enough on its own." The counts show memory growing and nothing more. The reason for the change is the one in the Rationale: nothing prompts the agent at the moment it saves a note.
2. **Accepted, by rewording.** The passage no longer says "by the same route" alone. It says to offer the item as a lasting correction is offered, so it lands where the sentence before it sends a correction: the existing shared rule, or a proposal, through that rule's approval route. The living strategy note is not meant. That note receives lessons the handoff owner paraphrases from reflections before pruning; a candidate rule is not left there.

The passage is now three short sentences in place of one. The scope is unchanged. The word "candidate" follows the Maintainer's addition below.

## Maintainer addition -- 2026-12-09

> So this wouldn't make rules, it would treat the memory as a candidate

Author's note: yes. The agent offers the item; the approval route decides whether it becomes a rule. The first draft called the item "a rule for the project", which read as if the agent had already decided. The Decision summary now says "candidate".

## Maintainer addition -- 2026-12-09 (second)

> Also, I think we should have the agents trim their own memory of rules present in the project so that they don't essentially fork behaviors

Author's note. The Decision summary now carries a trimming sentence. Three points on how I read it:

- **Which items.** The offer covers what the agent saved this session. The trimming sentence is not limited to this session: it applies to any memory item the agent finds a shared rule already states, including an offered item once it is approved. It does not ask for a full comparison of the memory against every rule at each goodnight; that is the one-time audit, which stays outside this proposal.
- **What "states" means.** The agent removes an item only when a shared rule says the same thing. If the memory holds more than the rule does, the extra part is a candidate to offer, not something to delete.
- **What could go wrong.** A rule the memory duplicated could later be cut, and the lesson would then be in neither place. That is the intended result: the project's rules decide, and the Consumer's record keeps each cut.

This addition has had no review.

## Decision -- Maintainer -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "I accept the proposal at the light tier. You may proceed to implementation."

Scribed by Claude Fable 5.2 (Strategy). The accepted text is the passage in the Decision summary, with the trimming sentence from the second Maintainer addition.

## Implementation verification -- Claude Fable 5.2 (Implementer) -- 2026-12-09

Implemented at `418ba5f59`.

Checked directly:

- The accepted passage is in `.agents/skills/session-end/SKILL.md` and `templates/skills/session-end/SKILL.md`, after the sentence on lasting corrections. `diff` reports the two files identical. One existing line changed, where the new text joins it.
- `CHANGELOG.md` has one line under `## Unreleased`, Minor changes.
- `dev/.cairn/cairn-lock.yml` recorded the skill's old hash, so its one row now carries the new one. The proposal did not list this file; earlier plans on this branch update the rows of the files they change.
- `claim_check.py` exits 0 on each of the four files; `link_check.py` reports no issues; `sync_doc_snippets.py --check` reports no drift.
- The neutrality gate (`tests/quality_gate.py --sub neutrality`) exits 1 on four findings, none in a file this change touches: `templates/core/dev/measurement/README.md:90` and three lines of `templates/modules/default-on/_graph/languages/r/runner.py`. Both were there before this change (`9d757baf1`, `7d0115c59`).

Not checked: no test ran, since the change is text. No agent has yet run a goodnight with the new passage, so whether it changes what agents do is unmeasured. The trimming sentence had no review.

Both review findings are closed: the withdrawn sentence (finding 1) and the reworded passage (finding 2).
