"""Public command-line contract for Cairn's package-free test graph.

Guards:
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.store.find_store
- dev.tools._test_graph.core.run.run_command
- dev.tools._test_graph.core.release.run_release
- dev.tools._test_graph.core.release.open_candidate
- dev.tools._test_graph.core.release.skip_gap
- dev.tools._test_graph.languages.python.plugin.pytest_collection_finish
- dev.tools._test_graph.languages.python.plugin.pytest_collection_modifyitems
- dev/tools/test_graph.py
- dev.tools._test_graph.core.release.run_release_spot_check
- dev.tools.remote.main
- dev.tools._test_graph.core.environment.plugin_batches
- dev.tools._test_graph.languages.python.plugin.pytest_addoption
- dev.tools._test_graph.core.run.fold_plugin
- dev.tools._test_graph.core.run.release_config
- dev.tools._test_graph.core.run.release_fingerprint
- dev.tools._test_graph.core.run.launch_plugin
- dev.tools._test_graph.languages.python.plugin.pytest_load_initial_conftests
- dev.tools._test_graph.languages.python.plugin.pytest_cmdline_main
- dev.tools._test_graph.languages.python.runner.start_pytest
- dev.tools._test_graph.core.initialize.init_table
- tests/conftest.py::pytest_cmdline_main
- tests/conftest.py::_refuse_parallel_strict_run

Whole-file guard reasons:
dev/tools/test_graph.py — program
"""

import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import pytest

from tests._graph_fixture import _commit_fixture, _git
from tests._graph_started import graph_started_args
from tests._repo_root import repository_root


ROOT = repository_root(Path(__file__))
CANARY = "tests/unit/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"
FAILURE = "tests/test_failure.py"
PARALLEL = "tests/test_parallel_cases.py"


def _set_routine_limit(root, limit):
    """Write the table's routine run-file limit (the graph table, not a test helper, now holds it)."""
    path = root / "pyproject.toml"
    text = re.sub(r"^routine_run_file_threshold = .*\n", "", path.read_text(encoding="utf-8"), flags=re.M)
    path.write_text(text.replace("broad_folders = []", f"broad_folders = []\nroutine_run_file_threshold = {limit}", 1),
                    encoding="utf-8")


def _copy_graph_tools(root):
    """Copy the one command, its package, the session kernel, the Git reader, the pytest plugin and the root helper into a fixture's dev/tools."""
    for name in ("test_graph.py", "tool_startup.py"):
        shutil.copyfile(ROOT / "dev/tools" / name, root / "dev/tools" / name)
    (root / "AGENTS.md").touch()  # the tool folder is a known Cairn place only under a project root
    for package in ("_bounded", "_test_graph", "_source_analysis", "_session", "_git_read"):
        shutil.copytree(ROOT / "dev/tools" / package, root / "dev/tools" / package,
                        ignore=shutil.ignore_patterns("__pycache__"))


def _test_graph(root, *args, status=0, timeout=120):
    result = subprocess.run([sys.executable, "dev/tools/test_graph.py", *args], cwd=root,
                            capture_output=True, text=True, timeout=timeout, check=False)
    assert result.returncode == status, result.stdout + result.stderr
    return result


def _test_body(marker, outcome, guard="dev/component.py"):
    return (
        f'"""A fixture test.\n\nGuards:\n- {guard}\n"""\n'
        'from os import environ\nfrom pathlib import Path\nfrom dev.component import result\n\n'
        'def test_result():\n'
        f'    (Path(environ["GRAPH_FIXTURE_SIGNALS"]) / {marker!r}).touch()\n'
        f'    assert result() == {outcome}\n'
    )


def _through_caller(body):
    """Make a fixture test use and guard ``dev.caller.other``, a direct user of dev/component.py, so a failure spreads to it."""
    return body.replace("- dev/component.py\n", "- dev.caller.other\n").replace(
        "from dev.component import result", "from dev.caller import other as result")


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
    settings = tomllib.loads(config)["tool"]["test_graph"]
    for row in settings["roots"]:
        directory = tmp_path / row["path"]
        if not directory.exists():
            directory.mkdir(parents=True)
            (directory / ".keep").touch()
    for name in settings["root_files"]:
        (tmp_path / name).touch()
    (tmp_path / "pyproject.toml").write_text(config, encoding="utf-8")
    (tmp_path / "dev/component.py").write_bytes(b"def result():\n    return 1\n")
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
    status = _test_graph(root, "status", status=1).stdout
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
    status = _test_graph(root, "status", status=1).stdout
    folders = {line.split()[0]: line.split()[2] for line in status.splitlines() if line.startswith("tests/")}
    assert folders == {"tests/": "1", "tests/canary/": "1"}


