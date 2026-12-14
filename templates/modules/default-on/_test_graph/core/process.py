# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The bounded child process the test graph starts programs through.

``run_child`` runs one program with a time limit, an output cap and a kill of everything it started; ``child_env``
builds the scrubbed environment a child gets; ``file_sha256`` hashes a program. The core's launcher and every language
runner use these, so they live here and not in a language's folder.
"""

from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from . import paths

REPORT_LIMIT = 64 * 1024 * 1024
HOST_ENV = frozenset({'HOME', 'USERPROFILE', 'USER', 'LOGNAME', 'SystemRoot', 'WINDIR',
                      'TMPDIR', 'TMP', 'TEMP', 'LANG', 'LC_ALL', 'LC_CTYPE',
                      'LM_LICENSE_FILE', 'MLM_LICENSE_FILE'})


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
    with paths.session_kernel().open_regular(path, root=path.parent) as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def child_env(extra=None, *, root=None, drop=()):
    """Build the environment for a native child process.

    Promises:
    - Keep inherited names on the current ``HOST_ENV`` list. Compare names without regard to case on Windows and
      match their exact spelling on other hosts. Preserve the spelling and value of every kept entry.
    - Use ``os.defpath`` for ``PATH``, then apply any explicit entries from ``extra``.
    - With ``root``, add each ``CAIRN_SETTING_<NAME>`` of the project's settled declared settings. A value the caller's own
      environment already holds for that name wins over the record, and a name in ``drop`` (compared without regard to
      case) is not passed. Raise ``ValueError`` with the list's one-line refusal when the declared list is malformed.
    """
    if os.name == 'nt':
        allowed = {name.upper() for name in HOST_ENV}
        env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    else:
        env = {key: value for key, value in os.environ.items() if key in HOST_ENV}
    env['PATH'] = os.defpath
    if root is not None:
        kernel = paths.session_kernel()
        try:
            names = kernel.declared_settings(root)
            recorded = kernel.project_setting_variables(root)
        except kernel.LifecycleError as error:
            raise ValueError(str(error)) from None
        dropped = {name.upper() for name in drop}
        for name in names:
            key = f'CAIRN_SETTING_{name}'
            value = os.environ.get(key, recorded.get(key))
            if value is not None and key.upper() not in dropped:
                env[key] = value
    env.update(extra or {})
    return env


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
