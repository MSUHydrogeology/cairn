"""Public command-line contract for Cairn's package-free test graph.

Guards:
- dev/tools/test_graph.py
- dev/tools/_test_graph/core/cli.py
- dev/tools/_test_graph/core/select.py
- dev/tools/_test_graph/core/facts.py
- dev/tools/_test_graph/languages/__init__.py
- dev/tools/_test_graph/languages/python/reader.py
- dev/tools/_test_graph/languages/markdown/reader.py
- dev/tools/_test_graph/languages/matlab/reader.py
- dev/tools/_test_graph/core/store.py
- dev/tools/_test_graph/languages/python/plugin.py
- dev/tools/_test_graph/languages/python/runner.py
- dev/tools/_test_graph/core/runner.py
- dev/tools/_test_graph/core/coverage.py
- dev/tools/_test_graph/languages/python/environment.py
- dev/tools/_test_graph/core/certify.py
- dev/tools/_test_graph/core/plugins.py
- dev/tools/_test_graph/languages/interpreted.py
- dev/tools/_test_graph/core/release.py

Whole-file guard reasons:
dev/tools/test_graph.py — the fixture copies and invokes the one command.
dev/tools/_test_graph/core/cli.py — the fixture invokes every verb through the one parser.
dev/tools/_test_graph/core/select.py — the fixture copies the selector.
dev/tools/_test_graph/core/facts.py — the fixture copies the facts the selector and its readers share.
dev/tools/_test_graph/languages/__init__.py — the fixture copies the lookup that names each path's reader.
dev/tools/_test_graph/languages/python/reader.py — the fixture copies the Python reader the selector reads source through.
dev/tools/_test_graph/languages/markdown/reader.py — the fixture copies the Markdown reader the selector reads documents through.
dev/tools/_test_graph/languages/matlab/reader.py — the fixture copies the MATLAB reader the lookup loads beside the others.
dev/tools/_test_graph/core/store.py — the fixture copies the store and runner and calls them directly.
dev/tools/_test_graph/languages/python/plugin.py — the fixture loads the plugin for launch and worker evidence.
dev/tools/_test_graph/languages/python/runner.py — the fixture starts pytest through the runner and folds its results.
dev/tools/_test_graph/languages/interpreted.py — the table every native runner's report check and the fixture's MATLAB run come through.
dev/tools/_test_graph/core/runner.py — the runner interface the fixture's two runners follow.
dev/tools/_test_graph/core/coverage.py — the fixture copies the coverage report implementation.
dev/tools/_test_graph/languages/python/environment.py — the fixture copies the environment admission code.
dev/tools/_test_graph/core/certify.py — the fixture copies the shared verdict code.
dev/tools/_test_graph/core/plugins.py — the fixture exercises the registered pytest entry.
dev/tools/_test_graph/core/release.py — the Python release fixture exercises the release verdict, saved skips and candidate checks together.
"""

import ast
import base64
import hashlib
import io
import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from tests._graph_fixture import _commit_fixture, _git
from tests._repo_root import repository_root
from tests._windows_programs import make_symlink


def test_a_worker_writes_its_report_through_the_session_kernel_and_refuses_a_missing_or_linked_tool_folder(tmp_path):
    from dev.tools._test_graph.languages.python import plugin

    tools = ROOT / "dev" / "tools"
    with pytest.raises(OSError):
        plugin.session_kernel(tmp_path / "absent")
    linked = tmp_path / "linked-tools"
    try:
        make_symlink(linked, tools, target_is_directory=True)
    except (OSError, TypeError):
        pytest.skip("links are not available here")
    with pytest.raises(RuntimeError):
        plugin.session_kernel(linked)


@pytest.mark.parametrize("case, expected", [
    ("pass", "pass"),
    ("error", "fail"),
    ("incomplete", "pass"),
    ("empty", "fail"),
    ("missing", "fail"),
    ("duplicate", None),
    ("passed-and-incomplete", None),
])
def test_native_report_requires_complete_case_outcomes(case, expected):
    from dev.tools._test_graph.languages.matlab import runner as test_graph_matlab
    from dev.tools._test_graph.core import store as runner

    path = "tests/testSteady.m"
    root = Path("/fixture").absolute()
    origin = str(root / path)
    bound = {"driver": str(root / "driver.m"), "setup": str(root / "setup.m")}
    request = {
        **bound, "commit": "a" * 40, "root": str(root),
        "files": [{"path": path, "absolute": origin}],
    }
    runtime = {"matlabroot": "/runtime", "version": "26.1.0.3251617",
               "release": "R2026a", "architecture": "maca64"}
    cases = ["testSteady/first", "testSteady/second"]
    source = {
        "path": path, "origin": origin, "collected": cases,
        "outcomes": [{"name": name, "passed": True, "failed": False,
                      "incomplete": False, "duration": 0.01} for name in cases],
    }
    report = {**bound, **runtime, "protocol": 1, "commit": request["commit"], "files": [source]}

    if case == "error":
        source["outcomes"][0].update(passed=False, failed=True, incomplete=True)
    elif case == "incomplete":
        source["outcomes"][0].update(passed=False, incomplete=True)
    elif case == "empty":
        source.update(collected=[], outcomes=[])
    elif case == "missing":
        source["outcomes"].pop()
    elif case == "duplicate":
        source["outcomes"][1]["name"] = source["outcomes"][0]["name"]
    elif case == "passed-and-incomplete":
        source["outcomes"][0]["incomplete"] = True

    if expected is None:
        with pytest.raises(ValueError):
            test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
        return

    valid = test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
    rows, reason = runner._fold_plugin("matlab", None, [path], int(expected == "fail"), valid, config={})
    assert not reason and rows[path]["outcome"] == expected


ROOT = repository_root(Path(__file__))
CANARY = "tests/unit/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"
FAILURE = "tests/test_failure.py"
PARALLEL = "tests/test_parallel_cases.py"


def _copy_graph_tools(root):
    """Copy the one command, its package, the session kernel, the Git reader, the pytest plugin and the root helper into a fixture's dev/tools."""
    for name in ("test_graph.py", "tool_startup.py", "git_read.py"):
        shutil.copyfile(ROOT / "dev/tools" / name, root / "dev/tools" / name)
    (root / "AGENTS.md").touch()  # the tool folder is a known Cairn place only under a project root
    for package in ("_test_graph", "_session"):
        shutil.copytree(ROOT / "dev/tools" / package, root / "dev/tools" / package,
                        ignore=shutil.ignore_patterns("__pycache__"))


def _test_graph(root, *args, status=0, timeout=120):
    result = subprocess.run([sys.executable, "dev/tools/test_graph.py", *args], cwd=root,
                            capture_output=True, text=True, timeout=timeout, check=False)
    assert result.returncode == status, result.stdout + result.stderr
    return result


def _test_body(marker, outcome):
    return (
        '"""A fixture test.\n\nGuards:\n- dev/component.py\n"""\n'
        'from os import environ\nfrom pathlib import Path\nfrom dev.component import result\n\n'
        'def test_result():\n'
        f'    (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / {marker!r}).touch()\n'
        f'    assert result() == {outcome}\n'
    )