def test_two_worker_run_requires_complete_worker_collections_and_records_outcomes(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    root = graph_root
    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    result = _test_graph(root, "run", "-n", "2", "--files", CANARY, PARALLEL, status=1)
    assert PARALLEL in result.stdout + result.stderr
    assert (root / "teardown-ran").is_file()
    status = _test_graph(root, "status", status=1).stdout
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
    status = _test_graph(graph_root, "status", status=1).stdout
    assert "test_target.py:" not in status


@pytest.mark.parametrize("addopts, workers", [
    ("-n 2", None),
    ("", 2),
    ("outside", None),
], ids=["configured-workers", "missing-plugin", "extra-target"])
def test_pytest_refuses_an_unrequested_launch_before_setup(graph_root, monkeypatch, capfd, addopts, workers):
    from dev.tools._test_graph.core import config
    from dev.tools._test_graph.languages.python import runner

    if addopts != "outside":
        pytest.importorskip("xdist")
    if addopts == "-n 2":
        monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    with (graph_root / "pyproject.toml").open("a", encoding="utf-8") as handle:
        handle.write(f'\n[tool.pytest.ini_options]\naddopts = "{addopts}"\n')
    (graph_root / "outside").mkdir()
    for folder in ("tests", "outside"):
        (graph_root / folder / "conftest.py").write_text(
            'from pathlib import Path\nPath("setup-ran").touch()\n', encoding="utf-8")
    code, _ = runner.start_pytest(graph_root, [CANARY, TARGET], workers,
                                  config=config.load_config(graph_root / "dev/tools"))
    assert code == 4
    if workers:
        assert "pytest-xdist" in capfd.readouterr().err
    assert not (graph_root / "setup-ran").exists()
    assert not (graph_root / "canary-ran").exists() and not (graph_root / "target-ran").exists()
    assert not (graph_root / ".git/test-graph").exists()


@pytest.mark.parametrize("mode", [("-n", "2"), ("--looponfail",), ()],
                         ids=["workers", "looponfail", "serial"])
def test_strict_release_refuses_parallel_start_before_collection(mode, tmp_path):
    plugins = []
    if mode:
        pytest.importorskip("xdist")
        plugins += ["-p", "xdist.plugin"]
    if mode == ("--looponfail",):
        pytest.importorskip("xdist.looponfail")
        plugins += ["-p", "xdist.looponfail"]
    suite = tmp_path / "tests"
    suite.mkdir()
    shutil.copyfile(ROOT / "tests/conftest.py", suite / "conftest.py")
    (suite / "test_fixture.py").write_text(
        "from pathlib import Path\n\n"
        "Path('collection-ran').touch()\n\n"
        "def test_fixture():\n"
        "    Path('body-ran').touch()\n", encoding="utf-8")
    env = dict(os.environ)
    for key in ("CAIRN_APPROVED_TEST_FILES", "CAIRN_GRAPH_LAUNCH_REQUEST",
                "PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        env.pop(key, None)
    env.update({"CAIRN_RELEASE_GATE_ACTIVE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    result = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *plugins,
         *mode, *graph_started_args(tmp_path), "tests/test_fixture.py"],
        cwd=tmp_path, env=env, capture_output=True, text=True, check=False, timeout=30)
    assert result.returncode == (4 if mode else 0), result.stdout + result.stderr
    assert (tmp_path / "collection-ran").is_file() is (not mode)
    assert (tmp_path / "body-ran").is_file() is (not mode)
    if mode:
        assert "xdist" in result.stderr and "Traceback" not in result.stderr


def test_release_reuses_ordinary_results_and_spot_checks_the_release_only_file(graph_root, monkeypatch):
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
    for path in (PARALLEL, FAILURE):
        (root / path).unlink()
    order = signals / "order"
    (root / release_file).write_text(
        "from pathlib import Path\n"
        f"def note(case):\n    with Path({str(order)!r}).open('a') as log:\n"
        "        print(case, file=log)\n"
        "def test_first():\n    note('first')\n"
        "def test_second():\n    note('second')\n", encoding="utf-8")
    with (root / "pyproject.toml").open("a", encoding="utf-8") as config:
        config.write("""
[tool.test_graph_roster]
no_skip_tiers = ["security"]
must_pass = { mac = ["tests/test_target.py"], linux = ["tests/test_target.py"], windows = ["tests/test_target.py"] }
system_independent = []

[[tool.test_graph_roster.tiers]]
name = "security"
patterns = ["test_neighbor"]

[[tool.test_graph_roster.tiers]]
name = "general"
patterns = ["test_canary", "test_target", "test_release_gate"]

[[tool.test_graph_roster.release_only]]
hosts = ["mac", "linux", "windows"]
reason = "fixture release machinery"
patterns = ["test_release_gate"]
""")
    _commit_fixture(root, "tests", "pyproject.toml")
    _test_graph(root, "run", "--files", CANARY, TARGET, NEIGHBOR)
    store = root / f".git/test-graph/graph-{sys.platform}.json"
    assert store.is_file()
    assert not (root / ".git/test-graph/blobs").exists()
    assert not (root / ".git/promise-board-4").exists()
    assert not order.exists()
    (signals / "target-ran").unlink()
    (signals / "canary-ran").unlink()

    first = _test_graph(root, "run", "--release", timeout=480 if os.name == "nt" else 300).stdout
    assert release_file in first
    assert not (signals / "target-ran").exists() and not (signals / "canary-ran").exists()
    assert order.read_text().splitlines() == ["first", "second"]
    assert f"skip {other_node}: {native_reason}" in first
    saved = json.loads(store.read_text(encoding="utf-8"))["files"][NEIGHBOR]["pass"][-1]["skips"]
    assert saved == {other_node: {"outcome": "skipped", "phase": "setup", "reason": native_reason,
                                  "source": {"kind": "mark"}}}

    # Seed 1 draws the release-only file from the four green files and reverses its two cases.
    order.unlink()
    before = store.read_bytes()
    spot = _test_graph(root, "run", "--release-spot-check", "--seed", "1", timeout=240 if os.name == "nt" else 120)
    assert release_file in spot.stdout
    assert order.read_text().splitlines() == ["second", "first"]
    assert store.read_bytes() == before


def test_release_preflight_refuses_untracked_code_before_imports(graph_root):
    assert not (graph_root / "dev/release").exists()
    assert not (graph_root / "tests/security_manifest.json").exists()
    clean = subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "run", "--release"],
                           cwd=graph_root, capture_output=True, text=True,
                           timeout=150 if os.name == "nt" else 45, check=False)
    assert clean.returncode == 1, clean.stdout + clean.stderr
    assert "gap" in clean.stdout.lower(), clean.stdout + clean.stderr
    extra = graph_root / "dev/release/__init__.py"
    extra.parent.mkdir(exist_ok=True)
    extra.write_text('raise RuntimeError("untracked initialization ran")\n', encoding="utf-8")
    result = subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "run", "--release"],
                            cwd=graph_root, capture_output=True, text=True, timeout=15, check=False)
    assert result.returncode == 2
    assert 'untracked initialization ran' not in result.stdout + result.stderr
    assert extra.read_text(encoding="utf-8") == 'raise RuntimeError("untracked initialization ran")\n'


