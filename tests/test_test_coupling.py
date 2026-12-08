"""Advisory test-coupling report: which tests reach project internals.

Guards:
- dev/tools/test_coupling.py
- templates/modules/team-gated/test_coupling.py
- examples/scientific-minimal/test_water_budget.py
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install._install_one
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config.load_config

Whole-file guard reasons:
dev/tools/test_coupling.py -- every case but one runs this file as a subprocess, and the last reads its source for forbidden import mechanisms.
templates/modules/team-gated/test_coupling.py -- the installed copy that the first case runs is this file.
examples/scientific-minimal/test_water_budget.py -- the installed tool scans it and the test expects zero private reach and no missing promises.
"""
from __future__ import annotations

import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))
from install.scaffold import main as scaffold_main  # noqa: E402
from tests._windows_programs import make_symlink


TOOL = CAIRN_ROOT / "dev" / "tools" / "test_coupling.py"


def _project(tmp_path: Path, test_source: str = '"""Tests.\n\nPromises:\n- returns a value\n"""\n') -> Path:
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "component.py").write_text(
        "from pathlib import Path\nPath('executed').write_text('yes')\n", encoding="utf-8")
    (root / "tests" / "test_unit.py").write_text(test_source, encoding="utf-8")
    return root


def _run(root: Path, *args: str, tool: Path = TOOL) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(tool), "--root", str(root), *args],
        cwd=root, text=True, capture_output=True, check=False,
    )


def _rows(result: subprocess.CompletedProcess[str]) -> list[dict[str, object]]:
    lines = result.stdout.splitlines()
    start = lines.index("Files, worst first:") + 1
    rows = []
    for line in lines[start:]:
        if line == "Scan failures:":
            break
        if line.startswith("{"):
            rows.append(json.loads(line))
    return rows


