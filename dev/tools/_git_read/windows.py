# SPDX-License-Identifier: MIT
"""Windows process capture for the Git reader: the worker that rebuilds this
package from checked bytes in a child Python and runs Git under a Windows Job.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
import sys
import threading
import time

from . import (
    CLEANUP_SECONDS, GitReadError, HELPER_MAX_BYTES, ORIGIN_CONFIG_MAX_BYTES,
    ReadResult, STDERR_MAX_BYTES, _HOOK_INDEX_READS, _MAX_REQUEST_BYTES, _Snapshot,
)
from . import __cairn_sources__, __cairn_startup_source__
from . import paths, reads, hook_index


_WORKER_REASONS = frozenset({
    "argument-size-limit", "executable-changed-before-launch",
    "executable-changed-during-read", "executable-identity-changed",
    "executable-not-executable", "executable-not-regular", "executable-open-failed",
    "executable-path-changed", "executable-size-limit", "executable-unavailable",
    "worker-source-unavailable",
    "file-changed-during-read", "file-identity-changed", "file-open-failed",
    "file-size-changed", "file-size-limit", "filter-config-unparseable",
    "filter-name-unrepresentable", "forbidden-read-option",
    "git-inside-inspected-repository", "git-start-failed",
    "git-version-below-read-floor", "git-version-unavailable",
    "blob-batch-failed", "blob-batch-input-invalid", "blob-batch-reply-invalid",
    "blob-digest-mismatch", "git-not-found",
    "invalid-blob-id",
    "hook-index-cleanup-incomplete",
    "hook-index-format-invalid", "hook-index-locator-invalid",
    "hook-index-locator-outside-admin", "hook-index-repository-changed",
    "hook-index-repository-unavailable", "hook-index-snapshot-changed",
    "hook-index-snapshot-mismatch", "hook-index-snapshot-write-failed",
    "invalid-path", "invalid-path-environment",
    "invalid-read-argument", "invalid-read-budget", "linked-path-component",
    "linked-path-unavailable", "neutral-working-directory-changed",
    "neutral-working-directory-unavailable", "nondirectory-path-parent",
    "not-regular-file", "origin-config-input-invalid", "origin-config-roots-invalid",
    "path-component-unavailable", "path-depth-limit", "path-not-absolute",
    "process-observation-failed", "process-observation-invalid",
    "process-or-cleanup-incomplete", "repository-marker-unreadable",
    "safe-process-supervision-unavailable", "target-path-unavailable",
    "unsupported-hook-index-read", "unsupported-read-form",
    "windows-job-api-unavailable",
    "windows-job-create-failed", "windows-job-install-failed",
    "windows-worker-abi-unavailable", "worker-interpreter-changed",
    "worker-load-failed", "worker-reply-failed", "worker-request-invalid",
    "worker-request-size-limit", "worker-run-failed", "worker-source-mismatch",
    "worker-start-failed",
})


def _worker_reason(value: object) -> str:
    if isinstance(value, str) and value in _WORKER_REASONS:
        return value
    return "worker-incomplete"


_WINDOWS_JOB_HANDLE = None


def _worker_job() -> None:
    """Install the existing kill-on-close Windows Job pattern in this worker."""
    global _WINDOWS_JOB_HANDLE
    if os.name != "nt":
        return
    import ctypes as C
    from ctypes import wintypes as W
    if C.sizeof(C.c_void_p) != 8:
        raise GitReadError("windows-worker-abi-unavailable")

    class BASIC(C.Structure):
        _fields_ = [("process_time", C.c_int64), ("job_time", C.c_int64),
                    ("flags", W.DWORD), ("minimum", C.c_size_t),
                    ("maximum", C.c_size_t), ("processes", W.DWORD),
                    ("affinity", C.c_size_t), ("priority", W.DWORD),
                    ("scheduling", W.DWORD)]

    class IO(C.Structure):
        _fields_ = [(name, C.c_uint64) for name in
                    ("read_ops", "write_ops", "other_ops", "read_bytes",
                     "write_bytes", "other_bytes")]

    class EXTENDED(C.Structure):
        _fields_ = [("basic", BASIC), ("io", IO), ("process_memory", C.c_size_t),
                    ("job_memory", C.c_size_t), ("peak_process_memory", C.c_size_t),
                    ("peak_job_memory", C.c_size_t)]

    if C.sizeof(BASIC) != 64 or C.sizeof(EXTENDED) != 144:
        raise GitReadError("windows-worker-abi-unavailable")
    try:
        kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        kernel.CreateJobObjectW.argtypes = [C.c_void_p, W.LPCWSTR]
        kernel.CreateJobObjectW.restype = C.c_void_p
        kernel.SetInformationJobObject.argtypes = [C.c_void_p, C.c_int, C.c_void_p, W.DWORD]
        kernel.SetInformationJobObject.restype = W.BOOL
        kernel.AssignProcessToJobObject.argtypes = [C.c_void_p, C.c_void_p]
        kernel.AssignProcessToJobObject.restype = W.BOOL
        kernel.GetCurrentProcess.argtypes = []
        kernel.GetCurrentProcess.restype = C.c_void_p
        kernel.CloseHandle.argtypes = [C.c_void_p]
        kernel.CloseHandle.restype = W.BOOL
    except (AttributeError, OSError):
        raise GitReadError("windows-job-api-unavailable") from None
    handle = kernel.CreateJobObjectW(None, None)
    if not handle:
        raise GitReadError("windows-job-create-failed")
    limits = EXTENDED()
    limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if (not kernel.SetInformationJobObject(handle, 9, C.byref(limits), C.sizeof(limits))
            or not kernel.AssignProcessToJobObject(handle, kernel.GetCurrentProcess())):
        kernel.CloseHandle(handle)
        raise GitReadError("windows-job-install-failed")
    _WINDOWS_JOB_HANDLE = (kernel, handle)


_WINDOWS_BOOTSTRAP = r'''
import base64, hashlib, json, sys, types
stage = "worker-request-invalid"
raw = sys.stdin.buffer.read(2097153)
if len(raw) > 2097152:
    sys.stdout.buffer.write(b"{\"state\":\"failed\",\"returncode\":null,\"stdout\":\"\",\"reason\":\"worker-request-invalid\"}")
    raise SystemExit(2)
try:
    request = json.loads(raw.decode("ascii"))
    startup = base64.b64decode(request["startup"], validate=True)
    files = {name: base64.b64decode(data, validate=True)
             for name, data in request["files"].items()}
    stage = "worker-source-mismatch"
    if hashlib.sha256(startup).hexdigest() != request["startup_pin"]:
        raise ValueError
    if set(files) != set(request["pins"]) or any(
            hashlib.sha256(data).hexdigest() != request["pins"][name]
            for name, data in files.items()):
        raise ValueError
    stage = "worker-load-failed"
    helper = types.ModuleType("_cairn_verified_startup_worker")
    helper.__file__ = "tool_startup.py"
    exec(compile(startup, "<verified tool_startup buffer>", "exec", dont_inherit=True),
         helper.__dict__)
    package = helper.load_source_package(
        "_cairn_verified_git_read_worker", "<verified git_read buffer>", files,
        pins=request["pins"], startup_source=startup)
    stage = "worker-run-failed"
    result = package.windows._windows_worker_run(request)
    stage = "worker-reply-failed"
    message = {"state": result.state, "returncode": result.returncode,
               "stdout": base64.b64encode(result.stdout).decode("ascii")}
    if result.state != "completed" and isinstance(result.reason, str):
        message["reason"] = result.reason
    sys.stdout.buffer.write(json.dumps(message, separators=(",", ":")).encode("ascii"))
    sys.stdout.buffer.flush()
except BaseException:
    failure = {"state": "failed", "returncode": None, "stdout": "", "reason": stage}
    sys.stdout.buffer.write(json.dumps(failure, separators=(",", ":")).encode("ascii"))
    sys.stdout.buffer.flush()
    raise SystemExit(2)
'''


class _Collector:
    def __init__(self, stream, cap: int):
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
                    part = self.stream.read(65536)
                except OSError:
                    self.error.set()
                    return
                if not part:
                    return
                if len(self.data) + len(part) > self.cap:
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


def _worker_reply_result(raw: bytes, stdout_limit: int,
                         worker_returncode: int | None) -> ReadResult:
    try:
        reply = json.loads(raw.decode("ascii"))
        data = base64.b64decode(reply["stdout"], validate=True)
        if len(data) > stdout_limit:
            raise ValueError
        if reply["state"] != "completed":
            return ReadResult("failed", reply.get("returncode"), b"",
                              _worker_reason(reply.get("reason")))
        return ReadResult("completed", reply.get("returncode"), data)
    except (ValueError, UnicodeError, KeyError, json.JSONDecodeError):
        return ReadResult("failed", worker_returncode, b"", "worker-incomplete")


def capture_windows_git(argv: list[str], env: dict[str, str], cwd: str,
                         timeout: float, stdout_limit: int, stderr_limit: int,
                         snapshot: _Snapshot, target: str,
                         input_data: bytes | None = None,
                         exclusions: tuple[str, ...] | None = None,
                         hook_index_snapshot: _Snapshot | None = None,
                         operation: str | None = None) -> ReadResult:
    # The worker gets the bytes the package was loaded from and the startup
    # helper bytes its caller supplied. The digests detect damage on the pipe.
    """Promises:
    - Run a read-only Git form in a worker that rebuilds this package from the
      checked bytes it was loaded from, and return its ``ReadResult``.
    - Raise ``GitReadError`` before starting the worker when the package was
      loaded without the startup helper's bytes.
    - Raise ``GitReadError`` before starting the worker for a malformed blob-batch
      or origin-config input, an oversized request, or an interpreter or snapshot
      that changed.
    """
    startup = __cairn_startup_source__
    if (not isinstance(startup, bytes) or not startup or len(startup) > HELPER_MAX_BYTES
            or any(len(data) > HELPER_MAX_BYTES for data in __cairn_sources__.values())):
        raise GitReadError("worker-source-unavailable")
    if exclusions is None:
        exclusions = paths.worktree_exclusions(target)
    request = {
        "startup": base64.b64encode(startup).decode("ascii"),
        "startup_pin": hashlib.sha256(startup).hexdigest(),
        "files": {name: base64.b64encode(data).decode("ascii")
                  for name, data in __cairn_sources__.items()},
        "pins": {name: hashlib.sha256(data).hexdigest()
                 for name, data in __cairn_sources__.items()},
        "operation": (operation if operation is not None else
                       "origin-config" if input_data is not None else
                       "hook-index" if hook_index_snapshot is not None else "read"),
        "env": env, "cwd": cwd, "timeout": timeout,
        "stdout_limit": stdout_limit, "stderr_limit": stderr_limit,
        "target": target, "exclusions": list(exclusions),
        "snapshot": [snapshot.lexical, snapshot.resolved, list(snapshot.identity),
                     snapshot.size, snapshot.mtime_ns, snapshot.ctime_ns,
                     snapshot.mode, snapshot.digest],
    }
    if operation == "blob-batch":
        if (input_data is None or argv[-1] not in ("--batch", "--batch-check")
                or not reads._blob_batch_input_valid(input_data)):
            raise GitReadError("blob-batch-input-invalid")
        request["batch"] = "check" if argv[-1] == "--batch-check" else "batch"
        request["input_data"] = base64.b64encode(input_data).decode("ascii")
    elif input_data is None and hook_index_snapshot is None:
        request["argv"] = argv
    elif hook_index_snapshot is not None and input_data is None:
        start = next(i for i, item in enumerate(argv) if item in ("diff", "ls-files"))
        # ``diff`` carries two inserted safety flags; ``ls-files`` carries none.
        request["args"] = [argv[start], *argv[start + (3 if argv[start] == "diff" else 1):]]
        request["hook_index_snapshot"] = [
            hook_index_snapshot.lexical, hook_index_snapshot.resolved,
            list(hook_index_snapshot.identity), hook_index_snapshot.size,
            hook_index_snapshot.mtime_ns, hook_index_snapshot.ctime_ns,
            hook_index_snapshot.mode, hook_index_snapshot.digest,
        ]
    else:
        if len(input_data) > ORIGIN_CONFIG_MAX_BYTES or b"\0" in input_data:
            raise GitReadError("origin-config-input-invalid")
        request["input_data"] = base64.b64encode(input_data).decode("ascii")
    payload = json.dumps(request, ensure_ascii=True, separators=(",", ":")).encode("ascii")
    if len(payload) > _MAX_REQUEST_BYTES:
        raise GitReadError("worker-request-size-limit")
    interpreter = os.path.realpath(sys.executable, strict=True)
    snapshot = paths.snapshot_executable(interpreter)
    paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("worker-interpreter-changed")
    worker_env = {"PATH": "", "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    system_root = env.get("SystemRoot")
    if system_root:
        worker_env["SystemRoot"] = system_root
        worker_env["WINDIR"] = system_root
    reply_limit = ((stdout_limit + 2) // 3) * 4 + 4096
    worker = None
    out_collector = None
    err_collector = None
    writer = None
    out_thread = None
    err_thread = None
    writer_thread = None
    started_threads: list[threading.Thread] = []
    failed = False
    cleanup_failed = False
    cleanup_error: BaseException | None = None
    supervision_completed = False
    active_exception = False
    candidate: ReadResult | None = None
    try:
        try:
            worker = subprocess.Popen(
                [snapshot.resolved, "-I", "-S", "-B", "-c", _WINDOWS_BOOTSTRAP],
                cwd=cwd, env=worker_env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, shell=False, close_fds=True)
        except OSError:
            raise GitReadError("worker-start-failed") from None
        if worker.stdin is None or worker.stdout is None or worker.stderr is None:
            failed = True
        else:
            out_collector = _Collector(worker.stdout, reply_limit)
            err_collector = _Collector(worker.stderr, STDERR_MAX_BYTES)
            out_thread = threading.Thread(target=out_collector.drain, daemon=True)
            err_thread = threading.Thread(target=err_collector.drain, daemon=True)
            writer = _StreamWriter(worker.stdin, payload)
            writer_thread = threading.Thread(target=writer.transmit, daemon=True)

            def start_owned(thread: threading.Thread) -> None:
                try:
                    thread.start()
                except BaseException:
                    if thread.ident is not None or thread.is_alive():
                        started_threads.append(thread)
                    raise
                started_threads.append(thread)

            start_owned(out_thread)
            start_owned(err_thread)
            start_owned(writer_thread)
            deadline = time.monotonic() + timeout
            while worker.poll() is None or writer_thread.is_alive():
                if (time.monotonic() >= deadline or out_collector.overflow.is_set()
                        or err_collector.overflow.is_set() or writer.error.is_set()):
                    failed = True
                    try:
                        worker.kill()
                    except OSError:
                        cleanup_failed = True
                    break
                time.sleep(0.02)
        supervision_completed = True
    finally:
        active_exception = sys.exc_info()[0] is not None
        if worker is not None:
            cleanup_deadline = time.monotonic() + CLEANUP_SECONDS

            def cleanup_call(operation) -> object | None:
                nonlocal cleanup_failed, cleanup_error
                try:
                    return operation()
                except BaseException as exc:
                    cleanup_failed = True
                    if cleanup_error is None:
                        cleanup_error = exc
                    return None

            if cleanup_call(worker.poll) is None:
                cleanup_call(worker.kill)
            try:
                worker.wait(timeout=max(0.0, cleanup_deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                cleanup_failed = True
                cleanup_call(worker.kill)
                try:
                    worker.wait(timeout=max(0.0, cleanup_deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    cleanup_failed = True
                except BaseException as exc:
                    cleanup_failed = True
                    if cleanup_error is None:
                        cleanup_error = exc
            except BaseException as exc:
                cleanup_failed = True
                if cleanup_error is None:
                    cleanup_error = exc

            for thread in started_threads:
                remaining = max(0.0, cleanup_deadline - time.monotonic())
                cleanup_call(lambda thread=thread: thread.join(remaining))
            for thread in started_threads:
                alive = cleanup_call(thread.is_alive)
                if alive is not False:
                    cleanup_failed = True

            def close_if_unused(stream, thread: threading.Thread | None) -> None:
                if stream is None:
                    return
                if thread is not None and cleanup_call(thread.is_alive) is not False:
                    return
                if not stream.closed:
                    cleanup_call(stream.close)

            close_if_unused(worker.stdin, writer_thread)
            close_if_unused(worker.stdout, out_thread)
            close_if_unused(worker.stderr, err_thread)

            if cleanup_call(worker.poll) is None:
                cleanup_failed = True
            if not supervision_completed and not active_exception:
                cleanup_failed = True

            if not active_exception:
                if (writer_thread is not None and writer is not None
                        and (writer_thread.is_alive() or not writer.done.is_set()
                             or writer.sent != len(payload))):
                    failed = True
                if (out_collector is None or err_collector is None
                        or out_thread is None or err_thread is None
                        or out_thread.is_alive() or err_thread.is_alive()
                        or not out_collector.done.is_set() or not err_collector.done.is_set()):
                    failed = True
                if ((out_collector is not None and out_collector.error.is_set())
                        or (err_collector is not None and err_collector.error.is_set())):
                    failed = True
                if cleanup_failed:
                    failed = True
                if (failed or out_collector is None or err_collector is None
                        or out_collector.overflow.is_set() or err_collector.overflow.is_set()):
                    candidate = ReadResult("failed", worker.returncode, b"", "worker-incomplete")
                else:
                    candidate = _worker_reply_result(
                        bytes(out_collector.data), stdout_limit, worker.returncode)

    if cleanup_error is not None and not active_exception:
        raise cleanup_error
    if candidate is None:
        return ReadResult("failed", None, b"", "worker-incomplete")
    return candidate


def _windows_worker_run(request: dict[str, object]) -> ReadResult:
    try:
        _worker_job()
        operation = request["operation"]
        env = request["env"]
        cwd = request["cwd"]
        timeout = request["timeout"]
        stdout_limit = request["stdout_limit"]
        stderr_limit = request["stderr_limit"]
        target = request["target"]
        raw_snapshot = request["snapshot"]
        raw_exclusions = request["exclusions"]
        common_keys = {"startup", "startup_pin", "files", "pins", "operation", "env",
                       "cwd", "timeout", "stdout_limit", "stderr_limit", "target",
                       "exclusions", "snapshot"}
        if (not isinstance(env, dict) or any(not isinstance(k, str) or not isinstance(v, str)
                                             for k, v in env.items())
                or not isinstance(cwd, str) or not isinstance(timeout, (int, float))
                or not isinstance(stdout_limit, int) or not isinstance(stderr_limit, int)
                or not isinstance(target, str) or not isinstance(raw_snapshot, list)
                or len(raw_snapshot) != 8 or not isinstance(raw_exclusions, list)
                or any(not isinstance(path, str) or not os.path.isabs(path)
                       for path in raw_exclusions)):
            raise GitReadError("worker-request-invalid")
        exclusions = tuple(raw_exclusions)
        snapshot = _Snapshot(raw_snapshot[0], raw_snapshot[1], tuple(raw_snapshot[2]),
                             raw_snapshot[3], raw_snapshot[4], raw_snapshot[5],
                             raw_snapshot[6], raw_snapshot[7])
        paths.assert_off_target(snapshot.lexical, snapshot.resolved,
                           exclusions)
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        if reads.neutral_cwd(target, exclusions) != cwd:
            raise GitReadError("neutral-working-directory-changed")
        if operation == "read":
            if set(request) != common_keys | {"argv"} or not isinstance(request["argv"], list):
                raise GitReadError("worker-request-invalid")
            argv = request["argv"]
            if any(not isinstance(item, str) for item in argv):
                raise GitReadError("worker-request-invalid")
            input_data = None
        elif operation == "hook-index":
            if (set(request) != common_keys | {"args", "hook_index_snapshot"}
                    or not isinstance(request["args"], list)
                    or not isinstance(request["hook_index_snapshot"], list)
                    or len(request["hook_index_snapshot"]) != 8):
                raise GitReadError("worker-request-invalid")
            raw_args = request["args"]
            if (any(not isinstance(item, str) for item in raw_args)
                    or tuple(raw_args) not in _HOOK_INDEX_READS):
                raise GitReadError("worker-request-invalid")
            raw_index = request["hook_index_snapshot"]
            index_snapshot = _Snapshot(
                raw_index[0], raw_index[1], tuple(raw_index[2]), raw_index[3],
                raw_index[4], raw_index[5], raw_index[6], raw_index[7])
            if (not isinstance(index_snapshot.lexical, str)
                    or not isinstance(index_snapshot.resolved, str)
                    or not isinstance(index_snapshot.digest, str)
                    or not hook_index._hook_snapshot_matches(index_snapshot)):
                raise GitReadError("worker-request-invalid")
            paths.assert_off_target(index_snapshot.lexical, index_snapshot.resolved,
                               exclusions)
            env = dict(env)
            env["GIT_INDEX_FILE"] = index_snapshot.lexical
            argv = reads._argv(snapshot, target, tuple(raw_args), skip_version_probe=True)
            input_data = None
        elif operation == "blob-batch":
            if set(request) != common_keys | {"input_data", "batch"}:
                raise GitReadError("worker-request-invalid")
            encoded = request["input_data"]
            if not isinstance(encoded, str) or request["batch"] not in ("batch", "check"):
                raise GitReadError("worker-request-invalid")
            input_data = base64.b64decode(encoded, validate=True)
            if not reads._blob_batch_input_valid(input_data):
                raise GitReadError("blob-batch-input-invalid")
            argv = reads._argv(snapshot, target,
                         ("cat-file", "--batch" if request["batch"] == "batch"
                          else "--batch-check"), skip_version_probe=True)
        elif operation == "origin-config":
            if set(request) != common_keys | {"input_data"}:
                raise GitReadError("worker-request-invalid")
            encoded = request["input_data"]
            if not isinstance(encoded, str):
                raise GitReadError("worker-request-invalid")
            input_data = base64.b64decode(encoded, validate=True)
            if len(input_data) > ORIGIN_CONFIG_MAX_BYTES or b"\0" in input_data:
                raise GitReadError("origin-config-input-invalid")
            argv = reads._origin_config_argv(snapshot)
        else:
            raise GitReadError("worker-request-invalid")
        result = _capture_windows_child(argv, env, cwd, float(timeout), stdout_limit,
                                        stderr_limit, input_data)
        if operation == "hook-index" and not hook_index._hook_snapshot_matches(index_snapshot):
            return ReadResult("failed", result.returncode, b"",
                              "hook-index-snapshot-changed")
        return result
    except GitReadError as exc:
        reason = str(exc)
        return ReadResult("failed", None, b"",
                          reason if reason in _WORKER_REASONS else "worker-run-failed")
    except BaseException:
        return ReadResult("failed", None, b"", "worker-run-failed")


def _capture_windows_child(argv: list[str], env: dict[str, str], cwd: str,
                           timeout: float, stdout_limit: int, stderr_limit: int,
                           input_data: bytes | None = None) -> ReadResult:
    try:
        child = subprocess.Popen(argv, cwd=cwd, env=env,
                                 stdin=(subprocess.PIPE if input_data is not None
                                        else subprocess.DEVNULL),
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 shell=False, close_fds=True,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        return ReadResult("failed", None, b"", "git-start-failed")
    assert child.stdout is not None and child.stderr is not None
    out_collector = _Collector(child.stdout, stdout_limit)
    err_collector = _Collector(child.stderr, stderr_limit)
    out_thread = threading.Thread(target=out_collector.drain, daemon=True)
    err_thread = threading.Thread(target=err_collector.drain, daemon=True)
    out_thread.start()
    err_thread.start()
    writer = None
    writer_thread = None
    if input_data is not None:
        assert child.stdin is not None
        writer = _StreamWriter(child.stdin, input_data)
        writer_thread = threading.Thread(target=writer.transmit, daemon=True)
        writer_thread.start()
    deadline = time.monotonic() + timeout
    failed = False
    while child.poll() is None or (writer_thread is not None and writer_thread.is_alive()):
        if (time.monotonic() >= deadline or out_collector.overflow.is_set()
                or err_collector.overflow.is_set()
                or (writer is not None and writer.error.is_set())):
            failed = True
            child.kill()
            break
        time.sleep(0.02)
    try:
        child.wait(timeout=CLEANUP_SECONDS)
    except subprocess.TimeoutExpired:
        failed = True
        child.kill()
        try:
            child.wait(timeout=CLEANUP_SECONDS)
        except subprocess.TimeoutExpired:
            pass
    if writer_thread is not None and writer_thread.is_alive():
        assert child.stdin is not None
        try:
            child.stdin.close()
        except OSError:
            pass
        writer_thread.join(CLEANUP_SECONDS)
    if writer_thread is not None and (writer_thread.is_alive()
            or not writer.done.is_set() or writer.sent != len(input_data or b"")):
        failed = True
    reader_deadline = time.monotonic() + CLEANUP_SECONDS
    readers = (out_thread, err_thread)
    if not _join_until(readers, reader_deadline):
        failed = True
    child.stdout.close()
    child.stderr.close()
    if not _join_until(readers, reader_deadline):
        failed = True
    if (out_thread.is_alive() or err_thread.is_alive()
            or not out_collector.done.is_set() or not err_collector.done.is_set()):
        failed = True
    if out_collector.error.is_set() or err_collector.error.is_set():
        failed = True
    if failed or out_collector.overflow.is_set() or err_collector.overflow.is_set():
        return ReadResult("failed", child.returncode, b"", "process-or-cleanup-incomplete")
    return ReadResult("completed", child.returncode, bytes(out_collector.data))
