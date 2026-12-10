# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""What a Cairn tool relies on from its project-root helper.

A tool loads ``tool_startup.py`` by file path from a known place and asks it for
the root. These tests copy the helper into throwaway trees and check the root
it returns, the error it raises for a wrong layout, and a symlinked tool
folder. They also check the real checkout and both shipped copies.

Guards:
- dev/tools/tool_startup.py
- templates/skills/_lib/tool_startup.py
- templates/modules/default-on/claim_check.py
- dev/.cairn/root-count-allow.json
- tests.check_cairn.root_count_errors

Whole-file guard reasons:
dev/tools/tool_startup.py — the tests run the helper itself from each place it knows.
templates/skills/_lib/tool_startup.py — the template copy is run from the template tree.
templates/modules/default-on/claim_check.py — a second migrated tool, run the same way.
dev/.cairn/root-count-allow.json — the parent-counting check reads the allowlist from this file.
"""

from __future__ import annotations

import importlib.util
import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

REPO = repository_root(Path(__file__))
SOURCE = REPO / "dev" / "tools" / "tool_startup.py"
TEMPLATE = REPO / "templates" / "skills" / "_lib" / "tool_startup.py"


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(
        f"repo_root_{abs(hash(str(path)))}", path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _tree(root: Path, folder: tuple[str, ...], *, agents: bool = True) -> Path:
    """Return a tree with the helper copied into *folder*; AGENTS.md at root."""
    root.mkdir(parents=True, exist_ok=True)
    if agents:
        (root / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    place = root.joinpath(*folder)
    place.mkdir(parents=True)
    shutil.copy(SOURCE, place / "tool_startup.py")
    return place / "tool_startup.py"


def test_checkout_copies_are_byte_identical() -> None:
    assert SOURCE.read_bytes() == TEMPLATE.read_bytes()


def test_source_loader_registration_and_failure_cleanup(tmp_path: Path) -> None:
    loader = _load(SOURCE).load_source
    path = tmp_path / "module.py"
    name = "_cairn_source_loader_test"
    source = b"import sys\nregistered = sys.modules.get(__name__) is not None\n"
    ordinary = loader(name, path, source)
    assert ordinary.__file__ == str(path) and not ordinary.registered
    assert name not in sys.modules
    try:
        registered = loader(name, path, source, register=True)
        assert registered.registered and sys.modules[name] is registered
        with pytest.raises(ValueError):
            loader(name, path, b"raise ValueError('failed')\n", register=True)
        assert name not in sys.modules
    finally:
        sys.modules.pop(name, None)


def test_dev_tools_place_returns_its_root(tmp_path: Path) -> None:
    helper = _tree(tmp_path, ("dev", "tools"))
    assert _load(helper).repo_root() == tmp_path.resolve()


def test_template_place_returns_its_root(tmp_path: Path) -> None:
    helper = _tree(tmp_path, ("templates", "skills", "_lib"))
    assert _load(helper).repo_root() == tmp_path.resolve()


def test_real_checkout_returns_repository_root() -> None:
    assert _load(SOURCE).repo_root() == REPO


def test_wrong_layout_names_computed_root_and_file(tmp_path: Path) -> None:
    helper = _tree(tmp_path, ("dev", "tools"), agents=False)
    with pytest.raises(FileNotFoundError) as caught:
        _load(helper).repo_root()
    message = str(caught.value)
    assert str(tmp_path.resolve()) in message
    assert str(helper.resolve()) in message


def test_unknown_folder_raises_and_names_the_file(tmp_path: Path) -> None:
    helper = tmp_path / "scripts" / "tool_startup.py"
    helper.parent.mkdir(parents=True)
    (tmp_path / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    shutil.copy(SOURCE, helper)
    with pytest.raises(FileNotFoundError) as caught:
        _load(helper).repo_root()
    assert str(helper.resolve()) in str(caught.value)


def test_symlinked_tool_folder_resolves_to_real_place(tmp_path: Path) -> None:
    real = tmp_path / "real"
    helper = _tree(real, ("dev", "tools"))
    link = tmp_path / "linked"
    make_symlink(link, helper.parent)
    assert _load(link / "tool_startup.py").repo_root() == real.resolve()


@pytest.mark.parametrize(
    "folder", [("dev", "tools"), ("templates", "skills", "_lib")]
)
def test_tool_dir_returns_the_folder_holding_the_helper(
    tmp_path: Path, folder: tuple[str, ...]
) -> None:
    helper = _tree(tmp_path, folder)
    assert _load(helper).tool_dir() == helper.parent.resolve()


def test_tool_dir_follows_a_symlinked_tool_folder_to_the_real_place(
    tmp_path: Path,
) -> None:
    real = tmp_path / "real"
    helper = _tree(real, ("dev", "tools"))
    link = tmp_path / "linked"
    make_symlink(link, helper.parent)
    assert _load(link / "tool_startup.py").tool_dir() == helper.parent.resolve()


def test_tool_dir_refuses_an_unknown_place_and_a_root_without_agents(
    tmp_path: Path,
) -> None:
    unknown = tmp_path / "a" / "scripts" / "tool_startup.py"
    unknown.parent.mkdir(parents=True)
    (tmp_path / "a" / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    shutil.copy(SOURCE, unknown)
    with pytest.raises(FileNotFoundError) as caught:
        _load(unknown).tool_dir()
    assert str(unknown.resolve()) in str(caught.value)
    helper = _tree(tmp_path / "b", ("dev", "tools"), agents=False)
    with pytest.raises(FileNotFoundError):
        _load(helper).tool_dir()


@pytest.mark.parametrize(
    "copy",
    [
        "templates/modules/default-on/claim_check.py",
    ],
)
def test_template_folder_copy_finds_the_checkout_root(copy: str) -> None:
    namespace = runpy.run_path(str(REPO / copy), run_name="template_copy_check")
    assert namespace["_REPO_ROOT"] == REPO


def test_known_positive_shows_all_four_parent_counting_shapes(tmp_path: Path) -> None:
    sys.path.insert(0, str(REPO / "tests"))
    try:
        import check_cairn
    finally:
        sys.path.pop(0)
    fixture = REPO / "tests" / "fixtures" / "root_count_shapes.py"
    shapes = {shape for _line, shape in check_cairn.root_count_shapes(fixture.read_text(encoding="utf-8"))}
    assert shapes == {"parents[N]", ".parent.parent", "dirname(dirname(", "folder-name test"}
    tool = tmp_path / "dev" / "tools" / "counted.py"
    tool.parent.mkdir(parents=True)
    shutil.copy(fixture, tool)
    assert len(check_cairn.root_count_errors(tmp_path)) == 4


def test_layout_command_checks_new_scopes_and_honors_an_exact_exception(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    paths = ["tests/counted.py", "install/counted.py", "dev/release/counted.py"]
    for rel in paths:
        path = tmp_path / rel
        path.parent.mkdir(parents=True)
        path.write_text("root = here.parents[1]\n", encoding="utf-8")

    command = [sys.executable, "-B", str(REPO / "tests/check_cairn.py"),
               "--layout-only", "--root", str(tmp_path)]
    refused = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert refused.returncode == 1, refused.stderr
    assert all(f"parent counting at {rel}:" in refused.stderr for rel in paths)

    allowed = tmp_path / "dev/.cairn/root-count-allow.json"
    allowed.parent.mkdir()
    allowed.write_text(json.dumps({"allow": [{"path": paths[1], "reason": "fixture"}]}), encoding="utf-8")
    narrowed = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, timeout=20)
    assert narrowed.returncode == 1, narrowed.stderr
    assert f"parent counting at {paths[1]}:" not in narrowed.stderr
    assert all(f"parent counting at {rel}:" in narrowed.stderr for rel in (paths[0], paths[2]))
