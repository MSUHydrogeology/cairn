# Split git_read into a package

**Author**: Claude (coordinator)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: proposal usual 2de3ad362 (Reviewer, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md)

## Decision summary

`dev/tools/git_read.py`, 2,341 lines in one file, becomes a package of files split by job, like `_session/`, `_intent/` and `_test_graph/` before it. Its public names and promises stay as they are, and the private names other code uses become public. Every caller loads the package from bytes it has read and checked, through one new loader in `tool_startup.py`, and the old file is removed with no stand-in. The security launcher, the offline sweep, the release check and the installer bind every file of the package where they bind one file today. The tier is heavy for that reason.

## Context

The Maintainer, 2026-12-14: "I'd like to split git_read up like we've done with the others, so that it's not so huge."

What exists, measured at `da0c4e17c`:
- `dev/tools/git_read.py` has 2,341 lines and 68 functions and classes, 11 of them public. Its byte-identical twin is `templates/skills/_lib/git_read.py`; `dev/rules/testing.md` says the two change together and each commit refreshes the twin and its `dev/.cairn/cairn-lock.yml` hash.
- It holds several jobs in one file. By line range: limits, `GitReadError` and `ReadResult` (1-183); path and executable checks, `worktree_exclusions` and `select_git` (184-509); the child environment, argument building, Git configuration and version parsing (510-731); POSIX process capture (732-1178, `_capture_posix_git` alone 267 lines); the Windows worker and capture (1179-1685, `capture_windows_git` 220 lines); `run_git` and `read_version` (1686-1822); `read_hooks_path` (1819-1852); `read_blobs` (1853-1969); `read_hook_index` (1970-2281); `read_origin_from_config` (2282-2341).
- 30 non-test files mention it. `run_git` has 27 callers, `select_git` 8, `GitReadError` 9; `capture_windows_git` and `read_origin_from_config` have no caller outside the file. 41 test files mention it.
- Callers load it by file path. The security launcher's command table (`dev/tools/_security/core/__init__.py`) lists `git_read.py` among the files each command loads and binds. The release check (`dev/release/security_check.py`, `_GIT_READER_PATH`) loads it from checked candidate bytes and passes those bytes to the sweep runner as `__cairn_git_read__` and `__cairn_git_source__`. These use `select_git`, `worktree_exclusions`, `run_git` and `GitReadError`.
- The Windows worker (`_WINDOWS_BOOTSTRAP`) sends the module's own source and its SHA-256 to a child process, which checks the digest, runs the source from a buffer and calls `_windows_worker_run`.
- Callers load it from bytes, not by importing it. The session kernel, `_intent/conflict.py`, the security content and sweep code and `dev/release/security_check.py` read the file's bytes and pass them to `tool_startup.load_source`, which runs exactly those bytes. The installer (`install/_scaffold/lockfile.py`, `_git_read_helper`) loads the shipped twin by path. `tool_startup.load_package` loads a package folder from disk and checks no bytes, and `_session` itself loads `git_read`, so neither fits here.
- The offline sweep (`dev/tools/_security/sweep/__init__.py`, near lines 2234-2255 and 2651) embeds the whole file in base64 with a SHA-256 pin and runs it, and sets the cancellation hook `_CANCEL_CHECK` (`git_read.py:94`).
- Code outside the file uses private names: `_lstat_chain` (`archive.py`), `_checked_bytes` (`dev/release/build_release_zip.py`, the sweep), `_version_probe` (`install/_scaffold/lockfile.py`, the sweep) and `_snapshot_still_matches` (the sweep). Six test files patch private names.
- Tests pin the single file: `git_read.py.sha256` sidecar files used by `tests/test_security_stack.py`, `tests/test_security_verification.py` and `tests/test_verify_counts.py`, and the `GIT_SHA` mapping in `tests/security/test_prose_tools.py`.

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
2. **One way to load it, from checked bytes.** `tool_startup.py` gains `load_source_package(name, folder, sources)`: `sources` maps each package file name to bytes the caller has already read and checked. It builds the package and its files from those bytes only, reads nothing from disk, consults no bytecode cache, and refuses a mapping whose names are not exactly the package's files. Every caller reads the six files with the checked reader it uses today and loads them this way; the installer reads the shipped twin's six files the same way. `dev/tools/git_read.py` and its twin are removed, with no stand-in, following the recorded direction to make structural changes whole and now while adopters are few.
3. **The security and release loaders bind the package.** The security launcher's command table lists the six package files in place of `git_read.py`. The release check reads and passes every package file's checked bytes where it passes one file's today. The offline sweep embeds each package file with its own SHA-256 pin and loads them with the same loader. Each runs only the bytes it checked, as it does now.
4. **Names other code uses become public.** `_lstat_chain`, `_checked_bytes`, `_version_probe` and `_snapshot_still_matches` become public names of the package, exported from `__init__.py`, each with a `Promises:` block, and their callers use the public names. The cancellation hook gets a public setter in `__init__.py`, and the one function that reads the hook reads it there, so setting it reaches every file.
5. **Tests and guards follow the code.** Tests load the package the same way callers do. A test that patches a private name patches it in the file that now defines it. The `git_read.py.sha256` sidecars and the `GIT_SHA` mapping pin each package file. `Guards:` entries that name `dev/tools/git_read.py` or its functions name the new file and function. The tests of `load_source_package` and of the bound sets in item 3 extend existing test files; no test file is added.
6. **Records follow.** The install mappings, lock rows, `dev/rules/testing.md` (the twin sentence), `dev/rules/development-environment.md` (the Windows worker mention), `docs/tool-usage.md` ("the fixed, pinned `git_read.py` helper") and the CHANGELOG name the package.

