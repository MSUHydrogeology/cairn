"""Public command-line contract for Cairn's package-free test graph.

Guards:
- dev/tools/test_graph.py
- dev/tools/test_graph_run.py
- dev/tools/test_graph_plugin.py
- dev/tools/test_graph_coverage.py
- dev/tools/test_graph_environment.py
- dev/tools/test_graph_certify.py
- dev/tools/test_graph_plugins.py
- dev/tools/test_graph_matlab.py::validate_report
- dev/tools/graph_release.py

Whole-file guard reasons:
dev/tools/test_graph.py — the fixture copies the executable selector.
dev/tools/test_graph_run.py — the fixture copies and invokes the runner.
dev/tools/test_graph_plugin.py — the fixture loads the plugin for launch and worker evidence.
dev/tools/test_graph_coverage.py — the fixture copies the coverage report implementation.
dev/tools/test_graph_environment.py — the fixture copies the environment admission code.
dev/tools/test_graph_certify.py — the fixture copies the shared verdict code.
dev/tools/test_graph_plugins.py — the fixture exercises the registered pytest entry.
dev/tools/graph_release.py — the release fixtures exercise the native receipt and candidate checks together.
"""

import ast
import base64
import hashlib
import io
import json
import os
import platform
import random
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink


@pytest.mark.parametrize("defect", ["empty", "duplicate", "missing", "incomplete"])
def test_native_report_requires_complete_case_outcomes(defect):
    from dev.tools import test_graph_matlab, test_graph_run as runner

    path = "tests/testSteady.m"
    bound = {"driver": "/fixture/driver.m", "setup": "/fixture/setup.m"}
    request = {
        **bound, "commit": "a" * 40, "collect_only": False,
        "files": [{"path": path, "absolute": f"/fixture/{path}"}],
    }
    runtime = {"matlabroot": "/runtime", "version": "26.1.0.3251617",
               "release": "R2026a", "architecture": "maca64"}
    cases = ["testSteady/first", "testSteady/second"]
    source = {
        "path": path, "origin": f"/fixture/{path}", "collected": cases,
        "outcomes": [{"name": name, "passed": True, "failed": False,
                      "incomplete": False, "duration": 0.01} for name in cases],
    }
    report = {**bound, **runtime, "protocol": 1, "commit": request["commit"],
              "collect_only": False, "files": [source]}
    valid = test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
    rows, reason = runner._fold_plugin("matlab", None, [path], 0, valid, config={})
    assert not reason and rows[path]["outcome"] == "pass"

    if defect == "empty":
        source.update(collected=[], outcomes=[])
    elif defect == "duplicate":
        source["outcomes"][1]["name"] = source["outcomes"][0]["name"]
    elif defect == "missing":
        source["outcomes"].pop()
    else:
        source["outcomes"][0].update(passed=False, incomplete=True)
        incomplete = test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)
        rows, _reason = runner._fold_plugin("matlab", None, [path], 1, incomplete, config={})
        assert rows[path]["outcome"] == "fail"
        return

    with pytest.raises(ValueError):
        test_graph_matlab.validate_report(json.dumps(report).encode(), request, {}, runtime)


ROOT = repository_root(Path(__file__))
CANARY = "tests/unit/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"
FAILURE = "tests/test_failure.py"
PARALLEL = "tests/test_parallel_cases.py"


def _git(root, *args):
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=root,
                   check=True, capture_output=True)


def _commit_fixture(root, *paths):
    _git(root, "add", "--", *paths)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Update fixture")


def _graph(root, *args, status=0):
    tool = "test_graph" if args[0] in {"init", "select", "replay", "coverage", "lookup"} else "test_graph_run"
    result = subprocess.run([sys.executable, f"dev/tools/{tool}.py", *args], cwd=root,
                            capture_output=True, text=True, timeout=120, check=False)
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
    for name in ("test_graph", "test_graph_run", "test_graph_plugin", "test_graph_certify",
                 "test_graph_coverage", "test_graph_environment", "test_graph_plugins"):
        path = f"dev/tools/{name}.py"
        shutil.copyfile(ROOT / path, tmp_path / path)
    config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    config = config.partition("\n[tool.test_graph_roster]")[0] + "\n"
    for directory in ("install", "release", "bootstrap", "examples", "docs", "templates"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / ".keep").touch()
    for name in ("AGENTS.md", "CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md",
                 "NOTICE.md", "README.md", "RULES.md", "SECURITY.md"):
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
    for name in ("test_graph", "test_graph_run", "test_graph_plugin", "test_graph_certify",
                 "test_graph_coverage", "test_graph_environment", "test_graph_plugins"):
        shutil.copyfile(ROOT / f"dev/tools/{name}.py", root / f"dev/tools/{name}.py")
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
    assert "tests/test_sample.py" in _graph(root, "select").stdout.splitlines()
    _commit_fixture(root, "src/sample/__init__.py")
    _graph(root, "run", "--files", "tests/canary/test_canary.py", "tests/test_sample.py")
    status = _graph(root, "status").stdout
    folders = {line.split()[0]: line.split()[2] for line in status.splitlines() if line.startswith("tests/")}
    assert folders == {"tests/": "1", "tests/canary/": "1"}  # green counts: the sample and the canary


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
        assert _graph(root, "init").returncode == 0
        text = (root / "pyproject.toml").read_text(encoding="utf-8")
        (root / "pyproject.toml").write_text(text.replace('pythonpath = ["src"]', 'pythonpath = ["../src"]'),
                                             encoding="utf-8")
        assert "pythonpath" in _graph(root, "select", status=2).stderr
        return
    assert "refused" in _graph(root, "init", status=2).stderr
    assert (root / "pyproject.toml").read_bytes() == before


def test_an_empty_board_says_why_with_fixed_text(tmp_path):
    from dev.tools import test_graph, test_graph_run

    config = test_graph.load_config(ROOT / "dev/tools")
    name = test_graph_run._GRAPH_NAME
    empty = test_graph_run._empty_board("0" * 64)
    secret = "SECRET-NAME"
    cases = {
        "no graph file is stored for this host": None,
        "cannot be read": "{not json",
        "newer tool code (format 99)": json.dumps(empty | {"format": 99}),
        "fails a shape rule: the top-level keys": json.dumps(empty | {secret: 1}),
        "fails a shape rule: the format number": json.dumps(empty | {"format": 4}),
        "": json.dumps(empty),
    }
    for expected, text in cases.items():
        (tmp_path / name).unlink(missing_ok=True)
        if text is not None:
            (tmp_path / name).write_text(text, encoding="utf-8")
        reason = test_graph_run._board_file_reason(tmp_path, config=config)
        assert bool(reason) == bool(expected)
        assert secret not in reason
    assert test_graph_run._board_refusal(empty, config=config) == ""
    assert test_graph_run._valid_board(empty, config=config)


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
        assert _graph(root, "init").returncode == 0
        assert '{path = "tests", kind = "tests"}' in pyproject.read_text(encoding="utf-8")
        return
    if refusal:
        assert refusal in _graph(root, "init", status=2).stderr
        assert pyproject.read_bytes() == before and not (root / "tests/canary").exists()
        return
    assert _graph(root, "init").returncode == 0
    table = pyproject.read_text(encoding="utf-8")
    assert '{path = "check", kind = "tests"}' in table and '{path = "tests"' not in table
    assert (root / "check/canary/test_canary.py").is_file() and not (root / "tests").exists()


