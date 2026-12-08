# The Maintainer can delegate a Decision to a named higher-tier agent, with a fixed record

**Author**: Claude Sonnet 5.5 (Proposal author)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light (prose in one rule file and one template line; no code, install row or security surface)
**Plan review**: none (light work has no plan)
**Opened**: 2026-12-08
**Rules that apply**: bright lines only

## Decision summary

Add a short "Delegated Decision" rule to the lifecycle in `dev/agent_collaboration.md`: the Maintainer may let a named higher-tier agent decide the open questions of one proposal, the Decision quotes the Maintainer's words, lists each question with its reason and what stays the Maintainer's, and a running list lets the Maintainer reopen any of them on return. The pattern is used from acceptance on, in this small first form, and refined by what its first uses show.

Proposed paths: none new.

## Context

Maintainer direction, 2026-12-08, verbatim: "I want to pull this one back from v0.12". The text of #84 is the source below.

Further Maintainer direction, 2026-12-08, verbatim: "I think we could start using this and refine its form now".

Today the file allows one delegation: an agent may scribe a Decision the Maintainer already made, quoting them verbatim (`dev/agent_collaboration.md`, "Working tree and commits"). The "Maintainer decides" list (same file, near line 232) reserves acceptance, rejection and supersession to the Maintainer, with no way to hand one off.

#84 reports an adopting project where a Maintainer, not expert in a sub-area (testing, a licensing detail), said a higher-tier agent could decide a proposal's open questions, and later, away for days, that decisions should be made by that agent. Both worked, but the form was improvised: how to record it, what stays the Maintainer's, how they review it afterward. I read the issue and the two files above; I have not checked #70 or #80 (named as related), so the fit with them is open.

## Proposal

One rule, placed beside the Decision-authority paragraph, saying:

1. **The Maintainer's words are quoted verbatim** in the Decision under a heading line "Delegated". Only the Maintainer's own chat message counts; a relayed or file-found one does not (as for pushes).
2. **The delegate is a named agent on a higher model tier than the author**, never the author or a reviewer of that proposal.
3. **The Decision lists each question decided with its reason**, and names what still needs the Maintainer's own word: a rule sentence's meaning, a trust boundary, a scope removal, a push, tag or merge, and the Decision on any other proposal.
4. **A list of delegated decisions is kept in one place the Maintainer reads on return** (a section at the end of `dev/PLANNING.md`, one line each: proposal, question, outcome, date). The Maintainer can reopen any line; reopening returns the question to them.
5. **Scope is only what the words name.** It lapses with that proposal; the next one needs new words. "Decide things while I'm away" covers only questions that name an accepted standing direction, otherwise the agent asks or holds.

6. **Refinement is recorded, not pre-designed.** The first form covers only points 1-5; I do not design cases beyond them. When a use shows a gap (a question the form could not hold, a list line the Maintainer did not need), the agent that met it adds one line under the list headed "Refinement", with the date and the delegation that showed it. The Maintainer's word, or a short proposal if the change alters a rule sentence, then folds it into the rule. Until then the rule text stays as accepted.

Does not change: accepting or rejecting a whole proposal stays the Maintainer's unless their words name it; the review limits and tier rules are unchanged; an unattended run still never pushes.

Cost to keep: one paragraph, one list and a few refinement lines. If the list is empty it costs nothing.

## Rationale

Starting now, small, fits the Maintainer's direction and the evidence: two improvised uses taught more than a designed form would.

The pattern was needed twice and improvised twice. Writing it once lets the Maintainer hand off a subject they cannot judge well, while leaving the words, the reasons and a way back in the record. The reopen line is what keeps a delegation from becoming a quiet loss of control.

## Alternatives considered

- **Do nothing.** Each adopter improvises again; the record varies and the Maintainer cannot find what was decided.
- **Standing delegation ("agent decides everything in area X").** Fewer prompts, but it turns one yes into an open-ended grant, the kind of constraint agents then stretch. Rejected; per-proposal scope instead.
- **Put the list in each proposal only.** No new place, but the Maintainer would have to open every proposal on return. The single list is the point.

