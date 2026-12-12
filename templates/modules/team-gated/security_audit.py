#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Python security-audit orchestrator -- the python-security self-audit gate.

Composes the adopter's self-audit passes into one standalone, **standard-
library-only** command (no pytest, no dev dependency required to run it):

1. **integrity preflight (SR-1)** -- before any pass, verify this apparatus and
   its policy inputs against the install lockfile. A self-audit launched from a
   tree whose scanner / allowlist / baseline / roots-manifest / gate
   scripts are not lockfile-clean **refuses** rather than runs.
2. **content-scan** (the content-security module's ``content_scan.py --audit`` pass)
   -- only when content-security is an installed module; loud NOT-APPLICABLE
   otherwise, never a silent clean.
3. **bandit** -- static analysis over the adopter's ``python_package``.
4. **pip-audit** -- dependency CVE check (network egress is OPT-IN; off by
   default; a denied / offline lookup is reported unavailable, not clean).
5. **adopted-executable source gate** -- bandit over the lockfile-recorded
   ``.py`` files this install adopted (binary provenance is out of scope).

Self-audit scope (read this first)
----------------------------------

This is a drift / content-injection tripwire on the adopter's **own trusted
tree**, run in the adopter's own CI or dev loop. The apparatus *and its policy
inputs* are trusted input: committed, reviewed-as-code, integrity-covered. It
is **not** a reviewer for untrusted code that can modify the apparatus itself.
**Do not wire it into untrusted-PR / fork CI** -- a run from an attacker's
checkout executes the attacker's audit. A clean result is **a tripwire, not a
proof**.

Aggregate exit table (a DISTINCT space; never collides with a
component's 0/1/2/3 or 127). Each component's raw outcome is printed
separately; the aggregate is the worst tier, precedence
degraded > findings > incomplete > clean:

* ``0``  -- clean: every applicable pass ran and found nothing blocking
  (content-scan *advisory* findings may be present; they are printed and do
  NOT fail the aggregate).
* ``5``  -- INCOMPLETE COVERAGE: no findings, but a selected pass did not run
  or could not establish what it covered -- content-security not installed
  (injection NOT APPLICABLE), pip-audit network egress off **while the tool
  itself is present** (lookup UNAVAILABLE), or a dependency-coverage set the
  run could not establish (UNKNOWN). Distinct from clean so automation cannot
  read "a pass did not run" as "scan ran clean"; enable the pass (or narrow
  scope) for a clean 0. Dominates clean.
* ``10`` -- FINDINGS: bandit or pip-audit found issues. Dominates incomplete.
* ``20`` -- DEGRADED / UNAVAILABLE / TAMPER: a pass could not be trusted to
  run -- integrity preflight failed, ``python_package`` is missing/invalid, a
  selected content-scan returned scan-failure (2) or stale (3), a required
  tool was absent (**including pip-audit itself: an absent tool is DEGRADED
  and dominates an egress-off lookup, so a run with both conditions reports
  20, not 5**), a tool timed out / flooded / emitted undecodable output, or
  pip-audit hit a tool/network error. Dominates findings.

Every blocking reason a pass finds is reported, not just the first; the pass's
tier is the **worst applicable** reason under the precedence above.

The injection pass being NOT-APPLICABLE (content-security not installed) is
printed loudly as its own line; it never silently reads as a clean scan.

Promises:
- Degrades, without choosing a threshold, when the python-security policy
  file is unusable.
- Fails the audit on any finding when no threshold file exists.
- Counts a finding of undefined severity as failing.
- Reports unusable scanner output as degraded.
- Passes, labelled clean below the threshold, a finding set that the
  adopter's threshold does not reach.
- Installs with python-security alone, without the content-security scanner.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.metadata
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import NamedTuple
import runpy
_ROOT_HELPER = Path(__file__).resolve().parent / "tool_startup.py"
if not _ROOT_HELPER.is_file():  # a template copy: the shared helper in templates/skills/_lib
    _ROOT_HELPER = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "tool_startup.py"
_REPO_ROOT = Path(runpy.run_path(str(_ROOT_HELPER))["repo_root"]())

_HERE = Path(__file__).resolve().parent
_LOCKFILE = _REPO_ROOT / "dev" / ".cairn" / "cairn-lock.yml"
_RUNNER = _HERE / "content_scan.py"
_TOOL_PREFIX = "dev/tools/"
_SETTINGS_PREFIX = "dev/.cairn/"
_GIT_READ_REL = "dev/tools/git_read.py"

# Aggregate exit tiers -- a DISTINCT space (never collides with a component's
# 0/1/2/3 or 127). Precedence: degraded > findings > incomplete > clean.
_AGG_CLEAN = 0
_AGG_INCOMPLETE = 5     # ran, no findings, but a selected pass did not fully run
_AGG_FINDINGS = 10
_AGG_DEGRADED = 20

# The apparatus + policy files each installed security module ships (relative to
# the repo root). The SR-1 preflight derives the REQUIRED set from the installed
# module roster: every file an installed module ships must be
# lockfile-recorded AND present AND hash-matched -- a missing record is a
# failure, not a skip (else a surviving clean record would let an unrecorded,
# tampered sibling load).
_MODULE_APPARATUS = {
    "content-security": (
        (_TOOL_PREFIX + "content_scan.py"),
        (_SETTINGS_PREFIX + "content_scan_roots.txt"),
        (_SETTINGS_PREFIX + "content_scan_residuals.txt"),
        (_SETTINGS_PREFIX + "content_scan_allowlist.txt"),
        _GIT_READ_REL,
    ),
    "python-security": (
        (_TOOL_PREFIX + "security_audit.py"),
        (_TOOL_PREFIX + "tool_startup.py"),
    ),
}


class AuditDegraded(Exception):
    """A fail-closed condition that maps to the aggregate DEGRADED tier."""


# --------------------------------------------------------------------------
# Lockfile (read-only, stdlib JSON; the lockfile is JSON-encoded YAML)
# --------------------------------------------------------------------------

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
    modules = set(lock.get("modules", []))
    required: list[str] = []
    for module, dsts in _MODULE_APPARATUS.items():
        if module in modules:
            required.extend(dsts)
    return required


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
    if _GIT_READ_REL in required:
        helper_records = [
            rec for rec in lock.get("files", [])
            if isinstance(rec, dict) and rec.get("dst") == _GIT_READ_REL
        ]
        if len(helper_records) > 1:
            raise AuditDegraded(
                "duplicate lockfile records for required helper 'tools/git_read.py'; "
                "refusing to self-audit")
    by_dst = {rec.get("dst"): rec for rec in lock.get("files", [])}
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

def validate_python_package(repo_root: Path, lock: dict) -> Path:
    """Resolve + validate the ``python_package`` token from the lockfile.

    v1 contract: exactly one repo-relative package directory. Validated
    fail-closed: present, repo-relative (no ``..`` / absolute), not the repo
    root (``.``), an existing directory, and symlink-contained within the repo.
    Multi-package coverage is a documented v2 limitation."""
    token = (lock.get("tokens") or {}).get("python_package")
    if not token or not str(token).strip():
        raise AuditDegraded(
            "python_package token is unfilled in the lockfile; cannot scan "
            "(the install preflight should have prevented this)")
    rel = str(token).strip()
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        raise AuditDegraded(
            f"python_package {rel!r} is not a contained repo-relative path")
    if rel in (".", "./", ""):
        raise AuditDegraded(
            f"python_package {rel!r} is the repo root; v1 requires a single "
            "package directory, not the whole repo")
    repo_resolved = repo_root.resolve()
    target = (repo_resolved / p)
    if target.is_symlink():
        raise AuditDegraded(f"python_package {rel!r} is a symlink; refusing")
    resolved = target.resolve()
    if repo_resolved not in resolved.parents and resolved != repo_resolved:
        raise AuditDegraded(
            f"python_package {rel!r} resolves outside the repo root (escape)")
    if not resolved.is_dir():
        raise AuditDegraded(
            f"python_package {rel!r} is not an existing directory (v1 supports "
            "a single package directory; multi-package layouts are a v2 gap)")
    return resolved


# --------------------------------------------------------------------------
# Crit #2 / SR-3 -- trusted subprocess boundary
# --------------------------------------------------------------------------

def _safe_target_args(paths: list[Path]) -> list[str]:
    """Return path arguments guarded against argv injection (SR-3): an
    explicit ``--`` terminator precedes the file arguments, and any path whose
    final component begins with ``-`` is refused (it could be read as an
    option). Paths are passed resolved + absolute."""
    args: list[str] = ["--"]
    for p in paths:
        name = p.name
        if name.startswith("-"):
            raise AuditDegraded(
                f"refusing option-shaped path argument {name!r} (argv "
                "injection guard)")
        args.append(str(p))
    return args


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
    rendered through :func:`escape_controls`, never raw."""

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
    characters only -- it does not rewrite, truncate or re-encode the text."""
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
    DEGRADED), never a quiet mis-scan."""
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
    risk-accepted decision rather than an ambient one."""
    if not passthrough:
        return ("child environment: CLOSED allowlist -- nothing is inherited "
                "beyond the named minimum, and no variable was passed through.")
    return ("child environment: CLOSED allowlist PLUS explicit, risk-accepted "
            "pass-through of: " + ", ".join(sorted(passthrough)))


def _combined_size(*paths: Path) -> int:
    total = 0
    for path in paths:
        try:
            total += path.stat().st_size
        except OSError:
            pass
    return total


def _wait_bounded(proc, out_p: Path, err_p: Path, timeout_s: float,
                  cap: int) -> tuple[bool, bool]:
    """Wait for the child, bounded in **both** wall clock and captured bytes.

    Returns ``(timed_out, overflowed)``."""
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            proc.wait(timeout=_TOOL_POLL_S)
        except subprocess.TimeoutExpired:
            pass
        else:
            return False, _combined_size(out_p, err_p) > cap
        if _combined_size(out_p, err_p) > cap:
            return False, True
        if time.monotonic() >= deadline:
            return True, False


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
            timed_out, overflowed = _wait_bounded(proc, out_p, err_p,
                                                  budget, limit)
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

def _load_runner(lock: dict):
    try:
        source = _RUNNER.read_bytes()
    except OSError as exc:
        raise AuditDegraded("content scanner source unavailable") from exc
    record = next((row for row in lock.get("files", [])
                   if row.get("dst") == (_TOOL_PREFIX + "content_scan.py")), None)
    if record is None or record.get("hash") != "sha256:" + _sha256_hex(source):
        raise AuditDegraded("content scanner source does not match its lockfile hash")
    spec = importlib.util.spec_from_file_location("content_scan", _RUNNER)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    # Feed verified bytes through the loader protocol without disk reads.
    spec.loader.get_code = lambda _name: compile(
        source, str(_RUNNER), "exec", dont_inherit=True)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "audit", None)) or not callable(
            getattr(mod, "print_summary", None)):
        raise AuditDegraded(
            "content_scan.py has no audit mode (a mixed tree: an older "
            "scanner beside this orchestrator)")
    return mod