def test_two_worker_run_requires_complete_worker_collections_and_records_outcomes(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    root = graph_root
    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    result = _graph(root, "run", "-n", "2", "--files", CANARY, PARALLEL, status=1)
    assert PARALLEL in result.stdout + result.stderr
    assert (root / "teardown-ran").is_file()
    status = _graph(root, "status").stdout
    assert "failed" in status and "skipped" in status


def test_managed_vm_graph_checks_worker_base_and_records_results(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    from dev.tools import vm

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    monkeypatch.chdir(graph_root)
    with tempfile.TemporaryDirectory(prefix="vm-graph-fixture-") as scratch:
        monkeypatch.setattr(tempfile, "tempdir", scratch)
        (graph_root / TARGET).write_text(
            'import os\nfrom pathlib import Path\n'
            'def test_base(tmp_path):\n'
            '    base = Path(os.environ["CAIRN_VM_PYTEST_BASETEMP"])\n'
            '    assert tmp_path.is_relative_to(base)\n'
            '    assert tmp_path.relative_to(base).parts[0].startswith("popen-gw")\n',
            encoding="utf-8")
        _commit_fixture(graph_root, TARGET)
        words = [sys.executable, "dev/tools/test_graph_run.py", "run", "-n", "2", "--files", CANARY, TARGET]
        payload = base64.urlsafe_b64encode(json.dumps(["graph", words]).encode("ascii")).decode("ascii")
        assert vm.main(["_run_here", payload]) == 0
        assert not list(Path(scratch).iterdir())
    status = _graph(graph_root, "status").stdout
    assert "test_target.py:" not in status


def test_managed_graph_leaves_a_replaced_pytest_child_to_the_vm_owner(graph_root, monkeypatch):
    from dev.tools import test_graph, test_graph_run as runner

    folder = (graph_root / "vm-temp").resolve()
    folder.mkdir()
    monkeypatch.setenv("CAIRN_VM_GRAPH_TEMP", str(folder))
    config = test_graph.load_config(graph_root / "dev/tools")
    replacements = []

    def launch(args, **kwargs):
        child = Path(args[args.index("--graph-results") + 1]).parent
        child.rename(folder / "original")
        child.mkdir()
        marker = child / "replacement"
        marker.touch()
        replacements.append(marker)
        return subprocess.CompletedProcess(args, 4)

    monkeypatch.setattr(runner, "launch_pytest", launch)
    assert runner.start_pytest(graph_root, [TARGET], config=config) == (4, None)
    assert len(replacements) == 1 and replacements[0].is_file()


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
    result = _graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert "pytest worker mode did not match the graph request" in result.stderr
    assert not (graph_root / "setup-ran").exists()
    assert not (graph_root / "canary-ran").exists() and not (graph_root / "target-ran").exists()


def test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence():
    from dev.tools import test_graph, test_graph_run

    config = test_graph.load_config(ROOT / "dev/tools")
    choice = "tests/test_test_graph_port.py"
    node = choice + "::test_parallel_graph_refuses_incomplete_or_foreign_worker_evidence"
    plugin = str(ROOT / "dev/tools/test_graph_plugin.py")
    data = {
        "plugin": plugin, "packageFile": None, "distribution": "load",
        "workerFiles": [None, None], "workersMissing": 0,
        "workerCollections": {"gw0": [node], "gw1": [node]},
        "workerPlugins": {"gw0": plugin, "gw1": plugin},
        "codeFiles": {}, "workerCodeFiles": [{}, {}],
        "options": dict.fromkeys(test_graph_run._RESULT_OPTIONS) | {"markexpr": ""},
        "collected": [node], "collectErrors": [], "collectSkips": [],
        "outcomes": {node: "passed"}, "seconds": {},
    }

    def fold(results, workers=2):
        return test_graph_run.fold_results(ROOT, [choice], 0, results, workers, "", config=config)

    folded, reason = fold(data)
    assert not reason and folded[choice]["outcome"] == "pass"
    for change in (
        {"workerPlugins": {"gw0": plugin}},
        {"workerPlugins": {"gw0": plugin, "gw1": str(ROOT / "test_graph_plugin.py")}},
        {"workerCollections": {"gw0": [node], "gw1": [node + "[extra]"]}},
        {"distribution": "each"},
    ):
        assert fold(data | change)[0] is None
    assert fold(data, workers=None)[0] is None

    env = test_graph_run.test_graph_environment
    observation = env.observe(config["watched_distributions"])
    measured = observation["measurement"]
    worker = {"plugin": plugin, "environment": observation}
    observed = data | {"environment": observation, "workerEnvironment": [worker, worker]}

    def fold_observed(results):
        return test_graph_run.fold_results(
            ROOT, [choice], 0, results, 2, "", config=config, measured=measured)

    assert fold_observed(observed)[0][choice]["outcome"] == "pass"
    assert fold_observed(data)[0] is None
    assert fold_observed(observed | {"workerEnvironment": [worker, worker | {"environment": {}}]})[0] is None


def test_a_replaced_xdist_worker_keeps_the_files_that_fully_passed():
    """Stub that follows the plugin's own fields: gw0 crashed after collecting (a collection, no plugin output,
    ``workersMissing`` 1) and gw2 replaced it. Before the fix ``fold_results`` refused the whole run (so every
    result not already saved by ``live_saver`` was lost), through ``_admit_evidence`` with Cairn's config (no
    package root) and ``measured`` set. What real xdist reports for a crashed worker is not known."""
    from dev.tools import test_graph, test_graph_run

    config = test_graph.load_config(ROOT / "dev/tools")
    kept, crashed = "tests/test_kept.py", "tests/test_crashed.py"
    nodes = [kept + "::test_a", kept + "::test_b", crashed + "::test_c", crashed + "::test_d"]
    plugin = str(ROOT / "dev/tools/test_graph_plugin.py")
    env = test_graph_run.test_graph_environment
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
        "options": dict.fromkeys(test_graph_run._RESULT_OPTIONS) | {"markexpr": ""},
        "collected": nodes, "collectErrors": [], "collectSkips": [],
        "outcomes": {nodes[0]: "passed", nodes[1]: "passed", nodes[2]: "passed"}, "seconds": {},
    }

    def fold(results, workers=2, notes=None):
        return test_graph_run.fold_results(ROOT, [kept, crashed], 1, results, workers, "", config=config,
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


def _format_9_board(root, tests, config):
    """Write a format 9 board of the kind an earlier runner left: one snapshot, one pass per test file."""
    from dev.tools import test_graph, test_graph_run

    tree, ids = test_graph.read_worktree(root, config)
    pytest_hash = test_graph_run.pytest_hash(root, config=config)
    store = test_graph_run.find_store(root, create=True)
    for path, identity in ids.items():
        blob = test_graph._source_blob_id(path, identity, config)
        if blob is not None:
            assert _blob_of(tree[path]) == blob
            (store / "blobs" / blob).write_bytes(tree[path])
    snapshot = hashlib.sha256(json.dumps(sorted(ids.items())).encode()).hexdigest()
    board = test_graph_run._empty_board(pytest_hash)
    del board["generation"]  # a format 9 board has no token
    board.update(format=9, seq=1, snapshots={snapshot: {"used": 1, "paths": ids}},
                 files={path: {"pass": [{"snapshot": snapshot, "seq": 1, "skipped": 0,
                                         "seconds": 0.1, "worktree": "earlier"}]} for path in tests})
    (store / test_graph_run._GRAPH_NAME).write_text(json.dumps(board), encoding="utf-8")
    return store, pytest_hash


def test_a_format_9_board_reads_as_format_11_with_its_greens_kept_or_stale(graph_root):
    """The Maintainer, 2026-12-01: "Go ahead and pre-populate that store from the last green runs"."""
    from dev.tools import test_graph, test_graph_run

    root = graph_root
    config = test_graph.load_config(root)
    store, pytest_hash = _format_9_board(root, (TARGET, NEIGHBOR), config)
    before = (store / test_graph_run._GRAPH_NAME).read_bytes()
    board = test_graph_run.read_board(store, pytest_hash, config=config)
    record = board["files"][TARGET]["pass"][0]
    assert record["key"]["test:" + TARGET]
    assert (store / test_graph_run._GRAPH_NAME).read_bytes() == before  # a read changes nothing on disk

    def states():
        tree, ids = test_graph.read_worktree(root, config)
        report = test_graph_run.board_report(board, tree, ids, config=config)
        return {path: report["files"][path]["state"] for path in (TARGET, NEIGHBOR, FAILURE)}

    assert states() == {TARGET: "green", NEIGHBOR: "green", FAILURE: "stale"}
    (root / FAILURE).write_text(_test_body("failure-ran", 3), encoding="utf-8")  # a file no record depends on
    (root / "README.md").write_text("unrelated\n", encoding="utf-8")
    assert states() == {TARGET: "green", NEIGHBOR: "green", FAILURE: "stale"}
    (root / "dev/component.py").write_text("def result():\n    return 2\n", encoding="utf-8")  # a guarded file
    assert states() == {TARGET: "stale", NEIGHBOR: "stale", FAILURE: "stale"}
    # `status` shows the same on the command line.
    status = _graph(root, "status").stdout
    assert "test_target.py: stale" in status

    # A record whose snapshot is gone is dropped on conversion and reads as no record.
    store, pytest_hash = _format_9_board(root, (TARGET,), config)
    for blob in (store / "blobs").iterdir():
        blob.unlink()
    board = test_graph_run.read_board(store, pytest_hash, config=config)
    assert TARGET not in board["files"]


def test_a_format_10_board_keeps_its_records_and_gains_one_token(graph_root):
    from dev.tools import test_graph, test_graph_run

    root = graph_root
    config = test_graph.load_config(root)
    store, pytest_hash = _format_9_board(root, (TARGET, NEIGHBOR), config)
    board = test_graph_run.read_board(store, pytest_hash, config=config)
    assert board["generation"]
    tenPath = store / test_graph_run._GRAPH_NAME
    ten = {key: value for key, value in board.items() if key != "generation"} | {"format": 10}
    tenPath.write_text(json.dumps(ten), encoding="utf-8")
    converted = test_graph_run.read_board(store, pytest_hash, config=config)
    assert converted["files"] == ten["files"] and converted["seq"] == ten["seq"]
    again = test_graph_run.read_board(store, pytest_hash, config=config)
    assert again["generation"] == converted["generation"]  # every read of the unwritten board agrees
    assert test_graph_run.write_board(store, pytest_hash, lambda fresh: None, config=config)
    written = json.loads(tenPath.read_text(encoding="utf-8"))
    assert written["generation"] == converted["generation"]
    assert written["files"] == ten["files"]
    assert test_graph_run._empty_board(pytest_hash)["generation"] != test_graph_run._empty_board(pytest_hash)["generation"]


def test_save_run_refuses_a_replaced_graph_whose_sequence_has_climbed(graph_root):
    from dev.tools import test_graph, test_graph_run as runner

    root = graph_root
    _graph(root, "run", "--files", CANARY, TARGET)
    config = test_graph.load_config(root)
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
        commit=test_graph._verify_revision(root, "HEAD", local=True))
    assert not saved and "replaced" in err.getvalue()
    assert path.read_bytes() == before  # nothing was written


def test_a_resume_recipe_without_the_token_or_with_another_is_not_used():
    from dev.tools import test_graph_run as runner

    assert "generation" in runner._PENDING_KEYS
    config = {}
    recipe = {key: None for key in runner._PENDING_KEYS}  # no real recipe needed: the token rule comes first
    assert not runner._valid_pending({k: v for k, v in recipe.items() if k != "generation"}, 5, config=config,
                                     generation="a" * 32)
    assert not runner._valid_pending(recipe | {"generation": "b" * 32}, 5, config=config, generation="a" * 32)


def test_a_green_survives_more_runs_than_the_old_snapshot_cap(graph_root):
    from dev.tools import test_graph, test_graph_run

    root = graph_root
    _graph(root, "run", "--files", CANARY, TARGET)
    config = test_graph.load_config(root)
    store = test_graph_run.find_store(root)
    pytest_hash = test_graph_run.pytest_hash(root, config=config)
    runs = 40
    for index in range(runs):
        (root / "README.md").write_text(f"edit {index}\n", encoding="utf-8")
        (root / "dev/other.py").write_text(f"VALUE = {index}\n", encoding="utf-8")
        tree, ids = test_graph.read_worktree(root, config)
        keys = test_graph.result_keys(tree, ids, config)
        assert test_graph_run.write_board(
            store, pytest_hash, lambda board: test_graph_run.merge_run(
                board, keys, "", {NEIGHBOR: _pass_result()}, "later run"), config=config)
    board = test_graph_run.read_board(store, pytest_hash, config=config)
    tree, ids = test_graph.read_worktree(root, config)
    report = test_graph_run.board_report(board, tree, ids, config=config)
    assert report["files"][TARGET]["state"] == "green"
    assert report["files"][NEIGHBOR]["state"] == "green"
    assert board["seq"] >= runs
    (root / "dev/component.py").write_text("def result():\n    return 3\n", encoding="utf-8")  # a guarded file
    tree, ids = test_graph.read_worktree(root, config)
    report = test_graph_run.board_report(board, tree, ids, config=config)
    assert report["files"][TARGET]["state"] == "stale"


def test_documented_release_verdict_keeps_only_complete_named_receipts(graph_root, monkeypatch):
    from dev.tools import graph_release, test_graph_run
    from dev.release import security_check

    root = graph_root
    # The independent roster and byte verifier are exercised separately.
    # Keep their boundary small here while running the real CLI, collector, and receipt store.
    other_node = NEIGHBOR + '::test_other_platform'
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}[sys.platform]
    opposite = 'posix' if os.name == 'nt' else 'nt'
    native_reason = f'requires native {opposite} test host'
    source = (ROOT / "dev/tools/graph_release.py").read_text(encoding="utf-8")
    support = root / "dev/tools/graph_release.py"
    support.write_text(source + f'''
def open_candidate(root):
    head, tree = _identity(root)
    return Candidate(root, head, tree, {host!r}, platform.python_version(),
                     frozenset(('tests/test_target.py', 'tests/test_failure.py',
                                'tests/test_neighbor.py', 'tests/test_indirect.py')),
                     frozenset(), frozenset(({other_node!r},)), frozenset(), frozenset(), 3,
                     lambda root, head: None)
''', encoding="utf-8")
    (root / "tests/conftest.py").write_text(
        'import pytest\n'
        'def _native_only_nodes():\n'
        f'    return dict(nt=(), posix=()) | {{{opposite!r}: ({other_node!r},)}}\n'
        'def pytest_collection_modifyitems(items):\n'
        '    for item in items:\n'
        f'        if item.nodeid == {other_node!r}:\n'
        f'            item.add_marker(pytest.mark.skip(reason={native_reason!r}))\n',
        encoding="utf-8")
    (root / TARGET).write_text(
        'import os\n'
        'def test_pass():\n'
        '    assert "PYTEST_DISABLE_PLUGIN_AUTOLOAD" not in os.environ\n',
        encoding="utf-8")
    (root / CANARY).write_text('import pytest\n@pytest.mark.graph_fixture_probe\n'
                               'def test_probe():\n    assert True\n', encoding="utf-8")
    config = root / 'pyproject.toml'
    config.write_text(config.read_text(encoding='utf-8').replace(
        'programs = []', 'programs = [{name = "cairn-fixture-probe", marker = "graph_fixture_probe"}]'),
        encoding='utf-8')
    doc_input = root / "docs/release-input.md"
    doc_input.write_text("ready", encoding="utf-8")
    component = root / "dev/component.py"
    body = ('def result(value=1):\n'
            '    """Promises:\n'
            '    - Return a positive number.\n'
            '    - Refuse negative numbers.\n'
            '    """\n'
            '    if value < 0:\n'
            '        raise ValueError("negative values are refused")\n'
            '    return value\n')
    component.write_text(body, encoding="utf-8")
    (root / "dev/reader.py").write_text(
        'from dev.component import result\ndef read_result():\n    return result()\n', encoding="utf-8")
    (root / NEIGHBOR).write_text(
        '"""Guards:\n- docs/release-input.md\n- dev.component.result\n"""\n'
        'from pathlib import Path\nimport pytest\n'
        'from dev.component import result\n'
        'def test_direct():\n    assert result() > 0\n'
        '    assert Path("docs/release-input.md").read_text() == "ready"\n'
        'def test_refuses_negative_input():\n'
        '    with pytest.raises(ValueError, match="negative values are refused"):\n'
        '        result(-1)\n'
        '@pytest.mark.skipif(True, reason="fixture platform")\n'
        'def test_other_platform():\n    raise AssertionError\n',
        encoding="utf-8")
    indirect = "tests/test_indirect.py"
    (root / indirect).write_text(
        '"""Guards:\n- docs/release-input.md\n- dev.reader.read_result\n"""\n'
        'from pathlib import Path\nfrom dev.reader import read_result\n'
        'def test_indirect():\n    note = next(Path("docs").glob("*-input.md"))\n'
        '    assert note.read_text() == "ready" and read_result() > 0\n', encoding="utf-8")
    _git(root, "add", "dev", "tests", "docs", "pyproject.toml")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Set up release fixture")

    command = ["python", "-B", "dev/tools/test_graph_run.py", "certify", "--release"]

    def cli(args, expected):
        # Use the real Git proof reader with the fixture's tiny candidate.
        result = subprocess.run([sys.executable, *args], cwd=root, capture_output=True,
                                text=True, timeout=45, check=False,
                                env={**os.environ, 'PYTHONPATH': str(ROOT)})
        assert result.returncode == expected, result.stdout + result.stderr
        return result.stdout

    assert "4 gaps" in cli(command[1:], 1)
    initial = ["-B", "dev/tools/test_graph_run.py", "run", "--certification", "--full"]
    monkeypatch.delenv("CAIRN_FULL_SUITE", raising=False)
    cli(initial, 4)
    with monkeypatch.context() as approved:
        approved.setenv("CAIRN_FULL_SUITE", "1")
        attempts = [subprocess.Popen([sys.executable, *initial], cwd=root, text=True,
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     env={**os.environ, 'PYTHONPATH': str(ROOT)}) for _ in range(2)]
        replies = [attempt.communicate(timeout=45) for attempt in attempts]
        assert sorted(attempt.returncode for attempt in attempts) == [1, 4], replies
        assert sum('ran 4 test file(s)' in stdout for stdout, _stderr in replies) == 1, replies
        cli(initial, 4)
    fill = ["-B", "dev/tools/test_graph_run.py", "run", "--certification", "--files"]
    outcome = cli(command[1:], 1)
    assert "3 retained" in outcome and FAILURE in outcome and TARGET not in outcome
    assert native_reason in outcome and "fixture platform" not in outcome

    store = next((root / '.git').glob('test-graph/graph-*.json'))
    original = store.read_text(encoding="utf-8")
    board = json.loads(original)
    receipt = board['certification'][TARGET]
    assert receipt['origin']['pytest'] and receipt['runtime']['callable'] == TARGET
    receipt['runtime'].pop('collectors')
    store.write_text(json.dumps(board), encoding="utf-8")
    assert f'{TARGET} — the receipt has no verified runtime origins' in cli(command[1:], 1)

    def current_candidate(path):
        head, tree = graph_release._identity(path)
        return graph_release.Candidate(path, head, tree, host, platform.python_version(),
                                       frozenset((TARGET, FAILURE, NEIGHBOR, indirect)),
                                       frozenset(), frozenset((other_node,)), frozenset(),
                                       frozenset(), 3, lambda root, head: None)

    # A failure newer than the file's pass, at the same key, blocks the receipt.
    board = json.loads(original)
    entry = board['files'][TARGET]
    recent = entry['pass'][0]
    entry['fail'] = [dict(recent, seq=board['seq'] + 1)]
    board['seq'] += 1
    store.write_text(json.dumps(board), encoding="utf-8")
    assert f"{TARGET} — a newer matching run failed" in cli(command[1:], 1)
    store.write_text(original, encoding="utf-8")

    def commit_change(path, message):
        _git(root, "add", "--", path)
        _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
             "commit", "-qm", message)

    # Advance the current graph through more than the eight retained snapshots.
    # The release receipt must keep its original acquisition and provenance.
    initial_receipt = json.loads(original)["certification"][TARGET]
    unrelated = "CHANGELOG.md"
    for index in range(9):
        (root / unrelated).write_text(f"update {index}\n", encoding="utf-8")
        commit_change(unrelated, f"Unrelated clean update {index}")
        assert "ran 0 test file(s)" in cli([*fill, TARGET], 0)
        board_now = json.loads(store.read_text(encoding="utf-8"))
        carried = board_now['certification'][TARGET]
        assert carried['origin'] == initial_receipt['origin'] and carried['seq'] == initial_receipt['seq']

    # Model a matching later failure after the pass, at the same key.
    # Another successful merge must retain the gap.
    key = board_now['files'][TARGET]['pass'][0]['key']
    attempt = {'key': key, 'commit': '', 'seq': board_now['seq'] + 2, 'skipped': 0,
               'seconds': 0.0, 'worktree': 'fixture'}
    board_now['files'][TARGET] = {'pass': [dict(attempt, seq=attempt['seq'] - 1)], 'fail': [attempt]}
    board_now['seq'] = attempt['seq']
    store.write_text(json.dumps(board_now), encoding='utf-8')
    assert f"{TARGET} — a newer matching run failed" in cli(command[1:], 1)
    assert "ran 0 test file(s)" in cli([*fill, NEIGHBOR], 0)
    assert f"  {TARGET} — " in cli(command[1:], 1)

    # An older successful native launch must not replace a failure published
    # with comparable test inputs while that launch was running.
    graph_config = test_graph_run.test_graph.load_config(root / 'dev/tools')
    pytest_hash = test_graph_run.pytest_hash(root, config=graph_config)
    original_start = test_graph_run.start_pytest

    def publish_newer_failure(*args, **kwargs):
        report = original_start(*args, **kwargs)
        if kwargs.get('collect_only'):
            return report
        tree, ids = test_graph_run.test_graph.read_worktree(root, graph_config)
        keys = test_graph_run.test_graph.result_keys(tree, ids, graph_config)

        def write_failure(fresh):
            test_graph_run.merge_run(fresh, keys, '', {TARGET: {'outcome': 'fail', 'skipped': 0, 'seconds': 0}},
                                     'concurrent failure')

        assert test_graph_run.write_board(store.parent, pytest_hash, write_failure, config=graph_config)
        return report

    with monkeypatch.context() as concurrent:
        concurrent.setattr(test_graph_run, '_release_support', lambda: graph_release)
        concurrent.setattr(graph_release, 'open_candidate', current_candidate)
        concurrent.setattr(test_graph_run, 'start_pytest', publish_newer_failure)
        out, err = io.StringIO(), io.StringIO()
        assert test_graph_run.main([*fill[2:], TARGET], out=out, err=err, start=root / 'dev/tools') == 1
        assert f'kept newer applicable failure: {TARGET}' in err.getvalue()
    assert f"  {TARGET} — " in cli(command[1:], 1)
    assert "ran 1 test file(s)" in cli([*fill, TARGET], 0)
    before_read_only = store.read_bytes()
    final_cert = cli(command[1:], 1)
    assert f"  {TARGET} — " not in final_cert
    assert store.read_bytes() == before_read_only
    retried = json.loads(store.read_text(encoding="utf-8"))["certification"][TARGET]
    assert retried["seq"] > initial_receipt["seq"]
    assert retried["origin"] != initial_receipt["origin"]

    # Ordinary green state does not admit a release row without its receipt.
    no_receipt = json.loads(store.read_text(encoding="utf-8"))
    no_receipt["certification"].pop(TARGET)
    store.write_text(json.dumps(no_receipt), encoding="utf-8")
    assert f"{TARGET} — no certification receipt" in cli(command[1:], 1)
    store.write_text(json.dumps(json.loads(before_read_only)), encoding="utf-8")

    programs = root.parent / 'fixture-programs'
    programs.mkdir()
    probe = programs / ('cairn-fixture-probe.exe' if os.name == 'nt' else 'cairn-fixture-probe')
    probe.write_bytes(b'program fingerprint fixture')
    monkeypatch.setenv('PATH', str(programs), prepend=os.pathsep)
    outcome = cli(command[1:], 1)
    assert '3 retained' in outcome and 'needs the graph canary' in outcome, outcome
    # Linux and Windows use the applicable named file when their roster
    # excludes the generic canary in this fixture.
    expected_runs = 0 if host == 'mac' else 1
    assert f'ran {expected_runs} test file(s)' in cli([*fill, TARGET], 0)
    after_canary = cli(command[1:], 1)
    assert 'needs the graph canary' not in after_canary
    assert '3 retained' in after_canary and f'  {TARGET} — ' not in after_canary, after_canary
    assert json.loads(store.read_text(encoding='utf-8'))['certification'][TARGET] == retried

    changed = body.replace(
        'raise ValueError("negative values are refused")', 'return value')
    component.write_text(changed, encoding='utf-8')
    commit_change('dev/component.py', 'Change a guarded function body')
    outcome = cli(command[1:], 1)
    assert f'reused {indirect}' in outcome and f'  {indirect} — ' not in outcome
    assert f'  {NEIGHBOR} — ' in outcome  # the test that names the edited function runs again

    # This direct named check catches the body regression.
    direct = subprocess.run(
        [sys.executable, '-B', '-m', 'pytest', '-q', '-p', 'no:cacheprovider',
         f'{NEIGHBOR}::test_refuses_negative_input'], cwd=root, capture_output=True,
        text=True, timeout=45, check=False,
        env={**os.environ, 'PYTHONPATH': str(ROOT)})
    assert direct.returncode == 1, direct.stdout + direct.stderr
    assert 'FAILED tests/test_neighbor.py::test_refuses_negative_input' in direct.stdout + direct.stderr
    component.write_text(body.replace('positive number', 'positive integer'), encoding='utf-8')
    commit_change('dev/component.py', 'Change a guarded function promise')
    outcome = cli(command[1:], 1)
    assert f'  {NEIGHBOR} — ' in outcome and f'  {indirect} — ' in outcome

    doc_input.unlink()
    commit_change('docs/release-input.md', 'Remove input used by two fixture files')
    outcome = cli(command[1:], 1)
    assert "1 retained" in outcome and f"reused {TARGET}" in outcome
    assert all(f"  {path} — " in outcome for path in (NEIGHBOR, indirect, FAILURE))
    assert 'a guarded input changed since this receipt' in outcome

    with (root / TARGET).open('a', encoding='utf-8') as stream:
        stream.write(
            '\nimport pytest\n'
            f'@pytest.mark.skip(reason={native_reason!r})\n'
            '@pytest.mark.skipif("True", reason="unregistered controlling skip")\n'
            'def test_unregistered_skip():\n    raise AssertionError\n')
    commit_change(TARGET, 'An unlisted case uses the native reason')
    cli([*fill, TARGET], 1)
    assert f'{TARGET} — no certification receipt' in cli(command[1:], 1)


def test_release_skip_requires_same_case_active_condition_and_phase(tmp_path, monkeypatch):
    from dataclasses import replace

    from dev.tools import graph_release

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
    candidate = graph_release.Candidate(tmp_path, '', '', 'fixture', '', frozenset({TARGET}),
                                        frozenset(), frozenset(), frozenset(), frozenset(), 4, None)
    node, reason = TARGET + '::test_active', 'native fixture'
    marker = {'kind': 'mark'}
    assert candidate.accepts_skip(node, reason, 'setup', marker)
    assert not candidate.accepts_skip(node, reason, 'setup', None)
    assert not candidate.accepts_skip(node, reason, 'call', marker)
    assert not candidate.accepts_skip(node, 'wrong reason', 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_inactive', reason, 'setup', marker)
    assert not candidate.accepts_skip(TARGET + '::test_dynamic', reason, 'call',
                                      {'kind': 'call', 'path': TARGET, 'line': 11})

    other = replace(candidate, other_native=frozenset({node}))
    assert other.accepts_skip(node, 'requires native nt test host', 'setup', marker)
    assert not other.accepts_skip(node, reason, 'setup', marker)
    here = replace(candidate, local_native=frozenset({node}))
    assert not here.accepts_skip(node, 'requires native nt test host', 'setup', marker)

    protected = replace(candidate, protected=frozenset({TARGET}))
    assert not protected.accepts_skip(node, reason, 'setup', marker)
    monkeypatch.setattr(graph_release, '_REVIEWED_ROUTINE_SKIPS',
                        frozenset({('fixture', node, reason, (f'os.name == {os.name!r}',))}))
    assert protected.accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, host='other').accepts_skip(node, reason, 'setup', marker)
    assert not replace(protected, mac_required=frozenset({TARGET})).accepts_skip(node, reason, 'setup', marker)
    path.write_text(path.read_text(encoding="utf-8").replace(f'os.name == {os.name!r}', 'True'), encoding="utf-8")
    assert not protected.accepts_skip(node, reason, 'setup', marker)


@pytest.mark.skipif(sys.version_info[:2] != (3, 13), reason="release checks use Python 3.13")
def test_release_spot_check_runs_only_the_rounded_seeded_sample(graph_root, monkeypatch):
    root = graph_root
    roster = [f"tests/test_sample_{i:02}.py" for i in range(11)]
    order_log = root.parent / "sample-order.txt"
    for name in roster:
        (root / name).write_text(
            "from pathlib import Path\n"
            f"def note(case):\n    with Path({str(order_log)!r}).open('a') as log:\n"
            f"        log.write({name!r} + '::' + case + '\\n')\n"
            "def test_first():\n    note('test_first')\n"
            "def test_second():\n    note('test_second')\n",
            encoding="utf-8")
    shutil.copyfile(ROOT / "tests/conftest.py", root / "tests/conftest.py")
    support = (ROOT / "dev/tools/graph_release.py").read_text(encoding="utf-8")
    (root / "dev/tools/graph_release.py").write_text(support + f"""
def open_candidate(root):
    head, tree = _identity(root)
    host = dict(darwin='mac', linux='linux', win32='windows')[sys.platform]
    return Candidate(root, head, tree, host, platform.python_version(), frozenset({roster!r}),
                     frozenset(), frozenset(), frozenset(), frozenset(), 40, lambda root, head: None)
""", encoding="utf-8")
    _git(root, "add", "dev", "tests")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Set up the spot-check roster")
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    with monkeypatch.context() as initial:
        initial.setenv("CAIRN_FULL_SUITE", "1")
        _graph(root, "run", "--certification", "--full")
    store = next((root / ".git").glob("test-graph/graph-*.json"))
    before = store.read_bytes()
    order_log.write_text("", encoding="utf-8")

    seed = 6
    selected = sorted(random.Random(seed).sample(roster, 2))
    expected_order = [f"{path}::{case}" for path in selected for case in ("test_first", "test_second")]
    random.Random(seed).shuffle(expected_order)
    args = ("run", "--release-spot-check", "--seed", str(seed))
    run = _graph(root, *args)
    assert "seed 6" in run.stdout and "PASS (2 files)" in run.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order
    assert store.read_bytes() == before

    board = json.loads(before)
    board["certification"].pop(roster[0])
    store.write_text(json.dumps(board), encoding="utf-8")
    refusal = _graph(root, *args, status=1)
    assert "certification gaps" in refusal.stderr and "PASS" not in refusal.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order


def test_release_preflight_refuses_untracked_code_before_imports(graph_root):
    tool = "dev/tools/graph_release.py"
    shutil.copyfile(ROOT / tool, graph_root / tool)
    _git(graph_root, "add", tool)
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Install production release entry point")
    extra = graph_root / "dev/release/__init__.py"
    extra.parent.mkdir()
    extra.write_text('raise RuntimeError("untracked initialization ran")\n', encoding="utf-8")
    result = subprocess.run([sys.executable, "-B", "dev/tools/test_graph_run.py", "certify", "--release"],
                            cwd=graph_root, capture_output=True, text=True, timeout=15, check=False)
    assert result.returncode == 2
    assert 'missing or extra paths before release imports' in result.stderr
    assert 'untracked initialization ran' not in result.stdout + result.stderr


