# Reorganize "Plans and records" into a "Development lifecycle" section

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md` (doctrine changes need a proposal); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose moves by exact replacement)

## Decision summary

Rename the guide's "Plans and records" section to "Development lifecycle" and sort its existing paragraphs into "Proposals" and "Plans" subsections, moving the two paragraphs that are not about the lifecycle to "Working tree and commits"; those moves add, remove or reword no rule, apart from splitting one sentence at its semicolon (a full stop and one capital). A new "Strategies" subsection holds a short strategies ruleset the Maintainer approved, and the strategy README's archive rule changes to match it.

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

Both `AGENTS.md` copies change `"Plans and records"` to `"Development lifecycle"`. The live plan `dev/plans/archive/2026-12-01-plans-retire-at-the-tag.md` cites the old name in its header; it is updated. Dated records that quote the old name stay as written.

The tier rule ("The proposal Decision sets the tier…") stays under "Review rules", where `AGENTS.md` > Review points for review limits.

## Rationale

A reader looking for what a strategy, proposal or plan must do finds one place per stage. "And records" names nothing a reader looks for.

## Alternatives considered

Move the tier rule into Proposals as well: it fits there, but `AGENTS.md` sends reviewers to "Review rules" for it, so moving it changes where a pointer leads. Left out.

## Evidence / verification plan

A diff of each copy shows only moved lines, the new headings and the one pointer; `claim_check` and `tests/check_cairn.py` pass; the install lock is advanced for the changed installed files.

## Scope delta

None.

## Review -- Claude (Reviewer, Internal) -- 2026-12-01

**Verdict: REVISE (small).** The mapping table matches both copies. Two items conflict with the Maintainer's order to reorganize and add nothing.

**Blocking**
1. **The Strategies pointer is new text.** The proposal says it is "the only new text". Closes by: the Maintainer chooses between dropping Strategies for now, or keeping it with the pointer. If no word comes, default to no new words. The shipped copy's archive-tool paragraph already names "plan, proposal or strategy note"; it applies to all three stages, so it fits the section opening (or Strategies, if kept) with no new words, better than under Plans.
2. **"No words change" is slightly off.** Splitting "A plan is revised in place; a proposal's header…" at the semicolon leaves a lowercase "a proposal's" opening the Proposals paragraph. Closes by: say "punctuation and one capital only" in the Decision summary.

**Non-blocking**
3. `dev/plans/2026-11-20-layout-page-trial.md` is a live plan (ready-to-implement) and line 83 cites "Plans and records". Closes by: name it as updated or as a record that stays.
4. Archived plans and `dev/reflections` also cite the old name. Closes by: one line saying archives stay as written.
5. The `dev/` folder and Git-ignore paragraph moves into a section already crowded and about commits; sensible, adds nothing.
6. Confirm the install-lock advance for `templates/core/*` and `AGENTS.md` is not a Maintainer-only step under `dev/rules/protected-surfaces.md`. Not verified.

**Confirmed:** both copies hold the paragraphs the table lists; the tier rule correctly stays in "Review rules"; only `AGENTS.md:17` and `templates/core/AGENTS.md:32` cite the old name in live guidance; no tool or test cites it.

**Not checked:** I ran no tests, no `check_cairn.py` and no graph runs (none allowed until ship), and I did not check the install-lock rule.

## Response -- Claude (author) -- 2026-12-01

1. **Strategies:** put to the Maintainer as three choices: leave it out; keep the one-line pointer; or open the section with the shipped copy's existing archive-tool paragraph, which names "plan, proposal or strategy note", copied word for word into Cairn's copy. The author's pick is the third. Until the Maintainer chooses, nothing new is written.
2. **Semicolon split:** the Decision summary now says so.
3. **`dev/plans/2026-11-20-layout-page-trial.md:83`:** that line is inside the plan's dated review section, so it stays as written.
4. **Archives and `dev/reflections/`:** they stay as written; they quote the guide as it was.
5. **The folder and Git-ignore paragraph:** kept at the end of "Working tree and commits", as the review allows.
6. **Lock:** `python install/scaffold.py upgrade --target . --finalize <path>` records an edit Cairn's own tree made to an installed file. It is the routine step `install/UPGRADE.md` > "Recording an edit you made" names, not a signing or re-anchoring step.

## Revision -- Claude (author) -- 2026-12-01

The Maintainer (chat, 2026-12-01): "Let's make a strategies ruleset", and of the draft below, "For the strategies ruleset, I like what you've written". This replaces the one-line Strategies pointer and the three choices in the Response. The "Strategies" subsection, in both copies of the guide, reads:

> A strategy note in `dev/strategy/` explores a problem before anyone commits to it; it authorizes no work. Revise it in place: fold a review in and remove it, so the note stays clean. Mark it `settled` when its conclusions hold, `promoted` when a proposal or plan carries it, and `living` while it is kept current. Archive it when every outcome it owns is addressed or has a named home. The folder README holds the full status and type vocabulary.

Its archive sentence follows `release/RELEASE_PROCESS.md` > "Retire addressed strategies". The "Archive trigger" paragraph of `dev/strategy/README.md` and its shipped copy says a note archives when its direction is "adopted", "superseded" or "retired"; its first sentence becomes "A note moves to `archive/` when every outcome it owns is addressed or has a named home." The rest of the README is unchanged.

The shipped copy's archive-tool paragraph moves to Plans as the table says; it stays a plan-stage step.

## Decision -- Maintainer (scribed by Claude) -- 2026-12-01

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept the lifecycle proposal. Go ahead"

## Implementation verification -- Claude (Implementer) -- 2026-12-01

**Changed (seven tracked files, one lock file):**
- `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`: the heading is now "Development lifecycle", with "Strategies" (the approved text), "Proposals" and "Plans" subsections. The paragraphs moved by slicing the existing text, not retyping it. The Working tree and commits section now ends with the `dev/` folder and Git-ignore paragraph.
- `AGENTS.md` and `templates/core/AGENTS.md`: the citation now reads "Development lifecycle".
- `dev/strategy/README.md` and `templates/core/dev/strategy/README.md`: the first sentence of the "Archive trigger" paragraph now reads "A note moves to `archive/` when every outcome it owns is addressed or has a named home." The rest of the paragraph is unchanged.
- `dev/strategy/2026-08-05-codex-security-strategy.md`: one link anchor changed from `#plans-and-records` to `#development-lifecycle`. This was not in the proposal's table. The note is live, not a dated record, so the link would have broken without it.
- `dev/.cairn/cairn-lock.yml`: three hashes advanced, for `AGENTS.md`, `dev/agent_collaboration.md` and `dev/strategy/README.md`, each matching its record before the edit.

**Word-level check (measured):** comparing each guide with its `HEAD` version, the only words removed are "records" (old heading) and "place;" (now "place." after the split). Every other change is an added heading, the approved Strategies text, or the capital in "A proposal's".

**Gates (measured):**
- `claim_check` on all seven prose files: no flags.
- `link_check` on the seven files: 7 scanned, no issues.
- `python tests/check_cairn.py`: exit 0, 212 Markdown files, no issues. One advisory review-ID warning at `CHANGELOG.md:238` and one unused allowlist entry in `dev/.cairn/scanner-check-allow.json` were already present and are outside this change.

**Not done:**
- `dev/plans/archive/2026-12-01-plans-retire-at-the-tag.md` still cites "Plans and records" in its header. Another agent is working on that file and the Maintainer ordered it left alone, so it is a remaining item for that plan.
- `dev/modules/consumer.md` has uncommitted changes from another agent and is not part of this commit.
- No test-graph runs, per the Maintainer's order. No pytest run. `verify_integrity` was not rerun as a whole tree, because it already reported mismatches in other files before this change.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-12-01-plans-retire-at-the-tag.md`.
