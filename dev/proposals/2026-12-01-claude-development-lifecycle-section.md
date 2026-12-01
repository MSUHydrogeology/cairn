# Reorganize "Plans and records" into a "Development lifecycle" section

**Author**: Claude (Developer)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (doctrine changes need a proposal); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose moves by exact replacement)

## Decision summary

Rename the guide's "Plans and records" section to "Development lifecycle" and sort its existing paragraphs into "Strategies", "Proposals" and "Plans" subsections, moving the two paragraphs that are not about the lifecycle to "Working tree and commits". No rule is added, removed or reworded.

## Context

The Maintainer (chat, 2026-12-01): "Why do we have a section 'Plans and records'? Why the 'and records' part? I feel like we should have 'Strategies', 'Proposals', and 'Plans' sections", "As part of the development lifecycle", and "Make sure we're not adding things, just sensibly reorganizing."

Today the section mixes plan rules, one proposal rule, the step declaration, when to update the board and changelog, release operations, a rule about new `dev/` folders and one about Git ignore. Both `AGENTS.md` copies send developers to it by name.

## Proposal

In `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`, each copy keeping its own paragraphs (the shipped copy has an archive-tool paragraph Cairn's does not):

| Existing text | Goes to |
|---|---|
| "Commit each lifecycle transition on its own, and commit a file meant to ship in the turn you write it." | section opening |
| "When work finishes, update the roadmap and changelog records…" | section opening |
| "…a proposal's header and Decision summary are rewritten to stay current and everything else in it is appended." | Proposals |
| "A non-trivial accepted standard or heavy proposal gets a plan. A light proposal gets none… Split a large proposal… A plan is revised in place" | Plans |
| The step declaration (`intent.py stage`) | Plans |
| The archive-tool paragraph (shipped copy only) | Plans |
| "Approved scientific observation remains implementation across days…" | Plans |
| "A routine human-run trust or release operation is not a completion prerequisite…" | Plans |
| "Before adding a folder under `dev/`… Git ignore is not secrecy…" | end of "Working tree and commits" |

The one sentence that today joins the proposal rule to the plan rule is split at its semicolon into the two subsections; no words change.

**Strategies** has no rule in the guide; its rules live in `dev/strategy/README.md`. This subsection would hold only a pointer: "Strategy notes, their statuses and when they archive: `dev/strategy/README.md`." That pointer is the only new text. If the Maintainer prefers no new words at all, drop the Strategies subsection and keep two.

Both `AGENTS.md` copies change `"Plans and records"` to `"Development lifecycle"`. The live plan `dev/plans/2026-12-01-plans-retire-at-the-tag.md` cites the old name in its header; it is updated. Dated records that quote the old name stay as written.

The tier rule ("The proposal Decision sets the tier…") stays under "Review rules", where `AGENTS.md` > Review points for review limits.

## Rationale

A reader looking for what a strategy, proposal or plan must do finds one place per stage. "And records" names nothing a reader looks for.

## Alternatives considered

Move the tier rule into Proposals as well: it fits there, but `AGENTS.md` sends reviewers to "Review rules" for it, so moving it changes where a pointer leads. Left out.

## Evidence / verification plan

A diff of each copy shows only moved lines, the new headings and the one pointer; `claim_check` and `tests/check_cairn.py` pass; the install lock is advanced for the changed installed files.

## Scope delta

None.
