"""Public command-line contract for Cairn's package-free test graph.

Guards:
- dev.tools._test_graph.core.config.settings_hash
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.run._save_run
- dev.tools._test_graph.core.store.find_store
- dev.tools._test_graph.core.run.run_command
- dev.tools._test_graph.core.store.write_board
- dev.tools._test_graph.core.store._writer_lock
- dev.tools._test_graph.core.release.run_release
- dev.tools._test_graph.core.release.open_candidate
- dev.tools._test_graph.core.release.skip_gap
- dev.tools._test_graph.languages.python.plugin.pytest_addoption
- dev.tools._test_graph.languages.python.plugin.pytest_collection_finish
- dev.tools._test_graph.languages.python.plugin.pytest_collection_modifyitems
- dev/tools/test_graph.py
- dev.tools._test_graph.core.release._release_verdict
- dev.tools._test_graph.core.release.run_release_spot_check
- dev.tools.remote.main
- dev.tools._test_graph.core.environment.plugin_batches
- dev.tools._test_graph.core.run.roster_module
- dev.tools._test_graph.core.run.platform_files
- dev.tools._test_graph.core.run.host_roster
- dev.tools._test_graph.core.run.release_only_files
- dev.tools._test_graph.core.run.launch_plugin
- dev.tools._test_graph.core.run.fold_plugin
- dev.tools._test_graph.core.run.release_config
- dev.tools._test_graph.core.run.release_fingerprint
- dev.tools._test_graph.core.run.log_run

Whole-file guard reasons:
dev/tools/test_graph.py — program
"""

import base64
import hashlib
import io
import json
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile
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
    for directory in ("install", "release", "bootstrap", "examples", "docs", "templates"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / ".keep").touch()
    for name in ("AGENTS.md", "CHANGELOG.md", "CLAUDE.md", "CONTRIBUTING.md",
                 "NOTICE.md", "OPERATOR.md", "README.md", "SECURITY.md"):
        (tmp_path / name).touch()
    (tmp_path / "pyproject.toml").write_text(config, encoding="utf-8")
    # Bytes, not text: text mode writes CRLF on Windows, and the line-ending cases need an LF commit.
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


@pytest.mark.parametrize("mode", [("-n", "2"), ("--looponfail",)], ids=["workers", "looponfail"])
def test_strict_release_refuses_parallel_start_before_collection(mode, tmp_path):
    pytest.importorskip("xdist")
    if mode == ("--looponfail",):
        pytest.importorskip("xdist.looponfail")
    env = dict(os.environ)
    env["CAIRN_RELEASE_GATE_ACTIVE"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([str(tmp_path), *filter(None, [env.get("PYTHONPATH")])])
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", *mode, *graph_started_args(tmp_path),
         f"{Path(__file__).relative_to(ROOT).as_posix()}"
         "::test_named_runs_reuse_passes_and_leave_gaps_not_green"],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False, timeout=30)
    assert result.returncode == 4
    assert "strict release/native evidence does not support xdist workers" in result.stderr


def test_save_run_refuses_a_replaced_graph_whose_sequence_has_climbed(graph_root):
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, run as graph_run, trees

    root = graph_root
    _test_graph(root, "run", "--files", CANARY, TARGET)
    config = graph_config.load_config(root)
    ordinary = dict(config, ordinaryNewEnvironment=False, ordinaryPlatform=graph_run.host_roster(root),
                    ordinaryReleaseOnly=graph_run.release_only_files(root), ordinaryStrict=False)
    options = {"retry": False, "spot": None, "seed": None, "workers": None}
    plan, _status = graph_run._prepare_run(root, False, options, False, io.StringIO(), io.StringIO(), ordinary,
                                        named=[TARGET])
    assert plan is not None and plan.board["seq"] > 0
    launched = graph_run._launch_generation(plan.board)
    assert launched
    store = runner.find_store(root)
    path = store / runner.GRAPH_NAME
    rebuilt = json.loads(path.read_text(encoding="utf-8"))
    rebuilt.update(generation="f" * 32, seq=plan.board["seq"] + 5)  # deleted and rebuilt: new token, higher sequence
    path.write_text(json.dumps(rebuilt), encoding="utf-8")
    before = path.read_bytes()
    err = io.StringIO()
    saved, _installed = graph_run._save_run(
        root, plan, {TARGET: _pass_result()}, None, {TARGET}, {TARGET}, io.StringIO(), err, ordinary,
        cutoffs={TARGET: plan.board["seq"]}, acquisition=root,
        commit=trees.verify_revision(root, "HEAD"))
    assert not saved and "replaced" in err.getvalue()
    assert path.read_bytes() == before  # nothing was written


