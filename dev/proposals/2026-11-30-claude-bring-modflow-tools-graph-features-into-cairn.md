# Bring modflow_tools' test graph features into Cairn's copy

**Author**: Claude Sonnet 5.5 (`claude-sonnet-5-5`), Implementation
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: standard. It changes how the graph locks and prunes its evidence store, which release certification reads; it touches no pinned file today.
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-30
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md

## Decision summary

Four things that only modflow_tools' copy of the test graph does move into Cairn's copy, so modflow_tools can later copy Cairn's files unchanged.

**Terms.** The *graph* is `dev/tools/test_graph.py` and its sibling files. The *store* is the folder `test-graph/` in the shared `.git` directory, where the graph keeps its *board* (one JSON file per operating system) and *blobs* (copies of source files, named by Git hash). The *roster* is Cairn's list of which host runs which test file at certification (`tests/test_tiers.json`, moving to `tests/test_graph.toml` under the open roster proposal).

**What moves.**

1. **A bug fix.** Cairn's `coverage` command asks Git for renames with `local=True`, but Cairn's `_run_git` has no such option. The call raises `TypeError`.
2. **A store lock that waits and survives a crash.** Cairn's lock is a file made with exclusive create. A second writer fails at once and loses its results. A writer killed mid-write leaves the file, and every later write fails until someone deletes it.
3. **Safer blob pruning.** Cairn deletes every blob its own board does not name. modflow_tools first reads the other operating systems' boards in the same store.
4. **Host applicability from the test file itself.** A test file whose module-level `pytestmark` plainly skips the whole file on this operating system is left out of `status`, `run` and non-release `certify`. A project then needs no roster for this.

**Not moving.** `_protect_named_results`. Cairn already has the same protection, applied to every run (see Context).

**Costs.** One test in `tests/test_test_graph_port.py` changes meaning (the held-lock case). Older Cairn checkouts that share a store refuse to write once the new lock file stays in place.

**Choices** (recommendations first; question 1 is not yet decided):

1. **Is Cairn's copy the single upstream for the test graph tool, with modflow_tools copying it byte for byte?** Default: yes. If no, this proposal is unnecessary and the items below go to modflow_tools' own backlog. **Answered by the Maintainer in chat, 2026-11-30: yes, Cairn's version is the single upstream source, once complete.** Their earlier words, relayed by the modflow_tools session: "Cairn's copy should be the single source, provided it completely implements what we have here. The goal will be eventually that we adopt the shipped version of Cairn's." So yes comes with the condition "once complete": Cairn must cover everything modflow_tools' copy does. Each "not moving" item (`_protect_named_results`, the `rollback` writer case, the link-reporting probe in item 5) therefore needs evidence that Cairn's equivalent fully covers it, shown by a named test or a probe result, not a claim; the plan records that evidence, and an item without it moves.
2. **Lock design.** (a) Hold an operating-system lock on a file that stays in place (recommended). (b) Keep exclusive create and only add waiting.
3. **Pruning.** (a) Include the other-board read (recommended; small). (b) Skip it, since Cairn certifies from a separate clone on each host.
4. **Applicability.** (a) Derived from the file's own skip mark when no roster is consulted; the roster alone decides when it is (recommended). (b) Merge the two per file.

The Maintainer said choices 2 to 4 are not theirs to answer (chat, 2026-11-30): the author and reviewers settle them, and the recommendations stand unless a review changes one.

## Context

Read on 2026-11-30. modflow_tools' copy of `test_graph_certify.py` is already identical (adopted 2026-11-25). Everything below is a difference in the other files. Cairn's copy is far ahead in most (release certification, typed Markdown IDs, skip provenance, a routine file limit); those flow to modflow_tools when it adopts and need nothing here.

**Writer lock.** Cairn: `_WRITER_LOCK` (`dev/tools/test_graph_run.py` line 101); `write_board` makes the file with `pathLock.open('xb')` (line 793), prints "the test graph store has a writer lock" and returns at once if it exists (line 796), and deletes it at the end (line 855). modflow_tools: `_writer_lock` takes an operating-system lock (`fcntl.flock`, or `msvcrt.locking` on Windows) on a file that stays, refuses a link or non-regular file, retries for `_LOCK_TIMEOUT` = 10 s, and wraps `write_board` around `_write_locked_board`. Missing in Cairn: waiting; recovery from a killed writer; and a plain file already there is not a lock. The last one matters for adoption. I measured modflow_tools' live store: it holds a 0-byte `writer.lock` (dated 26 Nov). Cairn's `_move_earlier_store` (line 188) moves that whole folder to `test-graph/`, so Cairn's exclusive create would then fail on it forever.

