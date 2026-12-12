# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Meter launcher loads its ``_meter/`` package from the right place.

``meter.py`` is a short launcher over the private ``_meter/`` folder. These tests
check how it loads that folder (once, from its own
folder only, refusing a link, an outside folder or a missing one, and answering
with the closed `unavailable` receipt), how a patch on a launcher name reaches
the code that moved, and that every file of the package has install rows.

Guards:
- templates/skills/_lib/meter.py
- templates/skills/_lib/_meter/__init__.py
- templates/skills/_lib/_meter/report.py
- templates/skills/_lib/_meter/readers.py
- templates/skills/_lib/_meter/scan.py
- templates/skills/_lib/_meter/ledger.py
- templates/skills/_lib/_meter/pricing.py
- templates/skills/_lib/_meter/stages.py
- templates/skills/_lib/_meter/linereader.py
- templates/skills/_lib/_meter/config.py
- templates/skills/_lib/tool_startup.py
- templates/skills/_lib/_session/__init__.py
- templates/skills/_lib/_session/contained.py
- templates/skills/_lib/_session/encoder.py
- templates/skills/_lib/_session/end.py
- templates/skills/_lib/_session/environment.py
- templates/skills/_lib/_session/git_state.py
- templates/skills/_lib/_session/handoff.py
- templates/skills/_lib/_session/interpreter.py
- templates/skills/_lib/_session/lock.py
- templates/skills/_lib/_session/shared.py
- templates/skills/_lib/_session/skill_copies.py
- templates/skills/_lib/_session/start.py
- install/_scaffold/lockfile.py::_facade_engine_dir
- install/_scaffold/config.py::installed_skills
- install/_scaffold/config.py::offers_meter
- install._scaffold.config._SKILLS_MAPPINGS
- install/_scaffold/layout_catalog.py

Whole-file guard reasons:
templates/skills/_lib/tool_startup.py — the fixture copies this helper and the meter launcher executes it to load its packages.
templates/skills/_lib/_session/__init__.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/contained.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/encoder.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/end.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/environment.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/git_state.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/handoff.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/interpreter.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/lock.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/shared.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/skill_copies.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/_session/start.py — the fixture copies this session component, which the loaded package imports before the launcher succeeds or refuses.
templates/skills/_lib/meter.py — the tests load this launcher, run it and compare its refusals.
templates/skills/_lib/_meter/__init__.py — the package the launcher loads; the tests load it through the launcher.
templates/skills/_lib/_meter/report.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/readers.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/scan.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/ledger.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/pricing.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/stages.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/linereader.py — the component the package imports; the refusal tests load it with the package.
templates/skills/_lib/_meter/config.py — the component the package imports; the refusal tests load it with the package.
install/_scaffold/layout_catalog.py — the layout rows of the package files are read from it.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from install._scaffold import config, lockfile
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
LIB = ROOT / "templates" / "skills" / "_lib"
LAUNCHER = LIB / "meter.py"