What it touches: `dev/tools/tool_startup.py` and its twin, the 30 callers and 41 test files, the security launcher and `_security/` package including the offline sweep, the release check, the installer's Git reader load, the install mappings and lockfile rows. It changes how a high-risk helper is bound, and it lands in one change so no caller loads a removed file.

What could go wrong:
- A security or release loader binds fewer files than it runs, so an unchecked file executes. `load_source_package` refuses a mapping that is not exactly the package's files and reads nothing from disk; the plan's Security Review and a test that each command's bound set equals the package's files answer the rest.
- A hook or patch set on one file misses a function that moved to another. Item 4 gives the hook one home, and item 5 moves each test patch to the defining file.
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
- The security commands, the offline sweep, the release check and the installer load every package file from checked bytes and no other: existing loader tests extended to check the bound set equals the package's files.
- `load_source_package` refuses a missing, extra or renamed file, reads nothing from disk, and a cancellation hook set through the public setter stops a read in progress.
- The twins are byte-identical, `install/verify_integrity.py --target .` passes, and an upgrade of an installed project removes `git_read.py` and installs the package.

## Review outcomes

1. Taken: item 2 adds `load_source_package` in `tool_startup.py`, loading from caller-checked bytes only; Context records that callers use `load_source`, that the installer loads by path and that `load_package` checks no bytes and would be circular here.
2. Taken: item 3 covers the offline sweep's embedded copy with a pin per file, and item 4 gives the cancellation hook a public setter read in one place.
3. Taken: item 4 makes the four private names other code uses public with promise blocks; item 5 moves each test patch to the defining file.
4. Taken: item 5 and Context name the sidecar pins and the `GIT_SHA` mapping.
5. Taken: the binding design is in the proposal (items 2 to 4), and the tier stays heavy.

## Decision -- Maintainer -- 2026-12-14

**Tier**: heavy

**ACCEPTED.** The Maintainer's words, verbatim, in answer to "Do you accept the git_read split proposal at heavy tier?":

> "Yes, I accept this proposal at heavy tier"
