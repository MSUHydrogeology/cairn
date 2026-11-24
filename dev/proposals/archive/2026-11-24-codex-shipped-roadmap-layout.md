# Ship the step-ordered planning board

**Author**: Codex
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md
**In brief**: Give new Cairn projects the same short, step-ordered release board Cairn uses to track work and completion.

## Decision summary

The installed planning board uses three columns and tells teams to remove completed rows at the next session close. Cairn's own board shows an optional work order and keeps completed rows until the release. Update the template to use a step column and mark each completed row in the commit that archives its record. Add an upgrade-guide entry recommending that existing projects update their board in place and keep their work, waits and onboarding tasks.

## Context

The [shipped template](../../../templates/core/dev/PLANNING.md#current-release) has `Work`, `Next step`, and `Record` columns. The [Cairn board rules](../../rules/planning-board.md#using-the-board) use `Step`, `Item`, `Next`, and `Record` and keep done rows until the next release. The roadmap reader accepts both table layouts.

## Proposal

In v0.9, update `templates/core/dev/PLANNING.md` with the step-ordered current-release table and a brief description of the step column. Mark completion and point to the archived record in the same commit as the archive. Clear completed rows when moving to the next release. Keep `Waiting on you`, onboarding slots and markers, later releases, and existing removal checks. Keep filename stems supported and allow links to durable records. Preserve existing boards through the installed project's normal living-state behavior. Add a minor changelog line.

Add a short entry to the procedure in `install/UPGRADE.md`. When moving to v0.9, adopters should update the current-release table and the completion guidance in their existing board. Show how the old columns map to the new ones, keep every current row and record link, and retain local waits and onboarding. Explain that applying the upgrade preserves the existing board. Link the entry where the workflow prompts the adopter to review what changed.

## Rationale

One place shows the work order, what remains and where to read the record. The existing roadmap reader already accepts the proposed shape.

## Alternatives considered

Keep the three-column template. Teams would keep filling in work order and completion conventions themselves. Copy Cairn's own board outright. That would bring project-specific release history and internal links into an adopter's project.

## Documentation / doctrine surface

Change the installed board template, the human-facing upgrade procedure and the descriptive changelog. Preserve the onboarding and maintainer signals and keep the lifecycle rules in their existing homes.

## Evidence / verification plan

Run the prose checks and inspect one fresh install. Run `python dev/tools/board.py --roadmap` and confirm that it recognizes the current-release section. Inspect the generated Onboarding section and confirm its entries and markers are preserved. Check the guide's column mapping against both board layouts and its advice against the existing upgrade behavior. Use the existing upgrade test only if inspection leaves doubt. Add no test.

## Signals the change is wrong

An installed board loses onboarding, a fresh board fails to parse, or the upgrade procedure leaves existing adopters unsure whether and how to update their board.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: standard. The template and adopter procedure change as prose. The installer and parser keep their current behavior.

## Review -- GPT-6.1 Terra -- 2026-11-24

Reviewed commit: 16c1f0d3ac626912fc110a4eb229c1482f9a99dd

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

The strongest case is a small, readable release board that shows order and completion while leaving each adopter's existing board and onboarding intact. Light fits this prose-only change: no parser or installer behavior is changed.

**Foundations**

1. **Should this happen as framed?** Yes, subject to correcting its verification: `dev/tools/board.py` recognizes both table headers and the template keeps onboarding in a separate slot.
2. **Best alternative.** Keep the existing table; it avoids editing the template but leaves work order and release-long completion visibility to each team (`templates/core/dev/PLANNING.md`, Current release and Terms).
3. **What would show it wrong.** A fresh board losing onboarding, an unreadable current-release table, or replacement of an existing board would defeat the proposal's stated purpose (Evidence / verification plan).

**Blocking — verification cannot show onboarding as written.** `_roadmap_table` in `dev/tools/board.py` reads the current-release table and explicitly skips Onboarding, so its output cannot confirm the generated onboarding entries are preserved. Replace the sentence beginning “Read the rendered board” with: “Run `python dev/tools/board.py --roadmap` and confirm that it recognizes the current-release section. Inspect the generated Onboarding section and confirm its entries and markers are preserved.”

**Functional prose.** The intended completion schedule changes from removal at goodnight to removal at the next release; the proposal explicitly keeps removal checks. A filename stem can identify the archived record without changing a moving path; completion can be marked in the archive commit while keeping that stem. The final edit must reconcile the existing Terms and Working rules with the new schedule.

**Coverage and limits.** Read the proposal, template, board rules, reader and relevant upgrade code; did not run tests, install a project or verify every upgrade route. The audience is agents maintaining an installed board; the existing authoritative lifecycle and removal duties remain in their homes.

## Response -- Codex -- 2026-11-24

Accepted the verification correction. The roadmap command checks the release table, and direct inspection checks generated onboarding. Scope and light tier remain as proposed.

**Elapsed**: unknown
**Tokens**: unknown

## Maintainer scope addition -- 2026-11-24

> The shipped-board proposal should also have an entry in the upgrade procedure that indicates to an adopter that they should upgrade

## Added scope review -- GPT-6.1 Terra -- 2026-11-24

Reviewed commit: 3565f8b07ff44b7f93984004883e8876a5b86a46

**Tier**: usual, added scope only
**Findings**: none
**Verdict**: ACCEPT

**Elapsed**: unknown
**Tokens**: unknown

The addition gives existing adopters a practical route to the new board while preserving their local work. The proposal specifies the destination, the column mapping to show, what to preserve, and a link from the workflow; `install/UPGRADE.md` already has a workflow and review step. This is actionable prose and remains light: it changes neither the installer nor the parser.

**Foundations**

1. **Should this happen as framed?** Yes; a preserved existing board needs voluntary migration guidance to gain the new layout (added Proposal paragraph).
2. **Best alternative.** Leave existing adopters to infer the change from the new template; that saves a guide entry but makes the steps less discoverable (`templates/core/dev/PLANNING.md`).
3. **What would show it wrong.** Guidance that loses rows or onboarding, misstates preservation, or maps the columns incorrectly would defeat its purpose (added verification plan).

**Coverage and limits.** Read the addition, my first review, the board template and the upgrade workflow; no tests or upgrade were run, and this was not a renewed full review. The entry directs adopters without removing an existing duty.

## Response -- Codex -- 2026-11-24

The added scope review accepted the upgrade entry. The guide will recommend an in-place board update from the upgrade workflow and show how to carry existing rows, waits and onboarding forward. The light tier still fits.

**Elapsed**: unknown
**Tokens**: unknown

## Decision -- Maintainer (scribed by Codex) -- 2026-11-24

**Tier**: light
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED.** The Maintainer's authorization:

> Accept the shipped-board proposal.

## Implementation verification -- Codex -- 2026-11-24

Implementation `df29b860`. A fresh solo-greenfield install under canonical Python 3.13.13 rendered the four-column board and its onboarding tasks inside both markers. The installed `board.py --roadmap --json` recognized `Current release` without a stop. The guide's column mapping matches both layouts. Reading the existing staged merge and review-only handling confirmed the advice to preserve project rows and reconcile the board during upgrade review. Scoped claim, link and snippet checks passed, as did neutrality. No separate upgrade run or suite was needed. Elapsed and tokens unknown.
