# Plan: Attribute delegated work and simplify Meter reporting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-launch-and-reporting.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Build summary

Meter will assign more already counted replies to plans and read a saved report with one validation.

## What exists

In `dev/tools/_meter/`, `readers.py` recognizes direct launches. `delegation.py` joins evidence from the same approved source. `stages.py` chooses a step at the launch time and honors explicit ends. The scanner can already reread a missing parent under a shared byte limit. The summary validates a ledger even when the scanner just validated it.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_claude_delegation`, `_codex_delegation` | Move and extend the existing parsers in a sibling without file access. |
| `_closing_child` | New. Recognize only the provider's final result block when no structured ID exists. |
| `_spawn_call` | New. Pair structured call and result records in one parent context. |
| `_match_calls` | New. Match calls to unique child headers by parent, project, path and creation time. |
| `_launch_step` | Extract the step lookup from assign_reply so one intermediary can use it too. |
| `_read_codex_piece`, `_read_increment` | Extract the two read branches alongside the existing conversation reader. |
| `_validated_export` | Extract the report builder behind the existing public validation boundary. |

## The work

1. Move launch decoding into `dev/tools/_meter/launches.py`. In `readers.py`, pass only validated owner and project context to decoding. Keep the existing typed launch. For Codex pair a native spawn call and successful result by unique call ID in the same verified turn. Ignore arguments. Parse a bounded structured result with the existing duplicate-key rejection. In `delegation.py` require the exact returned task path, child's parent and header creation time inside the call. Reject disputed identities, reused paths and a step change during the call.
2. For one nested Claude launch, pair the request and successful result in the same intermediate transcript by session, agent, project, tool call and source message. Prefer the structured child ID. Under option B also recognize a bounded terminal agent ID and usage block. Require independent child usage in the same session, source, project and time interval. Reject conflicts, duplicates and cycles. Ignore summary tokens. Preserve direct launches.
3. Extend `scan.py` context reads in both directions for retained unlinked children and later results. Reuse the resume window, cursor identity checks and recent recovery. Keep budgets and cursor advancement in one loop. Context reads supply evidence only. Preserve partial reporting on shortages. In `ledger.py` validate optional normalized link fields (hashed scopes, kind and times) alongside existing links. Save no text, task paths or raw identifiers. Propagate disputes on merge.
4. Use one assignment rule in `stages.py` for daily, saved, recovery and archive reports. Prefer direct declarations. For new links leave time before a known first declaration untied. Otherwise follow the active step at launch, through at most one verified intermediary. Preserve ordinary later switches. Stop at any contributing end. Keep consent, retention and usage totals unchanged.
5. Share the validated builder in `summary.py` with saved day and archive reads in `scan.py`. Keep size, config, remote and public ledger validation. Mirror changed files under `templates/skills/_lib/_meter/`. Register `templates/skills/_lib/_meter/launches.py` in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`. Refresh the affected install lock rows. Explain declarations and estimated assignments in `docs/measuring-costs.md`, `dev/measurement/README.md` and `templates/core/dev/measurement/README.md`. No doctrine change.

Proposed paths:
- `dev/tools/_meter/launches.py`
- `templates/skills/_lib/_meter/launches.py`

## Scope check

Same as accepted. A real child with an unseen launcher could fit a misleading closing block. The Maintainer accepts that cost estimation error. No assignment by time alone or automatic archive rewrite.

## Shown working

Use the graph for `tests/test_meter.py`, `tests/test_meter_stages.py`, `tests/test_meter_report.py` and `tests/test_meter_split.py`. Check the installed package and scientific starter omission. Use disposable refreshes in both arrival orders, with both nested formats. Check a false block without corroboration, a real compatible child with an unseen launcher, a disputed launcher, reused path, step switch and ancestor end. Compare usage, weighted totals and saved and fresh archive rows. Time the saved read and check malformed input refusal.

Replay available retained records read-only. Report gains, changed prior assignments and gaps. For each tool report comparable replies, exact matches and step and plan disagreements, including zero. Accuracy without labels remains unknown. Run the standing prose gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |
