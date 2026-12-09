"""The test graph reads Git only through the session kernel's reviewed reader.

Guards:
- dev/tools/_graph/core/select.py
- dev/tools/_graph/core/roster.py
- dev/tools/_graph/core/coverage.py
- dev/tools/graph_release.py

Whole-file guard reasons:
dev/tools/_graph/core/select.py — the test calls its Git adapter and its blob reads.
dev/tools/_graph/core/roster.py — the test plants a refused Git read at its one call site.
dev/tools/_graph/core/coverage.py — the test plants a refused Git read at its one call site.
dev/tools/graph_release.py — the test plants a refused Git read at its call sites.
"""

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

from dev.tools import graph_release
from dev.tools._graph.core import coverage, roster, select
from tests._repo_root import repository_root

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")


def _git(repo, *args, data=None):
    environment = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                   "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", "-c", "commit.gpgsign=false", "-C", str(repo), *args], input=data,
                          capture_output=True, check=True, env=environment).stdout


@pytest.fixture
def repo(tmp_path):
    folder = tmp_path / "repo"
    folder.mkdir()
    _git(folder, "init", "-q")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_a.py").write_text("def test_a():\n    assert 1\n")
    _git(folder, "add", ".")
    _git(folder, "commit", "-qm", "one")
    return folder


def _blob(repo, name):
    return _git(repo, "rev-parse", f"HEAD:{name}").decode().strip()


def _needs_object_reads(repo):
    version = select._git_read().read_version(repo)
    if select._git_read()._parse_version(version.stdout) < (2, 45, 0):
        pytest.skip("object reads need Git 2.45")


def _without_git(monkeypatch, tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))


def test_graph_blob_and_listing_reads_ignore_replace_refs_and_fetch_nothing(repo):
    _needs_object_reads(repo)
    original = _blob(repo, "tests/test_a.py")
    other = _git(repo, "hash-object", "-w", "--stdin", data=b"def test_replaced():\n    pass\n").decode().strip()
    _git(repo, "replace", original, other)
    _git(repo, "config", "remote.origin.url", str(repo / "nowhere"))
    _git(repo, "config", "remote.origin.promisor", "true")
    assert select._read_blobs(repo, [original])[original] == b"def test_a():\n    assert 1\n"
    assert select._read_local_blob(repo, original) == b"def test_a():\n    assert 1\n"
    head = select._verify_revision(repo, "HEAD")
    assert select._list_revision(repo, head)["tests/test_a.py"][0] == original
    missing = "0" * 40
    assert select._read_blobs(repo, [missing])[missing] == b"\0missing " + missing.encode()
    assert select._read_local_blob(repo, missing) is None
    assert select._read_local_blobs(repo, [original, missing, "not-an-id"]) == {
        original: b"def test_a():\n    assert 1\n", missing: None}


def test_an_unmapped_form_and_an_absent_git_are_refused_never_empty_success(repo, tmp_path, monkeypatch):
    unmapped = select._run_git(repo, ["log", "--oneline"])
    assert unmapped.returncode != 0 and unmapped.stdout == b""
    odd_option = select._run_git(repo, ["--no-pager", "rev-parse", "--show-toplevel"])
    assert odd_option.returncode != 0 and odd_option.stdout == b""
    mapped = select._run_git(repo, ["rev-parse", "--show-toplevel"])
    assert mapped.returncode == 0 and Path(os.fsdecode(mapped.stdout.strip())).resolve() == repo.resolve()
    _without_git(monkeypatch, tmp_path)
    for form in (["rev-parse", "--show-toplevel"], ["ls-files", "-z", "-s", "--", "tests"]):
        absent = select._run_git(repo, form)
        assert absent.returncode != 0 and absent.stdout == b""
    assert select._verify_revision(repo, "HEAD") is None


def test_every_graph_call_site_stops_on_a_refused_git_read(repo, tmp_path, monkeypatch):
    _without_git(monkeypatch, tmp_path)
    monkeypatch.setattr(select, "read_pyproject", lambda root: {"tool": {"test_graph": {"plugins": {"x": {}}}}})
    monkeypatch.setattr(select, "load_config", lambda folder: {})
    with pytest.raises(ValueError):
        roster.native_test_paths(repo)
    sha = "a" * 40
    with pytest.raises(RuntimeError):
        coverage._renames(repo, [sha, sha], {"old.py": (sha, None)}, {"new.py": (sha, None)})
    with pytest.raises(ValueError):
        graph_release._identity(repo)
    assert graph_release._origin_tree.__wrapped__(repo, sha) is None
    assert graph_release._origin_tests.__wrapped__(repo, sha) == {}


