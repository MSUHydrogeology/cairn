# SPDX-License-Identifier: MIT
"""Own a program through launch, bounded capture and shutdown."""
from __future__ import annotations

import os
import subprocess

PACKAGE_FILES = ("__init__.py", "supervision.py", "jobs.py", "posix.py", "windows.py")
inspection = __cairn_inspection__

from .supervision import CLEANUP_SECONDS, ProcessError, ProcessResult, run_files
from .jobs import WindowsJob
from . import posix, windows


def run(argv, env, cwd, timeout, stdout_limit=None, stderr_limit=None, input_data=None,
        *, nested=False, **options):
    """Promises:
    - Execute argv without a shell. Use separate pipe limits or a combined
      file limit and report timeout, overflow and incomplete cleanup.
    - Stop the owned group before collecting the leader. A nested parser stays
      in its existing group and its deadline stops only the parser.
    """
    try:
        if nested:
            # Outer supervisor owns this group. Parser workers have no children.
            return subprocess.run(argv, cwd=cwd, env=env, timeout=timeout,
                                  input=input_data, capture_output=True, check=False)
        if "stdout" in options:
            return run_files(argv, env, cwd, timeout, **options)
        backend = windows if os.name == "nt" else posix
        return backend.capture(argv, env, cwd, timeout, stdout_limit, stderr_limit,
                               input_data, **options)
    except inspection.InspectionError as error:
        raise ProcessError(str(error)) from None


def run_text(argv, *, cwd, timeout, env=None, encoding="utf-8", errors="strict"):
    """Promises:
    - Return a completed status and decoded streams for a shell-free command
      with no input. Raise TimeoutExpired for a deadline or ProcessError on failure.
    """
    result = run(argv, env, cwd, timeout)
    if result.reason == "timeout":
        raise subprocess.TimeoutExpired(argv, timeout)
    if result.state != "completed":
        raise ProcessError(result.reason)

    def decode(data):
        return data.decode(encoding, errors).replace("\r\n", "\n").replace("\r", "\n")

    return subprocess.CompletedProcess(argv, result.returncode, decode(result.stdout),
                                       decode(result.stderr))
