"""Check the public graph command against the read_worktree promise.

Guards:
- dev.tools.test_graph.read_worktree
- dev.tools.test_graph_run.main
- dev.tools.test_graph_plugin.pytest_sessionfinish
- tests.test_test_graph_port.ROOT
- tests.test_test_graph_port.CANARY
- tests.test_test_graph_port.TARGET
- tests.test_test_graph_port._git
- tests.test_test_graph_port._test_body
- tests.test_test_graph_port.graph_root
- tests.test_test_graph_port._commit_fixture
- tests.test_test_graph_port._graph
"""

from tests.test_test_graph_port import CANARY, TARGET, _commit_fixture, _graph, graph_root


def test_named_graph_run_records_results_with_git_ignored_files(graph_root):
    (graph_root / ".gitignore").write_text(
        ".DS_Store\n/tests/benchmark-output/\n/" + TARGET + "\n", encoding="utf-8")
    _commit_fixture(graph_root, ".gitignore")
    (graph_root / "tests/unit/.DS_Store").touch()
    output = graph_root / "tests/benchmark-output"
    output.mkdir()
    (output / "timings.json").write_text("{}", encoding="utf-8")

    _graph(graph_root, "run", "--files", CANARY, TARGET)

    assert (graph_root / "target-ran").is_file()  # A tracked test stays an input despite an ignore rule.
    status = _graph(graph_root, "status").stdout
    assert any(line.startswith("tests/") and "green" in line.split() for line in status.splitlines())
