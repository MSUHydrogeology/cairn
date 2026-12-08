"""Helpers and fixtures that more than one of the regrouped session test files use."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True,
                   capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch) -> Path:
    root = tmp_path.resolve()
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@e.com")
    _git(root, "config", "user.name", "T")
    _git(root, "config", "commit.gpgsign", "false")
    (root / "f.txt").write_text("x", encoding="utf-8")
    _git(root, "add", "f.txt")
    _git(root, "commit", "-q", "-m", "init")
    monkeypatch.delenv("CAIRN_HANDOFF_OWNER", raising=False)
    monkeypatch.setenv("CAIRN_AGENT", "owner")
    monkeypatch.chdir(root)
    return root


_STAND_IN_TEXT = "# a shell startup file, outside the project\n"


def _stand_in(tmp_path: Path) -> Path:
    outside = tmp_path.resolve() / "outside"
    outside.mkdir(exist_ok=True)
    path = outside / "startup-file"
    path.write_text(_STAND_IN_TEXT, encoding="utf-8", newline="\n")
    return path
