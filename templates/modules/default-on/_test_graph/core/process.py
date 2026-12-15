# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The bounded child process the test graph starts programs through.

``run_child`` runs one program with a time limit, an output cap and a kill of everything it started; ``child_env``
builds the scrubbed environment a child gets; ``file_sha256`` hashes a program. The core's launcher and every language
runner use these, so they live here and not in a language's folder.
"""

from contextlib import ExitStack
from dataclasses import dataclass
import hashlib
import os
import shutil
import subprocess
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

    Raises ``OSError`` or the service's ``FileError`` for a link, a file that is not regular, a change while read.

    Promises:
    - Return the SHA-256 of a regular file read in blocks, with no size limit.
    - Raise ``OSError`` or the service's ``FileError`` for a link, a file that
      is not regular, or a change during the read.
    """
    path = Path(path)
    digest = hashlib.sha256()
    with paths.file_service().open_regular(path, root=path.parent) as handle:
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


@dataclass
class _WindowsScratch:
    folder: Path
    removable: bool = True

    def cleanup(self):
        if self.removable:
            shutil.rmtree(self.folder)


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
            writer = files.enter_context((folder / 'output').open('wb'))
            output = files.enter_context((folder / 'output').open('rb', buffering=0))
            feed = files.enter_context((folder / 'input').open('w+b'))
        else:
            feed = files.enter_context(tempfile.TemporaryFile())
            output = writer = files.enter_context(tempfile.TemporaryFile())
        feed.write(stdin)
        feed.seek(0)
        pass_fds = ()
        if report:
            sink = files.enter_context(tempfile.TemporaryFile())
            env = dict(env, CAIRN_REPORT_FD=str(sink.fileno()))
            pass_fds = (sink.fileno(),)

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

        def progress():
            nonlocal watched
            show()
            if watch is not None and time.monotonic() - watched >= 2.0:
                watch()
                watched = time.monotonic()
            if sink is not None and os.fstat(sink.fileno()).st_size > REPORT_LIMIT:
                raise ValueError('a native report is over its limit')

        service = paths.session_kernel().bounded_service("process")
        if windows:
            scratch.removable = False
        try:
            result = service.run(
                argv, env, cwd, max(0, deadline - time.monotonic()), stdin=feed,
                stdout=writer, stderr=subprocess.STDOUT, cap=limits['output'],
                progress=progress, pass_fds=pass_fds, grace=5.0)
        except (OSError, service.ProcessError) as exc:
            if windows and str(exc) == "process-or-cleanup-incomplete":
                raise ValueError(f'Windows native cleanup could not be confirmed; files kept at {folder}') from exc
            if windows:
                scratch.removable = True
            raise ValueError('a native program could not start') from exc
        if windows:
            if not result.cleanup_ok:
                raise ValueError(f'Windows native cleanup could not be confirmed; files kept at {folder}')
            scratch.removable = True
        if result.reason == "timeout":
            raise ValueError('a native program ran past its time limit')
        if result.reason == "overflow":
            raise ValueError('a native program wrote more output than its limit')
        if result.state != "completed":
            raise ValueError('native program supervision or cleanup failed')
        code = result.returncode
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
