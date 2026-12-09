# `check_cairn.py` runs the lock integrity check

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Make `tests/check_cairn.py`, Cairn's pre-commit prose gate, also run `install/verify_integrity.py --target .`, so a commit that edits a lock-tracked file without refreshing its lock row fails before it lands. The failure names the fix: `python install/scaffold.py upgrade --target . --finalize <path>`. Adopters are unaffected.

## Context

Seventeen committed edits from 2026-12-08 and 2026-12-09 left their lock rows stale and nobody noticed until today. They were recorded at `9495b0dd8`. Nothing in the commit path compares tracked files with `dev/.cairn/cairn-lock.yml`; `verify_integrity.py` is run by hand.

**Maintainer, 2026-12-09:** "Yes to both" (refresh the rows, and this proposal).

## Proposal

1. `check_cairn.py` calls `verify_integrity.py --target <root>` after its own checks and fails (exit 1) if it reports a mismatch. The message prints the mismatched paths and the `--finalize <path>` command.
2. **Cost.** Measured today: 0.12 seconds for 105 recorded files (`time python install/verify_integrity.py --target .`). Negligible beside the existing checks.
3. **Adopters.** No change. `check_cairn.py` is Cairn's own gate and is not installed; adopters already get `verify_integrity.py` and their own check is untouched.
4. **Shared tree.** The check reads files on disk, not the staged copy. Another writer's uncommitted edit to a lock-tracked file therefore fails my commit even though I did not touch it. This is accepted and the message says so: the failure lists the paths, and the fix is to finalize them, or wait for the other writer, who must refresh the row before committing anyway. No bypass flag is added. A staged-only check was rejected (see below).
5. A file legitimately edited and refreshed in the same commit passes.

**What could go wrong.** Blocked commits while a second session holds a half-finished edit to a tracked file; the cost is a short wait. Finalizing blesses whatever is on disk, so the message tells the author to finalize only their own paths.

## Rationale

Seventeen misses in two days show the manual step is not reliable. The gate already runs on every commit, and the check is nearly free.

## Alternatives considered

- Do nothing: the 17 misses recur.
- Check staged content only: needs a second reader of the lock and git index logic for a case that the on-disk check already surfaces more simply.
- A separate pre-commit hook: a second thing to install and keep, when the existing gate can carry it.

## Documentation / doctrine surface

`tests/check_cairn.py` and its docstring. No doctrine, install contract or lockfile schema change. Not a high-risk surface: the engine and installed files are untouched.

## Evidence / verification plan

Measured: runtime and "105 recorded file(s) match" above. After the change, run `python tests/check_cairn.py` on a clean tree (expect 0), and on a scratch copy with one tracked file edited without finalizing (expect 1 and the fix command). No new tests: this is a prose-gate wiring change.

## Signals the change is wrong

Commits blocked often by another writer's edits, or the check slowing noticeably as the lock grows.
