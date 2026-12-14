# Plan: Split git_read into a package

**Source proposal**: dev/proposals/archive/2026-12-14-claude-split-git-read.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Build summary

Cairn's Git reader becomes a package of six files split by job, loaded by every caller from bytes it has already checked, with the old single file removed.

Proposed paths:
- dev/tools/_git_read/__init__.py
- dev/tools/_git_read/paths.py
- dev/tools/_git_read/posix.py
- dev/tools/_git_read/windows.py
- dev/tools/_git_read/reads.py
- dev/tools/_git_read/hook_index.py
- templates/skills/_lib/_git_read/__init__.py
- templates/skills/_lib/_git_read/paths.py
- templates/skills/_lib/_git_read/posix.py
- templates/skills/_lib/_git_read/windows.py
- templates/skills/_lib/_git_read/reads.py
- templates/skills/_lib/_git_read/hook_index.py

## What exists

Measured at `ecd60310c` with `wc`, `grep` and `git grep`; nothing run.

- `dev/tools/git_read.py` is 2,341 lines, and `templates/skills/_lib/git_read.py` is its twin. The accepted proposal gives the line ranges by job; step 1 reprints them by function name before any cut.
- Load pattern to reuse: `tool_startup.load_source(name, path, source, ...)` (`dev/tools/tool_startup.py`) runs exactly the bytes a caller passes. `load_package` loads a folder from disk and checks no bytes, so it cannot serve here. The `_session/`, `_intent/` and `_test_graph/` splits are the model for file layout, public names and install rows.
- Callers by path today: the security launcher table and sweep in `dev/tools/_security/`, `dev/release/security_check.py` and `build_release_zip.py`, `_intent/conflict.py`, `_session/shared.py`, `archive.py`, `board.py` and the other tools found by `git grep -l git_read`, and `install/_scaffold/lockfile.py` (`_git_read_helper`), whose result `upgrade.py`, `install.py` and `layout_migration.py` reuse. Install rows sit in `install/_scaffold/config.py` (line 1986) and `layout_catalog.py` (line 121). Steps 1 and 7 re-run the search so no mention is missed.
- Private names used outside the file: `_lstat_chain`, `_checked_bytes`, `_version_probe`, `_snapshot_still_matches`. The cancellation hook `_CANCEL_CHECK` is set by the sweep and read by `_cancellation_requested`.

**Planned symbols.** All 11 public names and the limit constants keep their text and `Promises:` blocks and move unchanged; every private helper moves with its job. New or renamed:

| Symbol | Job |
|---|---|
| `tool_startup.load_source_package(name, folder, sources)` | New. Promises: build the package and its files from the supplied bytes only, read nothing from disk, use no bytecode cache, and refuse a mapping whose names are not exactly the package's files. Extends `load_source` (same loader class), because `load_package` checks no bytes. |
| `_git_read` `lstat_chain`, `checked_bytes`, `version_probe`, `snapshot_still_matches` | Renamed from the private names and exported from `__init__.py`, each with a `Promises:` block taken from its docstring; callers switch to them. |
| `_git_read` `set_cancel_check(check)` | New. Promises: later reads in every file of the package consult `check` for cancellation. Replaces assigning `_CANCEL_CHECK` from outside. |
| `_git_read/paths.py`, `posix.py`, `windows.py`, `reads.py`, `hook_index.py` | Moved code, no new behavior. `windows.py` imports only the standard library so the worker can send its own bytes and digest. |

## The work

Every step is its own commit and refreshes the twin and its lock rows. A moved body is cut and pasted and edited only where a name now comes from another file.

