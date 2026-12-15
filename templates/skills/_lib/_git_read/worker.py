# SPDX-License-Identifier: MIT
"""Windows process capture for the Git reader: the worker that rebuilds this
package from checked bytes in a child Python and runs Git under a Windows Job.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import sys

from . import (
    GitReadError, HELPER_MAX_BYTES, ORIGIN_CONFIG_MAX_BYTES,
    ReadResult, STDERR_MAX_BYTES, _HOOK_INDEX_READS, _MAX_REQUEST_BYTES, Snapshot,
)
from . import __cairn_sources__, __cairn_startup_source__
from . import paths, reads, hook_index, process, files, cancellation_requested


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
    "worker-start-failed", "cancelled", "timeout", "overflow",
})


def _worker_reason(value: object) -> str:
    if isinstance(value, str) and value in _WORKER_REASONS:
        return value
    return "worker-incomplete"


_WINDOWS_JOB_HANDLE = None


def _worker_job() -> None:
    """Enroll before any Git command and hold the job open until worker exit."""
    global _WINDOWS_JOB_HANDLE
    if os.name != "nt":
        return
    try:
        _WINDOWS_JOB_HANDLE = process.WindowsJob()
        _WINDOWS_JOB_HANDLE.enroll(os.getpid())
    except process.ProcessError as exc:
        reason = {"windows-job-abi-unavailable": "windows-worker-abi-unavailable",
                  "windows-job-limit-failed": "windows-job-install-failed"}.get(str(exc), str(exc))
        raise GitReadError(reason) from None


def service_payload():
    """Promises:
    - Encode every file of the injected services with a SHA-256 pin,
      using only the captured bytes. Refuse oversized members.
    """
    encoded, pins = {}, {}
    for name, service in (("files", files), ("inspection", process.inspection), ("process", process)):
        sources = service.__cairn_sources__
        if any(len(data) > HELPER_MAX_BYTES for data in sources.values()):
            raise GitReadError("worker-source-unavailable")
        encoded[name] = {key: base64.b64encode(data).decode("ascii") for key, data in sources.items()}
        pins[name] = {key: hashlib.sha256(data).hexdigest() for key, data in sources.items()}
    return {"services": encoded, "service_pins": pins}


# This fragment also runs in both sweep programs. It has no file-system lookup.
SERVICE_LOADER = r"""
def load_services(helper, folder, payload):
    encoded = payload["services"]
    pins = payload["service_pins"]
    if set(encoded) != {"inspection", "files", "process"} or set(pins) != set(encoded):
        raise ValueError
    decoded = {}
    for name, members in encoded.items():
        decoded[name] = {key: base64.b64decode(data, validate=True) for key, data in members.items()}
        if {key: hashlib.sha256(data).hexdigest() for key, data in decoded[name].items()} != pins[name]:
            raise ValueError
    loaded = {}
    for name in ("inspection", "files", "process"):
        loaded[name] = helper(name, folder=folder, sources=decoded[name], pins=pins[name],
                              inspection=loaded.get("inspection"))
    del loaded["inspection"]
    return loaded
