# Plan: Attribute delegated work and simplify Meter reporting

**Source proposal**: dev/proposals/archive/2026-12-13-codex-meter-launch-and-reporting.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Reviews**: plan usual 04814b0df (GPT-6.1 Terra (independent Reviewer), 2026-12-13); plan security 963846918 (GPT-6.2 Sol (independent Security Reviewer), 2026-12-13)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Meter consent](../measurement/README.md#meter-consent)

## Build summary

Meter will assign more already counted replies to plans and read a saved report with one validation.

## What exists

In `dev/tools/_meter/`, `readers.py` recognizes direct launches. `delegation.py` joins evidence from the same approved source. `stages.py` chooses a step at the launch time and honors explicit ends. The scanner can already reread a missing parent under a shared byte limit. The summary validates a ledger even when the scanner just validated it.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `claude_delegation` | Extend the existing decoder. Promises: Pair a launch only with its successful result in the same session, agent and project. |
| `codex_delegation` | Move the existing decoder. Promises: Accept a typed launch only from the verified parent turn. |
| `_closing_child` | New. Recognize only the provider's final result block when no structured ID exists. |
| `spawn_call` | New. Promises: Pair a structured result with one matching call in the same parent context. |
| `child_header` | New. Promises: Return only a hashed, unambiguous path and the creation time inside the child header. |
| `_match_calls` | New. Match calls to unique child headers by parent, project, path and creation time. |
| `_launch_step` | Extract the step lookup from assign_reply so one intermediary can use it too. |
| `_read_codex_piece`, `_read_increment` | Extract the two read branches alongside the existing conversation reader. |
| `_validated_export` | Extract the report builder behind the existing public validation boundary. |

## The work

1. Move launch decoding into `dev/tools/_meter/launches.py`. In `readers.py`, pass only validated owner and project context to decoding. Keep the existing typed launch. For Codex pair a native spawn call and successful result by unique call ID in the same verified turn. Ignore arguments. Parse a bounded structured result with the existing duplicate-key rejection. In `delegation.py` require the exact returned task path, child's parent and header creation time inside the call. Check path and creation time across repeated headers. Reject disputed identities, reused paths and a step change during the call.
2. For one nested Claude launch, pair the request and successful result in the same intermediate transcript by session, agent, project, tool call and source message. Prefer the structured child ID. Under option B also recognize a bounded terminal agent ID and usage block. Require independent child usage in the same session, source, project and time interval. Reject conflicts, duplicates and cycles. Ignore summary tokens. Preserve direct launches.
3. Extend `scan.py` context reads in both directions for retained unlinked children and later results. Reuse the resume window and recent recovery. Compare each reopened file with its cursor before taking evidence. Bind new links to their proving source. Never extend a chain across roots or from a merged legacy link of uncertain origin. Keep budgets and cursor advancement in one loop. Context reads supply evidence only. Preserve partial reporting on shortages. In `ledger.py` validate optional normalized link fields (hashed scopes, kind and times) alongside existing links. Save no text, task paths or raw identifiers. Propagate disputes on merge.
4. Use one assignment rule in `stages.py` for daily, saved, recovery and archive reports. Prefer direct declarations. For new links leave time before a known first declaration untied. Otherwise follow the active step at launch, through at most one verified intermediary. Preserve ordinary later switches. Stop at any contributing end. Keep consent, retention and usage totals unchanged.
5. Share the validated builder in `summary.py` with saved day and archive reads in `scan.py`. Keep config, remote and public ledger validation. Route both saved reports through the same bounded serializer. Mirror changed files under `templates/skills/_lib/_meter/`. Register `templates/skills/_lib/_meter/launches.py` in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`. Refresh the affected install lock rows. Explain early declarations, supported launch forms, the one-intermediary limit, the closing block uncertainty and remaining gaps in `docs/measuring-costs.md`, `dev/measurement/README.md` and `templates/core/dev/measurement/README.md`. No doctrine change.

Proposed paths:
- `dev/tools/_meter/launches.py`
- `templates/skills/_lib/_meter/launches.py`

## Scope check

Same as accepted. A real child with an unseen launcher could fit a misleading closing block. The Maintainer accepts that cost estimation error. No assignment by time alone or automatic archive rewrite.

## Shown working

Use the graph for `tests/test_meter.py`, `tests/test_meter_stages.py`, `tests/test_meter_report.py` and `tests/test_meter_split.py`. Check the installed package and scientific starter omission. Use disposable refreshes in both arrival orders, with both nested formats. Check a false block without corroboration, a real compatible child with an unseen launcher, a disputed launcher, reused path, step switch and ancestor end. Compare usage, weighted totals and saved and fresh archive rows. Check cross-source copies, changed files and conflicting child headers. Time the saved read and verify malformed input and oversized output refusal on both saved routes.

Replay available retained records read-only. Report gains, changed prior assignments and gaps. For each tool report comparable replies, exact matches and step and plan disagreements, including zero. Accuracy without labels remains unknown. Run the standing prose gates.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Review outcomes

Plan usual `04814b0df`

1. Taken. Both guides and the installed copy will explain supported launches, the depth limit, the uncertain estimate and the remaining gaps.

Plan security `963846918`

1. Taken. Bind each new link to one source and check a copied reply across two roots.
2. Taken. Check reopened file identity and refuse conflicting child creation or path evidence.
3. Taken. Both saved routes keep the bounded serializer and an over-limit refusal check.
