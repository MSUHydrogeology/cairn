"""The test graph reads Git only through the session kernel's reviewed reader.

A release candidate's exact checkout refuses any change to its committed leaves, ignored ones included.

Guards:
- dev.tools._test_graph.core.run.run_ordinary
- dev.tools._test_graph.core.status.board_report
- dev.tools._test_graph.core.scan.Reader.file_digest
- dev.tools._test_graph.languages.registry.reader_for
- dev.tools._test_graph.core.trees.list_revision
- dev.tools._test_graph.core.trees._read_blobs
- dev.tools._test_graph.core.trees.read_local_blob
- dev.tools._test_graph.core.run._write_git
- dev.tools._test_graph.core.index.build_index
- dev.tools._test_graph.core.keys.key_mismatch
- dev.tools._test_graph.core.trees.list_worktree
- dev.tools._test_graph.core.trees.read_local_blobs
- dev.tools._test_graph.core.select.read_revision
- dev.tools._test_graph.core.trees.read_tracked
- dev.tools._test_graph.core.trees.read_worktree
- dev.tools._test_graph.core.keys.result_keys
- dev.tools._test_graph.core.select.select_tests
- dev.tools._test_graph.core.trees.verify_revision
- dev.tools._test_graph.core.roster.native_test_paths
- dev.tools._test_graph.core.coverage._renames
- dev/tools/_test_graph/core/release.py::_identity
- dev/tools/_test_graph/core/release.py::verify_candidate_checkout
- dev.tools._test_graph.core.trees.git_snapshot
- dev.tools._test_graph.core.paths.session_kernel
- dev.tools._test_graph.core.trees.list_revision_strict
- dev.tools._test_graph.core.release.ExactTree
- dev.tools._test_graph.core.release.ExactTree.verify
- dev.tools._test_graph.core.release.Candidate.verify
- dev.tools._test_graph.core.release.Candidate.origin
- dev.tools._test_graph.core.cli.main
- dev.tools._test_graph.core.coupling.report
- dev.tools._test_graph.core.run._tracked_tests
- dev.tools._test_graph.core.store.find_store
- dev/tools/_test_graph/languages/rust/reader.py
- dev/tools/_git_read/reads.py::run_git
- dev.tools._test_graph.core.select.replay

Whole-file guard reasons:
dev/tools/_test_graph/languages/rust/reader.py — computed-load

"""

import copy
import io
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from dev.tools._test_graph.core import release as graph_release
from dev.tools._test_graph.core import coverage, roster, select
from dev.tools._test_graph.core import config as graph_config, index as graph_index, initialize, keys, paths, run as graph_run, trees
from dev.tools._test_graph.core import cli, status, store
from tests._graph_fixture import TARGET, _commit_fixture, launches, project
from tests._repo_root import repository_root

pytestmark = pytest.mark.skipif(shutil.which("git") is None, reason="real Git unavailable")


_RUST_TABLE = '''[tool.test_graph]
roots = [{path = "tests", kind = "tests"}, {path = "src", kind = "code"}]
root_files = ["setup.rs"]
broad_folders = []
program_folders = []
home_files = []
deps_skip_extras = []
deps_skip_packages = []
programs = []
reexport_module = ""
dispatch_file = ""
dispatch_prefix = ""
skip_marker = ""
skip_folder = ""
[tool.test_graph.plugins.rust]
tests = "tests"
setup = "setup.rs"
canaries = ["tests/test_rust.rs"]
'''


def test_rust_report_counts_only_lawful_private_module_reach(repo):
    (repo / 'tests/test_a.py').unlink()
    (repo / 'pyproject.toml').write_text(_RUST_TABLE.replace(
        'root_files = ["setup.rs"]', 'root_files = ["setup.rs", "rootlib.rs", "unused.rs"]'))
    (repo / 'src').mkdir()
    crate = (
        '// Promises:\n// - The library defines Thing.\n\n'
        'pub fn shown() -> i32 { 1 }\npub(crate) fn hidden() -> i32 { 2 }\n'
        'pub enum Error { Balance(i32), Case(i32) }\npub(crate) enum Secret { Variant }\n'
        'pub struct Thing;\nimpl Thing { pub fn new() -> Self { Thing } }\n')
    (repo / 'src/lib.rs').write_text(crate)
    (repo / 'src/other.rs').write_text('pub(crate) fn ghost() -> i32 { 9 }\n')
    (repo / 'tests/support.rs').write_text('pub(crate) fn fixture() -> i32 { 0 }\n')
    (repo / 'setup.rs').write_text('fn setup() {}\n')
    (repo / 'rootlib.rs').write_text('pub(crate) fn root_hidden() -> i32 { 4 }\n')
    (repo / 'unused.rs').write_text('pub(crate) fn other() {}\n')
    (repo / 'Cargo.toml').write_text('[package]\nname = "demo"\n')
    (repo / 'tests/test_rust.rs').write_text(
        '// Guards:\n// - setup.rs\n#[path = "../src/lib.rs"]\nmod subject;\n#[path = "../rootlib.rs"]\nmod root;\nmod support;\nuse support::{fixture};\nuse subject::{Secret};\n'
        'fn ghost() -> i32 { 3 }\n#[test]\nfn works() { assert!(matches!(Secret::Variant, Secret::Variant)); assert_eq!(subject::shown() + subject::hidden() + root::root_hidden() + ghost() + fixture(), 10); }\n')
    (repo / 'tests/test_external.rs').write_text(
        '// Guards:\n// - setup.rs\nuse demo::{shown, Error};\nfn hidden() {}\n#[test]\nfn works() { shown(); hidden(); let _ = Error::Balance(2); }\n')
    (repo / 'tests/test_unknown.rs').write_text(
        '// Guards:\n// - setup.rs\nuse demo::Thing;\n#[test]\nfn works() { let _ = Thing::new(); }\n')
    _git(repo, 'add', '-A'); _git(repo, 'commit', '-qm', 'Rust access fixture')
    out, err = io.StringIO(), io.StringIO()
    assert cli.main(['coupling'], out, err, repo) == 0, err.getvalue()
    rows = {row['path']: row for line in out.getvalue().splitlines() if line.startswith('{')
            for row in [json.loads(line)]}
    assert rows['tests/test_rust.rs']['private_reach'] == 3
    assert rows['tests/test_external.rs']['private_reach'] == 0
    partial = 'tests/test_unknown.rs'
    assert rows[partial]['private_reach'] is None
    assert f'partial:{partial}' in out.getvalue()
    config = graph_config.load_config(repo)
    tree, ids = trees.read_worktree(repo, config)
    assert tree['rootlib.rs'] == (repo / 'rootlib.rs').read_bytes()
    assert ids['rootlib.rs'] == _git(repo, 'hash-object', 'rootlib.rs').decode().strip()
    index = graph_index.build_index(tree, config, infer=False, snapshot=tree)
    assert 'rootlib.rs' in index['modules'] and 'unused.rs' not in index['modules']
    assert ('Thing', 'src/lib.rs', 'Thing') in index['tests'][partial]['allImports']
    key = keys.result_keys(tree, ids, config)[partial]
    assert not keys.key_mismatch(key, key)
    coverage_out, coverage_err = io.StringIO(), io.StringIO()
    assert cli.main(['coverage', 'HEAD', 'HEAD'], coverage_out, coverage_err, repo) == 0, coverage_err.getvalue()
    strict_out, strict_err = io.StringIO(), io.StringIO()
    assert cli.main(['coupling', '--strict'], strict_out, strict_err, repo) == 1
    (repo / 'rootlib.rs').write_text('pub(crate) fn root_hidden() -> i32 { 5 }\n')
    select_out, select_err = io.StringIO(), io.StringIO()
    assert cli.main(['select', 'HEAD'], select_out, select_err, repo) == 0, select_err.getvalue()
    assert 'tests/test_rust.rs' in select_out.getvalue()
    assert 'tests/test_external.rs' not in select_out.getvalue()
    (repo / 'rootlib.rs').write_text('pub(crate) fn broken(\n')
    refused_out, refused_err = io.StringIO(), io.StringIO()
    assert cli.main(['coupling', '--strict'], refused_out, refused_err, repo) == 1
    assert 'unavailable:tests/test_rust.rs' in refused_out.getvalue()


def test_rust_manifest_uses_each_snapshot_and_invalidates_saved_evidence(repo, tmp_path):
    (repo / 'tests/test_a.py').unlink()
    (repo / 'pyproject.toml').write_text(_RUST_TABLE)
    (repo / 'src').mkdir()
    for name in ('a', 'b'):
        (repo / 'src' / f'{name}.rs').write_text('pub fn shown() {}\n')
    (repo / 'setup.rs').write_text('fn setup() {}\n')
    (repo / 'tests/test_rust.rs').write_text('// Guards:\n// - setup.rs\nuse demo::shown;\nfn test_it() { shown(); }\n')
    manifest = '[package]\nname = "demo"\n[lib]\nname = "demo"\npath = "src/{}.rs"\n'
    (repo / 'Cargo.toml').write_text(manifest.format('a'))
    _git(repo, 'add', '-A'); _git(repo, 'commit', '-qm', 'library a')
    first = _git(repo, 'rev-parse', 'HEAD').decode().strip()
    (repo / 'Cargo.toml').write_text(manifest.format('b'))
    _git(repo, 'add', '-A'); _git(repo, 'commit', '-qm', 'library b')
    second = _git(repo, 'rev-parse', 'HEAD').decode().strip()
    (repo / 'Cargo.toml').write_text(manifest.format('unrelated'))
    config = graph_config.load_config(repo)
    old, old_ids = select.read_revision(repo, first, config)
    new, new_ids = select.read_revision(repo, second, config)
    old_index = graph_index.build_index(old, config, infer=False, snapshot=old)
    new_index = graph_index.build_index(new, config, infer=False, snapshot=new)
    assert ('shown', 'src/a.rs', 'shown') in old_index['tests']['tests/test_rust.rs']['allImports']
    assert ('shown', 'src/b.rs', 'shown') in new_index['tests']['tests/test_rust.rs']['allImports']
    first_key = keys.result_keys(old, old_ids, config)['tests/test_rust.rs']
    second_key = keys.result_keys(new, new_ids, config)['tests/test_rust.rs']
    assert first_key['plugin:file:Cargo.toml'] != second_key['plugin:file:Cargo.toml']
    assert 'tests/test_rust.rs' in select.select_tests(old, new, config)['selected']

    # Replay takes package code from the parent and every other input from the replayed commit.
    replay_old = copy.copy(new)
    replay_old.update((path, value) for path, value in old.items() if path.startswith('src/'))
    replay_index = graph_index.build_index(replay_old, config, infer=False, snapshot=replay_old)
    assert ('shown', 'src/b.rs', 'shown') in replay_index['tests']['tests/test_rust.rs']['allImports']
    assert 'tests/test_rust.rs' not in select.select_tests(replay_old, new, config)['selected']
    commits = tmp_path / 'commits.txt'
    commits.write_text(second + '\n')
    replay_out, replay_err = io.StringIO(), io.StringIO()
    assert cli.main(['replay', '--commits', str(commits)], replay_out, replay_err, repo) == 0, replay_err.getvalue()

    (repo / 'Cargo.toml').write_text('[package\n')
    _git(repo, 'add', '-A'); _git(repo, 'commit', '-qm', 'invalid manifest')
    invalid, invalid_ids = select.read_revision(repo, _git(repo, 'rev-parse', 'HEAD').decode().strip(), config)
    invalid_key = keys.result_keys(invalid, invalid_ids, config)['tests/test_rust.rs']['plugin:file:Cargo.toml']
    assert invalid_key.startswith('unverified:')
    result = select.select_tests(invalid, invalid, config)
    assert 'tests/test_rust.rs' in result['selected'] and 'tests/test_rust.rs' in result['unverified']
    out, err = io.StringIO(), io.StringIO()
    assert cli.main(['coupling', '--strict'], out, err, repo) == 1
    assert 'unavailable:tests/test_rust.rs' in out.getvalue()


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
    (folder / "tests" / "test_a.py").write_bytes(b"def test_a():\n    assert 1\n")
    _git(folder, "add", ".")
    _git(folder, "commit", "-qm", "one")
    return folder


def _blob(repo, name):
    return _git(repo, "rev-parse", f"HEAD:{name}").decode().strip()


def _needs_object_reads(repo):
    version = trees.git_reader().read_version(repo)
    if trees.git_reader().reads._parse_version(version.stdout) < (2, 45, 0):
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
    assert trees._read_blobs(repo, [original])[original] == b"def test_a():\n    assert 1\n"
    assert trees.read_local_blob(repo, original) == b"def test_a():\n    assert 1\n"
    head = trees.verify_revision(repo, "HEAD")
    assert trees.list_revision(repo, head)["tests/test_a.py"][0] == original
    missing = "0" * 40
    assert trees._read_blobs(repo, [missing])[missing] == b"\0missing " + missing.encode()
    assert trees.read_local_blob(repo, missing) is None
    assert trees.read_local_blobs(repo, [original, missing, "not-an-id"]) == {
        original: b"def test_a():\n    assert 1\n", missing: None}


def test_an_absent_git_is_refused_never_empty_success(repo, tmp_path, monkeypatch):
    _without_git(monkeypatch, tmp_path)
    assert trees.verify_revision(repo, "HEAD") is None
    assert not trees.git_reader().run_git(str(repo), ("ls-files", "-z", "-s", "--", "tests")).ok


def _refusal_at(monkeypatch, wanted):
    """Make the shared reader refuse the forms ``wanted(form)`` picks, and run the others for real."""
    git = trees.git_reader()
    real = git.run_git
    refused = git.ReadResult("failed", None, b"", "unsupported-read-form")
    seen = []

    def planted(target, form, **keywords):
        seen.append(tuple(form))
        return refused if wanted(tuple(form)) else real(target, form, **keywords)

    monkeypatch.setattr(git, "run_git", planted)
    return seen


def _walked(kinds=None):
    """A graph table that walks the given roots (default ``tests/``) and reads nothing else."""
    return {**graph_config.load_config(repository_root(Path(__file__).resolve().parent) / "dev" / "tools"),
            "kinds": {"tests/": "walked"} if kinds is None else kinds, "rootFiles": frozenset(), "unread": (), "unreadFiles": frozenset()}


def _release_calls(repo):
    return {
        "_identity": lambda: graph_release._identity(repo),
        "_verify_readers": lambda: graph_release.verify_candidate_checkout(repo),
    }


# Declared exception (internal hook): Hook: replaces the shared reader's run_git with one that refuses the form under test; a Git that refuses at one call site cannot be produced from outside.
@pytest.mark.parametrize("site, form, answer", [
    ("cli._store_command", "rev-parse --show-toplevel", "refuses, status 2"),
    ("store.find_store (common directory)", "rev-parse --path-format=absolute --git-common-dir", None),
    ("store.find_store (top folder)", "rev-parse --show-toplevel", None),
    ("trees.verify_revision", "rev-parse --verify --quiet --end-of-options", None),
    ("trees.list_revision", "ls-tree -r -z --full-tree", RuntimeError),
    ("trees.list_worktree", "ls-files --others --ignored", ValueError),
    ("run._tracked_tests", "ls-files -z -s", ValueError),
    ("roster.native_test_paths", "ls-files -z -s", ValueError),
    ("coverage._renames", "diff-tree -r --name-status", RuntimeError),
    ("graph_release._identity", "rev-parse --verify", ValueError),
    ("graph_release._verify_readers", "ls-tree -r -z --full-tree", RuntimeError),
])
def test_every_graph_call_site_stops_on_a_refused_git_read(repo, monkeypatch, site, form, answer):
    head = trees.verify_revision(repo, "HEAD")
    words = tuple(form.split())
    seen = _refusal_at(monkeypatch, lambda used: used[:len(words)] == words and (
        site != "graph_release._identity" or used[-1].endswith("^{tree}")))
    sha = "a" * 40
    if site == "cli._store_command":
        from dev.tools._test_graph.core import cli
        import io
        err = io.StringIO()
        code = cli.main(["run", "--release-spot-check"], io.StringIO(), err, repo)
        assert code == 2
        assert not (repo / ".git/test-graph").exists()
    elif site.startswith("store.find_store"):
        from dev.tools._test_graph.core import store
        assert store.find_store(repo) is None
    elif site == "trees.verify_revision":
        assert trees.verify_revision(repo, "HEAD") is None
    elif site == "trees.list_revision":
        with pytest.raises(answer):
            trees.list_revision(repo, head)
    elif site == "trees.list_worktree":
        with pytest.raises(answer):
            trees.list_worktree(repo, _walked())
    elif site == "run._tracked_tests":
        from dev.tools._test_graph.core import run as graph_run
        with pytest.raises(answer):
            graph_run._tracked_tests(repo, {"testsPrefix": "tests"})
    elif site == "roster.native_test_paths":
        monkeypatch.setattr(graph_config, "read_pyproject", lambda root: {"tool": {"test_graph": {"plugins": {"x": {}}}}})
        monkeypatch.setattr(graph_config, "load_config", lambda folder: {})
        with pytest.raises(answer):
            roster.native_test_paths(repo)
    elif site == "coverage._renames":
        with pytest.raises(answer):
            coverage._renames(repo, [sha, sha], {"old.py": (sha, None)}, {"new.py": (sha, None)})
    else:
        call = _release_calls(repo)[site.split(".")[1]]
        if answer is None:
            assert call() is None
        else:
            with pytest.raises(answer):
                call()
    assert any(used[:len(words)] == words for used in seen), "the form under test was never asked for"


def test_the_two_find_store_reads_run_on_an_old_git(repo, monkeypatch):
    from dev.tools._test_graph.core import store
    git = trees.git_reader()
    monkeypatch.setattr(git.reads, "_git_version", lambda snapshot, target: (2, 44, 0))
    seen = _refusal_at(monkeypatch, lambda form: False)
    assert store.find_store(repo) is not None
    assert [form[0] for form in seen] == ["rev-parse", "rev-parse"]


