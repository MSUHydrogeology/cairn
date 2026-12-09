# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The handoff lock: one handoff at a time, held by a live process.

``HandoffLock`` writes a lock file under ``dev/.cairn/`` (or at a path the
caller names, with a mode it names) with the holder's process id and a lease,
renews it while the work runs and releases it at the end. The Meter's ledger
lock is one too.

Promises:
- Refuse a second handoff while a live holder keeps the lock, even past the
  lease time.
- Refuse to write the lock through a link.
- Release the lock when the handoff ends, and never remove a lock that another
  holder has since made at the same path.
- Reclaim a lock held on another host only when the caller names a
  ``foreign_after`` time and the lease is older than it; a live holder on this
  host is never taken over.
"""

from __future__ import annotations

import json
import os
import socket
import time
from pathlib import Path
from typing import Optional


#: A handoff lease is considered *expired* after this many seconds without a
#: heartbeat refresh.  Expiry alone never reclaims a lock -- it is one of two
#: conditions; the other is affirmative proof the holder is dead.
_HANDOFF_LEASE_SECONDS = 900


def _windows_pid_alive(pid: int) -> bool:
    """Whether ``pid`` is a running process, asked of Windows directly.

    ``os.kill(pid, 0)`` cannot answer this on Windows: signal 0 is read as
    ``CTRL_C_EVENT``, and the call returns normally for a live and a dead pid
    alike, so a dead holder would never be proved dead.  Windows reports a pid
    that does not exist as error 87 (``ERROR_INVALID_PARAMETER``) from
    ``OpenProcess``; that is the only proof of death here, plus a process that
    has exited (an exit code other than 259, ``STILL_ACTIVE``) while some
    handle to it stays open.  Access denied (5, so the process exists), any
    other error and a pid Windows cannot represent read as *alive*, so
    uncertainty never licenses a steal.
    """
    if not 0 < pid <= 0xFFFFFFFF:
        return True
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
        return True
    # 0x1000 is PROCESS_QUERY_LIMITED_INFORMATION, the least access that reads
    # the exit code.
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return C.get_last_error() != 87
    try:
        code = W.DWORD()
        if not kernel.GetExitCodeProcess(handle, C.pointer(code)):
            return True
        return code.value == 259
    finally:
        kernel.CloseHandle(handle)


def _pid_alive(pid: int) -> bool:
    """Best-effort host-local liveness check.

    On POSIX, ``os.kill(pid, 0)`` raising ``ProcessLookupError`` is the only
    affirmative proof of death.  ``PermissionError`` (exists, not ours) and any
    other error are treated as *alive* -- the conservative choice, so
    uncertainty never licenses a steal.  Windows asks ``_windows_pid_alive``
    instead.  This is host-local only: a pid from another host says nothing,
    which is why cross-host locks are never reclaimed automatically.
    """
    if os.name == "nt":
        return _windows_pid_alive(pid)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (OSError, OverflowError, ValueError):
        # PermissionError (exists, not ours) or an unrepresentable pid: treat as
        # alive so uncertainty never licenses a steal.
        return True
    return True


class HandoffLock:
    """A fail-closed, single-owner lock for the destructive full-handoff path.

    A local atomic lockfile -- the only
    race-free mutual-exclusion primitive (an intents-log read carries a TOCTOU
    race).  The stale-lock escape is **not age-only**: a held lock is
    reclaimed *only* when the lease has expired **and** the holder is provably
    dead (same host, pid gone).  Cross-host locks, live holders, and fresh
    leases all **fail closed**; a genuinely stuck lock needs manual cleanup.

    Used as a context manager so the lockfile is removed on **both clean exit
    and unexpected exception**. *path* (default: ``handoff.lock`` in the state
    folder), *mode* and *foreign_after* (seconds; a lease older than that is
    reclaimed even from another host, never from a live holder on this one)
    let another caller, such as the Meter's ledger lock, use the same rules.
    """

    def __init__(self, root: Path, agent: str, *, path: Optional[Path] = None,
                 mode: int = 0o644, foreign_after: Optional[float] = None) -> None:
        self.path = _state_dir(root) / "handoff.lock" if path is None else Path(path)
        self.agent = agent
        self._root = root
        self._mode = mode
        self._foreign_after = foreign_after
        self._fd: Optional[int] = None

    def _payload(self) -> dict:
        now = time.time()
        return {
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "agent": self.agent,
            "acquired_at": now,
            "heartbeat_at": now,
        }

    def acquire(self) -> "HandoffLock":
        # a linked dev/ or dev/.cairn would put the lock (and the folder) elsewhere
        _assert_not_linked(self.path, self._root)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._fd = os.open(
                self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, self._mode
            )
        except FileExistsError:
            self._reclaim_or_refuse()
        payload = json.dumps(self._payload()).encode("utf-8")
        try:
            if os.write(self._fd, payload) != len(payload):
                raise OSError("short write to the lock file")
        except OSError:
            os.close(self._fd)
            self._fd = None
            try:
                self.path.unlink()  # no empty lock is left behind
            except OSError:
                pass
            raise
        return self

    def _reclaim_or_refuse(self) -> None:
        try:
            existing = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            existing = {}
        holder_pid = existing.get("pid")
        holder_host = existing.get("host")
        agent = existing.get("agent", "?")
        try:
            if "heartbeat_at" in existing:
                heartbeat = float(existing["heartbeat_at"] or 0)
            else:  # a lock still being written, or unreadable: its age is the file's
                heartbeat = self.path.stat().st_mtime
        except (OSError, TypeError, ValueError):
            heartbeat = time.time()
        age = time.time() - heartbeat

        same_host = holder_host == socket.gethostname()
        lease_expired = age > _HANDOFF_LEASE_SECONDS
        provably_dead = (
            same_host and isinstance(holder_pid, int)
            and not _pid_alive(holder_pid)
        )
        foreign_expired = (
            not same_host and self._foreign_after is not None
            and age > self._foreign_after
        )

        if (provably_dead and lease_expired) or foreign_expired:
            # The only sanctioned reclaim: proof of death AND an expired lease.
            _warn(
                f"reclaiming a stale handoff lock (pid {encode_display(str(holder_pid))} on "
                f"{encode_display(str(holder_host))}, agent "
                f"{encode_display(str(agent))}, lease expired)."
            )
            try:
                self.path.unlink()
            except OSError:
                pass
            self._fd = os.open(
                self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, self._mode
            )
            return

        raise LockHeld(
            f"a full handoff is already in progress (agent "
            f"{encode_display(str(agent))}, pid {encode_display(str(holder_pid))} on "
            f"{encode_display(str(holder_host))}) -- refusing a concurrent handoff to "
            "protect the single-owner roadmap-scrub invariant. If you are "
            f"certain the holder is dead, remove {encode_display_path(self.path)} manually and retry."
        )

    def heartbeat(self) -> None:
        """Refresh the lease so a long-running handoff is not deemed stale.

        Written through the descriptor the lock opened exclusively, not through
        the path, so a link put at the path afterwards cannot redirect it."""
        if self._fd is not None:
            os.lseek(self._fd, 0, os.SEEK_SET)
            os.ftruncate(self._fd, 0)
            os.write(self._fd, json.dumps(self._payload()).encode("utf-8"))

    def release(self) -> None:
        """Close the lock and remove the file only if it is still the one this lock made."""
        if self._fd is not None:
            try:
                held = os.fstat(self._fd)
            except OSError:
                held = None
            try:
                os.close(self._fd)
            finally:
                self._fd = None
            try:
                if held is not None and os.path.samestat(held, os.lstat(self.path)):
                    self.path.unlink()
            except OSError:
                pass

    def __enter__(self) -> "HandoffLock":
        return self.acquire()

    def __exit__(self, *exc_info) -> bool:
        self.release()  # released on clean exit AND exception
        return False


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .contained import _assert_not_linked  # noqa: E402
from .encoder import encode_display, encode_display_path  # noqa: E402
from .shared import LifecycleError, LockHeld, _state_dir, _warn  # noqa: E402
