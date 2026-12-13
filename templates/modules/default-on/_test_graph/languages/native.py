# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The launch code every native test runner shares (``languages/<name>/runner.py`` keeps only its own differences).

A native runner resolves its program, checks the committed inputs, starts a fixed driver with one request
and reads one report. This module holds those language-neutral jobs once: the program lookup and its identity, host
package folders, package pins, forbidden files, the bounded child and its environment, the request and report forms,
the origin check, the refusals, and the fold of a verified report into the rows the core records.

The child report is lines of tab-separated text (``parse_lines``), because some languages ship no JSON reader:
``commit``, ``runtime`` (path, version), ``file`` (path, origin), ``plan`` (path, case), ``case`` (path, case,
outcome, seconds), ``refuse`` (code) and a closing ``end``. A runner whose driver reports another form turns it into
the same report dictionary and calls ``validate_report``.

Like pytest and MATLAB, a plugin built on this module runs the branch's code with your rights.

Promises:
- ``project_program`` resolves project-selected programs and keeps tracked choices tied to the acquisition.
- ``toolchain`` accepts a selected host executable or finds one through host settings and defaults. It checks that the
  executable is outside the checkout and returns its path, version text and hashes.
- ``host_folder`` accepts only an absolute, existing folder outside the checkout with no path-list separator.
- ``check_pins`` refuses a package with no checksum and, when given an allowed set, any package outside it.
- ``read_locked`` and ``read_places`` read a copy's ``packages.csv`` (R's package list) and refuse a malformed one.
- ``run_child`` bounds time and merged output, stops descendants, and passes the caller's environment and input.
- ``validate_report`` returns evidence only for the requested files, the verified runtime and the requested origins;
  a planned case with no row, or a requested file with no result or an empty plan, counts as failed.
- ``refuse_host`` gives the one host refusal.
- ``begin`` refuses the host and a file outside the plugin's scope (the last always; a row with no
  driver has only the batch bound), then binds the committed inputs; ``finish`` checks the report, then the commit, runtime and inputs again, and gives the status.
- ``interface`` builds the names ``languages/__init__.py`` describes for a runner from its ``identity`` and ``run``.
"""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
import csv
import fnmatch
import hashlib
import io
import json
import math
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path, PurePosixPath

from ..core import select

PROTOCOL = 1
INPUT_LIMIT = 2 * 1024 * 1024
REPORT_LIMIT = 64 * 1024 * 1024
FILE_LIMIT = 20_000
OUTCOMES = ('passed', 'failed', 'incomplete')
HOST_ENV = frozenset({'HOME', 'USERPROFILE', 'USER', 'LOGNAME', 'SystemRoot', 'WINDIR',
                      'TMPDIR', 'TMP', 'TEMP', 'LANG', 'LC_ALL', 'LC_CTYPE',
                      'LM_LICENSE_FILE', 'MLM_LICENSE_FILE'})
NATIVE_PATH = '_test_graph/languages/native.py'  # this file, below the tool folder
_NAME = re.compile(r'[A-Za-z0-9_+@.-]+')


def tool_file(config, name):
    """Return a tool-folder path ``name`` below the configured tool folder."""
    return '/'.join(part for part in (config['toolFolder'], name) if part)


def folder(config, plugin):
    """Return the folder (posix, ``''`` for the root) that holds the plugin's setup file and its package files."""
    parent = PurePosixPath(config['plugins'][plugin]['setup']).parent
    return '' if str(parent) == '.' else parent.as_posix()


def join(base, name):
    """Return ``name`` below the posix folder ``base`` (``''`` is the root)."""
    return f'{base}/{name}' if base else name


# ---------------------------------------------------------------------------
# Reading files
# ---------------------------------------------------------------------------


def plain_file(root, name):
    """Find a regular file through plain paths beneath a physical directory.

    Promises:
    - Return the path of a regular file named by a printable relative name, with
      no link on the way below ``root``.
    - Raise ``ValueError`` for a name with an empty, ``.`` or ``..`` part, a
      backslash or a colon, or for a file that is missing, linked or not regular.
    """
    if not isinstance(name, str) or not name.isprintable() or '\\' in name or ':' in name:
        raise ValueError('invalid native input path')
    parts = name.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise ValueError('invalid native input path')
    path = Path(root).joinpath(*parts)
    try:
        if (path.resolve(strict=True) == path and stat.S_ISREG(path.lstat().st_mode)
                and not select.session_kernel().path_has_link(path, root=Path(root))):
            return path
    except (OSError, RuntimeError):      # RuntimeError: the session kernel's refusal (a LifecycleError)
        pass
    raise ValueError('native input is missing or is not a plain file')


def read(path, limit, follow_links=False):
    """Read bounded bytes from one regular file (the session kernel's shared read); a link is refused unless ``follow_links``.

    Promises:
    - Return at most ``limit`` bytes of one regular file; follow a link only with
      ``follow_links``.
    - Raise ``ValueError``, with no file content, for a file that is missing,
      linked, changed during the read or over the limit.
    """
    kernel = select.session_kernel()
    path = Path(path)
    try:
        return kernel.read_regular_bytes(path, limit, root=path.parent, follow_links=follow_links)
    except (OSError, kernel.LifecycleError) as error:
        raise ValueError('native input or report is missing, linked, changed or over its limit') from error


