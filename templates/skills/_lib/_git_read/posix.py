# SPDX-License-Identifier: MIT
"""POSIX process capture for the Git reader: run Git in its own process group
and observe, bound and clean up the child.
"""
from __future__ import annotations

import ctypes
import os
import selectors
import signal
import subprocess
import sys
import time

from . import (
    CLEANUP_SECONDS, GitReadError, ReadResult, _TERM_GRACE_SECONDS,
    _cancellation_requested,
)


class _DarwinSigval(ctypes.Union):
    _fields_ = [("integer", ctypes.c_int), ("pointer", ctypes.c_void_p)]


class _DarwinSiginfo(ctypes.Structure):
    _fields_ = [("si_signo", ctypes.c_int), ("si_errno", ctypes.c_int),
                ("si_code", ctypes.c_int), ("si_pid", ctypes.c_int),
                ("si_uid", ctypes.c_uint), ("si_status", ctypes.c_int),
                ("si_addr", ctypes.c_void_p), ("si_value", _DarwinSigval),
                ("si_band", ctypes.c_long),
                ("_reserved", ctypes.c_ulong * 7)]


class _PosixWaitObservation:
    __slots__ = ("si_signo", "si_errno", "si_code", "si_pid")

    def __init__(self, signo: int, error: int, code: int, pid: int):
        self.si_signo = signo
        self.si_errno = error
        self.si_code = code
        self.si_pid = pid


def _select_posix_wait_observer():
    """Bind non-reaping child observation before any child is launched."""
    names = ("waitid", "P_PID", "WEXITED", "WNOHANG", "WNOWAIT")
    if all(hasattr(os, name) for name in names):
        def observe(pid: int) -> _PosixWaitObservation:
            result = os.waitid(os.P_PID, pid,
                               os.WEXITED | os.WNOHANG | os.WNOWAIT)
            if result is None:
                return _PosixWaitObservation(0, 0, 0, 0)
            try:
                return _PosixWaitObservation(result.si_signo,
                                             getattr(result, "si_errno", 0),
                                             result.si_code, result.si_pid)
            except (AttributeError, TypeError):
                raise GitReadError("process-observation-invalid") from None
        return observe
    if sys.platform != "darwin":
        raise GitReadError("safe-process-supervision-unavailable")
    if (ctypes.sizeof(ctypes.c_int) != 4
            or ctypes.sizeof(ctypes.c_uint) != 4
            or ctypes.sizeof(ctypes.c_void_p) != 8
            or ctypes.sizeof(ctypes.c_long) != 8
            or ctypes.sizeof(_DarwinSiginfo) != 104
            or _DarwinSiginfo.si_pid.offset != 12):
        raise GitReadError("safe-process-supervision-unavailable")
    try:
        library = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
        native_waitid = library.waitid
        native_waitid.argtypes = [ctypes.c_int, ctypes.c_uint,
                                  ctypes.POINTER(_DarwinSiginfo), ctypes.c_int]
        native_waitid.restype = ctypes.c_int
    except Exception:
        raise GitReadError("safe-process-supervision-unavailable") from None

    def observe(pid: int) -> _PosixWaitObservation:
        if pid <= 0:
            raise GitReadError("process-observation-invalid")
        info = _DarwinSiginfo()
        ctypes.set_errno(0)
        try:
            result = native_waitid(1, pid, ctypes.byref(info), 0x25)
            error = ctypes.get_errno()
        except Exception:
            raise GitReadError("process-observation-failed") from None
        if result != 0 or error != 0:
            raise GitReadError("process-observation-failed")
        return _PosixWaitObservation(info.si_signo, info.si_errno,
                                     info.si_code, info.si_pid)
    return observe


def _validate_posix_wait_observation(observed: _PosixWaitObservation,
                                     pid: int) -> bool:
    if observed.si_pid == 0:
        if observed.si_signo or observed.si_errno or observed.si_code:
            raise GitReadError("process-observation-invalid")
        return False
    if (observed.si_pid != pid or observed.si_signo != signal.SIGCHLD
            or observed.si_errno != 0 or observed.si_code not in (1, 2, 3)):
        raise GitReadError("process-observation-invalid")
    return True


def _kill_posix_group(group_id: int, *, leader_exited: bool) -> bool:
    """Kill the isolated command group; return false when cleanup is uncertain."""
    try:
        os.killpg(group_id, signal.SIGKILL)
        return True
    except ProcessLookupError:
        return True
    except PermissionError:
        return (sys.platform == "darwin" and leader_exited
                and _darwin_group_contains_only_leader(group_id))
    except OSError:
        return False


def _term_posix_group(group_id: int, *, leader_exited: bool) -> bool:
    """Give owned children a bounded chance to close before final KILL."""
    try:
        os.killpg(group_id, signal.SIGTERM)
        return True
    except ProcessLookupError:
        return True
    except PermissionError:
        return (sys.platform == "darwin" and leader_exited
                and _darwin_group_contains_only_leader(group_id))
    except OSError:
        return False


