# Plan: Extend the project-root layout check

**Source proposal**: [Project-root check extension](../proposals/archive/2026-12-03-codex-extend-project-root-check.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Extend the existing check for three forms of directory-depth counting and replace fragile lookups where an existing root is available.

## What exists

`tests/check_cairn.py` checks installed sources for literal `parents[N]`, chained `.parent.parent`, and nested `dirname`. Tests have `tests/_repo_root.py`. Installer and release tools also have explicit roots and verified entry points.

## The work

- After the release move, inventory those three forms in tracked tests, installer files and release tools at their final paths. Audit the callers against the snapshot cited in the proposal. Separate conventional checkout lookups from file-relative operations, test fixtures and independent trust checks.
- Reuse the test helper for conventional test lookups. Carry a root already established by the calling installer or release entry into its affected code. Keep protected proofs and standalone entry behavior intact. Record necessary path-specific exceptions in the existing allowlist with their reasons rather than changing a protected trust rule.
- Extend the existing scanner and its messages to the final folders. Describe the three recognized forms in the scanner promise and local conventions. Keep any additional detection change outside this scope unless the inventory exposes a material missed case.

## Scope check

Preserves the accepted proposal. This is a check for the three documented forms and a review of existing callers.

## Shown working

Use the existing root-count fixture and `tests/test_repo_root.py` to demonstrate each detected form, one valid lookup, and the path-specific exception behavior. Run the layout check on the actual tree. Exercise one changed installer entry, one changed release entry, and the test helper from another working directory. Check corresponding standalone, staged or packaged paths when affected. Run only the named checks that prove a changed public behavior.