LIVE = "tests/test_zz_live.py"


def _live_body(wait_for=(), end="pass"):
    """A test that, while the file ``graph-live`` exists, waits for per-file saves and may end pytest at once."""
    return (
        '"""Waits for earlier per-file saves when the run asks it to.\n\nGuards:\n- dev/component.py\n"""\n'
        'import json, os, sys, time\nfrom pathlib import Path\nfrom dev.component import result\n\n'
        'def test_live():\n'
        '    signals = Path(os.environ["GRAPH_FIXTURE_SIGNALS"])\n'
        '    if (signals / "graph-live").exists():\n'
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
    _test_graph(root, "run", "--files", CANARY)

    (root / LIVE).write_text(_live_body([TARGET], end="exit"), encoding="utf-8")
    _commit_fixture(root, LIVE)
    _test_graph(root, "run", "--files", TARGET, LIVE, status=4)
    status = _test_graph(root, "status", status=1).stdout
    assert "test_target.py:" not in status and "test_zz_live.py: stale" in status


def test_two_workers_save_a_green_file_while_a_later_one_runs(graph_root, monkeypatch):
    pytest.importorskip("xdist")

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    root = graph_root
    (root / LIVE).write_text(_live_body([TARGET, NEIGHBOR]), encoding="utf-8")
    _commit_fixture(root, LIVE)
    _test_graph(root, "run", "--files", CANARY)
    (root / "graph-live").touch()
    _test_graph(root, "run", "-n", "2", "--files", TARGET, NEIGHBOR, LIVE)
    store = root / f".git/test-graph/graph-{sys.platform}.json"
    recorded = json.loads(store.read_text(encoding="utf-8"))["files"]
    assert all(recorded[path]["pass"] for path in (TARGET, NEIGHBOR, LIVE))


def test_a_resumed_run_saves_one_file_after_another(graph_root):
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import run as graph_run

    root = graph_root
    first, second = "tests/test_resume_a.py", "tests/test_resume_b.py"
    _set_routine_limit(root, 1)
    (root / "dev/caller.py").write_text(
        "from dev.component import result\n\ndef other():\n    return result()\n", encoding="utf-8")
    for path, body in ((first, _live_body()), (second, _live_body([first])), (LIVE, _live_body([first, second], "exit"))):
        (root / path).write_text(_through_caller(body), encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test", "commit", "-qm", "Live files")
    everything = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL, first, second, LIVE])
    _test_graph(root, "run", "--maintainer-approved", str(len(everything)), "--files", *everything, status=1)
    (root / FAILURE).write_text(_test_body("failure-ran", 3, "dev.component.result"), encoding="utf-8")
    _commit_fixture(root, FAILURE)
    stopped = _test_graph(root, "run", "--files", *everything, status=4)
    assert "--resume" in stopped.stderr and "--files" in stopped.stderr
    recipe = runner.find_store(root) / graph_run._PENDING_NAME
    assert recipe.is_file()

    (root / "graph-live").touch()
    preview = _test_graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    count = preview.split("resume: spread; ", 1)[1].split(" ", 1)[0]
    _test_graph(root, "run", "--resume", "--maintainer-approved", count, "--files", *everything, status=4)
    status = _test_graph(root, "status", status=1).stdout
    assert "test_resume_a.py:" not in status and "test_resume_b.py:" not in status
    assert recipe.is_file()
    after = _test_graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    assert "resume: spread; " in after and first not in after and second not in after


