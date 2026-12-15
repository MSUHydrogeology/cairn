"""Git projects and runner inputs shared by the release and development graph tests."""

import io
import shutil
import subprocess

import pytest

from dev.tools._test_graph.core import cli, config as graph_config, initialize, keys as graph_keys, run, store, trees
from dev.tools._test_graph.languages.python import environment
from tests._session_tree import install_session


CANARY = "tests/canary/test_canary.py"
TARGET = "tests/test_target.py"
NEIGHBOR = "tests/test_neighbor.py"


def install_graph_readers(source, project):
    """Promises:
    - Put the graph, shared readers and their session kernel in a fixture checkout.
    """
    tools = install_session(project, lib=source / "dev/tools")
    for package in ("_test_graph", "_source_analysis"):
        shutil.copytree(source / "dev/tools" / package, tools / package,
                        ignore=shutil.ignore_patterns("__pycache__"))


def _git(root, *args):
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=root,
                   check=True, capture_output=True)


def _commit_fixture(root, *paths):
    _git(root, "add", "--", *paths)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Update fixture")


@pytest.fixture
def project(tmp_path):
    """Promises:
    - Return a committed source-layout project with two tests and the generated Python canary.
    """
    (tmp_path / "dev/tools").mkdir(parents=True)
    (tmp_path / "dev/tools/.keep").touch()
    (tmp_path / "src/fixture").mkdir(parents=True)
    (tmp_path / "src/fixture/__init__.py").touch()
    (tmp_path / "tests").mkdir()
    (tmp_path / "AGENTS.md").touch()
    for path in (TARGET, NEIGHBOR):
        (tmp_path / path).write_text("def test_it():\n    pass\n", encoding="utf-8")
    _git(tmp_path, "init", "-q")
    initialize.init_table(tmp_path)
    _commit_fixture(tmp_path, ".")
    return tmp_path


def _record_passes(root, *paths):
    config = graph_config.load_config(root / "dev/tools")
    tree, ids = trees.read_worktree(root, config)
    keys = graph_keys.result_keys(tree, ids, config)
    folder = store.find_store(root, create=True)
    passed = {"outcome": "pass", "skipped": 0, "seconds": 0}
    assert store.write_board(folder, lambda board: store.merge_run(
        board, keys, "", dict.fromkeys(paths, passed), "fixture"), config=config)
    return folder, config


@pytest.fixture
def launches(monkeypatch):
    """Promises:
    - Record ordinary Python batches and supply pytest reports without starting a child.
    """
    batches = []

    def launch(backend, checkout, paths, workers, mark, *, config, **options):
        assert backend == "python" and workers is None
        batches.append(list(paths))
        run.note_launch()
        nodes = [path + "::test_it" for path in paths]
        return 0, {
            "plugin": str(checkout / config["toolFolder"] / "_test_graph/languages/python/plugin.py"),
            "packageFile": None, "distribution": None, "workerFiles": [], "workersMissing": 0,
            "workerCollections": {}, "workerPlugins": {}, "codeFiles": {}, "workerCodeFiles": [],
            "options": dict.fromkeys(("keyword", "deselect", "maxfail", "lf", "stepwise", "ignore",
                                      "ignore_glob")) | {"markexpr": mark},
            "environment": environment.observe(config["plugins"]["python"].get("watched_distributions", [])),
            "workerEnvironment": [], "collected": nodes, "collectErrors": [], "collectSkips": [],
            "outcomes": dict.fromkeys(nodes, "passed"), "seconds": dict.fromkeys(nodes, 0.25), "skipDetails": {},
        }

    monkeypatch.setattr(run, "launch_plugin", launch)
    return batches


def _invoke(root, *args, status=0):
    out, err = io.StringIO(), io.StringIO()
    actual = cli.main(args, out=out, err=err, start=root / "dev/tools")
    assert actual == status, (actual, out.getvalue(), err.getvalue())
    return out.getvalue(), err.getvalue()


def _fail(monkeypatch, path):
    launch = run.launch_plugin

    def failing(backend, root, paths, *args, **kwargs):
        code, report = launch(backend, root, paths, *args, **kwargs)
        if path in paths:
            report["outcomes"][path + "::test_it"] = "failed"
            return 1, report
        return code, report

    monkeypatch.setattr(run, "launch_plugin", failing)
