# Plan: Bring modflow_tools' graph features into Cairn

**Source proposal**: [accepted proposal](../proposals/archive/2026-11-30-claude-bring-modflow-tools-graph-features-into-cairn.md)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Build summary

Cairn's test graph will wait for a busy store lock instead of losing results, clean up after a failed write, and prune blobs only after reading the other operating systems' boards.

Terms. The *store* is the folder `test-graph/` in the shared `.git` directory: one *board* (JSON test results) per operating system, and *blobs* (source copies named by Git hash). This plan is items 2 and 3 of the accepted proposal, in `dev/tools/test_graph_run.py`; item 4 is plan 2 (pointer below). modflow_tools can then adopt Cairn's files unchanged.

## Source proposal

Accepted 2026-11-30 (heavy): lock 2(a), pruning 3(a), applicability 4(a); items 2 and 3 first. Item 1 is fixed (3d490c43).

## Scope

Surfaces: `write_board` and the code it calls in `test_graph_run.py`; `tests/test_test_graph_port.py`; `dev/rules/certifying-runs.md`. Not touched: `dev/PLANNING.md`, `_move_earlier_store` (the new lock reuses the 0-byte `writer.lock` it carries over), `gate_manifest.json`.

**Reuse.** The lock and the reference list are ports of `_writer_lock` and `_store_blob_references` in `/Users/kendal30/Code/modflow_tools/tools/test_graph_run.py`, rewritten for Cairn's names. Search: `git grep -n -F -e flock -e "msvcrt.locking" dev/tools` finds one other lock, in `skill_copy_receipts.py`; it writes into the lock file and waits without a limit on POSIX (about 10 s on Windows), so it does not fit.

### Documentation / doctrine surface

Descriptive layer only (`certifying-runs.md`); no doctrine change.

## Sequence

Each chunk is one commit, by explicit paths; nobody runs the whole graph while one is edited. Interpreter: the `cairn` environment's Python 3.13. This plan and the roster plan both edit `test_graph_run.py`: this plan's C1 and C2 commit first; the roster plan starts from them (it edits `_tier_files`, far from `write_board`). Code review follows C5.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Lock and rollback, with tests. Sonnet. | plan review | `_writer_lock`; blob rollback |
| C2 | Pruning, overlap test, `held_failure` assertion. Sonnet. | C1 | `_store_blob_references` |
| C3 | Prose, Sonnet; prose gates only. | C1, C2 | `certifying-runs.md` paragraph |
| C4 | Closing runs. Sonnet. | C3 | results per host |
| C5 | Security Review of C1 to C4. A fresh agent on a larger model; edits nothing. | C4 | appended review |

