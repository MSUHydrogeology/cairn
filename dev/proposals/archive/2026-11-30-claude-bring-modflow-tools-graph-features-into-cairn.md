# Bring modflow_tools' test graph features into Cairn's copy

**Author**: Claude Sonnet 5.5 (`claude-sonnet-5-5`), Implementation
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy. The graph is not a listed high-risk surface, but items 2 to 4 change how it locks, deletes and omits evidence that release certification reads, and `dev/rules/protected-surfaces.md` says to take the Security Review in doubt. Both reviews are in.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Decision summary

Three things that only modflow_tools' copy of the test graph does move into Cairn's copy, so modflow_tools can adopt Cairn's files unchanged: a store lock that waits and survives a crash (with cleanup of a failed write), blob pruning that reads the other operating systems' boards, and leaving out a test file whose own skip mark skips it on this system. A fourth gap, a `TypeError` in `coverage` (`_run_git(..., local=True)`), was fixed separately in commit 3d490c43 and is out of scope here.

**Terms.** The *graph* is `dev/tools/test_graph.py` and its sibling files. The *store* is the folder `test-graph/` in the shared `.git` directory: one *board* (JSON) per operating system, and *blobs* (source copies named by Git hash). The *roster* says which host runs which test file at certification (`tests/test_tiers.json`, moving to a sibling table in `pyproject.toml` under `2026-11-30-claude-fold-the-tier-roster-into-the-graph.md`).

**What moves** (items 2 to 4; item 1 left this proposal).

2. **A lock that waits and survives a crash, and rollback.** Cairn's lock is a file made with exclusive create: a second writer fails at once and loses its results, and a writer killed mid-write leaves a file that blocks every later write. A write that fails after writing blobs also leaves them; modflow_tools removes them.
3. **Safer pruning.** Cairn deletes every blob its own board does not name; modflow_tools first reads the other operating systems' boards.
4. **Applicability from the test file.** A file whose module-level `pytestmark` plainly skips the whole file on this operating system is left out of `status`, `run` and non-release `certify`, which lists what it left out. The recognizer is strict: a module that could rebuild its own marks stays listed.

**Not moving, with evidence.** Each needs a named test or probe result (choice 1).

- `_protect_named_results`: Cairn's `_positive_block_reason` and `_save_run` protect every run. Evidence: `test_unnamed_pass_cannot_displace_a_newer_failure`, `test_an_evicted_guard_failure_cannot_restore_an_older_pass` and `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history` (the review ran them: pass), plus one new assertion for a failure held by a stale record: `_positive_block_reason({"state": "stale", "held_failure": 2}, 1, 0, 12) == "kept newer applicable failure"` (I ran it: it returns that string).
- Link and unreadable-folder reporting: probe, 2026-11-30, macOS, Python 3.12.9, in a scratch folder outside both repositories: the same layout in each copy (linked files and folders, unreadable folders, a linked docs file; committed and not). `coverage --current` and `coverage BASE HEAD` gave the same `incomplete` paths, as modflow_tools' `test_guard_audit_reports_links_even_when_their_blob_matches_a_readable_document` asserts; I did not run that test itself. The walk code differs; no report does. Nothing moves.
- Rollback fails its evidence, so it moves (item 2). With `os.replace` refused for the board file only, Cairn's blob stays.

**Costs.** One test changes meaning (below). Older Cairn checkouts sharing a store refuse to write while the lock file stays.

**Deferred, not worsened.** `record({}, False)` (`dev/tools/test_graph_run.py` line 2344, release path 3612) stores a failed-canary run's records and release receipts, and `_release_gap` (`dev/tools/graph_release.py` line 771) only checks that a receipt's `environment` field is well formed. A later verdict in an accepted environment can reuse passes from a canary-failed one. This change does not worsen it; it is for a separate issue or proposal, which the Maintainer-side session decides whether to file.

**Choices** (recommendations first):

