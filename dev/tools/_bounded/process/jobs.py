# SPDX-License-Identifier: MIT
"""Own a Windows job before releasing any untrusted child."""
from __future__ import annotations

import subprocess
import time

from .supervision import CLEANUP_SECONDS, ProcessError


class WindowsJob:
    """Promises:
    - Set up a kill-on-close job or refuse before launch.
    - Contain directly launched descendants. Outside brokers are beyond the job.
    """

    def __init__(self):
        """Promises:
        - Create a kill-on-close job or refuse if Windows cannot supply it.
        """
        import ctypes as C
        from ctypes import wintypes as W
        if C.sizeof(C.c_void_p) != 8:
            raise ProcessError("windows-job-abi-unavailable")

        class _Basic(C.Structure):
            _fields_ = [("process_time", C.c_int64), ("job_time", C.c_int64),
                        ("flags", W.DWORD), ("minimum", C.c_size_t),
                        ("maximum", C.c_size_t), ("processes", W.DWORD),
                        ("affinity", C.c_size_t), ("priority", W.DWORD),
                        ("scheduling", W.DWORD)]

        class _Counters(C.Structure):
            _fields_ = [(name, C.c_uint64) for name in
                        ("read_ops", "write_ops", "other_ops", "read_bytes",
                         "write_bytes", "other_bytes")]

        class _Extended(C.Structure):
            _fields_ = [("basic", _Basic), ("io", _Counters),
                        ("process_memory", C.c_size_t),
                        ("job_memory", C.c_size_t),
                        ("peak_process_memory", C.c_size_t),
                        ("peak_job_memory", C.c_size_t)]

        class _Accounting(C.Structure):
            _fields_ = [("times", C.c_int64 * 4), ("page_faults", W.DWORD),
                        ("total_processes", W.DWORD),
                        ("active_processes", W.DWORD),
                        ("terminated_processes", W.DWORD)]

        if (C.sizeof(_Basic) != 64 or C.sizeof(_Extended) != 144
                or C.sizeof(_Accounting) != 48):
            raise ProcessError("windows-job-abi-unavailable")
        try:
            kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
            ntdll = C.WinDLL("ntdll.dll", winmode=0x800)
            kernel.CreateJobObjectW.argtypes = [C.c_void_p, W.LPCWSTR]
            kernel.CreateJobObjectW.restype = C.c_void_p
            kernel.SetInformationJobObject.argtypes = [
                C.c_void_p, C.c_int, C.c_void_p, W.DWORD]
            kernel.SetInformationJobObject.restype = W.BOOL
            kernel.QueryInformationJobObject.argtypes = [
                C.c_void_p, C.c_int, C.c_void_p, W.DWORD, C.c_void_p]
            kernel.QueryInformationJobObject.restype = W.BOOL
            kernel.AssignProcessToJobObject.argtypes = [C.c_void_p, C.c_void_p]
            kernel.AssignProcessToJobObject.restype = W.BOOL
            kernel.TerminateJobObject.argtypes = [C.c_void_p, W.UINT]
            kernel.TerminateJobObject.restype = W.BOOL
            kernel.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
            kernel.OpenProcess.restype = C.c_void_p
            kernel.CloseHandle.argtypes = [C.c_void_p]
            kernel.CloseHandle.restype = W.BOOL
            ntdll.NtResumeProcess.argtypes = [C.c_void_p]
            ntdll.NtResumeProcess.restype = C.c_long
        except (AttributeError, OSError):
            raise ProcessError("windows-job-api-unavailable") from None
        job = kernel.CreateJobObjectW(None, None)
        if not job:
            raise ProcessError("windows-job-create-failed")
        limits = _Extended()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        # 9 = JobObjectExtendedLimitInformation
        if not kernel.SetInformationJobObject(
                job, 9, C.byref(limits), C.sizeof(limits)):
            kernel.CloseHandle(job)
            raise ProcessError("windows-job-limit-failed")
        self._c, self._k, self._nt = C, kernel, ntdll
        self._accounting, self._job = _Accounting, job

    def __enter__(self):
        """Promises:
        - Return the configured job for this block.
        """
        return self

    def __exit__(self, *exc):
        """Promises:
        - Close the job on every exit without suppressing a block exception.
        """
        self.close()

    def launch(self, argv, **kwargs):
        """Promises:
        - Start a suspended process, enroll it before resume and stop it if setup fails.
        """
        kwargs["creationflags"] = kwargs.get("creationflags", 0) | 4  # CREATE_SUSPENDED
        child = subprocess.Popen(argv, **kwargs)
        try:
            self.enroll(child.pid, resume=True)
        except BaseException:
            try:
                child.kill()
                child.wait(timeout=CLEANUP_SECONDS)
            except (OSError, subprocess.TimeoutExpired):
                raise ProcessError("process-or-cleanup-incomplete") from None
            raise
        return child

    def enroll(self, pid, *, resume=False):
        """Promises:
        - Assign a worker to this job, resuming a suspended child only after assignment.
        """
        access = 0x0001 | 0x0100  # PROCESS_TERMINATE | PROCESS_SET_QUOTA
        if resume:
            access |= 0x0800  # PROCESS_SUSPEND_RESUME
        handle = self._k.OpenProcess(access, False, pid)
        try:
            if (not handle or not self._k.AssignProcessToJobObject(self._job, handle)
                    or (resume and self._nt.NtResumeProcess(handle) < 0)):
                raise ProcessError("windows-job-install-failed")
        finally:
            if handle:
                self._k.CloseHandle(handle)

    def _active(self) -> int | None:
        info = self._accounting()
        # 1 = JobObjectBasicAccountingInformation
        if not self._k.QueryInformationJobObject(
                self._job, 1, self._c.byref(info), self._c.sizeof(info), None):
            return None
        return info.active_processes

    def stop(self, deadline):
        """Promises:
        - Return True only after observing zero job members within the cleanup budget.
        """
        if self._active() == 0:
            return True
        if not self._k.TerminateJobObject(self._job, 1):
            return False
        while self._active() != 0:
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.02)
        return True

    def close(self):
        """Promises:
        - Close the job handle once, triggering termination of remaining members.
        """
        if self._job is not None:
            self._k.CloseHandle(self._job)
            self._job = None