@pytest.fixture
def graph_root(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("GRAPH_FIXTURE_SIGNALS", str(tmp_path))
    # Fixture tests are rewritten in place at the same size, often within one
    # second; a bytecode cache keyed on mtime and size would run the old body.
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    inherited = os.environ.get("PYTHONPATH", "")
    isolated = []
    for entry in inherited.split(os.pathsep):
        if not entry:
            continue
        candidate = Path(entry).resolve()
        if candidate == ROOT or ROOT in candidate.parents:
            continue
        isolated.append(entry)
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(isolated))
    (tmp_path / "dev/tools").mkdir(parents=True)
    (tmp_path / "tests/unit").mkdir(parents=True)
    _copy_graph_tools(tmp_path)
    config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    config = config.partition("\n[tool.test_graph_roster]")[0] + "\n"
    for directory in ("install", "release", "bootstrap", "examples", "docs", "templates"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / ".keep").touch()
    for name in ("AGENTS.md", "CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md",
                 "NOTICE.md", "OPERATOR.md", "README.md", "SECURITY.md"):
        (tmp_path / name).touch()
    (tmp_path / "pyproject.toml").write_text(config, encoding="utf-8")
    (tmp_path / "dev/component.py").write_text("def result():\n    return 1\n", encoding="utf-8")
    for path, marker, value in ((CANARY, "canary-ran", 1), (TARGET, "target-ran", 1),
                                (NEIGHBOR, "neighbor-ran", 1), (FAILURE, "failure-ran", 2)):
        (tmp_path / path).write_text(_test_body(marker, value), encoding="utf-8")
    (tmp_path / PARALLEL).write_text(
        '"""Parallel fixture cases.\n\nGuards:\n- dev/component.py\n"""\n'
        'import pytest\nfrom os import environ\nfrom pathlib import Path\nfrom dev.component import result\n'
        '@pytest.fixture\n'
        'def setup_skip():\n    pytest.skip("fixture setup skip")\n'
        'def test_setup_skip(setup_skip):\n    assert False\n'
        'def test_failure():\n    assert False\n'
        '@pytest.fixture\n'
        'def teardown_case():\n    yield\n'
        '    (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / "teardown-ran").touch()\n'
        'def test_teardown(teardown_case):\n    assert result() == 1\n', encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Seed fixture")
    return tmp_path


def _src_project(root):
    """A small adopter-style repository: a `src/` package, flat tests, a project pyproject."""
    (root / "dev/tools").mkdir(parents=True)
    _copy_graph_tools(root)
    (root / "src/sample").mkdir(parents=True)
    (root / "src/sample/__init__.py").write_text("def value():\n    return 1\n", encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests/test_sample.py").write_text(
        '"""Sample.\n\nGuards:\n- src/sample/__init__.py\n"""\nfrom sample import value\n\n'
        'def test_value():\n    assert value() == 1\n', encoding="utf-8")
    (root / "tests/test_other.py").write_text('"""Other."""\n\ndef test_other():\n    pass\n',
                                              encoding="utf-8")
    (root / "pyproject.toml").write_text('[project]\nname = "sample"\n', encoding="utf-8")
    _git(root, "init", "-q")


def test_init_writes_a_table_with_which_a_src_layout_selects_and_runs_green(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    monkeypatch.delenv("PYTHONPATH", raising=False)
    root = tmp_path
    _src_project(root)
    result = subprocess.run([sys.executable, "dev/tools/test_graph.py", "init"], cwd=root,
                            capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stderr
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert text.startswith('[project]\nname = "sample"\n') and 'pythonpath = ["src"]' in text
    _git(root, "add", ".")
    _git(root, "-c", "user.name=G", "-c", "user.email=g@example.test", "commit", "-qm", "seed")
    (root / "src/sample/__init__.py").write_text("def value():\n    return 1 + 0\n", encoding="utf-8")
    assert "tests/test_sample.py" in _test_graph(root, "select").stdout.splitlines()
    _commit_fixture(root, "src/sample/__init__.py")
    _test_graph(root, "run", "--files", "tests/canary/test_canary.py", "tests/test_sample.py")
    status = _test_graph(root, "status").stdout
    folders = {line.split()[0]: line.split()[2] for line in status.splitlines() if line.startswith("tests/")}
    assert folders == {"tests/": "1", "tests/canary/": "1"}  # green counts: the sample and the canary


def test_a_package_imported_under_another_name_records_from_its_own_folder(tmp_path, monkeypatch):
    """#115: `package-dir = {"lhm_frontend" = "frontend"}` with another copy importable from outside the root."""
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    outside = tmp_path / "outside"
    (outside / "lhm_frontend").mkdir(parents=True)
    (outside / "lhm_frontend/__init__.py").write_text("def value():\n    return 99\n", encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(outside))
    root = tmp_path / "project"
    (root / "frontend").mkdir(parents=True)
    _src_project(root)
    shutil.rmtree(root / "src")
    (root / "frontend/__init__.py").write_text("def value():\n    return 1\n", encoding="utf-8")
    (root / "tests/test_sample.py").write_text(
        '"""Sample.\n\nGuards:\n- frontend/__init__.py\n"""\nfrom lhm_frontend import value\n\n'
        'def test_value():\n    assert value() == 1\n', encoding="utf-8")
    _test_graph(root, "init")
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert '{path = "frontend", kind = "code"}' in text
    (root / "pyproject.toml").write_text(text.replace(
        '{path = "frontend", kind = "code"}', '{path = "frontend", kind = "package", name = "lhm_frontend"}'),
        encoding="utf-8")
    canary = root / "tests/canary/test_canary.py"
    canary.write_text(canary.read_text(encoding="utf-8").replace("['frontend']", "['lhm_frontend']"),
                      encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "-c", "user.name=G", "-c", "user.email=g@example.test", "commit", "-qm", "seed")
    _test_graph(root, "run", "--files", "tests/canary/test_canary.py", "tests/test_sample.py")
    status = _test_graph(root, "status").stdout
    folders = {line.split()[0]: line.split()[2] for line in status.splitlines() if line.startswith("tests/")}
    assert folders == {"tests/": "1", "tests/canary/": "1"}


@pytest.mark.parametrize("case", ["existing-table", "linked-pyproject", "no-tests", "bad-pythonpath"])
def test_init_and_the_table_refuse_unsafe_or_incomplete_setups(tmp_path, case):
    root = tmp_path
    _src_project(root)
    before = (root / "pyproject.toml").read_bytes()
    if case == "existing-table":
        before += b'\n[tool.test_graph]\nroots = []\n'
        (root / "pyproject.toml").write_bytes(before)
    elif case == "linked-pyproject":
        (root / "real.toml").write_bytes(before)
        (root / "pyproject.toml").unlink()
        try:
            make_symlink(root / "pyproject.toml", root / "real.toml")
        except OSError:
            pytest.skip("this host cannot make a symbolic link")
    elif case == "no-tests":
        shutil.rmtree(root / "tests")
    if case == "bad-pythonpath":
        assert _test_graph(root, "init").returncode == 0
        text = (root / "pyproject.toml").read_text(encoding="utf-8")
        (root / "pyproject.toml").write_text(text.replace('pythonpath = ["src"]', 'pythonpath = ["../src"]'),
                                             encoding="utf-8")
        assert "pythonpath" in _test_graph(root, "select", status=2).stderr
        return
    assert "refused" in _test_graph(root, "init", status=2).stderr
    assert (root / "pyproject.toml").read_bytes() == before


def test_the_board_read_follows_a_linked_store_folder_but_refuses_a_linked_file(tmp_path):
    from dev.tools._test_graph.core import select, store as graph_store

    config = select.load_config(ROOT / "dev/tools")
    empty = graph_store._empty_board("0" * 64)
    real = tmp_path / "real"
    real.mkdir()
    (real / graph_store._GRAPH_NAME).write_text(json.dumps(empty | {"keyTable": []}), encoding="utf-8")
    linked_folder = tmp_path / "linked-folder"
    linked_folder.symlink_to(real, target_is_directory=True)
    assert not graph_store._board_file_reason(linked_folder, config=config)
    (real / "elsewhere.json").write_text((real / graph_store._GRAPH_NAME).read_text(encoding="utf-8"), encoding="utf-8")
    (real / graph_store._GRAPH_NAME).unlink()
    (real / graph_store._GRAPH_NAME).symlink_to(real / "elsewhere.json")
    assert graph_store._board_file_reason(real, config=config)


def test_an_empty_board_says_why_with_fixed_text(tmp_path):
    from dev.tools._test_graph.core import select, store as graph_store

    config = select.load_config(ROOT / "dev/tools")
    name = graph_store._GRAPH_NAME
    empty = graph_store._empty_board("0" * 64)
    stored = empty | {"keyTable": []}
    secret = "SECRET-NAME"
    cases = {
        "no graph file is stored for this host": None,
        "cannot be read": "{not json",
        "newer tool code (format 99)": json.dumps(empty | {"format": 99}),
        "fails a shape rule: the top-level keys": json.dumps(stored | {secret: 1}),
        "earlier graph": json.dumps(empty | {"format": 4}),
        "": json.dumps(stored),
    }
    for expected, text in cases.items():
        (tmp_path / name).unlink(missing_ok=True)
        if text is not None:
            (tmp_path / name).write_text(text, encoding="utf-8")
        reason = graph_store._board_file_reason(tmp_path, config=config)
        assert expected in reason if expected else not reason
        assert secret not in reason
    assert graph_store._board_refusal(empty, config=config) == ""
    assert graph_store._valid_board(empty, config=config)


@pytest.mark.parametrize("case, refusal", [
    ("one-in-ini", ""), ("one-in-pyproject", ""), ("ini-without-testpaths-wins", "tests-kept"),
    ("two-in-ini-string", "exactly one folder"), ("two-in-pyproject-list", "exactly one folder"),
    ("nested", "one plain top-level folder"), ("glob", "one plain top-level folder"),
    ("missing", "one plain top-level folder"), ("empty-folder", "no Python test file in tests/"),
])
def test_init_reads_the_one_testpaths_folder_and_refuses_others(tmp_path, case, refusal):
    root = tmp_path
    _src_project(root)
    pyproject = (root / "pyproject.toml")
    if case == "one-in-ini":
        (root / "tests").rename(root / "check")
        (root / "pytest.ini").write_text("[pytest]\ntestpaths = check\n", encoding="utf-8")
    elif case == "one-in-pyproject":
        (root / "tests").rename(root / "check")
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["check"]\n', encoding="utf-8")
    elif case == "ini-without-testpaths-wins":  # pytest reads pytest.ini alone: pyproject's testpaths is not seen
        (root / "pytest.ini").write_text("[pytest]\naddopts = -q\n", encoding="utf-8")
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["check"]\n', encoding="utf-8")
    elif case == "two-in-ini-string":
        (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests other\n", encoding="utf-8")
    elif case == "two-in-pyproject-list":
        pyproject.write_text(pyproject.read_text(encoding="utf-8")
                             + '[tool.pytest.ini_options]\ntestpaths = ["tests", "other"]\n', encoding="utf-8")
    elif case in ("nested", "glob", "missing"):
        (root / "tests/inner").mkdir()
        (root / "tests/inner/test_x.py").write_text("def test_x():\n    pass\n", encoding="utf-8")
        entry = {"nested": "tests/inner", "glob": "te*", "missing": "absent"}[case]
        (root / "pytest.ini").write_text(f"[pytest]\ntestpaths = {entry}\n", encoding="utf-8")
    else:
        shutil.rmtree(root / "tests")
        (root / "tests/__pycache__").mkdir(parents=True)
        (root / "tests/__pycache__/test_cached.py").write_text("", encoding="utf-8")
    before = pyproject.read_bytes()
    if refusal == "tests-kept":
        assert _test_graph(root, "init").returncode == 0
        assert '{path = "tests", kind = "tests"}' in pyproject.read_text(encoding="utf-8")
        return
    if refusal:
        assert refusal in _test_graph(root, "init", status=2).stderr
        assert pyproject.read_bytes() == before and not (root / "tests/canary").exists()
        return
    assert _test_graph(root, "init").returncode == 0
    table = pyproject.read_text(encoding="utf-8")
    assert '{path = "check", kind = "tests"}' in table and '{path = "tests"' not in table
    assert (root / "check/canary/test_canary.py").is_file() and not (root / "tests").exists()


def test_two_worker_run_requires_complete_worker_collections_and_records_outcomes(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    root = graph_root
    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    result = _test_graph(root, "run", "-n", "2", "--files", CANARY, PARALLEL, status=1)
    assert PARALLEL in result.stdout + result.stderr
    assert (root / "teardown-ran").is_file()
    status = _test_graph(root, "status").stdout
    assert "failed" in status and "skipped" in status


def test_remote_graph_keeps_every_temporary_folder_in_the_private_root_and_records_results(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    from dev.tools import remote

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    monkeypatch.chdir(graph_root)
    with tempfile.TemporaryDirectory(prefix="remote-graph-fixture-") as scratch:
        monkeypatch.setattr(tempfile, "tempdir", scratch)
        (graph_root / TARGET).write_text(
            'import os\nfrom pathlib import Path\n'
            'def test_base(tmp_path):\n'
            '    assert tmp_path.is_relative_to(Path(os.environ["TMPDIR"]))\n',
            encoding="utf-8")
        _commit_fixture(graph_root, TARGET)
        words = [sys.executable, "dev/tools/test_graph.py", "run", "-n", "2", "--files", CANARY, TARGET]
        payload = base64.urlsafe_b64encode(json.dumps(["run", words]).encode("ascii")).decode("ascii")
        assert remote.main(["_run_here", payload]) == 0
        assert not list(Path(scratch).iterdir())
    status = _test_graph(graph_root, "status").stdout
    assert "test_target.py:" not in status


def test_pytest_start_makes_its_folder_under_the_process_temp_and_removes_it(graph_root, monkeypatch, tmp_path):
    from dev.tools._test_graph.core import select
    from dev.tools._test_graph.languages.python import runner as python_runner

    private = tmp_path / "private"
    private.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(private))
    config = select.load_config(graph_root / "dev/tools")
    seen = []

    def launch(args, **kwargs):
        seen.append(Path(args[args.index("--graph-results") + 1]).parent)
        return subprocess.CompletedProcess(args, 4)

    monkeypatch.setattr(python_runner, "launch_pytest", launch)
    assert python_runner.start_pytest(graph_root, [TARGET], config=config) == (4, None)
    assert len(seen) == 1 and seen[0].parent == private and not list(private.iterdir())


def test_serial_graph_refuses_configured_workers_before_running_cases(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    path = graph_root / "pyproject.toml"
    text = path.read_text(encoding="utf-8")
    assert "[tool.pytest.ini_options]" not in text
    text += '\n[tool.pytest.ini_options]\naddopts = "-n 2"\n'
    path.write_text(text, encoding="utf-8")
    (graph_root / "tests/conftest.py").write_text(
        'from pathlib import Path\nPath("setup-ran").touch()\n', encoding="utf-8")
    _commit_fixture(graph_root, "pyproject.toml", "tests/conftest.py")
    result = _test_graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert "pytest worker mode did not match the graph request" in result.stderr
    assert not (graph_root / "setup-ran").exists()
    assert not (graph_root / "canary-ran").exists() and not (graph_root / "target-ran").exists()


def test_parallel_graph_refuses_when_pytest_does_not_load_xdist(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    result = _test_graph(graph_root, "run", "-n", "2", "--files", CANARY, TARGET, status=4)
    assert "pytest-xdist" in result.stderr
    assert not (graph_root / "canary-ran").exists() and not (graph_root / "target-ran").exists()


def test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence():
    from dev.tools._test_graph.core import select, store as graph_store
    from dev.tools._test_graph.languages.python import runner as python_runner

    config = select.load_config(ROOT / "dev/tools")
    choice = "tests/test_test_graph_port.py"
    node = choice + "::test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence"
    plugin = str(ROOT / "dev/tools/_test_graph/languages/python/plugin.py")
    data = {
        "plugin": plugin, "packageFile": None, "distribution": "load",
        "workerFiles": [None, None], "workersMissing": 0,
        "workerCollections": {"gw0": [node], "gw1": [node]},
        "workerPlugins": {"gw0": plugin, "gw1": plugin},
        "codeFiles": {}, "workerCodeFiles": [{}, {}],
        "options": dict.fromkeys(python_runner._RESULT_OPTIONS) | {"markexpr": ""},
        "collected": [node], "collectErrors": [], "collectSkips": [],
        "outcomes": {node: "passed"}, "seconds": {}, "skipDetails": {},
    }

    def fold(results, workers=2):
        return python_runner.fold_results(ROOT, [choice], 0, results, workers, "", config=config)

    folded, reason = fold(data)
    assert not reason and folded[choice]["outcome"] == "pass"
    for change in (
        {"workerPlugins": {"gw0": plugin}},
        {"workerPlugins": {"gw0": plugin, "gw1": str(ROOT / "plugin.py")}},
        {"workerCollections": {"gw0": [node], "gw1": [node + "[extra]"]}},
        {"distribution": "each"},
    ):
        assert fold(data | change)[0] is None
    assert fold(data, workers=None)[0] is None

    env = graph_store.test_graph_environment
    observation = env.observe(config["watched_distributions"])
    measured = observation["measurement"]
    worker = {"plugin": plugin, "environment": observation}
    observed = data | {"environment": observation, "workerEnvironment": [worker, worker]}

    def fold_observed(results):
        return python_runner.fold_results(
            ROOT, [choice], 0, results, 2, "", config=config, measured=measured)

    assert fold_observed(observed)[0][choice]["outcome"] == "pass"
    assert fold_observed(data)[0] is None
    assert fold_observed(observed | {"workerEnvironment": [worker, worker | {"environment": {}}]})[0] is None


def test_a_replaced_xdist_worker_keeps_the_files_that_fully_passed():
    """Stub that follows the plugin's own fields: gw0 crashed after collecting (a collection, no plugin output,
    ``workersMissing`` 1) and gw2 replaced it. Before the fix ``fold_results`` refused the whole run (so every
    result not already saved by ``live_saver`` was lost), through ``_admit_evidence`` with Cairn's config (no
    package root) and ``measured`` set. What real xdist reports for a crashed worker is not known."""
    from dev.tools._test_graph.core import select, store as graph_store
    from dev.tools._test_graph.languages.python import runner as python_runner

    config = select.load_config(ROOT / "dev/tools")
    kept, crashed = "tests/test_kept.py", "tests/test_crashed.py"
    nodes = [kept + "::test_a", kept + "::test_b", crashed + "::test_c", crashed + "::test_d"]
    plugin = str(ROOT / "dev/tools/_test_graph/languages/python/plugin.py")
    env = graph_store.test_graph_environment
    observation = env.observe(config["watched_distributions"])
    measured = observation["measurement"]
    worker = {"plugin": plugin, "environment": observation}
    data = {
        "plugin": plugin, "packageFile": None, "distribution": "load",
        "workerFiles": [None, None], "workersMissing": 1,
        "workerCollections": {"gw0": nodes, "gw1": nodes, "gw2": nodes},
        "workerPlugins": {"gw1": plugin, "gw2": plugin},
        "codeFiles": {}, "workerCodeFiles": [{}, {}],
        "environment": observation, "workerEnvironment": [worker, worker],
        "options": dict.fromkeys(python_runner._RESULT_OPTIONS) | {"markexpr": ""},
        "collected": nodes, "collectErrors": [], "collectSkips": [],
        "outcomes": {nodes[0]: "passed", nodes[1]: "passed", nodes[2]: "passed"}, "seconds": {},
    }

    def fold(results, workers=2, notes=None):
        return python_runner.fold_results(ROOT, [kept, crashed], 1, results, workers, "", config=config,
                                           measured=measured, unrecorded=notes)

    notes = []
    folded, reason = fold(data, notes=notes)
    assert not reason and set(folded) == {kept} and folded[kept]["outcome"] == "pass"
    assert [path for path, _why in notes] == [crashed] and "a worker was lost" in notes[0][1]
    failing = []
    folded, reason = fold(data | {"outcomes": data["outcomes"] | {nodes[1]: "failed"}}, notes=failing)
    assert not reason and folded == {}  # a failure is not recorded, and the file is named
    assert dict(failing)[kept] == "a worker was lost and not every test reported a pass"
    erroring = []
    folded, reason = fold(data | {"collectErrors": [nodes[0]]}, notes=erroring)
    assert not reason and set(folded) == set() and dict(erroring)[kept] == "a worker was lost and it has a collect error"
    collection = "an xdist worker did not report the complete, consistent collection and origin"
    for change, expected in (
        ({"workerCollections": data["workerCollections"] | {"gw0": nodes[:2]}}, collection),  # a differing collection
        ({"workerCollections": data["workerCollections"] | {"gw3": nodes}}, collection),  # more than the lost workers
        ({"workerPlugins": {"gw1": plugin}, "workerFiles": [None], "workerCodeFiles": [{}],
          "workerEnvironment": [worker]}, collection),  # fewer finished workers than requested
        ({"distribution": "each"}, "the xdist distribution mode did not match the requested load mode"),
    ):
        assert fold(data | change) == (None, expected)
    assert fold(data, workers=None) == (None, "pytest started unrequested xdist work")


@pytest.mark.parametrize("mode", [("-n", "2"), ("--looponfail",)], ids=["workers", "looponfail"])
def test_strict_release_refuses_parallel_start_before_collection(mode):
    pytest.importorskip("xdist")
    if mode == ("--looponfail",):
        pytest.importorskip("xdist.looponfail")
    env = dict(os.environ)
    env["CAIRN_RELEASE_GATE_ACTIVE"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *mode,
         "tests/test_test_graph_port.py::test_named_runs_reuse_passes_and_leave_uncertified_gaps"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False, timeout=30)
    assert result.returncode == 4
    assert "strict release/native evidence does not support xdist workers" in result.stderr


def test_save_run_refuses_a_replaced_graph_whose_sequence_has_climbed(graph_root):
    from dev.tools._test_graph.core import select, store as runner

    root = graph_root
    _test_graph(root, "run", "--files", CANARY, TARGET)
    config = select.load_config(root)
    ordinary = dict(config, ordinaryNewEnvironment=False, ordinaryPlatform=runner._host_roster(root),
                    ordinaryReleaseOnly=runner._release_only_files(root), ordinaryStrict=False)
    options = {"retry": False, "spot": None, "seed": None, "workers": None}
    plan, _status = runner._prepare_run(root, False, options, False, io.StringIO(), io.StringIO(), ordinary,
                                        named=[TARGET])
    assert plan is not None and plan.board["seq"] > 0
    launched = runner._launch_generation(plan.board)
    assert launched
    store = runner.find_store(root)
    path = store / runner._GRAPH_NAME
    rebuilt = json.loads(path.read_text(encoding="utf-8"))
    rebuilt.update(generation="f" * 32, seq=plan.board["seq"] + 5)  # deleted and rebuilt: new token, higher sequence
    path.write_text(json.dumps(rebuilt), encoding="utf-8")
    before = path.read_bytes()
    err = io.StringIO()
    saved, _installed = runner._save_run(
        root, plan, {TARGET: _pass_result()}, None, {TARGET}, {TARGET}, io.StringIO(), err, ordinary,
        cutoffs={TARGET: plan.board["seq"]}, acquisition=root,
        commit=select.verify_revision(root, "HEAD"))
    assert not saved and "replaced" in err.getvalue()
    assert path.read_bytes() == before  # nothing was written


def test_a_resume_recipe_without_the_token_or_with_another_is_not_used():
    from dev.tools._test_graph.core import store as runner

    assert "generation" in runner._PENDING_KEYS
    config = {}
    recipe = {key: None for key in runner._PENDING_KEYS}  # no real recipe needed: the token rule comes first
    assert not runner._valid_pending({k: v for k, v in recipe.items() if k != "generation"}, 5, config=config,
                                     generation="a" * 32)
    assert not runner._valid_pending(recipe | {"generation": "b" * 32}, 5, config=config, generation="a" * 32)


def test_a_green_survives_more_runs_than_the_old_snapshot_cap(graph_root):
    from dev.tools._test_graph.core import select, store as graph_store

    root = graph_root
    _test_graph(root, "run", "--files", CANARY, TARGET)
    config = select.load_config(root)
    store = graph_store.find_store(root)
    pytest_hash = graph_store.pytest_hash(root, config=config)
    runs = 40
    for index in range(runs):
        (root / "README.md").write_text(f"edit {index}\n", encoding="utf-8")
        (root / "dev/other.py").write_text(f"VALUE = {index}\n", encoding="utf-8")
        tree, ids = select.read_worktree(root, config)
        keys = select.result_keys(tree, ids, config)
        assert graph_store.write_board(
            store, pytest_hash, lambda board: graph_store.merge_run(
                board, keys, "", {NEIGHBOR: _pass_result()}, "later run"), config=config)
    board = graph_store.read_board(store, pytest_hash, config=config)
    tree, ids = select.read_worktree(root, config)
    report = graph_store.board_report(board, tree, ids, config=config)
    assert report["files"][TARGET]["state"] == "green"
    assert report["files"][NEIGHBOR]["state"] == "green"
    assert board["seq"] >= runs
    (root / "dev/component.py").write_text("def result():\n    return 3\n", encoding="utf-8")  # a guarded file
    tree, ids = select.read_worktree(root, config)
    report = graph_store.board_report(board, tree, ids, config=config)
    assert report["files"][TARGET]["state"] == "stale"


def _install_fixture_release(root, files, *, marked=(), limit):
    """Narrow this fixture's candidate after the real committed checkout is verified."""
    support = root / "dev/tools/_test_graph/core/release.py"
    with support.open("a", encoding="utf-8") as stream:
        stream.write(f"""
_real_open_candidate = open_candidate

def open_candidate(root):
    from dataclasses import replace
    candidate = _real_open_candidate(root)
    marks = _candidate_marks(candidate.exact_tree, {list(marked)!r}, 'native')
    return replace(candidate, files=frozenset({list(files)!r}), marks=marks, batch_limit={limit})
""")


def _write_fixture_roster(root, *, release_only, no_skip=(), must_pass=()):
    """Give the fixture Cairn's release roster: a general tier, an optional no-skip tier, its release-only files."""
    stems = lambda paths: json.dumps([Path(path).stem for path in paths])  # noqa: E731
    must = json.dumps(list(must_pass))
    table = ('\n[tool.test_graph_roster]\n'
             f'no_skip_tiers = {json.dumps(["security"] if no_skip else [])}\n'
             f'must_pass = {{ mac = {must}, linux = {must}, windows = {must} }}\n'
             'system_independent = []\n')
    if no_skip:
        table += f'\n[[tool.test_graph_roster.tiers]]\nname = "security"\npatterns = {stems(no_skip)}\n'
    table += ('\n[[tool.test_graph_roster.tiers]]\nname = "general"\npatterns = ["test_*"]\n'
              '\n[[tool.test_graph_roster.release_only]]\nhosts = ["mac", "linux", "windows"]\n'
              f'reason = "fixture release machinery"\npatterns = {stems(release_only)}\n')
    config = root / "pyproject.toml"
    config.write_text(config.read_text(encoding="utf-8") + table, encoding="utf-8")


def test_documented_release_verdict_reads_ordinary_results_and_saved_skips(graph_root, monkeypatch):
    root = graph_root
    signals = root.parent / f"{root.name}-release-signals"
    signals.mkdir()
    monkeypatch.setenv("GRAPH_FIXTURE_SIGNALS", str(signals))
    release_file = "tests/test_release_gate.py"
    other_node = NEIGHBOR + "::test_other_platform"
    opposite = "posix" if os.name == "nt" else "nt"
    native_reason = f"requires native {opposite} test host"
    (root / "tests/conftest.py").write_text(
        'import pytest\n'
        'def pytest_collection_modifyitems(items):\n'
        '    for item in items:\n'
        '        mark = item.get_closest_marker("native")\n'
        f'        if mark is not None and mark.args[0] == {opposite!r}:\n'
        f'            item.add_marker(pytest.mark.skip(reason={native_reason!r}))\n', encoding="utf-8")
    neighbor = ('from dev.component import result\nimport pytest\n'
                'def test_direct():\n    assert result() > 0\n'
                f'@pytest.mark.native({opposite!r})\n'
                'def test_other_platform():\n    raise AssertionError\n')
    (root / NEIGHBOR).write_text(neighbor, encoding="utf-8")
    (root / release_file).write_text(_test_body("release-ran", 1), encoding="utf-8")
    _write_fixture_roster(root, release_only=[release_file], no_skip=[NEIGHBOR], must_pass=[TARGET])
    _install_fixture_release(root, [TARGET, NEIGHBOR, release_file], marked=[NEIGHBOR], limit=3)
    _commit_fixture(root, "dev", "tests", "pyproject.toml")

    def certify(status):
        return subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "certify", "--release"], cwd=root,
                              capture_output=True, text=True, timeout=300, check=False,
                              env={**os.environ, "PYTHONPATH": str(ROOT)}), status

    def verdict(status):
        result, wanted = certify(status)
        assert result.returncode == wanted, result.stdout + result.stderr
        return result.stdout

    _test_graph(root, "run", "--files", CANARY, TARGET, NEIGHBOR)  # ordinary results; the canary admits the environment
    # A stale release-only file runs and is recorded; the ordinary files are read, not run.
    first = verdict(0)
    assert f"running 1 stale release-only file(s):\n  {release_file}" in first and "release verdict: pass" in first
    assert (signals / "release-ran").is_file() and f"skip {other_node}: {native_reason}" in first
    store = next((root / ".git").glob("test-graph/graph-*.json"))
    saved = json.loads(store.read_text(encoding="utf-8"))["files"][NEIGHBOR]["pass"][-1]["skips"]
    assert saved == {other_node: {"outcome": "skipped", "phase": "setup", "reason": native_reason,
                                  "source": {"kind": "mark"}}}
    # A green release-only result is reused.
    (signals / "release-ran").unlink()
    assert "running" not in verdict(0) and not (signals / "release-ran").exists()

    # A stale ordinary file is reported, not run.
    unmarked = neighbor + '@pytest.mark.skip(reason="not here")\ndef test_unmarked():\n    raise AssertionError\n'
    (root / NEIGHBOR).write_text(unmarked, encoding="utf-8")
    _commit_fixture(root, NEIGHBOR)
    stale = verdict(1)
    assert f"  {NEIGHBOR} — stale" in stale and "running" not in stale
    # A no-skip-tier file's skip without a native mark is a gap; a mark naming the other host is not.
    _test_graph(root, "run", "--files", NEIGHBOR)
    assert f"  {NEIGHBOR} — a skip is outside the release policy: {NEIGHBOR}::test_unmarked" in verdict(1)
    (root / NEIGHBOR).write_text(unmarked.replace('@pytest.mark.skip(reason="not here")',
                                                  f'@pytest.mark.native({opposite!r})'), encoding="utf-8")
    _commit_fixture(root, NEIGHBOR)
    _test_graph(root, "run", "--files", NEIGHBOR)
    assert "release verdict: pass" in verdict(0)
    # A no-skip-tier record that counts skips without naming them is a gap.
    original = store.read_text(encoding="utf-8")
    board = json.loads(original)
    for record in board["files"][NEIGHBOR]["pass"]:
        record.pop("skips", None)
    store.write_text(json.dumps(board), encoding="utf-8")
    assert f"  {NEIGHBOR} — the saved result does not name its skipped cases" in verdict(1)
    store.write_text(original, encoding="utf-8")
    # A no-skip-tier file whose cases all skipped by an approved native mark passes.
    (root / NEIGHBOR).write_text(unmarked.replace('@pytest.mark.skip(reason="not here")', f'@pytest.mark.native({opposite!r})')
                                 .replace('def test_direct', f'@pytest.mark.native({opposite!r})\ndef test_direct'),
                                 encoding="utf-8")
    _commit_fixture(root, NEIGHBOR)
    _test_graph(root, "run", "--files", NEIGHBOR)
    skipped = verdict(0)
    assert "release verdict: pass" in skipped and f"skip {NEIGHBOR}::test_direct: {native_reason}" in skipped

    # A must-pass file whose cases all skipped is a gap.
    (root / TARGET).write_text('import pytest\n@pytest.mark.skip(reason="off")\ndef test_off():\n    pass\n',
                               encoding="utf-8")
    _commit_fixture(root, TARGET)
    _test_graph(root, "run", "--files", TARGET)
    assert f"  {TARGET} — the required file has no passing case" in verdict(1)


def test_an_expected_failure_is_recorded_with_its_reason(graph_root):
    """Promise: a strict xfail that fails as expected saves its reason, not its traceback (Cairn #117)."""
    root = graph_root
    (root / NEIGHBOR).write_text('from dev.component import result\nimport pytest\n'
                                 'def test_direct():\n    assert result() > 0\n'
                                 '@pytest.mark.xfail(strict=True, reason="known gap")\n'
                                 'def test_known():\n    raise AssertionError("line one\\nline two")\n', encoding="utf-8")
    _commit_fixture(root, NEIGHBOR)
    _test_graph(root, "run", "--files", CANARY, NEIGHBOR)
    store = next((root / ".git").glob("test-graph/graph-*.json"))
    saved = json.loads(store.read_text(encoding="utf-8"))["files"][NEIGHBOR]["pass"][-1]["skips"]
    assert saved[NEIGHBOR + "::test_known"]["outcome"] == "xfailed"
    assert saved[NEIGHBOR + "::test_known"]["reason"] == "known gap"


def test_release_skip_requires_same_case_active_condition_and_phase(tmp_path, monkeypatch):
    from dataclasses import replace

    from dev.tools._test_graph.core import release as graph_release

    path = tmp_path / TARGET
    path.parent.mkdir()
    path.write_text(
        'import os\nimport pytest\n'
        f'@pytest.mark.skipif(os.name == {os.name!r}, reason="native fixture")\n'
        'def test_active():\n    raise AssertionError\n'
        '@pytest.mark.skipif(False, reason="native fixture")\n'
        'def test_inactive():\n    raise AssertionError\n'
        'def test_dynamic():\n    if missing_tool():\n        pytest.skip("native fixture")\n',
        encoding="utf-8")
    from types import SimpleNamespace

    reader = graph_release
    policy = {'approved_skips': []}
    exact = SimpleNamespace(entries={TARGET: ('100644', 'fixture')})
    monkeypatch.setattr(graph_release.select, 'read_local_blobs',
                        lambda root, ids: {'fixture': path.read_bytes()})
    candidate = graph_release.Candidate(tmp_path, '', '', 'fixture', '', frozenset({TARGET}),
                                        frozenset(), {}, frozenset(), 4, exact, policy, {})
    node, reason = TARGET + '::test_active', 'native fixture'
    marker = {'kind': 'mark'}
    assert candidate.accepts_skip(node, reason, 'setup', marker)
    assert not candidate.accepts_skip(node, reason, 'setup', None)
    assert not candidate.accepts_skip(node, reason, 'call', marker)
    assert not candidate.accepts_skip(node, 'wrong reason', 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_inactive', reason, 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_dynamic', reason, 'call',
                                      {'kind': 'call', 'path': TARGET, 'line': 11})

    other = replace(candidate, marks={node: reader.NativeMark('nt', None)})
    assert other.accepts_skip(node, 'requires native nt test host', 'setup', marker)
    assert not other.accepts_skip(node, reason, 'setup', marker)
    here = replace(candidate, marks={node: reader.NativeMark('posix', None)})
    assert not here.accepts_skip(node, 'requires native nt test host', 'setup', marker)

    protected = replace(candidate, protected=frozenset({TARGET}))
    assert not protected.accepts_skip(node, reason, 'setup', marker)
    protected = replace(protected, policy={'approved_skips': [
        {'host': 'fixture', 'node': node, 'reason': reason,
         'predicates': [f'os.name == {os.name!r}']}]})
    assert protected.accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, host='other').accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, mac_required=frozenset({TARGET})).accepts_skip(node, reason, 'setup', marker)
    path.write_text(path.read_text(encoding="utf-8").replace(f'os.name == {os.name!r}', 'True'), encoding="utf-8")
    assert not protected.accepts_skip(node, reason, 'setup', marker)


@pytest.mark.skipif(sys.version_info[:2] != (3, 13), reason="release checks use Python 3.13")
def test_release_spot_check_runs_only_the_rounded_seeded_sample(graph_root, monkeypatch):
    root = graph_root
    signals = root.parent / f"{root.name}-signals"  # outside the checkout, which certify requires exact
    signals.mkdir()
    monkeypatch.setenv("GRAPH_FIXTURE_SIGNALS", str(signals))
    roster = [f"tests/test_sample_{i:02}.py" for i in range(11)]
    order_log = root.parent / "sample-order.txt"
    fail_flag = root.parent / "sample-fail"
    seed = 6
    selected = sorted(random.Random(seed).sample(roster, 2))
    for name in roster:
        (root / name).write_text(
            "from pathlib import Path\n"
            f"def note(case):\n    with Path({str(order_log)!r}).open('a') as log:\n"
            f"        log.write({name!r} + '::' + case + '\\n')\n"
            "def test_first():\n    note('test_first')\n"
            "def test_second():\n    note('test_second')\n"
            f"    assert not Path({str(fail_flag)!r}).exists()\n",
            encoding="utf-8")
    shutil.copyfile(ROOT / "tests/conftest.py", root / "tests/conftest.py")
    _write_fixture_roster(root, release_only=[selected[0]])  # the seed samples a release-only file
    _install_fixture_release(root, roster, limit=40)
    _commit_fixture(root, "dev", "tests", "pyproject.toml")
    _test_graph(root, "run", "--files", CANARY)  # the canary admits this environment
    _test_graph(root, "run", "--files", *[path for path in roster if path != selected[0]])
    assert f"running 1 stale release-only file(s):\n  {selected[0]}" in _test_graph(
        root, "certify", "--release", timeout=240).stdout
    store = next((root / ".git").glob("test-graph/graph-*.json"))
    before = store.read_bytes()
    order_log.write_text("", encoding="utf-8")

    expected_order = [f"{path}::{case}" for path in selected for case in ("test_first", "test_second")]
    random.Random(seed).shuffle(expected_order)
    args = ("run", "--release-spot-check", "--seed", str(seed))
    run = _test_graph(root, *args)
    assert "seed 6" in run.stdout and "PASS (2 files)" in run.stdout and f"sampled {selected[0]}" in run.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order
    assert store.read_bytes() == before

    board = json.loads(before)
    board["files"].pop(selected[1])
    store.write_text(json.dumps(board), encoding="utf-8")
    refusal = _test_graph(root, *args, status=1)
    assert "certification gaps" in refusal.stderr and "PASS" not in refusal.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order
    store.write_bytes(before)

    fail_flag.touch()  # a sampled file fails without changing its inputs
    failed = _test_graph(root, *args, status=1)
    assert f"FAIL {selected[0]}" in failed.stdout and "release spot check: FAIL" in failed.stdout
    assert store.read_bytes() == before


def test_release_preflight_refuses_untracked_code_before_imports(graph_root):
    assert not (graph_root / "dev/release").exists()
    assert not (graph_root / "tests/security_manifest.py").exists()
    clean = subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "certify", "--release"],
                           cwd=graph_root, capture_output=True, text=True, timeout=45, check=False)
    assert clean.returncode == 1, clean.stdout + clean.stderr
    assert "gap" in clean.stdout.lower(), clean.stdout + clean.stderr
    extra = graph_root / "dev/release/__init__.py"
    extra.parent.mkdir(exist_ok=True)
    extra.write_text('raise RuntimeError("untracked initialization ran")\n', encoding="utf-8")
    result = subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "certify", "--release"],
                            cwd=graph_root, capture_output=True, text=True, timeout=15, check=False)
    assert result.returncode == 2
    assert 'checkout has missing or extra paths' in result.stderr
    assert 'untracked initialization ran' not in result.stdout + result.stderr


