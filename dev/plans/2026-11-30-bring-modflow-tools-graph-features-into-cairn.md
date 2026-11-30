# Plan: Bring modflow_tools' graph features into Cairn

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

Cairn's test graph will wait for a busy store lock instead of losing results, clean up after a failed write, and prune blobs only after reading the other operating systems' boards.

These are items 2 and 3 of the accepted proposal, all in `dev/tools/test_graph_run.py`. Item 4 (leaving out a file whose own skip mark skips it here) waits for the roster plan and gets its own plan; it is fenced below. The result lets modflow_tools adopt Cairn's files unchanged.

## Source proposal

Accepted 2026-11-30, heavy tier: lock 2(a), pruning 3(a), applicability 4(a). Items 2 and 3 land first; item 4 after the roster change. Item 1 is already fixed (3d490c43).

## Scope

Surfaces: `write_board` and the code it calls in `test_graph_run.py`; `tests/test_test_graph_port.py`; `dev/rules/certifying-runs.md`. Not touched: `dev/PLANNING.md`, `_move_earlier_store` (the new lock reuses the 0-byte `writer.lock` it carries over), the roster code, `gate_manifest.json`.

**Reuse.** The lock and the reference list are ports of `_writer_lock` and `_store_blob_references` in `/Users/kendal30/Code/modflow_tools/tools/test_graph_run.py`, rewritten for Cairn's names. Search: `git grep -n -F -e flock -e "msvcrt.locking" dev/tools` finds one other file lock, in `skill_copy_receipts.py`; it writes a binding into the lock file and waits without a limit, so it does not fit (this lock never writes and gives up after 10 s). Pruning reuses `_BLOB_ID`, `_MARKDOWN_ID`, `_read_json` and `_is_plain`.

### Documentation / doctrine surface

Descriptive layer only: `dev/rules/certifying-runs.md`. No doctrine change.

## Sequence

Each chunk is one commit, by explicit paths. Nobody runs the whole graph while a chunk is edited. Interpreter: the `cairn` environment's Python 3.13.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Lock and rollback, with tests. Sonnet. | plan review | `_writer_lock`; blob rollback |
| C2 | Pruning, overlap test, `held_failure` assertion. Sonnet. | C1 | `_store_blob_references` |
| C3 | Prose, Sonnet; prose gates only. | C1, C2 | `certifying-runs.md` paragraph |
| C4 | Security Review of C1 to C3. A fresh agent on a larger model; edits nothing. | C3 | appended review |
| C5 | Closing runs. Sonnet. | C4 | results per host |

