# SPDX-License-Identifier: MIT
"""Capture a command in a separate group while retaining its leader."""
from __future__ import annotations

import os
import selectors
import signal
import subprocess
import sys
import time

from .supervision import CLEANUP_SECONDS, ProcessError, ProcessResult
from . import inspection

_TERM_GRACE_SECONDS = 0.1


def kill_posix_group(group_id: int, *, leader_exited: bool) -> bool:
    """Promises:
    - Kill the isolated command group and return false when cleanup is uncertain.
    """
    try:
        os.killpg(group_id, signal.SIGKILL)
        return True
    except ProcessLookupError:
        return True
    except PermissionError:
        return (sys.platform == "darwin" and leader_exited
                and inspection.darwin_group_contains_only_leader(group_id))
    except OSError:
        return False


def term_posix_group(group_id: int, *, leader_exited: bool) -> bool:
    """Promises:
    - Request group termination and return false when cleanup is uncertain.
    """
    try:
        os.killpg(group_id, signal.SIGTERM)
        return True
    except ProcessLookupError:
        return True
    except PermissionError:
        return (sys.platform == "darwin" and leader_exited
                and inspection.darwin_group_contains_only_leader(group_id))
    except OSError:
        return False


def capture(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data=None,
            *, cancelled=None, observe_child=None, stderr_mode=subprocess.PIPE) -> ProcessResult:
    """Promises:
    - Capture the requested streams under the caller's time and byte limits.
    - Stop the owned group before reaping its leader and confirm absence
      afterwards. Fail on cancellation, incomplete input or cleanup, overflow
      or timeout.
    """
    reason = "process-or-cleanup-incomplete"
    if cancelled is not None and cancelled():
        return ProcessResult("failed", None, b"", "cancelled")
    if observe_child is None:
        observe_child = inspection.select_posix_wait_observer()
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=env,
                                   stdin=(subprocess.PIPE if input_data is not None
                                          else subprocess.DEVNULL),
                                   stdout=subprocess.PIPE, stderr=stderr_mode,
                                   shell=False, start_new_session=True, close_fds=True)
    except OSError:
        raise ProcessError("start-failed") from None
    assert process.stdout is not None
    selector = selectors.DefaultSelector()
    streams = {process.stdout: bytearray()}
    if process.stderr is not None:
        streams[process.stderr] = bytearray()
    limits = {process.stdout: stdout_limit, process.stderr: stderr_limit}
    input_stream = None
    input_offset = 0
    deadline = time.monotonic() + timeout if timeout is not None else float("inf")
    cleanup_deadline: float | None = None
    kill_at: float | None = None
    kill_sent = False
    leader_seen = False
    failed = False
    code: int | None = None
    group_id = process.pid
    leader_reaped = False

    def begin_cleanup(now: float, *, leader_exited: bool) -> None:
        nonlocal cleanup_deadline, kill_at, failed, deadline
        if cleanup_deadline is not None:
            return
        cleanup_deadline = now + CLEANUP_SECONDS
        kill_at = min(cleanup_deadline, now + _TERM_GRACE_SECONDS)
        if not term_posix_group(group_id, leader_exited=leader_exited):
            failed = True
        deadline = float("inf")

    def close_input() -> None:
        nonlocal input_stream
        if input_stream is None:
            return
        try:
            selector.unregister(input_stream)
        except KeyError:
            pass
        input_stream.close()
        input_stream = None

    try:
        for stream in streams:
            os.set_blocking(stream.fileno(), False)
            selector.register(stream, selectors.EVENT_READ)
        input_stream = process.stdin
        if input_stream is not None:
            os.set_blocking(input_stream.fileno(), False)
            if input_data:
                selector.register(input_stream, selectors.EVENT_WRITE)
            else:
                input_stream.close()
                input_stream = None
        while (selector.get_map() or not leader_seen
               or (cleanup_deadline is not None and not kill_sent)):
            now = time.monotonic()
            if cancelled is not None and cancelled() and cleanup_deadline is None:
                reason = "cancelled"
                failed = True
                begin_cleanup(now, leader_exited=leader_seen)
                close_input()
            if not leader_seen:
                try:
                    observed = observe_child(process.pid)
                    exited = inspection.validate_posix_wait_observation(observed,
                                                              process.pid)
                except (ChildProcessError, OSError, inspection.InspectionError):
                    failed = True
                    exited = False
                    begin_cleanup(now, leader_exited=False)
                if exited:
                    leader_seen = True
                    begin_cleanup(now, leader_exited=True)
                    if input_stream is not None:
                        if input_data is not None and input_offset != len(input_data):
                            failed = True
                        close_input()
            if not leader_seen and now >= deadline:
                reason = "timeout"
                failed = True
                begin_cleanup(now, leader_exited=False)
                close_input()
            if cleanup_deadline is not None and not kill_sent and now >= kill_at:
                if not kill_posix_group(group_id, leader_exited=leader_seen):
                    failed = True
                kill_sent = True
            if cleanup_deadline is not None and now >= cleanup_deadline:
                failed = True
                if not kill_posix_group(group_id, leader_exited=leader_seen):
                    failed = True
                kill_sent = True
                break
            wake_at = deadline
            if cleanup_deadline is not None:
                wake_at = min(cleanup_deadline,
                              kill_at if not kill_sent else cleanup_deadline)
            events = selector.select(max(0.0, min(0.05, wake_at - now)))
            for key, _mask in events:
                if selector.get_map().get(key.fd) != key:
                    continue
                stream = key.fileobj
                if stream is input_stream:
                    assert input_data is not None
                    try:
                        written = os.write(stream.fileno(),
                                           input_data[input_offset:input_offset + 65536])
                    except BlockingIOError:
                        continue
                    except OSError:
                        failed = True
                        selector.unregister(stream)
                        stream.close()
                        input_stream = None
                        continue
                    if written <= 0:
                        failed = True
                        selector.unregister(stream)
                        stream.close()
                        input_stream = None
                        continue
                    input_offset += written
                    if input_offset == len(input_data):
                        selector.unregister(stream)
                        stream.close()
                        input_stream = None
                    continue
                try:
                    chunk = os.read(stream.fileno(), 65536)
                except BlockingIOError:
                    continue
                except OSError:
                    failed = True
                    selector.unregister(stream)
                    continue
                if not chunk:
                    selector.unregister(stream)
                    continue
                buffer = streams[stream]
                limit = limits[stream]
                if limit is not None and len(buffer) + len(chunk) > limit:
                    reason = "overflow"
                    failed = True
                    begin_cleanup(time.monotonic(), leader_exited=leader_seen)
                    close_input()
                    # Keep no over-limit bytes.
                    continue
                buffer.extend(chunk)
        if input_data is not None and input_offset != len(input_data):
            failed = True
        if input_stream is not None:
            try:
                selector.unregister(input_stream)
            except KeyError:
                pass
            input_stream.close()
            input_stream = None
        if cleanup_deadline is None:
            begin_cleanup(time.monotonic(), leader_exited=leader_seen)
        # A quiet descendant need not retain a pipe. Always finish group
        # cleanup before allowing wait() to reap the leader.
        if not kill_posix_group(group_id, leader_exited=leader_seen):
            failed = True
        kill_sent = True
        remaining_cleanup = max(0.0, cleanup_deadline - time.monotonic())
        try:
            code = process.wait(timeout=remaining_cleanup)
            leader_reaped = True
        except subprocess.TimeoutExpired:
            failed = True
            kill_posix_group(group_id, leader_exited=leader_seen)
            code = None
    finally:
        if input_stream is not None:
            try:
                selector.unregister(input_stream)
            except KeyError:
                pass
            try:
                input_stream.close()
            except OSError:
                pass
        if not leader_reaped:
            # Cancellation and unexpected capture failures still terminate and
            # reap only this owned process group before the original exception
            # propagates. WNOWAIT preserves the leader for the Darwin query.
            if not leader_seen:
                try:
                    observed = observe_child(process.pid)
                    exited = inspection.validate_posix_wait_observation(observed,
                                                              process.pid)
                except (ChildProcessError, OSError, inspection.InspectionError):
                    exited = False
                if exited:
                    leader_seen = True
            if cleanup_deadline is None:
                begin_cleanup(time.monotonic(), leader_exited=leader_seen)
            close_input()
            while (not kill_sent and kill_at is not None
                   and time.monotonic() < kill_at
                   and time.monotonic() < cleanup_deadline):
                if not leader_seen:
                    try:
                        observed = observe_child(process.pid)
                        exited = inspection.validate_posix_wait_observation(observed,
                                                                  process.pid)
                    except (ChildProcessError, OSError, inspection.InspectionError):
                        exited = False
                    if exited:
                        leader_seen = True
                time.sleep(min(0.01, max(0.0, kill_at - time.monotonic())))
            if not kill_posix_group(group_id, leader_exited=leader_seen):
                failed = True
            kill_sent = True
            try:
                process.wait(timeout=max(0.0, cleanup_deadline - time.monotonic()))
                leader_reaped = True
            except (subprocess.TimeoutExpired, ChildProcessError, OSError):
                pass
        selector.close()
        process.stdout.close()
        if process.stderr is not None:
            process.stderr.close()
        # A closed pipe and successful signal do not prove every member exited.
        # After collection use signal zero only, within the original budget.
        cleanup_ok = leader_reaped and inspection.group_empty(group_id, cleanup_deadline)
    if failed or code is None or not cleanup_ok:
        return ProcessResult("failed", code, b"", reason, cleanup_ok=cleanup_ok)
    return ProcessResult("completed", code, bytes(streams[process.stdout]),
                         stderr=bytes(streams.get(process.stderr, b"")))