def test_run_keeps_only_applicable_private_checkout_results(graph_root, tmp_path, monkeypatch):
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, run as graph_run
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
    config = graph_config.load_config(caller / "dev/tools")
    start_pytest = python_runner.start_pytest
    acquired = []

    def run_with_edit(checkout, paths, *args, **kwargs):
        acquired.append(checkout)
        assert checkout not in (caller, graph_root)
        assert runner.find_store(checkout) == runner.find_store(caller)
        (caller / source).write_text("during", encoding="utf-8")
        code, report = start_pytest(checkout, paths, *args, **kwargs)
        assert code == 0  # the target read the starting bytes while the caller was edited
        return code, report

    monkeypatch.setattr(python_runner, "start_pytest", run_with_edit)
    err = io.StringIO()
    try:
        status = graph_run.run_ordinary(caller, False, None, io.StringIO(), err,
                                      config=config, named=[TARGET, NEIGHBOR])
        assert status == 0, err.getvalue()
        preview = _test_graph(caller, "run", "--preview", "--files", TARGET, NEIGHBOR).stdout
        assert TARGET in preview and NEIGHBOR not in preview, preview
        assert len(acquired) == 1 and not acquired[0].exists()
    finally:
        _git(graph_root, "worktree", "remove", "--force", str(caller))
