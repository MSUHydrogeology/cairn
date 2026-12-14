# Keep the path modules; share bounded running and file access in `_bounded`

**Author**: Claude (claude-e4f56026)
**Status**: awaiting-review
**Tier**: heavy
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**:
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Keep `posixpath` and `ntpath`, because they are Python's documented tools for paths that always use one form. Make one package, `dev/tools/_bounded/`, that runs a program within limits and reads or writes files within limits, on Mac, Linux and Windows alike. Move the seven process runners and the bounded file code that tools now copy into it, in two plans: running first, then files. What remains of `_git_read`, git's own rules, becomes one module, `dev/tools/git_read.py`, which uses `_bounded`. Close two gaps where security tools leave a child's descendants running. Also drop one dead Python 3.12 fallback in the release builder.

Proposed paths: `dev/plans/2026-12-14-bounded-running.md`, `dev/plans/2026-12-14-bounded-files.md`, `dev/tools/_bounded/`, `dev/tools/git_read.py`.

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

Each of these jobs also exists on Mac and Linux, with different calls: `os.open` with `O_NOFOLLOW` and `dir_fd` for file reading, and `start_new_session` and `killpg` for process groups. Code Map already puts both platforms behind one interface (`PosixFilesystem` and `WindowsFilesystem` in `code_map/filesystem.py`).

**Wider inventory at `2250b6a0b`.** I scanned every function in `dev/tools/`, `dev/release/` and `install/` for link-refusing or exclusive-create flags, process groups or jobs, and "limit + 1" oversize reads. This is a pattern search: it finds candidates, not proven duplicates.

- **Seven runners** start a program with a time limit, an output cap and a process group or job: `_git_read` (`posix.py`, `windows.py`), the test graph (`_test_graph/core/process.py`), the security audit (`_security/audit`), security verify (`_security/verify/__init__.py:733`), the Code Map scan supervisor (`code_map/cli.py:18`), session's Meter refresh child (`_session/handoff.py:126`, `:205`, `:311`) and session's interpreter version check (`_session/environment.py:525`).
- **About 15 tool files** read or write files without following links or past a size limit. They include `_session/contained.py`, `_git_read/paths.py`, Code Map's cache, scan worker and readers, the link checker, the intent tool's hook and log reads, Meter's log readers, the security sweep's private logs, verify's runner binding, session's lock and skill copies, and the test graph's config, store lock and run log.
- **`_git_read` holds three jobs:** running git under limits (`posix.py`, `windows.py`), link-free file checks (`component_chain`, `lstat_chain`, `checked_bytes` in `paths.py`), and git's own rules: allowed commands, settings that turn off hooks and helpers, choosing the git executable, and blob and hook-index reads.

**Four runners compared** (`_git_read`, test graph, audit, verify). All four share one core: put the child in a group, enforce time and output limits, stop the group and confirm it is empty. They differ in method:

- Only `_git_read` keeps the child unreaped while it stops the group (`waitid` with `WNOWAIT`), so the group's ID cannot pass to an unrelated process first. The others reap first.
- On Windows the child joins its kill-on-close job in three different ways. `_git_read`'s worker joins itself before starting git. The test graph enrolls a waiting worker and then releases it with a byte. The audit starts the child suspended, enrolls it, and resumes it with an undocumented `ntdll` call.
- Output handling is caller policy: separate in-memory caps for git, one merged file with live display and a report file for the test graph, and two polled files for audit and verify.

Two gaps:

- **Security verify** starts its child with no group or job, and on timeout kills only that child (`_security/verify/__init__.py:752–762`), so its descendants keep running on every host.
- **The security audit** stops descendants on Mac and Linux only after a timeout or overflow (`_security/audit/__init__.py:603–606`). After a normal exit they keep running; on Windows the job's close ends them.

I have not read what verify promises about descendants, so I cannot yet say whether either gap breaks a stated promise.

## Proposal