def test_named_runs_reuse_passes_and_leave_uncertified_gaps(graph_root):
    root = graph_root
    _graph(root, "run", "--files", CANARY, TARGET)
    assert (root / "canary-ran").is_file()
    assert (root / "target-ran").is_file()
    (root / "target-ran").unlink()
    _graph(root, "run", "--files", TARGET)
    assert not (root / "target-ran").exists()

    _graph(root, "run", "--files", FAILURE, status=1)
    assert (root / "failure-ran").is_file()
    assert not (root / "neighbor-ran").exists()
    assert not (root / "target-ran").exists()
    cert = _graph(root, "certify", status=1).stdout
    assert any(FAILURE in line and "failed" in line for line in cert.splitlines())
    assert any(NEIGHBOR in line and "no record" in line for line in cert.splitlines())
    assert TARGET not in cert
    status = _graph(root, "status").stdout.splitlines()
    assert any(Path(FAILURE).name in line and "failed" in line for line in status)
    assert any(Path(NEIGHBOR).name in line and "stale" in line for line in status)

    component = root / "dev/component.py"
    component.write_text("def result():\n    return 2\n", encoding="utf-8")
    assert TARGET in _graph(root, "select").stdout.splitlines()
    component.write_text(
        'def result():\n    """Promises:\n    - Return the next fixture value.\n    """\n    return 2\n',
        encoding="utf-8",
    )
    (root / TARGET).write_text(_test_body("target-ran", 2), encoding="utf-8")
    _git(root, "add", "dev/component.py", TARGET)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Change guarded input")
    (root / "commits").write_text("HEAD\n", encoding="utf-8")
    assert f"selected {TARGET}" in _graph(root, "replay", "--commits", "commits").stdout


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
    listing = dict(line.split("\t") for line in _graph(graph_root, "lookup", "dev/component.py")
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
    report = _graph(graph_root, "coverage", "--current", status=2)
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
    assert "guard-coverage\tdev/tools/test_graph.py:load_config\tbroader-folder-guard" in report.stdout
    assert not (graph_root / ".git/test-graph").exists()
    assert not (graph_root / "target-ran").exists()


def test_coverage_compares_two_commits_across_a_committed_rename(graph_root):
    _git(graph_root, "mv", NEIGHBOR, "tests/test_renamed_neighbor.py")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Rename a test")
    result = _graph(graph_root, "coverage", "HEAD~1", "HEAD")
    assert "tests/test_renamed_neighbor.py" in result.stdout
    assert "internal error" not in result.stderr


def test_lost_public_promise_and_changed_test_helper_select_their_readers(graph_root):
    from dev.tools import test_graph

    config = test_graph.load_config(graph_root)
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
    assert set(test_graph.select_tests(before, lost, config)["selected"]) == {TARGET}
    edited = {**before, helper: b'def expected():\n    return 2\n'}
    assert set(test_graph.select_tests(before, edited, config)["selected"]) == {NEIGHBOR}

    guarded = {**before, TARGET: b'"""Guards:\n- dev/fixture_owner.py\n"""\n'
               b'def test_owner():\n    pass\n',
               NEIGHBOR: b'"""Guards:\n- dev/fixture_api.py\n"""\n'
               b'def test_caller_path():\n    pass\n'}
    unreadable = {**guarded, "dev/fixture_owner.py": b'\0unreadable'}
    assert set(test_graph.select_tests(unreadable, guarded, config)["selected"]) == {TARGET, NEIGHBOR}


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
    _graph(root, "run", "--files", CANARY, TARGET)
    name = Path(TARGET).name
    before = _graph(root, "status").stdout
    assert 'tests/  green 1' in before and name not in before, before
    history.write_text('def result():\n    return 1\n', encoding="utf-8")
    after = _graph(root, "status").stdout
    assert f'{name}: stale' in after, after


def test_markdown_edits_use_declared_inputs_and_keep_structural_discovery(graph_root):
    from dev.tools import test_graph, test_graph_run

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
    _graph(root, "run", "--files", CANARY, TARGET)

    (root / document).write_text("after\n", encoding="utf-8")
    (root / "tests/README.md").write_text("after\n", encoding="utf-8")
    assert set(_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR}

    config = test_graph.load_config(root / "dev/tools")
    store = test_graph_run.find_store(root)
    board = test_graph_run.read_board(store, test_graph_run.pytest_hash(root, config=config), config=config)
    live, ids = test_graph.read_worktree(root, config)
    states = test_graph_run.board_report(board, live, ids, config=config)["files"]
    assert states[TARGET]["state"] == states[NEIGHBOR]["state"] == "stale"  # their guarded documents changed
    assert states[CANARY]["state"] == "green"

    (root / config_file).write_text("changed data\n", encoding="utf-8")
    assert FAILURE in _graph(root, "select").stdout.splitlines()
    (root / document).unlink()
    assert FAILURE in _graph(root, "select").stdout.splitlines()
    oid = subprocess.check_output(["git", "rev-parse", f"HEAD:{document}"], cwd=root, text=True).strip()
    _git(root, "update-index", "--cacheinfo", f"120000,{oid},{document}")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Change only the document's Git file type")
    assert FAILURE in _graph(root, "select", original, "HEAD").stdout.splitlines()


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
    assert set(_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, protected}
    source.write_bytes(original.replace(b"Return the session result.", b"Return the session status."))
    assert set(_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, protected}
    source.write_bytes(original)

    data.write_text('{"enabled": false}\n', encoding="utf-8")
    undeclared.write_text("VALUE = 2\n", encoding="utf-8")
    guide.write_bytes(guidance.replace(b"Example.", b"First uncommitted example."))
    assert set(_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, PARALLEL}
    _commit_fixture(root, "templates")
    _graph(root, "run", "--files", CANARY, TARGET)
    guide.write_bytes(guidance.replace(b"Example.", b"Second uncommitted example."))
    status = _graph(root, "status").stdout
    assert "test_target.py: stale" in status  # the guide it guards whole was edited

    guide.write_bytes(guidance.replace(b"Starts enabled.", b"Starts disabled."))
    assert set(_graph(root, "select").stdout.splitlines()) == {TARGET}

    source.unlink()
    assert set(_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, protected}
    source.write_bytes(original)

    guide.write_bytes(b"\xff")
    assert set(_graph(root, "select").stdout.splitlines()) == {TARGET}
    _commit_fixture(root, "templates/policy.md")
    (root / "fail-guide").touch()
    _graph(root, "run", "--files", TARGET, status=1)
    (root / "fail-guide").unlink()
    assert "test_target.py: failed" not in _graph(root, "status").stdout  # an unreadable guide never matches a key
    guide.write_bytes(guidance)
    assert "test_target.py: stale" in _graph(root, "status").stdout  # a failure at other contents is not live

    unguarded_guide.write_bytes(b"\xff")
    required = {TARGET, NEIGHBOR, PARALLEL, FAILURE, CANARY, protected}
    assert set(_graph(root, "select").stdout.splitlines()) == required


def test_cross_platform_named_run_filters_the_files_and_the_canary(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool.test_graph_roster]\n', encoding='utf-8')
    (graph_root / 'dev/tools/test_graph_roster.py').write_text(
        'def files_for_host(root, host):\n'
        f'    return {{{TARGET!r}, {NEIGHBOR!r}}}\n'
        'def release_only_paths(root):\n'
        f'    return {{{NEIGHBOR!r}, {FAILURE!r}, {PARALLEL!r}}}\n',
        encoding='utf-8')

    _commit_fixture(graph_root, 'pyproject.toml', 'dev/tools/test_graph_roster.py')
    empty = _graph(graph_root, 'run', '--cross-platform', '--files', NEIGHBOR)
    assert '1 test file(s) deselected' in empty.stdout
    assert not (graph_root / 'canary-ran').exists()

    result = _graph(graph_root, 'run', '--maintainer-approved', '1', '--cross-platform', '--files', TARGET, NEIGHBOR)
    assert '1 test file(s) deselected' in result.stdout
    assert 'ran 1 test file(s)' in result.stdout
    assert (graph_root / 'target-ran').is_file()
    assert not (graph_root / 'neighbor-ran').exists()
    assert not (graph_root / 'canary-ran').exists()

    ordinary = _graph(graph_root, 'run', '--maintainer-approved', '1', '--full')  # the host roster applies here too
    assert 'ran 1 test file(s)' in ordinary.stdout
    assert not (graph_root / 'neighbor-ran').exists()


def test_the_runner_refuses_roster_work_without_a_roster_table(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    verb = _graph(graph_root, 'roster', 'check', status=2)
    assert 'requires Cairn’s test roster' in verb.stderr
    named = _graph(graph_root, 'run', '--cross-platform', '--files', NEIGHBOR, status=2)
    assert 'requires Cairn’s test roster' in named.stderr
    assert not (graph_root / '.git/test-graph').exists()

    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool]\ntest_graph_roster = 5\n',
                         encoding='utf-8')
    refused = _graph(graph_root, 'roster', 'check', status=2)
    assert 'not a table' in refused.stderr


def test_a_roster_edit_changes_neither_the_settings_hash_nor_the_environment_fingerprint(graph_root):
    from dev.tools import test_graph, test_graph_run as runner

    pyproject = graph_root / 'pyproject.toml'
    base = pyproject.read_text(encoding='utf-8')

    def measured():
        config = test_graph.load_config(graph_root / 'dev/tools')
        return config['hash'], config['settingsHash'], runner.environment_fingerprint(graph_root, config=config)

    plain = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_one"]\n', encoding='utf-8')
    with_table = measured()
    pyproject.write_text(base + '\n[tool.test_graph_roster]\nsystem_independent = ["test_two"]\n', encoding='utf-8')
    assert measured() == with_table == plain


def test_clerical_settings_keep_the_environment_and_result_settings_do_not(graph_root):
    from dev.tools import test_graph

    pyproject = graph_root / 'pyproject.toml'
    _graph(graph_root, 'run', '--files', CANARY)
    (graph_root / 'canary-ran').unlink()
    text = pyproject.read_text(encoding='utf-8')
    assert 'unread_files = ["dev/PLANNING.md"]' in text and '"SECURITY.md",' in text and 'skip_marker = ""' in text
    text = text.replace('unread_files = ["dev/PLANNING.md"]', 'unread_files = ["dev/NOTES.md"]')
    pyproject.write_text(text.replace('"SECURITY.md",', ''), encoding='utf-8')  # root_files loses one name
    _commit_fixture(graph_root, "pyproject.toml")
    _graph(graph_root, 'run', '--files', TARGET)
    assert (graph_root / 'target-ran').is_file() and not (graph_root / 'canary-ran').exists()

    import tomllib
    table = tomllib.loads(pyproject.read_text(encoding='utf-8'))['tool']['test_graph']
    assert test_graph.settings_hash(dict(table, pytest_config='pytest.toml')) != test_graph.settings_hash(table)
    pyproject.write_text(pyproject.read_text(encoding='utf-8').replace('skip_marker = ""', 'skip_marker = "slow"'),
                         encoding='utf-8')
    stopped = _graph(graph_root, 'run', '--files', NEIGHBOR, status=3)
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
    _graph(root, "run", "--files", CANARY, TARGET, LIVE, status=4)
    assert (root / "canary-ran").is_file() and not (root / ".git/test-graph" / f"graph-{sys.platform}.json").exists()
    _graph(root, "run", "--files", CANARY)

    # A file that finishes after the tree changed is not saved.
    (root / TARGET).write_text(_test_body("target-ran", 1).replace(
        "    assert result() == 1\n",
        "    assert result() == 1\n    Path('dev/component.py').write_text('def result():\\n    return 1\\n# x\\n')\n"),
        encoding="utf-8")
    _commit_fixture(root, TARGET)
    changed = _graph(root, "run", "--files", TARGET, LIVE, status=4)
    assert "per-file saving stopped: the worktree changed during the run" in changed.stderr
    assert "test_target.py: stale" in _graph(root, "status").stdout

    (root / TARGET).write_text(_test_body("target-ran", 1), encoding="utf-8")
    (root / LIVE).write_text(_live_body([TARGET], end="exit"), encoding="utf-8")
    _commit_fixture(root, TARGET, LIVE)
    crashed = _graph(root, "run", "--files", TARGET, LIVE, status=4)
    assert "kept: 1 test file(s) saved green as they finished" in crashed.stderr
    status = _graph(root, "status").stdout
    assert "test_target.py:" not in status and "test_zz_live.py: stale" in status


def test_two_workers_save_a_green_file_while_a_later_one_runs(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    from dev.tools import test_graph, test_graph_run as runner

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    root = graph_root
    (root / LIVE).write_text(_live_body([TARGET, NEIGHBOR]), encoding="utf-8")
    _commit_fixture(root, LIVE)
    _graph(root, "run", "--files", CANARY)
    (root / "graph-live").touch()
    result = _graph(root, "run", "-n", "2", "--files", TARGET, NEIGHBOR, LIVE)
    assert "per-file saving stopped" not in result.stderr and "ran 3 test file(s): 3 passed" in result.stdout

    # A failure the end of a run records for a file saved green earlier replaces that pass.
    config = test_graph.load_config(root / "dev/tools")
    tree, ids = test_graph.read_worktree(root, config)
    keys = test_graph.result_keys(tree, ids, config)
    assert runner.write_board(runner.find_store(root), runner.pytest_hash(root, config=config), lambda board: runner.merge_run(
        board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0.0}}, "end of run"), config=config)
    assert "test_target.py: failed" in _graph(root, "status").stdout