def test_a_walked_root_with_a_glob_character_is_read_as_a_name(repo):
    (repo / "t[a]").mkdir()
    (repo / "t[a]" / "x.bin").write_text("x")
    (repo / "ta").mkdir()
    (repo / "ta" / "decoy.bin").write_text("x")
    (repo / ".gitignore").write_text("t\\[a]/\nta/\n")
    (repo / "tests" / "data.bin").write_text("x")
    config = _walked({"t[a]/": "walked"})
    listed = trees.git_reader().run_git(str(repo), ("ls-files", "--others", "--ignored", "--exclude-standard",
                                                    "--directory", "-z", "--", ":(literal)t[a]"))
    assert listed.ok and listed.stdout == b"t[a]/\0"
    assert "t[a]/x.bin" not in trees.list_worktree(repo, config)
    assert "tests/data.bin" not in trees.list_worktree(repo, config)


def test_the_walked_listing_with_no_walked_roots_raises_and_runs_no_git(repo, monkeypatch):
    seen = _refusal_at(monkeypatch, lambda form: False)
    with pytest.raises(ValueError):
        trees.list_worktree(repo, _walked({}))
    assert seen == []


def _planted_blobs(monkeypatch, hidden, size):
    """Make ``read_blobs`` answer None for ``hidden`` and the size read answer ``size``; return the size reads."""
    git = trees.git_reader()
    monkeypatch.setattr(git, "read_blobs", lambda root, ids, **keywords: dict.fromkeys(ids))
    asked = []

    def run(target, form, **keywords):
        asked.append(tuple(form))
        return size(form)

    monkeypatch.setattr(git, "run_git", run)
    return asked


def test_a_blob_that_reads_none_is_sized_to_tell_over_the_cap_from_missing(repo, monkeypatch):
    git = trees.git_reader()
    blob = "b" * 40
    Result = git.ReadResult
    cap = git.BLOB_LIMIT_MAX_BYTES
    # (a) a refused form, an absent Git or a timeout is a failure, never the stand-in
    for state, code in (("failed", None), ("timeout", None), ("failed", 0)):
        asked = _planted_blobs(monkeypatch, [blob], lambda form: Result(state, code, b"", "git-start-failed"))
        with pytest.raises(RuntimeError, match="git-start-failed"):
            trees._read_blobs(repo, [blob], {blob: "src/big.py"})
        assert asked == [("cat-file", "-s", blob)]
    # (b) Git's answer for an absent object
    _planted_blobs(monkeypatch, [blob], lambda form: Result("completed", 128, b"", None))
    assert trees._read_blobs(repo, [blob]) == {blob: b"\0missing " + blob.encode()}
    # (c) over the cap raises naming the file; at the cap reads as the stand-in
    _planted_blobs(monkeypatch, [blob], lambda form: Result("completed", 0, b"%d\n" % (cap + 1), None))
    with pytest.raises(RuntimeError) as exc:
        trees._read_blobs(repo, [blob], {blob: "src/big.py"})
    assert "src/big.py" in str(exc.value) and "256 MiB" in str(exc.value)
    _planted_blobs(monkeypatch, [blob], lambda form: Result("completed", 0, b"%d\n" % cap, None))
    assert trees._read_blobs(repo, [blob]) == {blob: b"\0missing " + blob.encode()}
    # (d) anything else raises
    for stdout in (b"", b"big\n", b"-5\n"):
        _planted_blobs(monkeypatch, [blob], lambda form, stdout=stdout: Result("completed", 0, stdout, None))
        with pytest.raises(RuntimeError):
            trees._read_blobs(repo, [blob])


def test_only_sixty_four_unreadable_blobs_are_sized_in_one_call(repo, monkeypatch):
    ids = [f"{number:040x}" for number in range(70)]
    asked = _planted_blobs(monkeypatch, ids, lambda form: trees.git_reader().ReadResult("completed", 128, b"", None))
    found = trees._read_blobs(repo, ids)
    assert len(asked) == 64 and all(form[:2] == ("cat-file", "-s") for form in asked)
    assert found == {blobId: b"\0missing " + blobId.encode() for blobId in ids}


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
    refused = graph_run._write_git(repo, ["worktree", "list"])  # the planted program comes first: no Git is chosen
    assert refused.returncode != 0 and not marker.exists()
    monkeypatch.setenv("PATH", os.pathsep.join([real_folder, str(planted)]))
    done = graph_run._write_git(repo, ["worktree", "list"])
    assert done.returncode == 0 and str(repo.resolve()) in os.fsdecode(done.stdout)
    assert not marker.exists()


