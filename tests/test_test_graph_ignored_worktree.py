"""Check which paths read_worktree includes in its graph inputs.

Guards:
- dev.tools._test_graph.core.select.read_worktree
- dev.tools._test_graph.core.select.list_worktree
"""

import subprocess

from dev.tools._test_graph.core.select import read_worktree


def test_read_worktree_omits_only_untracked_ignored_paths(tmp_path):
    worktree_tests = tmp_path / "tests"
    worktree_tests.mkdir()
    tracked = "tests/test_kept.py"
    source = b"def test_example():\n    pass\n"
    (tmp_path / tracked).write_bytes(source)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "add", "-f", "--", tracked], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "-c", "user.name=Graph Fixture",
         "-c", "user.email=graph@example.test", "commit", "-qm", "Track a graph input"],
        cwd=tmp_path, check=True, capture_output=True,
    )

    ignored_file = "tests/test_local.py"
    ignored_output = "tests/output/timings.json"
    untracked = "tests/helper.py"
    (tmp_path / ".gitignore").write_text("/tests/test_*.py\n/tests/output/\n", encoding="utf-8")
    (tmp_path / ignored_file).write_bytes(source)
    (tmp_path / untracked).write_bytes(b"VALUE = 1\n")
    (tmp_path / ignored_output).parent.mkdir()
    (tmp_path / ignored_output).write_text("{}", encoding="utf-8")

    tree, ids = read_worktree(tmp_path, {"kinds": {"tests/": "walked"}, "rootFiles": frozenset()})

    assert tree[tracked] == source and tracked in ids
    assert tree[untracked] == b"VALUE = 1\n" and untracked in ids
    for ignored in (ignored_file, ignored_output):
        assert ignored not in tree
        assert ignored not in ids