def test_a_resumed_run_saves_one_file_after_another(graph_root):
    from dev.tools import test_graph_run as runner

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
    _graph(root, "run", "--maintainer-approved", str(len(everything)), "--files", *everything, status=1)
    (root / FAILURE).write_text(_test_body("failure-ran", 3), encoding="utf-8")
    _commit_fixture(root, FAILURE)
    stopped = _graph(root, "run", "--files", *everything, status=4)
    assert "and the original --files list" in stopped.stderr
    recipe = runner.find_store(root) / runner._PENDING_NAME
    assert recipe.is_file()

    (root / "graph-live").touch()
    preview = _graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    count = preview.split("resume: spread; ", 1)[1].split(" ", 1)[0]
    crashed = _graph(root, "run", "--resume", "--maintainer-approved", count, "--files", *everything, status=4)
    assert "kept: 2 test file(s) saved green as they finished" in crashed.stderr
    status = _graph(root, "status").stdout
    assert "test_resume_a.py:" not in status and "test_resume_b.py:" not in status
    assert recipe.is_file()
    after = _graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    assert "resume: spread; " in after and first not in after and second not in after


def test_the_summary_names_why_each_file_ran_and_the_stale_files_outside(graph_root):
    first = _graph(graph_root, 'run', '--files', CANARY, TARGET).stdout
    assert 'canary' in first and 'selected as stale' in first and 'all green' in first
    assert 'reused: 0' in first
    outside = next(line for line in first.splitlines() if 'stale file(s) outside this run' in line)
    assert FAILURE in outside
    second = _graph(graph_root, 'run', '--files', CANARY, TARGET, FAILURE, status=1).stdout
    assert 'not green' in second
    assert 'reused: 2' in second


def test_invalid_named_paths_and_unaccepted_canary_do_not_start_targets(graph_root):
    root = graph_root
    store = root / ".git/test-graph"
    untracked = "tests/test_untracked.py"
    (root / untracked).write_text(_test_body("untracked-ran", 1), encoding="utf-8")
    _graph(root, "run", "--files", TARGET, untracked, status=4)
    _graph(root, "run", "--files", TARGET, TARGET, status=4)
    assert not store.exists()
    assert not (root / "untracked-ran").exists()
    assert not (root / "canary-ran").exists()
    (root / untracked).unlink()

    _git(root, "rm", "--cached", "--", CANARY)
    _graph(root, "run", "--files", TARGET, status=4)
    assert not store.exists()
    assert not (root / "canary-ran").exists()
    (root / CANARY).write_text(_test_body("canary-ran", 2), encoding="utf-8")
    _commit_fixture(root, CANARY)
    _graph(root, "run", "--files", CANARY, TARGET, status=4)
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
    _graph(root, "run", "--files", CANARY, TARGET, status=4)
    assert (root / "canary-untracked-target").is_file()
    assert (root / TARGET).is_file()
    assert not (root / "target-ran").exists()


def test_preview_is_read_only_and_whole_graph_requires_current_approval(graph_root):
    files = [CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL]
    preview = _graph(graph_root, "run", "--preview", "--files", *files)
    assert "initial launches require --maintainer-approved" in preview.stdout
    refused = _graph(graph_root, "run", "--files", *files, status=4)
    assert "refused before launch" in refused.stderr
    assert not (graph_root / ".git/test-graph").exists()
    assert not (graph_root / "canary-ran").exists()


def test_partial_graph_launch_above_ten_needs_named_approval(graph_root):
    root = graph_root
    names = [f"tests/test_scope_{i}.py" for i in range(10)]
    for i, name in enumerate(names):
        (root / name).write_text(_test_body(f"scope-{i}-ran", 1), encoding="utf-8")
    _commit_fixture(root, *names)
    selected = [CANARY, *names]
    preview = _graph(root, "run", "--preview", "--files", *selected)
    assert "11 test files exceed the routine limit of 10" in preview.stdout
    refused = _graph(root, "run", "--files", *selected, status=4)
    assert "refused before launch" in refused.stderr
    assert not (root / "canary-ran").exists()
    assert not (root / ".git/test-graph").exists()

    wrong = _graph(root, "run", "--maintainer-approved", "10", "--files", *selected, status=4)
    assert "--maintainer-approved 10 does not match this run of 11 test files" in wrong.stderr
    assert "use --maintainer-approved 11" in wrong.stderr
    assert not (root / "canary-ran").exists()
    result = _graph(root, "run", "--maintainer-approved", "11", "--files", *selected)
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
    _graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert not (graph_root / "outside-setup-ran").exists()
    assert not (graph_root / "canary-ran").exists()
    assert not (graph_root / ".git/test-graph").exists()


def test_named_resume_validates_recipe_without_changing_the_board_format(graph_root, monkeypatch):
    from dev.tools import test_graph, test_graph_run as runner

    names = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL])
    (graph_root / "dev/caller.py").write_text(
        "from dev.component import result\n\ndef other():\n    return result()\n", encoding="utf-8")
    for path in (CANARY, NEIGHBOR, FAILURE, PARALLEL):
        marker = "neighbor-ran" if path == NEIGHBOR else "fixture-ran"
        body = _test_body(marker, 1).replace(
            "from dev.component import result", "from dev.caller import other as result")
        (graph_root / path).write_text(body, encoding="utf-8")
    _git(graph_root, "add", "dev/caller.py", "tests")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add a direct caller")
    _graph(graph_root, "run", "--maintainer-approved", "5", "--files", *names)
    store = runner.find_store(graph_root)
    (graph_root / "neighbor-ran").unlink()
    (graph_root / TARGET).write_text(_test_body("target-ran", 2), encoding="utf-8")
    _commit_fixture(graph_root, TARGET)
    pending = _graph(graph_root, "run", "--files", *names, status=4)
    assert "resume with --resume --maintainer-approved 5 and the original --files list" in pending.stderr
    recipe = store / runner._PENDING_NAME
    _graph(graph_root, "run", "--resume", "--files", TARGET, NEIGHBOR, status=4)
    assert not (graph_root / "neighbor-ran").exists()
    assert recipe.is_file()
    _graph(graph_root, "run", "--resume", "--files", *names, status=4)
    replace = os.replace
    board_path = store / runner._GRAPH_NAME

    def check_publication(source, destination):
        if Path(destination) == board_path:
            assert not recipe.exists()
        return replace(source, destination)

    config = test_graph.load_config(graph_root / "dev/tools")
    monkeypatch.setattr(runner.os, "replace", check_publication)
    assert runner._run_ordinary(graph_root, False, None, io.StringIO(), io.StringIO(),
                                config=config, resume=True, approved=5, named=names) == 0
    assert (graph_root / "neighbor-ran").is_file()
    assert not recipe.exists()
    board = json.loads(board_path.read_text(encoding="utf-8"))
    assert board["format"] == 11 and "pending" not in board


def test_a_changed_environment_stops_until_confirmed(graph_root):
    names = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL])
    _graph(graph_root, "run", "--maintainer-approved", "5", "--files", *names, status=1)
    (graph_root / "canary-ran").unlink()
    with (graph_root / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write('\n[project]\nname = "fixture"\ndependencies = ["example-package"]\n')
    stopped = _graph(graph_root, "run", "--files", CANARY, TARGET, status=3)
    assert "differs from the one the graph last accepted: declared dependencies" in stopped.stderr
    assert "--new-environment" in stopped.stderr and "running:" in stopped.stderr
    assert not (graph_root / "canary-ran").exists()
    _commit_fixture(graph_root, "pyproject.toml")
    _graph(graph_root, "run", "--new-environment", "--files", CANARY, TARGET)
    assert (graph_root / "canary-ran").is_file()


@pytest.mark.parametrize("edit, due", [
    ("revert", set()),
    ("data", {TARGET}),
    ("test", {TARGET}),
    ("implementation", set()),
    ("environment", {TARGET, NEIGHBOR}),
])
def test_run_keeps_only_applicable_private_checkout_results(graph_root, tmp_path, monkeypatch, edit, due):
    from dev.tools import test_graph, test_graph_run as runner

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
    _graph(graph_root, "run", "--files", CANARY)
    caller = tmp_path.with_name(tmp_path.name + "-editing")
    _git(graph_root, "worktree", "add", "--detach", str(caller), "HEAD")
    config = test_graph.load_config(caller / "dev/tools")
    start_pytest = runner.start_pytest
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

    monkeypatch.setattr(runner, "start_pytest", run_with_edit)
    err = io.StringIO()
    try:
        status = runner._run_ordinary(caller, False, None, io.StringIO(), err,
                                      config=config, named=[TARGET, NEIGHBOR])
        assert status == (4 if edit == "environment" else 0), err.getvalue()
        preview = _graph(caller, "run", "--preview", "--files", TARGET, NEIGHBOR,
                         *(["--new-environment"] if edit == "environment" else [])).stdout
        assert {path for path in (TARGET, NEIGHBOR) if path in preview} == due, preview
        assert len(acquired) == 1 and not acquired[0].exists()
    finally:
        _git(graph_root, "worktree", "remove", "--force", str(caller))


def test_named_graph_run_refuses_uncommitted_inputs_before_pytest(graph_root):
    target = graph_root / TARGET
    target.write_text(_test_body("target-ran", 2), encoding="utf-8")
    result = _graph(graph_root, "run", "--files", CANARY, TARGET, status=4)
    assert "commit the test inputs" in result.stderr
    assert not (graph_root / "canary-ran").exists()
    assert not (graph_root / ".git/test-graph").exists()


def test_unnamed_pass_cannot_displace_a_newer_failure(graph_root, monkeypatch):
    import io

    from dev.tools import test_graph, test_graph_run as runner

    _graph(graph_root, "run", "--files", CANARY, TARGET)
    config = test_graph.load_config(graph_root / "dev/tools")
    original = runner.start_pytest
    store = runner.find_store(graph_root)
    initial_tree, initial_ids = test_graph.read_worktree(graph_root, config)
    initial_keys = test_graph.result_keys(initial_tree, initial_ids, config)

    def seed_other_results(board):
        skipped = {"outcome": "skip", "skipped": 1, "seconds": 0}
        runner.merge_run(board, initial_keys, "", dict.fromkeys((NEIGHBOR, FAILURE, PARALLEL), skipped), "fixture")

    assert runner.write_board(store, runner.pytest_hash(graph_root, config=config),
                              seed_other_results, config=config)

    def start_with_concurrent_failure(root, paths, *args, **kwargs):
        report = original(root, paths, *args, **kwargs)
        assert paths == [TARGET]
        tree, ids = test_graph.read_worktree(root, config)
        keys = test_graph.result_keys(tree, ids, config)

        def add_failure(board):
            runner.merge_run(board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0}},
                             "other writer")

        assert runner.write_board(store, runner.pytest_hash(root, config=config), add_failure, config=config)
        return report

    monkeypatch.setattr(runner, "start_pytest", start_with_concurrent_failure)
    err = io.StringIO()
    status = runner._run_ordinary(graph_root, False, None, io.StringIO(), err,
                                  spot=1, seed=1, config=config)
    assert status == 0
    status_text = _graph(graph_root, "status").stdout
    assert "test_target.py: failed" in status_text


def test_a_guard_edit_selects_only_the_test_and_respects_other_input_changes():
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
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
    assert graph.select_tests(before, formatted, config)["selected"] == []

    edited = {**before, TARGET: header.replace(b"docs/source.md", b"dev.component.result")}
    verdict = graph.select_tests(before, edited, config)
    assert verdict["selected"] == verdict["guard_only"] == [TARGET]
    verdict = graph.select_tests(before, {**edited, data: b"new"}, config)
    assert verdict["selected"] == [TARGET] and verdict["guard_only"] == []

    changed = {**edited, product: before[product].replace(b"Return one.", b"Return an integer.")}
    assert graph.select_tests(edited, changed, config)["selected"] == [NEIGHBOR, TARGET]


def test_a_body_edit_of_an_unguarded_promised_owner_is_named_unguarded():
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
    product = "dev/component.py"
    source = b'def result():\n    """Promises:\n    - Return one.\n    """\n    return 1\n'
    before = {product: source}
    verdict = graph.select_tests(before, {product: source.replace(b"return 1", b"return 2")}, config)
    assert verdict["selected"] == [] and verdict["unguarded"] == [(product, "result")]

    guard = "tests/test_whole.py"
    guarded = {product: source, guard: b'"""Guards:\n- dev/component.py\n"""\n\ndef test_x():\n    pass\n'}
    edited = {**guarded, product: source.replace(b"return 1", b"return 2")}
    assert graph.select_tests(guarded, edited, config)["unguarded"] == []
    reworded = {**guarded, product: source.replace(b"Return one.", b"Return 1.")}
    assert graph.select_tests(guarded, reworded, config)["unguarded"] == []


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
        selected = set(_graph(graph_root, "select").stdout.splitlines())
        assert "tests/test_pkg_folder.py" in selected and "tests/test_other_folder.py" not in selected
        _git(graph_root, "checkout", "--", f"dev/pkg/{member}")
    listing = dict(line.split("\t") for line in _graph(graph_root, "lookup", "dev/pkg/a.py")
                   .stdout.splitlines())
    assert "guard" in listing["tests/test_pkg_folder.py"].split(",")
    assert "tests/test_other_folder.py" not in listing