def test_a_file_only_a_global_ignore_file_hides_is_now_listed(repo, tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[core]\n\texcludesFile = ~/ignored-here\n")
    (home / "ignored-here").write_text(".DS_Store\n")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    (repo / "tests" / ".DS_Store").write_text("junk")
    (repo / "tests" / "data.bin").write_text("x")
    listed = trees.list_worktree(repo, _walked())
    assert set(listed) == {"tests/.DS_Store", "tests/data.bin"} | {"tests/test_a.py"}


def _blob_id(data):
    digest = trees.blob_digest(len(data))
    digest.update(data)
    return digest.hexdigest()


def test_a_tracked_file_reads_with_its_git_blob_id_whether_or_not_it_has_another_hard_link(tmp_path):
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "a.py").write_bytes(b"x = 1\n")
    os.link(root / "tests" / "a.py", tmp_path / "other-name")
    assert trees.read_tracked(root, "tests/a.py", True) == (_blob_id(b"x = 1\n"), b"x = 1\n")
    assert trees.read_tracked(root, "tests/a.py", False) == (_blob_id(b"x = 1\n"), None)
    big = b"y" * (select.facts.SIZE_LIMIT_BYTES + 5)  # hashed in full, no cap; kept up to the limit plus one
    (root / "tests" / "big.py").write_bytes(big)
    found = trees.read_tracked(root, "tests/big.py", True)
    assert found[0] == _blob_id(big) and len(found[1]) == select.facts.SIZE_LIMIT_BYTES + 1


def test_a_tracked_checkout_root_that_is_a_link_is_not_checked_but_what_is_below_it_is(tmp_path):
    real = tmp_path / "real"
    (real / "tests").mkdir(parents=True)
    (real / "tests" / "a.py").write_bytes(b"x = 1\n")
    link = tmp_path / "root"
    _make_link(link, real)
    assert trees.read_tracked(link, "tests/a.py", False)[0] == _blob_id(b"x = 1\n")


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
    read = lambda name: trees.read_tracked(root, name, True, reportRefusal=reportRefusal)
    assert read("tests/absent.py") is None                      # missing
    assert read("tests/absent/inner.py") is None                # missing folder
    assert read("tests/plain.txt/inner.py") is None             # a path through a plain file
    assert read("tests/link.py") == refused                     # a link
    assert read("tests/linked_folder/f.py") == refused          # a link on the way
    assert read("tests/folder") == refused                      # a leaf that is not a regular file
    assert read("tests/" + "n" * 300 + ".py") == refused        # a name over the file system's limit: a refusal (change 10)


# Declared exception (internal hook): Hook: wraps trees.blob_digest, the first step after the open, to change the file while the handle is open; a change during one read cannot be timed from outside.
def test_a_tracked_file_that_changes_during_the_read_gets_the_unreadable_stand_in(tmp_path, monkeypatch):
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    target = root / "tests" / "a.py"
    target.write_bytes(b"x = 1\n")
    real = trees.blob_digest

    def changing(size):
        with open(target, "ab") as writer:
            writer.write(b"more\n")
        return real(size)

    monkeypatch.setattr(trees, "blob_digest", changing)
    assert trees.read_tracked(root, "tests/a.py", True) == (select.facts.UNREADABLE_ID, b"\0unreadable")
    assert trees.read_tracked(root, "tests/a.py", False) == (select.facts.UNREADABLE_ID, None)


def _record_target(project, launches, refused=False):
    config = graph_config.load_config(project / "dev/tools")
    out, err = io.StringIO(), io.StringIO()
    code = graph_run.run_ordinary(project, False, None, out, err, config=config, named=[TARGET])
    if refused:
        assert code == 4 and not launches, err.getvalue()
        assert not (project / ".git/test-graph").exists()
        return
    assert code == 0 and [TARGET] in launches, out.getvalue() + err.getvalue()
    board = store.read_board(store.find_store(project), config=config)
    tree, ids = trees.read_worktree(project, config)
    assert status.board_report(board, tree, ids, config=config)["files"][TARGET]["state"] == "green"
    return board


def test_a_pass_over_oversized_plain_source_is_stale_after_an_edit(project, launches):
    table = project / "pyproject.toml"
    table.write_text(table.read_text(encoding="utf-8").replace(
        "roots = [", 'roots = [\n    {path = "examples", kind = "plain"},', 1), encoding="utf-8")
    (project / "examples").mkdir()
    history = project / "examples/history.py"
    history.write_bytes(b"#" * (2 * 1024 * 1024 + 1))
    (project / TARGET).write_bytes(b'"""Guards:\n- examples/history.py\n"""\ndef test_it():\n    pass\n')
    _commit_fixture(project, "pyproject.toml", "examples", TARGET)
    board = _record_target(project, launches)
    history.write_bytes(b"def result():\n    return 1\n")
    config = graph_config.load_config(project / "dev/tools")
    assert config["kinds"]["examples/"] == "plain"
    tree, ids = trees.read_worktree(project, config)
    assert status.board_report(board, tree, ids, config=config)["files"][TARGET]["state"] == "stale"


