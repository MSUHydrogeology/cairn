# The pre-commit hook checks lock rows for staged files

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Make the existing pre-commit hook (`.git/hooks/pre-commit`, which runs `dev/tools/intent.py _precommit_check`) check that every lock-tracked path staged in a commit has a matching staged lock row. A mismatch always warns and never blocks; the lock check does not read the claim check's `enforce` setting. The message names the fix: `python install/scaffold.py upgrade --target . --finalize <path>`.

## Context

Seventeen committed edits from 2026-12-08 and 2026-12-09 left their lock rows stale and nobody noticed until today. They were recorded at `9495b0dd8`. Nothing at commit time compares tracked files with `dev/.cairn/cairn-lock.yml`; `verify_integrity.py` is run by hand. `tests/check_cairn.py` does not run at commit, so it is the wrong place.

**Maintainer, 2026-12-09:** "Yes to both" (refresh the rows, and this proposal).

## Proposal

1. In `_precommit_check_impl` (`dev/tools/_intent/conflict.py`), after the claim warnings, call a new helper. For each staged path that is a `dst` in the lock, it reads that path's staged bytes (`git show :<path>`) and the staged `dev/.cairn/cairn-lock.yml`, and compares the SHA-256 with the row's `hash`. A staged lock-tracked path with no matching staged row is reported with the `--finalize <path>` command.
2. It always warns and never blocks, whatever the claim check's `enforce` setting says. No new hook and no new option.
3. **Shared tree.** Only staged paths and staged bytes are read, so another writer's unstaged edit is never looked at and cannot fail this commit.
4. **Cost.** Measured today: `install/verify_integrity.py --target .` takes 0.12 seconds for 105 recorded files. The staged check reads only the staged subset, so it is no slower.
5. **Adopters.** `intent.py` ships, so adopters who installed the hook gain the check too. They see the same message naming `upgrade --finalize <path>`; it only warns.

**What could go wrong.** A warning that people learn to ignore; a blocking version would need its own proposal. Finalizing blesses whatever is on disk, so the message says to finalize only your own paths.

## Rationale

Seventeen misses in two days show the manual step is not reliable. The hook already runs on every commit.

## Alternatives considered

- Do nothing: the 17 misses recur.
- A new hook or a `check_cairn.py` call: a second thing to install, or a gate that does not run at commit.

## Documentation / doctrine surface

`dev/tools/_intent/conflict.py` and the work-intents module page if it lists what the hook checks. No doctrine, install contract or lockfile schema change.

## Evidence / verification plan

Measured: the 0.12 seconds and 105 matching files above. After the change, in a scratch repo stage one lock-tracked file without its row (expect the warning, also under `enforce: block`), then stage both (expect silence). No new tests for prose; one small test for the helper if the intent suite already tests the hook.

## Signals the change is wrong

Warnings on commits that did refresh their rows, or the hook slowing noticeably as the lock grows.

## Review -- Claude Sonnet 5.5 (Internal proposal reviewer) -- 2026-12-09

**Tier**: light (read at `7a157bc89`; I ran `python install/verify_integrity.py --target .`, which reports 105 files match, exit 0; I read `tests/check_cairn.py` `main()` and `.git/hooks/pre-commit`; I did not edit the code or run `check_cairn.py`)

**Verdict: REVISE.** The aim is right and the cost is small, but the proposal's central claim does not hold, so the change as written would not stop the seventeen misses.

1. **`check_cairn.py` does not run on every commit.** The Rationale says "The gate already runs on every commit". The installed hook `.git/hooks/pre-commit` runs only `dev/tools/intent.py _precommit_check`. `core.hooksPath` is unset, and `git grep` finds no hook, rule or `AGENTS.md` line that calls `check_cairn.py` at commit time; `dev/rules/development-environment.md:13` mentions it only for `--layout-only`. So it runs when someone chooses to run it, the same as `verify_integrity.py` today. Adding the check there leaves the manual step in place. Fix before the Decision: either wire the lock check into a step that runs at commit (the existing `intent.py` pre-commit hook is the one place that does), or say plainly that this adds a check people must still remember, and drop "Alternatives: a separate hook ... when the existing gate can carry it", which rests on the same mistake.
2. **Entry points the new call must cover or skip.** `main()` returns early in three places (layout errors, `--layout-only`, and `if not files: return 0` for explicit non-Markdown files). Say where the lock call goes and whether it also runs when explicit `files` are named, since that mode is "scoped to those files" by its own docstring. The proposal's "after its own checks" leaves this open.
3. **Shared-tree rule needs a stated limit.** Point 4 accepts that another writer's uncommitted edit blocks my commit. With only a manual run (item 1) that is harmless; once wired to commit, it blocks every session in this shared tree while anyone's finalize is pending, and "no bypass flag" leaves no exit if the other writer is gone. Name who clears a stale row in that case.

**Checked and fine**: the 0.12 s / 105 files figure reproduces; the failure message names a real flag (`--finalize`, `install/verify_integrity.py:540`); light is the right lane (no engine or adopter surface changes); the "do nothing" alternative is correctly rejected.

**Not checked**: whether the `--finalize` command line in the message is the exact maintained spelling; the scratch-copy test in the Evidence plan.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED**, with the lock check always warning. Asked "Do you accept it as written, or with the lock check always warning?", the Maintainer answered, verbatim:

> "I honestly don't care. Pick what you think is right here"

The coordinator (Claude Opus 5.5) picked always-warn. The claim check's `enforce: block` refuses one thing: an overlap with another live session's claim. A project that turns it on for that reason should not also get lock-row refusals it never chose. The body above is edited to match.

## Implementation verification -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

**Built as written**, with one addition the proposal did not foresee. The helper `lock_row_warnings` sits in `_precommit_check_impl` (`dev/tools/_intent/conflict.py`, source `templates/modules/team-gated/_intent/conflict.py`), after the claim warnings and before the `enforce` decision, so it never reads `enforce`. Living-state rows are skipped (adopters write those files on purpose).

**Addition.** Reading staged bytes needs each staged file's blob id. `git commit <path>`, which every explicit-path commit uses, gives the hook a private index, and the contained reader allowed only the two `diff` forms there. I added one form, `ls-files -z --cached --stage`, to `_HOOK_INDEX_READS` in `git_read.py` (both twins), made the Windows worker request builder handle it, and extended two tests in `tests/security/test_git_read.py` that looped over the forms assuming `diff`. That form was already an allowed reviewed Git read.

**Measured.** `tests/test_intents.py`: 47 passed, including a new test that edits a tracked file without its row (warns, under both `warn` and `block`, for a plain commit and for `commit <path>`) and then stages both (silent). `tests/security/test_git_read.py`: 84 passed, 14 skipped. `verify_integrity.py --target .`: 105 files match after finalizing the four rows I changed.

**Not run.** Other test files; the Windows worker with a real Windows Git (only the stand-in test ran); timing on a larger lock.