def file_sha256(path):
    """Return the SHA-256 of a regular file read in blocks (a program may be far over the input limit).

    Raises ``OSError`` or the kernel's ``LifecycleError`` for a link, a file that is not regular, a change while read.

    Promises:
    - Return the SHA-256 of a regular file read in blocks, with no size limit.
    - Raise ``OSError`` or the kernel's ``LifecycleError`` for a link, a file that
      is not regular, or a change during the read.
    """
    path = Path(path)
    digest = hashlib.sha256()
    with select.session_kernel().open_regular(path, root=path.parent) as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def committed_file(root, tracked, name):
    """Return ``(path, bytes)`` of a tracked plain file whose bytes equal its blob in the acquisition commit.

    Promises:
    - Return the path and bytes of a tracked plain file whose bytes equal its blob
      in the acquisition commit.
    - Raise ``ValueError`` for a name that is not tracked or not a plain file, or
      whose bytes differ from the commit.
    """
    entry = tracked.get(name)
    if entry is None or entry[1] is not None:
        raise ValueError('native input is not a tracked plain file')
    path = plain_file(root, name)
    data = read(path, INPUT_LIMIT, follow_links=True)
    digest = select._blob_digest(len(data))
    digest.update(data)
    if digest.hexdigest() != entry[0]:
        raise ValueError('native input differs from the acquisition commit')
    return path, data


def head_tracked(root):
    """Return the tracked files (``{name: (blob, link target)}``) of the checkout's ``HEAD`` commit.

    Promises:
    - List tracked entries from the verified HEAD revision through the Git reader.
    """
    commit = select.verify_revision(root, 'HEAD')
    return select._list_revision(root, commit)


def source_hashes(root, config, **files):
    """Return ``{name_sha256: digest}`` for this module and each named tool file (``bridge``, ``driver``).

    Promises:
    - Return the SHA-256 of this module and of each named tool file, read as plain
      files under ``root``, keyed ``<name>_sha256``.
    - Raise ``ValueError`` when a named file is missing, linked or over the input
      limit.
    """
    paths = {'native': NATIVE_PATH, **files}
    return {f'{key}_sha256': hashlib.sha256(read(plain_file(root, tool_file(config, name)), INPUT_LIMIT, follow_links=True)).hexdigest()
            for key, name in paths.items()}


# ---------------------------------------------------------------------------
# The host: programs, folders, environment
# ---------------------------------------------------------------------------


def same_folder(path, folder):
    """Return whether a resolved path is in a folder, including case aliases.

    Promises:
    - Compare each resolved ancestor with ``folder`` by filesystem identity.
    - Return false when no ancestor is the folder.
    """
    path, folder = Path(path).resolve(strict=True), Path(folder).resolve(strict=True)
    return any(os.path.samefile(part, folder) for part in (path, *path.parents))


def _named_in_folder(path, folder):
    """Check lexical ancestors as well as the resolved target."""
    return any(os.path.samefile(part, folder) for part in (path, *path.parents)) or same_folder(path, folder)


def recorded_program(caller, section, name, env_name):
    """Return a host program's recorded spelling.

    Promises:
    - Return the stored path unchanged, or None if the entry is absent or marked unused.
    - Refuse a stale entry and name the entry and its invocation override.
    """
    record = select.session_kernel().read_environment(Path(caller)).get(section, {}).get(name, {})
    if record.get('state') == 'stale':
        raise ValueError(f'the recorded {section}.{name} is stale. Refresh the entry or set {env_name}.')
    entry = record.get('value')
    return entry.get('path') if isinstance(entry, dict) else entry


def project_program(value, env_name, default, *, root, section='compilers', name=None, executable=True,
                    preserve_argv=False, environment_root=None):
    """Resolve a project program or its host fallback without running it.

    Promises:
    - Refuse network-share spellings before any filesystem access.
    - Bind checkout-relative files to their committed bytes.
    - For a bare name, prefer an invocation override to the caller's recorded choice and use the fixed absolute PATH
      when neither is configured. Refuse a stale recorded choice unless overridden.
    - Return the resolved path and a tracked name, or None for a host file.
    - With ``preserve_argv``, preserve the checked spelling of a host program's path.
    - Use ``environment_root`` for the caller's local record when supplied. Refuse absolute paths
      controlled by the caller's Git index or an enclosing worktree of the same repository,
      or inside a separate acquisition.
    """
    if value is not None and (not isinstance(value, str) or not value or not value.isprintable()):
        raise ValueError('program name must be printable text')
    if value is not None and len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
        raise ValueError('network-share program paths are not allowed')
    root = Path(root).resolve()
    if value is not None and not Path(value).is_absolute() and ('/' in value or '\\' in value):
        path, _ = committed_file(root, head_tracked(root), value)
        if executable and not os.access(path, os.X_OK):
            raise ValueError('project program is not executable')
        return path, value
    caller = root if environment_root is None else Path(environment_root).resolve()
    if value is not None and not Path(value).is_absolute():
        selected = os.environ.get(env_name) or recorded_program(caller, section, name or value, env_name)
        value = selected or shutil.which(
            value, path=os.pathsep.join(p for p in os.defpath.split(os.pathsep) if os.path.isabs(p)))
    if value is None:
        value = os.environ.get(env_name) or (default() if callable(default) else default)
    if not value or len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
        raise ValueError(f'{env_name} does not name an available local program')
    given = Path(value)
    if not given.is_absolute():
        raise ValueError(f'{env_name} must name an absolute program')
    path = given.resolve(strict=True)
    if caller != root and _named_in_folder(given, root):
        raise ValueError('an absolute program path may not lie inside the private checkout')
    if select.session_kernel().is_tracked_program(caller, given):
        raise ValueError('Git tracks the absolute program or its environment. Use a plain checkout-relative path '
                         'to a tracked executable or name an untracked installation.')
    if not path.is_file() or executable and not os.access(path, os.X_OK):
        raise ValueError('program is not an executable regular file' if executable else 'file is not regular')
    return (given if preserve_argv else path), None