def run_injection_pass(repo_root: Path, lock: dict) -> tuple[str, int]:
    """Content-scan pass, gated on authoritative installed state.

    Returns ``(status, tier_contribution)``. content-security NOT in the
    installed roster -> ``("not-applicable", 0)`` (printed loudly, never a
    silent clean). Selected but the scanner is absent -> DEGRADED. Selected +
    present -> the scanner's audit-mode 0/1/2/3 mapped to a tier (advisory findings (1)
    contribute 0; scan-failure (2) / stale (3) contribute DEGRADED).

    Promises:
    - Return ``(status, tier contribution)``: not applicable and incomplete
      coverage when content-security is not installed, never a clean result.
    - Return a degraded result, with a message on stderr, when the scanner is
      selected but missing.
    - Otherwise run the scanner's audit mode, print its summary and contribute
      clean for exit 0 or 1 (advisory findings add nothing) and degraded for exit
      2 or 3.
    """
    if "content-security" not in lock.get("modules", []):
        # A not-applicable injection pass is INCOMPLETE coverage,
        # a distinct non-clean tier -- automation must not read it as a scan
        # that ran clean.
        print("\n[injection] NOT APPLICABLE -- content-security is not an "
              "installed module; the injection pass did NOT run (incomplete "
              "coverage, not a clean scan).")
        return "not-applicable", _AGG_INCOMPLETE
    if not _RUNNER.is_file():
        print("\n[injection] content-security is selected but "
              "content_scan.py is missing -- FAILING closed.",
              file=sys.stderr)
        return "missing-runner", _AGG_DEGRADED
    runner = _load_runner(lock)
    code, files, all_flags, new_flags, stale = runner.audit(repo_root)
    runner.print_summary(code, files, all_flags, new_flags, stale)
    if code in (0, 1):
        return f"content-scan:{code}", _AGG_CLEAN     # advisory findings
    return f"content-scan:{code}", _AGG_DEGRADED      # 2 scan-fail / 3 stale


# --------------------------------------------------------------------------
# Bandit threshold: an optional file the adopter owns (no file = default)
# --------------------------------------------------------------------------

_POLICY_SCHEMA = "cairn-python-security-policy/1"
_POLICY_PATH_PARTS = ("dev", ".cairn", "python-security.json")
_POLICY_MAX_BYTES = 4096
_POLICY_LEVELS = ("low", "medium", "high")
_POLICY_KEYS = ("schema", "min_severity", "min_confidence")
#: Bandit writes LOW / MEDIUM / HIGH. A value it does not name ranks 99 and fails.
_BANDIT_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}
_UNRANKED = 99


class BanditPolicy(NamedTuple):
    min_severity: str
    min_confidence: str
    from_file: bool


class _DuplicateKey(ValueError):
    """A JSON object in the policy file repeats a key."""


def _reject_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise _DuplicateKey(key)
        obj[key] = value
    return obj


def _policy_refusal(reason: str) -> AuditDegraded:
    return AuditDegraded(
        "the python-security policy file dev/.cairn/python-security.json "
        "cannot be used: " + reason + ". Fix the file, or delete it to restore "
        "the default (any finding fails). The audit will not pick a threshold "
        "for you.")


def load_bandit_policy(repo_root: Path) -> BanditPolicy:
    """Read the optional threshold file. A missing file gives the default.

    Every refusal raises AuditDegraded. Any other exception raised here is
    refused as 'it cannot be read'."""
    default = BanditPolicy("low", "low", False)
    path = repo_root.joinpath(*_POLICY_PATH_PARTS)
    try:
        try:
            path.lstat()
        except FileNotFoundError:
            return default
        if path.is_symlink() or not path.is_file():
            raise _policy_refusal(
                "it is not a regular file (a link, folder or special file)")
        if path.stat().st_size > _POLICY_MAX_BYTES:
            raise _policy_refusal("it is larger than 4096 bytes")
        with path.open("rb") as handle:
            raw = handle.read(_POLICY_MAX_BYTES + 1)
        if len(raw) > _POLICY_MAX_BYTES:
            raise _policy_refusal("it is larger than 4096 bytes")
        try:
            data = json.loads(raw.decode("utf-8"),
                              object_pairs_hook=_reject_duplicate_keys)
        except _DuplicateKey:
            raise _policy_refusal("a key is repeated") from None
        except (ValueError, RecursionError):
            raise _policy_refusal("it is not valid UTF-8 JSON") from None
        if not isinstance(data, dict):
            raise _policy_refusal("it is not a JSON object")
        if data.get("schema") != _POLICY_SCHEMA:
            raise _policy_refusal(
                "the schema value must be " + _POLICY_SCHEMA)
        for key in data:
            if key not in _POLICY_KEYS:
                raise _policy_refusal(
                    "an unknown key was found: " + escape_controls(key)[:40])
        levels = {}
        for key in ("min_severity", "min_confidence"):
            value = data.get(key, "low")
            if not (isinstance(value, str) and value in _POLICY_LEVELS):
                raise _policy_refusal(
                    key + " must be one of low, medium, high")
            levels[key] = value
        return BanditPolicy(levels["min_severity"], levels["min_confidence"], True)
    except AuditDegraded:
        raise
    except Exception as exc:
        raise _policy_refusal("it cannot be read") from exc


