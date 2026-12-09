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

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: light (read at `7a157bc89`; I ran `python install/verify_integrity.py --target .`, which reports 105 files match, exit 0; I read `tests/check_cairn.py` `main()` and `.git/hooks/pre-commit`; I did not edit the code or run `check_cairn.py`)

**Verdict: REVISE.** The aim is right and the cost is small, but the proposal's central claim does not hold, so the change as written would not stop the seventeen misses.

1. **`check_cairn.py` does not run on every commit.** The Rationale says "The gate already runs on every commit". The installed hook `.git/hooks/pre-commit` runs only `dev/tools/intent.py _precommit_check`. `core.hooksPath` is unset, and `git grep` finds no hook, rule or `AGENTS.md` line that calls `check_cairn.py` at commit time; `dev/rules/development-environment.md:13` mentions it only for `--layout-only`. So it runs when someone chooses to run it, the same as `verify_integrity.py` today. Adding the check there leaves the manual step in place. Fix before the Decision: either wire the lock check into a step that runs at commit (the existing `intent.py` pre-commit hook is the one place that does), or say plainly that this adds a check people must still remember, and drop "Alternatives: a separate hook ... when the existing gate can carry it", which rests on the same mistake.
2. **Entry points the new call must cover or skip.** `main()` returns early in three places (layout errors, `--layout-only`, and `if not files: return 0` for explicit non-Markdown files). Say where the lock call goes and whether it also runs when explicit `files` are named, since that mode is "scoped to those files" by its own docstring. The proposal's "after its own checks" leaves this open.
3. **Shared-tree rule needs a stated limit.** Point 4 accepts that another writer's uncommitted edit blocks my commit. With only a manual run (item 1) that is harmless; once wired to commit, it blocks every session in this shared tree while anyone's finalize is pending, and "no bypass flag" leaves no exit if the other writer is gone. Name who clears a stale row in that case.

**Checked and fine**: the 0.12 s / 105 files figure reproduces; the failure message names a real flag (`--finalize`, `install/verify_integrity.py:540`); light is the right lane (no engine or adopter surface changes); the "do nothing" alternative is correctly rejected.

**Not checked**: whether the `--finalize` command line in the message is the exact maintained spelling; the scratch-copy test in the Evidence plan.
