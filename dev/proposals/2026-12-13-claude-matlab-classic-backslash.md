# Solve the MATLAB reference copy with plain backslash

**Author**: Claude
**Status**: proposed
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../rules/testing.md)

## Decision summary

Proposed at light tier. The MATLAB reference copy builds its sparse tridiagonal matrix once and solves each time step with `A \ b`, in place of a stored `decomposition(..., 'chol', 'CheckCondition', false)` object. Measured on this Mac, a whole large-case solve takes 0.79 ms instead of 1.17 ms, and heads change by at most 1.2e−12 m.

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
