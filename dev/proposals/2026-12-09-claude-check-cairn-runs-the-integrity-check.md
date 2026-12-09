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

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

**Scope**: the `git_read.py` part of `ef64f8967` (both twins, byte-identical): the new `_HOOK_INDEX_READS` form, the Windows worker request builder, and the two changed tests in `tests/security/test_git_read.py`. Read at `7628f4c40` (no later commit touches these files): `_READ_COMMANDS`, `_OLD_GIT_*`, `_HOOK_INDEX_READS`, `_argv`, `_old_form_allowed`, `_capture_process`, `_capture_windows_git`, `_windows_worker_run`, `_run_once`, `read_blobs`, `read_hook_index`; `install/SAFETY.md` lines 470 to 505; the new consumer `_staged_blob_ids` and `lock_row_warnings` in `_intent/conflict.py`. Authorized by the Maintainer: "Yes, have a Security Review of that change".

**Verdict: ACCEPT.** No findings. The change widens what the contained reader accepts by exactly one fixed form, which reads less than the two forms already allowed there, and the Windows worker still refuses anything else.

**What could now pass that failed before.** Only `read_hook_index(..., ("ls-files", "-z", "--cached", "--stage"), index_file=...)`, and a worker `hook-index` request with those four args. Both run against the same private byte copy of the hook's index as the `diff` forms. `ls-files --cached --stage` lists the index only: it reads no objects (so no lazy fetch), runs no diff driver or text filter, and does not write the index. The same tuple was already an allowed read through `run_git`, and is in `_old_form_allowed`, so the changed floor test (it no longer expects the below-2.45 refusal for this form) matches the existing rule in `install/SAFETY.md` line 479 ("index-discovery forms" are allowed before the floor). The `diff` forms keep that assertion.

**The Windows request builder.** The parent now finds the first argv item equal to `diff` or `ls-files` and skips the two inserted safety flags only for `diff`. Items before the subcommand are absolute paths and fixed `-c` strings, so neither word can match early. The parent's choice is not the trust check: the worker rebuilds the command with `_argv` and refuses any `args` not in `_HOOK_INDEX_READS` (`_windows_worker_run`), so a wrong slice fails closed.

**Planted bad input (run once, probe discarded).** A scratch repo with one staged edit, `python3 -I probe.py` against `dev/tools/git_read.py`:
- `read_hook_index` with `("ls-files","-z","--cached","--stage","--others")`, `("ls-files","-z","--others","--exclude-standard")` and the reordered `("ls-files","-z","--stage","--cached")`: each `failed unsupported-hook-index-read`.
- `_windows_worker_run` with one request (real Git snapshot, real private index copy, child launch stubbed to print its argv), changing only `args`: the allowed form reached the child as `ls-files -z --cached --stage` with `GIT_INDEX_FILE` set to the private copy; the three planted forms each `failed worker-request-invalid`.
- The allowed form through the real POSIX route returned `100644 <blob id> 0\ta.md\0`, exit 0 (Git 2.53.0).

**Also run.** `tests/security/test_git_read.py`: 84 passed, 14 skipped (Windows-only tests skipped; `test_hook_index_completes_through_the_windows_route_on_any_os` ran the new form through the worker route on this Mac). `install/verify_integrity.py --target .`: 105 files match.

**Checked and fine in the consumer.** Blob ids taken from the listing go to `read_blobs`, which accepts only 40-hex ids and re-hashes every blob against its id. A failed read, a SHA-256 repository, a gitlink or an oversized listing makes the check return `None` (no warning), and `_precommit_check_impl` catches any exception, so the lock check cannot block a commit. The lock is parsed with `json.loads`; deep nesting raises `RecursionError`, a `RuntimeError`, which is caught.

**Noted, not findings.** (1) If a future hook form names neither `diff` nor `ls-files`, the builder's `next(...)` would raise `StopIteration`, which `read_hook_index` does not catch; unreachable today because `read_hook_index` admits only listed forms. (2) The new warning prints staged path names without escaping, as the existing claim warnings already do; the names come from the committer's own staged paths and staged lock.

**Not checked.** A real Windows Git run of the worker (the stand-in ran); Git older than 2.45 on the hook route; split-index or sparse-index hook indexes (the same as for the `diff` forms).