def toolchain(env_name, default, version_args, *, root, plain=False, check=None, selected=None, project_root=None):
    """Return the identity of a selected or host-discovered executable.

    Promises:
    - Use ``selected`` first, including a project-selected host path, then the named environment variable, then
      ``default`` (a path or a function that returns one or None).
    - Require an absolute, regular executable whose given and resolved paths are outside the checkout. Require a
      plain path when ``plain`` is set and apply ``check`` to the resolved path when supplied.
    - For a program already selected by ``project_program``, allow an untracked executable inside
      ``project_root`` when measuring that same checkout. Keep refusing paths inside a private acquisition.
    - Return the resolved path and byte hash. With ``version_args``, run one bounded probe and return its first line,
      trimmed output and a hash of the raw output.

    Returns
    -------
    dict
        ``path`` (the resolved program), ``sha256`` (its bytes), ``version`` (the first line of the output, or
        ``''``), ``output`` (all of it) and ``version_sha256``.
    """
    value = selected if selected is not None else os.environ.get(env_name)
    if value is None:
        value = default() if callable(default) else default
    if not value:
        raise ValueError(f'{env_name} is unset: name the installed program on the host')
    given = Path(value)
    if not given.is_absolute():
        raise ValueError(f'{env_name} must name an absolute program')
    root = Path(root).resolve()
    try:
        path = given.resolve(strict=True)
        if _named_in_folder(given, root) and (
                selected is None or project_root is None or Path(project_root).resolve() != root
                or select.session_kernel().is_tracked_program(root, given)):
            raise ValueError(f'the program {env_name} names lies inside the checkout')
        if (plain and path != given) or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError(f'the program {env_name} names must be a plain executable file')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'the program {env_name} names is unavailable') from error
    if check is not None:
        check(path)
    identity = {'path': str(path), 'sha256': file_sha256(path), 'version': '', 'version_sha256': '', 'output': ''}
    if version_args:
        with tempfile.TemporaryDirectory(prefix='cairn-version-') as folder:
            code, output, _ = run_child([str(path), *version_args], child_env(), Path(folder),
                                        {'seconds': 30, 'output': 4096})
        text = output.decode('utf-8', 'replace').strip()
        if code or not text or not text.splitlines()[0].isprintable():
            raise ValueError(f'the program {env_name} names did not report its version')
        identity['version'] = text.splitlines()[0].strip()
        identity['output'] = text
        identity['version_sha256'] = hashlib.sha256(output).hexdigest()
    return identity


def host_folder(env_name, root):
    """Return an existing host-set package folder.

    Promises:
    - Refuse invalid folder spellings before inspecting the filesystem.
    - Return the resolved path of an existing folder outside the checkout.
    - Keep path-list separators out of the folder and checkout paths.
    """
    value = os.environ.get(env_name)
    if not value:
        raise ValueError(f'{env_name} is unset: name the host folder')
    reason = select.session_kernel().folder_refusal(value, Path(root))
    if reason is not None:
        raise ValueError(f'{env_name}: {reason}')
    folder = Path(value)
    try:
        resolved = folder.resolve(strict=True)
        if os.pathsep in str(resolved):
            raise ValueError(f'{env_name} resolves to a path with a path-list separator. Name another folder.')
        if not resolved.is_dir():
            raise ValueError(f'{env_name} must name an existing folder')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'{env_name} is unavailable') from error
    return resolved


def child_env(extra=None):
    """Build the environment for a native child process.

    Promises:
    - Keep inherited names on the current ``HOST_ENV`` list. Compare names without regard to case on Windows and
      match their exact spelling on other hosts. Preserve the spelling and value of every kept entry.
    - Use ``os.defpath`` for ``PATH``, then apply any explicit entries from ``extra``.
    """
    if os.name == 'nt':
        allowed = {name.upper() for name in HOST_ENV}
        env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    else:
        env = {key: value for key, value in os.environ.items() if key in HOST_ENV}
    env['PATH'] = os.defpath
    env.update(extra or {})
    return env


def check_pins(found, allowed=None):
    """Check ``(name, version, checksum)`` entries read from a language's lock file; return them sorted.

    A package without a checksum is refused. With ``allowed`` (a set of names), a package outside it is refused
    too; the shipped runners pass none.
    """
    pins = []
    for entry in found:
        if not (isinstance(entry, (tuple, list)) and len(entry) == 3
                and all(isinstance(part, str) and part for part in entry[:2])):
            raise ValueError('a package pin is malformed')
        name, version, checksum = entry
        if not isinstance(checksum, str) or not checksum:
            raise ValueError(f'package {name} has no checksum in the lock file')
        if allowed is not None and name not in allowed:
            raise ValueError(f'package {name} is not on the allowed list')
        pins.append((name, version, checksum))
    return sorted(pins)


_PLACES = ('library', 'host')  # where an R package may load from


def _rows(data):
    """Return the ``(name, version, sha256, place)`` rows of a ``packages.csv``.

    The header is ``package,version,sha256`` (every package in R's own library) or ``package,version,sha256,place``.
    """
    try:
        rows = list(csv.reader(io.StringIO(data.decode('utf-8'))))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError('packages.csv is not readable') from error
    plain, placed = ['package', 'version', 'sha256'], ['package', 'version', 'sha256', 'place']
    if not rows or rows[0] not in (plain, placed) or len(rows) < 2:
        raise ValueError('packages.csv must have the header package,version,sha256[,place] and at least one row')
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('packages.csv has a malformed row')
    found = [(*row[:3], row[3] if len(row) == 4 else 'library') for row in rows[1:]]
    if any(place not in _PLACES for *_, place in found):
        raise ValueError('packages.csv names a place other than library or host')
    return found


