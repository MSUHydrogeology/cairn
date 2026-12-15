# Plan: Check a synthetic water budget

**Source proposal**: ../../proposals/archive/0001-add-mass-balance-invariant-test.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-05-28
**Reviews**: plan usual 5b9e0d3a4 (Reviewer, 2026-05-28); code usual 7c2f8e1d6 (Reviewer, 2026-05-29)
**Rules that apply**: bright lines only

## Build summary

Check that a synthetic monthly water budget closes and report its residual.

> This entire record is illustrative, including its reviews and archive, and its commit IDs are placeholders. It is not proof that these events occurred or that a scientific model is valid.

## What exists

`water_budget.py` computes residuals (`compute_residual`, `compute_residuals`), writes them (`write_residuals_csv`) and runs from the command line (`main`). `data/water_budget_2025.csv` is a synthetic input that balances by construction. Nothing tests that the budget closes. The tests call these functions directly; no new program function is needed.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `water_budget.main` | Extends the existing entry: after writing the residuals, returns 2 when any row reaches `RESIDUAL_TOL_MM`, so a script can stop on an unbalanced input. |

## The work

1. `water_budget.py`: `main` returns 0 below the tolerance and 2 at or above it, and its `Promises:` block says so.
2. `test_water_budget.py`: the four checks the proposal lists, the two sentinel rows, and a run of the command line on `data/unbalanced.csv`.
3. `data/unbalanced.csv`: synthetic rows that miss closure by more than the tolerance.

No doctrine surface.

## Scope check

The same as the proposal.

## Shown working

- `test_residual_formula_signs_match_doctrine` is the independent scientific check: its expected values come from hand arithmetic on rows with known answers, not from the code. Flipping the sign of evapotranspiration must make it fail.
- `test_hand_calculated_row_through_cli`: the row P=100, ET=30, runoff=20, recharge=40 and storage change=10 gives `100 - 30 - 20 - 40 - 10 = 0 mm/month` by hand, through the command line.
- `test_unbalanced_rows_exceed_tolerance` and `test_cli_rejects_unbalanced_input` show the check can fail.

Run `python -m pytest test_water_budget.py`. Closure on synthetic data is not model validation.

## Review outcomes

1. Taken, plan review 1: Shown working sends the hand-calculated row through the command line, so the check reaches `main`, not only `compute_residual`.
2. Taken, code review 1: `main`'s `Promises:` block says it returns 1 without writing when the input has no rows; the code did this without saying so.

## Implementation closeout -- Agent -- 2026-05-29

It works. Commits `2e7a9c4f1` (program and data) and `9f3b6d2a8` (tests) landed the work, and `6d0a5b8e2` answered the code review. `python -m pytest test_water_budget.py` passed every check; `python water_budget.py` exited 0 and the unbalanced input exited 2. With the evapotranspiration sign flipped, `test_residual_formula_signs_match_doctrine` failed, as the proposal requires.

Remaining: a tolerance for real observations needs a measurement-error analysis. Home: the [handoff](../../../handoff.md).