def _darwin_group_contains_only_leader(group_id: int) -> bool:
    """Prove the retained Darwin group contains no PID besides its leader."""
    if sys.platform != "darwin" or ctypes.sizeof(ctypes.c_int) != 4:
        return False
    try:
        libproc = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
        proc_listpids = libproc.proc_listpids
        proc_listpids.argtypes = [ctypes.c_uint32, ctypes.c_uint32,
                                  ctypes.c_void_p, ctypes.c_int]
        proc_listpids.restype = ctypes.c_int
        members = (ctypes.c_int * 2)()
        ctypes.set_errno(0)
        byte_count = proc_listpids(2, group_id, members, ctypes.sizeof(members))
        error_number = ctypes.get_errno()
    except Exception:
        return False
    if error_number != 0 or byte_count not in (0, ctypes.sizeof(ctypes.c_int)):
        return False
    return all(members[index] == group_id
               for index in range(byte_count // ctypes.sizeof(ctypes.c_int)))


def _capture_posix_git(argv: list[str], env: dict[str, str], cwd: str,
                       timeout: float, stdout_limit: int, stderr_limit: int,
                       input_data: bytes | None = None,
                       observe_child=None) -> ReadResult:
    if _cancellation_requested():
        return ReadResult("failed", None, b"", "cancelled")
    if observe_child is None:
        observe_child = _select_posix_wait_observer()
    try:
        process = subprocess.Popen(argv, cwd=cwd, env=env,
                                   stdin=(subprocess.PIPE if input_data is not None
                                          else subprocess.DEVNULL),
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   shell=False, start_new_session=True, close_fds=True)
    except OSError:
        raise GitReadError("git-start-failed") from None
    assert process.stdout is not None and process.stderr is not None
    selector = selectors.DefaultSelector()
    streams = {process.stdout: bytearray(), process.stderr: bytearray()}
    limits = {process.stdout: stdout_limit, process.stderr: stderr_limit}
    for stream in streams:
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ)
    input_stream = process.stdin
    input_offset = 0
    if input_stream is not None:
        os.set_blocking(input_stream.fileno(), False)
        if input_data:
            selector.register(input_stream, selectors.EVENT_WRITE)
        else:
            input_stream.close()
            input_stream = None
    deadline = time.monotonic() + timeout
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
        if not _term_posix_group(group_id, leader_exited=leader_exited):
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
        while (selector.get_map() or not leader_seen
               or (cleanup_deadline is not None and not kill_sent)):
            now = time.monotonic()
            if _cancellation_requested() and cleanup_deadline is None:
                failed = True
                begin_cleanup(now, leader_exited=leader_seen)
                close_input()
            if not leader_seen:
                try:
                    observed = observe_child(process.pid)
                    exited = _validate_posix_wait_observation(observed,
                                                              process.pid)
                except (ChildProcessError, OSError, GitReadError):
                    failed = True
                    exited = False
                if exited:
                    leader_seen = True
                    begin_cleanup(now, leader_exited=True)
                    if input_stream is not None:
                        if input_data is not None and input_offset != len(input_data):
                            failed = True
                        close_input()
            if not leader_seen and now >= deadline:
                failed = True
                begin_cleanup(now, leader_exited=False)
                close_input()
            if cleanup_deadline is not None and not kill_sent and now >= kill_at:
                if not _kill_posix_group(group_id, leader_exited=leader_seen):
                    failed = True
                kill_sent = True
            if cleanup_deadline is not None and now >= cleanup_deadline:
                failed = True
                if not _kill_posix_group(group_id, leader_exited=leader_seen):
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
                if len(buffer) + len(chunk) > limit:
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
        if not _kill_posix_group(group_id, leader_exited=leader_seen):
            failed = True
        kill_sent = True
        remaining_cleanup = max(0.0, cleanup_deadline - time.monotonic())
        try:
            code = process.wait(timeout=remaining_cleanup)
            leader_reaped = True
        except subprocess.TimeoutExpired:
            failed = True
            _kill_posix_group(group_id, leader_exited=leader_seen)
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
                    exited = _validate_posix_wait_observation(observed,
                                                              process.pid)
                except (ChildProcessError, OSError, GitReadError):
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
                        exited = _validate_posix_wait_observation(observed,
                                                                  process.pid)
                    except (ChildProcessError, OSError, GitReadError):
                        exited = False
                    if exited:
                        leader_seen = True
                time.sleep(min(0.01, max(0.0, kill_at - time.monotonic())))
            if not _kill_posix_group(group_id, leader_exited=leader_seen):
                failed = True
            kill_sent = True
            try:
                process.wait(timeout=max(0.0, cleanup_deadline - time.monotonic()))
            except (subprocess.TimeoutExpired, ChildProcessError, OSError):
                pass
        selector.close()
        process.stdout.close()
        process.stderr.close()
    if failed or code is None:
        return ReadResult("failed", code, b"", "process-or-cleanup-incomplete")
    return ReadResult("completed", code, bytes(streams[process.stdout]))