"""


_WINDOWS_BOOTSTRAP = SERVICE_LOADER + r'''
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
    stage = "worker-source-mismatch"
    services = load_services(helper.load_service, ".", request)
    stage = "worker-load-failed"
    package = helper.load_git_reader(".", startup_source=startup, sources=files,
                                     pins=request["pins"], services=services)
    stage = "worker-run-failed"
    result = package.worker.windows_worker_run(request)
    stage = "worker-reply-failed"
    message = {"state": result.state, "returncode": result.returncode,
               "stdout": base64.b64encode(result.stdout).decode("ascii")}
    if request.get("operation") == "release" and result.state == "completed":
        message["stderr"] = base64.b64encode(result.stderr).decode("ascii")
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


def _worker_reply_result(raw: bytes, stdout_limit: int,
                         worker_returncode: int | None, *, release=False):
    try:
        reply = json.loads(raw.decode("ascii"))
        data = base64.b64decode(reply["stdout"], validate=True)
        if len(data) > stdout_limit:
            raise ValueError
        if reply["state"] != "completed":
            return ReadResult("failed", reply.get("returncode"), b"",
                              _worker_reason(reply.get("reason")))
        if release:
            err = base64.b64decode(reply["stderr"], validate=True)
            if len(err) > STDERR_MAX_BYTES:
                raise ValueError
            return process.ProcessResult("completed", reply["returncode"], data, stderr=err)
        return ReadResult("completed", reply.get("returncode"), data)
    except (ValueError, UnicodeError, KeyError, json.JSONDecodeError):
        return ReadResult("failed", worker_returncode, b"", "worker-incomplete")


def capture_windows_git(argv: list[str], env: dict[str, str], cwd: str,
                         timeout: float, stdout_limit: int, stderr_limit: int,
                         snapshot: Snapshot, target: str,
                         input_data: bytes | None = None,
                         exclusions: tuple[str, ...] | None = None,
                         hook_index_snapshot: Snapshot | None = None,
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
        **service_payload(),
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
    if operation == "release":
        request["args"] = list(argv)
        request["input_data"] = base64.b64encode(input_data).decode("ascii") if input_data is not None else None
    elif operation == "blob-batch":
        if (input_data is None or argv[-1] not in ("--batch", "--batch-check")
                or not reads.blob_batch_input_valid(input_data)):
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
    if operation == "release":
        reply_limit += ((STDERR_MAX_BYTES + 2) // 3) * 4
    try:
        result = process.windows.capture(
            [snapshot.resolved, "-I", "-S", "-B", "-c", _WINDOWS_BOOTSTRAP],
            worker_env, cwd, timeout, reply_limit, STDERR_MAX_BYTES, payload,
            cancelled=cancellation_requested, enrolled=True)
    except process.ProcessError:
        raise GitReadError("worker-start-failed") from None
    if result.state != "completed":
        return ReadResult("failed", result.returncode, b"", "worker-incomplete")
    return _worker_reply_result(result.stdout, stdout_limit, result.returncode,
                                release=operation == "release")


def _capture_windows_child(argv, env, cwd, timeout, stdout_limit, stderr_limit, input_data):
    try:
        return process.windows.capture(argv, env, cwd, timeout, stdout_limit, stderr_limit,
                                       input_data, enrolled=True)
    except process.ProcessError:
        raise GitReadError("git-start-failed") from None


def windows_worker_run(request: dict[str, object]):
    """Promises:
    - Enroll the worker and recheck its snapshots and operation before running Git.
    - Return only fixed reasons on failure and expose error output only for release reads.
    """
    try:
        _worker_job()
        operation = request["operation"]
        request = {k: v for k, v in request.items() if k not in ("services", "service_pins")}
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
        snapshot = Snapshot(raw_snapshot[0], raw_snapshot[1], tuple(raw_snapshot[2]),
                             raw_snapshot[3], raw_snapshot[4], raw_snapshot[5],
                             raw_snapshot[6], raw_snapshot[7])
        paths.assert_off_target(snapshot.lexical, snapshot.resolved,
                           exclusions)
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        if reads.neutral_cwd(target, exclusions) != cwd:
            raise GitReadError("neutral-working-directory-changed")
        if operation == "release":
            if (set(request) != common_keys | {"args", "input_data"}
                    or not isinstance(request["args"], list) or stderr_limit != STDERR_MAX_BYTES
                    or exclusions != paths.worktree_exclusions(target)):
                raise GitReadError("worker-request-invalid")
            encoded = request["input_data"]
            input_data = None if encoded is None else base64.b64decode(encoded, validate=True)
            argv, env = reads.release_command(snapshot, target, tuple(request["args"]),
                                              timeout, stdout_limit, input_data)
        elif operation == "read":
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
            index_snapshot = Snapshot(
                raw_index[0], raw_index[1], tuple(raw_index[2]), raw_index[3],
                raw_index[4], raw_index[5], raw_index[6], raw_index[7])
            if (not isinstance(index_snapshot.lexical, str)
                    or not isinstance(index_snapshot.resolved, str)
                    or not isinstance(index_snapshot.digest, str)
                    or not hook_index.hook_snapshot_matches(index_snapshot)):
                raise GitReadError("worker-request-invalid")
            paths.assert_off_target(index_snapshot.lexical, index_snapshot.resolved,
                               exclusions)
            env = dict(env)
            env["GIT_INDEX_FILE"] = index_snapshot.lexical
            argv = reads.argv(snapshot, target, tuple(raw_args), skip_version_probe=True)
            input_data = None
        elif operation == "blob-batch":
            if set(request) != common_keys | {"input_data", "batch"}:
                raise GitReadError("worker-request-invalid")
            encoded = request["input_data"]
            if not isinstance(encoded, str) or request["batch"] not in ("batch", "check"):
                raise GitReadError("worker-request-invalid")
            input_data = base64.b64decode(encoded, validate=True)
            if not reads.blob_batch_input_valid(input_data):
                raise GitReadError("blob-batch-input-invalid")
            argv = reads.argv(snapshot, target,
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
            argv = reads.origin_config_argv(snapshot)
        else:
            raise GitReadError("worker-request-invalid")
        result = _capture_windows_child(argv, env, cwd, float(timeout), stdout_limit,
                                        stderr_limit, input_data)
        if operation == "hook-index" and not hook_index.hook_snapshot_matches(index_snapshot):
            return ReadResult("failed", result.returncode, b"",
                              "hook-index-snapshot-changed")
        if operation == "release":
            return result
        return ReadResult(result.state, result.returncode, result.stdout, result.reason)
    except GitReadError as exc:
        reason = str(exc)
        return ReadResult("failed", None, b"",
                          reason if reason in _WORKER_REASONS else "worker-run-failed")
    except BaseException:
        return ReadResult("failed", None, b"", "worker-run-failed")