@pytest.mark.parametrize("case", ["code", "data", "batch", "edited", "global-conversion", "untracked"])
def test_line_endings_preserve_selection_and_admission_only_with_git_attributes(project, launches, monkeypatch, case):
    code = "src/fixture/component.py"
    (project / code).write_bytes(b"def result():\n    return 1\n")
    path = {"data": "tests/notes.txt", "batch": "tests/run.bat"}.get(case, code)
    if path != code:
        (project / path).write_bytes(b"@echo off\necho hi\n" if case == "batch" else b"one\ntwo\n")
    (project / TARGET).write_bytes(f'"""Guards:\n- {path}\n"""\ndef test_it():\n    pass\n'.encode())
    if case != "global-conversion":
        (project / ".gitattributes").write_bytes(b"* text=auto eol=lf\n*.bat text eol=crlf\n")
    _commit_fixture(project, ".")
    config = graph_config.load_config(project / "dev/tools")
    commit = trees.verify_revision(project, "HEAD")
    old, old_ids = select.read_revision(project, commit, config)

    if case == "batch":
        (project / path).unlink()
        _git(project, "checkout", "--force", "HEAD", "--", path)
    elif case == "untracked":
        path = "tests/untracked.py"
        (project / path).write_bytes(b"value = 1\n")
    elif case == "edited":
        (project / path).write_bytes(b"def result():\r\n    return 2\r\n")
    else:
        if case == "global-conversion":
            global_config = project / "global-gitconfig"
            global_config.write_bytes(b"[core]\n\tautocrlf = input\n")
            monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(global_config))
            monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        (project / path).write_bytes((project / path).read_bytes().replace(b"\n", b"\r\n"))

    current, ids = trees.read_worktree(project, config)
    if case in ("untracked", "global-conversion"):
        assert ids[path] != old_ids.get(path)
        before = (project / path).read_bytes()
        _record_target(project, launches, refused=True)
        assert (project / path).read_bytes() == before
        return

    assert b"\r\n" in (project / path).read_bytes()
    selected = select.select_tests(old, current, config, worktreeLimited=True)["selected"]
    old_key = keys.result_keys(old, old_ids, config)[TARGET]
    new_key = keys.result_keys(current, ids, config)[TARGET]
    if case == "edited":
        assert TARGET in selected and keys.key_mismatch(old_key, new_key)
        before = (project / path).read_bytes()
        _record_target(project, launches, refused=True)
        assert (project / path).read_bytes() == before
    else:
        assert ids[path] == old_ids[path] and not selected
        assert not keys.key_mismatch(old_key, new_key)
        _record_target(project, launches)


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
    tools = repository_root(Path(__file__)) / "dev/tools"
    for name in {sys.executable, shutil.which("python3") or sys.executable, shutil.which("python3.12") or sys.executable,
                 shutil.which("python3.13") or sys.executable}:
        done = subprocess.run([name, "-B", "-c", script, str(tools), str(path)], capture_output=True,
                              text=True, timeout=60, check=False)
        if done.returncode == 0 or name == sys.executable:
            assert done.returncode == 0 and done.stdout.strip() == baseline, (name, done.stderr, done.stdout)


def test_read_revision_ignores_replace_refs(repo):
    _needs_object_reads(repo)
    (repo / "src/package").mkdir(parents=True)
    (repo / "src/package/__init__.py").touch()
    initialize.init_table(repo)
    _git(repo, "add", ".")
    _git(repo, "commit", "-qm", "Configure the graph")
    config = graph_config.load_config(repo)
    head = _git(repo, "rev-parse", "HEAD").decode().strip()
    tree, ids = select.read_revision(repo, head, config)
    path = "tests/test_a.py"
    assert tree[path] == (repo / path).read_bytes()
    assert select.read_revision(repo, "HEAD", config) is None
    assert select.read_revision(repo, head.upper(), config) is None

    replaced = repo / path
    replaced.write_bytes(b"def test_a():\n    assert False\n")
    other = _git(repo, "hash-object", "-w", path).decode().strip()
    _git(repo, "replace", ids[path], other)
    assert select.read_revision(repo, head, config) == (tree, ids)

    (repo / "tests/test_later.py").write_bytes(b"def test_later():\n    pass\n")
    _git(repo, "add", "tests")
    _git(repo, "commit", "-qm", "Later")
    later = _git(repo, "rev-parse", "HEAD").decode().strip()
    _git(repo, "replace", head, later)
    assert select.read_revision(repo, head, config) == (tree, ids)


def test_the_git_snapshot_is_none_when_no_git_can_be_selected(repo, tmp_path, monkeypatch):
    assert trees.git_snapshot(repo) is not None
    _without_git(monkeypatch, tmp_path)
    assert trees.git_snapshot(repo) is None


