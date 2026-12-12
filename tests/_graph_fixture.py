"""Git fixture writers shared by the release and development graph tests."""

import subprocess


def _git(root, *args):
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=root,
                   check=True, capture_output=True)


def _commit_fixture(root, *paths):
    _git(root, "add", "--", *paths)
    _git(root, "-c", "user.name=Graph Fixture", "-c", "user.email=graph@example.test",
         "commit", "-qm", "Update fixture")