**Blob pruning.** Cairn builds the set of blobs to keep from its own board only (line 836). modflow_tools' `_store_blob_references` also reads each other `board-*.json` (at most `_MAX_PLATFORM_BOARDS` = 16), and declines to prune if any is unreadable or oversized. This only matters when two operating systems share one `.git` directory (a shared folder or virtual machine). `dev/rules/certifying-runs.md` asks for a separate clone per host, so I rate it low-probability but cheap, and it deletes evidence.

**Named-run protection.** modflow_tools' `_protect_named_results` keeps verdicts a named `--files` publication must not change, and drops a late pass if a newer failure arrived or history expired. Cairn's `_save_run` (line 2953) does this for every run, not only named ones: `_positive_block_reason` (line 2937) drops a late pass, and the `protected` set is every verdict not in the results, checked again after merge. Cairn also refuses a pass if the board restarted after launch, which modflow_tools lacks. The recipe (`_read_recipe`, `_write_recipe`) and the routine file limit (`_scope_refusal`, line 2807) act before launch and at resume. Neither touches publication. So the two do not both claim named runs, and no port is needed. Cairn's existing tests cover it: `test_unnamed_pass_cannot_displace_a_newer_failure`, `test_an_evicted_guard_failure_cannot_restore_an_older_pass`, `test_a_late_positive_is_refused_after_a_board_restart_or_expired_history`.

**Applicability.** modflow_tools' `_applicable_paths` drops a test file when `_excluded_on_platform` finds a whole-module `pytestmark` of `skipif` marks. It accepts only literal `os.name` or `sys.platform` comparisons, a string `reason`, direct imports, and companion marks registered in the pytest settings. It declines when pytest skipping is disabled. Cairn lists every test file (`_is_listed`, line 999) and uses the roster only for release certification and for `--cross-platform --files` (`_ordinary_roster`, line 2417). I found no Cairn test file with such a mark by itself. `tests/test_session_binding_untracked.py` and `tests/test_session_binding_gate_and_printing_hold.py` pair `os.name == "nt"` with a template-presence mark, which the recognizer refuses, so they stay listed. The plan must confirm this by comparing `status` counts before and after.

## Proposal

**1. Fix `_run_git`.** Add the `local` keyword to `_run_git` in `dev/tools/test_graph.py` (line 552): when true, set `GIT_NO_LAZY_FETCH`, `GIT_ALLOW_PROTOCOL` and `GIT_NO_REPLACE_OBJECTS`, as modflow_tools does. Add the missing `coverage` and `lookup` lines to the module header. The caller is `_renames` in `dev/tools/test_graph_coverage.py` (line 159).

**2. Lock.** Replace the `xb` block and the lock deletion in `write_board` with `_writer_lock(pathStore)`, a context manager. It keeps Cairn's plain-path checks (`_store_is_plain`, `_is_plain`), opens the file without following links, takes the operating-system lock, retries for `_LOCK_TIMEOUT`, then fails with the same message. It never deletes the file. `prepare` and `published` run inside it, so `_write_recipe` stays under the lock. If choice 2(b) wins, keep `xb`, add the wait, and record the stale-file hole as known.

**3. Prune.** Add `_store_blob_references(pathStore, pathBoard, board)` and `_MAX_PLATFORM_BOARDS`. It strips Cairn's `md-file:` tag and accepts `md-other:` IDs as Cairn's validator does (`_MARKDOWN_ID`, line 110), so a mixed-tag board is not misread. Any doubt means no pruning.

**4. Applicability.** Port `_platform_comparison`, `_plain_platform_imports`, `_excluded_on_platform`, `_platform_companions` and `_applicable_paths`. Cairn already has `_pytest_settings` and `_setting_args`. Compute the excluded set once per run from the tree and carry it in `config` under one new key, as Cairn does for `ordinaryPlatform` and `ordinaryReleaseOnly`. Only the ordinary paths set it: `run` with no certification candidate, `status`, and `certify` without `--release`. Use it in `board_report` (line 1120), the canary parts (lines 1459, 1475), `_test_paths` (line 1521) and `_ordinary_roster`. `_named_paths` must validate against the full listing first, then filter, so a named excluded file is "deselected", not refused. `certify` prints a "platform exclusions" count.

**Which wins.** If the roster is consulted, it alone decides. That is any release path, and `--cross-platform --files`. The derived exclusion is not set there, so a file the roster requires for a host still runs and records its skip evidence. If no roster is consulted, the derived exclusion applies. A project with no roster needs nothing. I chose this over merging per file because the roster has no "runs everywhere" entry: silence means the default, so a per-file merge cannot tell a declaration from a default. A roster that places a file on a host its own mark skips fails loud (all cases skip, so it never passes), not silent.

