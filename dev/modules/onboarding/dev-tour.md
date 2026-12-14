# A short tour of `dev/` -- the deliberation tree

<!-- promises: Is installed unchanged in the adopter's onboarding folder when a preset other than scientific-starter is chosen. Is left out when no preset or scientific-starter is chosen. -->

The `dev/` folder is where your project writes down what it decided
and why. Trivial repairs can go straight to implementation. Other
substantive work starts with a proposal, whose Decision sets the tier.
Light work keeps its implementation and verification record on the
proposal; standard and heavy work retain plan triage and required reviews.
This tour shows where the records live. For the lifecycle your project
follows, read the installed `dev/agent_collaboration.md` under
**Development lifecycle**.

## What lives in `dev/`

### `dev/proposals/` -- the written case for a big change

A proposal explains a substantial change before anyone builds it: the
problem, the change, the alternatives, and what would show it wrong.
One proposal per file; the filename is its handle. Its status always
says who moves next:

`awaiting-review` → `revising` → `awaiting-decision` → `accepted`,
`rejected` or `superseded`.

A fresh reviewer who did not write the proposal appends a `## Review` and
commits it. The author's revision folds it in: it removes the review, names its
commit on a `**Reviews**:` header line, records one outcome per finding and
revises the operative proposal text in place. The Maintainer appends a
`## Decision`. Git preserves earlier operative versions and the removed review;
decisions are never edited. A rejected or superseded proposal moves to
`dev/proposals/archive/` with its Decision; an accepted one moves when
its plan opens or its change ships. `dev/proposals/_template.md` is the
starting point.

### `dev/plans/` -- how an accepted proposal gets built

A plan splits accepted work into chunks, each with its own acceptance
criteria and how it will be checked. A fresh reviewer reads the plan
once, then you implement, and a code review checks the result. The plan
moves to `dev/plans/archive/` when the work is done. Commits cite the
plan by filename. A plan executes an accepted standard or heavy proposal when plan triage
requires one. Light proposals carry their own implementation and final
verification record; there is no parentless change-note route. See
`dev/plans/_template.md`.

### `dev/strategy/` -- thinking before a proposal

A strategy note is long-form framing: a comparison of tools, an audit
of a worry, a direction sketch. It is not yet a commitment. Unlike a
proposal, a strategy note is **revised in place**: when a review
arrives, the author folds in what they accept and deletes the review,
so the note stays clean. The history lives in `git log`. A note
archives once accepted proposals and doctrine have absorbed it.

### `dev/reflections/` -- session logs

A reflection is one agent's session log: what it tried, what worked,
what the next session should pick up. The folder is gitignored by
default, because the per-session content is short-lived. Anything
that matters moves into a proposal, a strategy note or the roadmap.

### The rest of `dev/`

| Path | What it holds |
|------|---------------|
| `README.md` | Entry point to the tree. |
| `agent_collaboration.md` | The roles, review and revision. |
| `PLANNING.md` | The roadmap board: queued and active work. |
| `modules/` | One file per installed optional module. |
| `upstream/` | Drafts for dependency reports and Cairn fold-back; its README explains the separate channels. |
| `rules/` | Detail for your project's own agent rules, listed in `rules/README.md`. |

The module inventory describes the modules selected for this project. When a
later task exposes a need, follow `dev/agent_collaboration.md` > "Offering optional
modules" to check an accessible verified Cairn source and ask before adopting
an unselected module. If no usable description is available, defer the offer.

### `dev/.cairn/` -- install state, not for editing by hand

This folder holds what the installer needs to update your copy of
Cairn later: the lockfile, base copies of installed files, your
profile, and local settings. It is not a log of ideas.

If you find an improvement that would help other teams too, draft a Cairn
fold-back using `dev/upstream/foldback.md` and follow its publication protocol.

## The three lanes

1. **Trivial** -- an eligible typo or repair. Make the change and any
   test it needs, where no existing test covers it, in one commit, with no proposal or code review.
2. **Light proposal** -- a proposal is reviewed and decided before work.
   The accepted proposal also holds implementation and final verification,
   including for multiple chunks; it has no plan.
3. **Standard or heavy proposal** -- a proposal is reviewed and decided
   first. Non-trivial work gets plan triage; required plan and code reviews,
   Security Reviews, checks and fences remain in force. Heavy adds one Security
   Review, at the plan stage. A change gets the heavy tier when it alters what a high-risk surface does or accepts, or adds a place where outside input meets the system; merely touching a surface does not. When in doubt, take the lighter lane and say why. A project rule that names its own Security Review still applies.

For ordinary ceremony uncertainty, take the lighter lane with a reason; stop
on a newly discovered trust boundary. Every step is its own
commit.

## Worked example -- a typo, in the trivial lane

Suppose your README says "scientifc" where it means "scientific".

The agent corrects the word and runs the applicable prose checks before
recording the result. A README typo has no
behavioral test by itself; prose checks still apply.

That is all: no proposal, no plan, no review, no archive. A change that
touches a contract or high-risk surface follows the proposal path and its
required assurance, unless it meets every condition of the documented
defect-repair carve-out. If you want another model or a person to look at a
trivial change anyway, that is your call as Maintainer. Running this
change through a proposal would cost more attention than the typo is
worth.

For the full lane from start to finish, see the toy example in Cairn's
README ("A toy example: asking for a new feature"). It follows one
feature request through proposal, review, decision, plan, build and
code review.

## Where to next

* Try the typo fix above on a real change in your tree.
* When you coordinate two or more agents, read **Coordination** in
  `dev/agent_collaboration.md`. It tells you how to declare work before editing.
* When you have an improvement for Cairn itself, use
  `dev/upstream/foldback.md` to draft it and follow the publication protocol.