**C1.** In `write_board`: add `import contextlib`; replace the `xb` open and the lock deletion with `_writer_lock(pathStore)`, a context manager. It keeps `_store_is_plain` and `_is_plain`; refuses a lock path that is not a regular file (or absent) before opening; opens with `O_CREAT | O_RDWR`, `O_NOFOLLOW` where it exists, never `O_TRUNC`; never writes to the lock file; takes `fcntl.flock` (`msvcrt.locking` on Windows); compares the open handle with `os.lstat` of the path by `os.path.samestat` before and after waiting; retries for `_LOCK_TIMEOUT = 10.0` s; never deletes the file; failure prints `nothing recorded: ...`. `prepare` and `published` run inside it. A leftover lock file, empty or not, is reused and stays.
Rollback: `write_board` records every blob `write_blob` creates during the call, from `change` or `prepare`, sets `replaced = True` right after `os.replace`, and in `finally`, if not replaced and the store is plain, deletes those blobs, whatever the exception.
Tests in `tests/test_test_graph_port.py` (fixture `graph_root`):
- `test_a_leftover_writer_lock_does_not_block_a_write_and_stays` (0 bytes; `b"held"`).
- `test_a_writer_that_cannot_lock_in_time_records_nothing` (patch `_LOCK_TIMEOUT`; second handle holds the lock).
- `test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written` (link, dangling link, folder, FIFO, swapped during the wait; the FIFO case skips where the host has no FIFO, with that reason).
- `test_a_failed_write_removes_the_blobs_it_made` (cases `replace-refused`, `change-raises-valueerror`, `prepare-raises`, `release-record`; the last raises inside the release `record`'s `change`).
- Changed: the held-lock part of `test_newer_graph_store_is_left_intact_at_both_boundaries` is cut; the leftover-lock test above takes it over. This is a refusal-test change, so the Security Review owns it.

**C2.** Add `_MAX_PLATFORM_BOARDS = 16` and `_store_blob_references(pathStore, pathBoard, board)`. Pruning in `write_board` deletes only 40-hex regular files named by neither this board nor any other board. It strips `md-file:` and accepts `md-other:` as `_MARKDOWN_ID` does. An unreadable board, a link, more than 16 boards, or an id that is not 40-hex means no pruning, and one stderr line says so.
Tests: `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup`, ported from modflow_tools' `test_test_board_run_cli.py` (in its `tests/integration/` folder; `blobs=` becomes `prepare=`), cases `same-board`, `separate-boards`, `rollback`; `test_pruning_is_declined_with_one_stderr_line` (unreadable board, 17 boards, bad id). In `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history` add `assert runner._positive_block_reason({"state": "stale", "held_failure": 2}, 1, 0, 12) == "kept newer applicable failure"`.

**C3.** After the paragraph in `certifying-runs.md` ending "which a shallow checkout may omit.", add by exact insertion: "The graph's writer lock waits up to 10 seconds, then records nothing. It does not serialise two operating systems that share one `.git` folder, because their locks cannot see each other, so pruning narrows that race but does not close it. An older graph writer that creates and deletes the lock file defeats the lock for as long as it runs, and checkouts from before commit c9505cd7 take no lock; keep one graph version per store." Prose gates: `claim_check` one file at a time (capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

**C4.** Reads the committed diff against S1 and S2 of the proposal and plants each case with its check removed: the lock-path cases, the swap during the wait, and a prune that touches a link.

**C5.** Plain `pytest` on `tests/test_test_graph_port.py` on the Mac, recorded with command and result (the runner cannot check itself). Then `python -B dev/tools/test_graph.py coverage BASE HEAD` and `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>` on the Mac; a list over ten files needs the Maintainer's approval of the exact files first. Linux and Windows are not reachable from this session: a board wait (owner: the Maintainer-side session) syncs the checkout to each VM, runs the lock tests there and reports; those hosts stay unpassed until it does. It is not a condition of finishing.

## Acceptance criteria

- **C1.** A second writer waits and then records; one that cannot lock in 10 s records nothing and says so; no lock file is ever written, truncated or deleted; a failed write leaves no blob it made. `test_a_failed_write_removes_the_blobs_it_made` and `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup` fail on today's code (run once, unchanged, before and after).
- **C2.** Blobs named by another board survive a prune; a doubt prunes nothing and prints one line; the `held_failure` assertion passes.
- **C3.** The paragraph is present; the four prose gates exit 0.
- **C4.** One appended record, `**Obligation**: Internal Security Review`, ACCEPT, or findings fixed.
- **C5.** Results recorded per host; Linux and Windows named as waiting.

No new permanent test beyond those named; each fails if its rule is removed.

## Fenced: plan 2, item 4 (not a chunk of this plan)

Plan 2 opens only when the fold-the-roster plan (`2026-11-30-fold-the-tier-roster-into-the-graph.md`) is complete, because item 4 rewrites what that plan replaces (`_tier_files`, `_ordinary_roster`). This plan finishes without it. Plan 2 will carry: `_platform_comparison`, `_plain_platform_imports`, `_excluded_on_platform`, `_platform_companions`, `_applicable_paths`, reusing `_pytest_settings` and `_setting_args`.
- Recognizer: only a docstring, `from __future__` and plain imports may come before `pytestmark`; a module naming `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` stays listed. Both planted files are tests.
- Precedence: the roster alone decides unless `ordinaryPlatform` is None. The new config key is set only after the release-candidate branch, so release paths never see it. A test shows a release-required left-out file still as a gap. `certify` lists the left-out paths.
- `test_graph_run.py` imports nothing Cairn-only, so modflow_tools can adopt it unchanged.

## Scope delta

**Scope delta**: preserved
Item 4: **disposition**: defer. The proposal says "item 4 lands second, written once against the new module"; the Decision accepted "items 2 and 3 landing first and item 4 after the roster change". Board row (owner: the Maintainer-side session): open plan 2 after the roster plan completes.

## Verification

**Changed promises.** The store's writer lock, failed-write cleanup and pruning (owner: `test_graph_run.py` docstrings, updated in C1 and C2), and the paragraph in `certifying-runs.md`.

**Signing list.** The graph tool files are not in the signed gate manifest today, but the next signing's glob pins every non-test `dev/tools/*.py` file. So `dev/tools/test_graph_run.py` joins the Maintainer's step 2 signing in effect (the roster plan edits it too). This plan edits no manifest. Not pinned, no action: `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`. Test functions added: the six named above; one assertion added; the held-lock part cut.

**Board waits (owner: the Maintainer-side session).** Linux and Windows results (C5); the step 2 signing; plan 2.

**Not checked.** No Windows run, network folder or Linux run; I ran nothing while writing this plan. Cross-system locking is stated as a limit, not tested.

## Plan review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: f78cf760a9c901a070ef6e26d3b61f65aff13217
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Plan 1 turns a lock that loses results and a prune that ignores other boards into modflow_tools' safer versions, adds the missing rollback, and queues item 4 behind the roster plan.

**Foundations**

1. **Should this happen as framed?** Yes, in this order and size. Every name the plan cites exists (`_WRITER_LOCK`, `_BLOB_ID`, `_MARKDOWN_ID`, `_move_earlier_store`, `write_blob`, four blob call sites, the three named tests; modflow_tools' `_writer_lock`, `_store_blob_references`, `_MAX_PLATFORM_BOARDS` and overlapping-writers test). Four chunks lack design (findings 1 to 4).
2. **Best alternative.** Keep the fence but cut it to a pointer; list closing runs before the review; run them in a clean detached worktree (findings 6, 7).
3. **What would show it wrong?** A `ValueError` swallowed by the new lock wrapper, or a failed write that leaves a blob made inside `change`.

**Findings**

1. **Blocking. How blobs are recorded is undesigned.** `write_blob` (`dev/tools/test_graph_run.py:603`) returns True for new and existing blobs, and its callers (934, 2243, 3049, 3054) are closures that cannot see a list in `write_board`. modflow_tools' `madeBlobs` works only because its `write_board` writes the blobs itself (`wasMissing`). Exact words for C1: "`write_blob` appends the path it creates (absent before) to the module list `_BLOBS_MADE` when that is a list. `write_board` sets it to `[]` after it holds the lock and to `None` in `finally`, before releasing the lock." The overlapping-writers test runs two threads, so setting it inside the lock matters.
2. **Blocking. What escapes `write_board` is undecided.** Callers catch `ValueError` from `change` (2121, 2147; `reserve` raises it at 2140). modflow_tools wraps the lock in `except (OSError, ValueError)`; copying that swallows them. Exact words: "`_writer_lock` raises only `OSError`; `write_board` prints `nothing recorded:` for it and lets a `ValueError` from `change` or `prepare` propagate after rollback." Case `change-raises-valueerror` then asserts `pytest.raises(ValueError)` and no blob. The `release-record` case needs no release candidate: line 2243 runs in every `run`, so patch `merge_run` to raise after that loop.
3. **Blocking. C1's criterion cannot be met.** It names `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup`, but its `separate-boards` case needs C2's other-board read (without it board B prunes board A's blob). Move that test to C2's criterion.
4. **Blocking. The "not moving" evidence is not carried.** The Decision says the plan carries it; the plan holds only the new assertion. Add to Verification: "`_protect_named_results`: `test_unnamed_pass_cannot_displace_a_newer_failure` (`tests/test_test_graph_port.py:1133`), `test_an_evicted_guard_failure_cannot_restore_an_older_pass` (1209), `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history` (1244) plus the new assertion; C5 reruns them. Link reporting: the proposal's 2026-11-30 probe (macOS, Python 3.12.9), not rerun." I ran those three, the newer-store test and the assertion's call: 5 passed; it returns `kept newer applicable failure`.
5. **Non-blocking. Smaller design gaps.** Name `_stat_regular` (1286) for the file-kind check; say `os.lstat`, since modflow_tools' `_writer_lock` uses `pathLock.stat()` twice (740, 763). Define "unreadable board": `_read_json` gives None, format outside `_READ_FORMATS`, snapshots over `_MAX_SNAPSHOTS` or paths over `_MAX_PATHS` (modflow_tools 903 to 927). `md-other:<hex>` is valid and names no blob (`test_graph.py:515`); `md-file:` is stripped. "Swapped during the wait" needs a patched `time.sleep`.
6. **Non-blocking. The fence is allowed but too long.** Five rows meet the cap, the plan does not wait on plan 2, and a later plan 2 fits "queue with source, owner and restart condition". But the recognizer and precedence words already sit in the accepted proposal and C4 does not cover them; point there instead (about 130 words saved; the plan is 1,398 against 1,000). Define "complete" as finished per "Plans and records", not archived, and give plan 2 its own board row before this plan archives (row 43 of `dev/PLANNING.md` is shared).
7. **Non-blocking. Sequence and closing runs.** The roster plan puts its Security Review last; here C4 sits before the runs, and no ordinary code review appears. Run first, then review. Yes, C5 should run in a clean detached worktree at the reviewed commit (`git worktree add --detach <path outside the repo> <sha>`); the store is shared through the common directory and no concurrent commit can void the run (`test_graph_run.py:2176`, 2882). I did not try it. Both plans edit `test_graph_run.py`; say which commits first.
8. **Non-blocking. Signing and C3.** The signing statement holds: no graph file is in `tests/fixtures/gate_manifest.json`, and `tests/_gate_manifest.py:466` globs `dev/tools/*.py` with a test-file filter that looks only under `tests/`, so `test_graph_run.py` is pinned ("non-test" misleads). Add to C3: "A checkout from before this change refuses to record while the lock file exists." `git worktree list` shows many older ones. `skill_copy_receipts.py` limits Windows waits to about 10 s; "without a limit" is POSIX only.
9. **Non-blocking. Plain language.** Define blob, board and store once; replace "S1 and S2" in C4 with the cases.

**Not covered.** No Windows or Linux run; `msvcrt.locking` is unread. I did not run the ported test or the detached-worktree step. `prepare` clears the old recipe (3057) before the replace and rollback does not restore it: existing, not a blob. This pass runs over 300 words because the brief asked six questions.