def test_named_runs_reuse_passes_and_leave_uncertified_gaps(graph_root, monkeypatch):
    from dev.tools._intent import identity

    root = graph_root
    intent = root / "dev/tools/_intent"
    shutil.copytree(ROOT / "dev/tools/_intent", intent, ignore=shutil.ignore_patterns("__pycache__"))
    _commit_fixture(root, intent.relative_to(root).as_posix())
    for name in ("CODEX_THREAD_ID", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_AGENT_ID",
                 "ANTIGRAVITY_CONVERSATION_ID"):
        monkeypatch.delenv(name, raising=False)
    _test_graph(root, "run", "--files", CANARY, TARGET)
    assert (root / "canary-ran").is_file()
    assert (root / "target-ran").is_file()
    (root / "target-ran").unlink()
    _test_graph(root, "run", "--files", TARGET)
    assert not (root / "target-ran").exists()

    run_id = "cairn-port-fixture"
    monkeypatch.setenv("CODEX_THREAD_ID", run_id)
    _test_graph(root, "run", "--files", FAILURE, status=1)
    log = root / ".git/test-graph/runs.jsonl"
    passed, failed = (json.loads(line) for line in log.read_text(encoding="utf-8").splitlines())
    assert passed["status"] == 0 and passed["run"] is None
    assert failed["status"] == 1 and failed["files"] == 1 and failed["names"] == [FAILURE]
    assert failed["end"] >= failed["start"] and failed["seconds"] >= 0
    assert failed["run"] == identity.stage_fingerprint(provider="codex", kind="thread", raw=run_id)
    assert (root / "failure-ran").is_file()
    assert not (root / "neighbor-ran").exists()
    assert not (root / "target-ran").exists()
    cert = _test_graph(root, "certify", status=1).stdout
    partial = [int(line.partition(":")[2]) for line in cert.splitlines() if line.startswith("partial tests:")]
    assert partial == [0]
    assert any(FAILURE in line and "failed" in line for line in cert.splitlines())
    assert any(NEIGHBOR in line and "no record" in line for line in cert.splitlines())
    assert TARGET not in cert
    status = _test_graph(root, "status").stdout.splitlines()
    assert any(Path(FAILURE).name in line and "failed" in line for line in status)
    assert any(Path(NEIGHBOR).name in line and "stale" in line for line in status)

    component = root / "dev/component.py"
    component.write_text("def result():\n    return 2\n", encoding="utf-8")
    assert TARGET in _test_graph(root, "select").stdout.splitlines()
    component.write_text(
        'def result():\n    """Promises:\n    - Return the next fixture value.\n    """\n    return 2\n',
        encoding="utf-8",
    )
    (root / TARGET).write_text(_test_body("target-ran", 2), encoding="utf-8")
    _git(root, "add", "dev/component.py", TARGET)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Change guarded input")
    (root / "commits").write_text("HEAD\n", encoding="utf-8")
    assert f"selected {TARGET}" in _test_graph(root, "replay", "--commits", "commits").stdout


def test_coverage_inspection_separates_guards_from_imports_without_a_store(graph_root):
    candidate = graph_root / NEIGHBOR
    candidate.write_text(
        "from dev.component import result\nfrom dev.imported import api\n\n"
        "from dev.facade import exposed\n\n"
        "def test_value():\n    assert result() == api() == exposed() == 1\n",
        encoding="utf-8",
    )
    (graph_root / "dev/imported.py").write_text("def api():\n    return 1\n", encoding="utf-8")
    (graph_root / "dev/facade.py").write_text(
        "from dev.imported import api as exposed\n__all__ = ['exposed']\n", encoding="utf-8")
    (graph_root / "docs/maintained.md").write_text(
        "<!-- promises: first -->\n<!-- promises: second -->\n", encoding="utf-8")
    (graph_root / "docs/plans").mkdir()
    (graph_root / "docs/plans/record.md").write_text("A deliberation record.\n", encoding="utf-8")
    (graph_root / "docs/unknown.ipynb").write_text('{"cells": [], "metadata": {}, "nbformat": 4}\n',
                                                    encoding="utf-8")
    component = graph_root / "dev/component.py"
    component.write_text(
        'def result():\n    """Promises:\n    - Return the fixture value.\n    """\n    return 1\n',
        encoding="utf-8",
    )
    listing = dict(line.split("\t") for line in _test_graph(graph_root, "lookup", "dev/component.py")
                   .stdout.splitlines())
    assert "guard" in listing[TARGET].split(",")
    assert "import" in listing[NEIGHBOR].split(",")
    assert "guard" not in listing[NEIGHBOR].split(",")
    inventory = graph_root / "dev/inventory.py"
    inventory.write_text(
        '"""Promises:\n- Shared inventory contract.\n"""\n'
        'def first():\n    return 1\n\n'
        'def second():\n    return 2\n\n'
        'def _helper():\n    return 3\n\n'
        'class Api:\n'
        '    def __init__(self):\n'
        '        """Promises:\n        - Construct an API instance.\n        """\n'
        '    def _private(self):\n'
        '        """Promises:\n        - Return the private fixture value.\n        """\n'
        'class _Hidden:\n'
        '    def member(self):\n'
        '        """Promises:\n        - Return the hidden member value.\n        """\n'
        '        return 3\n', encoding="utf-8")
    broad = graph_root / "tests/test_broad_guard.py"
    broad.write_text(
        '"""Broad guard fixture.\n\nGuards:\n- dev/tools/\n"""\n'
        'def test_broad_guard():\n    pass\n', encoding="utf-8")
    (graph_root / TARGET).write_text(
        '"""Explicit guard fixture.\n\nGuards:\n- dev.component.result\n"""\n'
        'from dev.component import result\n\ndef test_result():\n    assert result() == 1\n',
        encoding="utf-8")
    _git(graph_root, "add", "dev/inventory.py", "dev/imported.py", "dev/facade.py",
         "docs/maintained.md", "docs/plans/record.md", "docs/unknown.ipynb", "tests/test_broad_guard.py")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add inventory fixture")
    report = _test_graph(graph_root, "coverage", "--current", status=2)
    assert "shared-contract-review\tdev/inventory.py:first" in report.stdout
    assert "shared-contract-review\tdev/inventory.py:second" in report.stdout
    assert "missing-symbol-promise\tdev/inventory.py:_Hidden.member" not in report.stdout
    assert "private-symbol-promise\tdev/inventory.py:Api._private" in report.stdout
    assert "private-symbol-promise\tdev/inventory.py:_Hidden.member" in report.stdout
    assert "private-symbol-promise\tdev/inventory.py:Api.__init__" not in report.stdout
    assert "missing-symbol-promise\tdev/inventory.py:Api.__init__" not in report.stdout
    assert "dev/inventory.py:_helper" not in report.stdout
    assert "missing-file-promise\tdocs/maintained.md" in report.stdout
    assert "unclassified-input\tdocs/unknown.ipynb\tnotebook behavior" in report.stdout
    assert "docs/plans/record.md" not in report.stdout
    assert "dev/facade.py:exposed" not in report.stdout
    assert "guard-coverage\tdev/inventory.py:Api.__init__\tno-guard" in report.stdout
    assert "guard-coverage\tdev/inventory.py:Api._private\tno-guard" in report.stdout
    assert "guard-coverage\tdev/component.py:result\tbroader-file-guard" in report.stdout
    assert "guard-coverage\tdev/imported.py:api\timport-only" in report.stdout
    assert "incomplete\tdocs/maintained.md" in report.stderr
    assert "guard-coverage\tdev/tools/_test_graph/core/select.py:load_config\tbroader-folder-guard" in report.stdout
    assert not (graph_root / ".git/test-graph").exists()
    assert not (graph_root / "target-ran").exists()


def test_coverage_compares_two_commits_across_a_committed_rename(graph_root):
    _git(graph_root, "mv", NEIGHBOR, "tests/test_renamed_neighbor.py")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Rename a test")
    result = _test_graph(graph_root, "coverage", "HEAD~1", "HEAD")
    assert "tests/test_renamed_neighbor.py" in result.stdout
    assert "internal error" not in result.stderr


def test_lost_public_promise_and_changed_test_helper_select_their_readers(graph_root):
    from dev.tools._test_graph.core import select

    config = select.load_config(graph_root)
    facade = "dev/fixture_api.py"
    helper = "tests/fixture_inputs.py"
    before = {
        "dev/fixture_owner.py": (
            b'def answer():\n'
            b'    """Promises:\n    - Return the fixture value.\n    """\n    return 1\n'
        ),
        facade: b'from dev.fixture_owner import answer as public\n__all__ = ["public"]\n',
        helper: b'def expected():\n    return 1\n',
        TARGET: b'from dev.fixture_api import public\ndef test_public():\n    assert public() == 1\n',
        NEIGHBOR: b'from tests.fixture_inputs import expected\ndef test_input():\n    assert expected() == 1\n',
    }
    lost = {**before, facade: b'__all__ = []\n'}
    assert set(select.select_tests(before, lost, config)["selected"]) == {TARGET}
    edited = {**before, helper: b'def expected():\n    return 2\n'}
    assert set(select.select_tests(before, edited, config)["selected"]) == {NEIGHBOR}

    guarded = {**before, TARGET: b'"""Guards:\n- dev/fixture_owner.py\n"""\n'
               b'def test_owner():\n    pass\n',
               NEIGHBOR: b'"""Guards:\n- dev/fixture_api.py\n"""\n'
               b'def test_caller_path():\n    pass\n'}
    unreadable = {**guarded, "dev/fixture_owner.py": b'\0unreadable'}
    assert set(select.select_tests(unreadable, guarded, config)["selected"]) == {TARGET, NEIGHBOR}


def test_status_refuses_to_reuse_results_when_old_plain_source_is_oversized(graph_root):
    root = graph_root
    config_path = root / "pyproject.toml"
    config_path.write_text(config_path.read_text(encoding="utf-8").replace(
        'path = "examples", kind = "code"', 'path = "examples", kind = "plain"'),
        encoding="utf-8")
    history = root / "examples/history.py"
    history.write_bytes(b'#' * (2 * 1024 * 1024 + 1))
    (root / TARGET).write_text(
        '"""Guards:\n- examples/history.py\n"""\ndef test_history():\n    pass\n',
        encoding="utf-8")
    _git(root, "add", "pyproject.toml", "examples/history.py", TARGET)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Record large historical source")
    _test_graph(root, "run", "--files", CANARY, TARGET)
    name = Path(TARGET).name
    before = _test_graph(root, "status").stdout
    assert 'tests/  green 1' in before and name not in before, before
    history.write_text('def result():\n    return 1\n', encoding="utf-8")
    after = _test_graph(root, "status").stdout
    assert f'{name}: stale' in after, after


def test_markdown_edits_use_declared_inputs_and_keep_structural_discovery(graph_root):
    from dev.tools._test_graph.core import select, store as graph_store

    root = graph_root
    document = "docs/notes/guide.md"
    config_file = "docs/notes/policy.json"
    (root / document).parent.mkdir()
    for path in (document, config_file, "tests/README.md"):
        (root / path).write_text("before\n", encoding="utf-8")
    for path, guard in ((TARGET, document), (NEIGHBOR, "docs/notes/")):
        (root / path).write_text(
            f'"""Guards:\n- {guard}\n"""\ndef test_example():\n    pass\n', encoding="utf-8")
    (root / FAILURE).write_text(
        'from pathlib import Path\n'
        'def test_mentions_filenames():\n'
        '    return "docs/notes/guide.md", "docs/notes/policy.json", "README.md", list(Path("docs").iterdir())\n',
        encoding="utf-8")
    _git(root, "add", "docs", "tests")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Seed guarded documents")
    original = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    _test_graph(root, "run", "--files", CANARY, TARGET)

    (root / document).write_text("after\n", encoding="utf-8")
    (root / "tests/README.md").write_text("after\n", encoding="utf-8")
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR}

    config = select.load_config(root / "dev/tools")
    store = graph_store.find_store(root)
    board = graph_store.read_board(store, graph_store.pytest_hash(root, config=config), config=config)
    live, ids = select.read_worktree(root, config)
    states = graph_store.board_report(board, live, ids, config=config)["files"]
    assert states[TARGET]["state"] == states[NEIGHBOR]["state"] == "stale"  # their guarded documents changed
    assert states[CANARY]["state"] == "green"

    # A listing call must take a path built from the folder name; a bare "docs" string does not count.
    listers = {
        "tests/test_lists_name.py": 'ASSETS = ROOT / "docs" / "assets"\ndef test_x():\n    return ASSETS.glob("*")\n',
        "tests/test_lists_pattern.py": 'import glob\ndef test_x():\n    return glob.glob("docs/*.svg")\n',
        "tests/test_lists_other.py": 'from pathlib import Path\ndef test_x():\n    return "docs", list(Path("data").iterdir())\n',
    }
    for path, body in listers.items():
        (root / path).write_text(body, encoding="utf-8")
    _git(root, "add", "tests")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add listing tests")
    (root / config_file).write_text("changed data\n", encoding="utf-8")
    chosen = set(_test_graph(root, "select").stdout.splitlines())
    assert FAILURE in chosen
    assert {"tests/test_lists_name.py", "tests/test_lists_pattern.py"} <= chosen
    assert "tests/test_lists_other.py" not in chosen
    for path in listers:
        (root / path).unlink()
    (root / document).unlink()
    assert FAILURE in _test_graph(root, "select").stdout.splitlines()
    oid = subprocess.check_output(["git", "rev-parse", f"HEAD:{document}"], cwd=root, text=True).strip()
    _git(root, "update-index", "--cacheinfo", f"120000,{oid},{document}")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Change only the document's Git file type")
    assert FAILURE in _test_graph(root, "select", original, "HEAD").stdout.splitlines()


