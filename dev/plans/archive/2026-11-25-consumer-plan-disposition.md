# Plan: Give each plan follow-up a permanent home

**Source proposal**: dev/proposals/archive/2026-11-20-claude-consumer-removal-pass.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md, dev/rules/protected-surfaces.md
**In brief**: Make finished plans fix, reject, queue or file each follow-up before the plan is archived.

## Build summary

Cairn and its adopters get the same four choices for finishing a follow-up.
A plan can retire once any lasting work has a home and useful lessons have
reached the session handoff. Existing board and archive checks continue to
read the same record format.

## Source proposal

Implement outcome A and its Maintainer amendment in the accepted Consumer
proposal. Plan disposition deals with follow-ups. The session handoff
handles lessons. This prepares the archive for the separately authorized
retirement and recurring Consumer pass.

## Scope

Update the disposition passage in the local and shipped plan templates.
Map fixed and rejected outcomes to the existing record fields. Document
when a brief roadmap line suffices and when an issue carries the detail.
Keep the current rule for accepted scope, required checks and protected
work. Record lessons in session reflections; a sub-agent hands its lessons to the coordinating session, whose handoff summary turns each into a rule or a board line or prunes it. Update active documentation that gives a different
instruction; preserve history in the artifacts that recorded it.

**Reuse.** Use the existing `Remaining:` and `Dispositions:` fields,
the board's closeout checker and the session handoff. Searches for both
fields and closeout rules found those existing routes in the templates,
board and methodology. The reader needs a change only if an accepted
outcome cannot be represented in the existing format.

### Documentation / doctrine surface

Cairn's plan template and its installed copy own the record fields.
Update their closeout text and any conflicting lifecycle or methodology
instructions governing that closeout. The planning-board rule owns short
follow-up rows. Keep the proposal as the decision record.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Map the four outcomes to the current fields and handoff | Completed plan reviews | Local and shipped template changes, and any needed active guide fixes |
| C2 | Check the four outcomes and their destination rules | C1 | Focused board and delivery checks, and a concise closeout record |

## Acceptance criteria

**C1.** A reader of either template can fix a follow-up, reject it with a
reason, put a one- or two-line item on the roadmap, or file an issue for
detail. Accepted commitments and required checks retain their approval
and archive rules. A sub-agent's lessons reach the coordinating session, and the handoff summary turns each lesson into a rule or board line or prunes it. A live reference
that needs the decision can reach the accepted proposal after the move.

**C2.** Exercise the four outcomes through a small temporary plan record.
Show with an existing handoff example how the coordinator handles
a sub-agent's lesson. The template's archive rule tells the closeout
reader to stop for an unresolved follow-up or a missing destination.
Check the board's advisory warning separately. The installed template follows the same rule and permits safe
upgrade through the existing template handling.

## Scope delta

Outcome A is the first plan. The accepted proposal explicitly makes A a
prerequisite of B. Outcomes B through E remain on the Step 3 Consumer row
for their own plans and triggers. The separate model-rule trial remains
on its existing row for scope review.

## Verification

Run the prose checks on the edited files and the existing board
closeout-warning check and template-delivery check wherever their public
outputs change. Use the four-outcome temporary record as the targeted
example and read an existing session handoff example for the lesson route.
Add permanent coverage only if an existing public check cannot
observe a changed promise. Release certification and archive retirement
follow their own triggers.

## Plan Security Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `9e7162106cbc2ee106e02a58ee86e0ad550e96b0`
**Obligation**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Accepted Consumer outcome A reserves dropping accepted scope to the Maintainer, and the plan preserves those rules and required checks.
2. **Best alternative.** Reuse the existing `Remaining:` and `Dispositions:` fields and session handoff. The current template reserves approval for deferring accepted work or required checks.
3. **What would show it wrong?** An issue or roadmap row that silently deferred accepted work, or either template permitting a missing destination, would fail the existing closeout boundary.

Authority rules stay in force. Release certification and archive retirement retain separate triggers.

**Coverage.** Static read of the exact plan, accepted Consumer A decision, and plan template closeout rules. No tests, implementation, or release activity.

## Plan review -- GPT-6.2 Sol (Security Review filing) -- 2026-11-25

