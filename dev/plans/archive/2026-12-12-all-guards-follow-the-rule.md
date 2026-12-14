# Plan: Rewrite every guard to follow the current guard rule

**Source proposal**: [dev/proposals/archive/2026-12-12-claude-all-guards-follow-the-rule.md](../../proposals/archive/2026-12-12-claude-all-guards-follow-the-rule.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Build summary

Every module-level `Guards:` list in the 165 Python test files under `tests/` and the two adopter examples names only what its tests check, with a reason line for each whole-file or folder guard.

## What exists

Read at `eb4fee05d`. An AST read of module docstrings finds 165 files under `tests/` with a `Guards:` list and 1,838 entry lines (the proposal's 1,837 at `ae76a1401` used a slightly different line count). By folder: 112 at the top of `tests/`, 31 in `tests/release/` (all release-only on this host, `test_graph.py roster release-only`), 7 in `tests/contract/`, 6 in `tests/unit/`, 5 in `tests/security/`, 4 in `tests/integration/`. The two examples, `examples/minimal/test_greet.py` and `examples/scientific-minimal/test_water_budget.py`, have whole-file guards and no reason lines.

- **The rule.** `dev/rules/testing.md` > "Link the check to what it guards": a guard names a function whose own behavior an assertion depends on, a table whose row the test checks, or a file read as data, run as a program or loaded by path. Setup-only and read-back-only calls are not guarded. Each whole-file or folder guard gets a line under `Whole-file guard reasons:` as `<path> — <label>`, the label one of `document`, `program`, `copy`, `computed-load`, `folder`. `tests/test_board.py` shows the form.
- **The audit.** A read-only audit, measured at `5ac50d261`, read 353 links: 325 to the 42 names or files guarded by six or more test files (outside the first pass's 19), and the first pass's 28 undecided links. It keeps 160 and drops 193, and leaves none undecided. Its per-link list is the scratch file `/private/tmp/claude-501/s/527265470736/scratchpad/guard-audit-2.txt`. It is not committed; the closeout records its counts.
- **Protected tests.** `dev/rules/protected-surfaces.md` cuts these only through a Security Review: the 13 `SECURITY_FAMILY` files in `tests/security_manifest.py`; files with `native` marks (37 under `tests/` by `grep`); tests of the high-risk surfaces that rule lists; and tests that a release document, `install/SAFETY.md`, `install/_scaffold/SECURITY_MUTATIONS.md` or a shipped file names as a guard.
- **The guard check.** `test_graph.py coverage --current` prints `unresolved-guard`, `ambiguous-guard` and `unreadable-guard` rows; there were 33 at `e74585fb0`. It also prints an `uncovered` row for a promised function no test guards (162 at `dce48182b`, Plan Reviewer), which is what a wrong removal leaves. `examples/` is a code root, so neither row kind reads the two examples' guards.
- **Other hosts.** `pyproject.toml` names two launchers, `cairn-remote-linux` and `cairn-remote-windows`; `dev/tools/remote.py` syncs the checkout to a host and runs a command there. `run --release` refuses `--launcher`, so a host's release-only files run on that host.
- **Other work on the same files.**
  - Function-promise readers (implementing; claimed): `tests/test_native_runners.py`, `tests/test_test_graph_matlab_reader.py`.
  - Protect the selection rules (in code review): `tests/unit/test_test_graph_select.py`, `tests/test_test_graph_matlab_reader.py`.
  - Codex's code-map package plan (awaiting plan review; not named in the proposal): `tests/security/test_code_map.py`, `tests/test_code_map_outline.py`, `tests/test_reference_scripts.py`, `tests/unit/test_install_components.py`.

**Planned symbols.** None. The pass edits docstrings only; its checks are scratch scripts that are not kept.

## The work

Declare each step (`intent.py stage --plan dev/plans/archive/2026-12-12-all-guards-follow-the-rule.md --step <n>`) and claim each batch's files before editing them.

**Who does what.** One implementer agent at medium tier does steps 1 to 4, 6 and 8, batch by batch. One Security Reviewer at high tier does step 5. One independent code reviewer at medium tier does step 7.

1. **Baseline.** At the pass's base commit, record the set of unresolved, ambiguous, unreadable and `uncovered` rows from `coverage --current`, and the `select` count for each of the 54 names guarded by six or more files (edit the function's body or the table's value in a throwaway worktree, run `test_graph.py select <base>`, count test files; the first pass's method). List the protected files in the pass by the four tests above.
2. **The pass, in six batches.**
   1. `tests/unit/`, `tests/contract/`, `tests/integration/`, `tests/security/` and the two examples (24 files).
   2. `tests/release/` (31).
   3. Top-level `tests/test_api_access_security.py` through `tests/test_inventory_digest_contract.py` (28).
   4. `tests/test_issue_capture_bootstrap.py` through `tests/test_reference_cli.py` (28).
   5. `tests/test_reference_graph_components.py` through `tests/test_session_interpreter.py` (28).
   6. `tests/test_session_kernel.py` through `tests/test_web_hosting_security.py` (28).

   For each file: read the tests' assertions; keep a guard only if it names what a test checks; remove setup-only and read-back-only guards; add a checked function the list does not name; narrow a whole file to its functions where function guards can name them; give each remaining whole-file or folder guard its reason line. Use the audit's decision for each link it covers. A link the reading cannot decide keeps its guard and goes on the undecided list. Edit only module-level `Guards:` lists and `Whole-file guard reasons:` lines; `Guards:` text inside a test's string data is test code and stays.
3. **Landing each batch.** Make the edits in a detached worktree at the shared tip, outside the checkout. In it, check that each changed file's syntax tree, less its module docstring, equals the base's, and that `coverage --current` shows no unresolved, ambiguous or unreadable row outside the baseline set. For each new `uncovered` row, re-read the removed link: restore the guard if a test checks that function, else list the row for the closeout. The two examples are checked by reading only. Then, in the shared checkout: claim the batch's files; confirm none changed since the worktree's base (`git diff <base> HEAD -- <files>` is empty; redo any that did from the current tip); apply the worktree's patch; commit by explicit paths, one commit per batch, the protected files of the batch named in its body. Remove the worktree after checking it holds nothing unrecorded. Never amend, reset, rebase or stash.
4. **Files another session holds.** Skip a file while another session's active claim covers it (`intent.py list`). Do the skipped files as a seventh batch once those claims are released, from the then-current tip. Codex's four code-map files follow the same rule: if Codex has not claimed them by batch 7, the pass edits them. A file still claimed when step 6 is due is recorded as `Remaining:` with that plan as its home.
5. **Security Review.** One review of the protected files' guard changes across the batch commits. A guard whose removal would let a security check stop rerunning for a change to the code it checks is restored in a new commit.
6. **One graph run per host.** Wait until the function-promise readers' code and the protect-selection-rules revisions have landed, so one run covers them. Then, with the bound project interpreter (`local-env.json`), run `python -B dev/tools/test_graph.py run --preview` for the count N, and `run --maintainer-approved N`; the Decision approves whatever N is. Then `run --release` for this host's stale release-only files, from a clean checkout of the final commit if the shared tree is not clean. Then Windows and Linux, as the Maintainer ordered in chat after the Decision (2026-12-12): "Get Windows and Linux up to date as well." For `windows` and `linux` in turn: `python dev/tools/remote.py sync <host>`; `run --launcher cairn-remote-<host> --preview` for that host's N; `run --launcher cairn-remote-<host> --maintainer-approved N`; then that host's release check on the host, `remote.py run <host> -- python -B dev/tools/test_graph.py run --release`. Record each host's interpreter, N, duration and result. A failure is fixed (cheap defect rule) and only its file rerun with `run --files` on that host, or it is reported in the closeout. No second whole run on any host.
7. **Code review.** Reads the batch commits against the rule and the audit list, samples links outside the audit, and checks the closing counts.
8. **Closeout.** Measure at the final pass commit: guard lines before and after; the names in six or more files before and after; `select` counts for the 54 names; `coverage --current` against the baseline set, with each new `uncovered` row; the undecided list; the audit's counts; each host's run result with interpreter, file count and duration. Add one `CHANGELOG.md` line.

Doctrine surface: none. No rule, selector or reference-model test changes.

## Scope check

Same as the proposal, with two additions. Codex's code-map package plan also edits four in-scope test files; step 4 handles it under the same claim rule as the two named implementations. Step 6 also runs Windows and Linux, on the Maintainer's order in chat after the Decision (2026-12-12): "Get Windows and Linux up to date as well."

## Shown working

- **Docstring-only.** Per batch, the syntax tree of each changed file less its module docstring equals its base's (scratch, not kept).
- **Guards resolve.** `coverage --current` shows no unresolved, ambiguous or unreadable guard row beyond the baseline set (the 33 at `e74585fb0`, re-recorded at step 1). A misspelled guard still passes its test, so this check, not the graph run, finds it.
- **No wrong removal.** Each new `uncovered` row is re-read; its guard is restored or the row is listed in the closeout.
- **Reason lines.** Per batch, a scratch read confirms each whole-file or folder guard has one reason line with one of the five labels.
- **Selection narrowed.** `select` counts for the 54 most-guarded names, before and after.
- **One graph run per host**, Mac, Windows and Linux, step 6.
- Not run: a second whole run on any host.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| 8 | claude-sonnet-5-5 | medium | 5 | 114630.5 | none | unknown | none |
| 6 | claude-opus-5-5 | high | 50 | 1619258 | none | unknown | none |
| 2 | claude-sonnet-5-5 | medium | 81 | 4824956.8 | none | unknown | none |
| 5 | claude-opus-5-5 | high | 89 | 5392408.6 | none | unknown | none |
| 2 | claude-opus-5-5 | high | 50 | 3056148.8 | none | unknown | none |
| 1 | claude-sonnet-5-5 | medium | 34 | 1132374.7 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 6 | 211077 | none | unknown | none |
| archive | claude-sonnet-5-5 | medium | 2 | 39855.1 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).

## Plan review -- Claude Opus 5.5 (claude-e4f56026, independent Reviewer) -- 2026-12-12

I read the plan at `e674d1de5` against its accepted proposal, `dev/rules/testing.md`, board row 63, `pyproject.toml` and the graph's `cli.py`, `launcher.py` and `coverage.py`, on an export and a scratch clone of `dce48182b`. An AST read confirms 165 files, 1,838 lines, the folder split and batch sizes 24, 31 and 28 four times. `SECURITY_FAMILY` has 13 files; `grep` finds 37 files with `native` marks. `coverage --current` (Python 3.12.9, 5.5 s, read-only) printed 33 `unresolved-guard` and 162 `uncovered` rows. I ran no test.

**Finding 1 (Windows and Linux).** The Maintainer ordered in chat after the Decision (2026-12-12): "Get Windows and Linux up to date as well." Board row 63 says the same. Step 6 runs this host only, and "Shown working" says "Not run: a second host". Both launchers exist (`pyproject.toml` `launchers`). `--release` refuses `--launcher` (`cli.py` lines 207-211), so a host's release-only files need its release check run on that host. Closed by quoting the order and adding to step 6: "Then, for `windows` and `linux` in turn: `remote.py sync <host>`; `run --launcher cairn-remote-<host> --preview` for that host's N; `run --launcher cairn-remote-<host> --maintainer-approved N`; then that host's release check on the host. Record each host's interpreter, N, duration and result." Drop "a second host" from "Not run".

**Finding 2 (wrong removals).** The proposal's first signal is a test that stops rerunning for code it checks. When a removal leaves a promised function with no guard, `coverage` prints an `uncovered` row (`coverage.py` lines 542 and 589). The per-batch check watches only the three guard-row kinds, so a wrong removal passes. Closed by adding `uncovered` rows to step 1's baseline and step 3's check: re-read each new row's link, restore the guard if a test checks it, else list it in the closeout.

**Observation.** `examples` is a code root, so neither check reads the two examples' guards.

**Foundations:**

1. **What already exists?** The rule, the audit, `coverage`, both remote launchers.
2. **Is the arc complete?** Not until the other two hosts are covered (Finding 1).
3. **Is there a simpler set of changes, including fewer tests?** No; one run per host is the least the order allows.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-12

1. Accepted. Step 6 now quotes the Maintainer's order and, after the Mac run, runs Windows and Linux in turn: `remote.py sync`, `run --launcher cairn-remote-<host> --preview` for N, `run --launcher cairn-remote-<host> --maintainer-approved N`, then that host's release check run on the host through `remote.py run`. Each host's interpreter, N, duration and result go in the closeout. "Shown working" no longer lists a second host as not run, and "Scope check" records the order.
2. Accepted. Step 1's baseline now records `uncovered` rows, and step 3 re-reads each new one: restore the guard if a test checks that function, else list the row for the closeout. "Shown working" adds the check.

Observation: accepted. "What exists" and step 3 say the two examples are checked by reading only, because `examples/` is a code root.

The audit list is now named in "What exists" with its counts (353 links, keep 160, drop 193, none undecided).

Status: ready-to-implement.

## Code review -- Claude Opus 5.5 (claude-e4f56026, independent Reviewer) -- 2026-12-13

I read the 13 commits (`b6d45858a` to `505bd9272`) as commits, not the shared tree, and ran read-only scratch clones of `081bb8e09` (before) and `505bd9272`. Nothing was run beyond `coverage --current` and `select`. The Security Reviewer covers the protected files; where a finding below touches one, I name it.

**Measured.** (1) A scratch AST check of every file in all 13 commits finds the tree less its module docstring identical to its parent's (0 differences). (2) `coverage --current` shows 33 `unresolved-guard` rows before and after, and none new. (3) A scratch read of 192 files at `505bd9272` finds every whole-file or folder guard has one reason line with one of the five labels, no duplicate guards, and no reason line without a guard. (4) The guard lines went from 1,838 to 1,833.

**Finding 1 (wrong removal, protected).** `4641c9031` removed `dev/modules/portable-security-sweeps.md` from `tests/release/test_portable_security_sweeps.py`, and the new `uncovered` row for it is the sign. `test_cairns_own_install_records_all_three_files_in_the_lockfile` (line 3289) reads each `EXPECTED_GROUP` destination, this file included, and compares its SHA-256 with the lockfile. That is a file read as data. Closes it: restore the guard and a `— document` reason line (the commit body listed it as "setup").

**Finding 2 (entry points dropped, protected).** `select HEAD` after a one-line edit to `dev/tools/_intent/cli.py:main` picks `test_git_read_routes.py`, `test_intents.py` and `test_session_launcher_security.py` at `081bb8e09`, and only `test_intents.py` now. Both dropped files copy every `_intent/*.py` and run `intent.py` as a program. An edit to `templates/skills/_lib/session.py:main` likewise no longer picks `test_session_launcher_security.py`, which asserts `main`'s exit code 1 and stderr text (lines 299-301). Closes it: restore `dev.tools._intent.cli.main` in both files and `templates.skills._lib.session.main` in the launcher-security file.

**Observation.** The other new `uncovered` rows (`facts.py`, `Candidate`, `git_reader`, `pytest_hash`, `Language`) match the closeout list; I read `facts.py`, `pytest_hash` and `Candidate` and judge them setup. `invalid-header` rows are new in `tests/release/test_presets.py` (its list now runs into the "Covers" prose, since the removed reasons line ended it), `tests/test_generated_output_scan.py` (`templates.modules.team-gated...scan_text`) and `tests/test_profile_grammar.py` (`install._scaffold.cli::__doc__`). Those two guards are unreadable, so they select nothing. Closes it: reword the prose, and name each as a path with `::`. The commit bodies' "no new unreadable row" omits these.

Not run: the step 6 graph runs, the 54-name `select` counts and the closeout counts (not yet due).

## Security Review -- Claude Opus 5.5 (claude-e4f56026, Security Reviewer) -- 2026-12-13

I read the 13 batch commits against their parents, the two audit lists and the test and engine code at `505bd9272`; line numbers below are at `281bfb654`. By the four tests in "What exists", 82 changed files are protected; across them the pass removed 386 guard lines and added 313. A scratch AST check of all 210 changed files finds only module docstrings changed, so no `native` mark, host or `variants` moved. Each of the eight upgrade refusal functions and the `install/_scaffold/security.py` write and read guards is still guarded by at least one test that checks it.

**Finding 1 (checked code read as setup).** The audits marked code "setup" when a test checks it through an entry point, or asserts that a whole command does *not* do something. Restored in `281bfb654`: `_head_commit` in `tests/release/test_security_check.py` (line 173 asserts the preflight head equals `git rev-parse HEAD`); `dev/tools/_session/git_state.py` and `skill_copies.py` in `tests/security/test_git_interpreter_binding_portable.py` (session-start runs both under "runs no program the repository configures", lines 291-327); `cmd_upgrade`, plus `_old_tool_hook_notes`, the Git call it makes, in `tests/test_upgrade_edit_check_runs_no_project_programs.py` (line 1069). The last is a new name, not a restore: restoring only the four-line caller would not rerun the test for an edit to the Git call.

**Code review Findings 1 and 2.** Confirmed and restored in the same commit, except `dev.tools._intent.cli.main` in `tests/test_session_launcher_security.py`: there the intent commands only prepare state, and no assertion reads their behavior.

**Observations.** (1) `tests/test_security_leaf.py` dropped seven engine files that its scan reads; none defines a pinned function, so no guard loss can hide there. (2) `_assert_fanout_contained` is imported by `install.py` and never called (audit 2, side finding 1); fan-out containment is done by `fan_out_skills` itself and tested by `test_unsafe_copy_path_fails_closed`, so this is a dead import, not a gap. (3) No test makes `skill_copies._safe_rel` refuse; that gap predates this pass.

Measured: `coverage --current` on a scratch worktree, 33 unresolved rows before and after `281bfb654`, one `uncovered` row fewer. Not run: any test. `select` lists no release-only file, so the `_head_commit` restore is checked by `coverage` only.

## Response -- Claude Sonnet 5.5 (claude-e4f56026, Implementer) -- 2026-12-13

**Security Reviewer commit.** The Security Reviewer committed restores in `281bfb654`; I made no change to those files and add nothing on top of them except as listed below.

**Code review Finding 1 (`dev/modules/portable-security-sweeps.md`).** Accepted; the guard and its `document` reason line are back in `tests/release/test_portable_security_sweeps.py` (`281bfb654`). The `uncovered` row is gone.

**Code review Finding 2 (entry points dropped).** Accepted. `281bfb654` restored `dev.tools._intent.cli.main` in `tests/security/test_git_read_routes.py` and `templates.skills._lib.session.main` in `tests/test_session_launcher_security.py`. The Security Reviewer declined `dev.tools._intent.cli.main` for the launcher-security test (the intent commands only prepare state there); I added it in this commit on the Coordinator's instruction, since it costs one rerun trigger.

**Code review Observation (`invalid-header` rows).** Fixed in this commit, and `coverage --current` now prints none of the four rows:
- `tests/release/test_presets.py`: the three `* ` bullets after the list read as list lines once the reasons line was gone; they now start `(a)`, `(b)`, `(c)`.
- `tests/test_generated_output_scan.py`: `templates.modules.team-gated.content_scan.scan_text` is now `templates/modules/team-gated/content_scan.py::scan_text`.
- `tests/test_profile_grammar.py`: `install._scaffold.cli::__doc__` is now the file `install/_scaffold/cli.py` with a `document` reason, because the test reads the module's docstring text and a function guard cannot name it. The earlier commit bodies' "no new unreadable row" was wrong for these three files.

**Security Review Finding 1 and observations.** Accepted; the restores are in `281bfb654`. Nothing further is open from the three observations (dead `_assert_fanout_contained` import, `skill_copies._safe_rel` gap and the seven engine files are not guard changes).

**Closeout list.** Still-uncovered rows from audit drops, to be recorded at closeout: `dev/tools/_test_graph/core/facts.py`, `Candidate` (`dev/tools/_test_graph/core/release.py`), `git_reader` (`dev/tools/_test_graph/core/select.py`), `pytest_hash` (`store.py` beside them), `Language` (`languages/scan.py`) (the code review judged the last four setup and read `facts.py` the same way). Not added because they would not resolve: `file::CONSTANT` entries, `reference-model/` files, a `.agents/` path, `pyproject.toml`, `_PythonReader.file_digest` and five JavaScript, Julia and R runner names. About 400 entry-point links in the second pass were kept untraced.

Status unchanged: step 6 (graph runs) and step 8 (closeout) remain.

## Closeout -- Claude Sonnet 5.5 (claude-e4f56026, Implementer) -- 2026-12-13

**Result.** Every `Guards:` list in the 165 test files and the two examples now follows the rule, and each host ran its out-of-date files once. The one open item is a failing release test, `tests/release/test_upgrade_edit_check_runs_no_project_programs.py::test_force_runs_no_git`, which waits on a Maintainer choice and is not a guard fault. Base is `eb4fee05d`; final is `53776bc8c`. Measured by me at both commits with the scratch scripts `g2/collect.py` and `count.py`, `coverage --current` in two detached worktrees, and a probe edit per name followed by `test_graph.py select`.

**Counts, base to final.**
- Guard lines in 165 test files: 1,838 to 1,841. The first six batches cut them to 1,574 (the third audit's count at `62dcf2bf6`); the third audit then added 515 checked functions the lists had not named. The count is flat because the lists now say what tests check, not because little changed.
- Entries naming a file or folder: 328 to 356; reason lines under `Whole-file guard reasons:`: 341 to 371. (The 328 and 356 are my count of entries with no `::` that look like paths, so they are approximate.)
- Names guarded by six or more files: 55 to 32 (the plan said 54; I count 55, the extra being `dev.tools._test_graph.core.select.result_keys` at exactly six). The top of the list barely moved: `cli.main` 31 to 30 files and `cmd_upgrade` 29 to 31, because tests that run those commands now name them.
- `select` counts for the 55 names (a harmless edit to each, then `select HEAD`, files counted): total 475 to 411, median 8 to 7, largest 25 to 23. 36 names select fewer files, 11 the same, 8 more. The 8 are names whose guards were added where a test checks them: `_MODULE_MAPPINGS` 16 to 17, `_compute_upgrade` 7 to 10, `verify_integrity.verify` 7 to 11, `write_install_lockfile` 9 to 13, `_cmd_finalize_lockfile` 9 to 12, `expand_preset` 6 to 8, `_write_stage` 7 to 8, `_apply_upgrade` 7 to 11. Edit-based, so it measures the selection rule for the edit I made, not every possible edit.
- `coverage --current`: `unresolved-guard` 33 to 33, the same 33 rows (diff empty). No `ambiguous-guard`, `unreadable-guard` or `invalid-header` row at either commit. `uncovered` rows 162 to 179: 22 gone and 39 new. 34 of the new rows are the Code Map package's own new files (`dev/tools/_code_map/`), which Codex's plan owns and which no guard change caused. The other five come from audit drops and were judged setup or read-back: `dev/tools/_test_graph/core/facts.py`, `Candidate` (`core/release.py`), `git_reader` (`core/select.py`), `pytest_hash` (`core/store.py`) and `Language` (`languages/scan.py`). Each stays listed here as `Remaining:` with this plan as its home.
- Audit counts. First pass: 422 links to 19 names at `3b3b01ed2`. Second pass at `5ac50d261`: 353 links, keep 160, drop 193, none undecided (it also re-decided the first pass's 28 undecided links). Third pass at `62dcf2bf6`: 1,278 links, keep 1,057, drop 221 (setup 144, read-back 26, never reached 51), none undecided, 515 missing guards added in 124 files. Undecided list: empty.

**Graph runs (step 6).** Each host ran every out-of-date file once with `--maintainer-approved N`; failures were fixed and only their files rerun. Interpreters: Mac Python 3.13.13, Linux Python 3.13.13, Windows Python 3.13.17.
- Mac: N=132, 125 passed and 7 failed in 1,421 s. The 7 were fixed in `6a3295133`; their 6 files rerun passed (220 tests, 136 s).
- Linux: N=96, 95 passed, 1 failed (`test_force_runs_no_git`), 1,354 s. Top-ups after later commits: 4 files and 1 file, all passed.
- Windows: N=91, 83 passed, 7 skipped (need a POSIX host), 1 failed (`tests/test_profile_grammar.py`, fixed in `d10d1ca5a`, rerun passed), 1,486 s. Top-ups passed.
- After `53776bc8c` each host reran its one stale file, `tests/unit/test_test_graph_select.py`: 90 passed on all three (67 s, 73 s, 62 s).
- Release check at `53776bc8c`: Mac 165 required, 164 green, 1 gap, not passed (1,322 s for the one file rerun; the earlier full run took 2,596 s). Linux 114 required, 113 green, 1 gap, not passed (1,444 s). Windows 115 required, 108 green, 7 approved skips, 0 gaps, passed (1,985 s). The one gap on Mac and Linux is `test_force_runs_no_git`: `7d8fc959b` made `upgrade --apply --force` run `git ls-files`, so a test that says it runs no git fails. That is a choice between changing the code and changing the test, so I did not touch it. The release fixes this pass made: three graph port tests on Mac (`bb3d4c399`) and two CRLF cases on Windows (`53776bc8c`, a fixture written with `write_text`).
- Not run: a second whole run on any host; the Mac release check as one fresh whole run at the final commit (its earlier full run was at `bb3d4c399`, with one file rerun after).

**Remaining.**
- `test_force_runs_no_git` fails on Mac and Linux release checks until the Maintainer chooses. Home: this plan, until chosen.
- The five `uncovered` rows above.
- About 400 entry-point links in the second pass were kept without tracing; not added because they would not resolve: `file::CONSTANT` entries, `reference-model/` files, a `.agents/` path, `pyproject.toml`, `_PythonReader.file_digest` and five JavaScript, Julia and R runner names.
- The three observations from the Security Review (dead `_assert_fanout_contained` import, no test for `skill_copies._safe_rel` refusing, seven engine files `test_security_leaf.py` reads) are not guard changes and stay as recorded.