1. **Is Cairn's copy the single upstream for the tool?** **Decided by the Maintainer in chat, 2026-11-30: yes, once complete.** Their earlier words, relayed by the modflow_tools session: "Cairn's copy should be the single source, provided it completely implements what we have here. The goal will be eventually that we adopt the shipped version of Cairn's." An item without evidence moves, and rollback did. modflow_tools keeps its own backlog.
2. **Lock.** (a) An operating-system lock on a file that stays (recommended). (b) Exclusive create plus waiting.
3. **Pruning.** (a) Read the other boards (recommended; small). (b) Skip it, since Cairn certifies from a separate clone per host.
4. **Applicability.** (a) Derived from the file's skip mark when no roster decides (recommended). (b) Merge the two per file.

The Maintainer left choices 2 to 4 to the author and reviewers (chat, 2026-11-30); the recommendations stand unless a review changes one.

## Context

Read 2026-11-30. Cairn's `write_board` makes `writer.lock` with `pathLock.open('xb')` (`dev/tools/test_graph_run.py` line 793), refuses if it exists (796) and deletes it at the end (855). For adoption this matters: modflow_tools' live store holds a 0-byte `writer.lock`, and `_move_earlier_store` (line 188) moves that folder to `test-graph/`, where exclusive create would fail forever. Blobs are written inside `change` (lines 934 and 2243) and in `prepare` (3049, 3054), and nothing removes them if the write fails. Pruning matters only when two systems share a `.git` folder, which `dev/rules/certifying-runs.md` avoids. Cairn lists every test file (`_is_listed`, line 999). The review scanned 174 files under `tests/`: 50 have a module `pytestmark`, none an OS skip alone; two mixed files pair `os.name == "nt"` with `not MODULE_PATH.exists()` and stay listed.

## Proposal

**1. Landed elsewhere.** The `_run_git(..., local=True)` fix is committed as 3d490c43, with the regression test `test_coverage_compares_two_commits_across_a_committed_rename` in `tests/test_test_graph_port.py`. This proposal edits none of it.

**2. Lock and rollback.** Add `import contextlib`. Replace the `xb` block and the lock deletion in `write_board` with a `_writer_lock(pathStore)` context manager. It keeps Cairn's `_store_is_plain` and `_is_plain` checks, opens without following links, refuses a lock path that is not a regular file before opening, opens without `O_TRUNC` and never writes to the lock file, takes `fcntl.flock` (`msvcrt.locking` on Windows), compares the open handle with `os.lstat` of the path (not `Path.stat`, which follows links) by `os.path.samestat` before and after waiting, retries for `_LOCK_TIMEOUT` = 10 s, fails with the same message, and never deletes the file. `prepare` and `published` run inside it. Rollback, in the Security Review's words: "`write_board` records every blob that `write_blob` creates during the call, from `change` or `prepare`. It sets `replaced` immediately after `os.replace`. In `finally`, if `replaced` is false and the store is plain, it deletes those blobs, whatever the exception type." If 2(b) wins, keep `xb`, add the wait and record the stale-file hole; rollback still moves.

*Two limits, to be stated in `dev/rules/certifying-runs.md`.* An operating-system lock does not serialise two operating systems on a shared folder (POSIX and Windows locks do not see each other), so item 3 narrows but does not close a cross-system prune race. And every overlap with an older `xb` writer defeats the lock: the new writer locks the file the old one holds, and once the old writer deletes it two new writers can hold locks at once. The later replace can then drop the earlier writer's failure row while that writer reports success, so a file may show green in ordinary status. This is contained: release clones do not share a store (`certifying-runs.md` line 10), `writer.lock` was added at c9505cd7 and is in no tag, and checkouts from before it take no lock.

**3. Prune.** Add `_store_blob_references(pathStore, pathBoard, board)` and `_MAX_PLATFORM_BOARDS`. It strips Cairn's `md-file:` tag and accepts `md-other:` IDs as `_MARKDOWN_ID` (line 110) does. Any doubt means no pruning, and then one stderr line says so, so an unreadable board does not disable pruning silently. A rollback or cross-system race can leave a board naming a missing blob; selection then reruns more tests and never passes a file on that board's word.

**4. Applicability.** Port `_platform_comparison`, `_plain_platform_imports`, `_excluded_on_platform`, `_platform_companions` and `_applicable_paths`, reusing Cairn's `_pytest_settings` and `_setting_args`. Compute the excluded set once from the tree, with `ast` only, and carry it in `config` under one new key, as Cairn does for `ordinaryPlatform` and `ordinaryReleaseOnly`. Set the key only after the release-candidate branch: `_release_verdict` and `_run_release_spot_check` share `board_report` with `certify` (line 3404) and are reached with the plain `config` (3624 to 3633). In the Security Review's words: "Only a docstring, `from __future__` and plain `import` statements may come before `pytestmark`. A module that names `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` anywhere stays listed."