def test_a_module_promise_edit_skips_importers_whose_guards_list_names_something_else():
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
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
    verdict = graph.select_tests(before, promised, config)
    assert sorted(verdict["selected"]) == sorted(set(tests) - {"tests/test_other.py"})
    assert verdict["trusted"] == {module: ["tests/test_other.py"]}
    out, err = io.StringIO(), io.StringIO()
    graph._print_selection(verdict, out, err, config, long=True)
    assert "tests/test_other.py" in err.getvalue()

    # test_unparsed is picked only because its bad line is recorded under select.

    body = {**before, module: hub("Return one.", result="2")}
    verdict = graph.select_tests(before, body, config)
    assert "tests/test_other.py" not in verdict["selected"]
    assert verdict["trusted"] == {}


def test_a_late_positive_is_refused_after_a_board_restart_or_a_newer_failure():
    from dev.tools import test_graph_run as runner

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
    path = store / f"board-{sys.platform}.json"
    newer = json.dumps({"format": 1000}).encode()
    path.write_bytes(newer)
    preview = _graph(root, "run", "--preview", "--files", CANARY, TARGET, status=4)
    assert "newer" in preview.stderr
    _graph(root, "run", "--files", TARGET, status=4)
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
    _graph(root, "run", "--files", CANARY, TARGET, status=4)
    assert (root / "target-ran").is_file()
    assert path.read_bytes() == newer
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]


def _blob_of(raw):
    from dev.tools import test_graph

    digest = test_graph._blob_digest(len(raw))
    digest.update(raw)
    return digest.hexdigest()


def _put_blob(blobs, raw):
    """Store ``raw`` as its blob file, the way a graph run leaves it; return the id."""
    blobId = _blob_of(raw)
    (blobs / blobId).write_bytes(raw)
    return blobId


@pytest.mark.parametrize(
    "case", ["replace-refused", "change-raises-valueerror", "prepare-raises", "release-record"])
def test_a_failed_write_records_nothing_and_deletes_no_blob(graph_root, monkeypatch, case):
    from dev.tools import test_graph, test_graph_run as runner

    config = test_graph.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
    blobs = store / "blobs"
    pytest_hash = runner.pytest_hash(graph_root, config=config)
    kept = b"kept = 1\n"
    (blobs / _blob_of(kept)).write_bytes(kept)  # present before the write: never ours to delete

    if case == "release-record":
        calls = []

        def refuse(*args, **kwargs):
            calls.append(1)
            raise ValueError("simulated merge failure")

        monkeypatch.setattr(runner, "merge_run", refuse)
        with pytest.raises(ValueError, match="simulated merge failure"):
            runner.run_command(graph_root, False, None, io.StringIO(), io.StringIO(),
                               config=config, named=[CANARY, TARGET])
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
    from dev.tools import test_graph, test_graph_run as runner

    config = test_graph.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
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


def _legacy_board(pytest_hash, *snapshots, format=9):
    """A board of the kind an earlier runner wrote for another platform: snapshots that name blobs."""
    return {"format": format, "pytestIni": pytest_hash, "seq": 0, "fingerprints": [], "files": {},
            "snapshots": {f"{index:064x}": {"used": 0, "paths": paths} for index, paths in enumerate(snapshots)}}


@pytest.mark.parametrize("scenario", ["same-board", "separate-boards", "rollback"])
def test_overlapping_writers_serialize_publication_and_shared_blob_cleanup(graph_root, monkeypatch, scenario):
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
    # Another platform's earlier board still names the seed blob, so pruning keeps it and nothing else.
    (store / "board-legacy_platform.json").write_text(
        json.dumps(_legacy_board(pytest_hash, {"dev/m.py": _blob_of(seed)})), encoding="utf-8")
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
        monkeypatch.setattr(runner, "_BOARD_NAME", other_board.replace("graph-", "board-", 1))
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
    assert {path.name for path in blobs.iterdir()} == {_blob_of(seed)}


@pytest.mark.parametrize("case", ["unreadable-board", "seventeen-boards", "bad-id", "newer-format", "nine-snapshots", "many-paths"])
def test_pruning_is_declined_with_one_stderr_line(graph_root, monkeypatch, case):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    blobs = store / "blobs"
    own, stray = b"own = 1\n", b"stray = 1\n"

    def record(raw):
        def change(board):
            runner.merge_run(board, _fixture_key("tests/unit/test_one.py"), "",
                             {"tests/unit/test_one.py": _pass_result()}, "wt")

        def prepare():
            _put_blob(blobs, raw)

        err = io.StringIO()
        assert runner.write_board(store, pytest_hash, change, err, config=config, prepare=prepare)
        return err.getvalue()

    # Another platform's earlier board names the own blob; it is the only reference to it.
    good = json.dumps(_legacy_board(pytest_hash, {"dev/m.py": _blob_of(own)})).encode()
    (store / "board-legacy_platform.json").write_bytes(good)
    assert record(own) == ""
    if case == "unreadable-board":
        extra = {"board-bad_platform.json": b"{not json"}
    elif case == "seventeen-boards":
        extra = {f"board-p{index:02d}.json": good for index in range(16)}
    else:
        bad = json.loads(good)
        snap = next(iter(bad["snapshots"].values()))
        if case == "bad-id":
            bad["snapshots"] = {name: dict(item, paths={"dev/m.py": "zz" * 20})
                                for name, item in bad["snapshots"].items()}
        elif case == "newer-format":
            bad["format"] = runner.FORMAT + 1
        elif case == "nine-snapshots":
            bad["snapshots"] = {f"{index:064x}": snap for index in range(runner._MAX_SNAPSHOTS + 1)}
        else:
            blob = _blob_of(own)
            bad["snapshots"] = {"0" * 64: dict(snap, paths={f"dev/m{index}.py": blob
                                                             for index in range(runner._MAX_PATHS + 1)})}
        extra = {"board-bad_platform.json": json.dumps(bad).encode()}
    for name, data in extra.items():
        (store / name).write_bytes(data)
    (blobs / _blob_of(stray)).write_bytes(stray)  # named by no board: pruned only when every board was read
    lines = [line for line in record(own).splitlines() if line.strip()]
    assert any("not pruned" in line for line in lines)
    assert (blobs / _blob_of(stray)).is_file()
    for name in extra:
        (store / name).unlink()
    assert record(own) == ""
    assert [path.name for path in blobs.iterdir()] == [_blob_of(own)]


def test_pruning_never_follows_a_link_in_the_blob_folder(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    blobs = store / "blobs"
    own = b"own = 1\n"
    target = graph_root / "link-target.txt"
    target.write_bytes(b"target")
    stray = blobs / ("2" * 40)  # 40 hex, named by no board
    try:
        os.symlink(target, stray)
    except (OSError, NotImplementedError, AttributeError):
        pytest.skip("symbolic links are not available here")

    def change(board):
        runner.merge_run(board, _fixture_key("tests/unit/test_one.py"), "",
                         {"tests/unit/test_one.py": _pass_result()}, "wt")

    assert runner.write_board(store, pytest_hash, change, io.StringIO(), config=config,
                              prepare=lambda: _put_blob(blobs, own))
    assert stray.is_symlink() and target.read_bytes() == b"target"


def _old_store_after_a_run(root):
    """Run once, then rename the store to its earlier name; return that folder and its board bytes."""
    _graph(root, "run", "--files", CANARY, TARGET)
    old = root / ".git/promise-board-4"
    (root / ".git/test-graph").rename(old)
    return old, (old / f"graph-{sys.platform}.json").read_bytes()


def test_earlier_store_is_moved_once_and_its_records_stay_usable(graph_root):
    old, before = _old_store_after_a_run(graph_root)
    (graph_root / "target-ran").unlink()
    again = _graph(graph_root, "run", "--files", CANARY, TARGET)
    assert "moved the graph store promise-board-4/ to test-graph/" in again.stderr
    assert not os.path.lexists(old)
    assert "ran 0 test file(s)" in again.stdout and not (graph_root / "target-ran").exists()
    assert (graph_root / ".git/test-graph" / f"graph-{sys.platform}.json").is_file()
    assert (graph_root / ".git/test-graph/blobs").is_dir()
    assert before


def test_both_stores_use_the_new_one_and_leave_the_old_one_alone(graph_root):
    old, before = _old_store_after_a_run(graph_root)
    (graph_root / ".git/test-graph/blobs").mkdir(parents=True)  # a new, empty store beside the old one
    names = sorted(path.name for path in old.iterdir())
    again = _graph(graph_root, "run", "--files", CANARY, TARGET)
    assert "moved the graph store" not in again.stderr
    assert (graph_root / "target-ran").is_file()  # the empty new store has no record, so the file ran
    assert (graph_root / ".git/test-graph" / f"graph-{sys.platform}.json").is_file()
    assert (old / f"graph-{sys.platform}.json").read_bytes() == before
    assert sorted(path.name for path in old.iterdir()) == names


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="symbolic links are not available")
@pytest.mark.parametrize("where", ["folder", "inside"])
def test_earlier_store_with_a_link_is_refused_and_left_in_place(graph_root, where, tmp_path_factory, capsys):
    from dev.tools import test_graph_run as runner

    old, before = _old_store_after_a_run(graph_root)
    outside = tmp_path_factory.mktemp("outside-store")
    (outside / "marker").write_text("outside", encoding="utf-8")
    if where == "folder":
        real = graph_root / ".git/real-store"
        old.rename(real)
        make_symlink(old, real, target_is_directory=True)
    else:
        make_symlink(old / "extra-link", outside, target_is_directory=True)
    store = runner.find_store(graph_root, create=True)
    assert "graph store not moved: promise-board-4/ is a link" in capsys.readouterr().err
    assert store == graph_root / ".git/test-graph" and store.is_dir()
    assert [path.name for path in store.iterdir()] == ["blobs"]  # a new, empty store; nothing came across
    assert os.path.lexists(old)
    assert (old / f"graph-{sys.platform}.json").read_bytes() == before
    assert (old / "extra-link").is_symlink() == (where == "inside")
    assert (outside / "marker").read_text(encoding="utf-8") == "outside"


def test_fresh_repository_creates_only_the_new_store(graph_root):
    _graph(graph_root, "run", "--files", CANARY, TARGET)
    assert (graph_root / ".git/test-graph/blobs").is_dir()
    assert not (graph_root / ".git/promise-board-4").exists()


