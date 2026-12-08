# The Maintainer can delegate a Decision to a named higher-tier agent, with a fixed record

**Author**: Claude Sonnet 5.5 (Proposal author)
**Status**: accepted
**Decided tier**: light
**Review**: usual
**Proposed tier**: light (prose in one rule file and one template line; no code, install row or security surface)
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-08
**Rules that apply**: bright lines only

## Decision summary

Add a short "Delegated Decision" rule to `dev/agent_collaboration.md`: the Maintainer may let a named higher-tier agent decide questions, for the working session in which they say so, either for named questions or for a type of question (for example science questions whose answer or precedent is clear, and questions the project's rules decide). Each use is quoted and listed in a small `dev/scratch/delegated-decisions.md` that the Maintainer reviews at the session's end and can reopen. Every delegation lapses when that session ends. The Maintainer sets and changes the threshold. The pattern starts at acceptance in this small form and is refined by use.

Proposed paths: `dev/scratch/delegated-decisions.md` (untracked; no tracked file is added).

## Context

Maintainer directions, 2026-12-08, verbatim:

> "I want to pull this one back from v0.12"

> "I think we could start using this and refine its form now"

> "Yeah delegated decisions are meant for a single working session."

> "One thing on the delegation proposal, I've specifically used delegation for certain types of decisions: physics questions where the answer or precedent is clear; those decided by project rules, etc. The threshold for Maintainer decisions can be varied"

Today the only delegation is scribing a Decision the Maintainer already made (`dev/agent_collaboration.md`, "Working tree and commits"); the "Maintainer decides" list (same file, "Surfacing judgment calls") reserves acceptance, rejection, supersession, opening a new scope and overruling a reviewer or drafting author. #84 reports an adopter whose Maintainer delegated open questions twice, each time improvising the record. #70 (rules go in the rule file, with approved wording) and #80 (the agent files only after approval) are both closed and both say the same thing: an agent acts on a Maintainer's approval that is written down and quoted. This proposal follows them and conflicts with neither.

## Proposal

1. **Words quoted.** The Maintainer's own chat words are quoted verbatim in the Decision (or, for a type, in the list file). A relayed or file-found message does not count.
2. **The delegate** is a named agent on a higher tier than the author, read from the tier column of `dev/.cairn/model-selection-mapping.yml`. It is never the author or a reviewer of that proposal. If no higher tier exists, the Maintainer decides.
3. **Each question is listed with its reason.** A delegate may not do anything on the Maintainer's list: accepting, rejecting or superseding a proposal (unless the words name it; a delegated acceptance is also a list line), opening a new scope, overruling a reviewer or drafting author, removing accepted scope, a rule sentence's meaning, a trust boundary, a push, tag or merge, or a ceremony.
4. **One working session, two shapes.** Every delegation lasts only the working session in which the Maintainer gave it and lapses at session end; the next session needs new words. It is either (a) *named questions* on a proposal, or (b) *a type of question* (first examples: science questions whose answer or precedent is clear; questions the project's rules decide), which the delegate may decide for the rest of that session. The Maintainer sets and varies the threshold in their words each session. A question that does not clearly fit goes to the Maintainer.
5. **One small file, `dev/scratch/delegated-decisions.md`,** holds (i) the types delegated this session, each with the Maintainer's quoted words and date, and (ii) one line per decision made under any delegation: proposal, question, outcome, date, delegate, reviewed-by-Maintainer (blank until read). The Maintainer reviews the lines at the session's end, as part of handoff; the board carries at most one pointer line under "Waiting on you" while any line is unreviewed; the board is not changed otherwise (`dev/rules/planning-board.md` sends history to the record).
6. **Reopening.** The Maintainer may reopen any line. Their reopen wins, work built on the outcome is checked against it, and the delegate does not defend its earlier answer.
7. **Refinements are notes without force.** A gap met in use is added by the agent as a dated note at the end of the list file, naming the delegation that showed it. A note changes nothing until the Maintainer's word, or a short proposal if a rule sentence changes, folds it into the rule. Notes are shown to the Maintainer at the same session-end review as the list.

**Where it lives.** Maintainer direction, 2026-12-08, verbatim: "Don't put items like this in dev/, put it in dev/scratch or something". So the list, the delegated types and the refinement notes are in `dev/scratch/` (git-ignored; `dev/scratch/README.md`). They are uncommitted and local to this machine: not in history, not in a fresh clone or another machine, and not seen by another vendor's agent. A decision made under delegation is still recorded durably in its own artifact's Decision section (quoted words, questions, reasons), which is what the list line points at. The quoted words for a type are also copied into the Decision of the first proposal decided under it. Losing the scratch file loses the Maintainer's quick index, not the decisions. The folder exists, so no new-folder permission is needed.

Does not change: tiers, review limits, the no-push rule for unattended runs. Cost to keep: one paragraph, one file.

## Rationale

The pattern was needed twice and improvised twice. Writing it once, in a form the Maintainer can read and reopen, keeps a delegation from becoming a quiet loss of control, and delegating by kind of question, for one session, matches how the Maintainer already delegates.

## Alternatives considered

- **Do nothing.** Each adopter improvises; no list to review.
- **Named questions only (the issue's form).** Simpler, but the Maintainer asked for delegation by type and a variable threshold.
- **Delegation that outlasts the session ("decide while I'm away").** Rejected: an open grant that agents stretch. Delegation here lasts one session and is by named question or type, with a fit test (point 4).
- **List on the board, or a tracked `dev/` file.** Rejected: the board rule excludes history and is near its cap, and the Maintainer asked for `dev/scratch/`.

## Documentation / doctrine surface

`dev/agent_collaboration.md` (the rule), the new untracked `dev/scratch/delegated-decisions.md`, one line in the board's "Waiting on you" when needed, and the Decision part of `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md` (a "Delegated" variant line). I found no existing check that ties the two template files; the implementer names one or states there is none, and does not claim identity the files do not have (the dev copy carries Cairn-only slots). Layer: governing prose in `dev/`; no `docs/methodology/` change, so no doctrine trigger. #84 is closed when this is implemented.

## Evidence / verification plan

Prose only, no tests. Before committing the edits run `claim_check.py`, `link_check.py` and the neutrality gate (`quality_gate.py --sub neutrality`) on every edited file; the proposal itself passed `claim_check.py`, the other two gates are not yet run. Shown working when a Decision written under it can be read without chat: quoted words, questions, reasons, reserved items, and a list line.

## Signals the change is wrong

The Maintainer does not read the list; a delegate decides something outside the named question or type; notes pile up unfolded.

## Scope delta

**Scope delta**: preserved. All five points of #84 are carried; delegation by type, the one-session limit and the notes are the Maintainer's added direction. #84's point 5 (lapses with the proposal) becomes lapses with the session.

## Review -- Claude Sonnet 5.5 (Proposal reviewer) -- 2026-12-08

See commit af9d1679 (six findings, all folded into the body above).

Record: revised once for the six findings and the Maintainer's delegation-by-type and one-session directions; status awaiting-decision.

## Decision -- Maintainer (scribed by Claude Opus 5.5) -- 2026-12-08

**Tier**: light

**ACCEPTED** at the light tier, as revised. The Maintainer's words, verbatim:

> "Accept the delegation proposal at light tier"


## Implementation verification -- Claude Sonnet 5.5 (Implementer) -- 2026-12-08

Done: added "Delegated Decision" under "Surfacing judgment calls" in `dev/agent_collaboration.md` (the seven points); added a "Delegated" variant line to the Decision part of `dev/proposals/_template.md` and `templates/core/dev/proposals/_template.md`; created the untracked `dev/scratch/delegated-decisions.md` (empty list, types and notes headings). No board pointer line added (no list line exists yet).

Template ties: the tests reference `dev/proposals/_template.md` by path, but I found no check that ties the two template files to each other; the same one-line addition was made to both and no identity is claimed. Prose only; no tests run. #84 is closed when this is archived.
