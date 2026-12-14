# Keep the path modules; share the Windows system calls

**Author**: Claude (claude-e4f56026)
**Status**: awaiting-review
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**:
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Keep `posixpath` and `ntpath`, because they are Python's documented tools for paths that always use one form. Move the repeated Windows `ctypes` bindings into one shared, tested package, and drop one dead Python 3.12 fallback in the release builder.

Proposed paths: `dev/plans/2026-12-14-shared-windows-system-calls.md`, `dev/tools/_windows_api/`, `templates/skills/_lib/_windows_api/`.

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

## Proposal

1. **Keep `posixpath` and `ntpath` as they are.** Add nothing.
2. **One shared Windows package.** Make one package for the Windows bindings that more than one tool uses:
   - the job object for a worker;
   - process liveness;
   - handle-relative reading of files and folders, with its volume and reparse checks;
   - the drive-form check.

   Install it with every module, the way `_git_read` is (`templates/skills/_lib/`), and load it through `tool_startup.load_source_package`. Each caller keeps its own policy: what it admits, its limits and its reason codes. The sweep's token and access-control calls stay in the sweep, because only the sweep uses them. Where copies differ, the plan lists each difference and keeps the stricter behavior. A difference that would change what any caller accepts stops the work for a Decision.
3. **Drop the dead fallback in `build_release_zip.py:49–51`.** It falls back to `PureWindowsPath.is_reserved`, which Python 3.13 deprecated with removal planned for 3.15. The release builder runs only on the release interpreter, `release_python = "3.13"` (`pyproject.toml:43`), so the fallback never runs. Use `ntpath.isreserved` alone.
4. **Small fix while the sweep is open.** Replace the inline `__import__("stat")` at `_security/sweep/__init__.py:2297` with the module's ordinary import.

Accepting this proposal also gives the permission the rules require for the new folder under `dev/tools/`.

## Tests this would make unnecessary

- **Path modules:** no test exists only because of `posixpath` or `ntpath`, so none goes.
- **The shared package:** it gets one test per promised refusal or containment class, run on Windows. After that, caller tests that only re-test the binding through a caller guard the same code twice. The plan inventories them; the candidates are:
  - `tests/security/test_code_map.py:622` (directory decoder), `:693` (job kills the child on timeout) and `:764` (reparse refusal);
  - `tests/security/test_git_read.py:1710` (job close kills a descendant) and `:1751` (job setup fails before launch);
  - `tests/test_session_lock.py:189`, `:205` and `:217` (liveness).

  Each caller keeps one end-to-end test through its public entry. The prose copy gains Windows coverage it lacks today.
- **Only if the Python floor rises to 3.13** (not proposed here; see Out of scope): `tests/security/test_git_read.py:1157` (`test_native_wait_observer_refuses_unavailable_or_invalid_results`) and the macOS `waitid` fallback it tests (`_git_read/posix.py:21–91`) would go. The `libproc` membership check at `posix.py:136` stays, because it has no standard-library equivalent.

## Rationale

Eight files bind the same Windows calls, and a fix to one copy reaches none of the others. One package means one place to review handle ownership and shutdown order, and one Windows test of each promise. The path modules are already right, and changing them would break Windows.

Standard tier: the work moves Windows containment and file-reading code without changing what any caller accepts. If the plan review finds such a change, the tier rises to heavy.

## Alternatives considered

- **Leave the copies.** Every Windows fix keeps landing up to five times, and the prose copy stays untested on Windows.
- **Use `pywin32`.** Cairn uses only the standard library (`README.md:97`).
- **Replace `ntpath.splitdrive` with `PureWindowsPath`.** That loosens the three drive checks, as shown above.
- **Share the one-line `posixpath` link-resolution expression.** It repeats in 7 files, but those files ship in separately installed modules, so sharing one line would add a cross-module dependency.

## Out of scope

Raising the Python floor to 3.13. `dev/rules/planning-board.md:27` says shipped tools support 3.12, so this is a separate direction call. It would remove the macOS `waitid` fallback and its test.

## Evidence / verification plan

- Run the affected test files through the test graph on Windows at the commit that adds the package, and on Mac and Linux for the unchanged POSIX callers.
- Compare the twin copies.
- Run the prose gates on this proposal and the plan.

## Signals the change is wrong

Any of these means the change is wrong:
- a caller's reason codes or accepted inputs change without a Decision;
- a Windows run of any caller fails where it passed before;
- the Windows binding lines across the eight files do not fall.