**C1.** In `write_board`: add `import contextlib`; replace the `xb` open and the lock deletion with `_writer_lock(pathStore)`, a context manager. It keeps `_store_is_plain` and `_is_plain`; refuses a lock path that is neither absent nor a regular file (`_stat_regular`) before opening; opens with `O_CREAT | O_RDWR` and `O_NOFOLLOW` where it exists, never `O_TRUNC`; never writes to or deletes the lock file; takes `fcntl.flock` (`msvcrt.locking` on Windows); compares the handle with `os.lstat` of the path (not `Path.stat`) by `os.path.samestat` before waiting; after waiting, checks `_store_is_plain` and `_is_plain` again, then `samestat`; refuses when `os.fstat(fd).st_nlink != 1`; gives up after `_LOCK_TIMEOUT = 10.0` s. A leftover lock file is reused and stays. `prepare` and `published` run inside it. At C1's commit, tell the other sessions: any run from this checkout leaves `writer.lock`, and an older worktree then refuses to record until it updates.
`_writer_lock` raises only `OSError`; `write_board` prints `nothing recorded:` for it and lets a `ValueError` from `change` or `prepare` propagate after rollback (callers catch it). `_NewerBoardError` keeps its handler: `nothing recorded:` and False.
Rollback: `write_blob` appends the path it creates (absent before) to the module list `_BLOBS_MADE` when that is a list. First inside `with _writer_lock(pathStore):`, `write_board` sets `made = []` and `_BLOBS_MADE = made`. The rollback `try`/`finally` lies wholly inside that `with`; it deletes the paths in `made`, never the global, then sets `_BLOBS_MADE = None`. `write_blob` appends right after its own `os.replace` succeeds, never on its `except OSError` path. `write_board` sets `replaced = True` right after its `os.replace`; the `finally` deletes the paths in `made` only if not replaced and the store is plain, whatever the exception.
Tests in `tests/test_test_graph_port.py` (fixture `graph_root`):
- `test_a_leftover_writer_lock_does_not_block_a_write_and_stays` (0 bytes; `b"held"`).
- `test_a_writer_that_cannot_lock_in_time_records_nothing` (patch `_LOCK_TIMEOUT`; a second handle holds the lock). With a `"1" * 40` blob present and a `prepare` that would write a new blob, `write_board` returns False, `err` holds `nothing recorded`, no board file exists, the blob folder lists only `"1" * 40`, and the lock file's bytes are unchanged.
- `test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written` (link, dangling link, folder, FIFO, and a swap during the wait made by a patched `time.sleep`; the dangling-link case asserts that no target file appears; the FIFO case skips where the host has none, with that reason).
- `test_a_failed_write_removes_the_blobs_it_made` (cases `replace-refused`, `change-raises-valueerror` with `pytest.raises(ValueError)`, `prepare-raises`, `release-record`: patch `merge_run` to raise after the blob loop in `record`'s `change`, which every `run` reaches, so no release candidate is needed).
- Changed: the held-lock part of `test_newer_graph_store_is_left_intact_at_both_boundaries` is cut; the leftover-lock test takes it over. A refusal test changes, so the Security Review owns it.

**C2.** Add `_MAX_PLATFORM_BOARDS = 16` and `_store_blob_references(pathStore, pathBoard, board)`. Pruning in `write_board` deletes only 40-hex regular files named by neither this board nor any other platform's board. It strips `md-file:` and `md-other:` and counts the hex of both. Other boards are not passed to `_valid_board`; every id in their snapshots counts. No pruning, and one stderr line, when any other board is unreadable (`_read_json` gives None, `format` outside `_READ_FORMATS`, snapshots over `_MAX_SNAPSHOTS`, or paths over `_MAX_PATHS`), is a link, there are over 16 boards, or an id is not 40-hex.
Tests: `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup`, ported from modflow_tools' `test_test_board_run_cli.py` (in its `tests/integration/` folder; `blobs=` becomes `prepare=`; it runs two threads, so `_BLOBS_MADE` is set inside the lock), cases `same-board`, `separate-boards`, `rollback`; `test_pruning_is_declined_with_one_stderr_line` (unreadable board, 17 boards, bad id). In `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history` add `assert runner._positive_block_reason({"state": "stale", "held_failure": 2}, 1, 0, 12) == "kept newer applicable failure"`.

**C3.** After the paragraph in `certifying-runs.md` ending "which a shallow checkout may omit.", insert exactly: "The graph's writer lock waits up to 10 seconds, then records nothing. It does not serialise two operating systems that share one `.git` folder, because their locks cannot see each other, so pruning and rollback narrow that race but do not close it. An older graph writer that creates and deletes the lock file defeats the lock for as long as it runs; a checkout from before this change refuses to record while the lock file exists, and one from before commit c9505cd7 takes no lock. Keep one graph version per store." Gates: `claim_check` (one file, capture the exit code), `link_check.py`, `sync_doc_snippets.py --check`, `content_scan.py`.

**C4.** From a clean detached worktree outside the repo at the C3 commit (`git worktree add --detach <path> <sha>`; the store is shared through the git common directory, and changed tracked files void a run): plain `pytest` on `tests/test_test_graph_port.py` (the runner cannot check itself), recording command and result; then `python -B dev/tools/test_graph.py coverage BASE HEAD` (BASE: the commit before C1) and `python -B dev/tools/test_graph_run.py run --cross-platform --files <list>`; over ten files needs the Maintainer's approval of the exact files first. Linux and Windows are not reachable here: a board wait (owner: the Maintainer-side session) syncs the checkout to each VM, runs the lock tests and reports; those hosts stay unpassed until then, and it does not hold up finishing. Remove the worktree afterwards.

**C5.** If C5 changes code, rerun C4 at the fixed commit; earlier results do not count. Plants each case with its check removed: lock path as link, dangling link, FIFO, folder; swap during the wait; a prune meeting a link; an unreadable other board; rollback meeting a blob that existed before.

## Acceptance criteria

- **C1.** A second writer waits and then records; one that cannot lock in 10 s records nothing and says so; the lock file is never written, truncated or deleted; a `ValueError` from `change` reaches the caller; a failed write leaves no blob it made, and `test_a_failed_write_removes_the_blobs_it_made` fails on today's code.
- **C2.** `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup` passes (it fails on today's code); a doubt prunes nothing and prints one line; the `held_failure` assertion passes.
- **C3.** The paragraph is present; the four prose gates exit 0.
- **C4.** Results recorded per host; Linux and Windows named as waiting.
- **C5.** One appended record, `**Obligation**: Internal Security Review`, ACCEPT, or findings fixed.


## Plan 2 (item 4): pointer, not a chunk

Item 4 (leaving out a test file whose own skip mark skips it here) keeps the accepted proposal's words, recognizer and precedence rule. It opens when the roster plan (`2026-11-30-fold-the-tier-roster-into-the-graph.md`) is finished as "Plans and records" defines (not archived), because it rewrites what that plan replaces. This plan finishes without it; the Maintainer-side session adds plan 2's board row first.

## Scope delta

**Scope delta**: preserved
Item 4: **disposition**: defer. The proposal says "item 4 lands second, written once against the new module"; the Decision accepted "items 2 and 3 landing first and item 4 after the roster change".

## Verification

**Changed promises.** Lock, cleanup and pruning (owner: `test_graph_run.py` docstrings, updated in C1 and C2); the `certifying-runs.md` paragraph.

**Evidence for what does not move (the Decision's condition).** `_protect_named_results`: `test_unnamed_pass_cannot_displace_a_newer_failure` (`tests/test_test_graph_port.py:1133`), `test_an_evicted_guard_failure_cannot_restore_an_older_pass` (1209) and `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history` (1244) plus the new assertion; C4 reruns them. Link reporting: the proposal's 2026-11-30 probe (macOS, Python 3.12.9), not rerun.

**Signing list.** No graph file is in the signed gate manifest today, but the next signing's glob (`tests/_gate_manifest.py:466`) pins every `dev/tools/*.py` file outside `tests/`. So `dev/tools/test_graph_run.py` joins the Maintainer's step 2 signing in effect (the roster plan edits it too). This plan edits no manifest. Not pinned: `tests/test_test_graph_port.py`, `dev/rules/certifying-runs.md`. Added: six test functions and one assertion; cut: the held-lock part.

**Board waits (owner: the Maintainer-side session).** Linux and Windows results (C4); the step 2 signing; plan 2's row.

**Not checked.** No Windows, network-folder or Linux run; nothing run while writing this plan.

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

## Response -- Claude Sonnet 5.5 (author) -- 2026-11-30

All nine findings are fixed in place (Build summary through Verification); none rejected or deferred. The operative text is now about 1,450 words against the 1,300 asked: findings 1 to 4, 5 and 9 added about 250, and I cut about 150 elsewhere.

1. **Blocking, fixed.** C1 uses the reviewer's words: `write_blob` appends new blobs to the module list `_BLOBS_MADE`; `write_board` sets it to `[]` after taking the lock and `None` in `finally`. C2 notes the two-thread test sets it inside the lock.
2. **Blocking, fixed.** `_writer_lock` raises only `OSError`; a `ValueError` from `change` or `prepare` propagates after rollback. Case `change-raises-valueerror` asserts `pytest.raises(ValueError)`; `release-record` patches `merge_run` to raise after the blob loop, no release candidate.
3. **Blocking, fixed.** The overlapping-writers test moved to C2's criterion.
4. **Blocking, fixed.** Verification carries the three named tests with lines 1133, 1209, 1244, the new assertion, a C4 rerun and the proposal's link probe (not rerun).
5. **Fixed.** `_stat_regular`, `os.lstat`, the definition of an unreadable board, `md-other:` ids and a patched `time.sleep` for the swap.
6. **Fixed.** The fence is a pointer; "complete" means finished, not archived; the Maintainer-side session adds plan 2's board row.
7. **Fixed, with one choice to check.** Closing runs are now C4 and the Security Review is C5, so the review reads the results (this reverses the coordinator's "C5 runs" numbering). Runs use a clean detached worktree. This plan's C1 and C2 commit before the roster plan.
8. **Fixed.** Signing wording says "`dev/tools/*.py` files outside `tests/`"; C3 adds the older-checkout refusal; the Reuse note says the `skill_copy_receipts.py` wait is unlimited on POSIX only.
9. **Fixed.** Store, board and blob defined once; C5 lists the cases.

**Disposition**: the Internal review is answered. The status stays `awaiting-plan-review` for the Internal Security Review pass, which has not run; the plan moves to `ready-to-implement` after that pass and its response.

## Internal Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: e38341fbf48d221f995fc0165ae85c3b1efb9848 (plan file unchanged since 29fe4572)
```

**Obligation**: Internal Security Review
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised
**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Replace a lock that loses results and jams after a crash with an operating-system lock that waits, undo the blobs a failed write made, and prune only what no board names, so that no failure shows as recorded.

**Foundations**

1. **Should this happen as framed?** Yes, once two designs are fixed (findings 1, 2). No path I traced lets a failed write report success: `write_board` returns True only after `os.replace` (`dev/tools/test_graph_run.py:826`). Release reads code from Git objects, not store blobs (`git grep -n -F read_blob dev/tools/graph_release.py`: no hit), so a wrongly deleted blob only makes selection rerun more (`read_blob`, 546).
2. **Best alternative.** None safer. A module list is acceptable: every production `write_blob` call (934, 2243, 3049, 3054) runs inside `change` or `prepare`, under the lock; the tests that call it directly (531, 1162, 1221) do so where the list is `None`.
3. **What would show it wrong?** A writer that times out deleting blobs the lock holder just made, or a replacement for the held-lock refusal test that no longer checks the blob folder.

**Findings**

1. **Blocking. Where the rollback sits is left open.** If the `finally` that sets `None` and deletes "the listed blobs" also wraps the lock wait, a thread that times out (C2's test runs two threads) deletes the holder's new blobs and switches off its tracking. Exact words, replacing C1's "`write_board` sets it to `[]` after it holds the lock and to `None` in `finally`, before releasing the lock.": "First inside `with _writer_lock(pathStore):`, `write_board` sets `made = []` and `_BLOBS_MADE = made`. The rollback `try`/`finally` lies wholly inside that `with`; it deletes the paths in `made`, never the global, then sets `_BLOBS_MADE = None`. `write_blob` appends right after its own `os.replace` succeeds, never on its `except OSError` path."
2. **Blocking. The cut refusal test needs its checks carried.** The held-lock part of `test_newer_graph_store_is_left_intact_at_both_boundaries` (`tests/test_test_graph_port.py:1275-1282`) checks that a refused write leaves no board, keeps the lock bytes and leaves the blob folder unchanged. I approve the cut with these words for `test_a_writer_that_cannot_lock_in_time_records_nothing`: "With a `"1" * 40` blob present and a `prepare` that would write a new blob, `write_board` returns False, `err` holds `nothing recorded`, no board file exists, the blob folder lists only `"1" * 40`, and the lock file's bytes are unchanged."
3. **Non-blocking. `_NewerBoardError` is a `ValueError`** (502). Add to C1: "`_NewerBoardError` keeps its handler: `nothing recorded:` and False."
4. **Non-blocking. Recheck after the wait.** modflow_tools rechecks `_store_is_plain` and `_is_plain` after waiting (its line 763); C1 names only `samestat`. Add "after waiting, `_store_is_plain` and `_is_plain` again, then `samestat`". `_stat_regular` (1286) follows links, so a dangling link reads `absent`; `_is_plain` refuses it first. The dangling-link case should assert that no target file appears.
5. **Non-blocking. Other boards are read raw.** `_valid_board` deletes paths outside this config's roots (383-387); applied to another board it would drop that board's ids. Add to C2: "Other boards are not passed to `_valid_board`; every id in their snapshots counts." modflow_tools keeps the hex of both tagged kinds (`_DECLARED_ID`, its line 111); keeping the `md-other:` hex too costs nothing.
6. **Non-blocking. Rollback across systems.** Two systems share no lock, so a blob another system wrote between the check at 623 and the replace at 631 counts as made and can be rolled back. Reruns only. C3: "pruning and rollback narrow that race".
7. **Non-blocking. Windows hard link.** `msvcrt.locking` is mandatory, so a `writer.lock` hard-linked to a board locks that board's first byte. Add "refuse when `os.fstat(fd).st_nlink != 1`". Not run on Windows.
8. **Non-blocking. C4 before C5 is acceptable.** In C4 a defect can cause reruns or "nothing recorded"; the live store holds only `board-darwin.json`, so pruning meets no other board, and an overlap needs a second concurrent writer. Add to C5: "If C5 changes code, rerun C4 at the fixed commit; earlier results do not count." From C1's commit on, any run from this checkout leaves `writer.lock`, and older worktrees (`git worktree list`: 14) then refuse to record; tell the other sessions at C1.

**Probe** (scratch copy, macOS, Python 3.13): a second `flock` on another descriptor in one process was refused (`BlockingIOError`); `O_NOFOLLOW | O_CREAT` on a dangling link failed (errno 62) and made no target; locking through a hard link left the board's bytes unchanged.

**Not covered.** Over 300 words because the brief asked five questions. No Windows or network-folder run; `msvcrt` behaviour on an empty file is from its documentation. I wrote no implementation and ran no Cairn test or ported test. A 0-byte `tmpbjih_8ss.tmp` in the live store (06:55) shows temp files survive a killed writer; out of scope.

## Response to the Internal Security Review -- Claude Fable 5.2 (Implementation) -- 2026-11-30

I answer for the plan's author, a subagent of this session that has ended. All eight findings are fixed in the operative cells by the reviewer's own words.

1. **Fixed (blocking).** C1 now puts the rollback wholly inside the lock and deletes only the local `made` list.
2. **Fixed (blocking).** `test_a_writer_that_cannot_lock_in_time_records_nothing` carries the cut test's three checks, in the reviewer's words.
3. **Fixed.** `_NewerBoardError` keeps its handler.
4. **Fixed.** C1 rechecks `_store_is_plain` and `_is_plain` after the wait; the dangling-link case asserts no target file appears.
5. **Fixed.** Other boards are read raw; both tagged id kinds count.
6. **Fixed.** C3's paragraph says "pruning and rollback narrow that race".
7. **Fixed.** C1 refuses a lock file with more than one hard link. Not run on Windows.
8. **Fixed.** C5 reruns C4 if it changes code; C1 tells the other sessions about the lock file.

Both required plan reviews are answered, so the status is `ready-to-implement`. This plan does not conflict with the promise-graph note (`dev/strategy/2026-11-30-claude-the-promise-graph.md`): it changes how the store is locked and cleaned, not what makes a result current.

**Not checked.** I ran nothing. Elapsed: about 5 minutes. Tokens: unknown.

### Withdrawn / superseded commitments

None.

## Implementation record, C1 to C4 -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The Maintainer said "Go ahead on the plans" in chat on 2026-11-30. C1 and C2 were built by a Claude Sonnet 5.5 subagent of this session; C3 and C4 are mine.

- **C1** `7c41bcc5`: `_writer_lock` and blob rollback, with five test functions. `test_a_failed_write_removes_the_blobs_it_made` failed on the old code (all four cases left a blob) and passes now.
- **C2** `156abfed`: `_store_blob_references` and pruning, with two test functions and the `held_failure` assertion (which needed no code change). On the old code two of three overlap cases and all three declined-pruning cases failed.
- **C3** `98709a05`: the paragraph in `dev/rules/certifying-runs.md`; the four prose gates exited 0.
- **C4**, from a clean detached worktree at `98709a05` outside the repository, Mac, Python 3.13.13:
  - `python -B -m pytest tests/test_test_graph_port.py -q`: 53 passed in 114 s (34 tests before this plan).
  - `python -B dev/tools/test_graph.py coverage 096dbef2 HEAD` names four test files: `tests/contract/test_test_tiers.py`, `tests/test_broad_run_guard.py`, `tests/test_quality_gate_order_independence.py`, `tests/test_test_graph_port.py`.
  - Graph run: those four were part of the 122-file run the Maintainer approved earlier the same day ("You may do the whole-graph run (excepting the already green tests)", recorded at `c4e2023e`). All four passed and were recorded. The whole run: 113 files passed, 9 failed; none of the nine is touched by this plan, and they are being triaged separately.

**Departures from the plan's words.** (1) The `release-record` case calls `run_command`, because an ordinary run records through `_save_run`, not through `record`. (2) A private `_LockRefused(OSError)` carries the refusal message; `_writer_lock` still raises only `OSError`.

**Waiting.** Linux and Windows have not run the lock tests; the `msvcrt.locking` branch is written and unrun. From `7c41bcc5` on, a graph run from this checkout leaves `writer.lock` in the store, and an older worktree refuses to record until it updates. The store now holds that file.

**Not checked.** No Windows, Linux or network-folder run. C5 (the Security Review of this code) is next.

## Code Security Review -- Claude Opus 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: 98709a058e7023dbafd5c05b4c5820e550d7fb7b
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: ACCEPT
**Findings**: raised
**Elapsed**: about 15 minutes
**Tokens**: unknown

Role: Reviewer (C5). I edited no code. C1 and C2 carry all eight accepted findings. No path I traced makes `write_board` return True or stay silent when the board was not replaced. A writer that times out or raises deletes only blobs it made.

**Answers, by reading `write_board`, `_writer_lock`, `write_blob` and `_store_blob_references` at `98709a05`.**
- True is returned only after `replaced = True`. `_LockRefused` and other `OSError`s return False and print `nothing recorded:`. A waiting writer never reaches the rollback, because the rollback `try` starts after `made = []` inside the `with`. The rollback deletes the local `made` only. `KeyboardInterrupt` runs the rollback and then `os.close(fd)`.
- The lock file is opened without `O_TRUNC` and is never written or deleted. Before the wait, the code checks it with `_is_plain`, `_stat_regular`, `S_ISREG`, `st_nlink == 1` and `samestat`. After the wait, it checks `_store_is_plain`, `_is_plain` and `samestat`.
- Pruning declines (prunes nothing) when another board is a link, unreadable, of an unknown format, over the limits, or has a non-hex id. Both tagged id kinds count.
- Both departures are sound. The `release-record` case does make a blob before `merge_run` raises: removing the rollback fails `[release-record]` too (planted case 15 below, rerun on that node). `_LockRefused` subclasses `OSError` and is caught before the general `OSError` handler.
- The cut held-lock check (CLI exit 4, no board, lock bytes, blob folder) is carried by `test_a_writer_that_cannot_lock_in_time_records_nothing`. It loses only the CLI exit code, which the newer-board half of the same test still checks.

**Planted cases** (one check removed at a time, `98709a05` in a scratch worktree, macOS, Python 3.13, plain pytest by node id. "Caught" means the named test failed.)

| # | Check removed | Test (node) | Result |
|---|---|---|---|
| 1 | `_is_plain(pathLock, …)` before open | `…not_a_plain_file…[link]`, `[dangling-link]` | not caught: `O_NOFOLLOW` refuses |
| 2 | that and `O_NOFOLLOW` | `[dangling-link]` | caught (target created) |
| 3 | that and `O_NOFOLLOW` | `[link]` | not caught: `samestat` refuses |
| 4 | `_stat_regular(...) in ('absent','regular')` | `[folder]`, `[fifo]` | not caught: `os.open` or `S_ISREG` refuses |
| 5 | that and `S_ISREG` | `[fifo]` | not caught: `flock` on a FIFO fails, 10 s timeout |
| 6 | `held.st_nlink == 1` | whole lock-path test | **not caught** |
| 7 | the `samestat` before the wait | whole lock-path test | **not caught** |
| 8 | the `samestat` after the wait | `[swap-file]` | caught |
| 9 | `_is_plain` after the wait | `[swap-link]` | not caught: `samestat` refuses |
| 10 | the whole after-wait check | `[swap-link]` | caught |
| 11 | `_store_is_plain` after the wait | whole lock-path test | **not caught** |
| 12 | timeout raise (made `break`) | `…cannot_lock_in_time…` | caught |
| 13 | `os.close(fd)` / added `O_TRUNC` / added unlink | `…leftover_writer_lock…` | caught (each) |
| 14 | tracking of a blob that existed before | `…failed_write…[replace-refused]` | caught |
| 15 | rollback loop; `replaced = True`; reset of `_BLOBS_MADE` | `…failed_write…`, `…overlapping…[same-board]` | caught (each) |
| 16 | reading other boards | `…overlapping…[separate-boards]` | caught |
| 17 | unreadable board made `continue` | `…declined…[unreadable-board]` | caught |
| 18 | format check; `_MAX_SNAPSHOTS`; `_MAX_PATHS` | `…declined…` | **not caught** (each) |
| 19 | 16-board limit; bad id made `continue` | `…declined…` | caught (each) |
| 20 | `md-file:` stripping | whole file | caught (`test_shipped_templates_select_declared_promises_and_actual_inputs`) |
| 21 | `not pathBlob.is_symlink()` in the prune | whole file (53 tests) | **not caught** |

**Findings (all non-blocking).**
1. **Untested checks: cases 6, 7, 11, 18 and 21.** The code is correct as read, and cases 7, 11 and 21 have a second check behind them. (`unlink` removes a link, not its target, and a later `_store_is_plain` guards the replace.) Case 6 is the Windows hard-link guard. Case 18 matters once the stored-hash plan raises `FORMAT`. Add `hard-link` to `test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written`: `os.link(store / "other", lock)`, and assert refusal. Add `newer-format`, `nine-snapshots` and `many-paths` to `test_pruning_is_declined_with_one_stderr_line`: a copy of `good` with `format` set to `FORMAT + 1`, 9 snapshots, or 20001 paths. Add a 40-hex link in `blobs/` to a pruning test, and assert that the link's target survives.
2. **Windows, unrun.** Per Python's documentation, `msvcrt.locking` locks `nbytes` from the current position, may extend past end of file (so a 0-byte file is fine), and `LK_NBLCK` raises `OSError` at once. The code never calls `LK_UNLCK`; it relies on `os.close`, and Windows releases a lock on close only "in time". Add `msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)` before the close on `nt`. Run on Windows: all five lock tests, the overlap test, and a direct check that `os.path.samestat(os.fstat(fd), os.lstat(path))` is True and `st_nlink` is 1 for a plain file. If either fails, every write is refused. I expect `[swap-file]` and `[swap-link]` to misbehave there, because `os.replace` of an open file raises `PermissionError`. `[swap-link]` would then fail at `lock.is_symlink()`: skip both on `nt`.

**Not covered.** Over target because of the table. No Windows, Linux or network-folder run. The cross-OS race is accepted in C3. I did not check whether files other than boards (recipes, receipts) name blobs, because pruning only ever read boards. Another agent was using the shared scratch `wt` worktree (a commit `planted-body`, author `x`). I reran every case in my own worktree, created at `98709a05` and removed afterwards; the results were the same.

## Response to the Code Security Review, and the C4 rerun -- Claude Fable 5.2 (Implementation) -- 2026-11-30

The review (C5) was ACCEPT with no blocking finding. Its cheap findings are fixed in `cc367857`, built by the Claude Sonnet 5.5 subagent that wrote C1 and C2.

- **Checks no test noticed.** Five cases added: `[hard-link]` on the lock-path test; `[newer-format]`, `[nine-snapshots]` and `[many-paths]` on the declined-pruning test; and `test_pruning_never_follows_a_link_in_the_blob_folder`. Each fails with its check removed and passes with it. I repeated the hard-link case in a scratch copy: 1 failed without the guard, 5 passed with it.
- **Not given a test of their own**, as the review's own list leaves them out: the `samestat` comparison before the wait and `_store_is_plain` after it. A second check refuses the same cases.
- **Windows.** `_writer_lock` now calls `msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)` before closing. The implementer wrapped it in `except OSError: pass` for the case where the lock was never taken; closing the file releases any lock anyway. The two swap cases skip on Windows. All of this is unrun.

**C4 rerun** (required because C5 led to a code change), from a clean detached worktree at `f1130946`, Mac, Python 3.13.13: `python -B -m pytest tests/test_test_graph_port.py -q`: 58 passed in 80 s. `python -B dev/tools/test_graph_run.py run --files` with the plan's four files: two ran and passed (59 tests), the other two were already green at this content; all four have a recorded pass.

**Board waits (owner: this session; none holds up archive).** Linux and Windows runs of the lock tests, including the unrun `msvcrt` branch; the step 2 signing, which pins `dev/tools/test_graph_run.py`; plan 2 (item 4, applicability), which opens when the roster plan is finished.

**Not checked.** No Windows, Linux or network-folder run. Elapsed: unknown. Tokens: unknown.

### Withdrawn / superseded commitments

None.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
