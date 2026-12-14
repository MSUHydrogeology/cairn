# Fold each review into the revision that answers it

**Author**: Claude (coordinator, claude-e4f56026)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Proposals, plans and strategy notes follow one rule: a review is committed into the file, and the revision that answers it rewrites the file fresh, removes the review, and keeps three things: a header line with the review's commit ID, one outcome line per finding, and the Maintainer's Decision quoted word for word.

## Context

The Maintainer asked why plans 1 and 2 of the plugin boundary were not kept as the rules describe, and then proposed this: "the review is in the committed version, but then the revision rewrites it to be fresh? The commit ID of the review is noted in a header or something?" They accepted the write-up with "I think it is a really good idea."

Today there are three editing rules for three document types:

- **Strategy notes** fold a review in and remove it ("fold a review in and remove it, so the note stays clean", `dev/agent_collaboration.md` "Strategies").
- **Proposals** rewrite only the header and Decision summary; "everything else in it is appended" (same file, "Proposals").
- **Plans** are "revised in place", but reviews, responses and decisions are appended and never edited (`docs/methodology/plans.md` "Mutability rule").

`dev/strategy/README.md` already warns about the overlap: the same words mean "folded-and-removed" in one document and "appended-and-retained" in another.

What happened on 2026-12-13:

- I appended a "Graph run deferred" section to plan 1 instead of editing its "Shown working" section. I had spent the session appending to the proposal, and I carried that habit over.
- Plan 1 still says `ready-to-implement` after its code was committed, reviewed and answered.

Measured at `ad590ae7b` over the archives opened in November and December 2026:

| | Files | Words | Share in dated sections |
|---|---|---|---|
| Proposals | 331 | 770,421 | 49% |
| Plans | 104 | 555,141 | 68% (median per plan 65%) |

"Dated sections" means everything from the first `## <name> -- <author> -- <date>` heading on: reviews, responses, Decisions, closeouts and token tables. I did not separate those kinds.

A later reader, a reviewer or the next implementer reads all of it to find the current plan. `docs/methodology/lifecycle.md` records one harm already: append-only deliberation "keeps superseded designs beside the chosen one", and "a reader once mistook an abandoned design for the accepted one".

## Proposal

One rule for all three document types:

1. **The reviewer appends its review and commits it**, as today. That commit is the review's attribution and permanent record.
2. **The author's revision rewrites the document to be current.** It removes the review section, edits each fix into the text where it belongs, and in the same commit adds:
   - the review's commit ID to a header line, `**Reviews**: plan <id>, code <id>`;
   - one line per finding under `## Review outcomes`, such as "2. Taken." or "1. Declined: the proposal assigns this step to plan 2." These lines are added, never edited, so a disagreement stays on record in the file.
3. **Decisions stay in the file, quoted word for word.** A later Decision, such as on an amendment, adds a dated quote beside the earlier ones. A Decision is the authority for the work, and a reader should not need git to find it.
4. **There is no separate Response section.** The revised text is the response, and the outcome lines are its record.
5. **A strategy note gains only the header line.** It authorizes no work, so it needs no outcome lines.

What stays the same:

- No agent writes or commits a review attributed to another agent. Removing a committed review with its commit ID recorded is not authoring one. The rule says so explicitly.
- Status lines, the Maintainer-wait line, `Proposed paths:` lines, archive token tables and the light-tier "Implementation verification" section.
- Archives are not rewritten.

What it touches:

- **Doctrine:** `docs/methodology/lifecycle.md`, `lifecycle-contract.md`, `dual-review.md`, `proposals.md` and `plans.md`. Each says reviews "append and are never edited". `lifecycle.md` opens with "the deliberation is append-only", which needs rewording.
- **Rules:** `dev/agent_collaboration.md` "Strategies", "Proposals", "Plans" and "Review and revise". `AGENTS.md` line 21 ("a reviewer its review appended to the artifact"). Each has a shipped copy under `templates/core/`.
- **Templates:** the proposal, plan and strategy templates and the two `_example.md` files. The examples are rewritten to the new form, so they show it.
- **The board:** `dev/tools/board.py` and its shipped copy `templates/skills/_lib/board.py` count review sections for `--next`. They must read the `**Reviews**:` line as well as a review section that is still in the file, because between the reviewer's commit and the author's revision the review is still there. Reading both is the rule itself, not a compatibility layer. `tests/test_board.py` changes with them.
- **Active documents:** every active proposal, plan and strategy note is converted in the implementation, so no document is left in the old form. Another writer's active document is converted only with that writer's claim released or their agreement.
- **The changelog:** adopters' documents change form.

Costs:

- **Reading a review needs git.** Someone with an export, a ZIP or a shallow clone sees the outcome of each finding but not the reviewer's reasoning. Cairn's history is not rewritten, so the commit IDs stay valid.
- **The Maintainer's Decision view changes.** Today the review and Response sit side by side in the proposal. Under this rule the Maintainer reads the revised proposal and the outcome lines, and reads the review with `git show <id>` when they want it.
- **The goalposts argument moves to git.** `lifecycle.md` argues that a verification plan in "an append-only commit that predates the work" cannot be quietly moved. Operative text is already revised in place, so that protection already rests on git history. This proposal states that plainly instead of claiming the file is append-only.

