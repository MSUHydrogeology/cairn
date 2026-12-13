# Solve the MATLAB reference copy with plain backslash

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md)

## Decision summary

Accepted at light tier, with the Response, and implemented in `d60e3a911`. The MATLAB reference copy builds its sparse tridiagonal matrix once and solves each time step with `A \ b`, in place of a stored `decomposition(..., 'chol', 'CheckCondition', false)` object. Measured on this Mac, a whole large-case solve takes 0.79 ms instead of 1.17 ms, and heads change by at most 1.2e−12 m.

Proposed paths: `reference-model/matlab/src/groundwater_solve.m`.

## Context

The idiomatic-copies proposal (`dev/proposals/archive/2026-12-13-claude-idiomatic-reference-copies.md`) left MATLAB's solver as it was. The Maintainer then asked whether the MATLAB copy's solver is already the fastest.

On 2026-12-13 I timed five variants of `reference-model/matlab/src/groundwater_solve.m` in scratch copies, each solving the two benchmark cases in `reference-model/cases/benchmark.json`. Each variant ran 10 warm-up solves and then 60 timed solves, one variant after another, with no other test run on the Mac (MATLAB R2026a, Apple M4 Pro). The table gives median whole-solve times:

| Solver | Large (512 cells, 128 steps) | Small (128 cells, 32 steps) |
|---|---|---|
| Current: `decomposition(A,'chol','CheckCondition',false)` | 1.17 ms | 1.10 ms |
| `decomposition(A,'banded','CheckCondition',false)` | 0.62 ms | 0.51 ms |
| `decomposition(A)` | 0.64 ms | 0.70 ms |
| `A \ b` each step | 0.79 ms | 0.53 ms |
| `chol` once, two triangular solves | 1.44 ms | 0.46 ms |

The largest head difference from the current solver was 1.2e−12 m (large case) and 1.6e−14 m (small case). `SPEC.md` line 28 allows 1e−9 m between copies.

The Maintainer chose, in chat on 2026-12-13: "I like A\b better, that's classic MATLAB".

## Proposal

In `groundwater_solve.m`:
- Line 61 keeps the sparse matrix, `system = spdiags(diagonal, 0, n, n) + upper + upper.';`.
- The comment on line 60 about skipping the condition estimate goes, since nothing skips it now.
- Line 88's `system \ (...)` is unchanged; `\` now solves with the sparse matrix each step.

## Rationale

`A \ b` is how a MATLAB user solves a linear system. MATLAB's sparse backslash detects the tridiagonal structure and solves it with a banded LAPACK routine, so the copy is both more familiar and faster than now. The two `decomposition` variants are slightly faster on the large case, but they add an object and a type choice a reader must understand.

## Alternatives considered

`decomposition(A)` or `decomposition(A,'banded')`: faster by 0.15 to 0.17 ms on the large case, but less plain. Keeping the current solver: the slowest of the five on the large case.

## Documentation / doctrine surface

None. No README or `SPEC.md` text names the MATLAB solver.

## Evidence / verification plan

- The MATLAB copy's 5 test files run once through the reference CLI on this Mac.
- The MATLAB benchmark runs once, with no other test run active, and its median is recorded beside 1.17 ms.
- Heads from the demo case are compared once with Python's within the `SPEC.md` line 28 limits.

## Signals the change is wrong

A MATLAB test or the agreement check fails, or the large-case median is not below the current 1.17 ms.

## Review -- Claude (independent Proposal Reviewer) -- 2026-12-13

**Tier**: light

The proposal replaces the stored Cholesky `decomposition` in the MATLAB copy with `A \ b` each step, for plainness and speed. I read commit `ed12e6530`: `groundwater_solve.m`, `groundwater_benchmark.m`, `reference-model/SPEC.md` lines 28 and 90, the MATLAB README, and the archived idiomatic-pass plan. I ran one MATLAB R2026a probe: a 512-cell matrix built as on lines 56 to 61, solved with `spparms('spumoni',2)`. I did not repeat the timings, the tests or the head comparison.