# Files that a test guards whole and that carry no promise block yet. The Maintainer's rule is that a file
# guarded whole needs a promise block. The list starts as the block-less Python and Markdown rows of the
# guard table (promise-blocks plan 1, appendix), plus two files guarded whole since it was measured. It
# only shrinks: plan 2 removes an entry in the same commit that adds the file's block or drops its last
# whole guard, and deletes this constant when it is empty.
_WHOLE_GUARDS_AWAITING_BLOCKS = frozenset({
    "dev/modules/model-selection.md",
    "examples/scientific-minimal/test_water_budget.py",
    "templates/modules/default-on/measurements.py",
    "templates/modules/default-on/token_budget.py",
    "templates/modules/default-on/verify_counts.py",
    "dev/plans/_template.md",
    "dev/proposals/_template.md",
    "dev/release/gitleaks-version-support.md",
    "dev/tools/git_read.py",
    "dev/tools/prose_diff.py",
    "dev/tools/test_graph_certify.py",
    "dev/tools/test_graph_environment.py",
    "templates/core/CHANGELOG.md",
    "templates/core/dev/README.md",
    "templates/core/dev/upstream/foldback.md",
    "templates/modules/default-on/documentation_plan_template.md",
    "templates/modules/team-gated/dual-review.md",
    "templates/modules/team-gated/model-selection.md",
    "templates/modules/team-gated/prose_diff.py",
    "templates/skills/_lib/git_read.py",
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


def _has_module_block(graph, raw):
    """Say whether a Python file's module docstring has a ``Promises:`` section with words in it."""
    opaque, digests = graph._module_definitions(raw, promises=True)
    if graph._MODULE_PROMISE_UNIT not in digests:
        return False
    try:
        tree = ast.parse(raw)
    except (SyntaxError, ValueError):
        return False
    texts = graph._promise_texts(tree, []).get(graph._MODULE_PROMISE_UNIT, [])
    return any(character.isalnum() for text in texts for character in text)


def _whole_guards_without_blocks(root, config, tracked=None):
    """Return the Python and Markdown files some test under ``root`` guards whole that have no promise block.

    Reads the ``Guards:`` lists with the graph's parser, the Python module block with its definition reader
    and the Markdown block with its document reader. A block with no words in it is no block. With
    ``tracked``, only tracked test files and tracked guarded files count, so a local untracked file
    cannot change the answer.
    """
    from dev.tools import test_graph as graph

    guarded = set()
    for path in sorted((root / config["testsPrefix"].rstrip("/")).rglob("*.py")):
        relative = path.relative_to(root).as_posix()
        if tracked is not None and relative not in tracked:
            continue
        if not graph._is_test_file(relative, config):
            continue
        try:
            tree = ast.parse(path.read_bytes())
        except (SyntaxError, ValueError):
            continue
        guarded |= graph._test_guards(tree, config)[1]
    lacking = set()
    for name in guarded:
        path = root / name
        if not path.is_file() or not name.lower().endswith((".py", ".md")):
            continue
        if tracked is not None and name not in tracked:
            continue
        raw = path.read_bytes()
        if name.endswith(".py"):
            has_block = _has_module_block(graph, raw)
        else:
            try:
                has_block = graph._read_document(raw, notebook=False) is not None
            except ValueError:
                has_block = False
        if not has_block:
            lacking.add(name)
    return lacking


def test_a_whole_file_guard_names_a_file_with_a_promise_block(tmp_path):
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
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
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
    assert graph._kind("dev/tools/test_graph.py", config) == "code"
    for folder in ("dev/plans", "dev/proposals", "dev/strategy"):
        assert graph._kind(f"{folder}/note.md", config) is None
    assert graph._kind("dev/PLANNING.md", config) is None
    tree, _ids = graph.read_worktree(ROOT, config)
    assert not [path for path in tree if path.startswith(("dev/plans/", "dev/proposals/", "dev/strategy/"))]
    assert "dev/PLANNING.md" not in tree
    assert any(path.startswith("dev/tools/") for path in tree)
    # Without the setting the same path has its folder's kind again.
    assert graph._kind("dev/plans/note.md", dict(config, unread=())) == "code"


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
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
    _kind, edits, extra, mustSelect, configChange = _KEY_CASES[case]
    selected, stale, tests = _key_stale(graph, config, edits, configChange)
    assert not mustSelect or selected, "select picks nothing, so the case checks nothing"
    assert selected <= stale, f"select picked files whose key did not change: {sorted(selected - stale)}"
    expected = tests - selected if extra == "rest" else extra
    assert stale - selected == expected, sorted((stale - selected) ^ expected)


def test_keys_are_independent_of_the_python_version(monkeypatch):
    from dev.tools import test_graph as graph

    config = graph.load_config(ROOT / "dev/tools")
    tree, ids = _key_inputs(graph, config, _key_files())
    keys = graph.result_keys(tree, ids, config)
    assert len(keys) > 20 and max(len(key) for key in keys.values()) > 5
    monkeypatch.setattr(graph.ast, "dump", lambda *args, **kwargs: "")
    assert graph.result_keys(tree, ids, config) == keys


def test_key_comparison_names_each_difference():
    from dev.tools import test_graph as graph

    blob = "a" * 40
    stored = {"graph:key": "1", "test:t": "1" * 64, "file:gone": blob, "body:b": "2" * 64}
    current = {"graph:key": "1", "test:t": "4" * 64, "file:new": blob, "guard:g": "unresolved",
               "body:b": "2" * 64, "opaque:o": "unverified:" + blob}
    assert set(graph.key_mismatch(stored, current)) == {"test:t", "file:gone", "file:new", "guard:g", "opaque:o"}
    changed = graph.key_mismatch(stored, dict(stored, **{"test:t": "4" * 64}))
    removed = graph.key_mismatch(stored, {name: value for name, value in stored.items() if name != "file:gone"})
    added = graph.key_mismatch(stored, dict(stored, **{"file:extra": blob}))
    assert (changed, removed, added) == (["test:t"], ["file:gone"], ["file:extra"])
    # A current value that cannot be compared differs even when it equals the stored one.
    assert graph.key_mismatch({"declared:d": "unverified:" + blob}, {"declared:d": "unverified:" + blob}) == ["declared:d"]
    assert graph.key_mismatch({"guard:g": "unresolved"}, {"guard:g": "unresolved"}) == ["guard:g"]
    assert graph.key_mismatch({"graph:key": "1"}, {"graph:key": "1"}) == []


def test_read_revision_ignores_replace_refs(graph_root):
    from dev.tools import test_graph as graph

    config = graph.load_config(graph_root / "dev/tools")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=graph_root, check=True,
                          capture_output=True, text=True).stdout.strip()
    tree, ids = graph.read_revision(graph_root, head, config)
    assert "dev/component.py" in tree and "dev/component.py" in ids
    assert graph.read_revision(graph_root, "HEAD", config) is None
    assert graph.read_revision(graph_root, head.upper(), config) is None

    # Replace the component's blob and the commit itself.
    blob = ids["dev/component.py"]
    other = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=graph_root, check=True, capture_output=True,
                           input=b"def result():\n    return 99\n").stdout.decode().strip()
    _git(graph_root, "replace", blob, other)
    assert graph._read_blobs(graph_root, [blob])[blob] == b"def result():\n    return 99\n"
    assert graph.read_revision(graph_root, head, config) == (tree, ids)
    (graph_root / "later.txt").write_text("later\n", encoding="utf-8")
    _git(graph_root, "add", "later.txt")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Later")
    later = subprocess.run(["git", "rev-parse", "HEAD"], cwd=graph_root, check=True,
                           capture_output=True, text=True).stdout.strip()
    _git(graph_root, "replace", head, later)
    assert "later.txt" in graph._list_revision(graph_root, head)
    assert graph.read_revision(graph_root, head, config) == (tree, ids)


def test_every_line_of_a_support_file_is_in_exactly_one_entry():
    from dev.tools import test_graph as graph

    sources = {path.name: path.read_bytes() for path in sorted((ROOT / "tests").glob("*.py"))
               if not path.name.startswith("test_")}
    sources["shared-lines"] = (b"import os, sys\nA = 1; B = 2\nif os:\n    C = 3\nelse:\n    D = 4\n"
                               b"# note\n\n@decorate\ndef f():\n    return A\n\n\nX['k'] = 1\nA = 5\n")
    assert len(sources) > 5
    for name, raw in sources.items():
        layout = graph._source_layout(raw)
        if layout is None:
            continue
        groups, rest = graph._line_groups(layout)
        numbers = sorted(number for covered in groups.values() for number in covered) + sorted(rest)
        assert sorted(numbers) == list(range(1, len(layout["lines"]) + 1)), name
        assert len(numbers) == len(set(numbers)), name


def test_plain_run_and_status_leave_out_files_not_flagged_for_the_host(graph_root):
    pyproject = graph_root / 'pyproject.toml'
    pyproject.write_text(pyproject.read_text(encoding='utf-8') + '\n[tool.test_graph_roster]\n', encoding='utf-8')
    (graph_root / 'dev/tools/test_graph_roster.py').write_text(
        'def files_for_host(root, host):\n'
        f'    return {{{TARGET!r}, {CANARY!r}}}\n'
        'def release_only_paths(root):\n'
        '    return set()\n',
        encoding='utf-8')
    _commit_fixture(graph_root, 'pyproject.toml', 'dev/tools/test_graph_roster.py')
    unstated = _graph(graph_root, 'run', '--full', status=4)
    assert 'the whole graph (2 test files) requires --maintainer-approved 2' in unstated.stderr
    wrong = _graph(graph_root, 'run', '--maintainer-approved', '3', '--full', status=4)
    assert '--maintainer-approved 3 does not match this run of 2 test files' in wrong.stderr
    assert not (graph_root / 'canary-ran').exists()
    result = _graph(graph_root, 'run', '--maintainer-approved', '2', '--full')
    assert 'ran 2 test file(s)' in result.stdout
    assert not (graph_root / 'neighbor-ran').exists()
    named = _graph(graph_root, 'run', '--files', NEIGHBOR)
    assert '1 test file(s) deselected by the host roster' in named.stdout
    assert 'test_neighbor.py' not in _graph(graph_root, 'status').stdout


def test_a_graph_run_appends_one_line_with_the_identity_it_ran_under(tmp_path, monkeypatch):
    """The runs log gets one line per run; its identity is the one intent.py stage records, or null.

    The helper is called directly, so no test graph runs.
    """
    import runpy
    for name in ('CODEX_THREAD_ID', 'CLAUDE_CODE_SESSION_ID', 'CLAUDE_CODE_AGENT_ID', 'ANTIGRAVITY_CONVERSATION_ID'):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.syspath_prepend(str(ROOT / 'dev' / 'tools'))
    root = tmp_path.resolve()
    subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True)
    namespace = runpy.run_path(str(ROOT / 'dev' / 'tools' / 'test_graph_run.py'), run_name='graph_run_port')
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


def test_a_file_later_made_unread_leaves_the_stored_board_readable():
    """A snapshot recorded before a file joined ``unread_files`` is read, minus that file, not emptied."""
    from dev.tools import test_graph, test_graph_run as runner

    config = dict(test_graph.load_config(ROOT / "dev/tools"), unreadFiles=frozenset({"dev/PLANNING.md"}))
    board = runner._empty_board("0" * 64)
    del board["generation"]  # an older board has no token
    board["format"] = 9
    snapshot = "a" * 64
    board["snapshots"] = {snapshot: {"used": 1, "paths": {
        "dev/PLANNING.md": "md-file:" + "b" * 40, "dev/tools/test_graph.py": "c" * 40}}}
    assert runner._valid_board(board, config=config)
    assert set(board["snapshots"][snapshot]["paths"]) == {"dev/tools/test_graph.py"}
    # Negative control: a malformed entry for a file that is read still empties the board.
    board = runner._empty_board("0" * 64)
    del board["generation"]  # an older board has no token
    board["format"] = 9
    board["snapshots"] = {snapshot: {"used": 1, "paths": {"dev/tools/test_graph.py": "md-file:" + "b" * 40}}}
    assert not runner._valid_board(board, config=config)


def test_whole_file_guard_without_a_promise_block_keys_on_the_file(graph_root):
    from dev.tools import test_graph as graph

    probe = "tests/test_whole_file.py"
    (graph_root / "notes").mkdir()
    (graph_root / "notes/plan.md").write_text("one\n", encoding="utf-8")
    (graph_root / probe).write_text(
        '"""Whole-file guards.\n\nGuards:\n- notes/plan.md\n- notes/missing.md\n"""\n\ndef test_it():\n    pass\n',
        encoding="utf-8")
    _git(graph_root, "add", ".")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add whole-file guard")
    config = graph.load_config(graph_root / "dev/tools")

    def key():
        tree, ids = graph.read_worktree(graph_root, config)
        return graph.result_keys(tree, ids, config)[probe]

    saved = key()
    assert saved["guard:notes/missing.md"] == "unresolved"
    assert saved["guard:notes/plan.md"] != "unresolved"
    # The missing path fails closed; the file guard alone reads green after a pass and stale after an edit.
    assert graph.key_mismatch(saved, key()) == ["guard:notes/missing.md"]
    (graph_root / "notes/plan.md").write_text("two\n", encoding="utf-8")
    assert "guard:notes/plan.md" in graph.key_mismatch(saved, key())


def test_comment_and_blank_line_edits_leave_a_python_key_unchanged(graph_root):
    from dev.tools import test_graph as graph

    config = graph.load_config(graph_root / "dev/tools")
    component = graph_root / "dev/component.py"
    component.write_text('"""Docs."""\n\ndef result():\n    return 1\n', encoding="utf-8")

    def keys():
        tree, ids = graph.read_worktree(graph_root, config)
        return graph.result_keys(tree, ids, config)[TARGET], ids

    saved, ids = keys()
    assert saved["file:dev/component.py"] != ids["dev/component.py"]
    component.write_text('# a new comment\n"""Docs."""\n\n\n# another, \u00e9\ndef result():  # trailing\n'
                         '\n    return 1\n\n', encoding="utf-8")
    edited, edited_ids = keys()
    assert edited_ids["dev/component.py"] != ids["dev/component.py"]  # the bytes did change
    assert graph.key_mismatch(saved, edited) == []
    component.write_text('"""Docs, changed."""\n\ndef result():\n    return 1\n', encoding="utf-8")
    assert "file:dev/component.py" in graph.key_mismatch(saved, keys()[0])  # a docstring edit still reruns
    component.write_text('"""Docs."""\n\ndef result():\n    return 2\n', encoding="utf-8")
    assert "file:dev/component.py" in graph.key_mismatch(saved, keys()[0])  # a code edit still reruns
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
    from dev.tools import test_graph as graph

    source = ('#!/usr/bin/env python\n"""Doc\n\n# not a comment\n"""\nX = 1  # na\u00efve \u00e9\n\n\n# remark\n'
              'Y = f"""a\n\n# b {X}\nc"""  # real\n'
              'Z = "caf\u00e9"  # \u00e9\n').encode()
    assert graph._stable_hash("m.py", source + b"# more\n\n", "blob") == graph._stable_hash("m.py", source, "blob")
    assert graph._stable_hash("m.py", source.replace(b"# not a comment", b"# a comment"), "blob") != graph._stable_hash(
        "m.py", source, "blob")
    assert graph._stable_hash("m.txt", source, "blob") == "blob"
    assert graph._stable_hash("m.py", b"def (:\n", "blob") == "blob"
    path = tmp_path / "sample.py"
    path.write_bytes(source)
    script = ("import sys; sys.path.insert(0, sys.argv[1]); import test_graph as g; "
              "print(g._stable_hash('m.py', open(sys.argv[2], 'rb').read(), 'blob'))")
    outputs = {}
    for name in {sys.executable, shutil.which("python3") or sys.executable, shutil.which("python3.12") or sys.executable,
                 shutil.which("python3.13") or sys.executable}:
        done = subprocess.run([name, "-c", script, str(ROOT / "dev/tools"), str(path)], capture_output=True,
                              text=True, timeout=60, check=False)
        if done.returncode == 0:
            version = subprocess.run([name, "-c", "import sys; print(sys.version_info[:2])"], capture_output=True,
                                     text=True, timeout=60, check=False).stdout
            outputs[version] = done.stdout
    outputs[repr(sys.version_info[:2])] = graph._stable_hash("m.py", source, "blob") + "\n"
    assert len(set(outputs.values())) == 1, outputs