def read_locked(data):
    """Return the sorted ``(name, version, checksum)`` rows of a ``packages.csv``.

    Promises:
    - Refuse an unreadable file, a wrong header, a malformed row, a package with no checksum and a package listed twice.
    """
    pins = check_pins([row[:3] for row in _rows(data)])
    if len({name for name, _, _ in pins}) != len(pins):
        raise ValueError('packages.csv lists a package twice')
    return pins


def read_places(data):
    """Return ``{name: place}`` for a ``packages.csv``: ``library`` (R's own) or ``host`` (the host folder).

    Promises:
    - Return a place for every listed package, and refuse any file ``read_locked`` refuses or a place other than
      ``library`` or ``host``.
    """
    read_locked(data)
    return {name: place for name, _, _, place in _rows(data)}


def refuse_files(tracked, patterns):
    """Refuse a tracked file whose path matches a pattern (a file that changes what a language loads).

    Names compare without regard to case, because the Mac's disk reads ``.CARGO`` as ``.cargo``.
    """
    folded = [pattern.casefold() for pattern in patterns]
    for name in sorted(tracked):
        if any(fnmatch.fnmatchcase(name.casefold(), pattern) for pattern in folded):
            raise ValueError(f'the tracked file {name} would change what the run loads')


def refuse_host():
    """Refuse a host that is not the Mac (the one message)."""
    if sys.platform != 'darwin':
        raise ValueError('this native graph plugin runs on a Mac only')


@contextmanager
def _posix_process(argv, cwd, env, feed, output, pass_fds):
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=feed, stdout=output,
                                   stderr=subprocess.STDOUT, pass_fds=pass_fds, start_new_session=True)
    except OSError as error:
        raise ValueError('a native program could not start') from error
    try:
        yield process
    finally:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()


_WINDOWS_WORKER = """
import json, subprocess, sys
from pathlib import Path

if sys.stdin.buffer.read(1) != b'1':
    raise SystemExit(1)
folder = Path(sys.argv[1])
argv, cwd, env = json.loads((folder / 'request').read_text(encoding='ascii'))
with (folder / 'input').open('rb') as feed:
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=feed, stderr=subprocess.STDOUT)
    except OSError:
        status = 'start'
    else:
        status = str(process.wait())
(folder / 'status').write_text(status, encoding='ascii')
"""
_WINDOWS_STOP_SECONDS = 5.0


@dataclass
class _WindowsScratch:
    folder: Path
    removable: bool = True

    def cleanup(self):
        if self.removable:
            shutil.rmtree(self.folder)


