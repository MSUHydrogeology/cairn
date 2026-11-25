# Plan: Give each proposal and plan one summary

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md, dev/rules/protected-surfaces.md
**In brief**: Keep the useful proposal and plan summaries, reuse them on the board, and show where related issues close.

## Build summary

A proposal keeps its Decision summary and a plan keeps its Build summary.
The board takes a short line from the same summary. Issue closeout carries
the result of the work and any wait for an authorized owner or service.

## Source proposal

Deliver item 3 of the accepted Step 3 working guidance proposal. The
other accepted items remain separately visible on the v0.9 board.

## Scope

In both local and shipped templates, remove the extra `In brief` prompt.
Have the summary open with a short plain-text sentence on its own line
and use the rest of the section for material details. Context and Source
proposal supply evidence and provenance. Update the live author and
review instructions that currently require or read both summaries.

Reuse the JSON projection in `dev/tools/board.py` and its shipped twin
`templates/skills/_lib/board.py`. When the header has `In brief`, preserve
its exact value, including blank. Otherwise use the first plain-text line
of the kind's top-level Decision summary or Build summary, skipping
blank lines. Return null for a missing or empty section. Reuse the
existing top-level section split. Only use summary text as display data.
Keep JSON `cairn-board/1`, sorting and existing status and wait parsing.

Add one issue-closeout instruction to the local and shipped plan closeout.
For an issue finished by the plan, record the fixing commit and closure
evidence. Record a service or authority wait with a named owner when an
otherwise finished issue cannot be closed. Drain still prohibits remote
writes. The existing authorized path outside drain remains the closure
route. Align live drain guidance with the closeout rule.

**Reuse.** Search results found the existing `in_brief` projection,
`_next_sections`, the shared closeout fields, and the active drain rule
in the session-start skill. Extend these in place.

### Documentation / doctrine surface

Use the existing templates, author and review instructions, board JSON
guide, and session-start skill. Keep the local and shipped surfaces in
sync. Add the normal Unreleased entry for the adopter-facing change.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Make new templates use one summary and keep old board rows readable | Plan reviews complete | Local and shipped templates, board readers and affected guidance |
| C2 | Route completed issues through the existing closeout | C1 | Local and shipped closeout text and matching drain guidance |

## Acceptance criteria

**C1.** A new proposal and plan each have one summary containing the
material information the Maintainer needs. An explicit legacy header keeps
its prior `in_brief` value. New artifacts populate the same board field.
Summary text cannot change lifecycle status or set a Maintainer wait.

**C2.** The plan closeout records a finished issue's fix and closure, or
a genuine externally owned wait. The record never claims closure without
evidence. Drain retains its prohibition on remote writes, and an issue
with an available service closes as part of the authorized implementation.

## Scope delta

This plan covers item 3. Rules by role, skill copies and repository link
enforcement, bounded delegation, installed board and model guidance, and
meter evidence remain on the board with the accepted proposal as source.

## Verification

Update the existing board JSON contract cases for the new summary source
and legacy precedence, including a body line that resembles a wait.
Run only those changed cases. Read one representative new proposal and
plan for summary completeness. Walk one authorized issue completion and
one service-wait example without remote writes. Check changed guidance
with the prose, link and claim gates and compare the relevant shipped
copies. No release run is part of the plan.

## Plan review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 335864135a8b6ea24580309c80aeb855629bafe7
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** A substantive summary remains in each artifact, while its first sentence supplies the board and issue closure retains evidence and authority. -- Scope; C1–C2.
2. **Best alternative.** Reuse the existing JSON field and section reader, preserving even a blank legacy header, rather than introduce another projection. -- Scope, Reuse.
3. **What would show it wrong?** A summary changing a wait or status, a legacy value changing, or an issue marked closed without evidence would falsify delivery. -- Acceptance criteria and Verification.

**Rules weakened or lost?** The plan retains the drain remote-write prohibition and requires an authorized closure or named wait; actual wording remains for implementation review.

**Coverage.** Static read of the plan, accepted item 3 and board projection. No tests, remote issue operation, implementation or Security Review.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 335864135a8b6ea24580309c80aeb855629bafe7
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. Scope limits the summary to display and retains legacy precedence, including an explicitly blank header.
2. **Best alternative.** Use the existing board section reader and the already authorized issue closure route outside drain. Scope preserves status and wait parsing and forbids remote writes during drain.
3. **What would show it wrong?** A summary line that sets a wait, or a closeout that claims closure without authorized evidence. Verification exercises the wait-like line and walks the closure and service-wait cases.

**Coverage.** Static read of the exact plan, accepted item 3 and board reader. No tests, remote operations, or implementation review.
