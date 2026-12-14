# Keep the path modules; share contained file and process work

**Author**: Claude (claude-e4f56026)
**Status**: awaiting-review
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**:
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Keep `posixpath` and `ntpath`, because they are Python's documented tools for paths that always use one form. Move `_session/contained.py` into its own package, `dev/tools/_contained/`, named for its job rather than a platform. Grow it to hold the file reading and process containment that tools now copy, for Mac, Linux and Windows alike. Also drop one dead Python 3.12 fallback in the release builder.

Proposed paths: `dev/plans/2026-12-14-contained-files-and-processes.md`, `dev/tools/_contained/`.

## Context

The Maintainer asked whether Cairn imports low-level modules that Python advises against, starting from `posixpath`. I searched every tracked `.py` file outside `templates/` (the templates hold byte-identical twins) at `55a7fb1bb`.

**`posixpath`: 11 files, 60 calls.** Every call takes a repository-relative path, a Markdown link target or a git path. Those paths always use `/`, on every host. Python's `os.path` documentation says to import `posixpath` or `ntpath` directly for a path that is always in one format. `os.path` would be wrong here: on Windows it is `ntpath`. I ran both on Python 3.13.13:

- Joining a relative link to a page's folder with `ntpath` gives a result with a backslash.
- The same join with `posixpath` keeps the forward slash that git and Markdown use.

So switching to `os.path` would break link checks (`_prose/links.py:1156`), archive repointing (`archive.py:560`) and the source readers (`_source_analysis/scan.py:545`) on Windows.

**`ntpath`: 4 files.**
- Three Windows-only path checks split a drive with `ntpath.splitdrive`, so the tests can run them on any host. They are at `_architecture/code_map/filesystem.py:209`, `_prose/links.py:948` and `_meter/core/config.py:414`. `PureWindowsPath` would accept `C:/x`, which these checks refuse today, so switching to it would loosen what they admit.
- `dev/release/build_release_zip.py:49` uses `ntpath.isreserved` to check release file names against Windows rules while building on a Mac.

**Modules Python says not to import directly, or has removed: none found.** I searched for `nt`, `posix`, `_thread`, `_winapi`, `_io`, the `sre_*` modules, `imp`, `distutils`, `pipes`, `asyncore`, `cgi` and `pkg_resources`.

**Deprecated or unsafe calls: none found.** I searched for `datetime.utcnow`, `shutil.rmtree(onerror=)`, `tempfile.mktemp`, `codecs.open`, `yaml.load` and `os.system`. Three other hits are fine:
- `os.walk(onerror=)` is not deprecated.
- Both `tarfile` extractions pass `filter="data"`.
- The 13 SHA-1 calls compute git object IDs and pass `usedforsecurity=False`.

The 7 `xml.etree` imports read JUnit results from Cairn's own test runs, not outside input.

**`ctypes`: 9 tool files.** Here the standard library has no replacement:
- Windows job objects, which kill a worker's descendants when it closes.
- `NtCreateFile` handle-relative opens, which refuse reparse points.
- Process liveness through `OpenProcess`. `os.kill(pid, 0)` on Windows ends the process instead of testing it.
- `waitid` on macOS. Python 3.12.9 on this Mac has no `os.waitid`; 3.13.13 does.

The problem with `ctypes` is copying, not the module:

| Binding | Files that each bind it |
|---|---|
| Job object (`CreateJobObjectW`) | 5: `_git_read/windows.py`, `_security/audit`, `_architecture/code_map/filesystem.py`, `_test_graph/core/process.py`, `_prose/links.py` |
| Handle-relative file reading (`NtCreateFile`) | 4: `remote.py`, `_security/sweep`, `code_map/filesystem.py`, `_prose/links.py` |
| `OpenProcess` liveness | 3: `_session/lock.py`, `_test_graph/core/process.py`, `_security/audit` |

`WindowsAPI` in `code_map/filesystem.py` (lines 28–372) and `_WindowsAPI` in `_prose/links.py` (lines 788–1046) are 77% alike, line by line. I measured that with `difflib` on non-blank, non-comment lines. Only the code map copy has a Windows test (`tests/security/test_code_map.py`); no test names the prose copy.

Each of these jobs also exists on Mac and Linux, with different calls: `os.open` with `O_NOFOLLOW` and `dir_fd` for file reading, `start_new_session` and `killpg` for process groups, and `os.kill(pid, 0)` for liveness. Those calls appear in about 25 tool files. I have not compared those copies, so I do not yet know how many are true duplicates. Code Map already puts both platforms behind one interface (`PosixFilesystem` and `WindowsFilesystem` in `code_map/filesystem.py`). `_session/contained.py` already holds Cairn's contained file work: no read or write through a link or out of the project. Its docstring says its Windows path "has not been run".

## Proposal

