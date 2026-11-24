# Ship the step-ordered planning board

**Author**: Codex
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: not required(no plan: light tier)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/planning-board.md, dev/rules/working-agreements.md
**In brief**: Give new Cairn projects the same short, step-ordered release board Cairn uses to track work and completion.

## Decision summary

The installed planning board uses three columns and tells teams to remove completed rows at the next session close. Cairn's own board shows an optional work order and keeps completed rows until the release. Update the existing template for new projects to use the step column and mark each completed row in the commit that archives its record. The template gains one column and keeps its existing onboarding and maintainer-wait sections. Teams with an existing board keep it.

## Context

The [shipped template](../../templates/core/dev/PLANNING.md#current-release) has `Work`, `Next step`, and `Record` columns. The [Cairn board rules](../rules/planning-board.md#using-the-board) use `Step`, `Item`, `Next`, and `Record` and keep done rows until the next release. The roadmap reader accepts both table layouts.

## Proposal

In v0.9, update `templates/core/dev/PLANNING.md` with the step-ordered current-release table and a brief description of the step column. Mark completion and point to the archived record in the same commit as the archive. Clear completed rows when moving to the next release. Keep `Waiting on you`, onboarding slots and markers, later releases, and existing removal checks. Keep filename stems supported and allow links to durable records. Preserve existing boards through the installed project's normal living-state behavior. Add a minor changelog line.

## Rationale

One place shows the work order, what remains and where to read the record. The existing roadmap reader already accepts the proposed shape.

## Alternatives considered

Keep the three-column template. Teams would keep filling in work order and completion conventions themselves. Copy Cairn's own board outright. That would bring project-specific release history and internal links into an adopter's project.

## Documentation / doctrine surface

Change the installed board template and the descriptive changelog. Preserve the onboarding and maintainer signals and keep the lifecycle rules in their existing homes.

## Evidence / verification plan

Run the prose checks and inspect one fresh install. Read the rendered board with `python dev/tools/board.py --roadmap` and confirm that it recognizes the current-release section and preserves the generated onboarding entries. Check the existing-board upgrade behavior through its existing test only if inspection leaves doubt. Add no test.

## Signals the change is wrong

An installed board loses onboarding, a fresh board fails to parse, or adopting the new template replaces someone's existing board.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: standard. Revise only the prose and Markdown table in the installed board. The installer and parser keep their current behavior.