1. **Keep `posixpath` and `ntpath` as they are.** Add nothing.
2. **One `_bounded` package, named for its job.** It keeps a program or a file access within limits, and it is installed with every module like `_git_read`. A possible layout, which the plans settle:

   ```
   dev/tools/_bounded/
       __init__.py   shared limits and errors
       run.py        run a program under time, output and process-tree limits
       files.py      read or write inside a folder, no links, size-limited
       posix.py      the Mac/Linux system calls for both
       windows.py    the Windows system calls for both
   ```

   Callers ask for a job and never for a platform. Run and files share one package because `_git_read` needs both: two packages would double what the sweep and the Windows worker embed and pin, for no gain. A tool that only reads files also loads the runner code; I have not checked whether the loader runs every file or only reads and checks it.
3. **Git's rules become `git_read.py`.** The runner in `_git_read` moves to `_bounded/run.py`, and its file checks move to `_bounded/files.py`. What remains is one job, git's rules, in roughly 1,100 to 1,300 lines by my count of the code that stays, so it becomes one module, `dev/tools/git_read.py`, like the shared `tool_startup.py`. This partly reverses today's split of `git_read.py` into `_git_read`: the upgrade now retires `dev/tools/git_read.py` in adopters' projects (`install/_scaffold/config.py:1638`), and the plan undoes that retirement. The security sweep and the Windows worker embed `_git_read` as exact bytes with per-file hash pins (`_security/sweep/__init__.py:2268`, `_git_read/windows.py:152`), and `tool_startup.load_source_package` takes one package at a time. The running plan extends that embedding to the `_bounded` package plus the `git_read.py` module, once, and says which of the two the Windows worker needs.
4. **Plan 1, running.** Build the runner on `_git_read`'s Mac/Linux design, which keeps the child unreaped until its group is stopped. Choose one Windows way of joining the job, weighing the audit's undocumented resume call against an extra Python worker. Move the seven runners onto it. Each keeps its output handling as an option: memory or file, live display, and the test graph's report file. Close the two gaps above: verify runs its child in a group or job, and the audit stops descendants after a normal exit on Mac and Linux.
5. **Plan 2, files.** Move `_session/contained.py` and the file checks from `_git_read/paths.py` into `_bounded/files.py`. Merge in the two Windows readers and Code Map's POSIX reader. Then move the file users one caller at a time, each checked against that caller's tests. `contained.py` leaves `_session` because loading `_session` loads all eleven of its modules, `_git_read` among them, and `_git_read` would then load itself in a loop. The move also settles what `contained.py` takes today from `_session/encoder.py` and `_session/shared.py`.

   Load `_bounded` through `tool_startup.load_source_package`. Each caller keeps its own policy: what it admits, its limits and its reason codes. The sweep's token and access-control calls stay in the sweep, because only the sweep uses them. Where copies differ, the plan lists each difference and keeps the stricter behavior. A difference that would change what any caller accepts stops the work for a Decision.
6. **Drop the dead fallback in `build_release_zip.py:49–51`.** It falls back to `PureWindowsPath.is_reserved`, which Python 3.13 deprecated with removal planned for 3.15. The release builder runs only on the release interpreter, `release_python = "3.13"` (`pyproject.toml:43`), so the fallback never runs. Use `ntpath.isreserved` alone.
7. **Small fix while the sweep is open.** Replace the inline `__import__("stat")` at `_security/sweep/__init__.py:2297` with the module's ordinary import.

Accepting this proposal also gives the permission the rules require for the new folder under `dev/tools/`.

## Tests this would make unnecessary