_HOST = os.name


def _skip_module(*, before="", mark=f'pytest.mark.skipif(os.name == {_HOST!r}, reason="this host")', after=""):
    return ('"""Skip-mark fixture."""\nimport os\nimport pytest\n' + before + f"pytestmark = {mark}\n" + after
            + "def test_it():\n    assert True\n").encode()


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_a_whole_module_os_skip_leaves_the_file_out(newline):
    from dev.tools import test_graph_run
    raw = _skip_module().replace(b"\n", newline.encode())
    assert test_graph_run._excluded_on_platform(raw, frozenset())
    other = "posix" if _HOST == "nt" else "nt"
    off_host = _skip_module(mark=f'pytest.mark.skipif(os.name == {other!r}, reason="other host")')
    assert not test_graph_run._excluded_on_platform(off_host, frozenset())
    companion = _skip_module(mark=f'[pytest.mark.skipif(os.name == {_HOST!r}, reason="host"), pytest.mark.slow]')
    assert test_graph_run._excluded_on_platform(companion, frozenset({"slow"}))
    assert not test_graph_run._excluded_on_platform(companion, frozenset())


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
    from dev.tools import test_graph_run
    assert not test_graph_run._excluded_on_platform(_skip_module(**_DISPUTED[case]), frozenset())


def test_skipping_disabled_by_addopts_leaves_no_companion_check(tmp_path):
    from dev.tools import test_graph_run
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = "-p no:skipping"\n', encoding="utf-8")
    config = {"skip_plugin": "", "root": tmp_path, "pytest_config": "pyproject.toml", "programs": []}
    assert test_graph_run._platform_companions(config) is None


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
    _graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    _graph(graph_root, "run", "--files", TARGET)
    assert "1 test file(s) left out by this platform's skip mark" in _graph(graph_root, "status").stdout
    certify = _graph(graph_root, "certify", status=1)
    assert f"left out by this platform's skip mark: {SKIPPED}" in certify.stdout


def test_a_named_left_out_file_is_deselected_not_refused(graph_root):
    _commit_host_skipped_file(graph_root)
    _graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    named = _graph(graph_root, "run", "--files", SKIPPED, TARGET)
    assert "1 test file(s) deselected by this platform's skip mark" in named.stdout
    assert "ran 1 test file(s)" in named.stdout
    assert (graph_root / "target-ran").exists()


def test_a_canary_part_with_every_file_left_out_falls_back(graph_root):
    from dev.tools import test_graph, test_graph_run
    config = test_graph.load_config(graph_root / "dev/tools")
    mark = test_graph_run._mark_expr(config)
    applicable = {TARGET, NEIGHBOR}
    bare = test_graph_run._canary_batch("general canary", mark, {SKIPPED}, applicable, set(), None, config)
    assert bare.paths == []
    left = dict(config, ordinaryLeftOut=frozenset({SKIPPED}))
    fallback = test_graph_run._canary_batch("general canary", mark, {SKIPPED}, applicable, set(), None, left)
    assert fallback.paths == [NEIGHBOR]


def test_the_roster_decides_under_cross_platform(graph_root):
    _commit_host_skipped_file(graph_root)
    pyproject = graph_root / "pyproject.toml"
    pyproject.write_text(pyproject.read_text(encoding="utf-8") + "\n[tool.test_graph_roster]\n", encoding="utf-8")
    (graph_root / "dev/tools/test_graph_roster.py").write_text(
        "def files_for_host(root, host):\n"
        f"    return {{{SKIPPED!r}, {TARGET!r}, {CANARY!r}}}\n"
        "def release_only_paths(root):\n"
        "    return set()\n", encoding="utf-8")
    _commit_fixture(graph_root, "pyproject.toml", "dev/tools/test_graph_roster.py")
    _graph(graph_root, "run", "--cross-platform", "--files", CANARY)  # the canary admits this environment
    result = subprocess.run([sys.executable, "dev/tools/test_graph_run.py", "run", "--cross-platform",
                             "--files", SKIPPED], cwd=graph_root, capture_output=True, text=True, check=False)
    assert "deselected" not in result.stdout
    assert "ran 1 test file(s)" in result.stdout


_RECORD_RELEASE_CONFIG = """
import json, sys
sys.path.insert(0, 'dev/tools')
import test_graph_run as graph
seen = []


def recorder(real):
    def wrapped(*args, **kwargs):
        config = kwargs['config'] if 'config' in kwargs else args[-1]
        seen.append('ordinaryLeftOut' in config)
        return real(*args, **kwargs)
    return wrapped


for name in ('run_command', '_release_verdict', '_run_release_spot_check'):
    setattr(graph, name, recorder(getattr(graph, name)))
status = graph.main(sys.argv[1:])
print(json.dumps({'seen': seen, 'status': status}))
"""


def test_a_release_required_file_the_mark_leaves_out_is_still_a_gap(graph_root, monkeypatch):
    root = graph_root
    _commit_host_skipped_file(root)
    shutil.copyfile(ROOT / "tests/conftest.py", root / "tests/conftest.py")  # the release launch requires it
    support = (ROOT / "dev/tools/graph_release.py").read_text(encoding="utf-8")
    # A stand-in release candidate for this fixture only: its roster is the two files named below, and it
    # does not stand for a real release candidate. It is appended to the fixture's copy of graph_release.py.
    (root / "dev/tools/graph_release.py").write_text(support + f"""
def open_candidate(root):
    head, tree = _identity(root)
    host = dict(darwin='mac', linux='linux', win32='windows')[sys.platform]
    return Candidate(root, head, tree, host, platform.python_version(), frozenset({{{SKIPPED!r}, {TARGET!r}}}),
                     frozenset(), frozenset(), frozenset(), frozenset(), 40, lambda root, head: None)
""", encoding="utf-8")
    _git(root, "add", "dev", "tests")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Set up a release roster with a skipped file")
    monkeypatch.setenv("PYTHONPATH", str(ROOT))
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    with monkeypatch.context() as initial:
        initial.setenv("CAIRN_FULL_SUITE", "1")
        release = subprocess.run([sys.executable, "-c", _RECORD_RELEASE_CONFIG, "run", "--certification", "--full"],
                                 cwd=root, capture_output=True, text=True, check=False, timeout=600)
    recorded = json.loads(release.stdout.splitlines()[-1])
    assert recorded["seen"] and not any(recorded["seen"]), release.stdout + release.stderr
    assert recorded["status"] == 0, release.stdout + release.stderr  # the release run completes, skip included
    assert SKIPPED in (release.stdout + release.stderr).replace("\\", "/"), release.stdout + release.stderr
    # The release run ran the skipped file as a release file, so it is not green: still a gap.
    refusal = _graph(root, "run", "--release-spot-check", "--seed", "6", status=1)
    assert f"sampled {SKIPPED}" in refusal.stdout and "PASS" not in refusal.stdout
    assert "no sampled test call passed" in refusal.stderr


def _stub_bytes(runner):
    return json.dumps({"format": 99, "movedTo": runner._GRAPH_NAME}).encode()


def test_a_bad_graph_file_beside_a_stub_reads_as_an_empty_graph(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    (store / runner._BOARD_NAME).write_bytes(_stub_bytes(runner))
    for bad in (b"{not json", json.dumps({"format": 11}).encode()):
        (store / runner._GRAPH_NAME).write_bytes(bad)
        board = runner.read_board(store, pytest_hash, config=config, refuse_newer=True)
        assert board["seq"] == 0
        assert "newer tool code" not in runner._board_file_reason(store, config=config)


def test_status_text_on_old_name_only_graph_plus_stub_and_bad_graph_plus_stub_stores(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    good = json.dumps(runner._empty_board(pytest_hash) | {"seq": 1}).encode()
    assert "no graph file" in runner._board_file_reason(store, config=config)
    (store / runner._BOARD_NAME).write_bytes(good)
    assert runner._board_file_reason(store, config=config) == ""  # the old name is read when it is all there is
    (store / runner._GRAPH_NAME).write_bytes(good)
    (store / runner._BOARD_NAME).write_bytes(_stub_bytes(runner))
    assert runner._board_file_reason(store, config=config) == ""
    (store / runner._GRAPH_NAME).write_bytes(b"{not json")
    assert "cannot be read" in runner._board_file_reason(store, config=config)
    (store / runner._GRAPH_NAME).unlink()
    assert "no graph file" in runner._board_file_reason(store, config=config)  # a stub alone is not a graph
    (store / runner._BOARD_NAME).write_bytes(json.dumps({"format": 1000}).encode())
    assert "newer tool code (format 1000)" in runner._board_file_reason(store, config=config)


def test_a_write_on_an_old_name_only_store_keeps_the_token_and_leaves_a_stub(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    old = runner._empty_board(pytest_hash) | {"seq": 1}
    (store / runner._BOARD_NAME).write_text(json.dumps(old), encoding="utf-8")
    assert runner._results_exist(store)  # either name counts as a store with a graph
    launched = runner._launch_generation(runner.read_board(store, pytest_hash, config=config))
    assert launched == old["generation"]

    def change(board):
        assert runner._generation_refusal(launched, board) == ""  # not "replaced after launch"
        board["seq"] += 1

    assert runner.write_board(store, pytest_hash, change, io.StringIO(), config=config)
    written = json.loads((store / runner._GRAPH_NAME).read_text(encoding="utf-8"))
    assert written["generation"] == launched and written["seq"] == 2
    stub = json.loads((store / runner._BOARD_NAME).read_text(encoding="utf-8"))
    assert stub == {"format": 99, "movedTo": runner._GRAPH_NAME}
    assert stub["format"] > max(runner._READ_FORMATS) and stub["format"] > runner.FORMAT
    assert runner.read_board(store, pytest_hash, config=config, refuse_newer=True)["seq"] == 2
    assert runner.write_board(store, pytest_hash, lambda board: board.update(seq=3), io.StringIO(), config=config)
    assert (store / runner._BOARD_NAME).read_bytes() == _stub_bytes(runner)  # a later write keeps the stub


def test_a_platform_with_both_names_counts_once_against_the_file_limit(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    empty = json.dumps(_legacy_board(pytest_hash)).encode()
    own = runner._empty_board(pytest_hash)
    (store / runner._GRAPH_NAME).write_bytes(json.dumps(own).encode())
    for index in range(runner._MAX_PLATFORM_BOARDS - 1):
        (store / f"graph-p{index:02d}.json").write_bytes(empty)
        (store / f"board-p{index:02d}.json").write_bytes(
            json.dumps({"format": 99, "movedTo": f"graph-p{index:02d}.json"}).encode())
    assert runner._store_blob_references(store, store / runner._GRAPH_NAME, own) == set()
    (store / "board-extra.json").write_bytes(empty)  # one more platform, old name only: 17 in all
    assert runner._store_blob_references(store, store / runner._GRAPH_NAME, own) is None


def test_the_accepted_files_list_reads_either_name_and_refuses_both(graph_root):
    from dev.tools import test_graph, test_graph_run as runner

    config = test_graph.load_config(graph_root)
    line = f"* {TARGET} left out on purpose\n"
    new, old = graph_root / "tests/graph_accepted.txt", graph_root / "tests/board_accepted.txt"
    err = io.StringIO()
    assert runner._read_accepted(graph_root, config=config, err=err) == {} and err.getvalue() == ""
    old.write_text(line, encoding="utf-8")
    assert runner._read_accepted(graph_root, config=config, err=err) == {TARGET: "left out on purpose"}
    assert "rename tests/board_accepted.txt to tests/graph_accepted.txt" in err.getvalue()
    new.write_text(line, encoding="utf-8")
    with pytest.raises(ValueError, match="both tests/board_accepted.txt and tests/graph_accepted.txt"):
        runner._read_accepted(graph_root, config=config, err=io.StringIO())
    old.unlink()
    quiet = io.StringIO()
    assert runner._read_accepted(graph_root, config=config, err=quiet) == {TARGET: "left out on purpose"}
    assert quiet.getvalue() == ""
    new.write_text("* nowhere/test_x.py reason\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 1"):  # the same checks on the new name
        runner._read_accepted(graph_root, config=config, err=io.StringIO())


def test_a_stub_alone_is_skipped_by_pruning_and_is_not_a_store_and_a_fresh_store_gets_none(graph_root):
    runner, config, store, pytest_hash = _lock_fixture(graph_root)
    own = runner._empty_board(pytest_hash)
    (store / "board-gone.json").write_bytes(json.dumps({"format": 99, "movedTo": "graph-gone.json"}).encode())
    assert runner._store_blob_references(store, store / runner._GRAPH_NAME, own) == set()  # not None: no pruning refusal
    (store / runner._BOARD_NAME).write_bytes(_stub_bytes(runner))
    assert not runner._results_exist(store)  # a leftover stub lets the old-folder import run
    (store / runner._BOARD_NAME).unlink()
    assert runner.write_board(store, pytest_hash, lambda board: board.update(seq=1), io.StringIO(), config=config)
    assert not (store / runner._BOARD_NAME).exists()  # a fresh store gets no stub