def _bandit_rank(value) -> int:
    if isinstance(value, str):
        return _BANDIT_RANK.get(value, _UNRANKED)
    return _UNRANKED


def run_bandit_pass(pkg: Path, repo_root: Path) -> tuple[str, int]:
    """Bandit over the validated python_package, under the adopter's threshold.

    With no policy file, or one whose two minimums are both low, this is the
    default pass. Otherwise a finding fails only when its severity and its
    confidence are each at or above the minimums; the threshold is printed
    first and every non-DEGRADED status says what it was."""
    policy = load_bandit_policy(repo_root)
    if policy.from_file:
        print(f"[bandit] threshold in force: severity at least "
              f"{policy.min_severity} and confidence at least "
              f"{policy.min_confidence}, set in dev/.cairn/python-security.json. "
              "A finding below it is printed but does not fail the audit.")
    else:
        print("[bandit] threshold in force: any finding fails (default; no "
              "dev/.cairn/python-security.json).")
    if policy.min_severity == "low" and policy.min_confidence == "low":
        return _run_bandit_default(pkg, repo_root)
    if shutil.which("bandit") is None and \
            importlib.util.find_spec("bandit") is None:
        print("\n[bandit] NOT INSTALLED -- cannot run the static-analysis pass.",
              file=sys.stderr)
        return "tool-absent", _AGG_DEGRADED
    argv = [sys.executable, "-I", "-m", "bandit", "-r", "-f", "json",
            *_safe_target_args([pkg])]
    run = _run_tool(argv, label="bandit")
    code, status = run.code, run.status
    if status == "tool-absent":
        return "tool-absent", _AGG_DEGRADED
    if status != "ran":
        return f"bandit:{status}", _AGG_DEGRADED
    if code not in (0, 1):
        return "bandit:error", _AGG_DEGRADED
    try:
        data = json.loads(run.stdout)
        results = data.get("results") if isinstance(data, dict) else None
        if not isinstance(results, list) or \
                not all(isinstance(item, dict) for item in results):
            raise ValueError("no results list")
        ranked = [(_bandit_rank(item.get("issue_severity")),
                   _bandit_rank(item.get("issue_confidence")))
                  for item in results]
    except Exception:
        return "bandit:unparseable", _AGG_DEGRADED
    if (code == 0 and ranked) or (code == 1 and not ranked):
        return "bandit:inconsistent", _AGG_DEGRADED
    sev_min = _BANDIT_RANK[policy.min_severity.upper()]
    conf_min = _BANDIT_RANK[policy.min_confidence.upper()]
    failing = sum(1 for sev, conf in ranked if sev >= sev_min and conf >= conf_min)
    below = len(ranked) - failing
    print(f"[bandit] {failing} finding(s) at or above the threshold (these fail "
          f"the audit); {below} below it (printed above; they do not fail the "
          "audit).")
    suffix = (f" [threshold: severity>={policy.min_severity}, "
              f"confidence>={policy.min_confidence}]")
    if failing:
        return "bandit:findings" + suffix, _AGG_FINDINGS
    if ranked:
        return "bandit:clean-below-threshold" + suffix, _AGG_CLEAN
    return "bandit:clean" + suffix, _AGG_CLEAN


def _run_bandit_default(pkg: Path, repo_root: Path) -> tuple[str, int]:
    """bandit over the validated python_package (Crit #2 trusted boundary)."""
    if shutil.which("bandit") is None and \
            importlib.util.find_spec("bandit") is None:
        print("\n[bandit] NOT INSTALLED -- cannot run the static-analysis pass.",
              file=sys.stderr)
        return "tool-absent", _AGG_DEGRADED
    argv = [sys.executable, "-I", "-m", "bandit", "-r", "-q",
            *_safe_target_args([pkg])]
    run = _run_tool(argv, label="bandit")
    code, status = run.code, run.status
    if status == "tool-absent":
        return "tool-absent", _AGG_DEGRADED
    if status != "ran":
        # A timed-out / flooded / undecodable tool has produced no evidence.
        return f"bandit:{status}", _AGG_DEGRADED
    if code == 0:
        return "bandit:clean", _AGG_CLEAN
    if code == 1:
        return "bandit:findings", _AGG_FINDINGS
    return "bandit:error", _AGG_DEGRADED  # usage/parse error -> degraded


def run_adopted_executable_gate(repo_root: Path, lock: dict) -> tuple[str, int]:
    """The Cairn-adopted-executable **source gate**: confirm every ``.py``
    this install adopted (the lockfile-recorded ``dst``s) is byte-for-byte the
    vetted, lockfile-recorded source. It is an *integrity* gate, not a re-lint:
    Cairn's shipped scripts are already Cairn-bandit-gated and trusted, so the
    adopter-side concern is *tamper* -- has an adopted executable source drifted
    from what was vetted? A mismatched / missing adopted ``.py`` fails closed
    (DEGRADED). Binary provenance (downloaded solver / compiler executables and
    their behavior) is explicitly **out of scope** -- this gate covers adopted
    Python *sources* only."""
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
# The dependency leg's coverage contract
# --------------------------------------------------------------------------

#: The three accepted dispositions for a distribution in the audited set.
#: NO-MATCH-IN-PINNED-SOURCES names every source and version queried and is
#: **accepted non-coverage, not evidence of safety** -- it asserts nothing
#: about the world, only about what these sources hold.
_DISPOSITION_SCANNED = "SCANNED"
_DISPOSITION_NO_MATCH = "NO-MATCH-IN-PINNED-SOURCES"
_DISPOSITION_UNKNOWN = "UNKNOWN"

#: The pip-audit version whose ``--format json`` schema this parser was
#: established against. **A version bump re-opens the measurement**: the schema
#: below is a property of *that* release's formatter, not a contract the tool
#: publishes, so a different version is a re-measurement rather than an
#: assumption. The parser therefore also validates the *shape* at runtime and
#: fails closed (UNKNOWN, never CLEAN) when it does not match.
_PIP_AUDIT_SCHEMA_VERSION = "2.10.1"

#: Whether pip-audit's ``--format json`` schema has been established against a
#: pinned tool version. It **has**, at 2.10.1, by reading that release's own
#: formatter (``pip_audit/_format/json.py`` -- ``JsonFormat.format`` and
#: ``_format_dep``); a shape is a property of the formatter, so the warrant is
#: the formatter's source rather than a guess:
#:
#:     top level              {"dependencies": [...], "fixes": [...]}
#:     resolved distribution  {"name", "version", "vulns": [...]}
#:     skipped  distribution  {"name", "skip_reason"}
#:
#: **The load-bearing fact.** The skipped set is exposed **inline in**
#: ``dependencies`` with **no separate top-level key**, discriminated only by
#: carrying ``skip_reason`` in place of ``version``/``vulns``. An implementation
#: that reads a top-level ``skipped`` array finds nothing, reports **zero
#: UNKNOWN**, and makes CLEAN reachable on a run where the tool silently failed
#: to resolve part of the dependency set. The UNKNOWN count is therefore derived
#: by partitioning ``dependencies`` on the presence of ``skip_reason``.
_PIP_AUDIT_SCHEMA_ESTABLISHED = True
_PIP_AUDIT_SCHEMA_NOTE = (
    "pip-audit's --format json schema is treated as NOT established for this "
    "run, so the child's enumeration cannot be read. The audited set is "
    "therefore UNKNOWN and this leg cannot return CLEAN.")