def test_the_session_kernel_loads_once_and_refuses_a_tool_folder_without_a_plain_one(tmp_path, monkeypatch):
    kernel = paths.session_kernel()
    assert paths.session_kernel() is kernel
    api = paths.repo_root_api()
    tools = tmp_path / "tools"
    tools.mkdir()
    monkeypatch.setattr(paths, "repo_root_api", lambda: {**api, "tool_dir": lambda: str(tools)})
    for state in ("missing", "linked"):
        if state == "linked":
            from tests._windows_programs import make_symlink
            make_symlink(tools / "_session", repository_root(Path(__file__)) / "dev/tools/_session",
                         target_is_directory=True)
        monkeypatch.setattr(paths, "_KERNEL", None)
        with pytest.raises(RuntimeError, match="_session"):
            paths.session_kernel()
        assert paths._KERNEL is None


def test_the_strict_listing_names_each_blob_and_refuses_an_entry_that_is_not_a_blob(repo):
    head = trees.verify_revision(repo, "HEAD")
    assert trees.list_revision_strict(repo, head) == {"tests/test_a.py": ("100644", _blob(repo, "tests/test_a.py"))}
    _git(repo, "update-index", "--add", "--cacheinfo", f"160000,{head},vendored")
    _git(repo, "commit", "-qm", "A submodule entry")
    updated = trees.verify_revision(repo, "HEAD")
    assert _git(repo, "ls-tree", updated, "--", "vendored").splitlines() == [
        f"160000 commit {head}\tvendored".encode()]
    with pytest.raises(ValueError):
        trees.list_revision_strict(repo, updated)
    assert trees.list_revision_strict(repo, head) == {
        "tests/test_a.py": ("100644", _blob(repo, "tests/test_a.py"))}


@pytest.mark.parametrize("change", ["extra", "ignored", "missing", "modified", "linked", "mode"])
def test_the_exact_tree_refuses_any_change_to_the_committed_checkout(repo, change):
    if change == "mode" and os.name == "nt":
        pytest.skip("Windows keeps no executable bit")
    (repo / ".gitignore").write_text("*.log\n")
    _git(repo, "add", ".gitignore")
    _git(repo, "commit", "-qm", "Ignore logs")
    head = trees.verify_revision(repo, "HEAD")
    tree = graph_release.ExactTree(repo, head)
    tree.verify()                                         # known positive: the clean checkout passes twice
    target = repo / "tests" / "test_a.py"
    if change == "extra":
        (repo / "tests" / "extra.py").write_text("x = 1\n")
    elif change == "ignored":
        (repo / "run.log").write_text("an ignored leaf is still a leaf\n")
    elif change == "missing":
        target.unlink()
    elif change == "modified":
        target.write_bytes(b"def test_a():\n    assert 0\n")
    elif change == "linked":
        outside = repo.parent / "outside.py"
        outside.write_bytes(target.read_bytes())
        target.unlink()
        _make_link(target, outside)
    else:
        target.chmod(0o755)
    with pytest.raises(ValueError):
        tree.verify()
    with pytest.raises(ValueError):
        graph_release.ExactTree(repo, head)


# Declared exception (internal hook): lock_report is replaced, because it compares the graph modules this process
# loaded with the candidate's lock rows, and a scratch checkout cannot hold the modules the test process runs.
def test_a_candidate_rechecks_its_checkout_and_names_what_a_release_compares(repo, monkeypatch):

    checked = []
    monkeypatch.setattr(graph_release, "lock_report", lambda root, entries: checked.append(set(entries)))
    tree = graph_release.verify_candidate_checkout(repo)
    candidate = graph_release.Candidate(repo, tree.head, tree.tree, "mac", "3.13.1", frozenset(), frozenset(), {},
                                        frozenset(), 10, tree, {}, {})
    candidate.verify()
    assert checked == [{"tests/test_a.py"}]
    origin = candidate.origin({"PATH": "/bin"})
    assert {key: origin[key] for key in ("head", "tree", "host", "python")} == {
        "head": tree.head, "tree": tree.tree, "host": "mac", "python": "3.13.1"}
    assert "pytest" not in origin  # the version reaches origin through the Python identity in the fingerprint
    assert candidate.origin({"PATH": "/bin"}) == origin
    assert candidate.origin({"PATH": "/usr/bin"})["environment"] != origin["environment"]
    (repo / "tests" / "test_a.py").write_bytes(b"def test_a():\n    assert 0\n")
    with pytest.raises(ValueError, match=r"tests/test_a\.py"):
        candidate.verify()
    assert checked == [{"tests/test_a.py"}]
