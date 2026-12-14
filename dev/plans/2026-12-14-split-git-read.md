# Plan: Split git_read into a package

**Source proposal**: dev/proposals/archive/2026-12-14-claude-split-git-read.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 3d5500bb0 (Claude (Reviewer), 2026-12-14); plan security bad861866 (Claude (Security Review), 2026-12-14)
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Build summary

Cairn's Git reader becomes a package of files split by job, loaded by every caller from bytes it has already checked, with the old single file removed.

## What exists

Measured at `ecd60310c` with `wc`, `grep` and `git grep`; nothing run.

- `dev/tools/git_read.py` is 2,341 lines, and `templates/skills/_lib/git_read.py` is its twin. The accepted proposal gives the line ranges by job; step 1 reprints them by function name before any cut.
- Load pattern to reuse: `tool_startup.load_source(name, path, source, ...)` (`dev/tools/tool_startup.py`) runs exactly the bytes a caller passes. `load_package` loads a folder from disk and checks no bytes, so it cannot serve here. The `_session/`, `_intent/` and `_test_graph/` splits are the model for file layout, public names and install rows.
- Callers by path today: the security launcher table and sweep in `dev/tools/_security/`, `dev/release/security_check.py` and `build_release_zip.py`, `_intent/conflict.py`, `_session/shared.py`, `archive.py`, `board.py` and the other tools found by `git grep -l git_read`, and `install/_scaffold/lockfile.py` (`_git_read_helper`), whose result `upgrade.py`, `install.py` and `layout_migration.py` reuse. Install rows sit in `install/_scaffold/config.py` (line 1986) and `layout_catalog.py` (line 121). Steps 1 and 7 re-run the search so no mention is missed.
- Private names used outside the file: `_lstat_chain`, `_checked_bytes`, `_version_probe`, `_snapshot_still_matches`, `_assert_off_target`, `_snapshot_executable`, `_capture_process`, `_neutral_cwd`, `_base_environment` (also `archive.py:204`) and `_component_chain`. The Windows child (`_windows_worker_run`) calls `_assert_off_target`, `_snapshot_still_matches`, `_neutral_cwd`, `_argv`, `_blob_batch_input_valid` and `_hook_snapshot_matches`, and returns `ReadResult`, `GitReadError` and `ORIGIN_CONFIG_MAX_BYTES`.
- Today's non-bytes loaders: `_intent/conflict.py:226-240` and `lockfile.py:62-83` use `exec_module` from disk, and `build_release_zip.py:274` imports `dev.tools.git_read`. The package-name pattern to reuse is `_security/core/__init__.py:73-112`. `_security/content/__init__.py:1156-1157` promises `sys.modules` is never read or filled. The cancellation hook `_CANCEL_CHECK` is set by the sweep and read by `_cancellation_requested`.

**Planned symbols.** All 11 public names and the limit constants keep their text and `Promises:` blocks and move unchanged; every private helper moves with its job. New or renamed:

| Symbol | Job |
|---|---|
| `tool_startup.load_source_package(name, folder, sources)` | New. Promises: build the package and its files from the supplied bytes only; set `__path__` to `[]` before any file runs so a relative import cannot reach disk or a planted `.pyc`; give the package a name unique to the load (the `_security/core` pattern); register each file under it before it runs and remove all of them if any file fails; never read or fill `sys.modules` for the plain name; refuse a mapping whose names are not exactly the package's files. It is the one package assembler, standard library only, beside `load_source`, because `load_package` checks no bytes. It also checks each file's SHA-256 against a pin when the caller gives pins. The package's file names are one constant in `__init__.py`; every binder reads that list. |
| Windows child bootstrap and sweep shim | No assembler of their own. Each checks and runs `tool_startup.py` as one buffer against its SHA-256 pin, as each checks and runs one buffer today, then calls `load_source_package` with the package's files and pins. The sweep already embeds `tool_startup.py` (`__cairn_startup_source__`); the security launcher already binds it; the release check already runs it from checked bytes. |
| `_git_read` `lstat_chain`, `checked_bytes`, `version_probe`, `snapshot_still_matches`, `assert_off_target`, `snapshot_executable`, `capture_process`, `neutral_cwd`, `base_environment`, `component_chain` | Renamed from the private names and exported from `__init__.py`, each with a `Promises:` block taken from its docstring; callers switch to them. Reuse of the existing functions, no copies. |
| `_git_read` `set_cancel_check(check)` | New. Promises: later reads in every file of the package consult `check` for cancellation. Replaces assigning `_CANCEL_CHECK` from outside. |
| `_git_read/paths.py`, `posix.py`, `windows.py`, `reads.py`, `hook_index.py` | Moved code, no new behavior. `windows.py` holds only the Windows capture code moved out of `git_read.py`; nothing is copied into it. |