#: Advisory sources this leg pins, named in the NO-MATCH disposition so the
#: disposition states what was queried rather than asserting a universal
#: negative.
_PINNED_ADVISORY_SOURCES = ("osv.dev (pip-audit --vulnerability-service osv)",)

#: **NO-MATCH-IN-PINNED-SOURCES is not observable at the established schema
#: version, and that is reported rather than printed as a zero.** A resolved
#: entry carries ``"vulns": []`` both when the pinned source holds a record with
#: no vulnerabilities *and* when it holds no record for that name at all; the
#: schema exposes no field distinguishing the two. So the count would be a
#: structural zero, and a printed ``NO-MATCH 0`` reads as "every distribution
#: had a record", which is the universal negative that was withdrawn. It does not
#: move any tier -- NO-MATCH never gated the verdict, only UNKNOWN does -- so
#: what is lost is report precision, not fail-closed behaviour. Stated here and
#: in the run's own output so a reader cannot mistake the silence for coverage.
_NO_MATCH_NOT_OBSERVABLE = (
    "NOT OBSERVABLE at pip-audit " + _PIP_AUDIT_SCHEMA_VERSION + ": a resolved "
    "entry reports an empty vulnerability list both when the pinned source "
    "holds a record with no vulnerabilities and when it holds no record for "
    "that name, and the schema exposes no field separating them. A SCANNED "
    "disposition here therefore means 'the pinned sources were queried and "
    "returned no vulnerabilities for this name' -- it does NOT establish that "
    "those sources carry a record for it")

#: Bounds on the conda-metadata enumeration. The directory is derived from
#: ``sys.prefix`` and its records are package-controlled input, so the read is
#: capped in both record count and per-record size.
_CONDA_META_MAX_RECORDS = 20000
_CONDA_META_MAX_RECORD_BYTES = 4 * 1024 * 1024


class Coverage(NamedTuple):
    """What the dependency leg established about the set it audited.

    ``established`` is the load-bearing field: it is ``True`` only when the
    **child's own reported enumeration** could be read. The orchestrator never
    counts distributions itself and assumes the child saw the same ones -- a
    parent-derived denominator is an assumption, not evidence."""

    established: bool
    scanned: int
    no_match: int
    unknown: int
    note: str
    #: The distribution names **the child reported**, in report order. This is
    #: the denominator itself rather than a count of it, so a parent-side
    #: enumeration substituted for it is visible by name and not only by
    #: arithmetic.
    names: tuple[str, ...] = ()
    #: Count of validated vulnerability entries in the child's structured
    #: report. CLEAN requires this to be zero independently of the exit code.
    vulnerabilities: int = 0
    #: ``(PEP 503 name, vulnerability count)`` per distribution the child
    #: reported vulnerabilities for -- the association the bare count above
    #: discards. Counts only: no vulnerability id, alias or fix version is
    #: retained, so the parse surface bound to the established schema does not
    #: widen. It is the join key for the reachability annotation, which is
    #: rendered into the report and never stored here.
    vulnerable: tuple[tuple[str, int], ...] = ()


class LocalBuilds(NamedTuple):
    """The per-run residual classification. **No baseline is stored.**"""

    residual: int
    not_residual: int
    unknown: int
    residual_names: tuple[str, ...]


class CondaScope(NamedTuple):
    """Quantified non-coverage: what this leg did **not** audit."""

    applicable: bool
    records: int
    conda_only: int
    unknown: int


def pip_audit_argv(*, cache_dir: Path) -> list[str]:
    """The **fixed** argument vector for the pip-audit pass.

    Every element is a literal or a path this function was handed; **no element
    is derived from ``os.environ``**. The vulnerability service, the output
    format, the output destination (stdout -- never a path from the
    environment), the cache location and the progress renderer are all pinned
    here, in argv, because a narrowed claim over an ambient environment is
    exactly as false as a wide one.

    **What is verified, and how.** Every flag above was confirmed to exist, with
    the value used among its accepted choices, against **pip-audit 2.10.1** by
    reading that version's own ``--help``; the *shape of the JSON* it emits was
    established against the same version by reading its formatter's source (see
    ``_PIP_AUDIT_SCHEMA_ESTABLISHED``). Both are purely local reads of an
    installed package -- no index fetch, no audit run. A flag a *different*
    version rejects surfaces as a tool usage error -> DEGRADED, and a JSON shape
    a different version changes fails closed to UNKNOWN; both are loud.

    **One thing is not pinned here, and it is named rather than implied.** The
    OSV *endpoint* is not in this argv: ``--osv-url`` exists in 2.10.1 and is
    deliberately unused, so the endpoint falls to the tool's own default
    constant. What keeps that safe is the closed allowlist in
    :func:`build_child_env` -- ``PIP_AUDIT_OSV_URL`` is an argparse *default* in
    pip-audit's CLI, so an ambient value would silently redirect the lookup, and
    the allowlist stops it without having to know its name. The pinned-sources
    claim is therefore exactly as wide as the flag pinned above
    (``--vulnerability-service osv``) and no wider: it names the service this
    argv selects, not a URL this argv fixes.

    ``--strict`` is deliberately **not** pinned, and that version's help text
    confirms the reason rather than merely suggesting it: it *"fail[s] the
    entire audit if dependency collection fails on any dependency"*, which
    makes an unresolvable dependency share an exit code with a vulnerability
    report -- conflating non-coverage with findings, the precise confusion this
    leg exists to prevent. Non-coverage is reported through the disposition
    counts instead. ``-o/--output`` exists and is deliberately unused: the
    destination is stdout, never a path."""
    return [
        sys.executable, "-I", "-m", "pip_audit",
        "--format", "json",
        "--vulnerability-service", "osv",
        "--progress-spinner", "off",
        "--cache-dir", str(cache_dir),
    ]


def active_pip_audit_version() -> str | None:
    """Return pip-audit's version in the interpreter used by ``-m``.

    The console script on ``PATH`` is deliberately irrelevant: the fixed argv
    executes ``sys.executable -I -m pip_audit``, so the matching distribution
    metadata must come from that same interpreter.
    """
    try:
        return importlib.metadata.version("pip-audit")
    except (importlib.metadata.PackageNotFoundError, OSError, ValueError):
        return None


def _valid_pip_audit_vulnerability(value: object) -> bool:
    """Validate the 2.10.1 JSON fields needed to count a finding."""
    if not isinstance(value, dict):
        return False
    vuln_id = value.get("id")
    fix_versions = value.get("fix_versions")
    return (isinstance(vuln_id, str) and bool(vuln_id.strip())
            and isinstance(fix_versions, list)
            and all(isinstance(item, str) for item in fix_versions))