1. **Keep `posixpath` and `ntpath` as they are.** Add nothing.
2. **One contained package, named for its job.** Move `_session/contained.py` into `dev/tools/_contained/`, installed with every module like `_git_read`. The session tool then imports it from there. The package has two parts, and each part holds its Mac/Linux and Windows code inside it, so callers ask for a job and never for a platform:
   - **files:** reading files and folders without following links or leaving a root, with the volume and reparse checks and the drive-form check. The two Windows readers and Code Map's POSIX reader merge into it.
   - **processes:** a worker's kill-on-close group (a job object on Windows, a process group on Mac and Linux), and checking whether a process is still running.

   It stays out of `_session`, because loading `_session` loads all eleven of its modules, `_git_read` among them. Code Map and the link checker would then pull in the session tool to read a file, and `_git_read`, which needs the process part, would load itself in a loop. The move also settles what `contained.py` takes today from `_session/encoder.py` and `_session/shared.py`. Load it through `tool_startup.load_source_package`. Each caller keeps its own policy: what it admits, its limits and its reason codes. The sweep's token and access-control calls stay in the sweep, because only the sweep uses them. Where copies differ, the plan lists each difference and keeps the stricter behavior. A difference that would change what any caller accepts stops the work for a Decision.
3. **Drop the dead fallback in `build_release_zip.py:49–51`.** It falls back to `PureWindowsPath.is_reserved`, which Python 3.13 deprecated with removal planned for 3.15. The release builder runs only on the release interpreter, `release_python = "3.13"` (`pyproject.toml:43`), so the fallback never runs. Use `ntpath.isreserved` alone.
4. **Small fix while the sweep is open.** Replace the inline `__import__("stat")` at `_security/sweep/__init__.py:2297` with the module's ordinary import.

Accepting this proposal also gives the permission the rules require for the new folder under `dev/tools/`.

## Tests this would make unnecessary

- **Path modules:** no test exists only because of `posixpath` or `ntpath`, so none goes.
- **The contained package:** it gets one test per promised refusal or containment class, run on every host. After that, caller tests that only re-test file or process containment through a caller guard the same code twice. The plan inventories them; the candidates are:
  - `tests/security/test_code_map.py:622` (directory decoder), `:693` (job kills the child on timeout) and `:764` (reparse refusal);
  - `tests/security/test_git_read.py:1710` (job close kills a descendant) and `:1751` (job setup fails before launch);
  - `tests/test_session_lock.py:189`, `:205` and `:217` (liveness).

  Each caller keeps one end-to-end test through its public entry. The plan adds any POSIX duplicates it finds. The link checker and `contained.py` gain Windows coverage they lack today.
- **Only if the Python floor rises to 3.13** (not proposed here; see Out of scope): `tests/security/test_git_read.py:1157` (`test_native_wait_observer_refuses_unavailable_or_invalid_results`) and the macOS `waitid` fallback it tests (`_git_read/posix.py:21–91`) would go. The `libproc` membership check at `posix.py:136` stays, because it has no standard-library equivalent.

## Rationale

Eight files bind the same Windows calls, and a fix to one copy reaches none of the others. Naming the package for a platform would split each job in half, with the shared package on Windows and each tool's own code on Mac and Linux. One package named for the job means one place to review link refusal, handle ownership and shutdown order on every platform, and one test of each promise. The path modules are already right, and changing them would break Windows.

Standard tier: the work moves containment and file-reading code without changing what any caller accepts. If the plan review finds such a change, the tier rises to heavy.

## Alternatives considered

- **Leave the copies.** Every Windows fix keeps landing up to five times, and the prose copy stays untested on Windows.
- **A Windows-only package.** Each job would stay split by platform, as described under Rationale.
- **Grow `contained.py` inside `_session`.** Other tools would load the whole session tool, and `_git_read` would load itself in a loop, as described under Proposal.
- **Use `pywin32`.** Cairn uses only the standard library (`README.md:97`).
- **Replace `ntpath.splitdrive` with `PureWindowsPath`.** That loosens the three drive checks, as shown above.
- **Share the one-line `posixpath` link-resolution expression.** It repeats in 7 files, but those files ship in separately installed modules, so sharing one line would add a cross-module dependency.

## Out of scope

Raising the Python floor to 3.13. `dev/rules/planning-board.md:27` says shipped tools support 3.12, so this is a separate direction call. It would remove the macOS `waitid` fallback and its test.

## Evidence / verification plan

- Run the affected test files through the test graph on Windows, Mac and Linux at the commit that adds the package.
- Compare the twin copies.
- Run the prose gates on this proposal and the plan.

## Signals the change is wrong

Any of these means the change is wrong:
- a caller's reason codes or accepted inputs change without a Decision;
- a Windows run of any caller fails where it passed before;
- the containment code repeated across tools does not shrink.
