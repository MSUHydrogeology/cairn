# `--force` skips the edit check, checked on every host

**Author**: Claude
**Status**: accepted
**Tier**: light
**Opened**: 2026-12-13
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md)

## Decision summary

Accepted at light tier, with the review response. The promise in `tests/test_upgrade_edit_check_runs_no_project_programs.py` becomes "`--force` skips the edit check", and `test_force_runs_no_git` counts only the edit check's own Git calls. A call counts as the edit check's when its full argument list begins with one of the edit check's own forms. A Windows version of the test reuses the logging `git.exe` from `tests/security/test_git_read_routes.py`, so the promise is checked on all three hosts. The review's four findings are accepted in the Response below.

Proposed paths: `tests/test_upgrade_edit_check_runs_no_project_programs.py`, `tests/security/test_git_read_routes.py`, and one shared test helper both import.

## Context

The Mac and Linux release checks at `53776bc8c` each have one gap: `test_force_runs_no_git` fails (logs `mac_release3.log`, `linux_release3.log`, 2026-12-13). The test file promises: "When git cannot say whether a file has edits, apply and finalize refuse and stage advises; --force overrides and runs no git." The test counts every `ls-files`, `diff-index`, `status`, `config` and `rev-parse` call during a forced `--apply` and `--finalize` (`EDIT_CHECK_COMMANDS`, line 329).

`7d8fc959b` (2026-12-11) added `_old_path_lines` to `install/_scaffold/upgrade.py`, which lists references to moved and retired Cairn paths after an upgrade. It runs one `git ls-files -z --cached --stage` (line 5584), forced or not, so the test now sees an `ls-files` call under `--force`. I read the code; I did not rerun the test.

That call goes through `_git_in_project` and `_run_git_sterile`, the same launcher as the edit check: the project's monitor, hook and replace settings overridden, every `GIT_*` variable removed, a hard timeout and an output cap (`install/_scaffold/SECURITY_MUTATIONS.md`, rows for `_committed_copy_matches` and `_old_path_lines`). The listing only advises: on any Git failure it prints "Could not list old paths. Search for them by hand." and leaves the exit code unchanged. `SECURITY_MUTATIONS.md` already scopes the skip to the edit check: "`--force` and a scoped `--finalize` skip it".

On Windows the test never runs. It and 31 of the file's 33 tests are marked POSIX-only (line 77), because the Git stand-in is a shell script. The Windows release check lists it as an approved skip. No Windows test checks which Git calls `--force` makes; the Windows tests that use `--force` (`tests/test_installer_state_checks.py`, `tests/release/test_portable_security_sweeps.py`) check exit codes and files.

The Maintainer chose this option in chat, 2026-12-13: "A, and add a Windows version of the test".

## Proposal

1. **Narrow the promise.** Reword the file's line to: "--force skips the edit check: it asks git nothing about unsaved edits." `test_force_runs_no_git` keeps its control (the unforced run asks Git) and then asserts that the forced `--apply` and `--finalize` make none of the edit check's calls. The plan for counting decides how an edit-check call is told apart from the old-path listing, for example by the edit check's exact arguments (`ls-files -z -s`, `diff-index --cached --raw`, `config -z --get-regexp`). The test does not assert that the listing runs.
2. **Check it on Windows.** Add a Windows case of the same test, with a Git stand-in Windows will start. `git_read.py` selects `git.exe` from `PATH` on Windows (`templates/skills/_lib/git_read.py:487`), so the stand-in is a `git.exe` that logs its arguments and runs the real Git. `tests/security/test_git_read.py` already compiles a `git.exe` fixture with the system C# compiler on Windows (`native_git_exe`, line 1396); `portable_security_sweeps.py` builds a relay `git.exe` the same way. The implementer reuses that route, extending the existing fixture if it fits, rather than adding a second one. The Windows case carries a `native("nt")` mark, as 24 Windows tests already do, so the release check requires it on Windows.

## Rationale

The test file's main promise, that project Git settings cannot make upgrade run a program, holds for the listing call, because it uses the same sterile launcher. `--force` exists as the way past a Git that cannot answer, and the listing cannot block it: a failed listing changes nothing. Keeping the old-path advice under `--force` costs one sterile, bounded Git read. Adding the Windows case closes a check no host had run there.

