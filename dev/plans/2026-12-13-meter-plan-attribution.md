# Plan: Meter plan attribution and complete archive rows

**Source proposal**: [Meter plan assignments](../proposals/archive/2026-12-13-codex-meter-plan-attribution.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Meter consent](../measurement/README.md)

## Build summary

Give archives all matching rows and explain which replies Meter could assign to a verified launch step and which it could not.

Proposed paths:
- `dev/tools/_meter/delegation.py`
- `dev/tools/_meter/summary.py`
- `templates/skills/_lib/_meter/delegation.py`
- `templates/skills/_lib/_meter/summary.py`

## What exists

`archive.py` already validates proposal paths, honors omitted costs and preserves saved rows. The project export groups all plan steps, then drops detail after 200. Meter already verifies launches, joins retained evidence and checks for explicit ends. Today's report gives most unassigned replies one explanation. Keep existing provider readers, ledger validation, daily folding and cost arithmetic.

### Planned symbols

| Symbol | Job |
|---|---|
| attach_delegations | Move the readers join. Promises: join only agreeing parent and child evidence in an approved source and project. Retain conflicts across refreshes. |
| assign_reply | Extend the stage decision. Promises: return one assignment or reason per reply, prefer direct declarations, preserve a verified launch step across switches and stop at explicit ends. |
| project_export_bytes | Move and extend the export. Promises: return bounded, checked project totals or complete exact archive detail, refusing oversize output. |
| plan_costs | Extend the saved and fresh reader with optional archive paths. Promises: apply the same exact selection in both modes under existing consent. |
| _plan_rows | Extract the existing plan and step grouping for both views so only display rolls up overflow. |

## The work

1. In `_meter/delegation.py` move the proof join out of `readers.py`. Preserve the provider, time, project and ownership checks. Refuse ambiguous child reuse and conflicting launch evidence, including retained evidence across refreshes. In `stages.py` let the verified child inherit the step open at launch across later parent switches. A parent end after launch or the child's own end bars further inheritance, even if the parent restarts. A direct child assignment wins. Keep existing legacy behavior without widening proof. Return a fixed reason with the decision. Update folding and recovery callers in `ledger.py` without changing stored fields or reviving folded evidence.
2. Move projection, session and grouping helpers from `ledger.py` to `summary.py`. Pass counts of untied causes to `report.py` without exposing identifiers, changing pricing groups or inventing reasons for old daily totals. Keep usage before run tracking distinct. Use the existing checked read in `scan.py`. Pass the union of exact paths from `archive.py` through fresh, saved and linked-checkout fallback paths. One batch uses one projection per successful read. Take all matching rows before the 200-row display limit. Keep byte limits, warnings and saved evidence on failure. Leave past archives alone.
3. Update package imports and launcher exports, shipped twins under `templates/skills/_lib/` and `templates/modules/default-on/archive.py`, both measurement READMEs and the two mappings in `install/_scaffold/config.py` and `install/_scaffold/layout_catalog.py`. Refresh only relevant installation records in `dev/.cairn/cairn-lock.yml`. Keep the scientific starter exclusion. Coordinate exact paths with concurrent graph work. No doctrine change. Record the release and board entry at closeout.

## Scope check

Matches the accepted heavy proposal and its review response. Keep existing consent, read budgets, retention, project boundaries, CLI, pricing and duties for staging agents. No new provider reads for diagnosis. No scientific result changes.

## Shown working

- Update the existing stage-switch check to exercise the public assignment and end rules. Adjust report expectations, archive doubles and guards for the moved owners. Run the scoped graph on `tests/test_meter.py`, `tests/test_meter_stages.py`, `tests/test_meter_report.py`, `tests/test_meter_split.py` and `tests/test_archive.py` with Cairn Python. Keep the existing conflict, child end, project mismatch and refresh-order checks.
- Use disposable evidence with 201 requested rows for one plan, a second plan, proposal rows and unrelated usage. Check archive rows and totals, display overflow and refusals. Compare old and new assignments on one approved retained ledger in memory, including established ties and folded totals. Show an ambiguous launch cannot inherit. Record counts only.
- Compare `dev/tools/_meter/delegation.py` with `templates/skills/_lib/_meter/delegation.py` and `dev/tools/_meter/summary.py` with `templates/skills/_lib/_meter/summary.py` along with the other twins. Check the installer and starter mapping, use the prose gates and run scoped graph coverage. No whole-suite run.
