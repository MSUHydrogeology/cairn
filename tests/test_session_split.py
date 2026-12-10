# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The session launcher loads its ``_session/`` package from the right place.

``session.py`` is a short launcher over the private ``_session/`` folder. These
tests check how it loads that folder (once, from its own folder only, refusing a
link, an outside folder or a missing one), how a patch on a launcher name
reaches the code that moved, that the tool folder comes from ``tool_startup.py``
and never from a project ``tools/`` folder, and that every file of the package
has install rows.

Guards:
- templates/skills/_lib/session.py
- templates/skills/_lib/_session/__init__.py
- templates/skills/_lib/_session/encoder.py
- install/_scaffold/config.py
- install/_scaffold/layout_catalog.py

Whole-file guard reasons:
templates/skills/_lib/session.py — the tests load this launcher, run it and compare its refusals.
templates/skills/_lib/_session/__init__.py — the package the launcher loads; the tests load it through the launcher.
templates/skills/_lib/_session/encoder.py — the code the launcher reaches; the refusal tests run it through the package.
install/_scaffold/config.py — the install rows of the package files are read from it.
install/_scaffold/layout_catalog.py — the layout rows of the package files are read from it.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from install._scaffold import config, lockfile
from tests._repo_root import repository_root
from tests._session_tree import install_session
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
LIB = ROOT / "templates" / "skills" / "_lib"
LAUNCHER = LIB / "session.py"