def test_shipped_templates_select_declared_promises_and_actual_inputs(graph_root):
    root = graph_root
    template = "templates/skills/_lib/session.py"
    original = b'def session():\n    """Promises:\n    - Return the session result.\n    """\n    return 1\n'
    source = root / template
    source.parent.mkdir(parents=True)
    source.write_bytes(original)
    data = root / "templates/skills/_lib/policy.json"
    data.write_text('{"enabled": true}\n', encoding="utf-8")
    guide = root / "templates/policy.md"
    guidance = b"<!-- promises: Starts enabled. -->\nExample.\n"
    guide.write_bytes(guidance)
    unguarded_guide = root / "templates/notes.md"
    unguarded_guide.write_text("Notes.\n", encoding="utf-8")
    undeclared = root / "templates/undeclared.py"
    undeclared.write_text("VALUE = 1\n", encoding="utf-8")
    protected = "tests/test_security_stack.py"
    shutil.copyfile(ROOT / protected, root / protected)
    for file, guard in ((NEIGHBOR, "templates/skills/_lib/"), (PARALLEL, "templates/undeclared.py")):
        (root / file).write_text(
            f'"""Guards:\n- {guard}\n"""\ndef test_example():\n    pass\n', encoding="utf-8")
    (root / TARGET).write_text(
        '"""Guards:\n- templates/policy.md\n"""\n'
        'from os import environ\nfrom pathlib import Path\n'
        'def test_guide():\n'
        '    assert not (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / "fail-guide").exists()\n', encoding="utf-8")
    (root / FAILURE).write_text(
        'from pathlib import Path\n'
        'def test_incidental_names():\n'
        '    return "_lib", "session.py", "policy.json", list(Path("templates").iterdir())\n',
        encoding="utf-8")
    _git(root, "add", "--", "tests", "templates")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Seed tracked template fixtures")

    source.write_bytes(original.replace(b"return 1", b"return int('1')"))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, protected}
    source.write_bytes(original.replace(b"Return the session result.", b"Return the session status."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, protected}
    source.write_bytes(original)

    data.write_text('{"enabled": false}\n', encoding="utf-8")
    undeclared.write_text("VALUE = 2\n", encoding="utf-8")
    guide.write_bytes(guidance.replace(b"Example.", b"First uncommitted example."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, PARALLEL}
    _commit_fixture(root, "templates")
    _test_graph(root, "run", "--files", CANARY, TARGET)
    guide.write_bytes(guidance.replace(b"Example.", b"Second uncommitted example."))
    status = _test_graph(root, "status").stdout
    assert "test_target.py: stale" in status  # the guide it guards whole was edited

    guide.write_bytes(guidance.replace(b"Starts enabled.", b"Starts disabled."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET}

    source.unlink()
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, protected}
    source.write_bytes(original)

    guide.write_bytes(b"\xff")
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET}
    _commit_fixture(root, "templates/policy.md")
    (root / "fail-guide").touch()
    _test_graph(root, "run", "--files", TARGET, status=1)
    (root / "fail-guide").unlink()
    assert "test_target.py: failed" not in _test_graph(root, "status").stdout  # an unreadable guide never matches a key
    guide.write_bytes(guidance)
    assert "test_target.py: stale" in _test_graph(root, "status").stdout  # a failure at other contents is not live

    unguarded_guide.write_bytes(b"\xff")
    required = {TARGET, NEIGHBOR, PARALLEL, FAILURE, CANARY, protected}
    assert set(_test_graph(root, "select").stdout.splitlines()) == required


def test_cross_platform_named_run_filters_the_files_and_the_canary(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool.test_graph_roster]\n', encoding='utf-8')
    (graph_root / 'dev/tools/_test_graph/core/roster.py').write_text(
        'def files_for_host(root, host):\n'
        f'    return {{{TARGET!r}, {NEIGHBOR!r}}}\n'
        'def release_only_paths(root):\n'
        f'    return {{{NEIGHBOR!r}, {FAILURE!r}, {PARALLEL!r}}}\n',
        encoding='utf-8')

    _commit_fixture(graph_root, 'pyproject.toml', 'dev/tools/_test_graph/core/roster.py')
    empty = _test_graph(graph_root, 'run', '--cross-platform', '--files', NEIGHBOR)
    assert '1 test file(s) deselected' in empty.stdout
    assert not (graph_root / 'canary-ran').exists()

    result = _test_graph(graph_root, 'run', '--maintainer-approved', '1', '--cross-platform', '--files', TARGET, NEIGHBOR)
    assert '1 test file(s) deselected' in result.stdout
    assert 'ran 1 test file(s)' in result.stdout
    assert (graph_root / 'target-ran').is_file()
    assert not (graph_root / 'neighbor-ran').exists()
    assert not (graph_root / 'canary-ran').exists()

    ordinary = _test_graph(graph_root, 'run', '--maintainer-approved', '1', '--full')  # the host roster applies here too
    assert 'ran 1 test file(s)' in ordinary.stdout
    assert not (graph_root / 'neighbor-ran').exists()


def test_the_runner_refuses_roster_work_without_a_roster_table(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    verb = _test_graph(graph_root, 'roster', 'check', status=2)
    assert 'requires Cairn’s test roster' in verb.stderr
    named = _test_graph(graph_root, 'run', '--cross-platform', '--files', NEIGHBOR, status=2)
    assert 'requires Cairn’s test roster' in named.stderr
    assert not (graph_root / '.git/test-graph').exists()

    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool]\ntest_graph_roster = 5\n',
                         encoding='utf-8')
    refused = _test_graph(graph_root, 'roster', 'check', status=2)
    assert 'not a table' in refused.stderr


def test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint(graph_root):
    from dev.tools._test_graph.core import select, store as runner

    pyproject = graph_root / 'pyproject.toml'
    base = pyproject.read_text(encoding='utf-8')

    def measured():
        config = select.load_config(graph_root / 'dev/tools')
        return config['hash'], config['settingsHash'], runner.environment_fingerprint(graph_root, config=config)

    plain = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_one"]\n', encoding='utf-8')
    with_table = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_two"]\n', encoding='utf-8')
    assert measured() == with_table == plain


def test_clerical_settings_keep_the_environment_and_result_settings_do_not(graph_root):
    from dev.tools._test_graph.core import select

    pyproject = graph_root / 'pyproject.toml'
    _test_graph(graph_root, 'run', '--files', CANARY)
    (graph_root / 'canary-ran').unlink()
    text = pyproject.read_text(encoding='utf-8')
    assert 'unread_files = ["dev/PLANNING.md"]' in text and '"SECURITY.md",' in text and 'skip_marker = ""' in text
    text = text.replace('unread_files = ["dev/PLANNING.md"]', 'unread_files = ["dev/NOTES.md"]')
    pyproject.write_text(text.replace('"SECURITY.md",', ''), encoding='utf-8')  # root_files loses one name
    _commit_fixture(graph_root, "pyproject.toml")
    _test_graph(graph_root, 'run', '--files', TARGET)
    assert (graph_root / 'target-ran').is_file() and not (graph_root / 'canary-ran').exists()

    import tomllib
    table = tomllib.loads(pyproject.read_text(encoding='utf-8'))['tool']['test_graph']
    assert select.settings_hash(dict(table, pytest_config='pytest.toml')) != select.settings_hash(table)
    pyproject.write_text(pyproject.read_text(encoding='utf-8').replace('skip_marker = ""', 'skip_marker = "slow"'),
                         encoding='utf-8')
    stopped = _test_graph(graph_root, 'run', '--files', NEIGHBOR, status=3)
    assert 'graph settings' in stopped.stderr and '--new-environment' in stopped.stderr


LIVE = "tests/test_zz_live.py"


def _live_body(wait_for=(), end="pass", pause=0):
    """A test that, while the file ``graph-live`` exists, waits for per-file saves and may end pytest at once."""
    return (
        '"""Waits for earlier per-file saves when the run asks it to.\n\nGuards:\n- dev/component.py\n"""\n'
        'import json, os, sys, time\nfrom pathlib import Path\nfrom dev.component import result\n\n'
        'def test_live():\n'
        '    signals = Path(os.environ["GRAPH_FIXTURE_SIGNALS"])\n'
        '    if (signals / "graph-live").exists():\n'
        f'        time.sleep({pause})\n'
        '        board = signals / ".git/test-graph" / f"graph-{sys.platform}.json"\n'
        '        deadline = time.monotonic() + 30\n'
        f'        while not all("pass" in (json.loads(board.read_text()) if board.is_file() else {{}})'
        f'.get("files", {{}}).get(path, {{}}) for path in {list(wait_for)!r}):\n'
        '            assert time.monotonic() < deadline, "no per-file save"\n'
        '            time.sleep(0.2)\n'
        f'        if {end == "exit"!r}:\n'
        '            os._exit(3)\n'
        '    assert result() == 1\n')


def test_a_crashed_run_keeps_the_files_that_finished_green(graph_root):
    root = graph_root
    (root / "graph-live").touch()
    (root / LIVE).write_text(_live_body(pause=5, end="exit"), encoding="utf-8")
    _commit_fixture(root, LIVE)
    # Not yet admitted: the canary batch and the batch after it save nothing as they go.
    _test_graph(root, "run", "--files", CANARY, TARGET, LIVE, status=4)
    assert (root / "canary-ran").is_file() and not (root / ".git/test-graph" / f"graph-{sys.platform}.json").exists()
    _test_graph(root, "run", "--files", CANARY)

    # A file that finishes after the tree changed is not saved.
    (root / TARGET).write_text(_test_body("target-ran", 1).replace(
        "    assert result() == 1\n",
        "    assert result() == 1\n    Path('dev/component.py').write_text('def result():\\n    return 1\\n# x\\n')\n"),
        encoding="utf-8")
    _commit_fixture(root, TARGET)
    changed = _test_graph(root, "run", "--files", TARGET, LIVE, status=4)
    assert "per-file saving stopped: the worktree changed during the run" in changed.stderr
    assert "test_target.py: stale" in _test_graph(root, "status").stdout

    (root / TARGET).write_text(_test_body("target-ran", 1), encoding="utf-8")
    (root / LIVE).write_text(_live_body([TARGET], end="exit"), encoding="utf-8")
    _commit_fixture(root, TARGET, LIVE)
    crashed = _test_graph(root, "run", "--files", TARGET, LIVE, status=4)
    assert "kept: 1 test file(s) saved green as they finished" in crashed.stderr
    status = _test_graph(root, "status").stdout
    assert "test_target.py:" not in status and "test_zz_live.py: stale" in status


def test_two_workers_save_a_green_file_while_a_later_one_runs(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    from dev.tools._test_graph.core import select, store as runner

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    root = graph_root
    (root / LIVE).write_text(_live_body([TARGET, NEIGHBOR]), encoding="utf-8")
    _commit_fixture(root, LIVE)
    _test_graph(root, "run", "--files", CANARY)
    (root / "graph-live").touch()
    result = _test_graph(root, "run", "-n", "2", "--files", TARGET, NEIGHBOR, LIVE)
    assert "per-file saving stopped" not in result.stderr and "ran 3 test file(s): 3 passed" in result.stdout

    # A failure the end of a run records for a file saved green earlier replaces that pass.
    config = select.load_config(root / "dev/tools")
    tree, ids = select.read_worktree(root, config)
    keys = select.result_keys(tree, ids, config)
    assert runner.write_board(runner.find_store(root), runner.pytest_hash(root, config=config), lambda board: runner.merge_run(
        board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0.0}}, "end of run"), config=config)
    assert "test_target.py: failed" in _test_graph(root, "status").stdout


def test_a_resumed_run_saves_one_file_after_another(graph_root):
    from dev.tools._test_graph.core import store as runner

    root = graph_root
    first, second = "tests/test_resume_a.py", "tests/test_resume_b.py"
    (root / "tests/conftest.py").write_text("ROUTINE_RUN_FILE_THRESHOLD = 1\n", encoding="utf-8")
    (root / "dev/caller.py").write_text(
        "from dev.component import result\n\ndef other():\n    return result()\n", encoding="utf-8")
    for path, body in ((first, _live_body()), (second, _live_body([first])), (LIVE, _live_body([first, second], "exit"))):
        (root / path).write_text(body.replace("from dev.component import result",
                                              "from dev.caller import other as result"), encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test", "commit", "-qm", "Live files")
    everything = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL, first, second, LIVE])
    _test_graph(root, "run", "--maintainer-approved", str(len(everything)), "--files", *everything, status=1)
    (root / FAILURE).write_text(_test_body("failure-ran", 3), encoding="utf-8")
    _commit_fixture(root, FAILURE)
    stopped = _test_graph(root, "run", "--files", *everything, status=4)
    assert "and the original --files list" in stopped.stderr
    recipe = runner.find_store(root) / runner._PENDING_NAME
    assert recipe.is_file()

    (root / "graph-live").touch()
    preview = _test_graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    count = preview.split("resume: spread; ", 1)[1].split(" ", 1)[0]
    crashed = _test_graph(root, "run", "--resume", "--maintainer-approved", count, "--files", *everything, status=4)
    assert "kept: 2 test file(s) saved green as they finished" in crashed.stderr
    status = _test_graph(root, "status").stdout
    assert "test_resume_a.py:" not in status and "test_resume_b.py:" not in status
    assert recipe.is_file()
    after = _test_graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    assert "resume: spread; " in after and first not in after and second not in after


def test_the_summary_names_why_each_file_ran_and_the_stale_files_outside(graph_root):
    first = _test_graph(graph_root, 'run', '--files', CANARY, TARGET).stdout
    assert 'canary' in first and 'selected as stale' in first and 'all green' in first
    assert 'reused: 0' in first
    outside = next(line for line in first.splitlines() if 'stale file(s) outside this run' in line)
    assert FAILURE in outside
    second = _test_graph(graph_root, 'run', '--files', CANARY, TARGET, FAILURE, status=1).stdout
    assert 'not green' in second
    assert 'reused: 2' in second


def test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets(graph_root):
    root = graph_root
    store = root / ".git/test-graph"
    untracked = "tests/test_untracked.py"
    (root / untracked).write_text(_test_body("untracked-ran", 1), encoding="utf-8")
    _test_graph(root, "run", "--files", TARGET, untracked, status=4)
    _test_graph(root, "run", "--files", TARGET, TARGET, status=4)
    assert not store.exists()
    assert not (root / "untracked-ran").exists()
    assert not (root / "canary-ran").exists()
    (root / untracked).unlink()

    _git(root, "rm", "--cached", "--", CANARY)
    _test_graph(root, "run", "--files", TARGET, status=4)
    assert not store.exists()
    assert not (root / "canary-ran").exists()
    (root / CANARY).write_text(_test_body("canary-ran", 2), encoding="utf-8")
    _commit_fixture(root, CANARY)
    _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
    assert (root / "canary-ran").is_file()
    assert not (root / "neighbor-ran").exists()
    assert not (root / "target-ran").exists()
    assert not store.exists()

    (root / CANARY).write_text(
        _test_body("canary-untracked-target", 1)
        + "    from subprocess import run\n"
        + f"    run(['git', 'rm', '--cached', '--', {TARGET!r}], check=True)\n",
        encoding="utf-8",
    )
    _commit_fixture(root, CANARY)
    _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
    assert (root / "canary-untracked-target").is_file()
    assert (root / TARGET).is_file()
    assert not (root / "target-ran").exists()


def test_preview_is_read_only_and_whole_graph_follows_the_routine_limit(graph_root):
    files = [CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL]
    at_limit = _test_graph(graph_root, "run", "--preview", "--full")
    assert "maintainer-approved" not in at_limit.stdout
    (graph_root / "tests/conftest.py").write_text("ROUTINE_RUN_FILE_THRESHOLD = 5\n", encoding="utf-8")
    _commit_fixture(graph_root, "tests/conftest.py")
    still_at_limit = _test_graph(graph_root, "run", "--preview", "--full")
    assert "maintainer-approved" not in still_at_limit.stdout
    (graph_root / "tests/conftest.py").write_text("ROUTINE_RUN_FILE_THRESHOLD = 4\n", encoding="utf-8")
    _commit_fixture(graph_root, "tests/conftest.py")
    preview = _test_graph(graph_root, "run", "--preview", "--full")
    assert "initial launches require --maintainer-approved" in preview.stdout
    refused = _test_graph(graph_root, "run", "--full", status=4)
    assert "refused before launch" in refused.stderr
    assert "5 test files exceed the routine limit of 4" in refused.stderr
    assert "named --files" not in refused.stderr
    named = _test_graph(graph_root, "run", "--files", *files, status=4)
    assert "named --files" in named.stderr
    assert not (graph_root / ".git/test-graph").exists()
    assert not (graph_root / "canary-ran").exists()


def test_partial_graph_launch_above_ten_needs_named_approval(graph_root):
    root = graph_root
    names = [f"tests/test_scope_{i}.py" for i in range(10)]
    for i, name in enumerate(names):
        (root / name).write_text(_test_body(f"scope-{i}-ran", 1), encoding="utf-8")
    _commit_fixture(root, *names)
    selected = [CANARY, *names]
    preview = _test_graph(root, "run", "--preview", "--files", *selected)
    assert "11 test files exceed the routine limit of 10" in preview.stdout
    refused = _test_graph(root, "run", "--files", *selected, status=4)
    assert "refused before launch" in refused.stderr
    assert not (root / "canary-ran").exists()
    assert not (root / ".git/test-graph").exists()

    wrong = _test_graph(root, "run", "--maintainer-approved", "10", "--files", *selected, status=4)
    assert "--maintainer-approved 10 does not match this run of 11 test files" in wrong.stderr
    assert "use --maintainer-approved 11" in wrong.stderr
    assert not (root / "canary-ran").exists()
    result = _test_graph(root, "run", "--maintainer-approved", "11", "--files", *selected)
    assert "ran 11 test file(s)" in result.stdout
    assert (root / "scope-9-ran").is_file()


def test_extra_pytest_target_is_refused_before_its_setup_runs(graph_root):
    extra = graph_root / "outside"
    extra.mkdir()
    (extra / "conftest.py").write_text(
        'from pathlib import Path\nPath("outside-setup-ran").touch()\n', encoding="utf-8")
    pytest_config = graph_root / "pyproject.toml"
    with pytest_config.open("a", encoding="utf-8") as handle:
        handle.write('\n[tool.pytest.ini_options]\naddopts = "outside"\n')
    _commit_fixture(graph_root, "pyproject.toml", "outside/conftest.py")
    _test_graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert not (graph_root / "outside-setup-ran").exists()
    assert not (graph_root / "canary-ran").exists()
    assert not (graph_root / ".git/test-graph").exists()


def test_named_resume_validates_recipe_without_changing_the_board_format(graph_root, monkeypatch):
    from dev.tools._test_graph.core import select, store as runner

    names = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL])
    (graph_root / "dev/caller.py").write_text(
        "from dev.component import result\n\ndef other():\n    return result()\n", encoding="utf-8")
    for path in (CANARY, NEIGHBOR, FAILURE, PARALLEL):
        marker = "neighbor-ran" if path == NEIGHBOR else "fixture-ran"
        body = _test_body(marker, 1).replace(
            "from dev.component import result", "from dev.caller import other as result")
        (graph_root / path).write_text(body, encoding="utf-8")
    (graph_root / "tests/conftest.py").write_text("ROUTINE_RUN_FILE_THRESHOLD = 1\n", encoding="utf-8")
    _git(graph_root, "add", "dev/caller.py", "tests")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add a direct caller")
    _test_graph(graph_root, "run", "--maintainer-approved", "5", "--files", *names)
    store = runner.find_store(graph_root)
    (graph_root / "neighbor-ran").unlink()
    (graph_root / TARGET).write_text(_test_body("target-ran", 2), encoding="utf-8")
    _commit_fixture(graph_root, TARGET)
    pending = _test_graph(graph_root, "run", "--files", *names, status=4)
    assert "resume with --resume --maintainer-approved 5 and the original --files list" in pending.stderr
    recipe = store / runner._PENDING_NAME
    _test_graph(graph_root, "run", "--resume", "--files", TARGET, NEIGHBOR, status=4)
    assert not (graph_root / "neighbor-ran").exists()
    assert recipe.is_file()
    saved = recipe.read_bytes()
    with_generation = json.loads(saved)
    without_generation = {key: value for key, value in with_generation.items() if key != "generation"}
    token = with_generation["generation"]
    wrong_generation = {**with_generation, "generation": ("b" if token[0] != "b" else "a") + token[1:]}
    for mismatched in (without_generation, wrong_generation):
        unsigned = {key: value for key, value in mismatched.items() if key != "id"}
        mismatched["id"] = hashlib.sha256(json.dumps(unsigned, sort_keys=True).encode()).hexdigest()
        recipe.write_text(json.dumps(mismatched), encoding="utf-8")
        refused = _test_graph(
            graph_root, "run", "--resume", "--maintainer-approved", "5", "--files", *names, status=4)
        assert "saved recipe" in refused.stderr
        assert not (graph_root / "neighbor-ran").exists()
    recipe.write_bytes(saved)
    _test_graph(graph_root, "run", "--resume", "--files", *names, status=4)
    replace = os.replace
    board_path = store / runner._GRAPH_NAME

    def check_publication(source, destination):
        if Path(destination) == board_path:
            assert not recipe.exists()
        return replace(source, destination)

    config = select.load_config(graph_root / "dev/tools")
    monkeypatch.setattr(runner.os, "replace", check_publication)
    assert runner._run_ordinary(graph_root, False, None, io.StringIO(), io.StringIO(),
                                config=config, resume=True, approved=5, named=names) == 0
    assert (graph_root / "neighbor-ran").is_file()
    assert not recipe.exists()
    board = json.loads(board_path.read_text(encoding="utf-8"))
    assert board["format"] == runner.FORMAT and "pending" not in board


