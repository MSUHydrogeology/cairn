# SPDX-License-Identifier: MIT
"""The Git reader's read forms: the child environment and arguments, the
version floor, ``run_git``, ``read_version``, ``read_hooks_path``, ``read_blobs``
and ``read_origin_from_config``.

Promises:
- ``run_git`` runs only a read form whose first word is in ``_READ_COMMANDS``
  and refuses the options in ``_FORBIDDEN_ARGS``; a refused form returns a
  ``ReadResult`` with state ``failed`` and an implementation-owned reason.
- ``run_git`` reports every outcome in its ``ReadResult`` and does not raise
  ``GitReadError`` to its caller. A reason is never Git's stderr or repository
  text.
- ``read_blobs`` reads only 40-hex ids and returns ``{id: bytes or None}``:
  ``None`` is a missing object, a non-blob or a blob over ``limit``, and every
  returned blob's SHA-1 equals its id. A failed or inconsistent batch, an
  invalid id or an invalid limit raises ``GitReadError``. Reads run offline and ignore replace refs, and refuse below Git 2.45.
- ``read_hooks_path`` is the one form that reads the user's global and system
  configuration, so a ``core.hooksPath`` they set counts. It is not reachable
  through ``run_git`` (which refuses ``--git-path``): it runs the Git ``select_git``
  chose, from the neutral folder, with only the named home variables (no ``PATH``
  and no ``GIT_*``), closed standard input and a timeout, and answers None on any
  failure.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
import locale
import threading
import time

from . import (
    BLOB_BATCH_MAX_IDS, BLOB_LIMIT_MAX_BYTES, CONFIG_MAX_BYTES, DEFAULT_TIMEOUT_SECONDS,
    GitReadError, HISTORY_MAX_BYTES, ORIGIN_CONFIG_MAX_BYTES,
    ORIGIN_CONFIG_OUTPUT_BYTES, ORIGIN_CONFIG_STDERR_BYTES,
    ORIGIN_CONFIG_TIMEOUT_SECONDS, OUTPUT_MAX_BYTES, ReadResult, STDERR_MAX_BYTES,
    VERSION_MAX_BYTES, _BLOB_HEADER_BYTES, _BLOB_ID, _FORBIDDEN_ARGS, _MAX_ARG_BYTES,
    _OLD_GIT_CONFIG, _OLD_GIT_REV_PARSE, _ORIGIN_CONFIG_PATTERN, _READ_COMMANDS,
    Snapshot, ROOTS_MAX_BYTES,
)
from . import paths, worker, hook_index, files, process, cancellation_requested


_VERSION_CACHE: dict[tuple[object, ...], tuple[tuple[int, int, int], bytes]] = {}
_VERSION_LOCK = threading.Lock()


def base_environment() -> dict[str, str]:
    """Promises:
    - Return a fresh child environment with no ``PATH``, the C locale, no
      user or system Git configuration, no hooks, pager, replace objects or
      network protocols, plus only the platform's system-root variables.
    """
    env = {
        "PATH": "",
        "LC_ALL": "C",
        "LANG": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_PROTOCOL_FROM_USER": "0",
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_PAGER": "",
        "GIT_CONFIG_COUNT": "15",
        "GIT_CONFIG_KEY_0": "protocol.allow",
        "GIT_CONFIG_VALUE_0": "never",
        "GIT_CONFIG_KEY_1": "core.hooksPath",
        "GIT_CONFIG_VALUE_1": os.devnull,
        "GIT_CONFIG_KEY_2": "core.fsmonitor",
        "GIT_CONFIG_VALUE_2": "false",
        "GIT_CONFIG_KEY_3": "core.pager",
        "GIT_CONFIG_VALUE_3": "",
        "GIT_CONFIG_KEY_4": "color.ui",
        "GIT_CONFIG_VALUE_4": "false",
        "GIT_CONFIG_KEY_5": "log.showSignature",
        "GIT_CONFIG_VALUE_5": "false",
        "GIT_CONFIG_KEY_6": "diff.external",
        "GIT_CONFIG_VALUE_6": "",
        "GIT_CONFIG_KEY_7": "diff.textconv",
        "GIT_CONFIG_VALUE_7": "false",
        "GIT_CONFIG_KEY_8": "protocol.file.allow",
        "GIT_CONFIG_VALUE_8": "never",
        "GIT_CONFIG_KEY_9": "protocol.git.allow",
        "GIT_CONFIG_VALUE_9": "never",
        "GIT_CONFIG_KEY_10": "protocol.ssh.allow",
        "GIT_CONFIG_VALUE_10": "never",
        "GIT_CONFIG_KEY_11": "protocol.http.allow",
        "GIT_CONFIG_VALUE_11": "never",
        "GIT_CONFIG_KEY_12": "protocol.https.allow",
        "GIT_CONFIG_VALUE_12": "never",
        "GIT_CONFIG_KEY_13": "protocol.ftp.allow",
        "GIT_CONFIG_VALUE_13": "never",
        "GIT_CONFIG_KEY_14": "protocol.ext.allow",
        "GIT_CONFIG_VALUE_14": "never",
    }
    if os.name == "nt":
        root = os.environ.get("SystemRoot") or os.environ.get("WINDIR")
        if root and os.path.isabs(root):
            env["SystemRoot"] = root
            env["WINDIR"] = root
    return env


def neutral_cwd(target: str, exclusions: tuple[str, ...] | None = None) -> str:
    """Promises:
    - Return the neutral working folder for Git (the file-system root, or
      ``System32`` on Windows) after checking it is a link-free folder outside
      *exclusions* (by default the worktrees of *target*).
    - Raise ``GitReadError`` when it is unavailable or inside an exclusion.
    """
    if exclusions is None:
        exclusions = paths.worktree_exclusions(target)
    if os.name == "nt":
        root = os.environ.get("SystemRoot") or os.environ.get("WINDIR")
        if not root or not os.path.isabs(root):
            raise GitReadError("neutral-working-directory-unavailable")
        cwd = os.path.join(root, "System32")
    else:
        cwd = os.sep
    try:
        info = os.stat(cwd)
    except OSError:
        raise GitReadError("neutral-working-directory-unavailable") from None
    if not stat.S_ISDIR(info.st_mode):
        raise GitReadError("neutral-working-directory-unavailable")
    files.lstat_chain(cwd)
    resolved = os.path.realpath(cwd)
    paths.assert_off_target(cwd, resolved, exclusions)
    return cwd


def argv(snapshot: Snapshot, target: str, args: tuple[str, ...],
          config_overrides: tuple[tuple[str, str], ...] = (),
          *, skip_version_probe: bool = False) -> list[str]:
    """Promises:
    - Build a fixed offline Git command or refuse unsafe arguments or Git versions.
    """
    if not args or args[0] not in _READ_COMMANDS:
        raise GitReadError("unsupported-read-form")
    if any(not isinstance(item, str) or "\x00" in item for item in args):
        raise GitReadError("invalid-read-argument")
    if sum(len(item.encode("utf-8", "surrogatepass")) + 1 for item in args) > _MAX_ARG_BYTES:
        raise GitReadError("argument-size-limit")
    for item in args:
        if any(item == option or item.startswith(option + "=") for option in _FORBIDDEN_ARGS):
            raise GitReadError("forbidden-read-option")
    if args[0] == "ls-remote" and args != (
            "ls-remote", "--quiet", "--get-url"):
        raise GitReadError("unsupported-read-form")
    if not skip_version_probe:
        version = _git_version(snapshot, target)
        if version is None:
            raise GitReadError("git-version-unavailable")
        if version < (2, 45, 0) and not _old_form_allowed(args):
            raise GitReadError("git-version-below-read-floor")
    overrides = [
        "--no-optional-locks", "-c", "protocol.allow=never",
        "-c", "protocol.file.allow=never", "-c", "core.hooksPath=" + os.devnull,
        "-c", "core.fsmonitor=false", "-c", "core.pager=", "-c", "color.ui=false",
        "-c", "log.showSignature=false", "-c", "diff.external=",
        "-c", "diff.textconv=false", "--no-replace-objects",
    ]
    for key, value in config_overrides:
        overrides.extend(("-c", key + "=" + value))
    result = [snapshot.resolved, "--no-pager", "-C", target, *overrides]
    result.append(args[0])
    if args[0] in {"diff", "diff-index", "diff-tree", "show"}:
        result.extend(("--no-ext-diff", "--no-textconv"))
    result.extend(args[1:])
    return result


def _old_form_allowed(args: tuple[str, ...]) -> bool:
    """Allow only the reviewed metadata, fixed config and index-list forms."""
    if args in _OLD_GIT_REV_PARSE:
        return True
    if args in _OLD_GIT_CONFIG:
        return True
    if args == ("ls-files", "-z", "--cached", "--stage"):
        return True
    if (len(args) >= 4 and args[:3] == ("ls-files", "-z", "--")
            and all(arg for arg in args[3:])):
        return True
    if (len(args) >= 5 and args[:4] == ("ls-files", "-z", "-s", "--")
            and all(arg for arg in args[4:])):
        return True
    return False


def origin_config_argv(snapshot: Snapshot) -> list[str]:
    """Promises:
    - Build the sole origin lookup command that accepts configuration bytes.
    """
    overrides = [
        "--no-optional-locks", "-c", "protocol.allow=never",
        "-c", "protocol.file.allow=never", "-c", "core.hooksPath=" + os.devnull,
        "-c", "core.fsmonitor=false", "-c", "core.pager=", "-c", "color.ui=false",
        "-c", "log.showSignature=false", "-c", "diff.external=",
        "-c", "diff.textconv=false", "--no-replace-objects",
    ]
    return [snapshot.resolved, "--no-pager", *overrides, "config", "--file", "-",
            "--no-includes", "--null", "--get-regexp", _ORIGIN_CONFIG_PATTERN]


def _parse_origin_config_result(output: bytes) -> bytes | None:
    """Return only the one selected origin record; reject all other disclosure."""
    if not output or not output.endswith(b"\0"):
        return None
    records = output[:-1].split(b"\0")
    if not records or any(not record or b"\n" not in record for record in records):
        return None
    origin: bytes | None = None
    for record in records:
        raw_key, value = record.split(b"\n", 1)
        try:
            key = raw_key.decode("ascii").lower()
        except UnicodeError:
            return None
        if key.startswith("include.") or key.startswith("includeif."):
            return None
        if key != "remote.origin.url" or not value or origin is not None:
            return None
        origin = value
    return None if origin is None else origin + b"\0"


def _filter_config_overrides(output: bytes) -> tuple[tuple[str, str], ...]:
    """Turn expanded filter-driver config names into command-precedence disables."""
    drivers: set[str] = set()
    for record in output.split(b"\x00"):
        if not record:
            continue
        if b"\n" not in record:
            raise GitReadError("filter-config-unparseable")
        raw_key, _raw_value = record.split(b"\n", 1)
        try:
            key = raw_key.decode("ascii")
        except UnicodeError:
            raise GitReadError("filter-config-unparseable") from None
        if key[:7].lower() != "filter.":
            continue
        for suffix in (".clean", ".smudge", ".process", ".required"):
            if key[-len(suffix):].lower() == suffix:
                name = key[7:-len(suffix)]
                if not name or not re.fullmatch(r"[A-Za-z0-9._-]+", name):
                    raise GitReadError("filter-name-unrepresentable")
                drivers.add(name)
                break
    rows: list[tuple[str, str]] = []
    for driver in sorted(drivers):
        rows.extend(((f"filter.{driver}.clean", ""),
                     (f"filter.{driver}.smudge", ""),
                     (f"filter.{driver}.process", ""),
                     (f"filter.{driver}.required", "false")))
    return tuple(rows)


def _parse_version(output: bytes) -> tuple[int, int, int] | None:
    try:
        text = output.decode("ascii").strip()
    except UnicodeError:
        return None
    prefix = "git version "
    if not text.startswith(prefix):
        return None
    raw = text[len(prefix):].split(".")
    if len(raw) < 3:
        return None
    values = []
    for part in raw[:3]:
        digits = ""
        for char in part:
            if not char.isdigit():
                break
            digits += char
        if not digits:
            return None
        values.append(int(digits))
    return tuple(values)  # type: ignore[return-value]


def capture_process(argv: list[str], env: dict[str, str], cwd: str,
                     timeout: float, stdout_limit: int, stderr_limit: int,
                     snapshot: Snapshot, target: str,
                     input_data: bytes | None = None,
                     exclusions: tuple[str, ...] | None = None,
                     hook_index_snapshot: Snapshot | None = None,
                     operation: str | None = None) -> ReadResult:
    """Promises:
    - Run *argv* with *env* and *cwd* under this host's supervised capture
      (the Windows worker or the POSIX process group) and return its
      ``ReadResult``, bounded by *timeout* and the output limits.
    - Raise ``GitReadError`` on a host without supervised capture or when a
      hook-index snapshot changed before launch.
    """
    if os.name == "nt":
        return worker.capture_windows_git(argv, env, cwd, timeout, stdout_limit, stderr_limit,
                                    snapshot, target, input_data, exclusions,
                                    hook_index_snapshot, operation)
    if os.name != "posix":
        raise GitReadError("safe-process-supervision-unavailable")
    child_env = env
    if hook_index_snapshot is not None:
        if not hook_index.hook_snapshot_matches(hook_index_snapshot):
            raise GitReadError("hook-index-snapshot-changed")
        child_env = dict(env)
        child_env["GIT_INDEX_FILE"] = hook_index_snapshot.lexical
    try:
        result = process.run(argv, child_env, cwd, timeout, stdout_limit, stderr_limit,
                             input_data, cancelled=cancellation_requested)
    except process.ProcessError as exc:
        raise GitReadError("git-start-failed" if str(exc) == "start-failed" else str(exc)) from None
    reason = result.reason
    if reason in ("timeout", "overflow"):
        reason = "process-or-cleanup-incomplete"
    return ReadResult(result.state, result.returncode, result.stdout, reason)


def _version_key(snapshot: Snapshot) -> tuple[object, ...]:
    return (snapshot.lexical, snapshot.resolved, snapshot.identity, snapshot.size,
            snapshot.mtime_ns, snapshot.ctime_ns, snapshot.mode, snapshot.digest)


def version_probe(snapshot: Snapshot, target: str,
                   exclusions: tuple[str, ...] | None = None,
                   timeout: float = DEFAULT_TIMEOUT_SECONDS) -> ReadResult:
    """Promises:
    - Return the ``git --version`` reply of the Git in *snapshot*, run from
      the neutral folder, cached per executable snapshot; a failed or
      unparseable reply returns a failed ``ReadResult``.
    - Raise ``GitReadError`` when the executable changed or lies inside
      *exclusions* (by default the worktrees of *target*).
    """
    if exclusions is None:
        exclusions = paths.worktree_exclusions(target)
    paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("executable-changed-before-launch")
    key = _version_key(snapshot)
    with _VERSION_LOCK:
        cached = _VERSION_CACHE.get(key)
    if cached:
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
        return ReadResult("completed", 0, cached[1])
    env = base_environment()
    cwd = neutral_cwd(target, exclusions)
    paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
    result = capture_process([snapshot.resolved, "--version"],
                              env, cwd, timeout, VERSION_MAX_BYTES,
                              STDERR_MAX_BYTES, snapshot, files.absolute(target),
                              exclusions=exclusions)
    if result.state != "completed" or result.returncode != 0:
        return ReadResult("failed", result.returncode, b"", "git-version-unavailable")
    version = _parse_version(result.stdout)
    if version is None:
        return ReadResult("failed", result.returncode, b"", "git-version-unparseable")
    with _VERSION_LOCK:
        if len(_VERSION_CACHE) >= 32:
            _VERSION_CACHE.pop(next(iter(_VERSION_CACHE)))
        _VERSION_CACHE[key] = (version, result.stdout)
    return result


def _git_version(snapshot: Snapshot, target: str) -> tuple[int, int, int] | None:
    result = version_probe(snapshot, target)
    if result.state != "completed" or result.returncode != 0:
        return None
    return _parse_version(result.stdout)


def run_once(snapshot: Snapshot, target: str, args: tuple[str, ...], *,
              timeout: float, output_limit: int,
              config_overrides: tuple[tuple[str, str], ...] = (),
              hook_index_snapshot: Snapshot | None = None) -> ReadResult:
    """Promises:
    - Revalidate Git and run one allowed read under the given budget.
    """
    exclusions = paths.worktree_exclusions(target)
    paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("executable-changed-before-launch")
    command = argv(snapshot, target, args, config_overrides)
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("executable-changed-before-launch")
    result = capture_process(command, base_environment(), neutral_cwd(target), timeout,
                              output_limit, STDERR_MAX_BYTES, snapshot, target,
                              exclusions=exclusions,
                              hook_index_snapshot=hook_index_snapshot)
    if args[0] == "config" and len(result.stdout) > CONFIG_MAX_BYTES:
        return ReadResult("failed", result.returncode, b"")
    return result


def _run_git(target: str | os.PathLike[str], args: tuple[str, ...], *,
             executable: Snapshot | None,
             path_value: str | None,
             timeout: float,
             output_limit: int) -> ReadResult:
    target_path = files.absolute(target)
    config_overrides: tuple[tuple[str, str], ...] = ()
    if args[:2] == ("-c", "core.quotePath=false"):
        args = args[2:]
        config_overrides = (("core.quotePath", "false"),)
    if timeout <= 0 or timeout > 60 or output_limit < 0 or output_limit > HISTORY_MAX_BYTES:
        raise GitReadError("invalid-read-budget")
    if not args or args[0] not in _READ_COMMANDS:
        raise GitReadError("unsupported-read-form")
    if args[0] == "ls-remote" and args != (
            "ls-remote", "--quiet", "--get-url"):
        raise GitReadError("unsupported-read-form")
    snapshot = executable if executable is not None else paths.select_git(target_path, path_value)
    if snapshot is None:
        return ReadResult("absent", None, b"", "git-not-found")
    if args[0] == "status":
        config = run_once(snapshot, target_path,
                           ("config", "--includes", "--null", "--list"),
                           timeout=timeout, output_limit=CONFIG_MAX_BYTES)
        if config.state != "completed" or config.returncode != 0:
            return ReadResult("failed", config.returncode, b"", "status-filter-config-failed")
        filters = _filter_config_overrides(config.stdout)
        return run_once(snapshot, target_path, args, timeout=timeout,
                         output_limit=output_limit,
                         config_overrides=(*config_overrides, *filters))
    if args[0] == "config":
        output_limit = min(output_limit, CONFIG_MAX_BYTES)
    return run_once(snapshot, target_path, args, timeout=timeout,
                     output_limit=output_limit,
                     config_overrides=config_overrides)


def read_version(target: str | os.PathLike[str], *,
                 path_value: str | None = None) -> ReadResult:
    """Promises:
    - Return the validated Git version for the target, distinguishing a missing
      executable from a failed probe.
    """
    try:
        target_path = files.absolute(target)
        snapshot = paths.select_git(target_path, path_value)
        if snapshot is None:
            return ReadResult("absent", None, b"", "git-not-found")
        return version_probe(snapshot, target_path)
    except GitReadError as exc:
        return ReadResult("failed", None, b"", str(exc))


def run_git(target: str | os.PathLike[str], args: tuple[str, ...], *,
            executable: Snapshot | None = None,
            path_value: str | None = None,
            timeout: float = DEFAULT_TIMEOUT_SECONDS,
            output_limit: int = OUTPUT_MAX_BYTES) -> ReadResult:
    """Promises:
    - Run a supported read offline under the supplied time and output limits.
    - Return a failed result for refused arguments, invalid budgets or
      incomplete capture. Report missing Git separately.
    """
    try:
        return _run_git(target, args, executable=executable, path_value=path_value,
                        timeout=timeout, output_limit=output_limit)
    except GitReadError as exc:
        # The reason is an implementation-owned code, never Git stderr or
        # repository text. Callers decide how a failed read affects policy.
        return ReadResult("failed", None, b"", str(exc))


#: What the hooks-folder question may inherit, so Git finds the user's own configuration.
_HOOKS_PATH_ENV = ("HOME", "XDG_CONFIG_HOME")
_HOOKS_PATH_ENV_WINDOWS = ("USERPROFILE", "HOMEDRIVE", "HOMEPATH", "SystemRoot")


def read_hooks_path(
    target: str | os.PathLike[str], *, executable: Snapshot | None = None,
    windows_home: bool = True,
) -> str | None:
    """Where Git looks for hooks in *target*, as Git prints it (maybe relative to it), or None.

    A separate form, not ``run_git``: a user's global or system ``core.hooksPath`` must count,
    and the repository's own local setting still decides the folder, so an installer writes
    where Git will look. It needs no new Git, and reads no repository content.

    Promises:
    - Reuse a selected executable when supplied. With windows_home disabled,
      pass only HOME and XDG_CONFIG_HOME from the environment.
    - Return the hooks folder Git prints for the target, honoring a global or
      system ``core.hooksPath``, or None on cancellation, missing Git, failure
      or empty output.
    - Read no repository content and never raise for a Git or operating-system
      failure.
    """
    target = os.fspath(target)
    names = _HOOKS_PATH_ENV
    if windows_home and os.name == "nt":
        names += _HOOKS_PATH_ENV_WINDOWS
    try:
        snapshot = executable if executable is not None else paths.select_git(target)
        if snapshot is None:
            return None
        result = process.run(
            [snapshot.resolved, "-C", target, "rev-parse", "--git-path", "hooks"],
            env={n: os.environ[n] for n in names if n in os.environ},
            cwd=neutral_cwd(target), timeout=10, stdout_limit=ROOTS_MAX_BYTES,
            stderr_limit=STDERR_MAX_BYTES, cancelled=cancellation_requested)
        if result.state != "completed" or result.returncode:
            return None
        return result.stdout.decode(locale.getpreferredencoding(False)).strip() or None
    except (RuntimeError, OSError, UnicodeError):
        return None


def blob_batch_input_valid(data: object) -> bool:
    """Promises:
    - Accept only a bounded sequence of full SHA-1 object names.
    """
    if not isinstance(data, bytes) or not data.endswith(b"\n"):
        return False
    lines = data[:-1].split(b"\n")
    if len(lines) > BLOB_BATCH_MAX_IDS:
        return False
    return all(len(line) == 40 and _BLOB_ID.fullmatch(line.decode("ascii", "replace"))
               for line in lines)


def _blob_call(snapshot: Snapshot, target: str, mode: str, ids: list[str],
               *, timeout: float, output_limit: int) -> bytes:
    """One ``cat-file --batch`` or ``--batch-check`` over validated ids; raises on any failure."""
    exclusions = paths.worktree_exclusions(target)
    paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("executable-changed-before-launch")
    data = ("\n".join(ids) + "\n").encode("ascii")
    command = argv(snapshot, target, ("cat-file", mode))
    if not paths.snapshot_still_matches(snapshot):
        raise GitReadError("executable-changed-before-launch")
    result = capture_process(command, base_environment(), neutral_cwd(target), timeout,
                              output_limit, STDERR_MAX_BYTES, snapshot, target,
                              input_data=data, exclusions=exclusions,
                              operation="blob-batch")
    if result.state != "completed" or result.returncode != 0:
        raise GitReadError(result.reason or "blob-batch-failed")
    return result.stdout


def read_blobs(target: str | os.PathLike[str], ids: object, *, limit: int,
               executable: Snapshot | None = None,
               path_value: str | None = None,
               timeout: float = 60.0) -> dict[str, bytes | None]:
    """Read blobs by 40-hex id, each checked against its id, in output-bounded groups.

    Promises:
    - Return bytes by id, with None for missing, non-blob or oversized objects.
      Read offline with Git 2.45 or later and ignore replacement references.
    - Raise GitReadError for a failed or inconsistent batch, an id other than
      40 lowercase hex digits, a limit outside 0..BLOB_LIMIT_MAX_BYTES or a
      SHA-1 that differs from the id.
    """
    if (isinstance(limit, bool) or not isinstance(limit, int)
            or limit < 0 or limit > BLOB_LIMIT_MAX_BYTES or timeout <= 0 or timeout > 60):
        raise GitReadError("invalid-read-budget")
    if isinstance(ids, (str, bytes)) or not hasattr(ids, "__iter__"):
        raise GitReadError("invalid-blob-id")
    wanted = sorted(set(ids))
    if any(not isinstance(item, str) or not _BLOB_ID.fullmatch(item) for item in wanted):
        raise GitReadError("invalid-blob-id")
    if not wanted:
        return {}
    target_path = files.absolute(target)
    snapshot = executable if executable is not None else paths.select_git(target_path, path_value)
    if snapshot is None:
        raise GitReadError("git-not-found")
    sizes: dict[str, int] = {}
    result: dict[str, bytes | None] = {}
    for start in range(0, len(wanted), BLOB_BATCH_MAX_IDS):
        chunk = wanted[start:start + BLOB_BATCH_MAX_IDS]
        lines = _blob_call(snapshot, target_path, "--batch-check", chunk, timeout=timeout,
                           output_limit=len(chunk) * 128 + 4096).split(b"\n")
        if len(lines) != len(chunk) + 1 or lines[-1] != b"":
            raise GitReadError("blob-batch-reply-invalid")
        for blob_id, line in zip(chunk, lines):
            fields = line.split(b" ")
            if fields[0] != blob_id.encode("ascii"):
                raise GitReadError("blob-batch-reply-invalid")
            if len(fields) == 2 and fields[1] == b"missing":
                result[blob_id] = None
            elif len(fields) == 3 and fields[2].isdigit():
                if fields[1] != b"blob":
                    result[blob_id] = None
                elif int(fields[2]) > limit:
                    result[blob_id] = None
                else:
                    sizes[blob_id] = int(fields[2])
            else:
                raise GitReadError("blob-batch-reply-invalid")
    group: list[str] = []
    group_bytes = 0

    def read_group() -> None:
        data = _blob_call(snapshot, target_path, "--batch", group, timeout=timeout,
                          output_limit=group_bytes + 4096)
        position = 0
        for blob_id in group:
            end = data.find(b"\n", position)
            if end < 0 or data[position:end].split(b" ") != [
                    blob_id.encode("ascii"), b"blob", str(sizes[blob_id]).encode("ascii")]:
                raise GitReadError("blob-batch-reply-invalid")
            body = data[end + 1:end + 1 + sizes[blob_id]]
            if (len(body) != sizes[blob_id] or data[end + 1 + sizes[blob_id]:
                                                    end + 2 + sizes[blob_id]] != b"\n"):
                raise GitReadError("blob-batch-reply-invalid")
            digest = hashlib.sha1(b"blob %d\0" % len(body), usedforsecurity=False)
            digest.update(body)
            if digest.hexdigest() != blob_id:
                raise GitReadError("blob-digest-mismatch")
            result[blob_id] = body
            position = end + 2 + sizes[blob_id]
        if position != len(data):
            raise GitReadError("blob-batch-reply-invalid")

    for blob_id in sorted(sizes):
        cost = sizes[blob_id] + _BLOB_HEADER_BYTES
        if group and (group_bytes + cost > OUTPUT_MAX_BYTES or len(group) >= BLOB_BATCH_MAX_IDS):
            read_group()
            group, group_bytes = [], 0
        group.append(blob_id)
        group_bytes += cost
    if group:
        read_group()
    return result


def read_origin_from_config(config_bytes: bytes, *,
                            target: str | os.PathLike[str],
                            excluded_roots: tuple[str | os.PathLike[str], ...] = (),
                            executable: Snapshot | None = None,
                            path_value: str | None = None,
                            timeout: float = ORIGIN_CONFIG_TIMEOUT_SECONDS) -> ReadResult:
    """Promises:
    - Return only one direct origin URL from bounded configuration bytes.
    - Report failure for invalid input, an ambiguous result, an excluded
      executable or a failed query. Report missing Git separately.
    """
    try:
        if (not isinstance(config_bytes, bytes)
                or len(config_bytes) > ORIGIN_CONFIG_MAX_BYTES
                or b"\0" in config_bytes
                or timeout <= 0 or timeout > ORIGIN_CONFIG_TIMEOUT_SECONDS
                or isinstance(excluded_roots, (str, bytes))):
            raise GitReadError("origin-config-input-invalid")
        target_path = files.absolute(target)
        try:
            extra_roots = tuple(files.absolute(path) for path in excluded_roots)
        except (TypeError, ValueError):
            raise GitReadError("origin-config-roots-invalid") from None
        exclusions = paths.merged_worktree_exclusions(target_path, extra_roots)
        deadline = time.monotonic() + timeout
        snapshot = (executable if executable is not None else
                    paths.select_git_with_exclusions(target_path, path_value, exclusions))
        if snapshot is None:
            return ReadResult("absent", None, b"", "git-not-found")
        paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
        version_result = version_probe(
            snapshot, target_path, exclusions,
            timeout=max(0.001, deadline - time.monotonic()))
        if version_result.state != "completed" or version_result.returncode != 0:
            return ReadResult("failed", version_result.returncode, b"",
                              "git-version-unavailable")
        version = _parse_version(version_result.stdout)
        if version is None or version < (2, 44, 0):
            return ReadResult("failed", version_result.returncode, b"",
                              "git-version-below-config-floor")
        cwd = neutral_cwd(target_path, exclusions)
        paths.assert_off_target(snapshot.lexical, snapshot.resolved, exclusions)
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return ReadResult("failed", None, b"", "origin-config-timeout")
        result = capture_process(
            origin_config_argv(snapshot), base_environment(), cwd, remaining,
            ORIGIN_CONFIG_OUTPUT_BYTES, ORIGIN_CONFIG_STDERR_BYTES, snapshot,
            target_path, input_data=config_bytes, exclusions=exclusions)
        if result.state != "completed" or result.returncode != 0:
            return ReadResult("failed", result.returncode, b"",
                              "origin-config-query-failed")
        origin = _parse_origin_config_result(result.stdout)
        if origin is None:
            return ReadResult("failed", result.returncode, b"",
                              "origin-config-result-unavailable")
        return ReadResult("completed", result.returncode, origin)
    except GitReadError as exc:
        return ReadResult("failed", None, b"", str(exc))


_RELEASE_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
_RELEASE_TAG = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"


def _release_args(args, data):
    if not args or any(not isinstance(arg, str) or "\0" in arg for arg in args):
        return False
    if data is not None:
        if not isinstance(data, bytes) or len(data) > HISTORY_MAX_BYTES:
            return False
        if args == ("hash-object", "-t", "blob", "--stdin"):
            return True
        return (args == ("cat-file", "--batch") and data.endswith(b"\n")
                and all(re.fullmatch(rb"[0-9a-f]{40}(?:[0-9a-f]{24})?", oid)
                        for oid in data[:-1].split(b"\n")))
    if args in (("rev-parse", "--show-toplevel"), ("rev-parse", "--show-object-format"),
                ("rev-parse", "--verify", "--end-of-options", "HEAD^{commit}"),
                ("status", "--porcelain", "--untracked-files=all"),
                ("ls-files", "--stage", "-z")):
        return True
    if args[:-1] in (("cat-file", "-s"), ("ls-tree", "-r", "-z", "--full-tree")):
        return bool(_RELEASE_ID.fullmatch(args[-1]))
    if args[:-1] in (("cat-file", "-t"), ("cat-file", "blob"),
                     ("ls-tree", "-r", "-l", "-z", "--full-tree")):
        return bool(_BLOB_ID.fullmatch(args[-1]))
    if args[:-1] == ("rev-parse", "--verify"):
        return bool(re.fullmatch(r"[0-9a-f]{40}\^\{commit\}", args[-1]))
    if args[:-1] == ("show-ref", "--verify", "--hash"):
        return bool(re.fullmatch("refs/tags/" + _RELEASE_TAG, args[-1]))
    if args[:4] == ("ls-tree", "-l", "-z", "--full-tree"):
        return (args[5:] == ("--", "release/keep.json", "dev/release/keep.json")
                and bool(_BLOB_ID.fullmatch(args[4])))
    return (6 <= len(args) <= 105 and args[:2] == ("archive", "--format=zip")
            and re.fullmatch("--prefix=cairn-" + _RELEASE_TAG + "/", args[2])
            and _BLOB_ID.fullmatch(args[3]) and args[4] == "--"
            and all(0 < len(path) <= 240 and path.isprintable() and "\\" not in path
                    and all(part not in ("", ".", "..", ".git")
                            for part in path.removesuffix("/").split("/")) for path in args[5:]))


def release_command(snapshot, target, args, timeout, output_limit, input_data):
    """Promises:
    - Build only local release commands with literal paths and offline settings.
    - Refuse unsafe forms, out-of-range budgets and unexpected standard input.
    """
    if not (0 < timeout <= 60 and 0 <= output_limit <= HISTORY_MAX_BYTES):
        raise GitReadError("invalid-read-budget")
    if not _release_args(args, input_data):
        raise GitReadError("unsupported-read-form")
    env = base_environment()
    env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(target)
    return [snapshot.resolved, "--no-pager", "-C", target, "--no-replace-objects",
            "--literal-pathspecs", "-c", "core.quotePath=false", *args], env


def read_release(target, args, *, timeout=30, output_limit=HISTORY_MAX_BYTES, input_data=None):
    """Promises:
    - Return status and both byte streams for a fixed local release read.
    - Refuse writes, remote commands and malformed inputs before launch.
    - Fail on a changed executable, cancellation, timeout, excess output or incomplete capture.
    """
    try:
        target = files.absolute(target)
        args = tuple(args)
        if not _release_args(args, input_data):
            raise GitReadError("unsupported-read-form")
        snapshot = paths.select_git(target)
        if snapshot is None:
            return process.ProcessResult("absent", None, b"", "git-not-found")
        command, env = release_command(snapshot, target, args, timeout, output_limit, input_data)
        cwd = neutral_cwd(target)
        if not paths.snapshot_still_matches(snapshot):
            raise GitReadError("executable-changed-before-launch")
        if os.name == "nt":
            result = worker.capture_windows_git(list(args), env, cwd, timeout, output_limit,
                                                STDERR_MAX_BYTES, snapshot, target, input_data,
                                                operation="release")
            if result.state != "completed":
                return process.ProcessResult("failed", None, b"", result.reason)
            return result
        result = process.run(command, env, cwd, timeout, output_limit, STDERR_MAX_BYTES,
                             input_data, cancelled=cancellation_requested)
        if result.state != "completed":
            return result._replace(returncode=None)
        return result
    except (GitReadError, OSError, process.ProcessError) as exc:
        return process.ProcessResult("failed", None, b"", str(exc))
