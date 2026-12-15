# SPDX-License-Identifier: MIT
"""Inspect individual processes and managed groups without signaling a shutdown."""
from __future__ import annotations

import ctypes
import os
import signal
import sys
import time


class InspectionError(RuntimeError):
    """Promises:
    - Identify unavailable or invalid non-reaping process observations.
    """


def _windows_pid_alive(pid: int) -> bool | None:
    # ERROR_INVALID_PARAMETER for a representable PID means no process.
    if not 0 < pid <= 0xFFFFFFFF:
        return None
    import ctypes as C
    from ctypes import wintypes as W

    try:
        kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        kernel.OpenProcess.restype = W.HANDLE
        kernel.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
        kernel.GetExitCodeProcess.restype = W.BOOL
        kernel.CloseHandle.argtypes = [W.HANDLE]
        kernel.CloseHandle.restype = W.BOOL
    except (AttributeError, OSError):
        return None
    # 0x1000 is PROCESS_QUERY_LIMITED_INFORMATION, the least access that reads
    # the exit code.
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return False if C.get_last_error() == 87 else None
    try:
        code = W.DWORD()
        if not kernel.GetExitCodeProcess(handle, C.pointer(code)):
            return None
        return code.value == 259
    finally:
        kernel.CloseHandle(handle)


def pid_alive(pid: int) -> bool | None:
    """Promises:
    - Return False only for a confirmed local exit and None for uncertainty.
    - Never send a signal to a Windows lock holder.
    """
    if not isinstance(pid, int) or pid <= 0:
        return None
    if os.name == "nt":
        return _windows_pid_alive(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError, ValueError):
        return None
    return True


def group_empty(group_id: int, deadline: float) -> bool:
    """Promises:
    - Confirm absence after collection, without sending a terminating signal.
    - Return False for unknown state or a group still present at the deadline.
    """
    while True:
        try:
            os.killpg(group_id, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            # Darwin can report EPERM while the last killed member exits.
            # Retry until our deadline. Only ESRCH confirms disappearance.
            pass
        except OSError:
            return False
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.01)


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


def select_posix_wait_observer():
    """Promises:
    - Bind non-reaping child observation before any child is launched."""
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
                raise InspectionError("process-observation-invalid") from None
        return observe
    if sys.platform != "darwin":
        raise InspectionError("safe-process-supervision-unavailable")
    if (ctypes.sizeof(ctypes.c_int) != 4
            or ctypes.sizeof(ctypes.c_uint) != 4
            or ctypes.sizeof(ctypes.c_void_p) != 8
            or ctypes.sizeof(ctypes.c_long) != 8
            or ctypes.sizeof(_DarwinSiginfo) != 104
            or _DarwinSiginfo.si_pid.offset != 12):
        raise InspectionError("safe-process-supervision-unavailable")
    try:
        library = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
        native_waitid = library.waitid
        native_waitid.argtypes = [ctypes.c_int, ctypes.c_uint,
                                  ctypes.POINTER(_DarwinSiginfo), ctypes.c_int]
        native_waitid.restype = ctypes.c_int
    except Exception:
        raise InspectionError("safe-process-supervision-unavailable") from None

    def observe(pid: int) -> _PosixWaitObservation:
        if pid <= 0:
            raise InspectionError("process-observation-invalid")
        info = _DarwinSiginfo()
        ctypes.set_errno(0)
        try:
            result = native_waitid(1, pid, ctypes.byref(info), 0x25)
            error = ctypes.get_errno()
        except Exception:
            raise InspectionError("process-observation-failed") from None
        if result != 0 or error != 0:
            raise InspectionError("process-observation-failed")
        return _PosixWaitObservation(info.si_signo, info.si_errno,
                                     info.si_code, info.si_pid)
    return observe


def validate_posix_wait_observation(observed: _PosixWaitObservation,
                                     pid: int) -> bool:
    """Promises:
    - Recognize exit only for the requested child and reject malformed observations.
    """
    if observed.si_pid == 0:
        if observed.si_signo or observed.si_errno or observed.si_code:
            raise InspectionError("process-observation-invalid")
        return False
    if (observed.si_pid != pid or observed.si_signo != signal.SIGCHLD
            or observed.si_errno != 0 or observed.si_code not in (1, 2, 3)):
        raise InspectionError("process-observation-invalid")
    return True


def darwin_group_contains_only_leader(group_id: int) -> bool:
    """Promises:
    - Prove the retained Darwin group contains no PID besides its leader."""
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