def test_a_changed_environment_stops_until_confirmed(graph_root):
    names = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL])
    _test_graph(graph_root, "run", "--maintainer-approved", "5", "--files", *names, status=1)
    (graph_root / "canary-ran").unlink()
    with (graph_root / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write('\n[project]\nname = "fixture"\ndependencies = ["example-package"]\n')
    stopped = _test_graph(graph_root, "run", "--files", CANARY, TARGET, status=3)
    assert "differs from the one the graph last accepted: declared dependencies" in stopped.stderr
    assert "--new-environment" in stopped.stderr and "running:" in stopped.stderr
    assert not (graph_root / "canary-ran").exists()
    _commit_fixture(graph_root, "pyproject.toml")
    _test_graph(graph_root, "run", "--new-environment", "--files", CANARY, TARGET)
    assert (graph_root / "canary-ran").is_file()


@pytest.mark.parametrize("edit, due", [
    ("revert", set()),
    ("data", {TARGET}),
    ("test", {TARGET}),
    ("implementation", set()),
    ("environment", {TARGET, NEIGHBOR}),
])
def test_run_keeps_only_applicable_private_checkout_results(graph_root, tmp_path, monkeypatch, edit, due):
    from dev.tools._test_graph.core import select, store as runner
    from dev.tools._test_graph.languages.python import runner as python_runner

    source = "docs/input.txt"
    component = "dev/component.py"
    original = 'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n'
    (graph_root / component).write_text(original, encoding="utf-8")
    (graph_root / source).write_text("before", encoding="utf-8")
    body = (
        '"""Guards:\n- docs/input.txt\n"""\n'
        'from pathlib import Path\n'
        'def test_input():\n    assert Path("docs/input.txt").read_text() == "before"\n'
    )
    (graph_root / TARGET).write_text(body, encoding="utf-8")
    _header, imports, neighbor = _test_body("neighbor-ran", 1).partition("from os import environ")
    (graph_root / NEIGHBOR).write_text(
        imports + neighbor, encoding="utf-8")
    _commit_fixture(graph_root, component, source, TARGET, NEIGHBOR)
    _test_graph(graph_root, "run", "--files", CANARY)
    caller = tmp_path.with_name(tmp_path.name + "-editing")
    _git(graph_root, "worktree", "add", "--detach", str(caller), "HEAD")
    config = select.load_config(caller / "dev/tools")
    start_pytest = python_runner.start_pytest
    acquired = []

    def run_with_edit(checkout, paths, *args, **kwargs):
        acquired.append(checkout)
        assert checkout not in (caller, graph_root)
        assert runner.find_store(checkout) == runner.find_store(caller)
        if edit in ("revert", "data"):
            (caller / source).write_text("during", encoding="utf-8")
        elif edit == "test":
            (caller / TARGET).write_text(body.replace("before", "after"), encoding="utf-8")
        elif edit == "implementation":
            (caller / component).write_text(original.replace("return 1", "return int('1')"), encoding="utf-8")
        else:
            (caller / "environment.yml").write_text("dependencies:\n  - example\n", encoding="utf-8")
        try:
            code, report = start_pytest(checkout, paths, *args, **kwargs)
            assert code == 0  # the target read the starting bytes while the caller was edited
            return code, report
        finally:
            if edit == "revert":
                (caller / source).write_text("before", encoding="utf-8")

    monkeypatch.setattr(python_runner, "start_pytest", run_with_edit)
    err = io.StringIO()
    try:
        status = runner._run_ordinary(caller, False, None, io.StringIO(), err,
                                      config=config, named=[TARGET, NEIGHBOR])
        assert status == (4 if edit == "environment" else 0), err.getvalue()
        preview = _test_graph(caller, "run", "--preview", "--files", TARGET, NEIGHBOR,
                         *(["--new-environment"] if edit == "environment" else [])).stdout
        assert {path for path in (TARGET, NEIGHBOR) if path in preview} == due, preview
        assert len(acquired) == 1 and not acquired[0].exists()
    finally:
        _git(graph_root, "worktree", "remove", "--force", str(caller))


def test_named_graph_run_refuses_uncommitted_inputs_before_pytest(graph_root):
    target = graph_root / TARGET
    target.write_text(_test_body("target-ran", 2), encoding="utf-8")
    result = _test_graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert "commit the test inputs" in result.stderr
    assert not (graph_root / "canary-ran").exists()
    assert not (graph_root / ".git/test-graph").exists()


def test_unnamed_pass_cannot_displace_a_newer_failure(graph_root, monkeypatch):
    import io

    from dev.tools._test_graph.core import select, store as runner
    from dev.tools._test_graph.languages.python import runner as python_runner

    _test_graph(graph_root, "run", "--files", CANARY, TARGET)
    config = select.load_config(graph_root / "dev/tools")
    original = python_runner.start_pytest
    store = runner.find_store(graph_root)
    initial_tree, initial_ids = select.read_worktree(graph_root, config)
    initial_keys = select.result_keys(initial_tree, initial_ids, config)

    def seed_other_results(board):
        skipped = {"outcome": "skip", "skipped": 1, "seconds": 0}
        runner.merge_run(board, initial_keys, "", dict.fromkeys((NEIGHBOR, FAILURE, PARALLEL), skipped), "fixture")

    assert runner.write_board(store, runner.pytest_hash(graph_root, config=config),
                              seed_other_results, config=config)

    def start_with_concurrent_failure(root, paths, *args, **kwargs):
        report = original(root, paths, *args, **kwargs)
        assert paths == [TARGET]
        tree, ids = select.read_worktree(root, config)
        keys = select.result_keys(tree, ids, config)

        def add_failure(board):
            runner.merge_run(board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0}},
                             "other writer")

        assert runner.write_board(store, runner.pytest_hash(root, config=config), add_failure, config=config)
        return report

    monkeypatch.setattr(python_runner, "start_pytest", start_with_concurrent_failure)
    err = io.StringIO()
    status = runner._run_ordinary(graph_root, False, None, io.StringIO(), err,
                                  spot=1, seed=1, config=config)
    assert status == 0
    status_text = _test_graph(graph_root, "status").stdout
    assert "test_target.py: failed" in status_text


def test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes():
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    data = "docs/source.md"
    product = "dev/component.py"
    caller = "dev/caller.py"
    before = {
        data: b"previous",
        product: b'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n',
        caller: b"from dev.component import result\n\ndef read():\n    return result()\n",
        TARGET: b'"""Guards:\n- docs/source.md\n"""\n\ndef test_target():\n    pass\n',
        NEIGHBOR: b'"""Guards:\n- dev.caller.read\n"""\n\ndef test_neighbor():\n    pass\n',
    }
    header = before[TARGET]
    formatted = {**before, TARGET: header.replace(b"docs/source.md", b"`docs/source.md`")}
    assert select.select_tests(before, formatted, config)["selected"] == []

    edited = {**before, TARGET: header.replace(b"docs/source.md", b"dev.component.result")}
    verdict = select.select_tests(before, edited, config)
    assert verdict["selected"] == verdict["guard_only"] == [TARGET]
    verdict = select.select_tests(before, {**edited, data: b"new"}, config)
    assert verdict["selected"] == [TARGET] and verdict["guard_only"] == []

    changed = {**edited, product: before[product].replace(b"Return one.", b"Return an integer.")}
    assert select.select_tests(edited, changed, config)["selected"] == [NEIGHBOR, TARGET]


def test_a_body_edit_of_an_unguarded_promised_owner_is_named_unguarded():
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    product = "dev/component.py"
    source = b'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n'
    before = {product: source}
    verdict = select.select_tests(before, {product: source.replace(b"return 1", b"return 2")}, config)
    assert verdict["selected"] == [] and verdict["unguarded"] == [(product, "result")]

    guard = "tests/test_whole.py"
    guarded = {product: source, guard: b'"""Guards:\n- dev/component.py\n"""\n\ndef test_x():\n    pass\n'}
    edited = {**guarded, product: source.replace(b"return 1", b"return 2")}
    assert select.select_tests(guarded, edited, config)["unguarded"] == []
    reworded = {**guarded, product: source.replace(b"Return one.", b"Return 1.")}
    assert select.select_tests(guarded, reworded, config)["unguarded"] == []


def test_a_folder_guard_selects_for_any_file_in_a_code_root_folder_and_coverage_agrees(graph_root):
    for folder in ("dev/pkg", "dev/other"):
        (graph_root / folder).mkdir()
        (graph_root / folder / "a.py").write_text("VALUE = 1\n", encoding="utf-8")
        (graph_root / folder / "data.json").write_text("{}\n", encoding="utf-8")
    for name, folder in (("test_pkg_folder", "dev/pkg/"), ("test_other_folder", "dev/other/")):
        (graph_root / f"tests/{name}.py").write_text(
            f'"""A fixture.\n\nGuards:\n- {folder}\n"""\n\ndef test_it():\n    pass\n',
            encoding="utf-8")
    _git(graph_root, "add", ".")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add folder guards")
    for member in ("a.py", "data.json"):
        path = graph_root / "dev/pkg" / member
        path.write_text("VALUE = 2\n" if member == "a.py" else '{"x": 1}\n', encoding="utf-8")
        selected = set(_test_graph(graph_root, "select").stdout.splitlines())
        assert "tests/test_pkg_folder.py" in selected and "tests/test_other_folder.py" not in selected
        _git(graph_root, "checkout", "--", f"dev/pkg/{member}")
    listing = dict(line.split("\t") for line in _test_graph(graph_root, "lookup", "dev/pkg/a.py")
                   .stdout.splitlines())
    assert "guard" in listing["tests/test_pkg_folder.py"].split(",")
    assert "tests/test_other_folder.py" not in listing


def test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else():
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    module = "dev/hubmod.py"

    def hub(promise, result="1"):
        return (f'"""Hub.\n\nPromises:\n- {promise}\n"""\n\n\n'
                f'def work():\n    return {result}\n').encode()

    def test_file(guards):
        head = f'"""Guards:\n{guards}\n"""\n\n' if guards else ""
        return (head + "import dev.hubmod as hubmod  # noqa: F401\n\n\ndef test_it():\n    pass\n").encode()

    tests = {
        "tests/test_none.py": None,
        "tests/test_names.py": "- dev/hubmod.py",
        "tests/test_other.py": "- dev.other.thing",
        "tests/test_folder.py": "- dev/",
        "tests/test_dotted.py": "- dev.hubmod.work",
        "tests/test_unparsed.py": "- dev.other.thing\n- this line is not an entry!",
    }
    before = {module: hub("Return one."), "dev/other.py": b"def thing():\n    return 1\n"}
    before.update({path: test_file(guards) for path, guards in tests.items()})

    promised = {**before, module: hub("Return an integer.")}
    verdict = select.select_tests(before, promised, config)
    assert sorted(verdict["selected"]) == sorted(set(tests) - {"tests/test_other.py"})
    assert verdict["trusted"] == {module: ["tests/test_other.py"]}
    out, err = io.StringIO(), io.StringIO()
    select._print_selection(verdict, out, err, config, long=True)
    assert "tests/test_other.py" in err.getvalue()

    # test_unparsed is picked only because its bad line is recorded under select.

    body = {**before, module: hub("Return one.", result="2")}
    verdict = select.select_tests(before, body, config)
    assert "tests/test_other.py" not in verdict["selected"]
    assert verdict["trusted"] == {}


def test_a_late_positive_is_refused_after_a_board_restart_or_a_newer_failure():
    from dev.tools._test_graph.core import store as runner

    stale = {"state": "stale"}
    failed = {"state": "failed", "record": {"seq": 3}}
    assert runner._positive_block_reason(stale, 500, 1)
    assert runner._positive_block_reason(failed, 2, 12)
    assert not runner._positive_block_reason({"state": "green"}, 5, 12)
    assert not runner._positive_block_reason(stale, 5, 5)


def test_newer_graph_store_is_left_intact_at_both_boundaries(graph_root):
    root = graph_root
    store = root / ".git/test-graph"
    blobs = store / "blobs"
    blobs.mkdir(parents=True)
    (blobs / ("1" * 40)).write_bytes(b"retain")
    path = store / f"graph-{sys.platform}.json"
    newer = json.dumps({"format": 1000}).encode()
    path.write_bytes(newer)
    preview = _test_graph(root, "run", "--preview", "--files", CANARY, TARGET, status=4)
    assert "newer" in preview.stderr
    _test_graph(root, "run", "--files", TARGET, status=4)
    assert path.read_bytes() == newer
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]
    assert not (root / "canary-ran").exists()
    assert not (root / "target-ran").exists()

    path.unlink()
    (root / "target-ran").unlink(missing_ok=True)
    (root / TARGET).write_text(
        _test_body("target-ran", 1)
        + f"    (Path(environ['GRAPH_FIXTURE_SIGNALS']) / {path.relative_to(root).as_posix()!r})"
          f".write_bytes({newer!r})\n",
        encoding="utf-8",
    )
    _commit_fixture(root, TARGET)
    _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
    assert (root / "target-ran").is_file()
    assert path.read_bytes() == newer
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]


def _blob_of(raw):
    from dev.tools._test_graph.core import select

    digest = select._blob_digest(len(raw))
    digest.update(raw)
    return digest.hexdigest()


def _put_blob(blobs, raw):
    """Store ``raw`` as its blob file, the way a graph run leaves it; return the id."""
    blobId = _blob_of(raw)
    (blobs / blobId).write_bytes(raw)
    return blobId


@pytest.mark.parametrize(
    "case", ["replace-refused", "change-raises-valueerror", "prepare-raises", "release-record"])
def test_a_failed_write_preserves_saved_evidence(graph_root, monkeypatch, case):
    from dev.tools._test_graph.core import select, store as runner

    config = select.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
    blobs = store / "blobs"
    pytest_hash = runner.pytest_hash(graph_root, config=config)
    blobs.mkdir()
    kept = b"kept = 1\n"
    (blobs / _blob_of(kept)).write_bytes(kept)  # present before the write: never ours to delete

    if case == "release-record":
        calls = []

        def refuse(*args, **kwargs):
            calls.append(1)
            raise ValueError("simulated merge failure")

        monkeypatch.setattr(runner, "merge_run", refuse)
        from types import SimpleNamespace
        candidate = SimpleNamespace(verify=lambda: None, origin=lambda fingerprint: "fixture", host="mac",
                                    files=frozenset({CANARY, TARGET}), batch_limit=10)
        with pytest.raises(ValueError, match="simulated merge failure"):
            runner.run_command(graph_root, io.StringIO(), io.StringIO(), config=config, named=[CANARY, TARGET],
                               candidate=candidate)
        assert calls
    else:
        def change(board):
            if case == "change-raises-valueerror":
                raise ValueError("simulated change failure")

        def prepare():
            raise RuntimeError("simulated prepare failure")

        if case == "replace-refused":
            replace = os.replace

            def refuse(source, target):
                if Path(target).name == runner._GRAPH_NAME:
                    raise OSError("simulated replace refusal")
                replace(source, target)

            monkeypatch.setattr(os, "replace", refuse)
        err = io.StringIO()
        call = lambda: runner.write_board(  # noqa: E731
            store, pytest_hash, change, err, config=config,
            prepare=prepare if case == "prepare-raises" else None)
        if case == "change-raises-valueerror":
            with pytest.raises(ValueError, match="simulated change failure"):
                call()
        elif case == "prepare-raises":
            with pytest.raises(RuntimeError, match="simulated prepare failure"):
                call()
        else:
            assert call() is False and "nothing recorded" in err.getvalue()
    assert not (store / runner._GRAPH_NAME).exists()
    assert [path.name for path in blobs.iterdir()] == [_blob_of(kept)]


def _lock_fixture(graph_root):
    from dev.tools._test_graph.core import select, store as runner

    config = select.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
    (store / "blobs").mkdir()  # some probes include legacy snapshot data
    return runner, config, store, runner.pytest_hash(graph_root, config=config)


def _hold_lock(path):
    """Lock ``path`` the way the graph does, from a second handle; return it (close it to release)."""
    fd = os.open(path, os.O_RDWR)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    return fd


@pytest.mark.parametrize("held", [b"", b"held"], ids=["empty", "bytes"])
def test_a_leftover_writer_lock_does_not_block_a_write_and_stays(graph_root, held):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    lock = store / "writer.lock"
    lock.write_bytes(held)
    assert runner.write_board(store, pytest_hash, lambda board: None, io.StringIO(), config=config)
    assert (store / runner._GRAPH_NAME).is_file()
    assert lock.read_bytes() == held
    assert runner.write_board(store, pytest_hash, lambda board: None, io.StringIO(), config=config)
    assert lock.read_bytes() == held


def test_a_writer_that_cannot_lock_in_time_records_nothing(graph_root, monkeypatch):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    blobs = store / "blobs"
    (blobs / ("1" * 40)).write_bytes(b"retain")
    lock = store / "writer.lock"
    lock.write_bytes(b"held")
    new = b"new = 1\n"

    def prepare():
        _put_blob(blobs, new)

    monkeypatch.setattr(runner, "_LOCK_TIMEOUT", 0.3)
    holder = _hold_lock(lock)
    try:
        err = io.StringIO()
        assert runner.write_board(store, pytest_hash, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        os.close(holder)
    assert "nothing recorded" in err.getvalue()
    assert not (store / runner._GRAPH_NAME).exists()
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]
    assert lock.read_bytes() == b"held"
    assert runner.write_board(store, pytest_hash, lambda board: None, io.StringIO(), config=config)


