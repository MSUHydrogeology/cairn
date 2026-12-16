# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bind the source readers and installer to the checker delivery."""
from __future__ import annotations

from functools import cache
from pathlib import Path

from . import _STARTUP


def repo_root() -> Path:
    """Promises:
    - Resolve the root that owns the checked source delivery. Refuse a folder
      outside a known tool location or a root without AGENTS.md.
    """
    return _STARTUP["repo_root"]()


@cache
def _session():
    return _STARTUP["load_package"](
        _STARTUP["tool_dir"](), "_session", "_cairn_quality_check_session")


def confirmed_path(path: Path, root: Path) -> Path:
    """Promises:
    - Refuse paths outside the root or reached through a linked component.
    - Check the supplied spelling before normalizing it.
    """
    path = path.absolute()
    if _session().path_has_link(path, root=root):
        raise OSError("linked path")
    return path.resolve(strict=False)


def read_bytes(path: Path, root: Path) -> bytes:
    """Promises:
    - Read a regular file through verified components inside the given root.
    - Raise on redirects, unreadable entries or files changed during the read.
    """
    confirmed_path(path, root)
    return _session().read_regular_bytes(path.absolute(), root=root)


def _source_file(name, path, root):
    data = _STARTUP["read_source"](path, 1024 * 1024, root=root)
    return _STARTUP["load_source"](name, path, data)


@cache
def load_prose(command):
    """Promises:
    - Bind the named prose reader from the checker's own delivery.
    """
    tool_dir = _STARTUP["tool_dir"]()
    prose = _source_file("_cairn_quality_prose", tool_dir / "prose.py", tool_dir)
    return prose.load_command(command)


@cache
def content_scan():
    """Promises:
    - Load the content scanner and its members from the checker's own delivery.
    """
    tool_dir = _STARTUP["tool_dir"]()
    folder = tool_dir / "_security/content"
    return _STARTUP["load_source_package"](
        "_cairn_quality_content", folder,
        lambda name: _STARTUP["read_source"](folder / name, 1024 * 1024, root=tool_dir),
        attrs={"__cairn_startup_api__": _STARTUP},
    )


@cache
def installer():
    """Promises:
    - Load the installer's facade and checked engine from this delivery.
    """
    root = repo_root()
    _source_file("_cairn_quality_scaffold", root / "install/scaffold.py", root)
    # The launcher checks the engine's origin and installs its import guard.
    import sys

    return sys.modules["install._scaffold"]
