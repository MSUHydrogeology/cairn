# Plan: Stage upgrades from older module rosters

**Source proposal**: dev/proposals/archive/2026-11-24-codex-stage-retired-modules.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/working-agreements.md, dev/rules/planning-board.md
**In brief**: Let older installs prepare a review copy when they list two retired Cairn modules.

## Build summary

The installer will recognize `fold-back-ledger` and `lifecycle-metrics` as retired names when staging the module inventory. Current modules stay in the review copy. A duplicate or invented name still stops staging. The repair changes one installer function, focused public checks, and the changelog.

## Source proposal

The Maintainer accepted the [retired-module staging proposal](../../proposals/archive/2026-11-24-codex-stage-retired-modules.md) with focused verification in `0063b786`.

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

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 1d41181937d19ad8d15c469fc63a3dc5edb85342
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

The plan lets an older installation stage a review copy by recognizing two documented retirements, while keeping the original roster as apply evidence.

**Foundations**

1. **Should this happen as framed?** Yes. Both exceptions have retirement records. The existing lockfile shape check and absent or null fallback still apply, and validating uniqueness before filtering catches a repeated retired name (`install/_scaffold/config.py:638`, `:654`, `install/_scaffold/upgrade.py:386`, `:504`, `:1537`).
2. **Best alternative.** Extend the roster check in the existing review renderer and filter only the list passed to reconciliation. Both source verification paths and the destination guards stay in force, and apply still compares the raw stage roster with the lockfile (`install/_scaffold/upgrade.py:510`, `:580`, `:1524`, `:1551`, `:1768`, `:3711`).
3. **What would show it wrong.** An invented or duplicate name stages, an old roster reaches a changed renderer, or staging alters the installed lock or omits retired names from apply evidence. The historical renderer refusal uses a current roster, so the implementation review should trace the retired roster through the same unconditional verification (`tests/test_upgrade.py:1732`, `:1779`, `install/_scaffold/upgrade.py:521`).

The read-only AST diagnosis needs the pinned known-new manifest to compare old and live fingerprints. The runbook's baseline classification alone reports this symbol as new. The fingerprint comparison leaves the Step 2 authority update pending (`tests/fixtures/scaffold_ast_known_new.json:494`, `release/AST_BASELINE_RUNBOOK.md:94`).

**Coverage and limits**: Static review of the committed plan, accepted proposal, staging and apply path, named tests and AST procedure. Runtime behavior, the resulting fingerprint and the authority update remain unverified.

## Plan review disposition -- Codex -- 2026-11-24

Both reviews accepted. Check the existing renderer refusal once and inspect that the old roster goes through the same verification. Compare the changed function against the pinned known-new digest without writing the manifest. Elapsed and tokens unknown.

## Implementation verification -- Codex -- 2026-11-24

Commit `e406e8de`. Canonical Python 3.13.13 passed the five specified `upgrade --stage` cases in 33.61 seconds, including preservation of the raw roster and existing files. Review rendering keeps the historical source verification on the same path for both rosters. Changelog claim, link and snippet checks passed. The read-only AST comparison found one expected known-new rekey, `_render_review_inventory` (`c58cb1f6cb8bd946` to `33da0469d64b89cc`). Step 2 owns the authority update. Full certification was outside this run. Elapsed and tokens unknown.

**Benefit versus cost**: worth it -- restores the existing review workflow for older rosters. One success and two refusal cases extend existing parameterized checks, with no new installed files. The five-case run took 33.61 seconds. Revisit if another documented retirement has the same compatibility failure.

## Code review -- GPT-6.1 Terra -- 2026-11-24

```
Reviewed commit: e406e8deeee63d3d4b8c6037fe8d9688e939bd1b
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

This repair lets older rosters stage a review copy while preserving the installation record and refusing unrecognized or repeated names.

1. **Should this happen as framed?** Yes. The original list is validated before either retired name is removed; renderer verification remains unconditional, and the raw lock roster is stored in stage metadata (`install/_scaffold/upgrade.py:504`, `:514`, `:580`, `:1770`). The public success case checks the current entry, original inventory and lock bytes, and metadata (`tests/test_upgrade.py:1585`).
2. **Best alternative.** Extend the existing guard and renderer as implemented; a separate registry or editing lockfiles adds work without improving this bounded compatibility fix. The reuse search found the single staging renderer and existing retirement records (`install/_scaffold/upgrade.py:495`, `:1540`; `install/_scaffold/config.py:638`, `:654`).
3. **What would show it wrong?** A mixed invented name or duplicate staging, a missing current entry, changed original bytes, or an unverified renderer staging would falsify it. The public cases assert these outcomes; implementation verification records five passing cases (`tests/test_upgrade.py:1585`, `:1742`, `:1797`; verification above).

**Removed test coverage**: The original unknown-name input remains a parameter of the same public `upgrade --stage` refusal test, so its caller-visible fault remains checked.

**Coverage and limits**: Read the committed diff, accepted proposal, public stage and metadata paths, renderer verification and named tests. Reuse and renderer searches had positive matches; no fence or deviation reached the reviewed range. No tests were rerun, no mutation or Security Review was performed, and the AST authority update remains outside this pass.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: e406e8deeee63d3d4b8c6037fe8d9688e939bd1b
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Yes. The guard admits exactly two documented retirements alongside catalog names. It checks type, membership and uniqueness on the original list. The lock reader still accepts an absent or null list, and stage renders either as empty (`install/_scaffold/config.py:638`, `:654`; `install/_scaffold/upgrade.py:386`, `:504`, `:1540`).
2. **Best alternative.** Keep the exceptions at the review renderer. Its new list feeds only inventory reconciliation after source and marker verification. Stage still records the original roster and lock identity. Apply still checks both (`install/_scaffold/upgrade.py:514`, `:582`, `:1686`, `:1765`, `:3714`, `:3739`).
3. **What would show it wrong?** A mixed unknown name, a duplicate retirement or a differing source renderer producing a usable stage would falsify the change. The public tests check those refusals and the retired-roster success case. The historical refusal fixture uses a current roster. Both roster types that pass validation reach the same source byte comparisons before any stage directory is created (`tests/test_upgrade.py:1585`, `:1742`, `:1797`; `install/_scaffold/upgrade.py:514`, `:524`, `:1545`).

The old unknown-name test remains a parameter of the public refusal check. The reported single AST fingerprint change, `_render_review_inventory` from `c58cb1f6cb8bd946` to `33da0469d64b89cc`, matches the pinned prior fingerprint and the only changed engine function (`tests/fixtures/scaffold_ast_known_new.json:494`; implementation verification above).

**Coverage and limits**: Read the committed diff, acceptance criteria, stage and apply evidence, renderer branches, destination guards and five-case verification record. No runtime or AST checks were repeated. The authority update and certification are separate work.

## Implementation closeout -- Codex -- 2026-11-24

The ordinary and Security code reviews accepted without findings. The five focused cases and read-only fingerprint comparison complete the implementation checks. The renderer rekey remains with Step 2 signing. Full certification and signing were outside this work. No implementation follow-ups remain. Elapsed and tokens unknown.

The available meter export lacks per-plan counts.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| archive-preparation | gpt-6.2-sol | high | 90 | 7630368 | unknown |
| C1 | gpt-6.2-sol | high | 27 | 1757532.6 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