## The work

Every step is its own commit and refreshes the twin and its lock rows. A moved body is cut and pasted and edited only where a name now comes from another file.

1. **Measure, no code.** With `ast` and `git grep`, list every file and test that names `git_read` and each private name; print the new line ranges; record which tests patch a private name; list the `git_read.py.sha256` sidecars (none are tracked at this commit, so find what creates them) and the `GIT_SHA` mapping.
2. **Loader.** Add `load_source_package` to `tool_startup.py` and its twin, with refusal tests for a missing, extra or renamed file and for a disk read. Extend an existing test file.
3. **Build the package beside the old file.** Create `_git_read/` and its twin, move code by job, promote the ten names, add `set_cancel_check`, and put the install rows for the package here so `verify_integrity.py` and the lock cover the package from this commit (the old file keeps its rows until step 6). The Windows worker sends `tool_startup.py` and the package's files, each with its SHA-256; the child bootstrap checks and runs `tool_startup.py` as it checks and runs one buffer today, and `load_source_package` builds the package in the child, so `windows.py` may import from the package and every check the child re-runs (`_argv`, `_assert_off_target` and the rest) stays defined once. Types and limits stay in `__init__.py`; submodules import them from it, and `__init__.py` imports submodules last. The parent gets each file's checked bytes from the loader (`load_source_package` records them, and an unbound caller passes them in); no branch reads `__file__`.
4. **Security loaders.** Switch the security launcher's command table, `dev/release/security_check.py` (`__cairn_git_read__`, `__cairn_git_source__`) and the offline sweep to bind and load all six files; the sweep embeds each with its own SHA-256 pin. Each loader runs only the bytes it checked. The sweep shim checks and runs its embedded `tool_startup.py` as it checks and runs one buffer today, builds the package with `load_source_package`, and sets the hook through `set_cancel_check`. Update the sweep's twin `templates/modules/team-gated/_security/sweep/__init__.py` in the same commit, and `content/__init__.py` keeps its `sys.modules` promise by using the unique-name load. Add refusal tests for a changed and a missing file in the shim.
5. **Other callers.** Each caller reads the six files with the checked reader it uses and passes them to `load_source_package`; `lockfile.py`, `_intent/conflict.py` and `build_release_zip.py` each read the six files with their checked reader (`lockfile.py` from the shipped twin) in place of `exec_module` or an import. Tests do the same.
6. **Retire the old file.** Remove `dev/tools/git_read.py` and its twin, update install mappings, lock rows and `upgrade.py` messages naming `git_read.py`, add the new package folder to `_PROTECTED_PACKAGES` in `_architecture/consumer/checks.py:22-29`, and confirm an upgrade removes the old file and installs the package.
7. **Tests and guards.** Move private-name patches to the defining file, pin each package file in the sidecar and `GIT_SHA` mappings, retarget `Guards:` entries, and extend existing tests so each command's bound set equals the package's files. No test file is added.
8. **Records.** `dev/rules/testing.md` (twin sentence), `dev/rules/development-environment.md` (Windows worker), `docs/tool-usage.md`, any `dev/modules/` page naming the file, `dev/PLANNING.md` and the CHANGELOG.

Doctrine surface: the two rule files above, `docs/tool-usage.md`, the CHANGELOG. No `AGENTS.md` change. Heavy tier surface: how the Git reader is bound by the security launcher, sweep, release check and installer.

## Scope check

The same as the accepted proposal and its Decision (heavy tier, whole split, old file removed with no stand-in). The proposal's sidecar claim is re-checked in step 1 because none is tracked. Maintainer's word: "Yes, I accept this proposal at heavy tier".

## Shown working

- Existing tests of every public name, through the graph on the Mac, Linux and Windows. Report the results and any plain-`pytest` use, which `dev/rules/testing.md` forbids.
- On Windows, an existing test that reads through the Windows worker, with `windows.py` run from its own bytes in the child.
- Security commands, offline sweep, release check and installer each load every package file from checked bytes only: existing loader tests extended to compare the bound set with the package's files, and a replaced file after capture is not run.
- `load_source_package` refusals, including a planted `.pyc` and an extra module file that must not run; a test that the Windows worker sent exactly each file's checked bytes; a hook set with `set_cancel_check` stops a read in progress.
- Twins byte-identical (`cmp -r`), `python install/verify_integrity.py --target .`, and an upgrade fixture that removes `git_read.py`.
- Prose gates on edited Markdown: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Review outcomes