*Which wins.* The derived exclusion applies when `ordinaryPlatform` is None: any ordinary `run`, `status` and non-release `certify` without `--cross-platform`. When `--cross-platform` sets `ordinaryPlatform`, and on every release path, the roster alone decides and the key is not set, so a file the roster requires still runs and records its skip evidence. `ordinaryReleaseOnly` keeps working. A per-file merge is rejected: the roster has no "runs everywhere" entry, so a merge cannot tell a declaration from a default. A roster that places a file on a host its own mark skips fails loud (every case skips, so it never passes).

*Sites.* Use the set in `board_report` (line 1120), the canary parts (1459, 1475), `_test_paths` (1532) and `_ordinary_roster` (2418). Leave `_is_listed` unchanged at lines 3323 (acceptance-line validation) and 3379 (the listed count). `_named_paths` validates against the full listing, then filters: a named excluded file is "deselected", not refused. `certify` lists the left-out paths, not only a count, and its verdict line names the count; `status` prints the count. The stale-acceptance warning (line 3391) reads "not in the tree or left out by its platform skip mark" for such a path.

**Sequencing.** Items 2 and 3 touch only `write_board` and what it calls: plan 1, which may land now. Item 4 rewrites `_ordinary_roster`, beside `_tier_files`, which the roster proposal (also under review) replaces with in-process calls, and it moves the roster to a sibling table in `pyproject.toml`; so item 4 lands second, written once against the new module. `test_graph_run.py` must import `test_graph_roster` lazily, only when the config has a roster, and the module ships with the tool files, so modflow_tools (no roster) can copy `test_graph_run.py` unchanged.

## Rationale

One upstream means one tool, not two that drift. The derived rule is conservative: unknown syntax leaves a file listed.

## Alternatives considered

- **Port nothing.** A permanent hand merge of 3,000-line files.
- **Port `_protect_named_results` too.** It would double-refuse the late pass `_positive_block_reason` already refuses.
- **Roster as the only applicability source.** modflow_tools has no roster and no use for one.

## Documentation / doctrine surface

Descriptive: `dev/rules/testing.md` and `dev/rules/certifying-runs.md` (skip-mark exclusion; the 10 s wait; the two limits); `tests/README.md`. No doctrine change.

## Evidence / verification plan

Run `tests/test_test_graph_port.py` with targeted plain `pytest` (`dev/rules/testing.md` for runner files), and the lock tests on a Windows host.

### Tests required

New, in `tests/test_test_graph_port.py` (fixture `graph_root`):

