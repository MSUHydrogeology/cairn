# SPDX-License-Identifier: MIT
"""Shared process results and supervision of commands that write to files."""
from __future__ import annotations

from contextlib import nullcontext
import os
import subprocess
import sys
import time
from typing import NamedTuple

from . import inspection

CLEANUP_SECONDS = 2.0


class ProcessError(RuntimeError):
    """Promises:
    - Carry the refusal reason for a launch or supervision failure.
    """


class ProcessResult(NamedTuple):
    """Promises:
    - Separate a completed exit (including nonzero) from a failed run.
    - Report file cleanup separately so it cannot erase timeout or overflow.
    """
    state: str
    returncode: int | None
    stdout: bytes
    reason: str | None = None
    stderr: bytes = b""
    cleanup_ok: bool = True


def _stop_group(child, job, observe, observed, grace):
    from . import posix

    deadline = time.monotonic() + grace
    if job is not None:
        clean = job.stop(deadline)
    else:
        # On Darwin a signal to an exited leader alone can fail with EPERM.
        # Observe again after TERM before asking the shared signal helper to
        # distinguish that case from denial while a descendant remains.
        posix.term_posix_group(child.pid, leader_exited=observed)
        if not observed or sys.platform == "darwin" and not inspection.darwin_group_contains_only_leader(child.pid):
            time.sleep(min(grace / 4, 0.1))
        if not observed:
            try:
                observed = inspection.validate_posix_wait_observation(observe(child.pid), child.pid)
            except (OSError, inspection.InspectionError):
                observed = False
        posix.kill_posix_group(child.pid, leader_exited=observed)
        # The final absence check is decisive even when a signal raced exit.
        clean = True
    try:
        child.wait(timeout=max(0, deadline - time.monotonic()))
    except (OSError, subprocess.TimeoutExpired):
        return False
    # No terminating signal after wait: the group number can now be reused.
    return clean and (job is not None or inspection.group_empty(child.pid, deadline))


def _combined_size(stdout, stderr):
    return sum(os.fstat(f.fileno()).st_size for f in (stdout, stderr)
               if hasattr(f, "fileno"))


def _wait_bounded(child, observe, deadline, overflow, progress, poll_s):
    while True:
        if observe is None:
            exited = child.poll() is not None
        else:
            exited = inspection.validate_posix_wait_observation(observe(child.pid), child.pid)
        if overflow():
            return "overflow", exited
        if exited:
            return None, True
        if time.monotonic() >= deadline:
            return "timeout", False
        if progress is not None:
            progress()
        time.sleep(poll_s)


def run_files(argv, env, cwd, timeout, *, stdout, stderr, stdin=subprocess.DEVNULL,
              cap=None, poll_s=0.02, grace=CLEANUP_SECONDS, progress=None, pass_fds=()):
    """Promises:
    - Run argv with file output, enforcing the deadline and combined byte cap.
    - Report cleanup separately from a timeout or overflow.
    """
    from .jobs import WindowsJob

    deadline = float("inf") if timeout is None else time.monotonic() + timeout
    observe = inspection.select_posix_wait_observer() if os.name == "posix" else None

    def overflow():
        return cap is not None and _combined_size(stdout, stderr) > cap

    with WindowsJob() if os.name == "nt" else nullcontext() as job:
        options = dict(env=env, cwd=cwd, stdin=stdin, stdout=stdout, stderr=stderr)
        if job is None:
            child = subprocess.Popen(argv, start_new_session=True, pass_fds=pass_fds, **options)
        else:
            child = job.launch(argv, **options)
        exited = False
        try:
            reason, exited = _wait_bounded(child, observe, deadline, overflow, progress, poll_s)
        except (inspection.InspectionError, OSError):
            reason = "process-or-cleanup-incomplete"
        finally:
            clean = _stop_group(child, job, observe, exited, grace)
        if reason is None and overflow():
            reason = "overflow"
        if not clean and reason is None:
            reason = "process-or-cleanup-incomplete"
        return ProcessResult("failed" if reason else "completed", child.returncode, b"",
                             reason, cleanup_ok=clean)


