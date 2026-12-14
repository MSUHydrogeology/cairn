# Split git_read into a package

**Author**: Claude (coordinator)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md)

## Decision summary

`dev/tools/git_read.py`, 2,341 lines in one file, becomes a package of files split by job, like `_session/`, `_intent/` and `_test_graph/` before it. Its public names and promises stay as they are. Every caller loads the package instead of the file, and the old file is removed with no stand-in. The security launcher, the offline sweep and the release check load and bind every file of the package where they bind one file today. The tier is heavy for that reason.

## Context

The Maintainer, 2026-12-14: "I'd like to split git_read up like we've done with the others, so that it's not so huge."

What exists, measured at `da0c4e17c`:
- `dev/tools/git_read.py` has 2,341 lines and 68 functions and classes, 11 of them public. Its byte-identical twin is `templates/skills/_lib/git_read.py`; `dev/rules/testing.md` says the two change together and each commit refreshes the twin and its `dev/.cairn/cairn-lock.yml` hash.
- It holds several jobs in one file. By line range: limits, `GitReadError` and `ReadResult` (1-183); path and executable checks, `worktree_exclusions` and `select_git` (184-509); the child environment, argument building, Git configuration and version parsing (510-731); POSIX process capture (732-1178, `_capture_posix_git` alone 267 lines); the Windows worker and capture (1179-1685, `capture_windows_git` 220 lines); `run_git` and `read_version` (1686-1822); `read_hooks_path` (1819-1852); `read_blobs` (1853-1969); `read_hook_index` (1970-2281); `read_origin_from_config` (2282-2341).
- 30 non-test files mention it. `run_git` has 27 callers, `select_git` 8, `GitReadError` 9; `capture_windows_git` and `read_origin_from_config` have no caller outside the file. 41 test files mention it.
- Callers load it by file path. The security launcher's command table (`dev/tools/_security/core/__init__.py`) lists `git_read.py` among the files each command loads and binds. The release check (`dev/release/security_check.py`, `_GIT_READER_PATH`) loads it from checked candidate bytes and passes those bytes to the sweep runner as `__cairn_git_read__` and `__cairn_git_source__`. These use `select_git`, `worktree_exclusions`, `run_git` and `GitReadError`.
- The Windows worker (`_WINDOWS_BOOTSTRAP`) sends the module's own source and its SHA-256 to a child process, which checks the digest, runs the source from a buffer and calls `_windows_worker_run`.
- The session kernel already has a package loader, used as `startup["load_package"](kernel, "_session", …)`.

## Proposal

Proposed paths: `dev/tools/_git_read/`, `templates/skills/_lib/_git_read/`

1. **A package by job.** `dev/tools/_git_read/` with its twin `templates/skills/_lib/_git_read/`:
   - `__init__.py`: the 11 public names, the limits, `GitReadError` and `ReadResult`, and the file's current promise list. Callers use `git_read.run_git` and the other names as today.
   - `paths.py`: path and executable checks, `worktree_exclusions`, `select_git`.
   - `posix.py`: POSIX process capture.
   - `windows.py`: the Windows worker and capture, standard library only and importing nothing from the package, so the worker can send exactly this file's bytes and pin.
   - `reads.py`: the child environment, argument building, configuration and version parsing, `run_git`, `read_version`, `read_hooks_path`, `read_blobs`, `read_origin_from_config`.
   - `hook_index.py`: `read_hook_index` and its helpers.
   Each function moves with its docstring and promise list unchanged. Function bodies change only where a name now comes from another file in the package.
2. **One way to load it.** Every caller loads the package through the session kernel's package loader. `dev/tools/git_read.py` and its twin are removed, with no stand-in, following the recorded direction to make structural changes whole and now while adopters are few.
3. **The security and release loaders bind the package.** The security launcher's command table lists the package's files in place of `git_read.py`. The release check reads and passes every package file's checked bytes where it passes one file's today. Each loads the files from those bytes, as it does now.
4. **Tests and guards follow the code.** Tests load the package the same way callers do. `Guards:` entries that name `dev/tools/git_read.py` or its functions name the new file and function. No test is added: the existing tests already cover each public name.
5. **Records follow.** The install mappings, lock rows, `dev/rules/testing.md` (the twin sentence), `dev/rules/development-environment.md` (the Windows worker mention), `docs/tool-usage.md` ("the fixed, pinned `git_read.py` helper") and the CHANGELOG name the package.

What it touches: the 30 callers and 41 test files, the security launcher and `_security/` package, the release check, the install mappings and lockfile rows. The work is mechanical but wide, and it lands in one change so no caller loads a removed file.