class _WindowsJob:
    """An unnamed job the supervisor owns until it has checked descendant exit."""

    def __init__(self):
        import ctypes as C
        from ctypes import wintypes as W

        class BasicLimits(C.Structure):
            _fields_ = [('process_time', C.c_int64), ('job_time', C.c_int64), ('flags', W.DWORD),
                        ('minimum', C.c_size_t), ('maximum', C.c_size_t), ('processes', W.DWORD),
                        ('affinity', C.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD)]

        class ExtendedLimits(C.Structure):
            _fields_ = [('basic', BasicLimits), ('io_counters', C.c_uint64 * 6),
                        ('process_memory', C.c_size_t), ('job_memory', C.c_size_t),
                        ('peak_process_memory', C.c_size_t), ('peak_job_memory', C.c_size_t)]

        class Accounting(C.Structure):
            _fields_ = [('times', C.c_int64 * 4), ('page_faults', W.DWORD), ('total', W.DWORD),
                        ('active', W.DWORD), ('terminated', W.DWORD)]

        try:
            kernel = C.WinDLL('kernel32.dll', winmode=0x800, use_last_error=True)
            for name, arguments, result in (
                ('CreateJobObjectW', [C.c_void_p, W.LPCWSTR], W.HANDLE),
                ('SetInformationJobObject', [W.HANDLE, C.c_int, C.c_void_p, W.DWORD], W.BOOL),
                ('OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
                ('AssignProcessToJobObject', [W.HANDLE, W.HANDLE], W.BOOL),
                ('QueryInformationJobObject', [W.HANDLE, C.c_int, C.c_void_p, W.DWORD, C.c_void_p], W.BOOL),
                ('TerminateJobObject', [W.HANDLE, W.UINT], W.BOOL),
                ('CloseHandle', [W.HANDLE], W.BOOL),
            ):
                function = getattr(kernel, name)
                function.argtypes, function.restype = arguments, result
        except (AttributeError, OSError) as error:
            raise ValueError('the Windows native job APIs could not be loaded') from error
        settings = ExtendedLimits()
        settings.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        self._kernel, self._byref, self._sizeof = kernel, C.byref, C.sizeof
        self._accounting = Accounting()
        self._handle = kernel.CreateJobObjectW(None, None)
        if not self._handle:
            raise ValueError('the Windows native job could not be created')
        if not kernel.SetInformationJobObject(self._handle, 9, C.byref(settings), C.sizeof(settings)):
            self.close()
            raise ValueError('the Windows native job could not be configured')

    def close(self):
        if not self._kernel.CloseHandle(self._handle):
            raise ValueError('the Windows native job handle could not be closed')

    def enroll(self, pid):
        # PROCESS_SET_QUOTA | PROCESS_TERMINATE is all assignment needs.
        handle = self._kernel.OpenProcess(0x0100 | 0x0001, False, pid)
        if not handle:
            raise ValueError('the Windows native worker could not be opened')
        try:
            if not self._kernel.AssignProcessToJobObject(self._handle, handle):
                raise ValueError('the Windows native worker could not join its job')
        finally:
            self._kernel.CloseHandle(handle)

    def _active(self):
        if not self._kernel.QueryInformationJobObject(self._handle, 1, self._byref(self._accounting),
                                                      self._sizeof(self._accounting), None):
            raise ValueError('the Windows native job could not be checked for remaining processes')
        return self._accounting.active

    def stop(self, deadline):
        if not self._active():
            return
        if not self._kernel.TerminateJobObject(self._handle, 1):
            raise ValueError('the Windows native job could not be terminated')
        while self._active():
            if time.monotonic() >= deadline:
                raise ValueError('the Windows native job did not finish stopping its processes')
            time.sleep(0.02)


@contextmanager
def _windows_process(scratch, output):
    job = _WindowsJob()
    process = None
    enrolled = False
    try:
        scratch.removable = False
        try:
            process = subprocess.Popen([sys.executable, '-I', '-S', '-B', '-c', _WINDOWS_WORKER, str(scratch.folder)],
                                       stdin=subprocess.PIPE, stdout=output, stderr=subprocess.STDOUT)
        except OSError as error:
            raise ValueError('a native program could not start') from error
        job.enroll(process.pid)
        enrolled = True
        try:
            with process.stdin as gate:
                gate.write(b'1')
        except OSError as error:
            raise ValueError('the Windows native worker could not be released') from error
        yield process
    finally:
        try:
            _stop_windows_process(job, process, enrolled)
        except BaseException as error:
            raise ValueError(f'Windows native cleanup could not be confirmed; files kept at {scratch.folder}') from error
        scratch.removable = True


def _stop_windows_process(job, process, enrolled):
    deadline = time.monotonic() + _WINDOWS_STOP_SECONDS
    try:
        if process is not None:
            if enrolled:
                job.stop(deadline)
            elif process.poll() is None:
                process.kill()
    finally:
        try:
            job.close()
        finally:
            if process is not None:
                try:
                    process.stdin.close()
                finally:
                    process.wait(timeout=max(0.0, deadline - time.monotonic()))


def _windows_status(folder, process):
    try:
        with (folder / 'status').open('rb') as stream:
            status = stream.read(16)
        if process.returncode != 0:
            raise ValueError('the native worker exited unsuccessfully')
        if status != b'start':
            return int(status)
    except (OSError, ValueError) as error:
        raise ValueError('the Windows native worker did not return a program status') from error
    raise ValueError('a native program could not start')


def run_child(argv, env, cwd, limits, *, stdin=b'', report=False, watch=None, echo=None):
    """Run one child to its end and return ``(exit code, output bytes, report bytes)``.

    ``limits`` holds ``seconds`` and ``output`` (the byte cap of stdout and stderr together; the report has its own
    cap, ``REPORT_LIMIT``). ``stdin`` is its input.

    Promises:
    - Pass the supplied arguments, environment, working directory and input to the program without a shell.
    - Return the program's status and merged stdout and stderr. Echo bounded output while it runs if requested,
      and call ``watch`` about every two seconds while it runs and once after it ends.
    - Stop the POSIX group or Windows job when the run ends or is interrupted. Raise ``ValueError`` on a timeout,
      oversized output or a program that cannot start. If Windows cleanup cannot be confirmed, raise ``ValueError``
      with the path of the private files kept for inspection.
    - With ``report`` on POSIX, return the bytes sent to the inherited ``CAIRN_REPORT_FD``. On Windows, refuse
      ``report`` before starting a program.
    """
    deadline = time.monotonic() + limits['seconds']
    windows = os.name == 'nt'
    with ExitStack() as files:
        sink = None
        if windows:
            if report:
                raise ValueError('a native report descriptor is available on POSIX only')
            folder = Path(tempfile.mkdtemp(prefix='cairn-native-'))
            scratch = _WindowsScratch(folder)
            files.callback(scratch.cleanup)
            words = os.fsdecode(argv) if isinstance(argv, (str, bytes, os.PathLike)) else list(map(os.fsdecode, argv))
            request = words, None if cwd is None else os.fsdecode(cwd), dict(env)
            (folder / 'request').write_text(json.dumps(request), encoding='ascii')
            (folder / 'input').write_bytes(stdin)
            writer = files.enter_context((folder / 'output').open('wb'))
            output = files.enter_context((folder / 'output').open('rb', buffering=0))
            launch = _windows_process(scratch, writer)
        else:
            feed = files.enter_context(tempfile.TemporaryFile())
            output = files.enter_context(tempfile.TemporaryFile())
            sink = files.enter_context(tempfile.TemporaryFile())
            feed.write(stdin)
            feed.seek(0)
            env = dict(env)
            pass_fds = ()
            if report:
                env['CAIRN_REPORT_FD'] = str(sink.fileno())
                pass_fds = (sink.fileno(),)
            launch = _posix_process(argv, cwd, env, feed, output, pass_fds)

        shown, watched = 0, time.monotonic()

        def show(*, final=False):
            nonlocal shown
            size = os.fstat(output.fileno()).st_size
            if size > limits['output']:
                raise ValueError('a native program wrote more output than its limit')
            while echo is not None and shown < size:
                if windows:
                    output.seek(shown)
                    block = output.read(min(64 * 1024, size - shown))
                else:
                    block = os.pread(output.fileno(), size - shown, shown)
                if not block:
                    if final:
                        raise ValueError('a native program output file ended early')
                    break
                echo.write(block)
                echo.flush()
                shown += len(block)
                if not final:
                    break

        with launch as process:
            while process.poll() is None:
                if time.monotonic() > deadline:
                    raise ValueError('a native program ran past its time limit')
                show()
                if watch is not None and time.monotonic() - watched >= 2.0:
                    watch()
                    watched = time.monotonic()
                if sink is not None and os.fstat(sink.fileno()).st_size > REPORT_LIMIT:
                    raise ValueError('a native report is over its limit')
                time.sleep(0.02)
        code = _windows_status(folder, process) if windows else process.returncode
        show(final=True)
        if watch is not None:
            watch()
        output.seek(0)
        text = output.read(limits['output'] + 1)
        if len(text) > limits['output']:
            raise ValueError('a native program wrote more output than its limit')
        if sink is None:
            return code, text, b''
        sink.seek(0)
        return code, text, sink.read(REPORT_LIMIT + 1)


# ---------------------------------------------------------------------------
# The request and the report
# ---------------------------------------------------------------------------


def _field(value):
    if not isinstance(value, str) or not value or not value.isprintable() or '\t' in value:
        raise ValueError('a native request or report field is not plain text')
    return value


def request_lines(commit, root, driver, setup, files, *, extra=()):
    """Return the request a child reads: tab-separated lines ``protocol``, ``commit``, ``root``, ``driver``,
    ``setup``, ``file`` (path, absolute path) and any ``extra`` ``(key, value)`` pairs."""
    lines = [('protocol', str(PROTOCOL)), ('commit', commit), ('root', str(root)), ('driver', str(driver)),
             ('setup', str(setup)), *extra, *(('file', path, str(absolute)) for path, absolute in files)]
    return ''.join('\t'.join(_field(part) for part in line) + '\n' for line in lines).encode('utf-8')


def parse_lines(text):
    """Read a child's line report into the report dictionary ``validate_report`` takes.

    The lines are ``commit``, ``runtime`` (path, version), ``file`` (path, origin), ``plan`` (path, case), ``case``
    (path, case, outcome, seconds), ``refuse`` (code) and a closing ``end``. A report with no ``end`` is cut short and
    refused; any unknown or repeated line is refused.
    """
    if isinstance(text, bytes):
        try:
            text = text.decode('utf-8')
        except UnicodeDecodeError as error:
            raise ValueError('invalid native report') from error
    if not text.endswith('\n'):
        raise ValueError('invalid native report')
    report = {'commit': None, 'runtime': None, 'files': {}, 'rows': [], 'error': None, 'done': False}
    for line in text.split('\n')[:-1]:
        if report['done']:
            raise ValueError('invalid native report')
        kind, *fields = line.split('\t')
        shape = {'commit': 1, 'runtime': 2, 'file': 2, 'plan': 2, 'case': 4, 'refuse': 1, 'end': 0}.get(kind)
        if shape is None or len(fields) != shape or not all(
                field and field.isprintable() for field in fields) and kind != 'end':
            raise ValueError('invalid native report')
        if kind == 'commit' and report['commit'] is None:
            report['commit'] = fields[0]
        elif kind == 'runtime' and report['runtime'] is None:
            report['runtime'] = {'path': fields[0], 'version': fields[1]}
        elif kind == 'refuse' and report['error'] is None:
            report['error'] = fields[0]
        elif kind == 'file':
            if fields[0] in report['files']:
                raise ValueError('invalid native report')
            report['files'][fields[0]] = {'origin': fields[1], 'planned': []}
        elif kind == 'plan':
            entry = report['files'].get(fields[0])
            if entry is None:
                raise ValueError('invalid native report')
            entry['planned'].append(fields[1])
        elif kind == 'case':
            try:
                seconds = float(fields[3])
            except ValueError as error:
                raise ValueError('invalid native report') from error
            report['rows'].append({'file': fields[0], 'case': fields[1], 'outcome': fields[2], 'seconds': seconds})
        elif kind == 'end':
            report['done'] = True
        else:
            raise ValueError('invalid native report')
    if not report['done']:
        raise ValueError('invalid native report')
    del report['done']
    return report


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate native report key')
        result[key] = value
    return result


def _constant(_):
    raise ValueError('invalid native report constant')


def load_json(raw):
    """Parse a JSON report of bounded size without repeated keys or non-finite numbers."""
    if not isinstance(raw, bytes) or len(raw) > REPORT_LIMIT:
        raise ValueError('a native report exceeds its limit or is not bytes')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_unique_pairs, parse_constant=_constant)
    except (ValueError, RecursionError) as error:
        raise ValueError('invalid native report') from error