def classify_pip_audit_output(
    text: str, *, schema_established: bool | None = None,
    closure: tuple[frozenset[str], frozenset[str]] | None = None,
) -> Coverage:
    """Classify the child's report into the three accepted dispositions.

    ``closure`` is the declared-closure walk's return value, accepted here and
    **deliberately inert**: it changes nothing this function returns. The
    reachability annotation is a triage axis rendered into the report, and it
    must never reach the UNKNOWN count, the vulnerability count, the coverage
    note or the tier -- the moment it does, an approximate walk has become a
    second claim about coverage and the design has to be refused. This
    parameter is the seam where that could happen, and
    ``test_the_established_coverage_fields_are_unchanged_by_the_annotation``
    is what proves it has not.

    **The denominator is the distribution set the child reported** -- the
    ``dependencies`` array of pip-audit's own ``--format json`` output. The
    orchestrator never enumerates distributions itself and assumes the child saw
    the same ones; a parent-derived denominator is an assumption, not evidence.

    **The partition is on ``skip_reason``, and that choice is the whole point.**
    A skipped distribution is one pip-audit could not resolve, so nothing about
    it was looked up: it is UNKNOWN. It appears **inline in ``dependencies``**
    with no separate top-level key (see ``_PIP_AUDIT_SCHEMA_ESTABLISHED``), so a
    reader that looks for a ``skipped`` collection finds none, counts zero
    UNKNOWN, and reaches CLEAN on a run where part of the set was never audited.

    Where the enumeration cannot be read -- an unestablished schema, non-JSON,
    truncated or decode-replaced output, or a top-level shape that is not the
    established one -- it is *not established*, which is UNKNOWN, which is never
    CLEAN. Individual entries that match neither the resolved nor the skipped
    shape count UNKNOWN rather than being dropped. The alternative (assume clean
    on parse failure) is the single defect this contract exists to prevent."""
    _ = closure  # accepted, deliberately inert -- see the docstring above
    established = (_PIP_AUDIT_SCHEMA_ESTABLISHED if schema_established is None
                   else schema_established)
    if not established:
        return Coverage(False, 0, 0, 0, _PIP_AUDIT_SCHEMA_NOTE)
    try:
        report = json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        return Coverage(
            False, 0, 0, 0,
            f"the tool's report is not parseable JSON ({exc}); the enumeration "
            "is NOT established, so the audited set is UNKNOWN -- a parse "
            "failure is never read as a clean scan.")
    entries = report.get("dependencies") if isinstance(report, dict) else None
    if not isinstance(entries, list):
        return Coverage(
            False, 0, 0, 0,
            "the tool's report parsed, but its top level does not carry the "
            "'dependencies' array the schema established against pip-audit "
            f"{_PIP_AUDIT_SCHEMA_VERSION} requires, so which distributions the "
            "child enumerated is UNKNOWN. A shape this parser was not measured "
            "against fails closed rather than being read optimistically. "
            f"(top level seen: {sorted(report)[:8] if isinstance(report, dict) else type(report).__name__})")
    scanned = unknown = vulnerabilities = 0
    names: list[str] = []
    vulnerable: list[tuple[str, int]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            unknown += 1
            names.append("<malformed>")
            continue
        name = entry.get("name")
        names.append(name if isinstance(name, str) and name.strip()
                     else "<unnamed>")
        if "skip_reason" in entry:
            # Reported by the child as unresolved: nothing was looked up.
            unknown += 1
        elif isinstance(entry.get("version"), str) \
                and isinstance(entry.get("vulns"), list):
            vulns = entry["vulns"]
            if all(_valid_pip_audit_vulnerability(vuln) for vuln in vulns):
                scanned += 1
                vulnerabilities += len(vulns)
                if vulns:
                    # Retain the (distribution, count) association the bare sum
                    # discards; the count is all that is kept.
                    vulnerable.append((_canonical_name(names[-1]), len(vulns)))
            else:
                # A malformed vulnerability entry makes the distribution's
                # disposition unknown; it is never silently counted as clean.
                unknown += 1
        else:
            # Neither established shape -- counted, never dropped.
            unknown += 1
    return Coverage(
        True, scanned, 0, unknown,
        f"the child reported {len(entries)} distribution(s); {scanned} resolved "
        f"and queried, {unknown} UNKNOWN (unresolved by the tool or not matching "
        f"the schema established against pip-audit {_PIP_AUDIT_SCHEMA_VERSION}). "
        f"{_DISPOSITION_NO_MATCH} is {_NO_MATCH_NOT_OBSERVABLE}.",
        tuple(names), vulnerabilities, tuple(vulnerable))


def local_build_disposition(raw: str | None) -> str:
    """PEP 610 disposition of one distribution's ``direct_url.json`` payload.

    Returns ``"residual"``, ``"not-residual"`` or ``"unknown"``. A distribution
    qualifies as locally built **iff** its ``dir_info`` carries ``editable``
    true, **or** it carries ``vcs_info``. A non-editable local path does not
    qualify, and neither does ``archive_info`` with a ``file://`` URL: read
    literally, "installed from a local path" admits every conda-forge build
    artifact -- 241 public packages on the environment this was measured on --
    which is exactly the drift the rule exists to prevent.

    ``raw`` is **package-controlled input**, the same trust class as tool
    output. An unreadable, undecodable or unparseable payload classifies
    ``"unknown"`` -- never ``"not-residual"``, never silently skipped -- and
    UNKNOWN gates CLEAN."""
    if raw is None:
        return "not-residual"
    try:
        record = json.loads(raw)
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
        return "unknown"
    if not isinstance(record, dict):
        return "unknown"
    if record.get("vcs_info"):
        return "residual"
    dir_info = record.get("dir_info")
    if isinstance(dir_info, dict) and dir_info.get("editable") is True:
        return "residual"
    return "not-residual"


def survey_local_builds(dists=None) -> LocalBuilds:
    """Apply :func:`local_build_disposition` across the installed set.

    This is a **parent-side** read, and legitimate only because the child is
    pinned to this interpreter by the fixed argv and the closed-allowlist
    environment. Remove that pin and this silently describes a different
    environment. Nothing is stored: v1 computes the residual per run and
    reports it, because a committed baseline derived from one mutable local
    environment would make an unrepresentative classification look like a
    portable security fact."""
    residual = not_residual = unknown = 0
    names: list[str] = []
    source = importlib.metadata.distributions() if dists is None else dists
    for dist in source:
        try:
            raw = dist.read_text("direct_url.json")
        except OSError:
            unknown += 1
            continue
        disposition = local_build_disposition(raw)
        if disposition == "residual":
            residual += 1
            names.append(_dist_name(dist) or "<unnamed>")
        elif disposition == "unknown":
            unknown += 1
        else:
            not_residual += 1
    return LocalBuilds(residual, not_residual, unknown, tuple(sorted(names)))


def _dist_name(dist) -> str | None:
    try:
        return dist.metadata["Name"]
    except (KeyError, TypeError, OSError):
        return None


def _canonical_name(name: str) -> str:
    """PEP 503 canonical form, so ``scikit_learn`` and ``scikit-learn`` are one
    name across the two inventories."""
    return re.sub(r"[-_.]+", "-", name).strip("-").lower()


def installed_distribution_names() -> set[str]:
    names = set()
    for dist in importlib.metadata.distributions():
        name = _dist_name(dist)
        if name:
            names.add(_canonical_name(name))
    return names


# --------------------------------------------------------------------------
# The declared dependency closure -- a reachability axis for triage, never a
# gate. See ``resolve_declared_closure`` for the authority and the failure
# direction; the annotation it feeds decides nothing.
# --------------------------------------------------------------------------

#: Traversal bounds. Distribution metadata is package-controlled input, so the
#: walk is capped in both breadth and depth. The numbers are far above any real
#: closure -- a scientific stack enumerates a few hundred distributions and the
#: deepest real chains run tens of nodes -- so a legitimate closure never trips
#: a cap, while hostile or looping metadata cannot drive an unbounded walk.
#: Exceeding either cap makes the WHOLE closure unknown, never a truncated one:
#: a partial closure silently mislabels everything it did not reach.
_CLOSURE_NODE_CAP = 2000
_CLOSURE_DEPTH_CAP = 32

#: A PEP 508 requirement's distribution name, anchored at the start of the
#: stripped requirement. Anchoring is the point: an unanchored search finds a
#: name inside a version specifier or a marker, which is how a hand-built
#: closure produced entries like ``cffi~`` and ``mdurl~``.
_REQUIREMENT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

#: Environment-marker tokens. ``extra`` has to be recognised as a *variable*
#: rather than as text, so quoted strings are one token and bare identifiers
#: are another; a substring test for ``extra ==`` cannot tell the two apart.
_MARKER_TOKEN_RE = re.compile(
    r"""(?P<str>'[^']*'|"[^"]*")
      | (?P<op>===|==|!=|<=|>=|~=|<|>|\(|\)|,)
      | (?P<name>[A-Za-z_][A-Za-z0-9_.]*)
      | (?P<ws>\s+)""",
    re.VERBOSE,
)


def _split_requirement_marker(text: str) -> tuple[str, str | None]:
    """Split a PEP 508 requirement at its marker separator, quote-aware.

    The separator is the first ``;`` **outside** a quoted string. A naive
    ``split(";")`` cuts inside a quoted marker value and hands the parser a
    fragment."""
    quote = None
    for index, char in enumerate(text):
        if quote is not None:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == ";":
            return text[:index], text[index + 1:]
    return text, None


def _tokenize_marker(marker: str) -> list[tuple[str, str]] | None:
    """Marker text -> ``(kind, text)`` tokens, or ``None`` if it does not
    tokenize. Whitespace is dropped, so adjacency is spacing-independent."""
    tokens: list[tuple[str, str]] = []
    position = 0
    while position < len(marker):
        match = _MARKER_TOKEN_RE.match(marker, position)
        if match is None:
            return None
        position = match.end()
        if match.lastgroup != "ws":
            tokens.append((match.lastgroup, match.group()))
    return tokens


def _marker_extra_disposition(marker: str) -> str:
    """How an environment marker bears on extras: ``included``,
    ``extras-gated``, ``unreadable`` or ``whole-closure-unknown``.

    Only an **equality** against the bare ``extra`` variable, in either operand
    order, gates a requirement on an extra. ``extra`` inside quotes is a value
    and means nothing here. Any other unquoted use of the variable is an
    expression whose truth this walk cannot decide, and deciding it wrongly
    would put a distribution in or out of the closure on a guess -- so it makes
    the whole closure unknown instead. Non-extras markers are included without
    evaluation: this is a triage axis, and a requirement excluded because it is
    Windows-only would read as out-of-closure on Linux, which is worse than
    including it."""
    tokens = _tokenize_marker(marker)
    if tokens is None:
        return "unreadable"
    for index, (kind, text) in enumerate(tokens):
        if kind != "name" or text != "extra":
            continue
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        after = tokens[index + 2] if index + 2 < len(tokens) else None
        preceding = tokens[index - 1] if index >= 1 else None
        before = tokens[index - 2] if index >= 2 else None
        if following == ("op", "==") and after is not None and after[0] == "str":
            return "extras-gated"
        if preceding == ("op", "==") and before is not None and before[0] == "str":
            return "extras-gated"
        return "whole-closure-unknown"
    return "included"


def _requirement_edge(raw: str) -> tuple[str, str | None]:
    """One ``Requires-Dist`` line -> ``(disposition, normalized name | None)``.

    Dispositions: ``include`` (follow the edge), ``skip`` (extras-gated, not
    part of the default closure), ``unreadable`` (the edge cannot be named, so
    neither it nor anything beyond it is known), ``whole-closure-unknown``.

    An unnameable edge takes the **unreadable** disposition rather than the
    absent one. The distinction decides what the un-reached distributions are
    called: an absent requirement is genuinely not in the closure, while an
    edge that could not be read might have led anywhere, so calling the
    remainder ``out-of-closure`` would assert something this walk never
    established."""
    requirement, marker = _split_requirement_marker(raw.strip())
    match = _REQUIREMENT_NAME_RE.match(requirement.strip())
    if match is None:
        return "unreadable", None
    if marker is not None:
        disposition = _marker_extra_disposition(marker)
        if disposition != "included":
            return ("skip" if disposition == "extras-gated" else disposition), None
    return "include", _canonical_name(match.group())


def _root_distributions(top_level: str) -> list[str] | None:
    """The installed distributions providing an importable top-level package,
    PEP 503-normalized, or ``None`` if the mapping cannot be read.

    ``packages_distributions()`` is the authority deliberately: it reports what
    is **installed**, which is the same world the audited leg reports on. A
    project file such as ``pyproject.toml`` describes what was *declared*, and
    a declared-versus-installed mismatch would silently reclassify real
    findings."""
    try:
        mapping = importlib.metadata.packages_distributions()
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return [_canonical_name(name) for name in mapping.get(top_level, ())]


def _distribution_requirements(name: str) -> list[str] | None:
    """One installed distribution's ``Requires-Dist`` lines, or ``None`` when
    its metadata cannot be read. Called only for names already known to be
    installed, so ``None`` always means unreadable, never absent."""
    try:
        dist = importlib.metadata.distribution(name)
        return list(dist.requires or ())
    except Exception:  # noqa: BLE001 -- package-controlled metadata; any read
        return None    # failure is UNKNOWN, never an absent requirement


def resolve_declared_closure(
    python_package: Path,
) -> tuple[frozenset[str], frozenset[str]] | None:
    """The distributions reachable from the project's own package, and the
    distributions whose reachability could not be decided.

    Returns ``(in_closure, unknown)`` as PEP 503-normalized names, or ``None``
    when the **whole** closure is unknown -- a traversal cap exceeded, an
    ``extra`` expression this walk will not guess at, or a root that does not
    resolve to exactly one installed distribution.

    **Authority**: the installed metadata graph, rooted at the distribution
    providing the top-level package the lockfile's ``python_package`` names.

    **Failure direction, and why it is the whole point**: every *walk* failure
    moves a distribution toward ``unknown``, never toward ``in-closure`` or
    ``out-of-closure``. The one systematic exception is not a failure: an edge
    gated on an optional extra is not descended -- installed extras are not
    recoverable from metadata -- so a distribution reached only through an
    extra annotates ``out-of-closure`` rather than ``unknown``. That is a
    deliberate policy, disclosed in ``python-security.md``, and it is why the
    label is worded as *not on the unconditional path*. The result feeds a *reachability annotation* on a
    report and gates nothing -- no exit code, no tier, no coverage count -- so
    being wrong costs triage order, not coverage. That tolerance exists only
    because the annotation decides nothing; if it ever gates what is reported,
    this walk is no longer safe to be this approximate."""
    discoverable = installed_distribution_names()
    roots = _root_distributions(python_package.name)
    if roots is None or len(roots) != 1:
        # Zero (or an ambiguous several) means the project's own package is not
        # identifiable in this environment, so nothing here can be partitioned.
        return None

    in_closure: set[str] = set()
    unknown_seeds: set[str] = set()
    remainder_unknown = False
    visited: set[str] = set()
    # A list plus a read index is the queue: breadth-first, no import.
    frontier: list[tuple[str, int]] = [(roots[0], 0)]
    head = 0
    while head < len(frontier):
        name, depth = frontier[head]
        head += 1
        if name in visited:
            continue          # the visited set is what terminates cycles
        visited.add(name)
        if len(visited) > _CLOSURE_NODE_CAP or depth > _CLOSURE_DEPTH_CAP:
            return None
        requirements = _distribution_requirements(name)
        if requirements is None:
            unknown_seeds.add(name)
            remainder_unknown = True
            continue
        in_closure.add(name)
        for raw in requirements:
            disposition, required = _requirement_edge(raw)
            if disposition == "whole-closure-unknown":
                return None
            if disposition == "unreadable":
                remainder_unknown = True
                continue
            if disposition == "skip":
                continue
            if required in discoverable:
                frontier.append((required, depth + 1))
            # An absent requirement terminates this branch contributing
            # nothing: it is not installed, so it is not in the audited set
            # either, and nothing downstream of it exists here to mislabel.

    if remainder_unknown:
        # An edge that could not be read might have reached anything the walk
        # did not, so the entire un-reached remainder is unknown rather than
        # out-of-closure. The reached set is still established and keeps its
        # in-closure answer.
        unknown = ((frozenset(discoverable) | frozenset(unknown_seeds))
                   - frozenset(in_closure))
    else:
        unknown = frozenset()
    return frozenset(in_closure), unknown


def conda_non_coverage(
    prefix: Path, python_dist_names: set[str], *,
    max_records: int = _CONDA_META_MAX_RECORDS,
    max_record_bytes: int = _CONDA_META_MAX_RECORD_BYTES,
) -> CondaScope:
    """Count -- and **only** count -- the conda-managed packages this leg did
    not audit.

    **Enumeration for reporting, never a lookup.** Not one of these names is
    queried against any advisory source; the count states what was *not*
    audited, so it can never be read as coverage. Conda / native advisory
    coverage is outside this module's declared scope.

    Bounded and fail-closed: ``conda-meta/*.json`` **only** (the directory also
    holds non-JSON ``history`` and ``state`` entries, on which an unguarded
    glob-plus-parse raises); a symlinked ``conda-meta`` is refused; the record
    count and each record's size are capped; and a malformed, oversized or
    unreadable record contributes **UNKNOWN** and is reported, never silently
    dropped."""
    try:
        meta = Path(prefix).resolve() / "conda-meta"
        if meta.is_symlink() or not meta.is_dir():
            return CondaScope(False, 0, 0, 0)
        records = sorted(meta.glob("*.json"))
    except OSError:
        return CondaScope(False, 0, 0, 0)
    if len(records) > max_records:
        # Over the bound: report the whole set UNKNOWN rather than parse it.
        return CondaScope(True, len(records), 0, len(records))
    names: set[str] = set()
    unknown = 0
    for record in records:
        try:
            if record.is_symlink() or not record.is_file():
                unknown += 1
                continue
            if record.stat().st_size > max_record_bytes:
                unknown += 1
                continue
            payload = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            unknown += 1
            continue
        name = payload.get("name") if isinstance(payload, dict) else None
        if not isinstance(name, str) or not name.strip():
            unknown += 1
            continue
        names.add(_canonical_name(name))
    conda_only = names - {_canonical_name(n) for n in python_dist_names}
    return CondaScope(True, len(records), len(conda_only), unknown)


#: The three reachability labels. They describe a *triage order*, never
#: coverage: a distribution labelled ``unknown`` here is still audited, still
#: reported, and still counted exactly as it was before the label existed.
_REACH_IN = "in-closure"
_REACH_OUT = "out-of-closure"
_REACH_UNKNOWN = "unknown"


def annotate_reachability(
    reported_name: str,
    closure: tuple[frozenset[str], frozenset[str]] | None,
) -> str:
    """Label one reported distribution against the declared closure.

    ``in_closure`` is consulted first, so a name in both sets reads
    ``in-closure``. The walk cannot produce that overlap today; fixing the
    order here means the answer does not depend on that staying true."""
    if closure is None:
        # A closure that could not be established says nothing about any
        # distribution, so no distribution is labelled as though it did.
        return _REACH_UNKNOWN
    in_closure, unknown = closure
    canonical = _canonical_name(reported_name)
    if canonical in in_closure:
        return _REACH_IN
    if canonical in unknown:
        return _REACH_UNKNOWN
    return _REACH_OUT


def _print_reachability(coverage: Coverage,
                        closure: tuple[frozenset[str], frozenset[str]] | None,
                        ) -> None:
    """Render the reachability partition and its per-distribution rows.

    Every vulnerable distribution the child reported gets a row, whatever its
    label. Omitting rows by label is the collapse this axis must not make: the
    leg would then be reporting a narrowed set while claiming the wide one."""
    rows = tuple((name, count, annotate_reachability(name, closure))
                 for name, count in coverage.vulnerable)
    inside = [row for row in rows if row[2] == _REACH_IN]
    print(f"[pip-audit] REACHABILITY: {coverage.vulnerabilities} "
          f"vulnerability(ies) across {len(rows)} distribution(s), of which "
          f"{sum(count for _n, count, _a in inside)} across {len(inside)} "
          "are in the declared dependency closure. TRIAGE AXIS ONLY -- it "
          "gates nothing (no exit code, no tier, no coverage count) and every "
          "reported distribution appears either way.")
    if closure is None:
        print("[pip-audit] the declared dependency closure could not be "
              "established, so every reported distribution is annotated "
              f"{_REACH_UNKNOWN} for reachability. The audited set, the "
              "findings and the exit code are unaffected.", file=sys.stderr)
    for name, count, annotation in rows:
        print(f"  [reachability] {annotation:<15} {name} -- {count} "
              "vulnerability(ies)")


def run_pip_audit_pass(repo_root: Path, *, allow_egress: bool,
                       passthrough_env: tuple[str, ...] = (),
                       python_package: Path | None = None) -> tuple[str, int]:
    """pip-audit over the active interpreter's Python distributions.

    **Declared scope.** This leg audits the Python distributions discoverable
    in the audited environment. It does **not** audit conda-managed native
    packages, system packages, or vendored / statically-linked libraries; the
    count of what it did not audit is reported as a number, not as a caveat.

    **Every blocking reason is reported, not the first.** Tool availability,
    egress disposition and the interpreter observation are evaluated
    independently and all printed; the tier is the **worst applicable** reason
    under the module's own precedence. An absent tool is DEGRADED (the exit
    table already assigns "a required tool was absent" to 20); egress off with
    the tool present is INCOMPLETE.

    **Network egress is OPT-IN** (Imp #5 / SR-5): unconfigured runs do NOT
    egress. Without ``--allow-network`` the lookup **does not run at all** --
    the pass returns before pip-audit is invoked, so it does not "run against
    its local cache", and a denied / offline / failed lookup is reported
    **unavailable, not clean**. ``--allow-network`` authorizes the *documented*
    service pinned in :func:`pip_audit_argv`, never an ambient one.

    **CLEAN requires zero UNKNOWN.** Findings dominate clean; degraded
    dominates both. A NO-MATCH-IN-PINNED-SOURCES count is reported alongside a
    clean result and never folded into it.

    **Reachability is a triage axis, not a second claim.** Given
    ``python_package`` the pass resolves the project's declared dependency
    closure and labels each vulnerable distribution ``in-closure`` /
    ``out-of-closure`` / ``unknown``. On an environment several times the size
    of the project's own closure -- the ordinary conda case -- that is the
    difference between a report that is read and one that is skimmed. Omitted,
    or unresolvable, or raising: every distribution is labelled ``unknown``,
    which is one fail-closed path rather than two. The label reaches no exit
    code, no tier and no coverage count."""
    print("\n[pip-audit] DECLARED SCOPE -- Python distributions discoverable "
          "in the audited environment. Conda-managed native packages, system "
          "packages and vendored / statically-linked libraries are NOT "
          "audited by this leg.")
    print(f"[pip-audit] OBSERVATION: interpreter {sys.executable} "
          f"(Python {sys.version_info.major}.{sys.version_info.minor}"
          f".{sys.version_info.micro}) -- recorded as an observation of the "
          "environment this run audited, not as an assertion that it matches "
          "any project record.")
    print(f"[pip-audit] {describe_child_env(passthrough_env)}")

    scope = conda_non_coverage(Path(sys.prefix), installed_distribution_names())
    if scope.applicable:
        print(f"[pip-audit] NOT AUDITED: {scope.conda_only} conda-managed "
              f"package(s) in this environment fall outside the declared scope "
              "and were NOT looked up in any advisory source (enumerated for "
              f"reporting only, never queried); {scope.unknown} conda record(s) "
              "could not be read and count as UNKNOWN.")
    else:
        print("[pip-audit] NOT AUDITED: no conda metadata under the "
              "interpreter prefix, so the conda non-coverage count does not "
              "apply here; the declared scope above still holds.")

    # Both blockers are evaluated INDEPENDENTLY and both are reported; the
    # early return on the first one is what made an egress-off run never
    # mention that the tool was absent. The egress disposition is evaluated
    # first **deliberately**: it is the lower tier, so a first-wins regression
    # is visible in the tier rather than masked by an ordering that happens to
    # find the worst reason first.
    blockers: list[tuple[str, int]] = []
    if not allow_egress:
        print("\n[pip-audit] network egress OFF (default). Re-run with "
              "--allow-network to enable the remote CVE lookup; package names "
              "+ versions (only) would then be sent to the pinned "
              "vulnerability service. The lookup did NOT run -- reporting "
              "UNAVAILABLE (incomplete coverage), not clean.", file=sys.stderr)
        blockers.append(("egress-off-unavailable", _AGG_INCOMPLETE))
    if shutil.which("pip-audit") is None and \
            importlib.util.find_spec("pip_audit") is None:
        print("\n[pip-audit] NOT INSTALLED -- the dependency CVE tool is "
              "absent, so this pass cannot run at all. A required tool that "
              "was absent is DEGRADED, not incomplete.", file=sys.stderr)
        blockers.append(("tool-absent", _AGG_DEGRADED))
    if blockers:
        print("\n[pip-audit] blocking reason(s): "
              + ", ".join(name for name, _ in blockers))
        return ("+".join(name for name, _ in blockers),
                max(tier for _, tier in blockers))

    observed_version = active_pip_audit_version()
    if observed_version != _PIP_AUDIT_SCHEMA_VERSION:
        seen = observed_version if observed_version is not None else "unreadable"
        print("\n[pip-audit] COVERAGE NOT ESTABLISHED -- the active "
              f"interpreter provides pip-audit {seen}, but this parser was "
              f"established against {_PIP_AUDIT_SCHEMA_VERSION}. The lookup "
              "will not run and this pass cannot return CLEAN.",
              file=sys.stderr)
        return "pip-audit:schema-version-unestablished", _AGG_INCOMPLETE
    print(f"[pip-audit] schema binding: active interpreter distribution "
          f"matches established pip-audit {_PIP_AUDIT_SCHEMA_VERSION}.")

    with tempfile.TemporaryDirectory(prefix="cairn-pip-audit-cache-") as cache:
        run = _run_tool(pip_audit_argv(cache_dir=Path(cache)),
                        label="pip-audit",
                        env=build_child_env(passthrough_env))
    if run.status == "tool-absent":
        return "tool-absent", _AGG_DEGRADED
    if run.status != "ran":
        return f"pip-audit:{run.status}", _AGG_DEGRADED
    if run.code not in (0, 1):
        # ONLY exit 1 is a valid vulnerability report (findings); any
        # other non-zero (usage / malformed-env / network/service error) is a
        # tool failure -> DEGRADED, never reported as vulnerabilities.
        return "pip-audit:error", _AGG_DEGRADED

    closure = None
    if python_package is not None:
        try:
            closure = resolve_declared_closure(python_package)
        except Exception:  # noqa: BLE001 -- an annotation that can fail the leg
            closure = None  # is worse than no annotation; this is the SAME
            # fail-closed path a None return takes, never a second one.
    coverage = classify_pip_audit_output(run.stdout, closure=closure)
    builds = survey_local_builds()
    unknown_total = coverage.unknown + builds.unknown + scope.unknown
    print(f"\n[pip-audit] coverage over the {len(coverage.names)} "
          f"distribution(s) THE TOOL ITSELF REPORTED: {_DISPOSITION_SCANNED} "
          f"{coverage.scanned}, VULNERABILITIES {coverage.vulnerabilities}, "
          f"{_DISPOSITION_UNKNOWN} {unknown_total} "
          f"(sources queried: {', '.join(_PINNED_ADVISORY_SOURCES)} -- accepted "
          "non-coverage, NOT evidence of safety).")
    print(f"[pip-audit] {_DISPOSITION_NO_MATCH}: {_NO_MATCH_NOT_OBSERVABLE}.")
    _print_reachability(coverage, closure)
    if not coverage.established:
        print(f"[pip-audit] COVERAGE NOT ESTABLISHED -- {coverage.note}",
              file=sys.stderr)
    print(f"[pip-audit] locally-built distributions (editable or VCS): "
          f"{builds.residual}"
          + (f" ({', '.join(builds.residual_names)})" if builds.residual_names
             else "")
          + f"; {builds.unknown} unreadable metadata record(s) count as UNKNOWN."
          " No residual baseline is stored: a baseline derived from one mutable"
          " local environment would make an unrepresentative classification"
          " look like a portable security fact.")

    if coverage.vulnerabilities:
        if run.code == 0:
            print("[pip-audit] EXIT/REPORT CONTRADICTION -- exit 0 accompanied "
                  "a structured report containing vulnerabilities; the report "
                  "is authoritative for the positive finding.", file=sys.stderr)
        return "pip-audit:findings", _AGG_FINDINGS
    if run.code == 1:
        print("[pip-audit] EXIT/REPORT CONTRADICTION -- exit 1 reported "
              "findings but the established structured report contains none; "
              "refusing to classify contradictory evidence.", file=sys.stderr)
        return "pip-audit:contradictory-report", _AGG_DEGRADED
    if not coverage.established or unknown_total:
        return "pip-audit:coverage-unknown", _AGG_INCOMPLETE
    return "pip-audit:clean", _AGG_CLEAN


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------

def aggregate_tier(tiers: list[int]) -> int:
    """The aggregate is the **worst** tier any pass contributed.

    Precedence is degraded > findings > incomplete > clean, which -- because
    the constants ascend 0 < 5 < 10 < 20 -- is exactly ``max``. Extracted from
    ``main`` so the precedence half of the "aggregate space is unchanged" fence
    is checkable by a test rather than promised: swapping ``max`` for ``min``,
    or for last-tier-wins, changes **no constant** and would otherwise pass
    unnoticed."""
    return max([_AGG_CLEAN, *tiers])


def _banner(text: str) -> None:
    print(f"\n{'=' * (len(text) + 8)}\n=== {text} ===\n{'=' * (len(text) + 8)}")


def parse_pass_env(args: list[str]) -> tuple[str, ...]:
    """Parse ``--pass-env NAME`` / ``--pass-env=NAME`` (repeatable).

    The **only** way a variable outside the closed allowlist reaches a security
    tool. It is an argv decision, taken by the operator, and every name is
    printed in the report -- inheritance is never silent."""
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
        pkg = validate_python_package(_REPO_ROOT, lock)
    except AuditDegraded as exc:
        print(f"\n[preflight] DEGRADED -- {exc}", file=sys.stderr)
        _banner("summary")
        print("preflight: DEGRADED (fail-closed; no passes ran)")
        return _AGG_DEGRADED
    statuses.append(("preflight", "ok"))
    print(f"\n[preflight] OK -- apparatus verified against the lockfile; "
          f"python_package = {pkg.relative_to(_REPO_ROOT.resolve())}")

    for label, fn in (
        ("injection", lambda: run_injection_pass(_REPO_ROOT, lock)),
        ("bandit", lambda: run_bandit_pass(pkg, _REPO_ROOT)),
        ("adopted-exec", lambda: run_adopted_executable_gate(_REPO_ROOT, lock)),
        ("pip-audit", lambda: run_pip_audit_pass(
            _REPO_ROOT, allow_egress=allow_egress,
            passthrough_env=passthrough_env, python_package=pkg)),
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


if __name__ == "__main__":
    raise SystemExit(main())
