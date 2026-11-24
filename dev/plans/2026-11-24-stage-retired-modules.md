# Plan: Stage upgrades from older module rosters

**Source proposal**: dev/proposals/archive/2026-11-24-codex-stage-retired-modules.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Let older installs prepare a review copy when they list two retired Cairn modules.

## Build summary

The installer will recognize `fold-back-ledger` and `lifecycle-metrics` as retired names when staging the module inventory. Current modules stay in the review copy. A duplicate or invented name still stops staging. The repair changes one installer function, focused public checks, and the changelog.

## Source proposal

The Maintainer accepted the [retired-module staging proposal](../proposals/archive/2026-11-24-codex-stage-retired-modules.md) with focused verification in `0063b786`.

## Scope

In `install/_scaffold/upgrade.py`, validate the original roster in `_render_review_inventory`, including uniqueness and catalog membership with exactly those two historical exceptions. Omit both names only from the roster passed to the current renderer. Keep the absent/null fallback, renderer verification, lockfile bytes, raw stage roster, apply checks and destination checks.

**Reuse.** A search for `fold-back-ledger`, `lifecycle-metrics` and `_render_review_inventory` found their existing retirement records, the current catalog, and a single local staging renderer. Extend that guard and reuse the review-inventory cases in `tests/test_upgrade.py`.

### Documentation / doctrine surface

Add one descriptive changelog entry. Existing upgrade and signing procedure remains in its current home.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Accept the two retired names in the inventory review, then verify and review the change | None | `install/_scaffold/upgrade.py`, `tests/test_upgrade.py`, `CHANGELOG.md` |

## Acceptance criteria

- A supported old roster with both retired names and a current module stages successfully. Its review copy includes the current entry and omits both retired names. The installed inventory and lockfile retain their bytes, and staging keeps the original roster for apply.
- An invented name alone or mixed with both retired names, duplicate retired names, and a changed historical renderer still return exit 2 and leave no usable stage.

## Scope delta

**Scope delta**: preserved.

## Verification

Run once on canonical Python the `TestInitLock` cases `test_review_inventory_renders_selected_roster_from_current_source`, `test_unknown_inventory_member_refuses_stage` and `test_changed_historical_renderer_refuses_and_cleans_stage`, selecting just the added old-roster success parameter and the three refusal inputs where applicable. Run the changelog prose gates. Diagnose the changed `_render_review_inventory` fingerprint with the read-only AST baseline procedure in `release/AST_BASELINE_RUNBOOK.md`. Step 2 owns the reviewed authority update. The whole suite runs at certification.

## Plan review -- GPT-6.1 Terra -- 2026-11-24

```
Reviewed commit: 1d41181937d19ad8d15c469fc63a3dc5edb85342
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The plan restores review staging for the two retired names while preserving the original record and refusing invented or duplicate names.

**Foundations**

1. **Should this happen as framed?** Yes. Scope validates the original roster before filtering and retains the null fallback; acceptance and verification carry the accepted success, refusal, preservation and renderer checks. The existing call uses the fallback and validates before stage creation (`install/_scaffold/upgrade.py:495`, `:1537`).
2. **Best alternative.** Extend the existing inventory guard and public cases: the renderer search found one staging entry point and the existing current renderer, so a separate registry or path adds burden (`install/_scaffold/upgrade.py:495`, `install/_scaffold/install.py:1578`).
3. **What would show it wrong.** A mixed invented name or duplicate stages, a current entry disappears, original bytes or stage roster change, or an altered renderer stages. The named public cases provide the fixtures to extend (`tests/test_upgrade.py:1585`, `:1732`, `:1779`); the plan also calls for read-only AST diagnosis (`release/AST_BASELINE_RUNBOOK.md:43`).

**Coverage and limits**: Compared the committed plan with the accepted proposal, read the named paths and cases, and repeated the reuse search plus a renderer search with positive matches. No tests, implementation, AST diagnosis or Security Review were performed; actual behavior after implementation remains unverified.