```
Reviewed commit: 9e7162106cbc2ee106e02a58ee86e0ad550e96b0
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

This entry files the immediately preceding “Plan Security Review” section
under the heading the board reads. That section is the single substantive
review and records the findings, evidence and coverage.


## Plan review -- GPT-6.1 Terra -- 2026-11-25

Reviewed commit: `9e7162106cbc2ee106e02a58ee86e0ad550e96b0`

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The four homes and retained accepted-scope authority deliver most of outcome A, but its lesson disposition is incomplete. -- Source proposal A; Scope and C1.
2. **Best alternative.** Reuse the current record fields and session handoff instead of adding machinery. -- Scope, Reuse.
3. **What would show it wrong?** An untransferred sub-agent lesson or a missing Home treated as archive-ready would falsify delivery. -- Source proposal A; C2.

**Blocking.** Source A requires a sub-agent to hand lessons to the coordinating session and the handoff summary to turn each lesson into a rule or a board line or prune it. Scope and C1 promise only that lessons reach the handoff. Replace the Scope lesson sentence with: “Record lessons in session reflections; a sub-agent hands its lessons to the coordinating session, whose handoff summary turns each into a rule or a board line or prunes it.” Replace the C1 lesson sentence with: “A sub-agent's lessons reach the coordinating session, and the handoff summary turns each lesson into a rule or board line or prunes it.” Add a handoff example to C2 and Verification.

**Clarification.** `dev/tools/board.py::_closeout_warnings` is advisory. In C2, attribute the missing-Home block to the template's archive rule and the responsible closeout reader; verify the board warning separately. Do not describe the warning itself as an enforcing gate.

**Rules weakened or lost?** The plan retains approval and archive rules for accepted scope and required checks; the final wording and delivery remain to be checked.

**Coverage.** Static read of the committed plan, source A and amendment, current template and board closeout reader. No tests, implementation or Security Review.


## Response -- Codex (plan author) -- 2026-11-25

Applied the ordinary review's exact lesson transfer and disposition wording.
C2 uses the template's archive rule for the stop and treats the board's
warning as advisory. The existing handoff example stays a read.
The Security Review accepted the existing boundaries.

**Disposition**: ready-to-implement
**Elapsed**: unknown. **Tokens**: unknown.


## Implementation handoff -- Codex -- 2026-11-25

Implemented in `ca73324c767a321b3d6df2ffdaa5bce24c572e12`. All ten changed
paths passed `claim_check`; the local and shipped closeout wording matches.
`git diff --check` passed. `tests/check_cairn.py` and `dev/tools/link_check.py`
reported three issues each in unchanged files; no tests or temporary board and
handoff examples were run by the implementation agent. Those focused checks
remain with the coordinator.

**Elapsed**: unknown. **Tokens**: unknown.


## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: ca73324c767a321b3d6df2ffdaa5bce24c572e12
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The four homes and lesson handoff implement Consumer A, but ordinary queued follow-ups encounter contradictory authorization instructions. -- Both plan templates, `Dispositions`.
2. **Best alternative.** Use the existing `Remaining:` and `Home:` fields for ordinary follow-ups and reserve formal deferral for work requiring authorization. -- Plan Scope, Reuse.
3. **What would show it wrong?** An ordinary issue waiting on unnecessary authorization, or accepted scope deferred without it, would falsify the contract. -- Source proposal A; finding below.

**Blocking.** The templates allow an agent-created board row or issue for a follow-up that defers neither accepted scope nor a required check, then require a `Dispositions: defer` with the Maintainer's quoted authorization and Waiting line for every follow-up. In both templates replace “Then record one `Dispositions: ...` line per follow-up” with “Use `Remaining: ... Home: <short board row or issue>` for an ordinary queued follow-up. Record a `Dispositions: ...` line for each formal disposition or deferral.” Retain formal `defer` and its quoted authorization and Waiting line for deferring accepted scope or required checks, changing an accepted plan, or another actual Maintainer decision; recording an ordinary follow-up does not authorize its implementation. In `docs/methodology/plans.md`, replace “An item with no landing place outside the plan is a `defer`” with “An ordinary follow-up needs a `Remaining:` entry with a Home outside the plan; a formal deferral remains subject to the Maintainer's authorization.” Align the adjacent home list and `docs/methodology/lifecycle.md` so they distinguish ordinary queued work from formal deferral without weakening protected gates.

**Rules weakened or lost?** The intended fences remain in the text; the conflicting blanket condition blocks an accepted ordinary route.

**Coverage.** Static read of the committed diff, accepted Consumer A and plan. No tests, implementation changes or Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: ca73324c767a321b3d6df2ffdaa5bce24c572e12
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Both templates still block an empty Home and reserve accepted scope and required checks to the Maintainer. See the closeout passages.
2. **Best alternative.** Record an independently filed optional follow-up in the existing Remaining and Home fields. Preserve all existing approval and waiting requirements for formal deferral and any change to accepted implementation. See the ordinary review's correction.
3. **What would show it wrong?** An issue or roadmap row that made an unauthorized deferral archive-ready would violate both templates and the published lifecycle rule.

The reflection routing implements accepted Consumer A and leaves rule-change
authority and release triggers in force.

**Coverage.** Static read of the exact diff and accepted Consumer A decision.
No tests or implementation checks.


## Response -- Codex (coordinator) -- 2026-11-25

Applied the ordinary review's distinction in `42e2a906` and `ce2044b7`.
An optional follow-up uses `Remaining:` and its board or issue Home.
Formal deferrals retain the quoted Maintainer authorization and Waiting
rule. The Security Review accepted that boundary.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

C1 held in `ca73324c`, with the review corrections above. Both templates
give the four outcomes. The shared handoff guidance routes each sub-agent
lesson to a rule, board line or pruning. The handoff at `3158b37c` shows
a lesson becoming a board item through the existing roadmap scrub.

C2 held. The temporary board example accepted the four-outcome record and
warned when the issue Home became a placeholder. The template states the
archive stop. The two-profile template-delivery test passed once on macOS
(Python 3.12, one test). Claim, changed-file link and diff checks passed.
Both code reviews read the implementation at `ca73324c` against the
governing Scope, Sequence, Acceptance criteria and Verification.
This was scoped verification; release and archive-retirement checks
keep their own triggers.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

Meter had no plan-matched results available at closeout.

**Elapsed**: unknown. **Tokens**: unknown.