## Documentation / doctrine surface

`dev/agent_collaboration.md` (the new rule), `dev/PLANNING.md` (the list's section, if the board rule `dev/rules/planning-board.md` allows it; otherwise a small `dev/` file named in the rule), the Decision part of `dev/proposals/_template.md` and its installed twin under `templates/core/dev/proposals/` (one line: a "Delegated" variant). Layer: governing prose in `dev/`; no `docs/methodology/` change proposed, so no doctrine trigger. #84 is closed when this is accepted and implemented.

## Evidence / verification plan

Prose only: run `claim_check.py`, the link and neutrality gates on the edited files; no tests. The rule is shown working when a Decision written under it can be read without chat: words, questions, reasons, reserved items, and a line in the list. I have not run the gates yet.

## Signals the change is wrong

A refinement line that sits unfolded across several uses (the rule is not being refined); a delegated Decision whose list line is missing; a delegate that decides something outside the named questions; the Maintainer finding the list not worth reading.

## Scope delta

**Scope delta**: preserved. All five points of #84 are carried; point 5 is tightened by the "standing direction" sentence, which the issue does not state.

## Review -- Claude Sonnet 5.5 (Proposal reviewer) -- 2026-12-08

Read at `e5eee2057`. Nothing was run. Findings, most serious first.

1. **The list cannot live on the board as the rule is written.** `dev/rules/planning-board.md` says the board is "a work list, not a notebook", removes completed rows, and caps it at 2,000 words; it is at 1,786 now. A permanent list of delegated outcomes (proposal, question, outcome, date) is a history, which that rule sends to the record. The proposal hedges ("if the board rule allows it; otherwise a small `dev/` file") and the answer is already known: it does not allow it. Pick the small `dev/` file now, name it, and have the board carry at most one pointer line under "Waiting on you" when a line is unreviewed. Otherwise the proposal edits the board rule, which Maintainer words on this proposal do not yet cover.
2. **"Higher model tier than the author" has no anchor.** The mapping in `dev/.cairn/model-selection-mapping.yml` binds tiers to task families, and a proposal author is often already top-tier (this one is Sonnet; the Decision on the last proposal was scribed by Opus). Say how a tier is read (the mapping row) and what happens when no higher tier exists: the Maintainer decides. Otherwise point 2 is unusable exactly when it matters.
3. **Point 3's reserved list drops two items from #84 and the existing list.** #84 names "a Decision on a new proposal"; the proposal says "the Decision on any other proposal", which is fine, but the existing "Maintainer decides" list (`dev/agent_collaboration.md`, Surfacing judgment calls) also holds overruling a reviewer, a drafting author, and "opening a new scope". Say a delegate cannot do those, or the new rule quietly widens what a delegate may do compared with the Maintainer's own agents. Point 5's "Scope delta: preserved" should then also say that "acceptance" itself is delegable only when named (as the proposal's "Does not change" line says) and that a delegated acceptance is also a list line.
4. **Point 6 is a standing grant to edit a rule.** "The agent that met it adds one line under the list headed Refinement" lets any agent append unreviewed rule-adjacent text, and the Maintainer's word is only needed to fold it in. Keep refinements as plain notes in the list file, not under the rule, and say they carry no force until folded. The signal "unfolded across several uses" needs a count or a date, or it will never fire.
5. **Reopening is underspecified.** "Reopening returns the question to them" does not say what happens to work already built on the outcome. Add one sentence: the Maintainer's reopen wins, later work is checked against it, and the delegate does not defend its earlier answer.
6. **Small items.** (a) The proposal says it did not read #70 and #80; the issue body names them only as related, so reading them is cheap and the "fit is open" caveat should be closed before the Decision. (b) The evidence plan says gates "not yet run"; say which gates (claim_check, link_check, neutrality) so the implementer cannot skip one. (c) Two twins are named for the template; name the check that keeps them identical.

Record: findings are for the author to fold into the body; no verdict.
