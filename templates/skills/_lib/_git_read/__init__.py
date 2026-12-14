# SPDX-License-Identifier: MIT
"""Bounded, offline reads through the operator's host Git executable.

This is a small private implementation helper. Callers supply fixed read forms
and interpret ``ReadResult`` using their own absence/failure policy. It does
not authenticate Git, freeze a repository, or provide a sandbox.

Promises:
- ``run_git`` runs only a read form whose first word is in ``_READ_COMMANDS``
  and refuses the options in ``_FORBIDDEN_ARGS``; a refused form returns a
  ``ReadResult`` with state ``failed`` and an implementation-owned reason.
- ``run_git`` reports every outcome in its ``ReadResult`` and does not raise
  ``GitReadError`` to its caller. A reason is never Git's stderr or repository
  text.
- ``ReadResult.ok`` is true only for state ``completed`` with return code 0, so
  a refused form, an absent Git or a timeout never reads as success.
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

import re
from typing import NamedTuple


HELPER_MAX_BYTES = 256 * 1024
EXECUTABLE_MAX_BYTES = 512 * 1024 * 1024
VERSION_MAX_BYTES = 256
CONFIG_MAX_BYTES = 256 * 1024
ORIGIN_CONFIG_MAX_BYTES = 256 * 1024
ORIGIN_CONFIG_OUTPUT_BYTES = 16 * 1024
ORIGIN_CONFIG_STDERR_BYTES = 4 * 1024
ORIGIN_CONFIG_TIMEOUT_SECONDS = 5.0
ROOTS_MAX_BYTES = 64 * 1024
OUTPUT_MAX_BYTES = 8 * 1024 * 1024
HISTORY_MAX_BYTES = 256 * 1024 * 1024
STDERR_MAX_BYTES = 64 * 1024
DEFAULT_TIMEOUT_SECONDS = 10.0
CLEANUP_SECONDS = 2.0
_TERM_GRACE_SECONDS = 0.1
_MAX_ARG_BYTES = 1024 * 1024
_MAX_REQUEST_BYTES = 2 * 1024 * 1024
BLOB_BATCH_MAX_IDS = 10_000
BLOB_LIMIT_MAX_BYTES = 256 * 1024 * 1024
_BLOB_ID = re.compile(r"[0-9a-f]{40}")
_BLOB_HEADER_BYTES = 80
_MAX_ANCESTORS = 512
_READ_COMMANDS = frozenset({
    "config", "diff", "diff-index", "diff-tree", "for-each-ref",
    "ls-files", "ls-remote", "ls-tree", "log", "rev-parse", "rev-list", "show",
    "status", "cat-file", "describe",
})
_OLD_GIT_REV_PARSE = frozenset({
    ("rev-parse", "--show-toplevel"),
    ("rev-parse", "--absolute-git-dir"),
    ("rev-parse", "--is-inside-work-tree"),
    ("rev-parse", "--path-format=absolute", "--git-common-dir"),
    ("rev-parse", "--verify", "-q", "HEAD"),
    ("rev-parse", "--verify", "HEAD"),
})
_OLD_GIT_CONFIG = frozenset({
    ("config", "--includes", "--null", "--list"),
    ("config", "--list", "--local", "--includes", "--show-origin", "-z"),
    ("config", "-z", "--get-regexp",
     r"core\.filemode|core\.autocrlf|core\.eol|promisor|partialclone"),
})
_HOOK_INDEX_READS = frozenset({
    ("diff", "--cached", "--name-only", "-z"),
    ("diff", "--cached", "--name-status", "-M", "-z"),
    ("ls-files", "-z", "--cached", "--stage"),
})
_CANCEL_CHECK = None  # Set through set_cancel_check; signal handlers only set a flag.


def _cancellation_requested() -> bool:
    checker = _CANCEL_CHECK
    return bool(checker is not None and checker())
HOOK_INDEX_LOCATOR_MAX_BYTES = 64 * 1024
HOOK_INDEX_MAX_BYTES = 64 * 1024 * 1024
_FORBIDDEN_ARGS = (
    "--exec-path", "--upload-pack", "--receive-pack", "--config-env",
    "--ext-diff", "--textconv", "--work-tree", "--output", "--git-path",
)
_ORIGIN_CONFIG_PATTERN = (
    r"^(remote[.]origin[.]url|include[.].*|includeif[.].*)$"
)


class GitReadError(RuntimeError):
    """Fixed local reason for an unavailable or incomplete read."""


class ReadResult(NamedTuple):
    state: str
    returncode: int | None
    stdout: bytes
    reason: str | None = None

    @property
    def ok(self) -> bool:
        """True only for a completed read whose return code is 0."""
        return self.state == "completed" and self.returncode == 0


class _Snapshot(NamedTuple):
    lexical: str
    resolved: str
    identity: tuple[int, int]
    size: int
    mtime_ns: int
    ctime_ns: int
    mode: int
    digest: str


PACKAGE_FILES = ("__init__.py", "paths.py", "posix.py", "windows.py", "reads.py",
                 "hook_index.py")


def set_cancel_check(check) -> None:
    """Promises:
    - Later reads in every file of this package consult *check*, a callable
      that returns true to cancel, or no check when *check* is None.
    """
    global _CANCEL_CHECK
    _CANCEL_CHECK = check


# The files of the package run last: they import the limits and types above.
from . import paths, posix, windows, reads, hook_index  # noqa: E402
from .paths import (  # noqa: E402
    assert_off_target, checked_bytes, component_chain, lstat_chain, select_git,
    snapshot_executable, snapshot_still_matches, worktree_exclusions,
)
from .reads import (  # noqa: E402
    base_environment, capture_process, neutral_cwd, read_blobs, read_hooks_path,
    read_origin_from_config, read_version, run_git, version_probe,
)
from .windows import capture_windows_git  # noqa: E402
from .hook_index import read_hook_index  # noqa: E402
