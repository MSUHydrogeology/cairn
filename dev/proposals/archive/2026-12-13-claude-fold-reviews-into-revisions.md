# Fold each review into the revision that answers it

**Author**: Claude (coordinator, claude-e4f56026)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-13
**Reviews**: proposal usual 86316c22e (Claude Reviewer, 2026-12-13)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Accepted at standard tier. Proposals, plans and strategy notes follow one rule: a review is committed into the file, and the revision that answers it rewrites the file fresh, removes the review, and keeps three things: a header entry naming the review's stage, tier, commit, reviewer and date; one outcome line per finding; and the Maintainer's Decisions quoted word for word. This proposal is already written that way.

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
   - an entry on the header line `**Reviews**:`, in the form `<stage> <tier> <commit> (<reviewer>, <date>)`, with entries separated by semicolons. Stage is `proposal`, `plan` or `code`; tier is `usual` or `security`. For example: `**Reviews**: plan usual 9903fc387 (Claude Reviewer, 2026-12-13); plan security 1a2b3c4d5 (Codex Reviewer, 2026-12-14)`. The reviewer's name is the record of who reviewed, because the git author name is shared across sessions, and the rule that the reviewer is not the author applies to that name;
   - one line per finding under `## Review outcomes`, such as "2. Taken." or "1. Declined: the proposal assigns this step to plan 2." These lines are added, never edited, so a disagreement stays on record in the file.
3. **Decisions stay in the file, quoted word for word.** Each Decision is still its own Decision-only commit that appends a `## Decision` section, as `lifecycle-contract.md` requires. A later Decision, such as on an amendment, appends another. A revision never edits or removes a Decision section. A Decision is the authority for the work, and a reader should not need git to find it.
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
- **The board:** `dev/tools/board.py` and its shipped copy `templates/skills/_lib/board.py` count review sections for `--next`. They must read the `**Reviews**:` line as well as a review section that is still in the file, because between the reviewer's commit and the author's revision the review is still there. Reading both is the rule itself, not a compatibility layer. They parse the entry grammar above and count usual and security reviews per stage as they do today. An entry whose commit does not exist, or did not change that file, counts as no review. `tests/test_board.py` changes with them and gains one heavy case with a security entry.
- **Active documents:** every active proposal, plan and strategy note is converted in the implementation, so no document is left in the old form. Another writer's active document is converted only with that writer's claim released or their agreement.
- **The changelog:** adopters' documents change form.

Costs:

- **Reading a review needs git.** Someone with an export, a ZIP or a shallow clone sees the outcome of each finding but not the reviewer's reasoning. Cairn's history is not rewritten: shared checkouts take no amend, rebase or reset, and the Maintainer's merges keep the branch's commits. The commit IDs therefore stay valid. A squash merge would break this and is ruled out for these files.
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

## Review outcomes

Review `86316c22e` (Claude Reviewer, 2026-12-13):

1. Taken: the header entry grammar names stage and tier; the board parses it; one heavy test case.
2. Taken: each entry names the reviewer and date; the reviewer-not-author rule applies to that name.
3. Taken in part: the board treats an entry whose commit does not exist or did not change the file as no review, and the text says why the IDs stay valid. No new check in `check_cairn.py`, because the board already reads review evidence and the rules add no new gates.
4. Taken: Decisions stay Decision-only commits that append their own section; revisions never touch them.

## Decision -- Maintainer -- 2026-12-13

**Tier**: standard

**ACCEPTED.** The Maintainer wrote:

> "Yes, I accept the fold-reviews proposal at standard."