1. Taken, plan review 1: step 3 drops the stand-alone `windows.py`; the child builds the whole package from six checked files, with types and limits in `__init__.py` and the import direction stated.
2. Taken, plan review 2: step 3 has the loader give each file's checked bytes to the parent; no `__file__` branch; Shown working tests the sent bytes.
3. Taken, plan review 3: Planned symbols names the shim assembler; step 4 adds its refusal tests and `set_cancel_check` use.
4. Taken, plan review 4: the `load_source_package` promises cover registration, cleanup on failure and repeat loads, with a test that an import cannot reach disk.
5. Taken, plan review 5: step 3 puts the install rows with the package.
6. Taken, plan review 6: step 4 names the sweep twin.
7. Taken, Security Review 1: the promises set `__path__` to `[]`, use a unique name, and read file names from one constant; the refusal test plants a `.pyc` and an extra file.
8. Taken, Security Review 2: Planned symbols lists the six further private names, now ten in all.
9. Taken, Security Review 3: step 3 keeps each re-run check defined once because the child loads the package; code review reads it directly.
10. Taken, Security Review 4: step 5 names each caller's reader.
11. Taken, Security Review 5: step 4 keeps the `sys.modules` promise by the unique-name load.
12. Taken, Security Review 6: step 6 adds the folder to `_PROTECTED_PACKAGES`.

## Maintainer addition -- 2026-12-14

> "I definitely don't want a copy called windows.py that contains a bunch of other things that are separate. That's a nightmare. There has to be a different way"

## Plan change -- Claude (coordinator) -- 2026-12-14

The package assembler is defined once, as a file of the package (proposed: `assemble.py` in the package, superseded by the next plan change), not as fixed text in three places. It checks each file's SHA-256 against the pin it is given, sets `__path__` to `[]`, runs each file into one package tree under a load-unique name, and refuses a missing, extra or changed file, with the refusals Planned symbols gives `load_source_package`.

- `tool_startup.load_source_package` loads `assemble.py` from its caller-checked bytes with the existing `load_source` and calls it.
- The Windows child bootstrap and the offline sweep shim keep only the step each has today: check one buffer against its SHA-256 pin and run it. That buffer is `assemble.py`; it then builds the package from the other checked files sent with it.
- `windows.py` holds only the Windows capture code moved out of `git_read.py`; nothing is copied into it, and every check the child re-runs stays defined once in the file that owns it.
- `assemble.py` imports only the standard library and nothing from the package, so it runs before the package exists.

Planned symbols and steps 3 and 4 are edited to match; the plan's review outcomes stand.

## Plan change -- Claude (coordinator) -- 2026-12-14

The assembler is not a package file. It is `tool_startup.load_source_package`, in the always-installed, standard-library-only startup helper that every trusted loader already carries and checks: the security launcher binds it, the release check runs it from checked bytes, and the sweep embeds it. The Windows child and the sweep shim check and run `tool_startup.py` as one buffer and call it. `_session` is not a home because it loads `git_read` itself, and `_security` is not because it is an optional module while `git_read` is used everywhere. Planned symbols and steps 3 and 4 are edited to match.

## Implementation closeout -- Claude (Implementer) -- 2026-12-14

Steps 2 to 8 landed in `7f4508188` and `1d4e4fd1a` (loader), `c95de5a2d` (package), `b24c0db95` and `52f009e7e` (security loaders), `d1d4b1ac2`, `914b94f4b` and `f245aa5a5` (other callers), `ad861d6fb` (old file retired), `34fda6d29`, `b2aa55d74` and `d9ebc9e86` (tests and guards) and `79ea997ce` (records). Codex commits `39755ee24` and `10e406fa7` retargeted two security tests alongside.

Where the build differs from the text above:

- Callers that already load the session kernel get the reader from `_session.load_git_read_helper`, which reads each file with `read_regular_bytes`. `tests/measurements.py` serves a standalone `tools/` delivery that `load_package` refuses, so it reads the files plainly and calls `load_source_package`, as it read `git_read.py` before.
- The security core and the release check name the six files in a fixed list; the loader refuses any set that differs from `PACKAGE_FILES`. `__cairn_git_source__` and `__cairn_bound_source__` are gone; the package records `__cairn_sources__` and `__cairn_startup_source__`.
- The Windows child checks every file's pin before loading, so a changed file still reports `worker-source-mismatch`. `worker-source-unavailable` joined the closed reason set.
- Only `dev/tools/git_read.py` gets a retired-install row (digests at v0.8.0, v0.8.1, v0.9.0, v0.11.0 and `f245aa5a5`); v0.7.0 shipped the template with no install row. The layout-catalog row for `tools/git_read.py` stays, as `code_map.py`'s did.

Evidence, Mac, Python 3.13.13:

- Graph runs after each step, each of 10 files or fewer: every ordinary test file this plan edited or retargeted is green at its last run, except the one named under Remaining. The last run, at `79ea997ce`, ran 10 files: 396 passed, 23 skipped.
- Upgrade: a scratch project installed from v0.11.0, then upgraded with this tree (`--stage`, `--apply`, `--remove-retired`), got the six package files, lost its unchanged `dev/tools/git_read.py`, and `verify_integrity.py` said OK for 94 files.
- By hand: the worker route completes `run_git` and `read_version` on the Mac and its request carries exactly the checked bytes; a generated sweep shim answers `--version`; `security.py content --audit` is clean on 197 files; twins match (`diff -rq`).

Not run: Linux and Windows graph runs; the native Windows worker tests (they skip on the Mac); the release-only files `tests/release/test_portable_security_sweeps.py`, `tests/release/test_security_check.py`, `tests/release/test_upgrade_layout_migration.py` and `tests/release/test_upgrade_removes_retired_files.py` after `ad861d6fb`; about 75 other stale files, left for the coordinator's batch. No plain `pytest` was used.

Remaining: `tests/test_upgrade_edit_check_runs_no_project_programs.py::test_linked_worktree_gitfile_guards_apply_finalize_and_stage_and_mutant` fails with "staged security choices changed" at `96f773121`, before step 5, as it does now; it is not part of this plan.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Code review -- Claude (Reviewer) -- 2026-12-14

Read at `435421542`: the loader, the package, the Windows worker, the security core, release check and sweep shim loaders, and the session and installer binders. I ran no permanent test file. I checked twins (`diff -rq`, identical) and `python install/verify_integrity.py --target .` (OK, 215 files). A search for the retired private names, `__cairn_git_source__` and `_CANCEL_CHECK` outside the package found nothing live.

What holds: `load_source_package` (`tool_startup.py:205-314`) parses `PACKAGE_FILES` without running it, refuses a mapping or pin set that is not exactly those files, sets `__path__` to `[]`, and limits relative imports to the supplied files. Its failure cleanup removes every registered file. The security core and release check each bind the six files by a fixed list. The Windows child checks every pin before loading and fails closed when the startup bytes are absent. The worker payload fits its caps (about 410 KB against 1 MiB, by my estimate from byte counts).

1. **The startup helper that checks the files is not itself run from checked bytes.** `_session/shared.py:191`, `install/_scaffold/lockfile.py:123` and `tests/measurements.py:75` read `tool_startup.py` once for `startup_source`, then run `runpy.run_path` on the path, which reads the disk again. A swap between the two reads runs a different loader than the bytes later sent to the Windows worker. Session did this before; lockfile now does too. Closes with: execute the bytes already read, as `security_check.py:937-943` does, or a recorded `accept` that these three sit inside the project's own trust.
2. **The heavy-tier surface is not shown working.** The closeout did not run the four release-only files after `ad861d6fb` (`test_portable_security_sweeps`, `test_security_check`, `test_upgrade_layout_migration`, `test_upgrade_removes_retired_files`), the native Windows worker tests, or any Linux or Windows graph run. These cover the release check, the sweep shim and the Windows child, which the plan names under Shown working. Closes with: run them through the graph and record the results; I could not judge them from a Mac-only partial run.
3. **A failing test is called unrelated without a shown cause.** `test_linked_worktree_gitfile_guards_apply_finalize_and_stage_and_mutant` fails at `96f773121` per the closeout. The claim was not checked against the parent of this plan's first commit. Closes with: its result at `ecd60310c`, or a named owner.

Uncertain: about 75 stale files were not run, and I did not run a planted-bad-input case through the shim.