- The `held_failure` assertion, in `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history`.
- A port of modflow_tools' `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup` (in its `test_test_board_run_cli.py`; `blobs=` becomes `prepare=`) with its three scenarios `same-board`, `separate-boards` and `rollback`, plus a case where `change` raises `ValueError`: the test for items 2 and 3 and the rollback evidence. It fails on Cairn today. One more case raises inside the release `record`'s `change` and checks that no blob it wrote remains.
- A leftover lock file (0 bytes, and `b"held"`) does not block a write and remains; a writer that cannot lock in time records nothing; a lock path that is a link, a dangling link, a FIFO, a folder or swapped during the wait is refused, and the lock file is never written; an unreadable other board means no pruning and one stderr line.
- Item 4: a whole-module OS skip leaves the file out of `status`, `run` and `certify` (LF and CRLF); a disputed declaration stays listed (tuple, no reason, rebound name, bad companion mark, skipping disabled, and the Security Review's two planted files: `globals()['os'] = types.SimpleNamespace(name='nt')` before the mark, and `setattr(__import__(__name__), 'pytestmark', [])` after it); a named excluded file is deselected, not refused; the roster decides under `--cross-platform` and on release collection; a release-required file the mark leaves out still shows as a gap in release `certify`, the release verdict and the spot check; `certify` lists the left-out path.

Changed: the held-lock part of `test_newer_graph_store_is_left_intact_at_both_boundaries`; the review found no other test that lists the store.

### Examples / smoke checks

`status` counts for Cairn before and after item 4 (expect no change); one `run --files` on each host.

#### Security preflight

- **S1.** A lock path that is a link, a folder, a FIFO or swapped while waiting is refused; the regular-file check comes before the open, and the `os.lstat` comparison before and after the wait is required, because the Windows open has no `O_NOFOLLOW`.
- **S2.** Pruning deletes only 40-hex regular files, never links, and only after a valid read of every other board.
- **S3.** The excluded set reads source with `ast` only. It hides a file from `status` and ordinary `certify`; `certify` lists the paths, and release paths never use it. Residual risk: a `conftest.py` hook can remove marks at run time, and the recognizer cannot see that.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A `status` count changes at item 4; a second writer still loses results; a failed write leaves a blob; a release verdict loses a file the roster requires.

## Scope delta

**Scope delta**: item 1 left (fixed in 3d490c43); rollback joined item 2 (review finding 1) and now covers blobs written in `change`; the recognizer is stricter (Security Review finding 2).

## Assurance path

**Assurance path**: high-assurance for items 2 and 3 (store writes and deletion); standard for item 4.

**Not checked:** I ran no test suite and did not run the lock code on Windows or a network folder. I ran two probes (links; rollback) and one function call, on macOS only. An older Cairn checkout meeting the persistent lock file is read from line 793 only.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-11-30

```
Reviewed commit: e1010c2e (proposal file unchanged since)
```

**Tier**: standard as proposed (ordinary pass only; Security Review separate)
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** One upstream tool beats two drifting forks, and each item is real. Item 1 is a live crash. Item 2 is a lock a killed writer or an adopted store can jam for good.

**Foundations**

1. **Should this happen as framed?** Yes, as plan 1 (items 1 to 3) now and plan 2 (item 4) after the roster plan.
2. **Best alternative.** Land item 1 alone as its own cheap defect fix today. The rest stays as framed.
3. **What would show it wrong.** A `status` count change after item 4, or a second writer still losing results.

**Findings**

1. **Blocking. The "not moving" items lack the evidence the Maintainer's condition requires.** `_protect_named_results`: the three tests cited exist and pass (I ran them, plus the newer-store test: 5 passed). None names `held_failure`, which no Cairn test mentions (`git grep` of `tests`); modflow_tools covers it by `test_an_older_named_result_cannot_replace_a_failure` (pass/skip by guards changed). Rollback: only a claim. Link probe: not run. Closing: add `_positive_block_reason({"state": "stale", "held_failure": 2}, 1, 0, 12) == "kept newer applicable failure"` beside `test_a_late_positive_is_refused...` (`tests/test_test_graph_port.py:1235`); port modflow_tools' `test_overlapping_writers_serialize_publication_and_shared_blob_cleanup` (in modflow_tools, file test_test_board_run_cli.py under tests/integration, three scenarios, `blobs=` becomes `prepare=`) as the item 2 and 3 test and the rollback evidence; record the link probe result before accept. Any one that fails moves.
2. **Non-blocking. Item 1 confirmed.** On a scratch repo with one committed rename, `_renames` raised `TypeError: _run_git() got an unexpected keyword argument 'local'`. The fix matches modflow_tools (its `tools/test_graph.py` lines 505-512); `graph_release.py` callers pass no keyword and are unaffected.
3. **Non-blocking. Item 2 correct; Choice 2(a) right.** modflow_tools' store holds a 0-byte `writer.lock` (26 Nov); the move at `test_graph_run.py:188` would jam `xb` (line 793) forever, and the new open reuses the file. `msvcrt.locking` past end of file of an empty file is allowed; not run on Windows. Add `import contextlib`. State two limits: an OS lock does not serialise two OSes on a shared folder, the case item 3 exists for; and an older writer that creates then deletes the file can overlap a new writer. The held-lock test at line 1267 is the only test that must change; no other test lists the store.
4. **Non-blocking. Item 3 is safe, not needed in Cairn's practice.** `_read_json` refuses links and caps size, and a doubt means no pruning. `certifying-runs.md:10` gives each host its own repository. Keep it; add one stderr line when pruning is declined, or an unreadable board disables it silently. It does not close a cross-OS prune race.
5. **Non-blocking. Item 4 precedence wording.** Every ordinary run already reads `release_only` (`test_graph_run.py:3616`), so "roster not consulted" is wrong; say "when `ordinaryPlatform` is None". Name `_is_listed` sites left unchanged (3323 acceptance lines, 3379 count). My `ast` scan of 174 files under `tests/` found 50 module `pytestmark`, none an OS skip alone; the two mixed files hold `not MODULE_PATH.exists()`, which modflow_tools' recognizer refuses (its `tools/test_graph_run.py` lines 1051-1085). A shared file must not import Cairn-only `test_graph_roster` (roster review, finding 4), or modflow_tools cannot copy it.
6. **Non-blocking. Top and header.** "Question 1 is not yet decided" contradicts its answer. "Review: usual + Security Review" and `Plan review` with tier standard disagree (Security Review is the heavy tier; `protected-surfaces.md` lists no graph file). Choose one, with the reason.
7. **Non-blocking. Length.** 2,116 words (not 1,950). Cut to about 1,600: "Out of scope" (modflow_tools' backlog), the named-run paragraph to the test list, the lock described once.

**For the Security Review.** The Windows open has no `O_NOFOLLOW`; S1 should require the `samestat` re-check. Derived exclusion hides a file from `status` and ordinary `certify`; the printed count is the only visible trace.

**Not covered.** No Windows run. No modflow_tools test run (read only). The link probe, cross-OS locking and `status` counts after item 4 are unmeasured. `flock` on network folders is not checked.

## Response -- Claude Sonnet 5.5 (author-side) -- 2026-11-30

One round on the ordinary pass (`b197fa35`). The operative text above is revised in place; the Security Review pass is next, so the status stays `awaiting-review` (the Security reviewer holds it) and moves to `awaiting-decision` after that response.

1. **Blocking. Fixed, and one item moved.** `held_failure`: the call returns the expected string (assertion added to the test list). Link probe: run, no report differs, nothing moves (result in the "Not moving" block). Overlapping-writers test: ported into the test list. Rollback: measured, Cairn leaves the blob, so rollback moved into item 2 (`prepare` returns the blobs it made; `write_board` removes them if the board is not replaced). I did not run the ported test; it needs the new lock.
2. **Accepted.** Item 1 is fixed and committed as 3d490c43 (regression test `test_coverage_compares_two_commits_across_a_committed_rename`); removed from scope, with a pointer.
3. **Accepted.** Two limits stated in item 2; `import contextlib` added; 2(a) kept. S1 now requires the `samestat` re-check before and after waiting, which modflow_tools' code already does.
4. **Accepted.** One stderr line when pruning is declined; the cross-system prune race is stated as not closed.
5. **Accepted.** Precedence reads "when `ordinaryPlatform` is None"; the changed and unchanged `_is_listed` sites are named; `test_graph_run.py` imports `test_graph_roster` lazily. Sequencing: items 2 and 3 first, item 4 after the roster plan, because item 4 rewrites code that plan replaces, while items 2 and 3 touch none of it.
6. **Fixed.** Question 1 is shown as decided. The header now agrees: heavy tier, usual + Security Review, Internal + Internal Security plan review, with the reason (a deletion, a lock and an omission over evidence release reads; "when in doubt").
7. **Partly.** The opening text went from 2,116 to 1,909 words, not 1,600: the findings added about 300 (probe, rollback, limits, evidence, stderr line), and "Out of scope" became one clause. Its facts (48 `decl-file:` IDs needing a full run, the routine file limit, environment-variable names, the 0-byte lock) stay in git history for modflow_tools' own backlog.

**Maintainer fact, chat 2026-11-30 (relayed).** The graph's config stays in `pyproject.toml`, the roster becomes a sibling table there, and no separate config file or root pytest settings file is made. This proposal now names `pyproject.toml` only; no "move `[tool.test_graph]`" sentence was left to drop.

**For the Security Review.** The lock open and re-check (S1); pruning's read of other boards (S2); the rollback deletion of blobs (new: only blobs this write made); the derived exclusion's visibility (S3). Not run by me: the ported test, any Windows lock.

## Security Review -- Claude Opus (`claude-opus-5-5`, Reviewer) -- 2026-11-30

```
Reviewed commit: 3cf73fea (proposal file unchanged since 01e3f98e)
```

**Tier**: heavy (Security Review pass)
**Findings**: raised
**Verdict**: REVISE

**Elapsed**: unknown
**Tokens**: unknown

**Steelman.** Make the shared store survive crashes and clean up after itself, and stop counting a file that the system skips anyway, so that one tool serves both repositories.

**Foundations**

1. **Should this happen as framed?** Yes, after two design fixes (findings 1 and 2). No item can make a release verdict pass falsely. Release reads code from Git objects, not from store blobs (`graph_release.py:627-660`). It also ignores the derived exclusion.
2. **Best alternative.** None safer for item 2. In a scratch copy, modflow_tools' `_writer_lock` did the following. It reused a 0-byte lock file and one holding `b"held"`, and kept both. It refused a link, a dangling link (no target file created), a FIFO and a folder. It locked through a hard link to the board without writing to it.
3. **What would show it wrong.** One of my two planted files below being left out while pytest runs it, or a failed write that leaves a blob.

**Findings**

1. **Blocking. Rollback covers only `prepare`, but most blob writes happen inside `change`.** Blobs are written inside `change` at `test_graph_run.py:934` (old-board import) and `:2243` (the release `record`), and in `prepare` at `:3049` and `:3054`. A `ValueError` raised in `change` (`:2228`) also escapes `write_board`. Exact words for item 2: "`write_board` records every blob that `write_blob` creates during the call, from `change` or `prepare`. It sets `replaced` immediately after `os.replace`. In `finally`, if `replaced` is false and the store is plain, it deletes those blobs, whatever the exception type." Add a test that raises inside the release `change`.
2. **Blocking. The skip-mark recognizer accepts files that pytest runs.** I copied modflow_tools' `_excluded_on_platform` into a scratch folder and fed it two planted files: `globals()['os'] = types.SimpleNamespace(name='nt')` placed before the mark, and `setattr(__import__(__name__), 'pytestmark', [])` placed after it. It returned `True` (left out) for both. pytest ran both, and both failed. modflow_tools has no roster, so its ordinary `certify` is its release check. Exact words for item 4: "Only a docstring, `from __future__` and plain `import` statements may come before `pytestmark`. A module that names `globals`, `vars`, `setattr`, `delattr`, `exec`, `eval`, `compile`, `__import__`, `importlib`, `sys.modules`, `__dict__` or `__builtins__` anywhere stays listed." Keep both planted files as test cases. Residual risk: a `conftest.py` hook can remove marks, and the recognizer cannot see that. Name this in S3.
3. **Non-blocking. The older-writer limit is wrong.** In a scratch copy, a new writer took its lock while an `xb` writer still held the file. This happens on every overlap, not "once". After the old writer deleted the file, two new writers held locks at the same time. If two writers overlap on one board, the later replace can drop the earlier writer's failure row, and the earlier writer still reports success. That can show a file green in ordinary status. Cairn's release clones do not share a store (`certifying-runs.md:10`). `writer.lock` was added at c9505cd7 and is in no tag. Several worktrees of this repository sit at older commits. State this as: "every overlap with an `xb` writer, and checkouts from before c9505cd7 take no lock."
4. **Non-blocking. Make the exclusion visible.** `certify` lists the left-out paths, not only a count, and the verdict line names that count. `_release_verdict` and `_run_release_spot_check` share `board_report` with `certify` (`:3404`), and both are reached with the plain `config` (`:3624-3633`). Set the new key only after the candidate branch, and add a test that a release-required file the mark leaves out still shows as a gap. An acceptance line for a left-out file now warns "not in the tree" (`:3388-3391`). Reword that warning.
5. **Non-blocking. S1 wording.** Compare `samestat` with `os.lstat`, not `Path.stat`. `Path.stat` follows a link, so on Windows only `_is_plain` catches one. Open with no `O_TRUNC` and never write to the lock file. Keep the check that refuses a lock path that is not a regular file before the open, because that check is what refused the FIFO.
6. **Out of scope. Results from an environment whose canary failed.** `record({}, False)` (`:2344`) is reached only in the release path (`:3612`). It stores that run's records, and release receipts with their `origin`. `_release_gap` checks only that a receipt's `environment` field is well formed (`graph_release.py:771`). So a later verdict in an accepted environment can reuse passes from an environment whose canary failed. This change does not make that worse. File it as an issue.

**Item 3.** Pruning only adds names. A bad board, more than 16 boards, or an ID that is not 40-hex means no pruning. IDs never become paths. Memory is bounded: at most 16 boards of 16 MiB each, read one at a time. Rollback or a cross-OS race can leave a board naming a missing blob. Selection then reruns more tests (`read_blob`, `:546-570`), and `_guard_overlap` drops the older passes.

**Maintainer step and signing.** Nothing here needs a Maintainer-only step beyond the signing that is already due. The next signing pins `test_graph_run.py` (and any other `dev/tools/*.py` file this touches) through the glob (`tests/_gate_manifest.py:466-489`). `tests/test_test_graph_port.py` is not on the roster.

**Not covered.** This pass runs over the 300-word target because it answers four security questions. I did not run Windows, network folders, the Cairn test suite or the ported test. I did not check whether `pending-*.json` names blobs.

## Response to the Security Review -- Claude Sonnet 5.5 (author-side) -- 2026-11-30

One round on the Security Review (`474a1f1b`). The operative text above is revised in place, using the reviewer's exact words where given. Both reviews are in, so the status is `awaiting-decision`.

1. **Blocking. Fixed.** Item 2 now uses the reviewer's rollback words: every blob `write_blob` creates during the call, from `change` or `prepare`, is tracked; `replaced` is set right after `os.replace`; `finally` deletes them if not replaced, whatever the exception. The context names the writes at lines 934, 2243, 3049 and 3054. The ported test adds a `ValueError` raised in `change`, and one case raises inside the release `record`'s `change`. Not run: it needs the new code.
2. **Blocking. Fixed.** Item 4 carries the reviewer's allow-list and banned-names rule verbatim. Both planted files are test cases. S3 names the residual `conftest.py` hook risk.
3. **Accepted.** The older-writer limit now says every overlap defeats the lock, that two new writers can then hold it, and that a failure row can be dropped so a file shows green in ordinary status. Containment: separate release clones, `writer.lock` in no tag (c9505cd7), older worktrees take no lock.
4. **Accepted.** `certify` lists left-out paths; the key is set only after the candidate branch; the gap test is added; the stale-acceptance warning is reworded.
5. **Accepted.** S1 and item 2: `os.lstat` comparison, no `O_TRUNC`, no write to the lock file, regular-file check before the open, FIFO and dangling-link tests.
6. **Out of scope, deferred.** Recorded under "Deferred, not worsened". I filed nothing; the Maintainer-side session decides.

**Item 3** needs no change; I added the reviewer's note that a rollback or cross-system race can leave a board naming a missing blob, which only causes reruns. **Signing:** nothing beyond the signing already due. Length: the opening text is now about 2,240 words; findings 1 to 5 added about 330, and I cut probe and context detail to offset them.

**For the Maintainer's Decision.** Approve the tier (heavy) and the three recommended choices (2a, 3a, 4a), or change one. Whether to file the deferred canary-reuse issue. Sequencing: items 2 and 3 now, item 4 after the roster plan. Not checked by anyone: Windows, network folders, the ported test, and the full Cairn suite.

## Decision -- Maintainer (scribed by Claude Sonnet 5.5) -- 2026-11-30

**ACCEPTED.** Heavy tier, `usual + Security Review` done, plan review `required(Internal + Internal Security Review)`. Question 1 was answered earlier (chat, 2026-11-30): Cairn's version is the single upstream source once complete, and modflow_tools will adopt the tool as Cairn ships it. The Maintainer said choices 2 to 4 were for the author and reviewers to settle; they stand as recommended: lock (2a), pruning (3a), applicability (4a). Asked whether to accept the proposal at the heavy tier with items 2 and 3 landing first and item 4 after the roster change, the Maintainer chose "Accept". The plan carries the evidence the "once complete" condition requires (the named tests and the probe result in the proposal).

**Elapsed**: unknown. **Tokens**: unknown.