def check_origins(root, reported):
    """Check ``(requested, reported)`` path pairs: each reported source path equals the requested absolute path,
    which lies inside the private checkout."""
    root = Path(root)
    for requested, found in reported:
        if (not isinstance(found, str) or found != requested or not Path(requested).is_absolute()
                or not Path(requested).is_relative_to(root)):
            raise ValueError('a native test or guarded source resolved outside the requested origin')


def _case_name(case):
    return isinstance(case, str) and bool(case) and case.isprintable() and not case.isspace() \
        and len(case) <= 2048 and '::' not in case


def validate_report(report, request, expected, bound, runtime, *, backend, refusals=None):
    """Return normalized evidence only when the report dictionary matches the bound request.

    ``report`` holds ``commit``, ``runtime``, ``error``, ``files`` and ``rows`` (``parse_lines`` gives it).
    ``expected`` is the runtime the identity measured, in the report's own form; ``bound`` is the driver and setup
    binding and ``runtime`` the identity the evidence carries. ``request`` holds ``commit``, ``root`` and ``files``
    (dictionaries with ``path`` and ``absolute``).

    Promises:
    - Refuse a report of another commit, runtime or file, a repeated or foreign case, and a malformed row.
    - A planned case with no row, and a requested file with no result or an empty plan, are failed.
    """
    refusals = refusals or {}
    if not isinstance(report, dict) or set(report) != {'commit', 'runtime', 'files', 'rows', 'error'}:
        raise ValueError('invalid native report')
    if report['error'] is not None:
        raise ValueError(refusals.get(report['error'], 'the native driver refused the request'))
    if report['commit'] != request['commit'] or report['runtime'] != expected:
        raise ValueError('the native report has foreign runtime or acquisition evidence')
    wanted = {item['path']: item for item in request['files']}
    if not isinstance(report['files'], dict) or not set(report['files']) <= set(wanted):
        raise ValueError('the native report names a foreign test file')
    check_origins(request['root'], [(wanted[name]['absolute'], entry.get('origin'))
                                    for name, entry in report['files'].items()])
    for entry in report['files'].values():
        planned = entry['planned']
        if not isinstance(planned, list) or not all(_case_name(case) for case in planned) \
                or len(set(planned)) != len(planned):
            raise ValueError('the native driver did not plan distinct cases for each requested file')
    rows = {}
    for row in report['rows']:
        if (not isinstance(row, dict) or set(row) != {'file', 'case', 'outcome', 'seconds'}
                or row['file'] not in report['files'] or row['outcome'] not in OUTCOMES
                or type(row['seconds']) not in (int, float) or not math.isfinite(row['seconds'])
                or row['seconds'] < 0):
            raise ValueError('invalid native case outcome')
        key = (row['file'], row['case'])
        if key in rows or row['case'] not in report['files'][row['file']]['planned']:
            raise ValueError('the native report repeats a case or names a foreign case')
        rows[key] = row
    files = {}
    for name in wanted:
        entry = report['files'].get(name)
        if entry is None:
            files[name] = {'collected': [], 'outcomes': {}}  # no result for a requested file: it fails
            continue
        planned = entry['planned']
        outcomes = {}
        for case in planned:
            row = rows.get((name, case))
            kind = row['outcome'] if row else 'failed'  # a planned case that never reported failed
            outcomes[case] = {'passed': kind == 'passed', 'failed': kind == 'failed',
                              'incomplete': kind == 'incomplete', 'duration': float(row['seconds']) if row else 0.0}
        files[name] = {'collected': planned, 'outcomes': outcomes}
    return {'backend': backend, 'runtime': runtime, **bound, 'files': files}