def _load(path: Path, name: str = "cairn_meter_split_under_test"):
    """Load a launcher by path, unregistered, as ``archive.py`` and most tests do."""
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _install(project: Path) -> Path:
    """Put the Meter, its package and its helpers in ``project/dev/tools``."""
    tools = project / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (project / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    for name in ("meter.py", "tool_startup.py"):
        shutil.copy2(LIB / name, tools / name)
    for package in ("_meter", "_session"):
        shutil.copytree(LIB / package, tools / package,
                        ignore=shutil.ignore_patterns("__pycache__"))
    return tools


def _run(tools: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(tools / "meter.py"), *args],
                          capture_output=True, text=True, check=False,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def _closed_receipt(done: subprocess.CompletedProcess) -> None:
    assert done.returncode == 5, done.stdout + done.stderr
    receipt = json.loads(done.stdout)
    assert receipt == {"schema": "cairn-meter-refresh/1", "status": "unavailable",
                       "reason": "unavailable", "coverage": "unknown"}
    assert "Traceback" not in done.stderr and "partial" not in done.stdout


# --- one package per launcher path -----------------------------------------


def test_two_loads_of_one_launcher_share_one_package():
    first, second = _load(LAUNCHER, "split_first"), _load(LAUNCHER, "split_second")
    assert first._package is second._package


def test_a_launcher_at_another_path_gets_its_own_package(tmp_path):
    tools = _install(tmp_path)
    here, other = _load(LAUNCHER), _load(tools / "meter.py")
    assert here._package is not other._package


# --- the package is trusted only from the launcher's own folder ------------


def test_a_missing_package_gives_the_closed_unavailable_receipt(tmp_path):
    tools = _install(tmp_path)
    shutil.rmtree(tools / "_meter")
    _closed_receipt(_run(tools, "refresh", "--json"))


@pytest.mark.parametrize("damage", ["missing", "linked"])
def test_a_missing_or_linked_session_kernel_gives_the_closed_unavailable_receipt(tmp_path, damage):
    tools = _install(tmp_path / "project")
    shutil.rmtree(tools / "_session")
    if damage == "linked":
        make_symlink(tools / "_session", LIB / "_session")
    _closed_receipt(_run(tools, "refresh", "--json"))


def test_a_stale_pulse_beside_the_launcher_is_never_loaded(tmp_path):
    tools = _install(tmp_path)
    marker = tmp_path / "marker"
    (tools / "pulse.py").write_text(f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    done = _run(tools, "refresh", "--json")
    assert not marker.exists()
    assert "Traceback" not in done.stderr


def test_a_linked_package_is_refused_and_its_code_never_runs(tmp_path):
    tools = _install(tmp_path / "project")
    outside = tmp_path / "outside" / "_meter"
    outside.mkdir(parents=True)
    marker = tmp_path / "marker"
    (outside / "__init__.py").write_text(
        f"open({str(marker)!r}, 'w').write('ran')\n", encoding="utf-8")
    shutil.rmtree(tools / "_meter")
    make_symlink(tools / "_meter", outside)
    _closed_receipt(_run(tools, "refresh", "--json"))
    assert not marker.exists()


def test_the_status_line_is_closed_when_the_package_is_missing(tmp_path):
    tools = _install(tmp_path)
    shutil.rmtree(tools / "_meter")
    done = _run(tools, "--json")
    assert done.returncode == 5 and json.loads(done.stdout)["collection"] == "unavailable"
    assert "Traceback" not in done.stderr


def test_a_launcher_outside_a_known_cairn_place_is_refused(tmp_path):
    tools = tmp_path / "tools"
    tools.mkdir()
    (tmp_path / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    donor = _install(tmp_path / "donor")
    for item in donor.iterdir():
        if item.is_dir():
            shutil.copytree(item, tools / item.name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            (tools / item.name).write_bytes(item.read_bytes())
    _closed_receipt(_run(tools, "refresh", "--json"))


def test_a_launcher_imported_without_its_package_raises_instead_of_loading_nothing(tmp_path):
    tools = _install(tmp_path)
    shutil.rmtree(tools / "_meter")
    with pytest.raises(RuntimeError):
        _load(tools / "meter.py")


# --- a patch on the launcher reaches the moved code ------------------------


def test_a_patch_on_a_launcher_name_reaches_the_code_that_moved(monkeypatch):
    module = _load(LAUNCHER)
    monkeypatch.setattr(module, "_fixed_user_home", lambda: Path("/nowhere"))
    assert module._package.config._fixed_user_home() == Path("/nowhere")


def test_a_name_set_in_the_namespace_dictionary_reaches_the_code_that_moved_when_main_runs(monkeypatch):
    module = _load(LAUNCHER)
    original = module._package.config._now_utc
    module.main.__globals__["_now_utc"] = lambda: "patched"
    monkeypatch.setattr(sys, "argv", ["meter.py", "--json"])
    monkeypatch.setattr(module._package.scan, "_main", lambda: 0)
    try:
        assert module.main() == 0
        assert module._package.config._now_utc() == "patched"
    finally:
        module._package.config._now_utc = original


# --- the public call archive uses ------------------------------------------


def test_plan_costs_is_a_public_call_of_the_launcher():
    module = _load(LAUNCHER)
    assert callable(module.plan_costs)


# --- install rows ----------------------------------------------------------


def test_every_package_file_has_install_and_layout_rows():
    files = sorted(path.name for path in (LIB / "_meter").glob("*.py"))
    assert files, "the package folder holds no files"
    installed = {src for src, _dst, _verbatim in config._SKILLS_MAPPINGS}
    text = (ROOT / "install" / "_scaffold" / "layout_catalog.py").read_text(encoding="utf-8")
    for name in files:
        assert f"skills/_lib/_meter/{name}" in installed, name
        assert f"templates/skills/_lib/_meter/{name}" in text, name
    extra = {src.rsplit("/", 1)[1] for src in installed
             if src.startswith("skills/_lib/_meter/")}
    assert extra == set(files), "a row names a file the package does not hold"


def test_the_package_files_leave_with_the_usage_tools_on_the_notebook_path():
    kept = {dst for _src, dst, _verbatim in config.installed_skills("scientific-starter")}
    assert not {dst for dst in kept if dst.startswith("dev/tools/_meter/")}
    assert {dst for _src, dst, _v in config.installed_skills(None)} >= {
        "dev/tools/_meter/__init__.py", "dev/tools/_meter/config.py",
        "dev/tools/_meter/report.py"}


def test_the_lockfile_treats_the_package_as_the_launchers_engine():
    assert lockfile._facade_engine_dir("dev/tools/meter.py") == "dev/tools/_meter"