1. **Measure, no code.** With `ast` and `git grep`, list every file and test that names `git_read` and each private name; print the new line ranges; record which tests patch a private name; list the `git_read.py.sha256` sidecars (none are tracked at this commit, so find what creates them) and the `GIT_SHA` mapping.
2. **Loader.** Add `load_source_package` to `tool_startup.py` and its twin, with refusal tests for a missing, extra or renamed file and for a disk read. Extend an existing test file.
3. **Build the package beside the old file.** Create `_git_read/` and its twin, move code by job, promote the four names, add `set_cancel_check`, and give `windows.py` the Windows worker (`_WINDOWS_BOOTSTRAP` sends this file's bytes and SHA-256). The old file stays until step 6 so the tree works at each commit.
4. **Security loaders.** Switch the security launcher's command table, `dev/release/security_check.py` (`__cairn_git_read__`, `__cairn_git_source__`) and the offline sweep to bind and load all six files; the sweep embeds each with its own SHA-256 pin. Each loader runs only the bytes it checked.
5. **Other callers.** Each caller reads the six files with the checked reader it uses and passes them to `load_source_package`; `lockfile.py` does the same with the shipped twin's six files. Tests do the same.
6. **Retire the old file.** Remove `dev/tools/git_read.py` and its twin, update install mappings, lock rows and `upgrade.py` messages naming `git_read.py`, and confirm an upgrade removes the old file and installs the package.
7. **Tests and guards.** Move private-name patches to the defining file, pin each package file in the sidecar and `GIT_SHA` mappings, retarget `Guards:` entries, and extend existing tests so each command's bound set equals the package's files. No test file is added.
8. **Records.** `dev/rules/testing.md` (twin sentence), `dev/rules/development-environment.md` (Windows worker), `docs/tool-usage.md`, any `dev/modules/` page naming the file, `dev/PLANNING.md` and the CHANGELOG.

Doctrine surface: the two rule files above, `docs/tool-usage.md`, the CHANGELOG. No `AGENTS.md` change. Heavy tier surface: how the Git reader is bound by the security launcher, sweep, release check and installer.

## Scope check

The same as the accepted proposal and its Decision (heavy tier, whole split, old file removed with no stand-in). The proposal's sidecar claim is re-checked in step 1 because none is tracked. Maintainer's word: "Yes, I accept this proposal at heavy tier".

## Shown working

- Existing tests of every public name, through the graph on the Mac, Linux and Windows. Report the results and any plain-`pytest` use, which `dev/rules/testing.md` forbids.
- On Windows, an existing test that reads through the Windows worker, with `windows.py` run from its own bytes in the child.
- Security commands, offline sweep, release check and installer each load every package file from checked bytes only: existing loader tests extended to compare the bound set with the package's files, and a replaced file after capture is not run.
- `load_source_package` refusals; a hook set with `set_cancel_check` stops a read in progress.
- Twins byte-identical (`cmp -r`), `python install/verify_integrity.py --target .`, and an upgrade fixture that removes `git_read.py`.
- Prose gates on edited Markdown: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Review outcomes

None yet.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Claude (Reviewer, Internal + Internal Security) -- 2026-12-14

Findings on the plan at `84bd5105c`; I read the plan, the accepted proposal and the code named below, and ran nothing.

1. **`windows.py` cannot be standard-library only as written.** The worker runs `module._windows_worker_run(request)`, which returns `ReadResult` and uses `GitReadError` and `ORIGIN_CONFIG_MAX_BYTES` (`dev/tools/git_read.py:1510`, 1179-1685 by `grep`). Those live in `__init__.py`. In the child nothing else is loaded, so the worker fails with `worker-load-failed`. Closes it: the plan names where these types and limits live so the worker file carries them, or the child builds the package from the sent bytes; state which, and the new import direction (submodules importing from `__init__` while it imports them).
2. **How the Windows parent gets its own bytes is open.** Today the parent uses injected `__cairn_bound_source__` or reads `__file__` (`git_read.py:1306-1313`). `load_source_package` reads no disk, so the `__file__` branch fails closed or runs unchecked bytes. Closes it: the plan says each file is given its own checked bytes and pin by the loader, and a test that the worker sent exactly those bytes.
3. **The sweep shim builds the package with no loader.** The embedded shim runs under `-ISB` with one `exec` into a `ModuleType` (`_security/sweep/__init__.py:2234-2265`) and cannot import `tool_startup`. Step 4 says "bind and load all six files" without saying how the shim assembles six pinned files into one package or sets the hook through `set_cancel_check`. Closes it: name the shim's assembly code and give it a refusal test (a changed file, a missing file).
4. **`load_source_package` leaves submodule import unspecified.** Relative imports between files need a finder or pre-registered modules, a cleanup path on failure, and a rule for loading the same name twice. Closes it: put these in the `Promises:` block, with a test that an import cannot reach disk.
5. **Step 3 commit state.** The old file stays until step 6, but install rows for the new package arrive only then. Closes it: say what `verify_integrity.py` and the lock do for step 3 and 4 commits, or move the rows to step 3.
6. **Sweep twin.** `templates/modules/team-gated/_security/sweep/__init__.py` mirrors the sweep (line 2265). Step 4 does not name it. Closes it: add it to step 4.

## Plan review -- Claude (Security Review) -- 2026-12-14

Findings on the plan at `0208979da`. I read the plan, the proposal and the code named below. One probe, discarded: Python 3.12.9 (the Mac's miniforge `python3`), a scratch package loaded through today's `load_source`.

1. **Package load reaches disk and runs a planted `.pyc`.** For an `__init__.py` path, `load_source` (`tool_startup.py:155`) gives `__path__` the real folder; a sibling relative import then uses the normal finder. The probe planted an unchecked-hash `.pyc` for the sibling, and the package ran it instead of the source. Closes it: the `load_source_package` promises say `__path__` is `[]` before any file runs, the name is unique per load (`_security/core/__init__.py:73-112` is the pattern to reuse), and every binder takes its file names from one constant; the refusal test plants this `.pyc` and an extra module file and shows neither runs. This extends the earlier finding 4.
2. **Six more private names.** The sweep also uses `_assert_off_target` (`sweep/__init__.py:1912`, 2373-2389), `_snapshot_executable` (2622, 2926), `_capture_process` (2632, 2945), `_neutral_cwd`, `_base_environment` (also `archive.py:204`) and `_component_chain` (1908). Closes it: add them to Planned symbols.
3. **The Windows child re-runs checks placed in other files.** `_windows_worker_run` (`git_read.py:1510-1610`) calls `_assert_off_target`, `_snapshot_still_matches`, `_neutral_cwd`, `_argv` (the read allowlist, forbidden options and safety overrides), `_blob_batch_input_valid` and `_hook_snapshot_matches`. A standard-library-only `windows.py` must copy them, and a copied allowlist can drift. Closes it: each is defined once; a direct read at code review settles it.
4. **Three callers have no checked reader.** `_intent/conflict.py:226-240` and `lockfile.py:62-83` use `exec_module` from disk; `build_release_zip.py:274` imports `dev.tools.git_read`. Closes it: step 5 names each one's reader.
5. **`sys.modules` promise.** `_security/content/__init__.py:1156-1157` promises `sys.modules` is never read or filled. Closes it: the plan says how the package keeps or changes that.
6. **Consumer protection.** `_architecture/consumer/checks.py:22-29` protects `dev/tools/git_read.py`. Closes it: step 6 adds the new package folder to `_PROTECTED_PACKAGES`.