# ---------------------------------------------------------------------------
# One launch
# ---------------------------------------------------------------------------


def acquisition(root, config, plugin, runtime, *, bridge, driver=None):
    """Read the committed inputs every launch binds: the commit, the tracked list, the driver and the setup.

    ``runtime`` holds the identity's ``native_sha256``, ``bridge_sha256`` and ``driver_sha256``; each committed
    file must have exactly those bytes. Returns ``(commit, tracked, driver path, setup path, setup bytes,
    verified)`` where ``verified`` is the set of tracked names to check again after the run. A row with no ``driver``
    (pytest, which selects and reports for itself) has no driver, setup or ``driver_sha256``: those come back as
    ``None``, ``None`` and ``b''``.

    Promises:
    - Bind the runner and configured inputs to the committed checkout and measured runtime.
    - Refuse a missing commit, changed committed input or mismatched runner digest.
    """
    commit = select.verify_revision(root, 'HEAD')
    if commit is None:
        raise ValueError('a native plugin requires a committed checkout')
    tracked = select._list_revision(root, commit)
    _, bridge_bytes = committed_file(root, tracked, tool_file(config, bridge))
    _, native_bytes = committed_file(root, tracked, tool_file(config, NATIVE_PATH))
    found = [(bridge_bytes, 'bridge_sha256'), (native_bytes, 'native_sha256')]
    verified = {tool_file(config, bridge), tool_file(config, NATIVE_PATH)}
    for name in runtime.get('project_inputs', ()):
        committed_file(root, tracked, name)
        verified.add(name)
    driver_path = setup_path = None
    setup_bytes = b''
    if driver is not None:
        setup = config['plugins'][plugin]['setup']
        driver_path, driver_bytes = committed_file(root, tracked, tool_file(config, driver))
        setup_path, setup_bytes = committed_file(root, tracked, setup)
        found.append((driver_bytes, 'driver_sha256'))
        verified |= {tool_file(config, driver), setup}
    for data, key in found:
        if hashlib.sha256(data).hexdigest() != runtime[key]:
            raise ValueError('the native runner differs from its measured identity')
    return commit, tracked, driver_path, setup_path, setup_bytes, verified


def _check_batch(paths):
    if not paths or len(paths) > FILE_LIMIT or len(set(paths)) != len(paths):
        raise ValueError('a native plugin requires a bounded batch of distinct files')