def _install_fixture_release(root, files, *, marked=(), limit):
    """Narrow this fixture's candidate after the real committed checkout is verified."""
    support = root / "dev/tools/_test_graph/core/release.py"
    with support.open("a", encoding="utf-8") as stream:
        stream.write(f"""
_real_open_candidate = open_candidate

def open_candidate(root):
    from dataclasses import replace
    candidate = _real_open_candidate(root)
    marks = _candidate_marks(candidate.exact_tree, {list(marked)!r}, candidate.config)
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

    def release_check(status):
        return subprocess.run([sys.executable, "-B", "dev/tools/test_graph.py", "run", "--release"], cwd=root,
                              capture_output=True, text=True, timeout=300, check=False,
                              env={**os.environ, "PYTHONPATH": str(ROOT)}), status

    def verdict(status):
        result, wanted = release_check(status)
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


@pytest.mark.skipif(sys.version_info[:2] != (3, 13), reason="release checks use Python 3.13")
def test_release_spot_check_runs_only_the_rounded_seeded_sample(graph_root, monkeypatch):
    root = graph_root
    signals = root.parent / f"{root.name}-signals"  # outside the checkout, which the release check requires exact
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
    # The Windows fixture starts real Git workers for each release check.
    # Limit the outer wait separately from the runner's own timeouts.
    assert f"running 1 stale release-only file(s):\n  {selected[0]}" in _test_graph(
        root, "run", "--release", timeout=480 if os.name == "nt" else 240).stdout
    store = next((root / ".git").glob("test-graph/graph-*.json"))
    before = store.read_bytes()
    order_log.write_text("", encoding="utf-8")

    expected_order = [f"{path}::{case}" for path in selected for case in ("test_first", "test_second")]
    random.Random(seed).shuffle(expected_order)
    args = ("run", "--release-spot-check", "--seed", str(seed))
    spot_timeout = 240 if os.name == "nt" else 120
    run = _test_graph(root, *args, timeout=spot_timeout)
    assert "seed 6" in run.stdout and "PASS (2 files)" in run.stdout and f"sampled {selected[0]}" in run.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order
    assert store.read_bytes() == before

    board = json.loads(before)
    board["files"].pop(selected[1])
    store.write_text(json.dumps(board), encoding="utf-8")
    refusal = _test_graph(root, *args, status=1, timeout=spot_timeout)
    assert "release gaps" in refusal.stderr and "PASS" not in refusal.stdout
    assert order_log.read_text(encoding="utf-8").splitlines() == expected_order
    store.write_bytes(before)

    fail_flag.touch()  # a sampled file fails without changing its inputs
    failed = _test_graph(root, *args, status=1, timeout=spot_timeout)
    assert f"FAIL {selected[0]}" in failed.stdout and "release spot check: FAIL" in failed.stdout
    assert store.read_bytes() == before


def test_release_preflight_refuses_untracked_code_before_imports(graph_root):
    assert not (graph_root / "dev/release").exists()
    assert not (graph_root / "tests/security_manifest.py").exists()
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
    assert 'checkout has missing or extra paths' in result.stderr
    assert 'untracked initialization ran' not in result.stdout + result.stderr


def test_named_runs_reuse_passes_and_leave_gaps_not_green(graph_root, monkeypatch):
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
    report = _test_graph(root, "status", status=1).stdout
    cert = report.partition("\nstatus: ")[2]  # the verdict part, after the per-file report
    partial = [int(line.partition(":")[2]) for line in cert.splitlines() if line.startswith("partial tests:")]
    assert partial == [0]
    assert any(FAILURE in line and "failed" in line for line in cert.splitlines())
    assert any(NEIGHBOR in line and "no record" in line for line in cert.splitlines())
    assert TARGET not in cert
    status = report.splitlines()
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
    before = _test_graph(root, "status", status=1).stdout
    assert 'tests/  green 1' in before and name not in before, before
    history.write_text('def result():\n    return 1\n', encoding="utf-8")
    after = _test_graph(root, "status", status=1).stdout
    assert f'{name}: stale' in after, after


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
    whole = "tests/test_session_template.py"
    for file, guard in ((NEIGHBOR, "templates/skills/_lib/"), (PARALLEL, "templates/undeclared.py"), (whole, template)):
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
    assert set(_test_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, whole}
    source.write_bytes(original.replace(b"Return the session result.", b"Return the session status."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {NEIGHBOR, whole}
    source.write_bytes(original)

    data.write_text('{"enabled": false}\n', encoding="utf-8")
    undeclared.write_text("VALUE = 2\n", encoding="utf-8")
    guide.write_bytes(guidance.replace(b"Example.", b"First uncommitted example."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, PARALLEL}
    _commit_fixture(root, "templates")
    _test_graph(root, "run", "--files", CANARY, TARGET)
    guide.write_bytes(guidance.replace(b"Example.", b"Second uncommitted example."))
    status = _test_graph(root, "status", status=1).stdout
    assert "test_target.py: stale" in status  # the guide it guards whole was edited

    guide.write_bytes(guidance.replace(b"Starts enabled.", b"Starts disabled."))
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET}

    source.unlink()
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET, NEIGHBOR, whole}
    source.write_bytes(original)

    guide.write_bytes(b"\xff")
    assert set(_test_graph(root, "select").stdout.splitlines()) == {TARGET}
    _commit_fixture(root, "templates/policy.md")
    (root / "fail-guide").touch()
    _test_graph(root, "run", "--files", TARGET, status=1)
    (root / "fail-guide").unlink()
    assert "test_target.py: failed" not in _test_graph(root, "status", status=1).stdout  # an unreadable guide never matches a key
    guide.write_bytes(guidance)
    assert "test_target.py: stale" in _test_graph(root, "status", status=1).stdout  # a failure at other contents is not live

    unguarded_guide.write_bytes(b"\xff")
    required = {TARGET, NEIGHBOR, PARALLEL, FAILURE, CANARY, whole}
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


def test_clerical_settings_keep_the_environment_and_result_settings_do_not(graph_root):
    from dev.tools._test_graph.core import config as graph_config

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
    renamed = {**table, 'plugins': {**table['plugins'], 'python': {**table['plugins']['python'], 'pytest_config': 'pytest.toml'}}}
    assert graph_config.settings_hash(renamed) != graph_config.settings_hash(table)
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
    assert "test_target.py: stale" in _test_graph(root, "status", status=1).stdout

    (root / TARGET).write_text(_test_body("target-ran", 1), encoding="utf-8")
    (root / LIVE).write_text(_live_body([TARGET], end="exit"), encoding="utf-8")
    _commit_fixture(root, TARGET, LIVE)
    crashed = _test_graph(root, "run", "--files", TARGET, LIVE, status=4)
    assert "kept: 1 test file(s) saved green as they finished" in crashed.stderr
    status = _test_graph(root, "status", status=1).stdout
    assert "test_target.py:" not in status and "test_zz_live.py: stale" in status


def test_two_workers_save_a_green_file_while_a_later_one_runs(graph_root, monkeypatch):
    pytest.importorskip("xdist")
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, keys as graph_keys, trees

    monkeypatch.delenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", raising=False)
    root = graph_root
    (root / LIVE).write_text(_live_body([TARGET, NEIGHBOR]), encoding="utf-8")
    _commit_fixture(root, LIVE)
    _test_graph(root, "run", "--files", CANARY)
    (root / "graph-live").touch()
    result = _test_graph(root, "run", "-n", "2", "--files", TARGET, NEIGHBOR, LIVE)
    assert "per-file saving stopped" not in result.stderr and "ran 3 test file(s): 3 passed" in result.stdout

    # A failure the end of a run records for a file saved green earlier replaces that pass.
    config = graph_config.load_config(root / "dev/tools")
    tree, ids = trees.read_worktree(root, config)
    keys = graph_keys.result_keys(tree, ids, config)
    assert runner.write_board(runner.find_store(root), lambda board: runner.merge_run(
        board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0.0}}, "end of run"), config=config)
    assert "test_target.py: failed" in _test_graph(root, "status", status=1).stdout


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
    assert "and the original --files list" in stopped.stderr
    recipe = runner.find_store(root) / graph_run._PENDING_NAME
    assert recipe.is_file()

    (root / "graph-live").touch()
    preview = _test_graph(root, "run", "--resume", "--preview", "--files", *everything).stdout
    count = preview.split("resume: spread; ", 1)[1].split(" ", 1)[0]
    crashed = _test_graph(root, "run", "--resume", "--maintainer-approved", count, "--files", *everything, status=4)
    assert "kept: 2 test file(s) saved green as they finished" in crashed.stderr
    status = _test_graph(root, "status", status=1).stdout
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
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, run as graph_run

    names = sorted([CANARY, TARGET, NEIGHBOR, FAILURE, PARALLEL])
    (graph_root / "dev/caller.py").write_text(
        "from dev.component import result\n\ndef other():\n    return result()\n", encoding="utf-8")
    for path in (CANARY, NEIGHBOR, FAILURE, PARALLEL):
        marker = "neighbor-ran" if path == NEIGHBOR else "fixture-ran"
        (graph_root / path).write_text(_through_caller(_test_body(marker, 1)), encoding="utf-8")
    _set_routine_limit(graph_root, 1)
    _git(graph_root, "add", "dev/caller.py", "tests", "pyproject.toml")
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add a direct caller")
    _test_graph(graph_root, "run", "--maintainer-approved", "5", "--files", *names)
    store = runner.find_store(graph_root)
    (graph_root / "neighbor-ran").unlink()
    (graph_root / TARGET).write_text(_test_body("target-ran", 2, "dev.component.result"), encoding="utf-8")
    _commit_fixture(graph_root, TARGET)
    pending = _test_graph(graph_root, "run", "--files", *names, status=4)
    assert "resume with --resume --maintainer-approved 5 and the original --files list" in pending.stderr
    recipe = store / graph_run._PENDING_NAME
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
    board_path = store / runner.GRAPH_NAME

    def check_publication(source, destination):
        if Path(destination) == board_path:
            assert not recipe.exists()
        return replace(source, destination)

    config = graph_config.load_config(graph_root / "dev/tools")
    monkeypatch.setattr(runner.os, "replace", check_publication)
    assert graph_run.run_ordinary(graph_root, False, None, io.StringIO(), io.StringIO(),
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


def test_a_committed_runner_edit_adds_and_runs_the_canaries_with_no_flag(graph_root):
    launch = graph_root / "dev/tools/_test_graph/languages/launch.py"
    _test_graph(graph_root, "run", "--files", CANARY)
    (graph_root / "canary-ran").unlink()
    launch.write_text(launch.read_text(encoding="utf-8") + "\n# edited\n", encoding="utf-8")
    _commit_fixture(graph_root, "dev/tools/_test_graph/languages/launch.py")
    result = _test_graph(graph_root, "run", "--files", TARGET)
    assert "environment accepted" in result.stdout
    assert (graph_root / "canary-ran").is_file() and (graph_root / "target-ran").is_file()

    (graph_root / "canary-ran").unlink()
    (graph_root / "target-ran").unlink()
    launch.write_text(launch.read_text(encoding="utf-8") + "# edited again\n", encoding="utf-8")
    (graph_root / CANARY).write_text(_test_body("canary-ran", 2), encoding="utf-8")
    _commit_fixture(graph_root, "dev/tools/_test_graph/languages/launch.py", CANARY)
    failed = _test_graph(graph_root, "run", "--files", NEIGHBOR, status=4)
    assert "environment not accepted" in failed.stderr
    assert (graph_root / "canary-ran").is_file() and not (graph_root / "neighbor-ran").exists()


@pytest.mark.parametrize("edit, due", [
    ("revert", set()),
    ("data", {TARGET}),
    ("test", {TARGET}),
    ("implementation", set()),
    ("environment", {TARGET, NEIGHBOR}),
])
def test_run_keeps_only_applicable_private_checkout_results(graph_root, tmp_path, monkeypatch, edit, due):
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
        status = graph_run.run_ordinary(caller, False, None, io.StringIO(), err,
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

    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, keys as graph_keys, run as graph_run, trees
    from dev.tools._test_graph.languages.python import runner as python_runner

    _test_graph(graph_root, "run", "--files", CANARY, TARGET)
    config = graph_config.load_config(graph_root / "dev/tools")
    original = python_runner.start_pytest
    store = runner.find_store(graph_root)
    initial_tree, initial_ids = trees.read_worktree(graph_root, config)
    initial_keys = graph_keys.result_keys(initial_tree, initial_ids, config)

    def seed_other_results(board):
        skipped = {"outcome": "skip", "skipped": 1, "seconds": 0}
        runner.merge_run(board, initial_keys, "", dict.fromkeys((NEIGHBOR, FAILURE, PARALLEL), skipped), "fixture")

    assert runner.write_board(store, seed_other_results, config=config)

    def start_with_concurrent_failure(root, paths, *args, **kwargs):
        report = original(root, paths, *args, **kwargs)
        assert paths == [TARGET]
        tree, ids = trees.read_worktree(root, config)
        keys = graph_keys.result_keys(tree, ids, config)

        def add_failure(board):
            runner.merge_run(board, keys, "", {TARGET: {"outcome": "fail", "skipped": 0, "seconds": 0}},
                             "other writer")

        assert runner.write_board(store, add_failure, config=config)
        return report

    monkeypatch.setattr(python_runner, "start_pytest", start_with_concurrent_failure)
    err = io.StringIO()
    status = graph_run.run_ordinary(graph_root, False, None, io.StringIO(), err,
                                  spot=1, seed=1, config=config)
    assert status == 0
    status_text = _test_graph(graph_root, "status", status=1).stdout
    assert "test_target.py: failed" in status_text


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
    from dev.tools._test_graph.core import trees

    digest = trees.blob_digest(len(raw))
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
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config, run as graph_run

    config = graph_config.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
    blobs = store / "blobs"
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
        candidate = SimpleNamespace(identities={}, verify=lambda: None, origin=lambda fingerprint: "fixture", host="mac",
                                    files=frozenset({CANARY, TARGET}), batch_limit=10)
        with pytest.raises(ValueError, match="simulated merge failure"):
            graph_run.run_command(graph_root, io.StringIO(), io.StringIO(), config=config, named=[CANARY, TARGET],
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
                if Path(target).name == runner.GRAPH_NAME:
                    raise OSError("simulated replace refusal")
                replace(source, target)

            monkeypatch.setattr(os, "replace", refuse)
        err = io.StringIO()
        call = lambda: runner.write_board(  # noqa: E731
            store, change, err, config=config,
            prepare=prepare if case == "prepare-raises" else None)
        if case == "change-raises-valueerror":
            with pytest.raises(ValueError, match="simulated change failure"):
                call()
        elif case == "prepare-raises":
            with pytest.raises(RuntimeError, match="simulated prepare failure"):
                call()
        else:
            assert call() is False and "nothing recorded" in err.getvalue()
    assert not (store / runner.GRAPH_NAME).exists()
    assert [path.name for path in blobs.iterdir()] == [_blob_of(kept)]


def _lock_fixture(graph_root):
    from dev.tools._test_graph.core import store as runner
    from dev.tools._test_graph.core import config as graph_config

    config = graph_config.load_config(graph_root / "dev/tools")
    store = runner.find_store(graph_root, create=True)
    (store / "blobs").mkdir()  # some probes include legacy snapshot data
    return runner, config, store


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
    runner, config, store = _lock_fixture(graph_root)
    lock = store / "writer.lock"
    lock.write_bytes(held)
    assert runner.write_board(store, lambda board: None, io.StringIO(), config=config)
    assert (store / runner.GRAPH_NAME).is_file()
    assert lock.read_bytes() == held
    assert runner.write_board(store, lambda board: None, io.StringIO(), config=config)
    assert lock.read_bytes() == held


def test_a_writer_that_cannot_lock_in_time_records_nothing(graph_root, monkeypatch):
    runner, config, store = _lock_fixture(graph_root)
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
        assert runner.write_board(store, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        os.close(holder)
    assert "nothing recorded" in err.getvalue()
    assert not (store / runner.GRAPH_NAME).exists()
    assert [blob.name for blob in blobs.iterdir()] == ["1" * 40]
    assert lock.read_bytes() == b"held"
    assert runner.write_board(store, lambda board: None, io.StringIO(), config=config)


@pytest.mark.parametrize("case", ["link", "dangling-link", "folder", "fifo", "hard-link", "swap-file", "swap-link"])
def test_a_lock_path_that_is_not_a_plain_file_is_refused_and_never_written(graph_root, monkeypatch, case):
    runner, config, store = _lock_fixture(graph_root)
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
        assert runner.write_board(store, lambda board: None, err,
                                  config=config, prepare=prepare) is False
    finally:
        if holder is not None:
            try:
                os.close(holder)
            except OSError:
                pass
    assert "nothing recorded" in err.getvalue()
    assert not (store / runner.GRAPH_NAME).exists()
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

    runner, config, store = _lock_fixture(graph_root)
    blobs = store / "blobs"
    initial = "tests/unit/test_initial.py"
    previous, second = "tests/unit/test_previous.py", "tests/unit/test_second.py"
    first_board = runner.GRAPH_NAME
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

        return runner.write_board(store, change, io.StringIO(), config=config, prepare=prepare)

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
        monkeypatch.setattr(runner, "GRAPH_NAME", other_board)
        other = pool.submit(write, second, last, second_inside, second_started)
        try:
            assert second_started.wait(5) and not second_inside.wait(0.05)
        finally:
            release_first.set()
        assert one.result() is (scenario != "rollback")
        assert other.result()
    second_files = runner.read_board(store, config=config)["files"]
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
    _set_routine_limit(graph_root, 1)
    _commit_fixture(graph_root, 'pyproject.toml')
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


def test_a_passing_pytest_file_cannot_publish_with_an_unreadable_whole_file_guard(graph_root):
    from dev.tools._test_graph.core import store
    from dev.tools._test_graph.core import config as graph_config

    refused = "dev/refused.py"
    (graph_root / refused).write_bytes(b"\0unreadable")
    (graph_root / TARGET).write_text(
        _test_body("target-ran", 1).replace("- dev/component.py", f"- {refused}"), encoding="utf-8")
    _commit_fixture(graph_root, refused, TARGET)
    config = graph_config.load_config(graph_root)
    _test_graph(graph_root, "run", "--files", CANARY)

    run = _test_graph(graph_root, "run", "--files", TARGET, NEIGHBOR)
    assert (graph_root / "target-ran").is_file()
    assert f"pass withheld for an unverified promise: {TARGET}" in run.stderr
    board = store.read_board(store.find_store(graph_root), config=config)
    assert "pass" not in board["files"].get(TARGET, {})
    assert board["files"][NEIGHBOR]["pass"]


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


SKIPPED = "tests/test_skipped.py"


def _commit_host_skipped_file(graph_root):
    (graph_root / SKIPPED).write_text(
        '"""Skipped on this host."""\nimport os\nimport pytest\n'
        f'pytestmark = pytest.mark.skipif(os.name == {_HOST!r}, reason="this host")\n'
        'def test_never():\n    assert False\n', encoding="utf-8")
    _git(graph_root, "add", SKIPPED)
    _git(graph_root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Add host-skipped file")


def test_status_and_run_leave_out_a_skipped_file(graph_root):
    _commit_host_skipped_file(graph_root)
    _test_graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    _test_graph(graph_root, "run", "--files", TARGET)
    status = _test_graph(graph_root, "status", status=1)
    assert "1 test file(s) left out by this platform's skip mark" in status.stdout
    assert f"left out by this platform's skip mark: {SKIPPED}" in status.stdout


def test_a_named_left_out_file_is_deselected_not_refused(graph_root):
    _commit_host_skipped_file(graph_root)
    _test_graph(graph_root, "run", "--files", CANARY)  # the canary admits this environment
    named = _test_graph(graph_root, "run", "--files", SKIPPED, TARGET)
    assert "1 test file(s) deselected by this platform's skip mark" in named.stdout
    assert "ran 1 test file(s)" in named.stdout
    assert (graph_root / "target-ran").exists()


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
from _test_graph.core import cli, release, run
seen = []


def recorder(real):
    def wrapped(*args, **kwargs):
        config = kwargs['config'] if 'config' in kwargs else args[-1]
        seen.append('ordinaryLeftOut' in config)
        return real(*args, **kwargs)
    return wrapped


for module, name in ((run, 'run_command'), (release, '_release_verdict'), (release, 'run_release_spot_check')):
    setattr(module, name, recorder(getattr(module, name)))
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
    release = subprocess.run([sys.executable, "-c", _RECORD_RELEASE_CONFIG, "run", "--release"],
                             cwd=root, capture_output=True, text=True, check=False, timeout=600)
    recorded = json.loads(release.stdout.splitlines()[-1])
    assert recorded["seen"] and not any(recorded["seen"]), release.stdout + release.stderr
    # The ordinary graph left the skipped file out, so it has no result: still a release gap.
    assert recorded["status"] == 1, release.stdout + release.stderr
    assert f"  {SKIPPED} — stale" in release.stdout.replace("\\", "/"), release.stdout + release.stderr
    refusal = _test_graph(root, "run", "--release-spot-check", "--seed", "6", status=1)
    assert "release gaps" in refusal.stderr and "PASS" not in refusal.stdout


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
        status = _test_graph(root, "status", status=1).stdout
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
        status = _test_graph(root, "status", status=1).stdout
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
        status = _test_graph(root, "status", status=1).stdout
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
