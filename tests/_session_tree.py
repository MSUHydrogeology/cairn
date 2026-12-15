# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Install the session launcher and its package into a throwaway project."""
from __future__ import annotations

import shutil
from pathlib import Path

from tests._repo_root import repository_root

_LIB = repository_root(Path(__file__)) / "templates" / "skills" / "_lib"


def install_session(project: Path, *, lib: Path = _LIB) -> Path:
    """Put the session tool, its package and its helpers in ``project/dev/tools``.

    The tool folder is a known Cairn place, so the project root also gets an
    ``AGENTS.md``. Returns the tool folder.
    """
    tools = project / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (project / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    for name in ("session.py", "tool_startup.py"):
        shutil.copy2(lib / name, tools / name)
    for package in ("_bounded", "_session", "_git_read"):
        shutil.copytree(lib / package, tools / package,
                        ignore=shutil.ignore_patterns("__pycache__"))
    return tools
