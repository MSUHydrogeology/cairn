# SPDX-License-Identifier: MIT
"""Bounded, offline reads through the operator's host Git executable.

This is a small private implementation helper. Callers supply fixed read forms
and interpret ``ReadResult`` using their own absence/failure policy. It does
not authenticate Git, freeze a repository, or provide a sandbox.

Promises:
- ``ReadResult.ok`` is true only for state ``completed`` with return code 0, so
  a refused form, an absent Git or a timeout never reads as success.
"""

from .state import (
    BLOB_BATCH_MAX_IDS, BLOB_LIMIT_MAX_BYTES, CONFIG_MAX_BYTES,
    DEFAULT_TIMEOUT_SECONDS, EXECUTABLE_MAX_BYTES, HELPER_MAX_BYTES,
    HISTORY_MAX_BYTES, HOOK_INDEX_LOCATOR_MAX_BYTES, HOOK_INDEX_MAX_BYTES,
    ORIGIN_CONFIG_MAX_BYTES, ORIGIN_CONFIG_OUTPUT_BYTES, ORIGIN_CONFIG_STDERR_BYTES,
    ORIGIN_CONFIG_TIMEOUT_SECONDS, OUTPUT_MAX_BYTES, ROOTS_MAX_BYTES,
    STDERR_MAX_BYTES, VERSION_MAX_BYTES, ReadResult, Snapshot,
    cancellation_requested, set_cancel_check,
    _BLOB_HEADER_BYTES, _BLOB_ID, _FORBIDDEN_ARGS, _HOOK_INDEX_READS,
    _MAX_ARG_BYTES, _MAX_REQUEST_BYTES, _OLD_GIT_CONFIG, _OLD_GIT_REV_PARSE,
    _ORIGIN_CONFIG_PATTERN, _READ_COMMANDS,
)

files = __cairn_files__
process = __cairn_process__
GitReadError = files.FileError

PACKAGE_FILES = ("__init__.py", "state.py", "paths.py", "worker.py", "reads.py",
                 "hook_index.py")


# The files of the package run last: they import the limits and types above.
from . import paths, worker, reads, hook_index  # noqa: E402
from .paths import (  # noqa: E402
    assert_off_target, select_git,
    snapshot_executable, snapshot_still_matches, worktree_exclusions,
)
from .reads import (  # noqa: E402
    base_environment, capture_process, neutral_cwd, read_blobs, read_hooks_path,
    read_origin_from_config, read_release, read_version, run_git, version_probe,
)
from .worker import capture_windows_git  # noqa: E402
from .hook_index import read_hook_index  # noqa: E402