- **Path modules:** no test exists only because of `posixpath` or `ntpath`, so none goes.
- **The `_bounded` package:** it gets one test per promised refusal or containment class, run on every host. After that, caller tests that only re-test file or process containment through a caller guard the same code twice. The plan inventories them; the candidates are:
  - `tests/security/test_code_map.py:622` (directory decoder), `:693` (job kills the child on timeout) and `:764` (reparse refusal);
  - `tests/security/test_git_read.py:1710` (job close kills a descendant) and `:1751` (job setup fails before launch);
  - `tests/test_session_lock.py:189`, `:205` and `:217` (liveness).

  Each caller keeps one end-to-end test through its public entry. The plans add any POSIX duplicates they find. The link checker and `contained.py` gain Windows coverage they lack today. The two closed gaps each need one planted case: a child whose descendant outlives it, shown stopped once for verify and once for the audit.
- **Only if the Python floor rises to 3.13** (not proposed here; see Out of scope): `tests/security/test_git_read.py:1157` (`test_native_wait_observer_refuses_unavailable_or_invalid_results`) and the macOS `waitid` fallback it tests (`_git_read/posix.py:21–91`) would go. The `libproc` membership check at `posix.py:136` stays, because it has no standard-library equivalent.

## Rationale

Seven runners and about 15 file users each carry their own version of the same limits, and a fix to one copy reaches none of the others. Two security tools have already fallen behind: they leave descendants running. Naming the package for a platform would split each job in half, with shared code on Windows and each tool's own code on Mac and Linux. One package named for the job gives one place to review link refusal, handle ownership and shutdown order on every platform, and one test of each promise. Two plans keep each change small enough for a reviewer to hold in one read. The path modules are already right, and changing them would break Windows.

Heavy tier: closing the two gaps changes what the security audit and verify do, which alters a high-risk surface. Moving the git reader's runner also changes what the sweep and the Windows worker embed and pin.

## Alternatives considered

- **Leave the copies.** Every Windows fix keeps landing up to five times, and the prose copy stays untested on Windows.
- **A Windows-only package.** Each job would stay split by platform, as described under Rationale.
- **Grow `contained.py` inside `_session`.** Other tools would load the whole session tool, and `_git_read` would load itself in a loop, as described under Proposal.
- **Separate packages for running and for files.** `_git_read` needs both, so the sweep and the Windows worker would embed and pin three packages instead of two.
- **Fold git's rules into `_bounded` too.** Git's allowed commands and settings are one caller's policy, not a limit on running or reading.
- **One plan.** Seven runners and about 15 file users on security tools and the git reader are too much for one review.
- **Use `pywin32`.** Cairn uses only the standard library (`README.md:97`).
- **Replace `ntpath.splitdrive` with `PureWindowsPath`.** That loosens the three drive checks, as shown above.
- **Share the one-line `posixpath` link-resolution expression.** It repeats in 7 files, but those files ship in separately installed modules, so sharing one line would add a cross-module dependency.

## Out of scope

- **Raising the Python floor to 3.13.** `dev/rules/planning-board.md:27` says shipped tools support 3.12, so this is a separate direction call. It would remove the macOS `waitid` fallback and its test.
- **The installer.** `install/_scaffold/security.py` has its own `_read_regular_bytes` and `_write_by_replacing`, which look like copies of `contained.py`'s. The installer runs from the Cairn download before any `dev/tools/` exists in the adopter's project, so sharing with it is a separate design problem.
- **Plain `subprocess.run` calls** in `remote.py`, `archive.py`, the release scripts and parts of the test graph run git or ssh without a process group. Whether each should be bounded is a separate question from sharing code.
- **Process liveness.** It runs nothing, and its three copies are about 20 lines each.

## Evidence / verification plan

- Run the affected test files through the test graph on Windows, Mac and Linux at the commit that ends each plan.
- Run the sweep's and the Windows worker's existing refusal of a changed embedded file against the new package list once.
- Compare the twin copies.
- Run the prose gates on this proposal and the plan.

## Signals the change is wrong

Any of these means the change is wrong:
- a caller's reason codes or accepted inputs change without a Decision;
- a Windows run of any caller fails where it passed before;
- verify or the audit still leaves a planted descendant running;
- the bounded running and file code repeated across tools does not shrink.
