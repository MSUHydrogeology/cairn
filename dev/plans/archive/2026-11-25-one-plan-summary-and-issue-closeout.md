# Plan: Give each proposal and plan one summary

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: archived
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


## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 2c83eb72e4ee2bb1259566206edd940b6c136363
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The rich summary and legacy JSON approach fit the plan, but the shipped reader and guidance do not yet deliver it. -- Findings below; Scope.
2. **Best alternative.** Reuse the existing board reader and closeout text in both local and installed surfaces. -- Scope, Reuse.
3. **What would show it wrong?** A shipped JSON invocation failing, a legacy value changing, or an adopter lacking the issue-closeout route falsifies delivery. -- C1–C2; Verification.

**Blocking 1.** `templates/skills/_lib/board.py::_json_document` uses `brief` without defining it; its new computation was placed in `_rows`. Move the same legacy-header and summary fallback computation into the JSON artifact loop, as in `dev/tools/board.py`; exercise the shipped `--json` entry with legacy, blank and fallback cases.

**Blocking 2.** The local plan template adds issue-closure evidence and the named wait, but the shipped template does not. Apply the same authorized outside-drain closure and wait wording to `templates/core/dev/plans/_template.md`, and check installation and upgrade preservation.

**Blocking 3.** `templates/core/dev/agent_collaboration.md` still asks for both summaries. Apply the local exact replacement to the shipped twin. Update the live `in_brief` definition and absent-versus-blank explanation in `docs/build-a-board-view.md` to describe legacy precedence and summary fallback; update the header-only explanation in `templates/core/dev/method-background.md` to the same rule. Keep the JSON field and version.

**Rules weakened or lost?** The local issue route preserves drain's prohibition; the installed route is missing as noted.

**Coverage.** Static committed diff, shipped reader and cited guidance. No tests, remote operations or Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 2c83eb72e4ee2bb1259566206edd940b6c136363
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes. The local JSON reader takes summary text as display data. Status and waits still come from the header.
2. **Best alternative.** Deliver the same board reader and closeout authority to Cairn and adopters, using the existing paired paths.
3. **What would show it wrong?** A shipped JSON command that cannot display summaries, or shipped closeout guidance that omits the authority restriction, fails the accepted plan.

**Blocking.** The shipped board computes `brief` in `_rows` but reads it in
`_json_document`, where it is undefined. Copy the exact corrected
`dev/tools/board.py` bytes to `templates/skills/_lib/board.py` and exercise
both JSON entry points with the legacy and wait-like summary controls.

**Blocking.** The shipped plan template omits the paragraph added to the
local plan template's closeout. Copy the exact text from “For an issue
completed by this plan” through “outside drain when available” to the
corresponding place in `templates/core/dev/plans/_template.md`.

**Coverage.** Static committed diff and callers. The drain guidance retains
the prohibition on remote writes and invokes the existing authorized
closure route. No tests, remote operations, or implementation changes.


## Response -- Codex (coordinator) -- 2026-11-25

Applied both reviews' exact corrections in `170a158a`. Local and shipped
board readers now match. The shipped plan template has the same
issue-closeout paragraph, the shipped review guidance reads one
summary, and the two live board explanations describe the fallback.
The fixture's raw-text expectation was corrected in `4a80c9c6`.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

C1 held. Three focused summary/board cases passed after correcting the
one fixture expectation and rerunning only its failed case. A disposable
example gave identical local and shipped JSON for legacy, blank and
fallback summaries. The wait-like summary stayed display text.

C2 held. The focused installer case delivered the shipped template to
both profiles. A dry issue walkthrough showed a fixing commit and
closure evidence for an authorized closure, and a named owner and wait
when a service was unavailable. Drain kept its remote-write stop.
The existing installer mapping still routes the template to the
same adopter path. No live issue operation or upgrade trial ran.

Both reviews assessed `2c83eb72` against Scope, Sequence, Acceptance
criteria and Verification. Changed-file claim, link and diff checks
passed.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