What could go wrong:
- A security or release loader binds fewer files than it runs, so an unchecked file executes. The plan's Security Review and a test that every package file is in each command's bound set answer this.
- The Windows worker sends a file that imports from the package and fails in the child. Keeping `windows.py` self-contained, and the Windows run below, answer this.
- An adopter project that loads `dev/tools/git_read.py` itself breaks at upgrade. The upgrade removes the old file and the CHANGELOG names the change.

## Rationale

The file is hard to read and review whole: its two process-capture paths alone are about 950 lines, and a reviewer of a hook-index change reads past both. Split by job, each file can be read on its own, a change touches the file for its job, and the Windows worker sends only the code it runs. The other large tools were split the same way, and their callers already use the package loader.

## Alternatives considered

- **Keep `git_read.py` as a thin file that loads the package.** It keeps old load paths working but leaves two ways to load the same code, and the security loaders would bind both. Rejected under the direction to restructure whole and now.
- **Split only the Windows and POSIX capture out.** It removes about 950 lines but leaves the reads, hook index and selection together; the Maintainer asked for a split like the others.
- **Do nothing.** The file keeps growing; every security-relevant edit is reviewed against 2,341 lines.

## Documentation / doctrine surface

Deliberation layer: `dev/rules/testing.md`, `dev/rules/development-environment.md`. Descriptive: `docs/tool-usage.md`, any `dev/modules/` page that names the file. Shipped: the twin package under `templates/skills/_lib/`, the install mappings and the lockfile rows. No change to `AGENTS.md`.

## Evidence / verification plan

Measured: the line ranges, counts and caller counts above, by `grep` and `git grep` at `da0c4e17c`.

Shown working:
- The existing tests of every public name, through the graph on the Mac, Linux and Windows, since the capture paths are host-specific.
- On Windows, a read that goes through the Windows worker, from the existing tests that cover it.
- The security commands and the release check load and bind every package file and no other: an existing loader test extended to check the bound set equals the package's files.
- The twins are byte-identical, `install/verify_integrity.py --target .` passes, and an upgrade of an installed project removes `git_read.py` and installs the package.

## Review: proposal usual (Claude Reviewer, 2026-12-14)

I read the proposal and the loaders in the tree at `9d63403f3`. I confirmed the 2,341 lines and the twin's identity. I ran no test and did not check the other counts, so none of this is Windows- or graph-evidenced. No verdict; the Maintainer decides.

1. **The loading mechanism is not the one the proposal names.** Callers do not use the kernel package loader. `_session/shared.py:168` (`load_git_read_helper`), `_intent/conflict.py:216`, `_security/content` and `_security/sweep` (`_load_verified_git_read`) and `dev/release/security_check.py:937` read one file's bytes and call `load_source`. `install/_scaffold/lockfile.py:62` runs the file by path. The kernel `_session` itself loads `git_read`, so "through the session kernel" is circular. `tool_startup.load_package` (line 84) loads a folder by path with no byte check, and it only accepts a known Cairn place. Binding one byte string no longer covers a package that imports its own files at run time. The proposal must say how each trust-bound caller (security launcher, release check, installer) binds every file and closes the gap between check and use.
2. **Whole-source embedding is wider than the Windows worker.** `_security/sweep/__init__.py:2234-2255` and `:2651` base64-embed the single source with a SHA-256 pin and `exec` it in the sweep shim. It then calls `_checked_bytes`, `_snapshot_still_matches` and `_version_probe`, and sets `_CANCEL_CHECK` (`git_read.py:94`). A module-level hook set on one file does not reach functions that moved to another. The proposal names neither the shim nor the hook.
3. **"Public names stay" does not cover real users of private ones.** `archive.py:194,254` calls `_lstat_chain`. `build_release_zip.py:274` imports `_checked_bytes` from `dev.tools.git_read` by import path. `lockfile.py:92` calls `_version_probe`. Six test files monkeypatch private names (for example `tests/security/test_git_read.py:479`, `_checked_digest`). A patch on the package no longer reaches a function that lives in a submodule. "No test is added" understates the 41-file edit.
4. **Pins are missed.** `tests/security/test_prose_tools.py:74` and the `git_read.py.sha256` sidecars in `tests/test_security_stack.py:397`, `tests/test_security_verification.py:1324` and `tests/test_verify_counts.py:341` pin the single file. Item 5 lists install mappings and lock rows only.
5. **Tier and scope.** Given 1 and 2, "mechanical" understates a change to how a high-risk helper is bound. Heavy is right. A Security Review should get the binding design in the proposal, not first in the plan.
