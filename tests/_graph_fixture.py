"""Git fixture writers shared by the release and development graph tests."""

import shutil
import subprocess

from tests._session_tree import install_session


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