def test_resolves_project_aliases_and_private_imports_without_running_project(tmp_path: Path) -> None:
    source = '''"""Tests.\n\nGuards:\n- component.py\n"""\nimport component as comp\nfrom component import _hidden as hidden\nfrom namespace_pkg import worker as worker\ncomp._secret()\ncomp.__dunder__()\nhidden()\nworker._secret()\n'''
    root = _project(tmp_path, source)
    namespace = root / "namespace_pkg"
    namespace.mkdir()
    (namespace / "worker.py").write_text(
        "from pathlib import Path\nPath('namespace-executed').write_text('yes')\n",
        encoding="utf-8",
    )
    local = root / "examples" / "minimal"
    local.mkdir(parents=True)
    (local / "water_budget.py").write_text(
        "from pathlib import Path\nPath('local-executed').write_text('yes')\n",
        encoding="utf-8",
    )
    (local / "test_local.py").write_text(
        'import water_budget as budget\n'
        'from water_budget import _hidden as hidden\n'
        'budget._secret()\nhidden()\n',
        encoding="utf-8",
    )
    installed_root = tmp_path / "installed"
    installed_root.mkdir()
    cfg = installed_root / "profile.yml"
    cfg.write_text(
        "project_name: CouplingTest\ntest_command: pytest\nmodules:\n"
        "  - test-graph\n", encoding="utf-8",
    )
    assert scaffold_main(
        ["--config", str(cfg), "--target", str(installed_root),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    ) == 0
    installed_tool = installed_root / "dev" / "tools" / "test_coupling.py"
    result = _run(root, tool=installed_tool)
    assert result.returncode == 0
    assert _rows(result) == [
        {"path": "tests/test_unit.py", "private_reach": 3,
         "missing_promises": False},
        {"path": "examples/minimal/test_local.py", "private_reach": 2,
         "missing_promises": True},
    ]
    assert not (root / "executed").exists()
    assert not (root / "namespace-executed").exists()
    assert not (root / "local-executed").exists()

    cairn_root = CAIRN_ROOT
    sample = _run(cairn_root, tool=installed_tool)
    assert sample.returncode == 0
    example = next(
        row for row in _rows(sample)
        if row["path"] == "examples/scientific-minimal/test_water_budget.py"
    )
    assert example == {
        "path": "examples/scientific-minimal/test_water_budget.py",
        "private_reach": 0,
        "missing_promises": False,
    }


def test_ignores_test_helpers_and_counts_missing_promise_lists(tmp_path: Path) -> None:
    root = _project(
        tmp_path,
        '"""Tests.\n\nGuards:\n\nNotes:\n- unrelated bullet\n"""\n'
        "import test_helper as helper\nimport conftest as fixtures\n"
        "helper._secret()\nfixtures._setup()\n",
    )
    (root / "tests" / "test_helper.py").write_text("def _secret(): pass\n", encoding="utf-8")
    (root / "tests" / "conftest.py").write_text("def _setup(): pass\n", encoding="utf-8")
    (root / "tests" / "test_legacy.py").write_text(
        '"""Tests.\n\nGuards:\n\nPromises:\n- legacy behavior\n"""\n',
        encoding="utf-8",
    )
    result = _run(root, "--strict")
    assert result.returncode == 1
    rows = {row["path"]: row for row in _rows(result)}
    assert rows["tests/test_unit.py"]["private_reach"] == 0
    assert rows["tests/test_unit.py"]["missing_promises"] is True
    assert rows["tests/test_legacy.py"]["missing_promises"] is False
    assert "tests/test_helper.py" in rows


def test_reports_parse_decode_and_out_of_root_link_failures_with_escaped_paths(tmp_path: Path) -> None:
    root = _project(tmp_path)
    weird_name = "test_line\u2028break.py" if os.name == "nt" else "test_line\nbreak.py"
    weird = root / "tests" / weird_name
    weird.write_text("def broken(:\n", encoding="utf-8")
    (root / "tests" / "test_bad_encoding.py").write_bytes(b"\xff")
    outside = tmp_path / "outside.py"
    outside.write_text("pass\n", encoding="utf-8")
    make_symlink(root / "tests" / "test_escape.py", outside)
    result = _run(root)
    assert result.returncode == 0
    failures = result.stdout.split("Scan failures:\n", 1)[1]
    expected_failure = f"parse:tests/{weird_name}:SyntaxError"
    assert json.dumps(expected_failure, ensure_ascii=True) in failures
    assert '"decode:tests/test_bad_encoding.py:UnicodeDecodeError"' in failures
    assert '"link:tests/test_escape.py"' in failures
    assert outside.read_text(encoding="utf-8") == "pass\n"


def test_strict_mode_fails_for_private_reach_but_advisory_mode_stays_zero(tmp_path: Path) -> None:
    root = _project(tmp_path, '"""Tests.\n\nPromises:\n- promise\n"""\nimport component as c\nc._private()\n')
    assert _run(root).returncode == 0
    strict = _run(root, "--strict")
    assert strict.returncode == 1
    assert _rows(strict)[0]["private_reach"] == 1


# Declared exception (internal hook): injects RecursionError through internal hook _Reach.visit (monkeypatched on a runpy namespace) because no ordinary file overflows the walker; the trai.
def test_reports_recursion_failures_and_tool_has_no_import_execution_mechanism(
    tmp_path: Path, monkeypatch,
) -> None:
    root = _project(tmp_path)
    namespace = runpy.run_path(str(TOOL), run_name="test_coupling_probe")
    monkeypatch.setattr(namespace["_Reach"], "visit", lambda self, tree: (_ for _ in ()).throw(RecursionError()))
    rows, failures = namespace["scan"](root)
    assert rows == []
    assert failures == ["parse:tests/test_unit.py:RecursionError"]
    source = TOOL.read_text(encoding="utf-8")
    assert "importlib" not in source
    assert "find_spec" not in source
    assert "import_module" not in source
    assert "__import__" not in source


def test_resolves_declared_package_roots_and_skips_dev_tools_and_separate_trees(tmp_path: Path) -> None:
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "frontend" / "helper").mkdir(parents=True)
    (root / "dev" / "tools").mkdir(parents=True)
    (root / "pyproject.toml").write_text(
        '[tool.test_graph]\nroots = [{path = "tests", kind = "tests"},'
        ' {path = "frontend", kind = "package", name = "lhm_frontend"}]\n', encoding="utf-8")
    (root / "frontend" / "__init__.py").write_text("", encoding="utf-8")
    (root / "frontend" / "helper" / "__init__.py").write_text("", encoding="utf-8")
    (root / "frontend" / "helper" / "feature.py").write_text("def _w(): pass\n", encoding="utf-8")
    body = "feature._w()\n"
    (root / "tests" / "test_bare.py").write_text("from helper import feature\n" + body, encoding="utf-8")
    (root / "tests" / "test_named.py").write_text(
        "from lhm_frontend.helper import feature\n" + body, encoding="utf-8")
    (root / "dev" / "tools" / "test_graph_run.py").write_text(
        "from helper import feature\n" + body, encoding="utf-8")
    for tree, marker in (("worktree", ".git"), ("env", "pyvenv.cfg")):
        (root / tree / "tests").mkdir(parents=True)
        (root / tree / marker).write_text("", encoding="utf-8")
        (root / tree / "tests" / "test_copy.py").write_text(
            "from helper import feature\n" + body, encoding="utf-8")
    rows = {row["path"]: row["private_reach"] for row in _rows(_run(root))}
    assert rows == {"tests/test_bare.py": 1, "tests/test_named.py": 1}
