# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bind the fixed executable source set for one security command."""

from __future__ import annotations

from pathlib import Path

PACKAGE_FILES = ("__init__.py", "loading.py")
_PREFIX = "dev/tools/"
_BOOTSTRAP = ("security.py", "_security/core/__init__.py", "_security/core/loading.py", "tool_startup.py")
_SOURCE_LIMIT = 1024 * 1024
_CONTENT = tuple("_security/content/" + name for name in (
    "__init__.py", "text.py", "selection.py", "report.py"))
_SWEEP = tuple("_security/sweep/" + name for name in (
    "__init__.py", "policy.py", "workspace.py", "git.py", "results.py", "compatibility.py"))
_PROCESS = ("_bounded/inspection.py", *("_bounded/process/" + name for name in (
    "__init__.py", "supervision.py", "jobs.py", "posix.py", "windows.py")))
_FILES = tuple("_bounded/files/" + name for name in (
    "__init__.py", "windows.py", "checked.py", "regular.py"))
_NETWORK = (
    "_security/network/__init__.py",
    "_security/network/report.py",
    "_security/network/net.py",
    "_security/network/policy.py",
)
# The Git reader's package files, as its PACKAGE_FILES names them; the loader
# refuses a set that differs.
_GIT_READ = tuple("_git_read/" + name for name in (
    "__init__.py", "state.py", "paths.py", "worker.py", "reads.py", "hook_index.py"))
_KERNEL = (*_PROCESS, *_FILES, *_GIT_READ)
_COMMAND_FILES = {
    "content": (*_KERNEL, *_CONTENT),
    "sweep": (*_KERNEL, *_SWEEP),
    "audit": (
        *_KERNEL, *_CONTENT, "_security/languages/__init__.py",
        "_security/languages/python/__init__.py", "_security/audit/__init__.py",
    ),
    "verify": (*_PROCESS, "_security/verify/__init__.py"),
    "api": (*_NETWORK, "_security/network/api.py"),
    "web": (*_NETWORK, "_security/network/web.py"),
}

from .loading import load_command


def command_source_paths(command):
    """Promises:
    - Return the fixed installed executable paths for the named command,
      including the launcher, core and startup helper.
    - Raise KeyError for an unknown command.
    """
    return tuple(_PREFIX + name for name in (*_BOOTSTRAP, *_COMMAND_FILES[command]))


def load_network_policy(root, startup, sources):
    """Promises:
    - Load the installed policy parser only from supplied verified engine bytes.
    - Refuse a missing engine member without reading executable paths.
    """
    if sources is None:
        raise ValueError("verified network sources are required")
    return load_command("policy", Path(root) / "dev/tools", startup, sources, None,
                        __cairn_startup_source__)


def dispatch(command, args, tool_dir, verified, audit_records, startup_source):
    """Promises:
    - Capture and load only the selected command's fixed executable sources.
    - In a verified dispatch use only the supplied bytes. Refuse a missing
      member before running any command source.
    - Return the selected command's result from the unchanged argument tail.
    """
    dependencies = {}
    if command in ("audit", "verify"):
        dependencies["command_source_paths"] = command_source_paths
    if command == "verify":
        dependencies["load_network_policy"] = load_network_policy
    module = load_command(command, tool_dir, __cairn_startup_api__, verified,
                          audit_records, startup_source, **dependencies)
    return module.main(args)
