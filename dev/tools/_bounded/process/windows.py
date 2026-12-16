# SPDX-License-Identifier: MIT
"""Bound pipe capture for a Windows job or its enrolled worker."""
from __future__ import annotations

import subprocess
import threading
import time
from contextlib import nullcontext

from .supervision import CLEANUP_SECONDS, ProcessError, ProcessResult
from .jobs import WindowsJob


class _Collector:
    def __init__(self, stream, cap: int | None):
        self.stream = stream
        self.cap = cap
        self.data = bytearray()
        self.overflow = threading.Event()
        self.done = threading.Event()
        self.error = threading.Event()

    def drain(self) -> None:
        try:
            while True:
                try:
                    part = self.stream.read1(65536)
                except OSError:
                    self.error.set()
                    return
                if not part:
                    return
                if self.cap is not None and len(self.data) + len(part) > self.cap:
                    self.overflow.set()
                    return
                self.data.extend(part)
        finally:
            self.done.set()


class _StreamWriter:
    def __init__(self, stream, data: bytes):
        self.stream = stream
        self.data = data
        self.sent = 0
        self.done = threading.Event()
        self.error = threading.Event()

    def transmit(self) -> None:
        try:
            while self.sent < len(self.data):
                end = min(len(self.data), self.sent + 65536)
                written = self.stream.write(self.data[self.sent:end])
                if not written:
                    self.error.set()
                    return
                self.sent += written
            self.stream.flush()
        except (OSError, ValueError):
            self.error.set()
        finally:
            try:
                self.stream.close()
            except OSError:
                self.error.set()
            self.done.set()


def _join_until(threads: tuple[threading.Thread, ...], deadline: float) -> bool:
    for thread in threads:
        thread.join(max(0.0, deadline - time.monotonic()))
    return all(not thread.is_alive() for thread in threads)


def capture(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data=None,
            *, cancelled=None, observe_child=None, stderr_mode=subprocess.PIPE,
            enrolled=False) -> ProcessResult:
    """Promises:
    - Capture the requested streams under the caller's time and byte limits.
    - Stop the command and join owned threads even after cancellation.
    - Fail on incomplete input or cleanup, overflow or timeout. An enrolled
      worker's job remains owned by its enclosing protocol.
    """
    if cancelled is not None and cancelled():
        return ProcessResult("failed", None, b"", "cancelled")
    with nullcontext() if enrolled else WindowsJob() as job:
        launch = subprocess.Popen if job is None else job.launch
        try:
            child = launch(argv, cwd=cwd, env=env,
                           stdin=subprocess.PIPE if input_data is not None else subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=stderr_mode,
                           shell=False, close_fds=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except OSError:
            raise ProcessError("start-failed") from None
        streams = {}
        threads = []
        reason = None
        try:
            out = _Collector(child.stdout, stdout_limit)
            readers = [out]
            if child.stderr is not None:
                readers.append(_Collector(child.stderr, stderr_limit))
            streams.update((reader.stream, reader.drain) for reader in readers)
            writer = None
            if input_data is not None:
                writer = _StreamWriter(child.stdin, input_data)
                streams[child.stdin] = writer.transmit
            for target in streams.values():
                thread = threading.Thread(target=target, daemon=True)
                threads.append(thread)
                thread.start()
            deadline = time.monotonic() + timeout if timeout is not None else float("inf")
            while child.poll() is None or (writer and not writer.done.is_set()):
                if cancelled is not None and cancelled():
                    reason = "cancelled"
                elif time.monotonic() >= deadline:
                    reason = "timeout"
                elif any(reader.overflow.is_set() for reader in readers):
                    reason = "overflow"
                elif any(reader.error.is_set() for reader in readers) or (writer and writer.error.is_set()):
                    reason = "process-or-cleanup-incomplete"
                else:
                    time.sleep(0.02)
                    continue
                break
        finally:
            deadline = time.monotonic() + CLEANUP_SECONDS
            try:
                if job is not None and not job.stop(deadline):
                    reason = "process-or-cleanup-incomplete"
            finally:
                try:
                    if child.poll() is None:
                        child.kill()
                    child.wait(timeout=max(0.0, deadline - time.monotonic()))
                except (OSError, subprocess.TimeoutExpired):
                    reason = "process-or-cleanup-incomplete"
                finally:
                    started = tuple(t for t in threads if t.ident is not None)
                    if not _join_until(started, deadline):
                        reason = "process-or-cleanup-incomplete"
                    owned = {stream for stream, t in zip(streams, threads) if t.is_alive()}
                    for stream in (child.stdin, child.stdout, child.stderr):
                        if stream is not None and stream not in owned and not stream.closed:
                            stream.close()
        if (any(reader.error.is_set() or not reader.done.is_set() for reader in readers)
                or (writer and (writer.error.is_set() or not writer.done.is_set()
                                or writer.sent != len(input_data)))):
            reason = reason or "process-or-cleanup-incomplete"
        if any(reader.overflow.is_set() for reader in readers):
            reason = reason or "overflow"
        if reason:
            return ProcessResult("failed", child.returncode, b"", reason)
        return ProcessResult("completed", child.returncode, bytes(out.data),
                             stderr=bytes(readers[1].data) if len(readers) == 2 else b"")