**Finding 1:** The evidence plan and the last signal compare the repository benchmark's median with 1.17 ms. That benchmark uses 1 warm-up and 5 timed solves (`groundwater_benchmark.m` line 11); 1.17 ms came from a 10-warm-up, 60-solve scratch harness. With the current solver, the repository benchmark gave a 2.14 ms large-case median (`dev/plans/archive/2026-12-09-reference-model-idiomatic-pass.md` line 149). So the signal could fire from the harness, not the solver. Replace "and its median is recorded beside 1.17 ms" with "and its large-case median is recorded beside 2.14 ms, the last median from the same benchmark (archived idiomatic-pass plan, line 149)". In the signals, replace "the current 1.17 ms" with "that 2.14 ms".

**Finding 2:** The Rationale says backslash solves "with a banded LAPACK routine". The probe printed "is it ok to solve real tridiagonal A without pivoting? yes", MATLAB's tridiagonal path. Replace the sentence's second clause with "MATLAB's sparse backslash recognises the tridiagonal matrix and solves it without pivoting (`spparms('spumoni',2)` on R2026a)".

The factorization moves out of the setup phase, so later setup and step phase medians are not comparable with earlier ones; the README's phase description stays true.

**Foundations:**

1. **Should this happen as framed?** Yes. The Maintainer chose `A \ b`, heads stay well inside the 1e−9 m limit, and one file changes.
2. **How does it fit the project?** It matches the idiomatic-copies aim. No text names the MATLAB solver; `CHANGELOG.md` line 15 does not list it.
3. **Best alternative.** `decomposition(A,'banded')`, about 0.17 ms faster on the large case, at the cost of an object.
4. **What would show it wrong?** A failing MATLAB test, a demo head beyond 1e−9 m from Python's, or a large-case benchmark median not below 2.14 ms.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

Both findings are accepted; where this Response and the body differ, this Response governs.

1. **Baseline.** Accepted, with a different figure. I did not find 2.14 ms at the cited line 149 of `dev/plans/archive/2026-12-09-reference-model-idiomatic-pass.md`. The latest median from the same repository benchmark with the current solver is 2.2 ms for the large case (`dev/proposals/archive/2026-12-13-claude-idiomatic-reference-copies.md` line 222, measured today after MATLAB returned to arrays). So the evidence plan reads "its large-case median is recorded beside 2.2 ms, the last median from the same benchmark", and the last signal reads "the large-case median is not below that 2.2 ms". The 60-solve figures in Context stay as the reason for the choice.
2. **Rationale.** Accepted: MATLAB's sparse backslash recognises the tridiagonal matrix and solves it without pivoting (`spparms('spumoni',2)` on R2026a), not through a banded LAPACK routine.

The review's note stands: the factorization leaves the setup phase, so setup and step phase medians after this change are not comparable with earlier ones.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the Response. The Maintainer wrote, in chat, while the review was under way:

> "I accept the backslash proposal when it's ready. Then go ahead and implement--and then run the benchmark of all 10 languages."

The review asked for two wording corrections and changed nothing the proposal does.

## Implementation and verification -- Claude Opus 5.5 (author) -- 2026-12-13

`d60e3a911` replaces the stored `decomposition` with the sparse matrix itself, so line 88's `system \ (...)` solves with `A \ b` each step, and removes the condition-estimate comment. Every check below ran once on this Mac (Apple M4 Pro, MATLAB R2026a) at `d60e3a911`.

- **Tests.** `python reference-model/reference_cli.py matlab test`: "ran 5 test file(s): 5 passed, 0 skipped, 0 failed".
- **Agreement.** `reference_cli.py --case demo.json run` for Python and MATLAB, then a scratch comparison of the two output folders: `heads.csv` 128 rows, largest head difference 2.2e−16 m (limit 1e−9 m); `budget.csv` 128 rows, largest rate difference 5.3e−15 m²/day (limit 1e−8); steps equal.
- **Benchmark.** `reference_cli.py --all benchmark`, every copy one after another, with no other test run on the Mac. MATLAB's large-case median is 1.48 ms (setup 0.37, steps 1.00, balance 0.04 ms), below the 2.2 ms baseline the Response names; small case 1.54 ms. The other copies' large-case medians: C 0.244, C++ 0.242, Fortran 0.299, Julia 0.343, Rust 0.591, Python 0.621, JavaScript 0.659, Java 0.750 and R 3.05 ms.

Findings: Review findings 1 and 2: `accept` (wording, applied in the Response). Departures: none. Remaining: none. Open questions: none.

Status: ready to archive.
