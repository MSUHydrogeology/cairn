# Build the first useful local Cairn Dashboard view

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md

## Decision summary

Generate a local, read-only Dashboard that shows current release work and where the project’s code changed.

## Context

The Dashboard notes describe release-board, code-change, complexity and effort views. Cairn already has a roadmap reader, code-evolution tooling and a sanitized Meter report. [v0.10 roadmap](../PLANNING.md#v010)

[Local Dashboard design](../strategy/2026-11-10-claude-local-oversight-website.md), [complexity and effort views](../strategy/2026-11-10-claude-oversight-complexity-and-effort-tabs.md).

## Proposal

Start with a single locally generated page that answers what is in flight, what waits, and which major code areas changed. Reuse the board and existing code-map output. Show missing or stale data explicitly. Use one accessible table or chart for before-and-after code totals if it answers a user question. Add sanitized Meter usage as an optional section only when the existing export has usable coverage. Treat added complexity and effort views as follow-on decisions after the first page is used. Write the output locally outside shipped content, with no network service, mutation buttons, provider logs, credentials or project-private content.

## Rationale

A maintainer gets one quick orientation view instead of reconciling reports across agent sessions. Local generation avoids an extra service.

## Alternatives considered

Use the command-line board alone, or start with a live server and all tabs. The first alternative remains a useful baseline; the latter adds a service and data boundary before testing demand.

## Documentation / doctrine surface

Keep the source in Cairn’s development tooling and describe the read-only inputs and refresh behavior in the existing local tools guide. A future live server or wider export needs a separate decision.

## Evidence / verification plan

Generate from a small representative snapshot. Check a row marked waiting, a known code-area change and unavailable usage. Confirm the page can be read offline and displayed data is escaped. Ask one reader to locate the one decision that needs attention.

## Signals the change is wrong

The page gets the next decision wrong, quietly presents missing usage as zero, or exposes private data.

## Scope delta

**Scope delta**: preserved.
