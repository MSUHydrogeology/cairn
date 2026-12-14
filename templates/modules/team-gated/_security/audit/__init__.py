#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Check an approved language audit and report each result.

Promises:
- Verifies audit inputs before running content, language and source-integrity checks.
- Preserves the audit verdict order and explicit authority for external queries.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path
from typing import NamedTuple

from .. import content
from ..core import command_source_paths
from ..core.process import wait_bounded
from ..languages import AuditDegraded, plugin_for
from ..languages import _AGG_CLEAN, _AGG_DEGRADED, _AGG_FINDINGS, _AGG_INCOMPLETE

_REPO_ROOT = __cairn_startup_api__["repo_root"]()
_LOCKFILE = _REPO_ROOT / "dev/.cairn/cairn-lock.yml"
_CONTENT_SETTINGS = (
    "dev/.cairn/content_scan_roots.txt",
    "dev/.cairn/content_scan_residuals.txt",
    "dev/.cairn/content_scan_allowlist.txt",
)


def load_lockfile(path: Path = _LOCKFILE) -> dict:
    """Parse the install lockfile (JSON after its ``#`` comment header).

    Fail-closed: a missing / unparseable lockfile is a DEGRADED condition --
    the orchestrator cannot establish authoritative installed state without
    it.

    Promises:
    - Read the stored record from the install lockfile. Raise AuditDegraded
      when the record cannot be established.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AuditDegraded(
            f"install lockfile unavailable ({exc}); cannot establish "
            "authoritative installed state") from exc
    # Strip the leading comment lines, then JSON-parse the object.
    brace = text.find("{")
    if brace < 0:
        raise AuditDegraded("install lockfile has no JSON object")
    try:
        return json.loads(text[brace:])
    except json.JSONDecodeError as exc:
        raise AuditDegraded(f"install lockfile is unparseable: {exc}") from exc


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------
# SR-1 -- integrity preflight over the apparatus + policy inputs
# --------------------------------------------------------------------------

def required_apparatus_dsts(lock: dict) -> list[str]:
    """The complete apparatus file set the INSTALLED security modules require
    Derived from the lockfile module roster, not from whichever
    records happen to exist -- so a dropped record cannot shrink the checked
    set.

    Promises:
    - Return the required security-apparatus destinations for the installed
      module roster. Missing file records do not shrink that set.
    """
    return [*command_source_paths("audit"), *_CONTENT_SETTINGS]


def integrity_preflight(repo_root: Path, lock: dict) -> None:
    """Verify the COMPLETE apparatus + policy file set the installed security
    modules require, against the lockfile.

    Standalone stdlib reimplementation of the lockfile-integrity check scoped
    to the security apparatus (Cairn's ``verify_integrity`` is an engine tool,
    not shipped to adopters). For every file an installed security module ships,
    a lockfile record MUST exist and the on-disk file MUST be present, a regular
    file, and hash-match. A **missing record fails closed** (it is not skipped):
    otherwise a surviving clean record would let an unrecorded, tampered sibling
    (e.g. content_scan.py) load. Any failure -> DEGRADED; a self-audit
    must not run from an unverified apparatus.

    Promises:
    - Return only when every file an installed security module requires has one
      lockfile record and is a present, regular, unlinked file whose hash matches
      it.
    - Raise ``AuditDegraded``, before any audit runs, for no installed security
      module, a missing or duplicate record, a missing, linked or non-regular file,
      or a hash mismatch; a missing record is never skipped.
    """
    required = required_apparatus_dsts(lock)
    if not required:
        raise AuditDegraded(
            "no security modules are recorded as installed; cannot run a "
            "verified self-audit (is this an installed Cairn tree with "
            "content-security / python-security?)")
    by_dst = {}
    for record in lock.get("files", []):
        if not isinstance(record, dict):
            raise AuditDegraded("invalid installed apparatus record")
        dst = record.get("dst")
        if not isinstance(dst, str):
            raise AuditDegraded("invalid installed apparatus destination")
        if dst in required and dst in by_dst:
            raise AuditDegraded(f"duplicate lockfile records for required helper {dst!r}")
        by_dst[dst] = record
    for dst in required:
        rec = by_dst.get(dst)
        if rec is None:
            raise AuditDegraded(
                f"required apparatus file {dst!r} for an installed module has "
                "no lockfile record (incomplete / tampered apparatus); "
                "refusing to self-audit")
        abs_p = repo_root / dst
        if abs_p.is_symlink() or not abs_p.is_file():
            raise AuditDegraded(
                f"required apparatus file {dst!r} is recorded but missing / "
                "not a regular file on disk (tamper)")
        want = str(rec.get("hash", ""))
        got = "sha256:" + _sha256_hex(abs_p.read_bytes())
        if want != got:
            raise AuditDegraded(
                f"apparatus file {dst!r} does not match its lockfile hash "
                "(tamper / drift); refusing to self-audit from an unverified "
                "apparatus")


# --------------------------------------------------------------------------
# single contained python_package validation
# --------------------------------------------------------------------------


#: The CLOSED allowlist of environment variables a security tool inherits.
#: A denylist strips the names someone thought of; completeness is the property
#: under test, and a denylist cannot have it -- a future tool that honours a
#: variable nobody has heard of would still be steerable. Only these names (and
#: the ``LC_`` prefix below) reach a child; **everything else is dropped**,
#: including ``PYTHON*``, ``PIPAPI_PYTHON_LOCATION``, every ``PIP_*`` /
#: ``PIP_AUDIT_*``, ``*_PROXY``, ``REQUESTS_CA_BUNDLE`` and ``SSL_CERT_FILE``.
#: Interpreter selection, vulnerability service, endpoint, proxy and trust
#: store are then argv decisions, not ambient ones.
_ENV_ALLOWLIST = (
    "PATH", "HOME", "LANG",
    "TMPDIR", "TEMP", "TMP",
    # Windows minimum for an interpreter to start at all.
    "SYSTEMROOT", "SystemRoot", "COMSPEC", "PATHEXT", "USERPROFILE",
    "APPDATA", "LOCALAPPDATA", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
)
#: Name prefixes the allowlist also admits (locale only).
_ENV_ALLOWLIST_PREFIXES = ("LC_",)

#: Wall-clock ceiling for one security-tool subprocess, and the ceiling on the
#: bytes retained from it. Both are **module constants and deliberately NOT
#: environment-configurable**: the environment is the attack surface this
#: boundary closes, so a knob there would re-open it.
_TOOL_TIMEOUT_S = 900
_TOOL_OUTPUT_CAP_BYTES = 8 * 1024 * 1024
#: Poll interval for the bounded wait, and the grace given to each kill signal.
_TOOL_POLL_S = 0.05
_TOOL_KILL_GRACE_S = 5.0

_POSIX = (os.name == "posix")
_SIGKILL = getattr(signal, "SIGKILL", signal.SIGTERM)

#: Control characters kept verbatim when rendering tool output (TAB, LF).
_CONTROL_KEEP = frozenset((0x09, 0x0A))


class ToolRun(NamedTuple):
    """The outcome of one security-tool subprocess at the trusted boundary.

    ``status`` is the **boundary's** verdict and is distinct from the tool's
    own exit ``code``. Only ``"ran"`` licenses a caller to classify from
    ``code``; ``"tool-absent"``, ``"job-unavailable"``, ``"timeout"``,
    ``"truncated"``,
    ``"undecodable"`` and any ``"...+cleanup-failed"`` variant are DEGRADED,
    because output that could not be completed, bounded or read is output that
    cannot be parsed. ``stdout`` / ``stderr`` are the decoded text; they are
    rendered through :func:`escape_controls`, never raw.

    Promises:
    - Records a bounded tool run, its status and sanitized streams.
    """

    code: int
    status: str
    stdout: str
    stderr: str


def escape_controls(text: str) -> str:
    """Neutralise terminal control characters in tool output.

    Tool output is relayed to the operator's terminal and is the evidence for a
    security decision. Left raw, a crafted filename carrying ``ESC [ 2K`` +
    ``CR`` can erase the current line and **forge a report line** -- including
    a clean verdict. C0 (except TAB / LF), DEL and C1 are rendered as ``\\xNN``;
    every other character passes through **verbatim**. This sanitizes control
    characters only -- it does not rewrite, truncate or re-encode the text.

    Promises:
    - Escapes control characters before reporting child evidence.
    """
    out: list[str] = []
    for ch in text:
        cp = ord(ch)
        if cp in _CONTROL_KEEP:
            out.append(ch)
        elif cp < 0x20 or cp == 0x7F or 0x80 <= cp <= 0x9F:
            out.append(f"\\x{cp:02x}")
        else:
            out.append(ch)
    return "".join(out)


def build_child_env(passthrough: tuple[str, ...] = ()) -> dict[str, str]:
    """Build a security tool's child environment from the CLOSED allowlist.

    ``passthrough`` names variables the operator opted into explicitly (the
    ``--pass-env`` flag); they are added on top of the allowlist and are always
    **named in the report** (see :func:`describe_child_env`) -- inheritance is
    never silent. A closed allowlist can break a tool that legitimately needs
    an unlisted variable (a corporate trust store is the realistic case); that
    is the release valve, and the failure mode is loud (the tool errors ->
    DEGRADED), never a quiet mis-scan.

    Promises:
    - Returns the closed environment and explicit pass-through values.
    """
    env = {
        name: value for name, value in os.environ.items()
        if name in _ENV_ALLOWLIST or name.startswith(_ENV_ALLOWLIST_PREFIXES)
    }
    for name in passthrough:
        value = os.environ.get(name)
        if value is not None:
            env[name] = value
    return env


def describe_child_env(passthrough: tuple[str, ...] = ()) -> str:
    """The one report line stating the child-environment policy for a pass.

    Every explicitly passed-through variable is **named here**, in the report
    the operator reads, so an inherited proxy or trust store is a visible,
    risk-accepted decision rather than an ambient one.

    Promises:
    - Describes the inherited environment without reporting values.
    """
    if not passthrough:
        return ("child environment: CLOSED allowlist -- nothing is inherited "
                "beyond the named minimum, and no variable was passed through.")
    return ("child environment: CLOSED allowlist PLUS explicit, risk-accepted "
            "pass-through of: " + ", ".join(sorted(passthrough)))


def _process_group_alive(process_group: int) -> bool:
    """Return whether a POSIX process group still has a live member."""
    try:
        os.killpg(process_group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _wait_process_group_exit(process_group: int, deadline: float) -> bool:
    while time.monotonic() < deadline:
        if not _process_group_alive(process_group):
            return True
        time.sleep(_TOOL_POLL_S)
    return not _process_group_alive(process_group)


class _JobUnavailable(Exception):
    """The Windows job that bounds a tool's process tree could not be built."""


class _WindowsJob:
    """Windows only: one Job Object with kill-on-close holding one tool run.

    The child is started suspended, joins the job, and only then runs, so no
    descendant it starts directly can leave the job. **Named residual:** a
    process started through a broker that lives outside the job (WMI, Task
    Scheduler) is not in the job and is not ended with it. Ending the job
    (a timeout, a flood, or leaving the ``with`` block) terminates every
    process still in it, and
    :meth:`_wait_empty` confirms the job is empty before the temporary working
    folder is removed -- a straggler holding ``stderr.bin`` open would
    otherwise make that removal raise ``PermissionError``. Standard library
    only (``ctypes``); system DLLs are loaded from ``System32`` alone. Any
    failure to build the job raises :class:`_JobUnavailable`: the tool is then
    not run, never run unbounded."""

    def __init__(self) -> None:
        self._c = None
        self._k = None
        self._nt = None
        self._accounting = None
        self._job = None
        self.clean = True

    def __enter__(self) -> "_WindowsJob":
        import ctypes as C
        from ctypes import wintypes as W
        if C.sizeof(C.c_void_p) != 8:
            raise _JobUnavailable("windows-job-abi-unavailable")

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
            raise _JobUnavailable("windows-job-abi-unavailable")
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
            raise _JobUnavailable("windows-job-api-unavailable") from None
        job = kernel.CreateJobObjectW(None, None)
        if not job:
            raise _JobUnavailable("windows-job-create-failed")
        limits = _Extended()
        limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        # 9 = JobObjectExtendedLimitInformation
        if not kernel.SetInformationJobObject(
                job, 9, C.byref(limits), C.sizeof(limits)):
            kernel.CloseHandle(job)
            raise _JobUnavailable("windows-job-limit-failed")
        self._c, self._k, self._nt = C, kernel, ntdll
        self._accounting, self._job = _Accounting, job
        return self

    def adopt(self, proc) -> None:
        """Put the suspended child in the job, then let it run. A failure is
        raised; the caller kills the child (see :meth:`abort`)."""
        handle = None
        try:
            # PROCESS_TERMINATE | PROCESS_SET_QUOTA | PROCESS_SUSPEND_RESUME
            handle = self._k.OpenProcess(0x0001 | 0x0100 | 0x0800, False,
                                         proc.pid)
            if (not handle
                    or not self._k.AssignProcessToJobObject(self._job, handle)
                    or self._nt.NtResumeProcess(handle) < 0):
                raise _JobUnavailable("windows-job-adopt-failed")
        finally:
            if handle:
                self._k.CloseHandle(handle)

    @staticmethod
    def abort(proc) -> None:
        """Kill a child that must not be left running (or left suspended)."""
        try:
            proc.kill()
            proc.wait(timeout=_TOOL_KILL_GRACE_S)
        except (OSError, subprocess.TimeoutExpired):
            pass

    def _active(self) -> int | None:
        info = self._accounting()
        # 1 = JobObjectBasicAccountingInformation
        if not self._k.QueryInformationJobObject(
                self._job, 1, self._c.byref(info), self._c.sizeof(info), None):
            return None
        return info.active_processes

    def _wait_empty(self) -> bool:
        deadline = time.monotonic() + _TOOL_KILL_GRACE_S
        while self._active() != 0:
            if time.monotonic() >= deadline:
                return False
            time.sleep(_TOOL_POLL_S)
        return True

    def _terminate(self) -> bool:
        if not self._k.TerminateJobObject(self._job, 1):
            return False
        return self._wait_empty()

    def kill_tree(self, proc) -> bool:
        """Terminate every process in the job; ``False`` if any survives."""
        ok = self._terminate()
        try:
            proc.wait(timeout=_TOOL_KILL_GRACE_S)
        except subprocess.TimeoutExpired:
            ok = False
        return ok

    def __exit__(self, *exc_info) -> bool:
        if self._job is not None:
            if self._active() != 0:
                self.clean = self._terminate()
            self._k.CloseHandle(self._job)  # kill-on-close is the backstop
            self._job = None
        return False


def _tool_job():
    """The per-run process-tree job: a Windows Job Object, nothing on POSIX
    (where the child's own process group does this work)."""
    return contextlib.nullcontext() if _POSIX else _WindowsJob()


def _kill_tree(proc, process_group: int | _WindowsJob | None = None) -> bool:
    """Terminate, then kill, the child **and its descendants**.

    On POSIX the child is started in its own session/process group, so the
    signal reaches a grandchild the tool spawned; a tool that outlives its own
    timeout through a detached helper is the failure this closes. On Windows
    ``process_group`` is the run's kill-on-close Job Object
    (:class:`_WindowsJob`), which holds the child and everything it starts and
    is terminated as a whole. Returns ``False`` if cleanup could not be
    completed -- reported, never silent."""
    if not _POSIX:  # pragma: no cover -- exercised only on native Windows
        if isinstance(process_group, _WindowsJob):
            return process_group.kill_tree(proc)
        try:
            proc.kill()
            proc.wait(timeout=_TOOL_KILL_GRACE_S)
            return True
        except ProcessLookupError:
            return True
        except (OSError, subprocess.TimeoutExpired):
            return False

    group = proc.pid if process_group is None else process_group
    try:
        os.killpg(group, signal.SIGTERM)
    except ProcessLookupError:
        return True
    except OSError:
        return False

    # The leader may exit immediately while a descendant ignores SIGTERM.
    # Group existence, not leader status, decides whether escalation is owed.
    if _wait_process_group_exit(
            group, time.monotonic() + _TOOL_KILL_GRACE_S):
        try:
            proc.wait(timeout=0)
        except (ProcessLookupError, subprocess.TimeoutExpired):
            pass
        return True

    try:
        os.killpg(group, _SIGKILL)
    except ProcessLookupError:
        return True
    except OSError:
        return False
    try:
        proc.wait(timeout=_TOOL_KILL_GRACE_S)
    except (ProcessLookupError, subprocess.TimeoutExpired):
        pass
    return _wait_process_group_exit(
        group, time.monotonic() + _TOOL_KILL_GRACE_S)


def _read_capped(path: Path, cap: int) -> tuple[bytes, bool]:
    try:
        size = path.stat().st_size
        with path.open("rb") as handle:
            data = handle.read(cap)
    except OSError:
        return b"", False
    return data, size > cap


def _decode_tool_bytes(raw: bytes) -> tuple[str, bool]:
    """Decode captured bytes, reporting whether replacement was needed."""
    try:
        return raw.decode("utf-8"), False
    except UnicodeDecodeError:
        return raw.decode("utf-8", errors="replace"), True


def _run_tool(argv: list[str], *, label: str,
              env: dict[str, str] | None = None,
              timeout: float | None = None,
              output_cap: int | None = None) -> ToolRun:
    """Run a security tool with a trusted boundary:

    * ``shell=False`` + a fixed argument vector (no shell, no word-splitting);
    * the child interpreter runs in **isolated mode** (``python -I``: no cwd /
      no ``PYTHONPATH`` / no user-site on ``sys.path``) so a repo-local
      ``bandit/`` or ``pip_audit/`` package cannot shadow the real tool;
    * a **neutral temporary working directory** off the candidate tree (so the
      cwd that ``-m`` would otherwise add is empty);
    * a **closed-allowlist environment** (:func:`build_child_env`) -- not a
      denylist: only named variables reach the child.

    Four further guarantees, each of which maps a violation to DEGRADED rather
    than to a clean or parseable result:

    1. **Timeout.** ``_TOOL_TIMEOUT_S`` bounds the wall clock. On expiry the
       child is terminated, then killed, and the status is ``"timeout"``. A
       timeout is never clean.
    2. **Bytes, not text.** Output is captured as **bytes** and decoded with an
       explicit policy at render time. A decode that needed replacement is
       recorded (``"undecodable"``): output that could not be read is output
       that cannot be parsed. Previously a single invalid byte raised
       ``UnicodeDecodeError`` out of this function, out of ``main()``, and the
       process died with a traceback and exit 1 -- a code inside the
       *component* space the aggregate exit table promises never to collide
       with.
    3. **Bounded capture.** ``_TOOL_OUTPUT_CAP_BYTES`` caps the combined
       stdout+stderr retained; exceeding it kills the child and yields
       ``"truncated"``.
    4. **Control-character escaping.** Output is rendered through
       :func:`escape_controls`, so a crafted filename cannot forge a report
       line.

    **Two named residuals, stated rather than discovered.** (a) The byte cap
    bounds *this process's* memory -- it does **not** bound what the child
    writes to its own disk. (b) Descendant cleanup uses a POSIX process group;
    on Windows it uses a kill-on-close Job Object, which also ends any
    straggler when the tool exits normally, so the temporary folder can be
    removed. If that job cannot be built the tool is not run
    (``"job-unavailable"``, DEGRADED).

    Target paths are passed by the caller as resolved + contained absolutes, so
    a neutral cwd does not lose them. ``argv`` MUST begin
    ``[sys.executable, "-I", "-m", ...]``."""
    child_env = build_child_env() if env is None else env
    limit = _TOOL_OUTPUT_CAP_BYTES if output_cap is None else output_cap
    budget = _TOOL_TIMEOUT_S if timeout is None else timeout
    popen_kwargs = {"start_new_session": True} if _POSIX else {}
    if not _POSIX:
        # CREATE_SUSPENDED: the child joins its Job Object before it runs.
        popen_kwargs = {"creationflags": 0x00000004}
    try:
        with tempfile.TemporaryDirectory(prefix="cairn-audit-") as neutral, \
                _tool_job() as job:
            out_p = Path(neutral) / "stdout.bin"
            err_p = Path(neutral) / "stderr.bin"
            handle_out = out_p.open("wb")
            handle_err = err_p.open("wb")
            proc = None
            try:
                proc = subprocess.Popen(  # noqa: S603 -- fixed argv, shell=False
                    argv, cwd=neutral, shell=False, env=child_env,
                    stdin=subprocess.DEVNULL,
                    stdout=handle_out, stderr=handle_err, **popen_kwargs,
                )
                process_group = proc.pid if _POSIX else None
                if job is not None:
                    job.adopt(proc)
                    process_group = job
            except BaseException:
                if job is not None and proc is not None:
                    job.abort(proc)  # never leave a suspended child behind
                raise
            finally:
                handle_out.close()
                handle_err.close()
            timed_out, overflowed = wait_bounded(proc, out_p, err_p, budget, limit, poll_s=_TOOL_POLL_S)
            cleanup_ok = True
            if timed_out or overflowed:
                cleanup_ok = _kill_tree(proc, process_group)
            else:
                proc.wait()
            out_raw, out_over = _read_capped(out_p, limit)
            err_raw, err_over = _read_capped(err_p, limit)
    except FileNotFoundError:
        print(f"[{label}] NOT INSTALLED in the active interpreter "
              f"({sys.executable}); cannot run this pass.", file=sys.stderr)
        return ToolRun(127, "tool-absent", "", "")
    except _JobUnavailable as exc:
        print(f"[{label}] the Windows job that bounds this tool's process "
              f"tree could not be built ({exc}); the tool was not run.",
              file=sys.stderr)
        return ToolRun(127, "job-unavailable", "", "")
    if job is not None and not job.clean:
        cleanup_ok = False

    out_text, out_replaced = _decode_tool_bytes(out_raw)
    err_text, err_replaced = _decode_tool_bytes(err_raw)
    if timed_out:
        status = "timeout"
    elif overflowed or out_over or err_over:
        status = "truncated"
    elif out_replaced or err_replaced:
        status = "undecodable"
    else:
        status = "ran"
    if not cleanup_ok:
        status = f"{status}+cleanup-failed"

    if out_text:
        print(escape_controls(out_text))
    if err_text:
        print(escape_controls(err_text), file=sys.stderr)
    if status != "ran":
        print(f"[{label}] BOUNDARY STATUS {status!r} -- this tool's output "
              "cannot be trusted as evidence; the pass is DEGRADED, not clean.",
              file=sys.stderr)
    code = proc.returncode if proc.returncode is not None else 127
    return ToolRun(code, status, out_text, err_text)


# --------------------------------------------------------------------------
# Passes
# --------------------------------------------------------------------------

def run_injection_pass(repo_root: Path, lock: dict) -> tuple[str, int]:
    """Promises:
    - Reports incomplete coverage when the legacy lock omits content scanning.
    - Prints the bound content audit and retains its existing verdict mapping.
    """
    if "security" not in lock and "content-security" not in lock.get("modules", ()):
        print("\n[injection] NOT APPLICABLE -- content-security is not "
              "recorded as installed (incomplete coverage).")
        return "not-applicable", _AGG_INCOMPLETE
    runner = content
    if not callable(getattr(runner, "audit", None)) or not callable(
            getattr(runner, "print_summary", None)):
        raise AuditDegraded("bound content scanner has no audit mode")
    code, files, all_flags, new_flags, stale = runner.audit(repo_root)
    runner.print_summary(code, files, all_flags, new_flags, stale)
    if code in (0, 1):
        return f"content-scan:{code}", _AGG_CLEAN     # advisory findings
    return f"content-scan:{code}", _AGG_DEGRADED      # 2 scan-fail / 3 stale


# --------------------------------------------------------------------------
def run_adopted_executable_gate(repo_root: Path, lock: dict) -> tuple[str, int]:
    """The Cairn-adopted-executable **source gate**: confirm every ``.py``
    this install adopted (the lockfile-recorded ``dst``s) is byte-for-byte the
    vetted, lockfile-recorded source. It is an *integrity* gate, not a re-lint:
    Cairn's shipped scripts are already Cairn-bandit-gated and trusted, so the
    adopter-side concern is *tamper* -- has an adopted executable source drifted
    from what was vetted? A mismatched / missing adopted ``.py`` fails closed
    (DEGRADED). Binary provenance (downloaded solver / compiler executables and
    their behavior) is explicitly **out of scope** -- this gate covers adopted
    Python *sources* only.

    Promises:
    - Degrades when recorded adopted Python source is missing, linked or changed.
    """
    py_recs = [rec for rec in lock.get("files", [])
               if str(rec.get("dst", "")).endswith(".py")]
    if not py_recs:
        return "no-adopted-py", _AGG_CLEAN
    tampered: list[str] = []
    for rec in py_recs:
        dst = rec["dst"]
        abs_p = repo_root / dst
        if abs_p.is_symlink() or not abs_p.is_file():
            tampered.append(f"{dst} (missing / not a regular file)")
            continue
        want = str(rec.get("hash", ""))
        got = "sha256:" + _sha256_hex(abs_p.read_bytes())
        if want != got:
            tampered.append(f"{dst} (hash mismatch)")
    if tampered:
        print("\n[adopted-exec] adopted Python source(s) drifted from their "
              "vetted lockfile record -- FAILING closed:", file=sys.stderr)
        for t in tampered:
            print(f"  TAMPER {t}", file=sys.stderr)
        return "adopted-exec:tamper", _AGG_DEGRADED
    print(f"\n[adopted-exec] {len(py_recs)} adopted Python source(s) verified "
          "against the lockfile (integrity gate; binary provenance out of "
          "scope).")
    return "adopted-exec:clean", _AGG_CLEAN


# --------------------------------------------------------------------------
def aggregate_tier(tiers: list[int]) -> int:
    """The aggregate is the **worst** tier any pass contributed.

    Precedence is degraded > findings > incomplete > clean, which -- because
    the constants ascend 0 < 5 < 10 < 20 -- is exactly ``max``. Extracted from
    ``main`` so the precedence half of the "aggregate space is unchanged" fence
    is checkable by a test rather than promised: swapping ``max`` for ``min``,
    or for last-tier-wins, changes **no constant** and would otherwise pass
    unnoticed.

    Promises:
    - Returns the most severe audit tier.
    """
    return max([_AGG_CLEAN, *tiers])


def _banner(text: str) -> None:
    print(f"\n{'=' * (len(text) + 8)}\n=== {text} ===\n{'=' * (len(text) + 8)}")


def parse_pass_env(args: list[str]) -> tuple[str, ...]:
    """Parse ``--pass-env NAME`` / ``--pass-env=NAME`` (repeatable).

    The **only** way a variable outside the closed allowlist reaches a security
    tool. It is an argv decision, taken by the operator, and every name is
    printed in the report -- inheritance is never silent.

    Promises:
    - Returns only names explicitly supplied on the audit command.
    """
    names: list[str] = []
    for index, arg in enumerate(args):
        if arg == "--pass-env" and index + 1 < len(args):
            names.append(args[index + 1])
        elif arg.startswith("--pass-env="):
            names.append(arg.split("=", 1)[1])
    return tuple(name for name in names if name)


def main(argv: list[str] | None = None) -> int:
    """Promises:

    - Validate the installed audit inputs and report the results of the applicable checks.
    - Distinguish incomplete evidence from a completed audit and require opt-in for network access.
    """
    args = sys.argv[1:] if argv is None else argv
    allow_egress = ("--allow-network" in args)
    passthrough_env = parse_pass_env(args)

    _banner("Cairn python-security self-audit (tripwire, not proof)")
    print(f"interpreter: {sys.executable}\nrepo root:  {_REPO_ROOT}")
    print("Self-audit of a TRUSTED tree only -- not an untrusted-PR reviewer; "
          "a clean result is a tripwire, not a proof.")

    statuses: list[tuple[str, str]] = []
    tiers: list[int] = []

    # SR-1 integrity preflight + installed-state -- DEGRADED short-circuits.
    try:
        lock = load_lockfile()
        integrity_preflight(_REPO_ROOT, lock)
        plugin = plugin_for("python")
        description, source_check, dependency_check = plugin.prepare_checks(
            _REPO_ROOT, lock, run_tool=_run_tool,
            dependency_run=partial(_run_tool, env=build_child_env(passthrough_env)),
            allow_egress=allow_egress,
            environment_description=describe_child_env(passthrough_env))
    except AuditDegraded as exc:
        print(f"\n[preflight] DEGRADED -- {exc}", file=sys.stderr)
        _banner("summary")
        print("preflight: DEGRADED (fail-closed; no passes ran)")
        return _AGG_DEGRADED
    statuses.append(("preflight", "ok"))
    print(f"\n[preflight] OK -- apparatus verified against the lockfile; {description}")

    for label, fn in (
        ("injection", lambda: run_injection_pass(_REPO_ROOT, lock)),
        source_check,
        ("adopted-exec", lambda: run_adopted_executable_gate(_REPO_ROOT, lock)),
        dependency_check,
    ):
        _banner(label)
        try:
            status, tier = fn()
        except AuditDegraded as exc:
            print(f"[{label}] DEGRADED -- {exc}", file=sys.stderr)
            status, tier = f"{label}:degraded", _AGG_DEGRADED
        statuses.append((label, status))
        tiers.append(tier)

    _banner("summary")
    for label, status in statuses:
        print(f"  {label:14s} {status}")
    aggregate = aggregate_tier(tiers)
    tier_name = {_AGG_CLEAN: "CLEAN (tripwire, not proof)",
                 _AGG_INCOMPLETE: "INCOMPLETE COVERAGE -- no findings, but a "
                                  "selected pass did not run (enable it or "
                                  "narrow scope for a clean 0)",
                 _AGG_FINDINGS: "FINDINGS (blocking)",
                 _AGG_DEGRADED: "DEGRADED / UNAVAILABLE / TAMPER"}[aggregate]
    print(f"\naggregate exit {aggregate}: {tier_name}")
    return aggregate