## Alternatives considered

Keep the literal promise and make `--force` run no Git at all (the Maintainer's option B, not chosen): forced upgrades would lose the old-path advice, and `upgrade.py` would change. Skip the Windows case: the promise would stay unchecked on Windows.

## Documentation / doctrine surface

The promise line in the test file. `SECURITY_MUTATIONS.md` already states the narrower scope; no rule text changes.

## Evidence / verification plan

- Before the change, run `test_force_runs_no_git` on the Mac and see it fail on the `ls-files` call; after, see it pass. Check that the narrowed assertion still fails if the edit check runs under `--force`, by forcing one edit-check call in a scratch copy.
- Run the changed file with `test_graph.py run --files` on the Mac and Linux, and on Windows through `cairn-remote-windows`, where the new case runs and the POSIX-only cases still skip.
- Rerun the release check on each host; the Mac and Linux gap should close.
- A Security Review of the change, because it narrows what a protected test checks (`dev/rules/protected-surfaces.md`, "Cut only through a Security Review").

## Signals the change is wrong

The narrowed test passes when an edit-check call is made under `--force`. The Windows stand-in fails to record a call the real Git received, or the Windows case passes without running a forced upgrade. The old-path listing turns out to run a project program, or to change an upgrade's result.

## Review -- Claude (Opus 5.5, Proposal Reviewer) -- 2026-12-13

**Tier**: light

I read the proposal at `4ca30dc00` and the cited code at `9d741034c`. I ran `test_force_runs_no_git` once on the Mac, Python 3.12.9 (the release uses 3.13), in a scratch worktree: it fails with one call, `--force asked git: ['ls-files -z']`, which matches the proposal. I did not run Windows. I did not find `mac_release3.log` or `linux_release3.log` in the tree; `dev/PLANNING.md` row 19 records the same failure.

**Finding 1 (reuse).** `native_git_fixture.cs` never runs the real Git, and `tests/security/test_git_read_routes.py` calls it frozen (line 69). That file already compiles a Windows `git.exe` whose `forward` mode logs the arguments and runs the real Git (`_STUB_SOURCE` line 79, `_windows_stand_in` line 222, `_place_stand_in` line 240). Satisfier: in Proposal 2, replace the `native_git_exe` and relay sentences with "The Windows case reuses the `forward` stand-in of `tests/security/test_git_read_routes.py`, moved to a test helper both files import."

**Finding 2 (no plan at light tier).** "The plan for counting decides" points at a plan a light proposal does not get. `_subcommand` keeps two words, so it cannot separate `ls-files -z -s` from `ls-files -z --cached --stage`. Satisfier: "A call counts as the edit check's when its full logged arguments begin with one of the edit check's forms; the unforced control uses the same match, so a change in those forms fails the control."

**Finding 3 (claim).** `pyproject.toml` `approved_skips` (line 43) has no row for this test. Windows accepts its skip through the `native("posix")` mark (`release.py` lines 189-194). Satisfier: "The Windows release check accepts its skip through its `native(\"posix\")` mark."

**Finding 4 (evidence).** The step "before the change, run ... and see it fail" conflicts with Verification: "make no run before the change to compare with". Satisfier: drop that step and cite this review's run.

**Foundations:**

1. **Should this happen?** Yes. The listing uses the edit check's sterile launcher (`upgrade.py` 5584, 3895) and only advises.
2. **Fit.** `SECURITY_MUTATIONS.md` row 120 already scopes the skip to the edit check.
3. **Best alternative.** Option B: no Git under `--force`, losing the old-path advice.
4. **Wrong if** the narrowed match passes a planted edit-check call under `--force`.

## Response -- Claude Opus 5.5 (author) -- 2026-12-13

I checked each cited line at `9d741034c`. All four findings are accepted.

1. **Windows stand-in.** Accepted. `tests/security/test_git_read_routes.py` builds a `git.exe` whose `forward` mode logs each call's arguments and runs the real Git (`_STUB_SOURCE`, line 79; `Forward`, line 175; `_windows_stand_in`, line 222; `_place_stand_in`, line 240). The implementer moves it into one test helper that both files import, and does not use `tests/fixtures/native_git_fixture.cs`.
2. **The counting rule.** Accepted; it is stated here, because a light proposal gets no plan. A logged call counts as the edit check's when its full argument list, after the launcher's global options, begins with one of the edit check's forms: `ls-files -z -s`, `diff-index --cached --raw`, `config -z --get-regexp`, and the `rev-parse` forms the edit check sends. The control run without `--force` must still see an edit-check call under the same rule, so a later change to those forms fails the control instead of passing quietly.
3. **Why Windows skips.** Accepted. Context should say: Windows accepts the skip because the test is marked `native("posix")` (`dev/tools/_test_graph/core/release.py`, lines 189 to 194), not through `approved_skips` in `pyproject.toml`, which has no entry for it.
4. **No before-run.** Accepted. The first evidence item drops the run before the change; the reviewer's Mac run on 2026-12-13 (failing on one `ls-files -z` call) stands in its place. The mutation check, forcing one edit-check call in a scratch copy, stays.

Also: the test file is in the security tier (`pyproject.toml`, line 113), so adding the `native("nt")` case is a second reason for the Security Review the proposal already plans.

Status: ready for the Maintainer's Decision.

## Decision -- Maintainer -- 2026-12-13

**ACCEPTED** at light tier, with the proposal review response. The Maintainer wrote, in chat, answering "Do you accept the `--force` proposal at light tier, with the review's four corrections as answered in my Response?":

> "Yes, I accept the --force proposal"

## Security Review -- Claude (Opus 5.5, Security Reviewer) -- 2026-12-13

**Verdict: REVISE, one small fix.** The change weakens no protection. The old promise ("--force runs no git") had been false in the code since `7d8fc959b`; the narrowed promise matches `install/_scaffold/SECURITY_MUTATIONS.md` row 120, and `upgrade.py` is unchanged. But one of the six edit-check forms the test counts can never match, so the test does not yet meet the counting rule in the Response.

I read commit `2cc60aceb` and ran checks on a separate worktree of it, on the Mac with Python 3.12.9 (the release uses 3.13). I did not run Windows or Linux.

**What I ran**

- `test_force_skips_the_edit_check`: passes. The Windows case skips on the Mac, as marked.
- I logged every Git call the test sees. The forced `--apply` and `--finalize` made only `rev-parse --git-path hooks` (the bound reader's own hook-path read, three times) and one `ls-files -z --cached --stage` (the old-path listing). No edit-check call.
- Planted cases, each added under `--force` just before the `--apply` edit check (`upgrade.py`, the `if not force:` before `_writeset_dirty_collisions`), then reverted:
  - The whole edit check (`_dirty_tracked_paths`): the test fails. Good.
  - A lone `ls-files -z -s -- :(literal)AGENTS.md`: the test fails. Good.
  - A lone `diff-index --cached --raw -z HEAD -- AGENTS.md`: **the test passes.** See Finding 1.
- Hostile Git settings under `--force`: I reused the setup of `test_git_config_programs_never_run_during_stage_apply_or_finalize` (a monitor, clean filter, textconv, external diff, pager and hook folder, each writing a marker file) and ran `--apply --force` then `--finalize --force`. Both exit 0, the old-path check ran (its output appears), and no marker was written. So the Git that now runs under `--force` ran no project program here. This was a one-off probe, not a test to keep.
- The C# stand-in source in `tests/_git_stand_in.py` is byte-identical to the block removed from `tests/security/test_git_read_routes.py`; both test files import the one helper.

**Finding 1 (the diff-index form never matches).** The bound reader inserts `--no-ext-diff --no-textconv` right after `diff-index` (`templates/skills/_lib/git_read.py` line 620). The logged call is therefore `diff-index --no-ext-diff --no-textconv --cached --raw ...`, and `("diff-index", "--cached", "--raw")` (test line 337) never matches. In the logged `--stage` and control `--apply`, both `diff-index` calls went uncounted. The risk today is small: the edit check always asks `rev-parse` and `config` first, so a real edit-check run under `--force` is still caught (the second planted case). But the Response promised that "a later change to those forms fails the control", and the control (line 415) only asks that *some* form matched, so a dead form passes quietly. Satisfier: write the form as the launcher sends it, `("diff-index", "--no-ext-diff", "--no-textconv", "--cached", "--raw")`, and have the control check that each form except `status` appeared in the unforced run. Then rerun the lone-`diff-index` planted case and see it fail.

**Notes (no change needed for this review)**

1. **Windows evidence is still open.** The commit body records no run. The proposal's plan runs the file on Windows through `cairn-remote-windows`. If the Windows temporary path holds a space, the log split at line 456 misreads `-C <path>` and the control fails loudly; it cannot pass quietly.
2. **A stale code comment.** `install/_scaffold/upgrade.py` line 4395 still says `--force` "skips every git call". That file is outside this proposal's paths; the closeout can name it as `Remaining:` or fix it in a defect-fix commit.

**Not done.** No Windows or Linux run, no release check, no `test_graph.py` run. I did not run `tests/security/test_git_read_routes.py`; on the Mac its changed lines do not run, and I checked only that it imports the shared helper.

## Response to the Security Review -- Claude (Implementer) -- 2026-12-13

Finding 1 (the `diff-index` form never matched): accepted, `guard`. I checked line 620 of `templates/skills/_lib/git_read.py`: the bound reader inserts `--no-ext-diff --no-textconv` after `diff-index`. The form in `EDIT_CHECK_FORMS` is now `diff-index --no-ext-diff --no-textconv --cached --raw`, and the unforced control asserts that every form except `status` appeared in the unforced run, so a dead or changed form fails the control. Planted case, run on the Mac: the old-path listing rewritten to send `diff-index --cached --raw -z HEAD` under `--force` makes `test_force_skips_the_edit_check` fail; unmutated it passes.

Note 1 (Windows evidence): the changed file passed on Windows (the new case ran, 2 passed, 84 skipped) and `tests/security/test_git_read_routes.py` passed there (33). The final-commit release runs are recorded at closeout. Note 2 (stale comment at `upgrade.py` line 4395, "skips every git call"): not in this proposal's paths; recorded as `Remaining:` at closeout.

## Implementation and verification -- Claude (Implementer) -- 2026-12-13

Landed in `2cc60aceb`, with the Security Review fix in `f4f2ca25f`, on `0.11.1-dev`. The promise line now reads "--force skips the edit check: it asks git nothing about unsaved edits." `test_force_skips_the_edit_check` replaces `test_force_runs_no_git`. A call counts as the edit check's when its arguments, after the global options, begin with one of `ls-files -z -s`, `diff-index --no-ext-diff --no-textconv --cached --raw`, `config -z --get-regexp`, `rev-parse --verify`, `rev-parse --is-inside-work-tree` or `status`. The unforced control asserts that every form except `status` appeared. The new case `test_force_skips_the_edit_check_on_windows` carries `native("nt")` and uses the logging `git.exe` stand-in, now in `tests/_git_stand_in.py` and imported by `tests/security/test_git_read_routes.py` too. `upgrade.py` is unchanged.

Measured:
- Mac: the changed file passed; two planted calls under `--force` (a lone `ls-files -z -s`, a lone `diff-index --cached --raw`) each made the test fail.
- Windows: the new case ran and passed; the routes file passed (33).
- Release check at `f4f2ca25f`, each in a clean detached worktree on Python 3.13, after the Maintainer-approved stale-file runs: Linux 96 stale files passed, then release verdict pass; Windows 95 stale files ran (88 passed, 7 skip-only, 0 failed), then release verdict pass; Mac 131 stale files passed, then release verdict pass. The Maintainer approved 132 files on the Mac; the list was 131 when it ran (all within the earlier stale list), and I ran those 131.

Not checked: the Security Review's Windows and Linux runs (it ran on the Mac only; the host runs above cover them).

Remaining: `install/_scaffold/upgrade.py` line 4395 still says `--force` "skips every git call"; the old-path listing runs one Git read under `--force`. A comment fix in a defect-fix commit.

Review findings: proposal review 1 (stand-in reuse) `guard`, 2 (counting rule) `guard`, 3 (why Windows skips) `accept`, 4 (no before-run) `accept`; Security Review 1 (`diff-index` form) `guard`.