@pytest.mark.skipif(os.name == "nt", reason="a shell script stands in for Git")
def test_the_worktree_writer_never_runs_a_git_found_inside_the_repository(repo, tmp_path, monkeypatch):
    marker = tmp_path / "ran"
    real_folder = os.path.dirname(shutil.which("git"))
    planted = repo / "bin"
    planted.mkdir()
    program = planted / "git"
    program.write_text(f"#!/bin/sh\nprintf ran > '{marker}'\n")
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", os.pathsep.join([str(planted), os.environ["PATH"]]))
    refused = select._write_git(repo, ["worktree", "list"])  # the planted program comes first: no Git is chosen
    assert refused.returncode != 0 and not marker.exists()
    monkeypatch.setenv("PATH", os.pathsep.join([real_folder, str(planted)]))
    done = select._write_git(repo, ["worktree", "list"])
    assert done.returncode == 0 and str(repo.resolve()) in os.fsdecode(done.stdout)
    assert not marker.exists()


def test_the_walked_listing_hides_what_the_global_ignore_file_hides(repo, tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[core]\n\texcludesFile = ~/ignored-here\n")
    (home / "ignored-here").write_text(".DS_Store\n")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    (repo / "tests" / ".DS_Store").write_text("junk")
    (repo / "tests" / "data.bin").write_text("x")
    done = select._run_git(repo, ["--literal-pathspecs", "ls-files", "--others", "--ignored", "--exclude-standard",
                                  "--directory", "-z", "--", "tests"])
    assert done.returncode == 0
    # --ignored lists what an ignore rule hides: the global file's rule shows up here.
    assert done.stdout.split(b"\0")[:-1] == [b"tests/.DS_Store"]


def _blob_id(data):
    digest = select._blob_digest(len(data))
    digest.update(data)
    return digest.hexdigest()


def test_a_tracked_file_reads_with_its_git_blob_id_whether_or_not_it_has_another_hard_link(tmp_path):
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "a.py").write_bytes(b"x = 1\n")
    os.link(root / "tests" / "a.py", tmp_path / "other-name")
    assert select._read_tracked(root, "tests/a.py", True) == (_blob_id(b"x = 1\n"), b"x = 1\n")
    assert select._read_tracked(root, "tests/a.py", False) == (_blob_id(b"x = 1\n"), None)
    big = b"y" * (select.facts.SIZE_LIMIT_BYTES + 5)  # hashed in full, no cap; kept up to the limit plus one
    (root / "tests" / "big.py").write_bytes(big)
    found = select._read_tracked(root, "tests/big.py", True)
    assert found[0] == _blob_id(big) and len(found[1]) == select.facts.SIZE_LIMIT_BYTES + 1


def test_a_tracked_checkout_root_that_is_a_link_is_not_checked_but_what_is_below_it_is(tmp_path):
    real = tmp_path / "real"
    (real / "tests").mkdir(parents=True)
    (real / "tests" / "a.py").write_bytes(b"x = 1\n")
    link = tmp_path / "root"
    _make_link(link, real)
    assert select._read_tracked(link, "tests/a.py", False)[0] == _blob_id(b"x = 1\n")


def _make_link(link, target):
    from tests._windows_programs import make_symlink
    make_symlink(link, target)


@pytest.mark.parametrize("reportRefusal", [False, True])
def test_each_unreadable_tracked_path_gets_its_one_answer(tmp_path, reportRefusal):
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "plain.txt").write_text("x")
    (root / "tests" / "folder").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "f.py").write_text("x = 1\n")
    _make_link(root / "tests" / "link.py", outside / "f.py")
    _make_link(root / "tests" / "linked_folder", outside)
    stand_in = (select.facts.UNREADABLE_ID, b"\0unreadable")
    refused = stand_in if reportRefusal else None
    read = lambda name: select._read_tracked(root, name, True, reportRefusal=reportRefusal)
    assert read("tests/absent.py") is None                      # missing
    assert read("tests/absent/inner.py") is None                # missing folder
    assert read("tests/plain.txt/inner.py") is None             # a path through a plain file
    assert read("tests/link.py") == refused                     # a link
    assert read("tests/linked_folder/f.py") == refused          # a link on the way
    assert read("tests/folder") == refused                      # a leaf that is not a regular file
    assert read("tests/" + "n" * 300 + ".py") == stand_in       # a name over the file system's limit


# Declared exception (internal hook): Hook: wraps select._blob_digest, the first step after the open, to change the file while the handle is open; a change during one read cannot be timed from outside.
def test_a_tracked_file_that_changes_during_the_read_gets_the_unreadable_stand_in(tmp_path, monkeypatch):
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    target = root / "tests" / "a.py"
    target.write_bytes(b"x = 1\n")
    real = select._blob_digest

    def changing(size):
        with open(target, "ab") as writer:
            writer.write(b"more\n")
        return real(size)

    monkeypatch.setattr(select, "_blob_digest", changing)
    assert select._read_tracked(root, "tests/a.py", True) == (select.facts.UNREADABLE_ID, b"\0unreadable")
    assert select._read_tracked(root, "tests/a.py", False) == (select.facts.UNREADABLE_ID, None)