@pytest.mark.parametrize("case", ["link", "dangling-link", "folder", "fifo", "hard-link", "swap-file", "swap-link"])
def test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written(graph_root, monkeypatch, case):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    blobs = store / "blobs"
    lock = store / "writer.lock"
    outside = graph_root / "outside.txt"
    outside.write_bytes(b"outside")
    new = b"new = 2\n"

    def prepare():
        _put_blob(blobs, new)

    def link(target):
        try:
            os.symlink(target, lock)
        except (OSError, NotImplementedError, AttributeError):
            pytest.skip("symbolic links are not available here")

    holder = None
    if case == "link":
        link(outside)
    elif case == "dangling-link":
        link(graph_root / "never-made.txt")
    elif case == "folder":
        lock.mkdir()
    elif case == "fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("this host has no FIFOs (os.mkfifo)")
        os.mkfifo(lock)
    elif case == "hard-link":
        shared = store / "shared.txt"
        shared.write_bytes(b"outside")
        try:
            os.link(shared, lock)
        except (OSError, NotImplementedError, AttributeError):
            pytest.skip("hard links to the lock file cannot be made here")
        assert os.lstat(lock).st_nlink == 2
    else:
        if os.name == "nt":
            pytest.skip("os.replace cannot move a file this test holds open on Windows")
        lock.write_bytes(b"")
        holder = _hold_lock(lock)
        monkeypatch.setattr(runner, "_LOCK_TIMEOUT", 5.0)
        swapped = []

        def swap(seconds):
            if swapped:
                return
            swapped.append(seconds)
            os.replace(lock, store / "moved.lock")
            if case == "swap-link":
                link(outside)
            else:
                lock.write_bytes(b"")
            os.close(holder)

        monkeypatch.setattr(runner.time, "sleep", swap)
    err = io.StringIO()
    try:
        assert runner.write_board(store, pytest_hash, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        if holder is not None:
            try:
                os.close(holder)
            except OSError:
                pass
    assert "nothing recorded" in err.getvalue()
    assert not (store / runner._GRAPH_NAME).exists()
    assert list((store / "blobs").iterdir()) == []
    assert outside.read_bytes() == b"outside"
    assert not (graph_root / "never-made.txt").exists()
    if case in ("swap-file", "swap-link"):
        assert swapped
    if case == "hard-link":
        assert lock.read_bytes() == b"outside" and (store / "shared.txt").read_bytes() == b"outside"
    if case == "folder":
        assert lock.is_dir()
    if case in ("link", "dangling-link", "swap-link"):
        assert lock.is_symlink()
    if case == "fifo":
        assert stat.S_ISFIFO(os.lstat(lock).st_mode)


def _pass_result():
    return {"outcome": "pass", "skipped": 0, "seconds": 0}


def _fixture_key(path):
    return {path: {"test:" + path: "1" * 64}}


@pytest.mark.parametrize("scenario", ["same-board", "separate-boards", "rollback"])
def test_overlapping_writers_serialize_publication(graph_root, monkeypatch, scenario):
    import concurrent.futures
    import threading

    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    blobs = store / "blobs"
    initial = "tests/unit/test_initial.py"
    previous, second = "tests/unit/test_previous.py", "tests/unit/test_second.py"
    first_board = runner._GRAPH_NAME
    other_board = "graph-other_platform.json" if scenario != "same-board" else first_board
    first_inside, second_started, second_inside, release_first = (threading.Event() for _ in range(4))

    def write(path, raw, entered=None, started=None):
        if started is not None:
            started.set()

        def change(board):
            if entered is not None:
                entered.set()
            if entered is first_inside:
                assert release_first.wait(5)
            runner.merge_run(board, _fixture_key(path), "", {path: _pass_result()}, "wt")

        def prepare():
            _put_blob(blobs, raw)

        return runner.write_board(store, pytest_hash, change, io.StringIO(), config=config, prepare=prepare)

    seed = b"x = 1\n"
    first = b"x = 2\n"
    last = first if scenario == "rollback" else b"x = 3\n"
    assert write(initial, seed)
    before = (store / first_board).read_bytes()
    if scenario == "rollback":
        replace = os.replace

        def reject_first_board(source, target):
            if Path(target) == store / first_board:
                assert (blobs / _blob_of(first)).is_file()
                raise OSError("simulated replace refusal")
            replace(source, target)

        monkeypatch.setattr(os, "replace", reject_first_board)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        one = pool.submit(write, previous, first, first_inside)
        assert first_inside.wait(5)
        monkeypatch.setattr(runner, "_GRAPH_NAME", other_board)
        other = pool.submit(write, second, last, second_inside, second_started)
        try:
            assert second_started.wait(5) and not second_inside.wait(0.05)
        finally:
            release_first.set()
        assert one.result() is (scenario != "rollback")
        assert other.result()
    second_files = runner.read_board(store, pytest_hash, config=config)["files"]
    if scenario == "same-board":
        assert set(second_files) == {initial, previous, second}
    else:
        assert set(second_files) == {second}
        first_data = (store / first_board).read_bytes()
        if scenario == "rollback":
            assert first_data == before
        else:
            assert set(json.loads(first_data)["files"]) == {initial, previous}
    assert {path.name for path in blobs.iterdir()} == {_blob_of(raw) for raw in (seed, first, last)}


def test_fresh_repository_creates_only_the_new_store(graph_root):
    _test_graph(graph_root, "run", "--files", CANARY, TARGET)
    assert (graph_root / f".git/test-graph/graph-{sys.platform}.json").is_file()
    assert not (graph_root / ".git/test-graph/blobs").exists()
    assert not (graph_root / ".git/promise-board-4").exists()


# Files that a test guards whole and that carry no promise block yet. The Maintainer's rule is that a file
# guarded whole needs a promise block. The list starts as the block-less Python and Markdown rows of the
# guard table (promise-blocks plan 1, appendix), plus two files guarded whole since it was measured. It
# only shrinks: plan 2 removes an entry in the same commit that adds the file's block or drops its last
# whole guard, and deletes this constant when it is empty.
_WHOLE_GUARDS_AWAITING_BLOCKS = frozenset({
    "dev/modules/model-selection.md",
    "templates/modules/default-on/measurements.py",
    "templates/modules/default-on/token_budget.py",
    "templates/modules/default-on/verify_counts.py",
    "dev/plans/_template.md",
    "dev/proposals/_template.md",
    "dev/release/gitleaks-version-support.md",
    "dev/tools/_test_graph/core/certify.py",
    "dev/tools/_test_graph/languages/python/environment.py",
    "templates/core/CHANGELOG.md",
    "templates/core/dev/README.md",
    "templates/core/dev/upstream/foldback.md",
    "templates/modules/default-on/documentation_plan_template.md",
    "templates/modules/team-gated/dual-review.md",
    "templates/modules/team-gated/model-selection.md",
    "tests/check_cairn.py",
    "tests/test_verify_counts.py",
})


def _tracked_files(root):
    """Return the paths Git tracks under ``root``, or None where Git cannot say."""
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"], capture_output=True, check=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return {name for name in listed.stdout.decode("utf-8", "surrogateescape").split("\0") if name}


def _has_module_block(raw):
    """Say whether a Python file's module docstring has a ``Promises:`` section with words in it."""
    from dev.tools._test_graph.core import facts
    from dev.tools._test_graph.languages.python import reader as python_reader

    opaque, digests = python_reader.definition_digests(raw, promises=True)
    if facts.MODULE_PROMISE_UNIT not in digests:
        return False
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError):
        return False
    texts = python_reader._promise_texts(tree, []).get(facts.MODULE_PROMISE_UNIT, [])
    return any(character.isalnum() for text in texts for character in text)


def _whole_guards_without_blocks(root, config, tracked=None):
    """Return the Python and Markdown files some test under ``root`` guards whole that have no promise block.

    Reads the ``Guards:`` lists with the graph's parser, the Python module block with its definition reader
    and the Markdown block with its document reader. A block with no words in it is no block. With
    ``tracked``, only tracked test files and tracked guarded files count, so a local untracked file
    cannot change the answer.
    """
    from dev.tools._test_graph.core import select
    from dev.tools._test_graph.languages.markdown import reader as markdown_reader
    from dev.tools._test_graph.languages.python import reader as python_reader

    guarded = set()
    for path in sorted((root / config["testsPrefix"].rstrip("/")).rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if tracked is not None and relative not in tracked:
            continue
        if not select.is_test_file(relative, config):
            continue
        try:
            tree = ast.parse(path.read_bytes())
        except (SyntaxError, ValueError):
            continue
        guarded |= python_reader._test_guards(tree, config)[1]
    lacking = set()
    for name in guarded:
        path = root / name
        if not path.is_file() or not name.lower().endswith((".py", ".md")):
            continue
        if tracked is not None and name not in tracked:
            continue
        raw = path.read_bytes()
        if name.endswith(".py"):
            has_block = _has_module_block(raw)
        else:
            try:
                has_block = markdown_reader.read_document(raw, notebook=False) is not None
            except ValueError:
                has_block = False
        if not has_block:
            lacking.add(name)
    return lacking


def test_a_whole_file_guard_names_a_file_with_a_promise_block(tmp_path):
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    # Negative control on a scratch tree: a guarded file with a block gives no finding, one without is named.
    scratch = tmp_path / "scratch"
    (scratch / "tests").mkdir(parents=True)
    (scratch / "dev").mkdir()
    (scratch / "docs").mkdir()
    (scratch / "dev/blocked.py").write_text(
        '"""A module.\n\nPromises:\n- It answers.\n"""\n', encoding="utf-8")
    (scratch / "dev/bare.py").write_text('"""A module."""\n', encoding="utf-8")
    (scratch / "dev/empty.py").write_text('"""A module.\n\nPromises:\n"""\n', encoding="utf-8")
    (scratch / "docs/blocked.md").write_text("<!-- promises: it answers -->\n# Page\n", encoding="utf-8")
    (scratch / "docs/bare.md").write_text("# Page\n", encoding="utf-8")
    (scratch / "tests/test_scratch.py").write_text(
        '"""A test.\n\nGuards:\n- dev/blocked.py\n- dev/bare.py\n- dev/empty.py\n- docs/blocked.md\n- docs/bare.md\n"""\n',
        encoding="utf-8")
    assert _whole_guards_without_blocks(scratch, config) == {"dev/bare.py", "dev/empty.py", "docs/bare.md"}
    # With a tracked list, an untracked guarded file and an untracked test file do not count.
    assert _whole_guards_without_blocks(
        scratch, config, tracked={"tests/test_scratch.py", "dev/blocked.py", "dev/bare.py"}) == {"dev/bare.py"}
    assert _whole_guards_without_blocks(scratch, config, tracked={"dev/bare.py"}) == set()

    # The real tree: no unlisted file is guarded whole without a block, and no listed file is stale.
    lacking = _whole_guards_without_blocks(ROOT, config, tracked=_tracked_files(ROOT))
    unlisted = sorted(lacking - _WHOLE_GUARDS_AWAITING_BLOCKS)
    assert not unlisted, f"guarded whole with no promise block; add the block: {unlisted}"
    stale = sorted(_WHOLE_GUARDS_AWAITING_BLOCKS - lacking)
    assert not stale, f"listed, but now has a block, is not guarded whole, or is gone; remove the entry: {stale}"


def test_planning_folders_are_not_read_by_the_graph():
    """The ``unread_folders`` and ``unread_files`` settings keep lifecycle documents out of the graph's file list."""
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    assert select._kind("dev/tools/test_graph.py", config) == "code"
    for folder in ("dev/plans", "dev/proposals", "dev/strategy"):
        assert select._kind(f"{folder}/note.md", config) is None
    assert select._kind("dev/PLANNING.md", config) is None
    tree, _ids = select.read_worktree(ROOT, config)
    assert not [path for path in tree if path.startswith(("dev/plans/", "dev/proposals/", "dev/strategy/"))]
    assert "dev/PLANNING.md" not in tree
    assert any(path.startswith("dev/tools/") for path in tree)
    # Without the setting the same path has its folder's kind again.
    assert select._kind("dev/plans/note.md", dict(config, unread=())) == "code"


# ---------------------------------------------------------------------------
# Result keys: what each test file's saved result rests on
# ---------------------------------------------------------------------------


def _guarded(*names, body="def test_it():\n    pass\n", imports=""):
    head = '"""Check.\n\nGuards:\n' + "".join(f"- {name}\n" for name in names) + '"""\n' if names else '"""Check."""\n'
    return (head + imports + body).encode()


def _promised(name, text, body="return 1"):
    return (f'def {name}():\n    """Return it.\n\n    Promises:\n    - {text}\n    """\n    {body}\n').encode()


def _key_files():
    """The fixture tree every parity case edits: product code, callers, helpers, setup and data."""
    return {
        "dev/component.py": (
            b'"""Component.\n\nPromises:\n- The module returns integers.\n"""\n\n'
            + _promised("result", "Return one.") + b"\n\n"
            + b"def _private():\n    return result() + 1\n\n\n"
            + _promised("public", "Return two.", "return _private()")),
        "dev/caller.py": b"from dev.component import result\n\n\ndef read():\n    return result()\n",
        "dev/outer.py": b"from dev.caller import read\n\n\ndef outer():\n    return read()\n",
        "dev/other.py": b"def plain():\n    return 3\n",
        "dev/whole.py": b'"""Whole.\n\nPromises:\n- It answers.\n"""\n\n\ndef whole():\n    return 4\n',
        "dev/second.py": _promised("result", "Return one."),
        "dev/third.py": _promised("result", "Return three."),
        "dev/middle.py": b"from dev.component import result\n",
        "dev/facade.py": b"from dev.middle import result\n\n__all__ = ['result']\n",
        "dev/data.json": b"{}\n",
        "dev/text.json": b"{}\n",
        "docs/page.txt": b"page\n",
        "docs/guide.md": b"# Guide\n",
        "README.md": b"# Readme\n",
        "templates/docs/guide.md": b"<!-- promises: It guides. -->\n# Guide\n",
        "templates/orphan.md": b"<!-- promises: Nobody guards it. -->\n",
        "templates/mod.py": b'"""Mod.\n\nPromises:\n- It answers.\n"""\n',
        "tests/test_target.py": _guarded(
            "dev.component.result", imports="from dev.component import result\n\n\n",
            body="def test_target():\n    assert result() == 1\n"),
        "tests/test_caller.py": _guarded("dev.caller.read"),
        "tests/test_outer.py": _guarded("dev.outer.outer"),
        "tests/test_plain.py": _guarded("dev.other.plain"),
        "tests/test_importer.py": _guarded(imports="from dev.other import plain\n\n\n", body="def test_importer():\n    assert plain() == 3\n"),
        "tests/test_whole.py": _guarded("dev/whole.py"),
        "tests/test_facade.py": _guarded(
            imports="from dev.facade import result\n\n\n", body="def test_facade():\n    assert result() == 1\n"),
        "tests/test_data.py": _guarded("dev/data.json"),
        "tests/test_text.py": _guarded(body="NAME = 'dev/text.json'\n\n\ndef test_text():\n    pass\n"),
        "tests/test_listed.py": _guarded(
            imports="from pathlib import Path\n\n\n",
            body="def test_listed():\n    assert list(Path('docs').glob('*.txt')) == []\n"),
        "tests/test_root.py": _guarded("README.md"),
        "tests/test_prose.py": _guarded("docs/guide.md"),
        "tests/test_prose_text.py": _guarded(body="NAME = 'docs/guide.md'\n\n\ndef test_prose_text():\n    pass\n"),
        "tests/test_declared.py": _guarded("templates/docs/guide.md"),
        "tests/test_templates_dir.py": _guarded("templates/docs/"),
        "tests/test_mod.py": _guarded("templates/mod.py"),
        "tests/test_support.py": _guarded(
            imports="from tests.support import build, Maker\n\n\n",
            body="def test_support():\n    assert build() == 1 and Maker().run() == 2\n"),
        "tests/test_maker.py": _guarded(
            imports="from tests.support import Maker\n\n\n", body="def test_maker():\n    assert Maker().run() == 2\n"),
        "tests/test_mention.py": _guarded(body="build = 1\n\n\ndef test_mention():\n    assert build\n"),
        "tests/support.py": (
            b"def build():\n    return 1\n\n\nclass Maker:\n    def run(self):\n        return self._step()\n\n"
            b"    def _step(self):\n        return 2\n"),
        "tests/unit/conftest.py": (
            b'import pytest\n\nLIMIT = 3\n\n\n@pytest.fixture\ndef box():\n    return LIMIT\n\n\n'
            b'def make_limit():\n    """Make one.\n\n    Promises:\n    - It makes a limit.\n    """\n    return 4\n\n\n'
            b'def pytest_configure(config):\n    pass\n'),
        "tests/unit/test_box.py": _guarded(body="def test_box(box):\n    assert box == 3\n"),
        "tests/unit/test_boxed.py": _guarded("tests.unit.conftest.make_limit"),
        "tests/unit/test_below.py": _guarded(),
        "tests/unit/plug.py": b"VALUE = 1\n",
    }


def _key_inputs(graph, config, files):
    """Build ``(tree, ids)`` as ``read_revision`` would, hashing every file as Git does."""
    tree, ids = {}, {}
    for path, raw in files.items():
        kind = None
        if isinstance(raw, tuple):
            raw, kind = raw
        blob = _blob_of(raw)
        if graph._is_code_path(path, config):
            tree[path] = graph._declared_input(path, raw, blob) if graph._is_declared_source(path, config) else raw
            ids[path] = blob
            continue
        value = graph._data_value(path, blob, None).decode("ascii")
        if kind == "md-other":
            value = "md-other:" + blob
        ids[path] = value
        tree[path] = (graph._declared_input(path, raw, blob) if graph._is_declared_markdown(path, config)
                      else value.encode("ascii"))
    return tree, ids


def _sub(path, old, new):
    def edit(files):
        text = files[path].decode()
        assert old in text, (path, old)
        files[path] = text.replace(old, new, 1).encode()
    return edit


def _put(path, raw):
    def edit(files):
        files[path] = raw
    return edit


def _remove(path):
    def edit(files):
        del files[path]
    return edit


# Case id: (entry kind it exercises, edits, extra tests whose key changes though select picks nothing for them
# (a difference of the plan, D1 to D9) or "rest" for every other test, whether select picks a file, config change).
_KEY_CASES = {
    "promise-edit": ("promise", [_sub("dev/component.py", "- Return one.", "- Return an integer.")], set(), True, None),
    "promise-added": ("promise", [_sub("dev/other.py", "def plain():\n", 'def plain():\n    """Plain.\n\n    Promises:\n    - Return three.\n    """\n')], set(), True, None),
    "promise-lost": ("promise", [_sub("dev/component.py", "\n\n    Promises:\n    - Return one.", "")], set(), True, None),
    "module-block": ("promise", [_sub("dev/component.py", "- The module returns integers.", "- The module returns numbers.")], set(), True, None),
    "no-second-level": ("promise", [_sub("dev/component.py", "- Return one.", "- Return a one.")], set(), True, None),
    "test-edit": ("test", [_sub("tests/test_target.py", "== 1", "== 2")], set(), True, None),
    "test-comment": ("test", [_sub("tests/test_target.py", "def test_target", "# a comment\ndef test_target")], set(), False, None),  # a comment-only edit changes no key (v0.9.1)
    "guard-edit": ("guards", [_sub("tests/test_plain.py", "dev.other.plain", "other.plain")], set(), True, None),
    "new-test": ("absent", [_put("tests/test_new.py", _guarded())], set(), True, None),
    "conftest-fixture": ("support", [_sub("tests/unit/conftest.py", "return LIMIT", "return LIMIT + 0")], {"tests/unit/test_box.py"}, False, None),
    "conftest-hook": ("support", [_sub("tests/unit/conftest.py", "(config):\n    pass", "(config):\n    return None")], {"tests/unit/test_box.py", "tests/unit/test_boxed.py", "tests/unit/test_below.py"}, False, None),
    "conftest-promise": ("support", [_sub("tests/unit/conftest.py", "- It makes a limit.", "- It makes a number.")], set(), True, None),
    "plugin-registration": ("support", [_sub("tests/unit/conftest.py", "LIMIT = 3", "LIMIT = 3\npytest_plugins = ['tests.unit.plug']")], {"tests/unit/test_box.py", "tests/unit/test_boxed.py", "tests/unit/test_below.py"}, False, None),
    "helper-edit": ("support", [_sub("tests/support.py", "return 1\n\n\nclass", "return 5\n\n\nclass")], {"tests/test_mention.py"}, True, None),
    "helper-private-method": ("support", [_sub("tests/support.py", "return 2", "return 7")], set(), True, None),
    "helper-deleted": ("support", [_sub("tests/support.py", "def build():\n    return 1\n\n\n", "")], set(), True, None),
    "helper-module-removed": ("support", [_remove("tests/support.py")], set(), True, None),
    "export-rebound": ("export", [_sub("dev/facade.py", "from dev.middle import result", "from dev.component import result")], {"tests/test_facade.py"}, False, None),
    "all-entry-lost": ("export", [_sub("dev/facade.py", "__all__ = ['result']", "__all__ = []")], set(), True, None),
    "becomes-opaque": ("opaque", [_sub("dev/other.py", "def plain():", "def plain(:")], "rest", True, None),
    "was-opaque": ("opaque", [_sub("dev/other.py", "def plain():", "def plain(:"), "SWAP"], "rest", True, None),
    "declared-refused": ("opaque", [_put("templates/mod.py", b'"""Mod.\n\nPromises:\n"""\n')], "rest", True, None),
    "conftest-opaque": ("support", [_sub("tests/unit/conftest.py", "def box():", "def box(:")], set(), True, None),
    "data-guarded": ("data", [_put("dev/data.json", b'{"a": 1}\n')], set(), True, None),
    "data-in-text": ("data", [_put("dev/text.json", b'{"a": 1}\n')], set(), True, "text"),
    "data-in-text-off": ("data", [_put("dev/text.json", b'{"a": 1}\n')], set(), False, None),
    "listed-folder": ("data", [_put("docs/page.txt", b"changed\n")], set(), True, None),
    "root-file": ("data", [_put("README.md", b"# Changed\n")], set(), True, None),
    "markdown-prose": ("data", [_put("docs/guide.md", b"# Changed\n")], set(), True, None),
    "markdown-irregular": ("data", [_put("docs/guide.md", (b"# Changed\n", "md-other"))], set(), True, None),
    "broad": ("data", [_put("docs/page.txt", b"changed\n")], set(), True, "broad"),
    "declared-comment": ("declared", [_sub("templates/docs/guide.md", "It guides.", "It guides well.")], set(), True, None),
    "declared-added": ("declared", [_put("templates/docs/extra.md", b"<!-- promises: It adds. -->\n")], set(), True, None),
    "declared-unreadable": ("declared", [_sub("templates/orphan.md", "<!-- promises: Nobody guards it. -->", "<!-- promises: a -->\n<!-- promises: b -->")], set(), True, None),
    "owner-body": ("body", [_sub("dev/component.py", "    return 1\n", "    return 11\n")], set(), True, None),
    "whole-file-body": ("file", [_sub("dev/whole.py", "return 4", "return 44")], set(), True, None),
}


def _key_stale(graph, config, edits, configChange=None):
    """Return ``(selected, stale)`` for one edit: what ``select`` names, and what a key comparison would."""
    config = {**config, "broad_folders": ["unit"]} if configChange == "broad" else config
    config = {**config, "text_guards": True} if configChange == "text" else config
    before = _key_files()
    after = _key_files()
    for edit in edits:
        if edit == "SWAP":
            before, after = after, before
            continue
        edit(after)
    oldTree, oldIds = _key_inputs(graph, config, before)
    newTree, newIds = _key_inputs(graph, config, after)
    selected = set(graph.select_tests(oldTree, newTree, config)["selected"])
    oldKeys = graph.result_keys(oldTree, oldIds, config)
    newKeys = graph.result_keys(newTree, newIds, config)
    stale = {test for test in newKeys
             if test not in oldKeys or graph.key_mismatch(oldKeys[test], newKeys[test])}
    return selected, stale, set(newKeys)


@pytest.mark.parametrize("case", list(_KEY_CASES))
def test_select_picks_only_files_whose_key_changes(case):
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    _kind, edits, extra, mustSelect, configChange = _KEY_CASES[case]
    selected, stale, tests = _key_stale(select, config, edits, configChange)
    assert not mustSelect or selected, "select picks nothing, so the case checks nothing"
    assert selected <= stale, f"select picked files whose key did not change: {sorted(selected - stale)}"
    expected = tests - selected if extra == "rest" else extra
    assert stale - selected == expected, sorted((stale - selected) ^ expected)


def test_keys_are_independent_of_the_python_version(monkeypatch):
    from dev.tools._test_graph.core import select

    config = select.load_config(ROOT / "dev/tools")
    tree, ids = _key_inputs(select, config, _key_files())
    keys = select.result_keys(tree, ids, config)
    assert len(keys) > 20 and max(len(key) for key in keys.values()) > 5
    monkeypatch.setattr(ast, "dump", lambda *args, **kwargs: "")
    assert select.result_keys(tree, ids, config) == keys


def test_key_comparison_names_each_difference():
    from dev.tools._test_graph.core import select

    blob = "a" * 40
    stored = {"graph:key": "1", "test:t": "1" * 64, "file:gone": blob, "body:b": "2" * 64}
    current = {"graph:key": "1", "test:t": "4" * 64, "file:new": blob, "guard:g": "unresolved",
               "body:b": "2" * 64, "opaque:o": "unverified:" + blob}
    assert set(select.key_mismatch(stored, current)) == {"test:t", "file:gone", "file:new", "guard:g", "opaque:o"}
    changed = select.key_mismatch(stored, dict(stored, **{"test:t": "4" * 64}))
    removed = select.key_mismatch(stored, {name: value for name, value in stored.items() if name != "file:gone"})
    added = select.key_mismatch(stored, dict(stored, **{"file:extra": blob}))
    assert (changed, removed, added) == (["test:t"], ["file:gone"], ["file:extra"])
    # A current value that cannot be compared differs even when it equals the stored one.
    assert select.key_mismatch({"declared:d": "unverified:" + blob}, {"declared:d": "unverified:" + blob}) == ["declared:d"]
    assert select.key_mismatch({"guard:g": "unresolved"}, {"guard:g": "unresolved"}) == ["guard:g"]
    assert select.key_mismatch({"graph:key": "1"}, {"graph:key": "1"}) == []


def test_read_revision_ignores_replace_refs(graph_root):
    from dev.tools._test_graph.core import select

    config = select.load_config(graph_root / "dev/tools")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=graph_root, check=True,
                          capture_output=True, text=True).stdout.strip()
    tree, ids = select.read_revision(graph_root, head, config)
    assert "dev/component.py" in tree and "dev/component.py" in ids
    assert select.read_revision(graph_root, "HEAD", config) is None
    assert select.read_revision(graph_root, head.upper(), config) is None

    # Replace the component's blob and the commit itself.
    blob = ids["dev/component.py"]
    other = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=graph_root, check=True, capture_output=True,
                           input=b"def result():\n    return 99\n").stdout.decode().strip()
    _git(graph_root, "replace", blob, other)
    assert select._read_blobs(graph_root, [blob])[blob] == tree["dev/component.py"]
    assert select.read_revision(graph_root, head, config) == (tree, ids)
    (graph_root / "later.txt").write_text("later\n", encoding="utf-8")
    _git(graph_root, "add", "later.txt")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Later")
    later = subprocess.run(["git", "rev-parse", "HEAD"], cwd=graph_root, check=True,
                           capture_output=True, text=True).stdout.strip()
    _git(graph_root, "replace", head, later)
    assert "later.txt" not in select._list_revision(graph_root, head)
    assert select.read_revision(graph_root, head, config) == (tree, ids)