def check_scope(paths, config, plugin):
    """Check that every path is a distinct test file of the plugin's configured scope."""
    from ..core import plugins as test_graph_plugins  # noqa: PLC0415 (the core imports the runners lazily)
    _check_batch(paths)
    scope = config['plugins'][plugin]['tests'].rstrip('/') + '/'
    for name in paths:
        if (not isinstance(name, str)
                or test_graph_plugins.test_plugin(name, config.get('testsPrefix', scope), config['plugins']) != plugin):
            raise ValueError('a native test lies outside its configured scope')


def check_after(root, commit, tracked, verified, measure, runtime):
    """Check that the commit, the runtime and every verified input are as they were before the run.

    Promises:
    - Refuse a changed HEAD, runtime identity or verified committed input.
    """
    if select.verify_revision(root, 'HEAD') != commit or measure() != runtime:
        raise ValueError('the native acquisition or runtime changed during execution')
    for name in sorted(verified):
        committed_file(root, tracked, name)


@dataclass
class Launch:
    """One launch's bound inputs: what ``begin`` read and what ``finish`` checks again."""

    language: str
    root: Path
    config: dict
    paths: tuple
    runtime: dict
    commit: str
    tracked: dict
    driver_path: Path
    setup_path: Path
    setup_bytes: bytes
    verified: set
    measure: object
    bound: dict = field(default_factory=dict)

    def files(self, names=None):
        """Return ``[(name, path)]`` for tracked test files (all requested ones by default) and verify each."""
        found = []
        for name in self.paths if names is None else names:
            found.append((name, committed_file(self.root, self.tracked, name)[0]))
            self.verified.add(name)
        return found

    def request(self, files):
        """Return the request ``validate_report`` binds for ``[(name, path)]``."""
        return {'commit': self.commit, 'root': str(self.root),
                'driver': str(self.driver_path), 'setup': str(self.setup_path),
                'files': [{'path': name, 'absolute': str(path)} for name, path in files]}


def begin(language, root, paths, config, identity, *, bridge, driver=None, check_host=True, precheck=None):
    """Start one test launch for the given checkout, paths and runner configuration.

    Promises:
    - Refuse an unsupported host when its check is enabled.
    - Run the optional checkout check before measuring runtime identity.
    - Check the plugin's file scope for a row with a driver. For a row without a
      driver, require a bounded batch of distinct paths and omit driver and setup bindings.
    - Return a ``Launch`` with the committed inputs and runtime identity for later verification.
    """
    if check_host:
        refuse_host()
    root, paths = Path(root).resolve(), tuple(paths)
    if precheck is not None:
        precheck(root)
    runtime = identity(root, config=config)
    if driver is None:
        _check_batch(paths)
    else:
        check_scope(paths, config, language)
    commit, tracked, driver_path, setup_path, setup_bytes, verified = acquisition(
        root, config, language, runtime, bridge=bridge, driver=driver)
    launch = Launch(language, root, config, paths, runtime, commit, tracked, driver_path, setup_path, setup_bytes,
                    verified, lambda: identity(root, config=config))
    if driver is not None:
        launch.bound = {'driver': {'path': tool_file(config, driver), 'sha256': runtime['driver_sha256']},
                        'setup': {'path': config['plugins'][language]['setup'],
                                  'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    return launch


def finish(launch, report, request, expected, *, refusals=None):
    """Validate a report, check the launch's inputs again, and return ``(status, verified evidence)``."""
    evidence = validate_report(report, request, expected, launch.bound, launch.runtime, backend=launch.language,
                               refusals=refusals)
    check_after(launch.root, launch.commit, launch.tracked, launch.verified, launch.measure, launch.runtime)
    return failed(evidence), evidence


def failed(evidence):
    """Return the exit status of verified native evidence.

    Promises:
    - Return 1 if any case failed or any requested file has no cases, and 0 otherwise.
    """
    return int(any(not file['collected'] or any(result['failed'] for result in file['outcomes'].values())
                   for file in evidence['files'].values()))


def case_outcomes(outcomes):
    """Map verified native case flags to the outcome names the graph records.

    Promises:
    - Map a failure to ``failed``, an incomplete-only case to ``skipped`` and a pass to ``passed``.
    """
    mapped = {}
    for name, result in outcomes.items():
        if result['failed']:
            mapped[name] = 'failed'
        elif result['incomplete']:
            mapped[name] = 'skipped'
        else:
            mapped[name] = 'passed' if result['passed'] else 'failed'
    return mapped


def fold(raw):
    """Fold verified cases per file and keep any observation attached to that file.

    Promises:
    - Apply the graph's file classification with incomplete-only native cases counted as skips.
    """
    from ..core.store import classify_file  # noqa: PLC0415
    rows = {}
    for path, file in raw['files'].items():
        row = classify_file(file['collected'], case_outcomes(file['outcomes']))
        row['seconds'] = sum(outcome['duration'] for outcome in file['outcomes'].values())
        if 'observation' in file:
            row['observation'] = file['observation']
        rows[path] = row
    return rows, ''


# ---------------------------------------------------------------------------
# The runner interface
# ---------------------------------------------------------------------------


def interface(identity, run, **names):
    """Return the runner module's names (``languages/__init__.py`` describes them) for a native runner.

    ``identity(root, *, config)`` and ``run(root, paths, *, config, **options)`` are the
    runner's own. ``fold`` defaults to the shared one here; ``names`` replaces or adds any of them (the progress
    classes of a runner that reports live).

    Promises:
    - Return the supplied identity and run functions with shared native runner defaults.
    """

    def fold_of(root, paths, status, raw, *, config, **options):
        return fold(raw)

    return {'native': True, 'live_progress': False, 'identity': identity, 'run': run, 'fold': fold_of, **names}