**5. Probe, then port only if needed.** modflow_tools lists links and unreadable folders under walked roots as refused entries when reading declarations (`_list_worktree`); Cairn skips them. Run modflow_tools' `test_guard_audit_reports_links_even_when_their_blob_matches_a_readable_document` against Cairn's copy. Port the code only if it fails.

**Sequencing.** Items 1 to 3 do not depend on the roster. They form plan 1 and may land now. Item 4 rewrites `_ordinary_roster` and sits beside `_tier_files`, which the roster proposal (`2026-11-30-claude-fold-the-tier-roster-into-the-graph.md`) replaces with in-process calls. It is plan 2 and lands after that plan, or is written against `test_graph_roster.py`. Item 5 rides with plan 1 if the probe fails.

**Out of scope (modflow_tools side).** Adopt the tool as Cairn ships it (the end state; not a hand copy); move `[tool.test_graph]` to `tests/test_graph.toml`; keep its 0-byte `writer.lock` (harmless after item 2); and plan for a one-time full run, since its live board uses `decl-file:` IDs that Cairn's validator does not read (48 in the board I read), and for the new routine file limit (default 10) and Cairn's environment-variable names in shared code.

Proposed paths:
- `tests/test_graph.toml`

## Rationale

modflow_tools found these gaps by running the tool in a second project. Moving them upstream means one tool, not two that drift. The derived rule is kept small and conservative: unknown syntax leaves a file listed.

## Alternatives considered

- **Port nothing; modflow_tools keeps its fork.** It costs a permanent merge of 3,000-line files by hand, and Cairn keeps the `local=True` crash.
- **Port `_protect_named_results` as well.** It would run beside `_positive_block_reason` and double-refuse the same late pass. Rejected.
- **Make the roster the only applicability source.** Then modflow_tools needs a roster; it has none and has no use for one.

## Documentation / doctrine surface

Descriptive: `dev/rules/testing.md` and `dev/rules/certifying-runs.md` (a file left out for its own skip mark; the lock waits up to 10 s); `tests/README.md`. No doctrine change.

## Evidence / verification plan

Run the graph's own tests with targeted plain `pytest` on `tests/test_test_graph_port.py`, as `dev/rules/testing.md` requires for runner files. Run the lock tests on a Windows host (modflow_tools' lock code was not checked there).

### Tests required

New, in `tests/test_test_graph_port.py` (fixture `graph_root`):

- `test_coverage_between_two_commits_follows_a_renamed_test` (item 1).
- `test_a_leftover_writer_lock_file_does_not_block_a_write` (a 0-byte file and one holding `b"held"`; the file remains).
- `test_a_second_writer_waits_and_both_results_are_recorded`, and `test_a_writer_that_cannot_lock_in_time_records_nothing` (in-process, with `_LOCK_TIMEOUT` shortened; board bytes unchanged).
- `test_pruning_keeps_blobs_named_by_another_platform_board`, and one case where another board is unreadable and nothing is pruned.
- `test_a_whole_module_os_skip_leaves_the_file_out_of_status_run_and_certify` (LF and CRLF).
- `test_a_disputed_os_skip_declaration_stays_listed` (tuple, no reason, rebound name, invalid companion mark, skipping disabled).
- `test_a_named_excluded_file_is_deselected_not_refused`.
- `test_the_roster_decides_when_it_is_consulted` (roster lists a file its mark skips; release collection and `--cross-platform --files` still run it).

Changed: the held-lock part of `test_newer_graph_store_is_left_intact_at_both_boundaries` (line 1249), which held the file `b"held"` and expected a refusal.

Not carried: modflow_tools' `rollback` writer case. Cairn leaves a failed write's blobs until the next successful write prunes them.

### Examples / smoke checks

`status` counts for Cairn before and after item 4 (expect no change); one `run --files` on each host.

#### Security preflight

- **S1.** The lock path is a link or a folder: refuse, as modflow_tools' checks do.
- **S2.** Pruning deletes only 40-hex regular files, never links, and only after a valid read of every other board.
- **S3.** The excluded set reads source with `ast` only; nothing is imported or run.

### Independent scientific check

N/A: no scientific assumption or result touched.

## Signals the change is wrong

A Cairn `status` count changes at item 4. A second writer still loses results. A release verdict loses a file the roster requires.

## Scope delta

**Scope delta**: none.

## Assurance path

**Assurance path**: high-assurance for items 2 and 3 (store writes and deletion); standard for the rest.

**Not checked:** I ran no test. I did not run the lock code on Windows. I did not trace whether Cairn's coverage already reports links under walked roots (item 5). I did not check how an older Cairn checkout reacts to the persistent lock file beyond reading line 793: it would refuse with the existing message until updated.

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