def test_every_line_of_a_support_file_is_in_exactly_one_entry():
    from dev.tools._test_graph.languages.python import reader as python_reader

    sources = {path.name: path.read_bytes() for path in sorted((ROOT / "tests").glob("*.py"))
               if not path.name.startswith("test_")}
    sources["shared-lines"] = (b"import os, sys\nA = 1; B = 2\nif os:\n    C = 3\nelse:\n    D = 4\n"
                               b"# note\n\n@decorate\ndef f():\n    return A\n\n\nX['k'] = 1\nA = 5\n")
    assert len(sources) > 5
    for name, raw in sources.items():
        layout = python_reader.source_layout(raw)
        if layout is None:
            continue
        groups, rest = python_reader.line_groups(layout)
        numbers = sorted(number for covered in groups.values() for number in covered) + sorted(rest)
        assert sorted(numbers) == list(range(1, len(layout["lines"]) + 1)), name
        assert len(numbers) == len(set(numbers)), name


def test_plain_run_and_status_leave_out_files_not_flagged_for_the_host(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool.test_graph_roster]\n', encoding='utf-8')
    (graph_root / 'dev/tools/_test_graph/core/roster.py').write_text(
        'def files_for_host(root, host):\n'
        f'    return {{{TARGET!r}, {CANARY!r}}}\n'
        'def release_only_paths(root):\n'
        '    return set()\n',
        encoding='utf-8')
    _commit_fixture(graph_root, 'pyproject.toml', 'dev/tools/_test_graph/core/roster.py')
    (graph_root / 'tests/conftest.py').write_text('ROUTINE_RUN_FILE_THRESHOLD = 1\n', encoding='utf-8')
    _commit_fixture(graph_root, 'tests/conftest.py')
    unstated = _test_graph(graph_root, 'run', '--full', status=4)
    assert '2 test files exceed the routine limit of 1' in unstated.stderr
    wrong = _test_graph(graph_root, 'run', '--maintainer-approved', '3', '--full', status=4)
    assert '--maintainer-approved 3 does not match this run of 2 test files' in wrong.stderr
    assert not (graph_root / 'canary-ran').exists()
    result = _test_graph(graph_root, 'run', '--maintainer-approved', '2', '--full')
    assert 'ran 2 test file(s)' in result.stdout
    assert not (graph_root / 'neighbor-ran').exists()
    named = _test_graph(graph_root, 'run', '--files', NEIGHBOR)
    assert '1 test file(s) deselected by the host roster' in named.stdout
    assert 'test_neighbor.py' not in _test_graph(graph_root, 'status').stdout


def test_a_graph_run_appends_one_line_with_the_identity_it_ran_under(tmp_path, monkeypatch):
    """The runs log gets one line per run; its identity is the one intent.py stage records, or null.

    The helper is called directly, so no test graph runs.
    """
    for name in ('CODEX_THREAD_ID', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_CODE_AGENT_ID', 'ANTIGRAVITY_CONVERSATION_ID'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.syspath_prepend(str(ROOT / 'dev' / 'tools'))
    root = tmp_path.resolve()
    subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True)
    from dev.tools._test_graph.core import store
    namespace = vars(store)
    monkeypatch.setattr(store, '_RUN_TOTALS', {})  # a private copy: the real totals are not left marked as launched
    log_run, totals = namespace['_log_run'], namespace['_RUN_TOTALS']
    log_run(root, 50.0, 51.0, 4)  # pytest never started: no line, and no store folder
    assert not (root / '.git' / 'test-graph').exists()
    totals['launched'] = True
    log_run(root, 100.0, 104.5, 0)  # a run that started pytest, but no store exists yet: still no folder made
    assert not (root / '.git' / 'test-graph').exists()
    namespace['find_store'](root, create=True)
    log_run(root, 100.0, 104.5, 0)
    monkeypatch.setenv('CODEX_THREAD_ID', 'thread-port-1')
    # Printing a run's results must not drop the 'launched' mark (it once did, so real runs logged nothing).
    import types
    plan = types.SimpleNamespace(report={'files': {}, 'unguarded': []}, applicable=set())
    namespace['_print_run_results'](plan, {f'tests/test_{n}.py': {'outcome': 'pass', 'seconds': 2.5 / 3}
                                         for n in 'abc'}, False, io.StringIO())
    log_run(root, 200.0, 201.0, 1)
    records = [json.loads(line) for line in
               (root / '.git' / 'test-graph' / 'runs.jsonl').read_text(encoding='utf-8').splitlines()]
    assert (records[0]['start'], records[0]['end'], records[0]['status'], records[0]['run']) == (100.0, 104.5, 0, None)
    assert records[1]['start'] == 200.0 and records[1]['end'] == 201.0 and records[1]['status'] == 1
    assert records[1]['files'] == 3 and abs(records[1]['seconds'] - 2.5) < 1e-9
    assert len(records[1]['run']) == 64 and set(records[1]['run']) <= set('0123456789abcdef')
    assert records[1]['names'] == ['tests/test_a.py', 'tests/test_b.py', 'tests/test_c.py']
    big = {f'tests/test_{n}.py': {'outcome': 'pass', 'seconds': 0.0} for n in range(1001)}
    namespace['_print_run_results'](plan, big, False, io.StringIO())
    log_run(root, 300.0, 301.0, 0)
    last = json.loads((root / '.git' / 'test-graph' / 'runs.jsonl').read_text(encoding='utf-8').splitlines()[-1])
    assert last['files'] == 1001 and last['names_omitted'] is True and 'names' not in last


def test_whole_file_guard_without_a_promise_block_keys_on_the_file(graph_root):
    from dev.tools._test_graph.core import select

    probe = "tests/test_whole_file.py"
    (graph_root / "notes").mkdir()
    (graph_root / "notes/plan.md").write_text("one\n", encoding="utf-8")
    (graph_root / probe).write_text(
        '"""Whole-file guards.\n\nGuards:\n- notes/plan.md\n- notes/missing.md\n"""\n\ndef test_it():\n    pass\n',
        encoding="utf-8")
    _git(graph_root, "add", ".")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add whole-file guard")
    config = select.load_config(graph_root / "dev/tools")

    def key():
        tree, ids = select.read_worktree(graph_root, config)
        return select.result_keys(tree, ids, config)[probe]

    saved = key()
    assert saved["guard:notes/missing.md"] == "unresolved"
    assert saved["guard:notes/plan.md"] != "unresolved"
    # The missing path fails closed; the file guard alone reads green after a pass and stale after an edit.
    assert select.key_mismatch(saved, key()) == ["guard:notes/missing.md"]
    (graph_root / "notes/plan.md").write_text("two\n", encoding="utf-8")
    assert "guard:notes/plan.md" in select.key_mismatch(saved, key())


def test_a_passing_pytest_file_cannot_publish_with_an_unreadable_whole_file_guard(graph_root):
    from dev.tools._test_graph.core import select, store

    refused = "dev/refused.py"
    (graph_root / refused).write_bytes(b"\0unreadable")
    (graph_root / TARGET).write_text(
        _test_body("target-ran", 1).replace("- dev/component.py", f"- {refused}"), encoding="utf-8")
    _commit_fixture(graph_root, refused, TARGET)
    config = select.load_config(graph_root)
    assert not config.get("plugins")
    _test_graph(graph_root, "run", "--files", CANARY)

    run = _test_graph(graph_root, "run", "--files", TARGET, NEIGHBOR)
    assert (graph_root / "target-ran").is_file()
    assert f"pass withheld for an unverified promise: {TARGET}" in run.stderr
    board = store.read_board(store.find_store(graph_root), store.pytest_hash(graph_root, config=config), config=config)
    assert "pass" not in board["files"].get(TARGET, {})
    assert board["files"][NEIGHBOR]["pass"]


def test_comment_and_blank_line_edits_leave_a_python_key_unchanged(graph_root):
    from dev.tools._test_graph.core import select

    config = select.load_config(graph_root / "dev/tools")
    component = graph_root / "dev/component.py"
    component.write_text('"""Docs."""\n\ndef result():\n    return 1\n', encoding="utf-8")

    def keys():
        tree, ids = select.read_worktree(graph_root, config)
        return select.result_keys(tree, ids, config)[TARGET], ids

    saved, ids = keys()
    assert saved["file:dev/component.py"] != ids["dev/component.py"]
    component.write_text('# a new comment\n"""Docs."""\n\n\n# another, \u00e9\ndef result():  # trailing\n'
                         '\n    return 1\n\n', encoding="utf-8")
    edited, edited_ids = keys()
    assert edited_ids["dev/component.py"] != ids["dev/component.py"]  # the bytes did change
    assert select.key_mismatch(saved, edited) == []
    component.write_text('"""Docs, changed."""\n\ndef result():\n    return 1\n', encoding="utf-8")
    assert "file:dev/component.py" in select.key_mismatch(saved, keys()[0])  # a docstring edit still reruns
    component.write_text('"""Docs."""\n\ndef result():\n    return 2\n', encoding="utf-8")
    assert "file:dev/component.py" in select.key_mismatch(saved, keys()[0])  # a code edit still reruns
    component.write_text('"""Docs."""\n\ndef result(:\n', encoding="utf-8")
    broken, broken_ids = keys()
    assert broken["file:dev/component.py"] == broken_ids["dev/component.py"]  # a file that does not parse keeps its blob id
    # The test file's own key ignores a comment too (the docstring cut is made after the strip).
    test_file = graph_root / TARGET
    before = keys()[0]
    test_file.write_text(test_file.read_text(encoding="utf-8") + "\n\n# trailing remark\n", encoding="utf-8")
    after = keys()[0]
    assert before["test:" + TARGET] == after["test:" + TARGET]


def test_a_comment_free_hash_is_the_same_on_each_python_and_keeps_strings(tmp_path):
    from dev.tools._test_graph.languages import reader_for

    source = ('#!/usr/bin/env python\n"""Doc\n\n# not a comment\n"""\nX = 1  # na\u00efve \u00e9\n\n\n# remark\n'
              'Y = f"""a\n\n# b {X}\nc"""  # real\n'
              'Z = "caf\u00e9"  # \u00e9\n').encode()
    reader = reader_for("m.py")
    baseline = reader.file_digest("m.py", source, "blob")
    assert reader.file_digest("m.py", source + b"# more\n\n", "blob") == baseline
    assert reader.file_digest("m.py", source.replace(b"# not a comment", b"# a comment"), "blob") != baseline
    assert reader.file_digest("m.py", b"def (:\n", "blob") == "blob"
    path = tmp_path / "sample.py"
    path.write_bytes(source)
    script = (
        "import sys\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from _test_graph.languages import reader_for\n"
        "reader = reader_for('m.py')\n"
        "print(reader.file_digest('m.py', Path(sys.argv[2]).read_bytes(), 'blob'))"
    )
    outputs = {}
    for name in {sys.executable, shutil.which("python3") or sys.executable, shutil.which("python3.12") or sys.executable,
                 shutil.which("python3.13") or sys.executable}:
        done = subprocess.run([name, "-c", script, str(ROOT / "dev/tools"), str(path)], capture_output=True,
                              text=True, timeout=60, check=False)
        if done.returncode == 0:
            version = subprocess.run([name, "-c", "import sys; print(sys.version_info[:2])"], capture_output=True,
                                     text=True, timeout=60, check=False).stdout
            outputs[version] = done.stdout
    outputs[repr(sys.version_info[:2])] = baseline + "\n"
    assert len(set(outputs.values())) == 1, outputs


_HOST = os.name


def _skip_module(*, before="", mark=f'pytest.mark.skipif(os.name == {_HOST!r}, reason="this host")', after=""):
    return ('"""Skip-mark fixture."""\nimport os\nimport pytest\n' + before + f"pytestmark = {mark}\n" + after
            + "def test_it():\n    assert True\n").encode()


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_a_whole_module_os_skip_leaves_the_file_out(newline):
    from dev.tools._test_graph.core import store as graph_store
    raw = _skip_module().replace(b"\n", newline.encode())
    assert graph_store._excluded_on_platform(raw, frozenset())
    other = "posix" if _HOST == "nt" else "nt"
    off_host = _skip_module(mark=f'pytest.mark.skipif(os.name == {other!r}, reason="other host")')
    assert not graph_store._excluded_on_platform(off_host, frozenset())
    companion = _skip_module(mark=f'[pytest.mark.skipif(os.name == {_HOST!r}, reason="host"), pytest.mark.slow]')
    assert graph_store._excluded_on_platform(companion, frozenset({"slow"}))
    assert not graph_store._excluded_on_platform(companion, frozenset())


_DISPUTED = {
    "a tuple mark": {"mark": f"(pytest.mark.skipif(os.name == {_HOST!r}, reason='host'),)"},
    "a mark with no reason": {"mark": f"pytest.mark.skipif(os.name == {_HOST!r})"},
    "a companion mark outside the registered set": {
        "mark": f"[pytest.mark.skipif(os.name == {_HOST!r}, reason='host'), pytest.mark.slow]"},
    "a name rebound after the mark": {"after": "os = None\n"},
    "a statement other than an import before the mark": {"before": "HOST = 1\n"},
    "a from-import before the mark": {"before": "from os import name\n"},
    "a later import that rebinds the module": {"after": "import sys as os\n"},
    "a store into the module attribute": {"after": "os.name = 'posix'\n"},
    "sys.modules is touched": {"after": "import sys\nsys.modules['os'] = None\n"},
    "sys.modules reached through an alias": {
        "after": "import sys as s\ns.modules[__name__].pytestmark = []\n"},
    "vars() called": {"after": "vars()\n"},
    "delattr() called": {"after": "delattr(os, 'name')\n"},
    "exec() called": {"after": "exec('x = 1')\n"},
    "eval() called": {"after": "eval('1')\n"},
    "compile() called": {"after": "compile('1', '', 'eval')\n"},
    "__import__() called": {"after": "__import__('os')\n"},
    "importlib imported": {"after": "import importlib\n"},
    "builtins imported": {"after": "import builtins\n"},
    "__builtins__ read": {"after": "_ = __builtins__\n"},
    "__dict__ read": {"after": "_ = os.__dict__\n"},
    "globals() rewritten before the mark": {"before": "globals()['os'] = types.SimpleNamespace(name='nt')\n"},
    "pytestmark reset after the mark": {"after": "setattr(__import__(__name__), 'pytestmark', [])\n"},
}


@pytest.mark.parametrize("case", list(_DISPUTED), ids=list(_DISPUTED))
def test_a_disputed_skip_declaration_stays_listed(case):
    from dev.tools._test_graph.core import store as graph_store
    assert not graph_store._excluded_on_platform(_skip_module(**_DISPUTED[case]), frozenset())


def test_skipping_disabled_by_addopts_leaves_no_companion_check(tmp_path):
    from dev.tools._test_graph.core import store as graph_store
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = "-p no:skipping"\n', encoding="utf-8")
    config = {"skip_plugin": "", "root": tmp_path, "pytest_config": "pyproject.toml", "programs": []}
    assert graph_store._platform_companions(config) is None


SKIPPED = "tests/test_skipped.py"


def _commit_host_skipped_file(graph_root):
    (graph_root / SKIPPED).write_text(
        '"""Skipped on this host."""\nimport os\nimport pytest\n'
        f'pytestmark = pytest.mark.skipif(os.name == {_HOST!r}, reason="this host")\n'
        'def test_never():\n    assert False\n', encoding="utf-8")
    _git(graph_root, "add", SKIPPED)
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add host-skipped file")


def test_status_run_and_certify_leave_out_a_skipped_file(graph_root):
    _commit_host_skipped_file(graph_root)
    _test_graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    _test_graph(graph_root, "run", "--files", TARGET)
    assert "1 test file(s) left out by this platform's skip mark" in _test_graph(graph_root, "status").stdout
    certify = _test_graph(graph_root, "certify", status=1)
    assert f"left out by this platform's skip mark: {SKIPPED}" in certify.stdout


def test_a_named_left_out_file_is_deselected_not_refused(graph_root):
    _commit_host_skipped_file(graph_root)
    _test_graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    named = _test_graph(graph_root, "run", "--files", SKIPPED, TARGET)
    assert "1 test file(s) deselected by this platform's skip mark" in named.stdout
    assert "ran 1 test file(s)" in named.stdout
    assert (graph_root / "target-ran").exists()


