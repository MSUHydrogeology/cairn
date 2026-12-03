# A green result keeps the contents it passed against

**Author**: Claude (Developer)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/testing.md`; `dev/agent_collaboration.md` > "Development lifecycle"

## Decision summary

Each test result in the graph's store keeps its key, the hashes of the promise blocks it guards, their owners' bodies and the test's own inputs, built by the existing `result_keys`, plus the commit it ran at. A result is green while its key equals the key of today's files, however many runs pass in between. The store keeps no snapshots, and release certification reads the tests' status.

## Context

The Maintainer (chat, 2026-12-01): "The graph should save the contents from when it turned green", after "I tried to explain this earlier, removing the whole idea of a snapshot".

Today a run saves one snapshot of every file the graph reads, and each result points to it (`dev/tools/test_graph_run.py`). The store keeps at most eight snapshots (`_MAX_SNAPSHOTS`); when a ninth arrives, the least used one is dropped with every result that points to it, so a test that has not changed loses its green and reruns. The graph ships to every adopter in v0.9, so the flaw would ship with it.

## Proposal

1. **Each result carries its contents.** A pass, skip or fail record stores the content ID of each file its result depends on (the test file and every file the selector would trace from it, at the time of the run), and the store keeps those files' bytes in `blobs/` while any record names them, as the selector needs them to compare a guarded function.
2. **The green rule reads the record.** A record is live when the selector, comparing the record's own contents with today's tree, does not pick its test file. Otherwise the rules for green, skipped, failed and stale are unchanged.
3. **No shared snapshots for results.** The capped `snapshots` table and its eviction go; a record leaves the store only when a newer record for the same test replaces it under the existing rules. The certification base keeps the one full record it needs to certify a whole tree.
4. **Store format 10.** Reading a format 9 store converts each record whose snapshot is still present into its own contents; a record whose snapshot is gone stays as it is today, stale. No result is lost by upgrading.
5. **Size.** A record names tens of files, not the whole tree; the existing 16 MiB store limit and `_MAX_PATHS` still bound it.

## Alternatives considered

Keep snapshots and never evict one a green names: simpler, but a large project with greens from many runs would keep many whole-tree copies and hit the store limit.

## Evidence / verification plan

Tests: a green survives more runs than the old cap without rerunning; it goes stale when a file it depends on changes, including a guarded function's body; a format 9 store converts with its greens intact; the certification base still certifies. Both copies of the runner stay byte-identical. No graph run beyond the port tests' scratch trees until the Maintainer approves the closing runs.

## Scope delta

None. Tier proposed light: test tooling is not a high-risk surface (`dev/rules/protected-surfaces.md`). Only the Maintainer sets it.

## Decision -- Maintainer (scribed by Claude) -- 2026-12-01

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim, on the design and its timing (before the v0.9 closing runs):

> "I don't want a measurement. I want this fixed. The graph should save the contents from when it turned green."

> "Fix it right now"

## Revision -- Claude (author) -- 2026-12-01

The implementer found that the release check in `dev/tools/graph_release.py` reads result snapshots (`recover_legacy_snapshots`, `verify_snapshot_code`, and the acquisition and base checks), and that `dev/tools/test_graph_certify.py` writes records by snapshot. The Maintainer (chat, 2026-12-01): "Release certification should not read snapshots. It should read the status of the tests."

- **Certification reads status.** A tree is certified when every test file on the release host's roster is green, or skipped or failed and accepted, by the status the green rule computes from each record's own contents on that tree. The acquisition-snapshot checks, the legacy snapshot recovery and the certification base's stored snapshot go.
- **No snapshot table.** Item 3's exception for the certification base is dropped; the store keeps no shared snapshots.
- **Scope delta: added.** `dev/tools/graph_release.py` and `dev/tools/test_graph_certify.py` are in scope; the Maintainer's words above authorize it. Everything else in `graph_release.py` stays.

## Revision 2 -- Claude (author) -- 2026-12-01

The design is the one already settled in `dev/strategy/2026-11-30-claude-the-promise-graph.md`, items 4 to 6 ("Each result stores the hashes of the promise blocks it guards and the commit it ran at"; "The store keeps no tree states"), which this proposal should have followed from the start. The Maintainer (chat, 2026-12-01): "selection uses promises, running only the tests guarding a module/file within which the promises changed", and "if tests are written to guard those promises, then we should test that those promises are fulfilled after body changes".

The key builder exists: `result_keys` and `key_mismatch` in `dev/tools/test_graph.py`, built by `dev/plans/archive/2026-11-30-results-store-promise-block-hashes.md` chunk C1 (35 parity cases, 43 of 43 planted faults caught) and used by the selector today. That plan stopped after C1 by the Maintainer's word ("Keep the useful parts of the store redesign"). This revision replaces items 1 to 4:

1. **A record holds its key.** Each pass, skip or fail record stores the test file's key from `result_keys` and the commit it ran at, in place of a snapshot name. No file contents or blobs are stored.
2. **Green is a key match.** A record is live when its key equals the test file's key computed from today's tree (`key_mismatch` names any difference). Green, skipped, failed and stale follow from live records as today. A body edit changes only its owner's `body:` entry, so only that block's guarding tests go stale; a promise-text change reaches direct callers' tests through the selector, as today.
3. **No snapshots.** The `snapshots` table, its cap, its eviction and the `blobs` folder go.
4. **Certification reads status**, as Revision 1 says.
5. **Store format 10.** A format 9 record whose snapshot is present gets its key computed from that snapshot's files once, at conversion; any other record stays stale. No green is lost if its snapshot survives.

Broad selection then comes only from broad guards (a whole-file guard yields a `file:` entry, so any edit to that file reruns it); narrowing guards is guard-writing work, not the store's.

## Implementation verification -- Claude (Implementer) -- 2026-12-01

Built as amended by Revision 1 and Revision 2 (light tier, no plan), in two commits: ca53f79a (the store, the green rule, the conversion, the release status check) and the commit that adds this section (the dead snapshot code removed from `dev/tools/graph_release.py`).

The Maintainer (chat, 2026-12-01): "Go ahead and pre-populate that store from the last green runs". Reading a format 4 to 9 board therefore converts it in memory (`read_board` calls `convert_board`), so `status` and `run --preview` already show the converted greens; the first writing run saves the converted store.

**What changed**

- `dev/tools/test_graph_run.py` (and its byte-identical shipped copy): store format 10. A record holds `key` (the test file's `result_keys` entry) and `commit` (HEAD when it ran, or '' when converted) in place of `snapshot`. `board_report` marks a record live when `key_mismatch(record key, today's key)` is empty; green, skipped, failed and stale follow as before. The `snapshots` table, `_MAX_SNAPSHOTS` eviction, `_guard_overlap`, the moved-record carry, `_oldest_retained_sequence` and the certification base are gone. `merge_run(board, keys, commit, results, name, misses)` writes records. The unguarded list, the unguarded flag and the miss report read the changes since a record's commit (`read_revision`).
- Conversion: each record of a format 4 to 9 board whose snapshot and source blobs are present gets the key computed from that snapshot's files; any other record is dropped. Receipts keep their fields and gain the same key. The format 3 import converts the same way from the old folder's blobs, and no longer copies blobs.
- `dev/tools/test_graph_certify.py` (and shipped copy): `merge_outcomes` writes records with their key; `project` and `merge` lose the base.
- `dev/tools/graph_release.py`: `gap_reason` certifies from status (the file is green or skipped, no newer live failure, and the receipt's own key equals today's). `recover_legacy_snapshots`, `verify_snapshot_code`, `validate_current_base` and `_origin_path_config` are removed.
- `tests/test_test_graph_port.py`: two new tests (a format 9 board reads green where its guarded blocks are unchanged and stale where a guarded file changed; a green survives more runs than the old cap), the snapshot, eviction and legacy-recovery tests removed or rewritten for keys, and the blob-pruning tests now take their blob references from another platform's format 9 board.

**Checks run** (`/Users/kendal30/conda_envs/cairn/bin/python -B -m pytest -n 4`): `tests/test_test_graph_port.py`, `tests/contract/test_test_graph_roster.py`, `tests/test_notice_install.py`. Result for the last run: 150 passed, 5 failed. The five failures also fail on the unmodified commit (checked in a clean worktree of HEAD): `test_the_runner_refuses_roster_work_without_a_roster_table`, `test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets`, `test_preview_is_read_only_and_whole_graph_requires_current_approval`, `test_partial_graph_launch_above_ten_needs_named_approval`, `test_extra_pytest_target_is_refused_before_its_setup_runs`; each asserts that no `.git/test-graph` folder exists after a refused run, and the run log now creates it. `dev/tools/claim_check.py` on this proposal: exit 0.

**Measured**: on this repository's tree, `result_keys` takes 8.3 s and the keys of all 130 test files serialize to 2.4 MB, under the 16 MiB board limit.

**Not run**

- No test-graph run on any host, and nothing read or written in the real store under `.git/test-graph`. Conversion of the real store is therefore untested: it needs the stored blobs, and a snapshot with a missing blob drops its records. Converting costs one `result_keys` build (about 8 s here) for each stored snapshot, once per process.
- The format 3 import path has no test.
- The shipped test-graph module docs and `dev/modules/test-graph.md` were not reread for stale mentions of snapshots.

**Known changes in behavior**

- A file keeps up to three records of an outcome, each for a different key (the old cap was one per snapshot, eight snapshots); a result with the same key replaces its record.
- A failure recorded at a different key (a guard-list edit, or an unreadable declaration since repaired) no longer blocks a later pass or reads as failed; the file reads stale and reruns.
- A receipt now needs its file green or skipped on the tree and its own key to match; a later ordinary pass after a failure at the same key makes the file green, and the receipt applies again.
- Converted records have no commit, so the unguarded list and the miss report stay empty for them until a new run records one.
- `blobs/` is still created and pruned by the store code; only the conversion reads it, and a write removes every blob no other platform's older board names.

**Addendum (runs log).** The five failures above came from the runs log creating `.git/test-graph` after a refused run. `_log_run` now writes a line only for a run that started pytest (`launch_pytest` marks it) and never creates the store folder; both runner copies stay byte-identical. The five tests pass unchanged; `test_a_graph_run_appends_one_line_with_the_identity_it_ran_under` now also checks that an unstarted run logs nothing. Final run of `tests/test_test_graph_port.py`, `tests/contract/test_test_graph_roster.py` and `tests/test_notice_install.py` (`-n 4`, cairn env): 155 passed, 0 failed.

## Code review -- Claude (Reviewer, light) -- 2026-12-01

**Verdict: ACCEPT, with one wording fix and three open points for the Maintainer.** The change does what the Decision and Revision 2 ask and matches the settled design (`dev/strategy/2026-11-30-claude-the-promise-graph.md`, items 4 to 6). Each result record carries its key and commit. Green means the record's key equals the key of today's tree. The snapshot table and its eviction are gone, and release certification reads status.

**What I checked.** I read the code at fda0a97f, not the proposal's summary of it. I ran `tests/test_test_graph_port.py`, `tests/contract/test_test_graph_roster.py` and `tests/test_notice_install.py` with `-n 4` in the cairn env: 155 passed in 99 s. That matches the Implementer's count. I ran no graph and did not touch `.git/test-graph`. I did not read the real store, so converting it is still untested here.

- **Green rule** (`board_report`, `dev/tools/test_graph_run.py`). A record is live only when `key_mismatch(record key, today's key)` is empty. `key_mismatch` fails closed. An entry missing on one side, or a current value of `unresolved` or `unverified:`, always counts as a difference. A new result replaces only the record with its own key, so a green survives later runs of other content. This is the outcome the Maintainer asked for.
- **Two copies.** `test_graph_certify.py` is byte-identical to its template copy (`cmp`). `test_graph_run.py` is identical to its template copy too (`cmp` printed nothing).
- **Certification.** `gap_reason` in `graph_release.py` now requires the receipt's own key to match today's key, and the file to be green or skipped on this tree. A failure recorded at the same key is reported. It keeps its identity, collection and runtime checks, so I found no check weakened. The Revision 1 scope delta covers the file.
- **Fail-open probes.** (a) A fail at a key that no longer matches stops blocking a pass, and the file reads stale and reruns. I accept this because it errs toward rerunning, but it should be named in the module doc (finding 3). (b) `merge_outcomes` skips a result with no key (`if path not in keys: continue`) without any message. A run that passed can then vanish from the board silently. The callers key every listed test file, so I could not reach it, but it should fail loudly (finding 2).

**Findings**

1. **Stale wording** (consistency, lens 5). The module docstring of `dev/tools/test_graph_run.py` (line 55, and the same line in the template copy) still says a result is recorded only after "an unchanged snapshot". Closes with: replace "an unchanged snapshot" with "an unchanged tree".
2. **Silent skip in `merge_outcomes`** (fail-closed, lens 4). Closes with: raise `ValueError` for a result whose path has no key, or add a one-line test showing the path cannot occur. The author picks.
3. **Behavior note** (drift, lens 6). The "Known changes in behavior" list is in this proposal only. Closes with: a three-line note in the module docstring of `dev/tools/test_graph_run.py` that a failure at a changed key no longer blocks a later pass, and that converted records have no commit, so the unguarded list and the miss report stay empty for them.

**Open points for the Maintainer (not defects)**

- **Blobs.** Revision 2 item 3 says the `blobs` folder goes. The Implementer kept `blobs/` for conversion and pruning, and says so. This is a lighter mechanism that still delivers every outcome, so I count it as no scope reduction. Remove it once every host has converted its store.
- **Untested conversion.** The format 3 import has no test, and conversion of the real store has not run. A snapshot with a missing blob drops its records, so those files read stale and rerun. That is safe, but some greens may be lost. A scratch-tree test of a format 9 board with one missing blob would cover it.
- **Shipped docs.** `dev/modules/test-graph.md` has no "snapshot" mention (grep). I did not find a stale mention outside finding 1, so the Implementer's "not reread" gap looks empty.

**Not run.** No graph run on any host. No mutation or planted-fault run of the new green rule. No test of the conversion against a real format 9 store.
Plan removed at `v0.9.1`; read it with `git show v0.9.1:dev/plans/archive/2026-11-30-results-store-promise-block-hashes.md`.