def _load(path: Path, name: str = "cairn_session_split_under_test"):
    """Load a launcher by path, unregistered, as ``board.py`` and most tests do."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run(tools: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(tools / "session.py"), *args],
                          capture_output=True, text=True, check=False,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


# --- one package per launcher path -----------------------------------------


def test_two_loads_of_one_launcher_share_one_package_and_lock_state():
    first, second = _load(LAUNCHER, "split_first"), _load(LAUNCHER, "split_second")
    assert first.HandoffLock is second.HandoffLock
    assert first._package is second._package


def test_a_launcher_at_another_path_gets_its_own_package(tmp_path):
    tools = install_session(tmp_path)
    here, other = _load(LAUNCHER), _load(tools / "session.py")
    assert here._package is not other._package
    assert here.HandoffLock is not other.HandoffLock


# --- the package folder is trusted only from the launcher's own folder -----


def test_a_missing_package_is_refused_with_a_plain_line(tmp_path):
    tools = install_session(tmp_path)
    for item in sorted((tools / "_session").iterdir()):
        item.unlink()
    (tools / "_session").rmdir()
    done = _run(tools, "session-start")
    assert done.returncode == 1
    assert "refusing to run" in done.stderr and "Traceback" not in done.stderr


def test_a_linked_package_is_refused_and_its_code_never_runs(tmp_path):
    tools = install_session(tmp_path / "project")
    outside = tmp_path / "outside" / "_session"
    outside.mkdir(parents=True)
    marker = tmp_path / "marker"
    (outside / "__init__.py").write_text(
        f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    for item in sorted((tools / "_session").iterdir()):
        item.unlink()
    (tools / "_session").rmdir()
    make_symlink(tools / "_session", outside)
    done = _run(tools, "session-start")
    assert done.returncode == 1
    assert "link" in done.stderr and "Traceback" not in done.stderr
    assert not marker.exists()


def test_a_launcher_outside_a_known_cairn_place_is_refused(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    (tmp_path / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    install_session(tmp_path / "donor")
    for item in (tmp_path / "donor" / "dev" / "tools").iterdir():
        if item.is_dir():
            (tools / item.name).mkdir()
            for part in item.iterdir():
                (tools / item.name / part.name).write_bytes(part.read_bytes())
        else:
            (tools / item.name).write_bytes(item.read_bytes())
    done = _run(tools, "session-start")
    assert done.returncode == 1
    assert "not in a known Cairn place" in done.stderr
    assert "Traceback" not in done.stderr


def test_a_missing_repo_root_helper_is_refused(tmp_path):
    tools = install_session(tmp_path)
    (tools / "tool_startup.py").unlink()
    done = _run(tools, "session-start")
    assert done.returncode == 1
    assert "tool_startup.py" in done.stderr and "Traceback" not in done.stderr


# --- a patch on the launcher reaches the moved code ------------------------


def test_a_patch_on_a_launcher_name_reaches_the_code_that_moved(monkeypatch):
    module = _load(LAUNCHER)
    monkeypatch.setattr(module, "_today", lambda: "1999-12-31")
    assert module._package.shared._today() == "1999-12-31"
    assert module._do_reflection.__globals__["_today"]() == "1999-12-31"


# --- the tool folder comes from tool_startup.py -------------------------------


def test_the_tool_folder_is_the_one_repo_root_names(tmp_path):
    module = _load(LAUNCHER)
    assert module._tool_folder() == LIB
    assert module._tool_rel() == "templates/skills/_lib"
    installed = _load(install_session(tmp_path) / "session.py")
    assert installed._tool_folder() == (tmp_path / "dev" / "tools").resolve()
    assert installed._tool_rel() == "dev/tools"


def test_a_project_tools_folder_is_never_run_in_place_of_the_tool_folder(tmp_path):
    """A project with its own ``tools/meter.py`` and ``tools/intent.py`` sees
    neither run, whichever way the session tool is installed."""
    project = tmp_path.resolve() / "project"
    tools = install_session(project)
    marks = {}
    (project / "tools").mkdir()
    for name in ("meter", "intent"):
        marks[name] = project / f"{name}-ran"
        (project / "tools" / f"{name}.py").write_text(
            f"open({str(marks[name])!r}, 'w').write('ran')\nprint('{{}}')\n",
            encoding="utf-8")
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q"], cwd=project, check=True)
    subprocess.run([*git, "add", "-A"], cwd=project, check=True)
    subprocess.run([*git, "commit", "-q", "-m", "Handoff"], cwd=project, check=True)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "CAIRN_AGENT": "split-test",
           "CAIRN_HANDOFF_OWNER": "1"}
    for args in (["session-start"], ["session-end"], ["session-end", "--prepare-handoff"],
                 ["session-end", "--handoff"]):
        done = subprocess.run([sys.executable, str(tools / "session.py"), *args],
                              cwd=project, capture_output=True, text=True, env=env)
        if args[-1] == "--handoff":
            # No Meter at the tool folder's own place, so the refresh is
            # skipped with a note and the handoff stops short.
            assert done.returncode == 5 and "Meter refresh failed" in done.stderr
        else:
            assert done.returncode == 0, done.stderr
    assert not any(mark.exists() for mark in marks.values())


# --- install rows ----------------------------------------------------------


def test_every_package_file_has_install_and_layout_rows():
    files = sorted(path.name for path in (LIB / "_session").glob("*.py"))
    assert files, "the package folder holds no files"
    installed = {src for src, _dst, _verbatim in config._SKILLS_MAPPINGS}
    text = (ROOT / "install" / "_scaffold" / "layout_catalog.py").read_text(encoding="utf-8")
    for name in files:
        assert f"skills/_lib/_session/{name}" in installed, name
        assert f"templates/skills/_lib/_session/{name}" in text, name
    extra = {src.rsplit("/", 1)[1] for src in installed
             if src.startswith("skills/_lib/_session/")}
    assert extra == set(files), "a row names a file the package does not hold"


def test_the_lockfile_treats_the_package_as_the_launchers_engine():
    assert lockfile._facade_engine_dir("dev/tools/session.py") == "dev/tools/_session"


# --- the installer's load of the package -----------------------------------


_PROBE = (
    "import sys\n"
    "from install._scaffold import install as engine\n"
    "try:\n"
    "    package = engine._session_package()\n"
    "except Exception as exc:\n"
    "    print('REFUSED:', type(exc).__name__, exc)\n"
    "    sys.exit(3)\n"
    "assert package is engine._session_package(), 'a second load must reuse the first'\n"
    "print('LOADED', package.SkillCopyError.__name__, callable(package.reconcile_skill_copies))\n"
)


def _cairn_copy(tmp_path: Path) -> Path:
    """A throwaway Cairn root: the engine and the session package, nothing else."""
    import shutil
    root = tmp_path / "cairn"
    shutil.copytree(ROOT / "install", root / "install",
                    ignore=shutil.ignore_patterns("__pycache__", "container", "on-ramp"))
    shutil.copytree(LIB / "_session", root / "templates" / "skills" / "_lib" / "_session",
                    ignore=shutil.ignore_patterns("__pycache__"))
    return root


def _probe(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", _PROBE], cwd=root, capture_output=True,
                          text=True, env={**os.environ, "PYTHONPATH": str(root),
                                          "PYTHONDONTWRITEBYTECODE": "1"})


def test_the_installer_loads_the_package_once_and_takes_the_reconciler_from_it(tmp_path):
    done = _probe(_cairn_copy(tmp_path))
    assert done.returncode == 0, done.stdout + done.stderr
    assert "LOADED SkillCopyError True" in done.stdout


def test_the_installer_refuses_a_missing_package(tmp_path):
    import shutil
    root = _cairn_copy(tmp_path)
    shutil.rmtree(root / "templates" / "skills" / "_lib" / "_session")
    done = _probe(root)
    assert done.returncode == 3 and "REFUSED: ScaffoldSecurityError" in done.stdout


def test_the_installer_refuses_a_package_linked_outside_the_cairn_root(tmp_path):
    import shutil
    root = _cairn_copy(tmp_path)
    marker = tmp_path / "marker"
    outside = tmp_path / "outside" / "_session"
    outside.mkdir(parents=True)
    (outside / "__init__.py").write_text(
        f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    folder = root / "templates" / "skills" / "_lib" / "_session"
    shutil.rmtree(folder)
    make_symlink(folder, outside)
    done = _probe(root)
    assert done.returncode == 3 and "REFUSED: ScaffoldSecurityError" in done.stdout
    assert not marker.exists()


def test_the_installer_refuses_a_component_file_linked_outside_the_cairn_root(tmp_path):
    root = _cairn_copy(tmp_path)
    marker = tmp_path / "marker"
    outside = tmp_path / "outside.py"
    outside.write_text(f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    component = root / "templates" / "skills" / "_lib" / "_session" / "lock.py"
    component.unlink()
    make_symlink(component, outside)
    done = _probe(root)
    assert done.returncode == 3 and "REFUSED: ScaffoldSecurityError" in done.stdout
    assert not marker.exists()


def test_the_installer_refuses_a_package_name_it_did_not_register(tmp_path):
    root = _cairn_copy(tmp_path)
    probe = ("import sys, types\n"
             "sys.modules['_cairn_engine_session'] = types.ModuleType('_cairn_engine_session')\n"
             + _PROBE)
    done = subprocess.run([sys.executable, "-c", probe], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(root),
                               "PYTHONDONTWRITEBYTECODE": "1"})
    assert done.returncode == 3 and "REFUSED: ScaffoldSecurityError" in done.stdout


def test_a_failed_load_leaves_no_partial_entry(tmp_path):
    root = _cairn_copy(tmp_path)
    (root / "templates" / "skills" / "_lib" / "_session" / "lock.py").write_text(
        "raise ImportError('planted failure')\n", encoding="utf-8")
    probe = ("import sys\n"
             "from install._scaffold import install as engine\n"
             "try:\n"
             "    engine._session_package()\n"
             "except ImportError:\n"
             "    left = [n for n in sys.modules if n.startswith('_cairn_engine_session')]\n"
             "    print('LEFT', left)\n")
    done = subprocess.run([sys.executable, "-c", probe], cwd=root, capture_output=True, text=True,
                          env={**os.environ, "PYTHONPATH": str(root),
                               "PYTHONDONTWRITEBYTECODE": "1"})
    assert "LEFT []" in done.stdout, done.stdout + done.stderr