def test_a_canary_part_with_every_file_left_out_falls_back(graph_root):
    from dev.tools._test_graph.core import select, store as graph_store
    config = select.load_config(graph_root / "dev/tools")
    mark = graph_store._mark_expr(config)
    applicable = {TARGET, NEIGHBOR}
    bare = graph_store._canary_batch("general canary", mark, {SKIPPED}, applicable, set(), None, config)
    assert bare.paths == []
    left = dict(config, ordinaryLeftOut=frozenset({SKIPPED}))
    fallback = graph_store._canary_batch("general canary", mark, {SKIPPED}, applicable, set(), None, left)
    assert fallback.paths == [NEIGHBOR]


def test_the_roster_decides_under_cross_platform(graph_root):
    _commit_host_skipped_file(graph_root)
    pyproject = graph_root / "pyproject.toml"
    pyproject.write_text(pyproject.read_text(encoding="utf-8") + "\n[tool.test_graph_roster]\n", encoding="utf-8")
    (graph_root / "dev/tools/_test_graph/core/roster.py").write_text(
        "def files_for_host(root, host):\n"
        f"    return {{{SKIPPED!r}, {TARGET!r}, {CANARY!r}}}\n"
        "def release_only_paths(root):\n"
        "    return set()\n", encoding="utf-8")
    _commit_fixture(graph_root, "pyproject.toml", "dev/tools/_test_graph/core/roster.py")
    _test_graph(graph_root, "run", "--cross-platform", "--files", CANARY)  # the canary admits this environment
    result = subprocess.run([sys.executable, "dev/tools/test_graph.py", "run", "--cross-platform",
                             "--files", SKIPPED], cwd=graph_root, capture_output=True, text=True, check=False)
    assert "deselected" not in result.stdout
    assert "ran 1 test file(s)" in result.stdout


_RECORD_RELEASE_CONFIG = """
import json, sys
sys.path.insert(0, 'dev/tools')
from _test_graph.core import cli, store as graph
seen = []


def recorder(real):
    def wrapped(*args, **kwargs):
        config = kwargs['config'] if 'config' in kwargs else args[-1]
        seen.append('ordinaryLeftOut' in config)
        return real(*args, **kwargs)
    return wrapped


for name in ('run_command', '_release_verdict', '_run_release_spot_check'):
    setattr(graph, name, recorder(getattr(graph, name)))
status = cli.main(sys.argv[1:], start='dev/tools')
print(json.dumps({'seen': seen, 'status': status}))
"""


def test_a_release_required_file_the_mark_leaves_out_is_still_a_gap(graph_root, monkeypatch):
    root = graph_root
    signals = root.parent / f"{root.name}-release-signals"
    signals.mkdir()
    monkeypatch.setenv("GRAPH_FIXTURE_SIGNALS", str(signals))
    _commit_host_skipped_file(root)
    shutil.copyfile(ROOT / "tests/conftest.py", root / "tests/conftest.py")  # the release launch requires it
    _install_fixture_release(root, [SKIPPED, TARGET], limit=40)
    _git(root, "add", "dev", "tests")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Set up a release roster with a skipped file")
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    release = subprocess.run([sys.executable, "-c", _RECORD_RELEASE_CONFIG, "certify", "--release"],
                             cwd=root, capture_output=True, text=True, check=False, timeout=600)
    recorded = json.loads(release.stdout.splitlines()[-1])
    assert recorded["seen"] and not any(recorded["seen"]), release.stdout + release.stderr
    # The ordinary graph left the skipped file out, so it has no result: still a release gap.
    assert recorded["status"] == 1, release.stdout + release.stderr
    assert f"  {SKIPPED} — stale" in release.stdout.replace("\\", "/"), release.stdout + release.stderr
    refusal = _test_graph(root, "run", "--release-spot-check", "--seed", "6", status=1)
    assert "certification gaps" in refusal.stderr and "PASS" not in refusal.stdout


def test_the_accepted_files_list_reads_either_name_and_refuses_both(graph_root):
    from dev.tools._test_graph.core import select, store as runner

    config = select.load_config(graph_root)
    line = f"* {TARGET} left out on purpose\n"
    new, old = graph_root / "tests/graph_accepted.txt", graph_root / "tests/board_accepted.txt"
    err = io.StringIO()
    assert runner.read_accepted(graph_root, config=config, err=err) == {} and err.getvalue() == ""
    old.write_text(line, encoding="utf-8")
    assert runner.read_accepted(graph_root, config=config, err=err) == {TARGET: "left out on purpose"}
    assert "rename tests/board_accepted.txt to tests/graph_accepted.txt" in err.getvalue()
    new.write_text(line, encoding="utf-8")
    with pytest.raises(ValueError, match="both tests/board_accepted.txt and tests/graph_accepted.txt"):
        runner.read_accepted(graph_root, config=config, err=io.StringIO())
    old.unlink()
    quiet = io.StringIO()
    assert runner.read_accepted(graph_root, config=config, err=quiet) == {TARGET: "left out on purpose"}
    assert quiet.getvalue() == ""
    new.write_text("* nowhere/test_x.py reason\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):  # the same checks on the new name
        runner.read_accepted(graph_root, config=config, err=io.StringIO())


def test_a_native_mark_needs_a_roster_that_runs_its_file():
    from dev.tools._test_graph.core import release as graph_release

    reader = graph_release
    marks = {NEIGHBOR + '::test_other_platform': reader.NativeMark('nt', None)}
    # Windows runs the file: no problem. Only Mac and Linux run it: refused.
    assert graph_release.native_roster_problems(marks, {
        'mac': {NEIGHBOR}, 'linux': {NEIGHBOR}, 'windows': {NEIGHBOR}}) == []
    problems = graph_release.native_roster_problems(marks, {
        'mac': {NEIGHBOR}, 'linux': {NEIGHBOR}, 'windows': set()})
    assert len(problems) == 1 and 'does not run its file' in problems[0]
    posix = {NEIGHBOR + '::test_other_platform': reader.NativeMark('posix', None)}
    assert graph_release.native_roster_problems(posix, {
        'mac': set(), 'linux': set(), 'windows': {NEIGHBOR}})
    assert graph_release.native_roster_problems(posix, {
        'mac': set(), 'linux': {NEIGHBOR}, 'windows': set()}) == []


@pytest.mark.parametrize("case", [
    "lf_code_crlf_copy",
    "lf_data_crlf_copy",
    "bat_eol_crlf",
    "real_edit_under_eol_lf",
    "no_attributes_global_autocrlf_input",
    "untracked_file_under_tests",
])
def test_crlf_working_copy_and_line_ending_refusals(graph_root, tmp_path, monkeypatch, case):
    root = graph_root
    if case in ("lf_code_crlf_copy", "lf_data_crlf_copy", "bat_eol_crlf",
                "real_edit_under_eol_lf", "untracked_file_under_tests"):
        (root / ".gitattributes").write_bytes(b"* text=auto eol=lf\n*.bat text eol=crlf\n")
        _commit_fixture(root, ".gitattributes")

    if case == "lf_code_crlf_copy":
        component = root / "dev/component.py"
        component.write_bytes(component.read_bytes().replace(b"\n", b"\r\n"))
        assert _test_graph(root, "select", "HEAD").stdout.splitlines() == []
        run = _test_graph(root, "run", "--files", CANARY, TARGET)
        status = _test_graph(root, "status").stdout
        assert "tests/  green 1" in status and "test_target.py" not in status, run.stdout + status
    elif case == "lf_data_crlf_copy":
        data = root / "tests/notes.txt"
        data.write_bytes(b"line one\nline two\n")
        target = root / TARGET
        target.write_text(
            '"""Data guard test.\n\nGuards:\n- dev/component.py\n- tests/notes.txt\n"""\n'
            'from os import environ\nfrom pathlib import Path\nfrom dev.component import result\n\n'
            'def test_result():\n'
            '    (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / "target-ran").touch()\n'
            '    assert result() == 1\n',
            encoding="utf-8",
        )
        _commit_fixture(root, "tests/notes.txt", TARGET)
        data.write_bytes(b"line one\r\nline two\r\n")
        assert _test_graph(root, "select", "HEAD").stdout.splitlines() == []
        run = _test_graph(root, "run", "--files", CANARY, TARGET)
        status = _test_graph(root, "status").stdout
        assert "tests/  green 1" in status and "test_target.py" not in status, run.stdout + status
    elif case == "bat_eol_crlf":
        bat = root / "tests/run.bat"
        bat.write_bytes(b"@echo off\necho hi\n")
        target = root / TARGET
        target.write_text(
            '"""Batch guard test.\n\nGuards:\n- dev/component.py\n- tests/run.bat\n"""\n'
            'from os import environ\nfrom pathlib import Path\nfrom dev.component import result\n\n'
            'def test_result():\n'
            '    (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / "target-ran").touch()\n'
            '    assert result() == 1\n',
            encoding="utf-8",
        )
        _commit_fixture(root, "tests/run.bat", TARGET)
        bat.unlink()
        _git(root, "checkout", "--force", "HEAD", "--", "tests/run.bat")
        assert b"\r\n" in bat.read_bytes()
        assert _test_graph(root, "select", "HEAD").stdout.splitlines() == []
        run = _test_graph(root, "run", "--files", CANARY, TARGET)
        status = _test_graph(root, "status").stdout
        assert "tests/  green 1" in status and "test_target.py" not in status, run.stdout + status
    elif case == "real_edit_under_eol_lf":
        component = root / "dev/component.py"
        component.write_bytes(b"def result():\r\n    return 2\r\n")
        selected = _test_graph(root, "select", "HEAD").stdout.splitlines()
        assert TARGET in selected
        refusal = _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
        assert "commit the test inputs" in refusal.stderr
    elif case == "no_attributes_global_autocrlf_input":
        gcfg = tmp_path / "global-gitconfig"
        gcfg.write_text("[core]\n\tautocrlf = input\n", encoding="utf-8")
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(gcfg))
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        component = root / "dev/component.py"
        component.write_bytes(component.read_bytes().replace(b"\n", b"\r\n"))
        refusal = _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
        assert "differ from the commit" in refusal.stderr
        assert "commit the test inputs" not in refusal.stderr
    else:
        (root / "tests/untracked.py").write_text("value = 1\n", encoding="utf-8")
        refusal = _test_graph(root, "run", "--files", CANARY, TARGET, status=4)
        assert "commit the test inputs" in refusal.stderr


def test_command_wide_summarize_memo(graph_root, monkeypatch):
    from dev.tools._test_graph.core import cli
    from dev.tools._test_graph.languages.python import reader as py_reader

    component = graph_root / "dev/component.py"
    component.write_text(component.read_text(encoding="utf-8").replace("return 1", "return 2"), encoding="utf-8")

    seen = []
    original_summarize = py_reader.summarize

    def tracking_summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
        seen.append((path, bool(declarations), bool(isTest)))
        return original_summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)

    monkeypatch.setattr(py_reader, "summarize", tracking_summarize)

    out1 = io.StringIO()
    err1 = io.StringIO()
    assert cli.main(["select", "HEAD"], out=out1, err=err1, start=graph_root) == 0
    assert {CANARY, TARGET}.issubset(out1.getvalue().splitlines())
    assert seen.count((CANARY, False, True)) == 1
    assert seen.count((TARGET, False, True)) == 1

    out2 = io.StringIO()
    err2 = io.StringIO()
    assert cli.main(["select", "HEAD"], out=out2, err=err2, start=graph_root) == 0
    assert {CANARY, TARGET}.issubset(out2.getvalue().splitlines())
    assert seen.count((CANARY, False, True)) == 2
    assert seen.count((TARGET, False, True)) == 2


def test_facts_cache_hits_for_every_summarize_reader(tmp_path, monkeypatch):
    from dev.tools._test_graph import languages
    from dev.tools._test_graph.core import cli, select, store

    samples = [
        ("python", "tests/test_public.py"),
        ("matlab", "tests/testPublic.m"),
        ("java", "tests/PublicTest.java"),
        ("julia", "test/test_public.jl"),
        ("c", "tests/test_public.c"),
        ("cpp", "tests/test_public.cpp"),
        ("fortran", "tests/test_public.f90"),
        ("javascript", "tests/public.test.js"),
        ("r", "tests/test-public.R"),
        ("rust", "tests/test_public.rs"),
    ]
    for lang, sample_test in samples:
        repo = tmp_path / lang
        shutil.copytree(ROOT / "reference-model" / lang, repo)
        for shared_name in ("SPEC.md", "cases", "benchmarks", "case-reader"):
            dst = repo / shared_name
            if not dst.exists():
                src = ROOT / "reference-model" / shared_name
                if src.is_dir():
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)
        _git(repo, "init", "-q")
        _git(repo, "config", "user.name", "Graph Fixture")
        _git(repo, "config", "user.email", "graph@example.test")
        _git(repo, "add", "-A")
        _git(repo, "commit", "-qm", "init")
        target = repo / sample_test
        target.write_bytes(target.read_bytes() + b"\n")
        (repo / ".git/test-graph").mkdir(parents=True, exist_ok=True)

        reader = languages.reader_for(sample_test)
        assert reader is not None
        calls = []
        orig_summarize = reader.summarize

        def spy_summarize(path, raw, cfg, needles=(), *, declarations=False, isTest=False,
                          _orig=orig_summarize, _calls=calls):
            _calls.append((path, bool(declarations), bool(isTest)))
            return _orig(path, raw, cfg, needles, declarations=declarations, isTest=isTest)

        monkeypatch.setattr(reader, "summarize", spy_summarize)

        cfg = select.load_config(repo)
        tree, ids = select.read_worktree(repo, cfg)
        with languages.reuse_source_analysis(), store.persisted_facts(repo):
            cold_keys = select.result_keys(tree, ids, cfg)
        sel_cold_out, sel_cold_err = io.StringIO(), io.StringIO()
        assert cli.main(["select", "HEAD"], out=sel_cold_out, err=sel_cold_err, start=repo) == 0
        assert calls, f"expected cold summarize calls for {lang}"
        facts_path = repo / ".git/test-graph/facts.json"
        assert facts_path.is_file()

        calls.clear()
        with languages.reuse_source_analysis(), store.persisted_facts(repo, writable=False):
            warm_keys = select.result_keys(tree, ids, cfg)
        sel_warm_out, sel_warm_err = io.StringIO(), io.StringIO()
        assert cli.main(["select", "HEAD"], out=sel_warm_out, err=sel_warm_err, start=repo) == 0
        assert calls == [], f"expected zero warm summarize calls for {lang}, got {calls}"
        assert warm_keys == cold_keys
        assert sel_warm_out.getvalue() == sel_cold_out.getvalue()


@pytest.mark.parametrize("case", [
    "changed_bytes",
    "changed_settings",
    "changed_graph_code",
    "changed_interpreter",
    "changed_needles",
    "corrupt_json",
    "changed_cached_value",
    "wrong_format",
    "symlink_facts_file",
])
def test_facts_cache_invalidates_and_fails_closed(graph_root, tmp_path, monkeypatch, case):
    from dev.tools._test_graph import languages
    from dev.tools._test_graph.core import cli, select

    root = graph_root
    (root / ".git/test-graph").mkdir(parents=True, exist_ok=True)
    facts_path = root / ".git/test-graph/facts.json"

    def run_cmd(*args):
        out, err = io.StringIO(), io.StringIO()
        rc = cli.main(list(args), out=out, err=err, start=root)
        return rc, out.getvalue(), err.getvalue()

    def nocache_selection_and_keys():
        cfg = select.load_config(root)
        oldListings = select._list_revision(root, "HEAD")
        newListings = select.list_worktree(root, cfg, io.StringIO())
        oldTree, newTree = select.build_trees(root, oldListings, newListings, True, cfg)
        tree, ids = select.read_worktree(root, cfg)
        with languages.reuse_source_analysis():
            sel = select.select_tests(oldTree, newTree, cfg, True)
            keys = select.result_keys(tree, ids, cfg)
        return sel, keys

    if case == "changed_needles":
        from dev.tools._test_graph.core import store

        pyproject = root / "pyproject.toml"
        pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
            "text_guards = false", "text_guards = true", 1), encoding="utf-8")
        (root / "docs/other.txt").write_text("v1\n", encoding="utf-8")
        (root / "tests/test_needle.py").write_text(
            'def test_reads():\n    assert "docs/future_needle.txt" != ""\n', encoding="utf-8")
        _commit_fixture(root, "pyproject.toml", "docs/other.txt", "tests/test_needle.py")
        # Warm cache via result_keys while docs/future_needle.txt does not yet exist in tree (needles omits it).
        cfg = select.load_config(root)
        tree1, ids1 = select.read_worktree(root, cfg)
        with languages.reuse_source_analysis(), store.persisted_facts(root):
            select.result_keys(tree1, ids1, cfg)
        assert facts_path.is_file()
        # Add docs/future_needle.txt without changing test_needle.py bytes: only needles changes.
        (root / "docs/future_needle.txt").write_text("data\n", encoding="utf-8")
        _commit_fixture(root, "docs/future_needle.txt")
        (root / "docs/future_needle.txt").write_text("changed\n", encoding="utf-8")
        rc, sel_out, err_sel = run_cmd("select", "HEAD")
        assert rc == 0, err_sel
        expected_sel, expected_keys = nocache_selection_and_keys()
        assert sel_out.splitlines() == expected_sel["selected"]
        assert "tests/test_needle.py" in sel_out.splitlines()
        cfg = select.load_config(root)
        tree2, ids2 = select.read_worktree(root, cfg)
        with languages.reuse_source_analysis(), store.persisted_facts(root, writable=False):
            actual_keys = select.result_keys(tree2, ids2, cfg)
        assert actual_keys == expected_keys
        assert "data:docs/future_needle.txt" in actual_keys["tests/test_needle.py"]
        return

    # Warm cache on committed tree first.
    (root / "dev/component.py").write_text("def result():\n    return 2\n", encoding="utf-8")
    assert run_cmd("coverage", "--current")[0] == 0
    assert not facts_path.exists()
    assert run_cmd("select", "HEAD")[0] == 0
    assert facts_path.is_file()

    if case == "changed_bytes":
        (root / "dev/component.py").write_text("def result():\r\n    return 3\r\n", encoding="utf-8")
    elif case == "changed_settings":
        pyproject = root / "pyproject.toml"
        pyproject.write_text(pyproject.read_text(encoding="utf-8").replace(
            'roots = [', 'pythonpath = ["dev"]\nroots = [', 1), encoding="utf-8")
    elif case == "changed_graph_code":
        monkeypatch.setattr(languages, "graph_code_digest", lambda: "b" * 64)
    elif case == "changed_interpreter":
        monkeypatch.setattr(languages, "interpreter_version", lambda: "3.99.0.final.0")
    elif case == "corrupt_json":
        facts_path.write_text("{not valid json", encoding="utf-8")
    elif case == "changed_cached_value":
        data = json.loads(facts_path.read_text(encoding="utf-8"))
        assert data["entries"]
        for row in data["entries"].values():
            row["v"] = 0
        facts_path.write_text(json.dumps(data), encoding="utf-8")
    elif case == "wrong_format":
        facts_path.write_text(json.dumps({"format": 999, "code": languages.graph_code_digest(), "entries": {}}),
                              encoding="utf-8")
    elif case == "symlink_facts_file":
        outside = tmp_path / "outside-facts.json"
        outside.write_text("sentinel", encoding="utf-8")
        facts_path.unlink()
        facts_path.symlink_to(outside)

    before_coverage = facts_path.read_bytes()
    rc_cov, cov_out, err_cov = run_cmd("coverage", "--current")
    assert facts_path.read_bytes() == before_coverage
    rc_sel, sel_out, err_sel = run_cmd("select", "HEAD")
    assert rc_sel == 0 and rc_cov == 0, err_sel + err_cov
    expected_sel, expected_keys = nocache_selection_and_keys()
    assert sel_out.splitlines() == expected_sel["selected"]

    cfg = select.load_config(root)
    tree, ids = select.read_worktree(root, cfg)
    from dev.tools._test_graph.core import store
    with languages.reuse_source_analysis(), store.persisted_facts(root, writable=False):
        actual_keys = select.result_keys(tree, ids, cfg)
    assert actual_keys == expected_keys

    if case == "changed_graph_code":
        assert json.loads(facts_path.read_text(encoding="utf-8"))["code"] == "b" * 64
    elif case == "symlink_facts_file":
        assert facts_path.is_symlink()
        assert (tmp_path / "outside-facts.json").read_text(encoding="utf-8") == "sentinel"