## Rationale

One editing rule removes the slip I made on 2026-12-13, where the habit of one document type was carried into another. Documents stay current and shorter: the measurement above suggests a plan would lose about two-thirds of its words. Each finding's fix would live once, in the text, instead of twice, in a Response and in the text. Every review stays permanent and attributed, because each is its own commit.

## Alternatives considered

- **Do nothing.** Keeps three rules, and plans keep growing past their operative text.
- **Keep reviews but collapse them under a heading.** Markdown has no collapse that every reader renders, and the words remain for every agent that reads the file.
- **Move reviews to a side file next to each document.** This keeps them readable without git, but it doubles the files and adds a link to maintain. The plans rule already says "no sidecar is created."
- **Apply this to plans only.** This leaves two rules, and proposals are where the Maintainer reads reviews before deciding, so the Decision view matters most there.

## Documentation / doctrine surface

This changes governing doctrine in `docs/methodology/`, which is protected (`AGENTS.md` and the proposal template's protected-contract list). It also changes the rules in `dev/`, the shipped templates, and the descriptive pages that quote the old wording. The plan lists each file. I propose standard rather than heavy because the change adds no place where outside input meets the system, and `board.py --next` stays advisory. If the Decision reads the doctrine change as altering what a high-risk surface does, it can set heavy.

## Evidence / verification plan

- Measured: the table above, from a word count of each archived file before and after its first dated heading, at `ad590ae7b`.
- Shown working:
  - `tests/test_board.py` gains cases for a document that has a `**Reviews**:` line and no review section, and for one that still has its review section;
  - `python tests/check_cairn.py` passes on the changed prose;
  - the rewritten `_example.md` files read as the new form;
  - one active plan is converted and `board.py --next` reads it the same way as before.

## Signals the change is wrong

- A reviewer or the Maintainer repeatedly needs `git show` to understand a document.
- Outcome lines start carrying reasoning and grow into Responses again.
- A review is lost because its commit was not recorded before the revision removed it.

## Review -- Claude (Reviewer) -- 2026-12-13

**Tier**: usual

The proposal wants one editing rule for three document types, so a reader finds the current text without wading through spent deliberation. The aim is sound and the measurement is right (I counted 331 archived proposals and 104 plans). The rule as written has three gaps that would break the board or lose attribution.

**Foundations**:

1. **Should this happen as framed?** Yes. The `**Reviews**:` line plus a retained Decision is a workable record, and strategy notes already work this way (`dev/agent_collaboration.md` "Strategies").
2. **How does it fit the project?** It reverses the append-only contract in `lifecycle-contract.md` lines 99-100 and 115, which the proposal lists. It also reverses the rule that an author's revision appends a `## Response` (line 100). The proposal names this.
3. **Best alternative.** Doing nothing, or applying it to plans only. Both are answered in the proposal.
4. **What would show it wrong.** See the signals section, plus finding 2.

**Findings**

1. **The header line cannot say which review is which.** `dev/tools/board.py` counts ordinary and Security reviews separately and per stage (`_next_review_state`, lines 196-215; a second ordinary review at one stage stops with "duplicate review authority"). `**Reviews**: plan <id>, code <id>` does not mark a Security Review, and a proposal's own review has no slot. The board would read the line as ordinary reviews and misjudge a heavy artifact. Closed by: define the line's grammar (stage, tier and ID for every review, the proposal review included) in the rule, and have `board.py` and its shipped copy parse that grammar and test one heavy case.
2. **Attribution leaves the file.** Today the reviewer's name sits in the section heading, and `lifecycle-contract.md` line 99 requires that it differ from the author's. After this change the file holds only an ID, and the git author name is shared across sessions (memory note "Codex is primary this cycle"), so the commit cannot prove who reviewed. The proposal's claim that "every review stays permanent and attributed" holds for the text, not for who wrote it. Closed by: each `**Reviews**:` entry carries the reviewer's name and date beside the ID, and the rule keeps the reviewer-differs-from-author condition on that name.
3. **Nothing checks the recorded ID.** `board.py` would accept any string, so an author could satisfy `_proposal_reviewed` (line 218) without a review. A rebase or squash of the dev branch would also orphan every ID, and the Maintainer executes merges. Closed by: `check_cairn.py` (or the board) confirms each ID resolves and that its commit touched that file, and the plan states that the merge path keeps these commits reachable.
4. **The Decision rule is in tension with the "Decision-only commit" requirement** (`lifecycle-contract.md` line 101). A revision that rewrites the file and quotes an earlier Decision, as in rule 3, is not Decision-only, yet a Decision on an amendment is. Closed by: say that the quoting is by the author's revision commit and the Decision commit itself still touches only its own section.

**What I did not check**: the tests, the active documents listed for conversion, or whether any adopter tool parses `## Response`.
