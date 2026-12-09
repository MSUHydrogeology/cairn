# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The graph's canary: small checks of what differs between environments.

When the environment changes (a new Python, a new Git, another machine), the graph runs this folder
first. These tests touch Git, the selector, the installer, the file system and the Python standard
library, in a few seconds. They are a useful smoke check, not a complete one.

Guards:
- templates/skills/_lib/git_read.py
- dev/tools/_test_graph/core/select.py
- dev/tools/_test_graph/languages/python/reader.py
- install/scaffold.py
- install/verify_integrity.py
- pyproject.toml

Whole-file guard reasons:
templates/skills/_lib/git_read.py — the canary loads this helper and reads, lists and shows through it on this machine's Git.
dev/tools/_test_graph/core/select.py — the canary runs the selector on a small repository and reads a Promises section with it, as a smoke check of this whole tool.
dev/tools/_test_graph/languages/python/reader.py — the selector reads the canary repository's source through this reader.
install/scaffold.py — the canary runs a whole fresh install through the launcher, as a smoke check of the environment; the engine's own behavior is guarded by the install tests.
install/verify_integrity.py — the canary runs this whole check on a fresh install.
pyproject.toml — the canary reads the canary_folders key of the real project file.

Stdlib only, plus Git on the path.
"""
from __future__ import annotations

import ast
import importlib.util
import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from install import scaffold as s  # noqa: E402
from install import verify_integrity  # noqa: E402

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
_SPEC = importlib.util.spec_from_file_location(
    "_cairn_canary_git_read", ROOT / "templates/skills/_lib/git_read.py")
git_read = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(git_read)


def _git(root, *args):
    subprocess.run(["git", "-c", "commit.gpgsign=false", "-c", "user.name=Canary",
                    "-c", "user.email=canary@example.test", *args],
                   cwd=root, check=True, capture_output=True)


def _small_repo(root, files):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    _git(root, "init", "-q")
    _git(root, "add", ".")
    _git(root, "commit", "-qm", "Seed")
    return root


def test_git_reads_a_committed_file_back_through_the_git_reader(tmp_path):
    _small_repo(tmp_path, {"a.txt": "one\n"})
    assert git_read.read_version(str(tmp_path)).state == "completed"
    result = git_read.run_git(str(tmp_path), ("show", "HEAD:a.txt"))
    assert result.state == "completed" and result.returncode == 0
    assert result.stdout == b"one\n"


def test_the_selector_picks_the_test_that_guards_an_edited_file(tmp_path):
    from dev.tools._test_graph.core import select

    test_text = '"""Guards:\n- dev/component.py\n"""\n\ndef test_it():\n    pass\n'
    _small_repo(tmp_path, {
        "dev/component.py": "def result():\n    return 1\n",
        "tests/test_target.py": test_text,
        "tests/test_other.py": '"""Guards:\n- dev/other.py\n"""\n\ndef test_x():\n    pass\n',
    })
    old = {}
    for name in ("dev/component.py", "tests/test_target.py", "tests/test_other.py"):
        read = git_read.run_git(str(tmp_path), ("show", f"HEAD:{name}"))
        assert read.returncode == 0
        old[name] = read.stdout
    new = {**old, "dev/component.py": b"def result():\n    return 2\n"}
    config = select.load_config(ROOT / "dev/tools")
    assert select.select_tests(old, new, config)["selected"] == ["tests/test_target.py"]


def test_a_fresh_install_passes_the_integrity_check(tmp_path):
    (tmp_path / "profile.yml").write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n")
    assert s.main(["--config", str(tmp_path / "profile.yml"), "--target", str(tmp_path),
                   "--cairn-root", str(ROOT), "--allow-dev"]) == 0
    assert verify_integrity.verify(tmp_path) == 0


def test_a_link_is_seen_as_a_link(tmp_path):
    (tmp_path / "real.txt").write_text("x", encoding="utf-8")
    try:
        os.symlink(tmp_path / "real.txt", tmp_path / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this host cannot create links")
    assert (tmp_path / "link.txt").is_symlink()
    assert not (tmp_path / "real.txt").is_symlink()


def test_a_path_with_a_space_and_non_ascii_letters_survives_git(tmp_path):
    name = "docs/my notes éü日.txt"
    _small_repo(tmp_path, {name: "kept\n"})
    listed = git_read.run_git(str(tmp_path), ("ls-files", "-z"))
    assert listed.stdout.decode("utf-8").split("\0")[0] == name
    assert (tmp_path / name).read_text(encoding="utf-8") == "kept\n"


def test_python_reads_the_project_file_and_a_docstring_section():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert config["tool"]["test_graph"]["canary_folders"]
    tree = ast.parse('"""Module.\n\nPromises:\n- Return one.\n- Stay small.\n"""\n')
    assert "Promises:\n- Return one.\n- Stay small." in ast.get_docstring(tree)
