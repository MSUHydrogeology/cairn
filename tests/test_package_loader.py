# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""One loader for every private package folder, and the refusal each caller gives.

``repo_root.load_package`` loads ``_session/``, ``_meter/`` and ``_intent/`` for
their launchers, and ``_session/`` for the test graph and ``prose_diff.py``.
These tests check the loader's refusals once (a missing folder, a linked
folder, an unknown place, a failed load that leaves no module behind) and the
named refusal of the two callers that had no loader before: the graph and
``prose_diff.py``. The three launchers' refusals are tested in
``test_session_split.py``, ``test_meter_split.py`` and ``test_intents.py``.

Guards:
- dev.tools.tool_startup.load_package
- dev.tools.tool_startup.load_source_package
- dev.tools._test_graph.core.paths.display
- dev/tools/prose_diff.py
- dev.tools._test_graph.core.paths.session_kernel
- dev/tools/prose_diff.py::_escape
- dev/tools/test_graph.py

Whole-file guard reasons:
dev/tools/prose_diff.py — program
dev/tools/test_graph.py — program
"""

from __future__ import annotations

import hashlib
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
TOOLS = ROOT / "dev" / "tools"


def _tools(project: Path, *names: str) -> Path:
    """A project whose tool folder holds the named tool files and folders."""
    tools = project / "dev" / "tools"
    tools.mkdir(parents=True)
    (project / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    for name in names:
        source = TOOLS / name
        if source.is_dir():
            shutil.copytree(source, tools / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(source, tools / name)
    return tools


def _helper(tools: Path):
    spec = importlib.util.spec_from_file_location("loader_test_repo_root_" + str(abs(hash(tools))),
                                                  tools / "tool_startup.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_package_is_loaded_once_and_told_where_it_sits(tmp_path):
    tools = _tools(tmp_path, "tool_startup.py", "_session")
    helper = _helper(tools)
    name = "loader_test_once_" + str(abs(hash(tmp_path)))
    try:
        first = helper.load_package(tools, "_session", name, attrs={"__cairn_marker__": 7})
        assert helper.load_package(tools, "_session", name) is first
        assert first.__cairn_marker__ == 7
        assert first.__cairn_tool_dir__ == tools.resolve()
        assert first.__cairn_tool_rel__ == "dev/tools"
    finally:
        for key in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
            del sys.modules[key]


@pytest.mark.parametrize("damage", ["missing", "linked", "unknown place"])
def test_a_missing_linked_or_misplaced_package_is_refused_and_never_runs(tmp_path, damage):
    tools = _tools(tmp_path / "project", "tool_startup.py", "_session")
    helper = _helper(tools)
    marker = tmp_path / "marker"
    if damage == "missing":
        shutil.rmtree(tools / "_session")
    elif damage == "linked":
        outside = tmp_path / "outside" / "_session"
        outside.mkdir(parents=True)
        (outside / "__init__.py").write_text(f"open({str(marker)!r}, 'w')\n", encoding="utf-8")
        shutil.rmtree(tools / "_session")
        make_symlink(tools / "_session", outside)
    else:
        (tools / "_session" / "__init__.py").write_text(f"open({str(marker)!r}, 'w')\n", encoding="utf-8")
        tools = tmp_path / "elsewhere"
        shutil.copytree(tmp_path / "project" / "dev" / "tools", tools)
        (tmp_path / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    with pytest.raises(RuntimeError) as refused:
        helper.load_package(tools, "_session", "loader_test_refused_" + damage.replace(" ", "_"))
    assert "refusing" in str(refused.value) or "known Cairn place" in str(refused.value)
    assert not marker.exists()


def test_a_package_that_fails_to_load_leaves_no_module_behind(tmp_path):
    tools = _tools(tmp_path, "tool_startup.py", "_session")
    (tools / "_session" / "__init__.py").write_text("raise ImportError('planted')\n", encoding="utf-8")
    helper = _helper(tools)
    with pytest.raises(ImportError):
        helper.load_package(tools, "_session", "loader_test_failed")
    assert not [key for key in sys.modules if key.startswith("loader_test_failed")]


def _source_package(marker: Path) -> dict[str, bytes]:
    """A two-file package whose files each leave a mark when they run."""
    note = f"open({str(marker)!r}, 'a').write(__name__.rpartition('.')[2] + '\\n')\n"
    return {
        "__init__.py": ("PACKAGE_FILES = ('__init__.py', 'member.py')\n" + note
                        + "from . import member\n").encode(),
        "member.py": (note + "VALUE = 'supplied'\n").encode(),
    }


@pytest.mark.parametrize("damage", ["missing", "extra", "renamed", "changed"])
def test_a_source_package_that_is_not_exactly_its_files_is_refused_before_running(tmp_path, damage):
    helper = _helper(_tools(tmp_path / "project", "tool_startup.py"))
    marker = tmp_path / "marker"
    sources = _source_package(marker)
    pins = {name: hashlib.sha256(data).hexdigest() for name, data in sources.items()}
    if damage == "missing":
        del sources["member.py"]
    elif damage == "extra":
        sources["other.py"] = b"VALUE = 1\n"
    elif damage == "renamed":
        sources["other.py"] = sources.pop("member.py")
    else:
        sources["member.py"] += b"VALUE = 'changed'\n"
    with pytest.raises(RuntimeError):
        helper.load_source_package("loader_test_source_refused", tmp_path, sources, pins=pins)
    assert not marker.exists()
    assert not [key for key in sys.modules if key.startswith("loader_test_source_refused")]


def test_a_source_package_runs_only_supplied_bytes_and_never_reads_its_folder(tmp_path):
    helper = _helper(_tools(tmp_path / "project", "tool_startup.py"))
    marker = tmp_path / "marker"
    planted = tmp_path / "planted"
    folder = tmp_path / "package"
    folder.mkdir()
    (folder / "extra.py").write_text(f"open({str(planted)!r}, 'w')\n", encoding="utf-8")
    (folder / "member.py").write_text(f"open({str(planted)!r}, 'w')\nVALUE = 'disk'\n",
                                      encoding="utf-8")
    subprocess.run([sys.executable, "-m", "py_compile", str(folder / "member.py")], check=True)
    sources = _source_package(marker)
    sources["member.py"] += b"try:\n    from . import extra\nexcept ImportError:\n    EXTRA = None\n"
    package = helper.load_source_package("loader_test_source_disk", folder, sources)
    try:
        assert package.member.VALUE == "supplied" and package.member.EXTRA is None
        assert package.__path__ == []
        assert dict(package.__cairn_sources__) == sources
        assert marker.read_text(encoding="utf-8").split() == [package.__name__, "member"]
        assert not planted.exists()
        assert "loader_test_source_disk" not in sys.modules
    finally:
        for key in [k for k in sys.modules if k.startswith("loader_test_source_disk")]:
            del sys.modules[key]


GRAPH_FILES = ("test_graph.py", "tool_startup.py", "_test_graph")


@pytest.mark.parametrize("damage", ["missing", "linked"])
def test_the_graph_stops_with_one_named_line_without_its_session_kernel(tmp_path, damage):
    tools = _tools(tmp_path / "project", *GRAPH_FILES)
    if damage == "linked":
        outside = tmp_path / "outside"
        shutil.copytree(TOOLS / "_session", outside, ignore=shutil.ignore_patterns("__pycache__"))
        make_symlink(tools / "_session", outside)
    done = subprocess.run([sys.executable, str(tools / "test_graph.py"), "select"], cwd=tmp_path / "project",
                          capture_output=True, text=True, check=False)
    assert done.returncode == 2
    assert "test graph: the session kernel (_session/ beside the tools) is missing or linked; refusing to run" \
        in done.stderr
    assert "Traceback" not in done.stderr


@pytest.mark.parametrize("damage", ["missing", "linked"])
def test_prose_diff_exits_2_with_an_incomplete_line_without_its_session_kernel(tmp_path, damage):
    tools = _tools(tmp_path / "project", "prose_diff.py", "tool_startup.py", "git_read.py")
    if damage == "linked":
        outside = tmp_path / "outside"
        shutil.copytree(TOOLS / "_session", outside, ignore=shutil.ignore_patterns("__pycache__"))
        make_symlink(tools / "_session", outside)
    done = subprocess.run([sys.executable, str(tools / "prose_diff.py"), "HEAD", "HEAD"],
                          cwd=tmp_path / "project", capture_output=True, text=True, check=False)
    assert done.returncode == 2
    assert done.stderr.startswith("INCOMPLETE: the session kernel (_session/ beside the tools) is missing or linked")


PLANTED = "a\\b|c\td\u200be\x1b[31m"


def test_the_graph_shows_a_planted_name_through_the_one_session_encoder():
    from dev.tools._test_graph.core import paths
    shown = paths.display(PLANTED)
    assert shown == "a\\x5cb\\x7cc\\x09d\\u200be\\x1b[31m"
    assert all(ch.isprintable() for ch in shown)


def test_prose_diff_shows_a_planted_name_through_the_one_session_encoder():
    spec = importlib.util.spec_from_file_location("loader_test_prose_diff", TOOLS / "prose_diff.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module._escape(PLANTED) == "a\\x5cb\\x7cc\\x09d\\u200be\\x1b[31m"
