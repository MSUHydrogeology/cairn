"""Release Bandit, exact checkout, native markers and portable sweep tests.

Guards:
- dev/tools/security.py
- dev.tools.tool_startup.load_git_reader
- dev.tools.tool_startup.captured_services
- dev.release.security_check._RepoStateError
- dev.release.security_check._load_portable_sweeps_runner
- dev.release.security_check._verify_committed_checkout
- dev.release.security_check._verify_committed_index
- dev.release.security_check.main
- dev.release.security_check.repo_state_postflight
- dev.release.security_check.repo_state_preflight
- dev.release.security_check.run_bandit
- dev.release.security_check.scan_targets
- dev/tools/_test_graph/languages/python/marks.py::read_native_marks
- dev/release/check_release_test_members.py
- dev/tools/_security/sweep/*.py
- dev.release.security_check._head_commit
- dev.release.security_check._detached_checkout
- dev.release.security_check._dirty_entries
- dev.release.security_check._fsck_from_sterile_context
- dev.release.security_check._require_checkout_root
- dev.release.security_check._run_release_bandit
- dev.release.security_check._verified_release_sweep_inputs
- dev.release.security_check.is_blocking
- dev.release.security_check.validate_report
- tests/conftest.py

Whole-file guard reasons:
dev/release/check_release_test_members.py — computed-load
dev/tools/_security/sweep/*.py — computed-load
tests/conftest.py — document
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._graph_started import graph_started_args
from tests._graph_fixture import install_graph_readers
from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from dev.release import security_check  # noqa: E402


def _bandit_available() -> bool:
    try:
        import bandit  # noqa: F401
    except ImportError:
        return False
    return True


# ---------------------------------------------------------------------------
# Phase 1 -- repository-state preflight / postflight
#
# The oracle for these is **real git**, run over a throwaway repository, with
# ``security_check.CAIRN_ROOT`` repointed at it. A stub of ``git status`` would
# be a fixture written by the same understanding the subject encodes, and the
# specific fail-open being closed here (an untracked file reading as clean) is
# a fact about git's porcelain defaults, not about Cairn's code.
# ---------------------------------------------------------------------------

def _setup_git(*args: str, cwd: Path) -> None:
    """Drive the FIXTURE repository. Deliberately not ``security_check._git``:
    that helper is the subject, and building the fixture with it would let a
    broken subject construct the state it is then asked to judge."""
    proc = subprocess.run(
        ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=master",
         "-C", str(cwd), *args],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, f"fixture git {args}: {proc.stderr}"


@pytest.fixture()
def repo(tmp_path, monkeypatch) -> Path:
    """A one-commit throwaway repository, with the subject pointed at it."""
    root = tmp_path / "candidate"
    root.mkdir()
    _setup_git("init", "-q", cwd=root)
    (root / "tracked.py").write_text("x = 1\n", encoding="utf-8")
    _setup_git("add", "tracked.py", cwd=root)
    _setup_git("commit", "-q", "-m", "fixture", cwd=root)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    return root


# Declared exception (internal hook): calls private _verify_committed_checkout on a tree altered after commit; the detached tree is built and checked by the parent in one run, so no public.
def test_nested_committed_leaf_is_verified_and_mutations_refuse(repo) -> None:
    leaf = repo / "nested" / "leaf.py"
    leaf.parent.mkdir()
    leaf.write_bytes(b"x = 2\n")
    _setup_git("add", "nested/leaf.py", cwd=repo)
    _setup_git("commit", "-qm", "nested leaf", cwd=repo)
    head = security_check._head_commit()
    security_check._verify_committed_checkout(repo, head)
    leaf.write_bytes(b"x = 3\n")
    with pytest.raises(security_check._RepoStateError, match=r"nested/leaf\.py.*" + head):
        security_check._verify_committed_checkout(repo, head)
    leaf.write_bytes(b"x = 2\n")
    extra = leaf.parent / "extra.py"
    extra.write_bytes(b"ignored = True\n")
    with pytest.raises(security_check._RepoStateError, match=r"extra=.*nested/extra\.py"):
        security_check._verify_committed_checkout(repo, head)
    extra.unlink()
    leaf.unlink()
    with pytest.raises(security_check._RepoStateError, match=r"missing=.*nested/leaf\.py"):
        security_check._verify_committed_checkout(repo, head)


# Declared exception (internal hook): calls private _verify_committed_checkout on a tree altered after commit; the detached tree is built and checked by the parent in one run, so no public.
def test_committed_mode_uses_host_capability_and_complete_index(repo) -> None:
    leaf = repo / "tracked.py"
    _setup_git("update-index", "--chmod=+x", "tracked.py", cwd=repo)
    _setup_git("commit", "-qm", "executable leaf", cwd=repo)
    head = security_check._head_commit()
    if os.name == "nt":
        # Windows mode evidence comes from the complete index/tree match.
        security_check._verify_committed_checkout(repo, head)
        _setup_git("update-index", "--chmod=-x", "tracked.py", cwd=repo)
        with pytest.raises(security_check._RepoStateError,
                           match=r"changed=.*tracked\.py"):
            security_check._verify_committed_checkout(repo, head)
    else:
        leaf.chmod(0o755)
        security_check._verify_committed_checkout(repo, head)
        leaf.chmod(0o644)
        with pytest.raises(security_check._RepoStateError,
                           match=r"tracked\.py"):
            security_check._verify_committed_checkout(repo, head)


# Declared exception (internal hook): calls private _verify_committed_index after git update-index changes a mode; the index is built by the parent, so no public route produces this drift.
def test_committed_index_refuses_mode_drift_from_tree(repo) -> None:
    expected = security_check._committed_blobs(repo, security_check._head_commit())
    _setup_git("update-index", "--chmod=+x", "tracked.py", cwd=repo)
    with pytest.raises(security_check._RepoStateError,
                       match=r"changed=.*tracked\.py"):
        security_check._verify_committed_index(repo, expected)


# Declared exception (internal hook): monkeypatches the private _git_bytes_at to return unmerged, duplicate and malformed index records; no public route produces them.
@pytest.mark.parametrize("records, field", [
    (b"100644 0123456789abcdef0123456789abcdef01234567 1\ttracked.py\0",
     "tracked.py"),
    (b"100644 0123456789abcdef0123456789abcdef01234567 0\ttracked.py\0"
     b"100644 0123456789abcdef0123456789abcdef01234567 0\ttracked.py\0",
     "tracked.py"),
    (b"not an index entry\0", "git ls-files"),
])
def test_committed_index_refuses_unmerged_duplicate_and_malformed_entries(
        monkeypatch, repo, records: bytes, field: str) -> None:
    monkeypatch.setattr(
        security_check, "_git_bytes_at",
        lambda *_args, **_kwargs: subprocess.CompletedProcess(
            args=[], returncode=0, stdout=records, stderr=b""))
    expected = {"tracked.py": ("100644", "0123456789abcdef0123456789abcdef01234567")}
    with pytest.raises(security_check._RepoStateError) as refusal:
        security_check._verify_committed_index(repo, expected)
    assert field in str(refusal.value)
    if field == "git ls-files":
        assert isinstance(refusal.value.__cause__, ValueError)


def test_preflight_passes_on_a_clean_checkout_and_returns_the_real_head(repo) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0
    expected = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True)
    assert head == expected.stdout.strip()
    assert head is not None and len(head) == 40


def test_preflight_refuses_a_modified_tracked_file(repo, capsys) -> None:
    (repo / "tracked.py").write_text("x = 2\n", encoding="utf-8")
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    assert "tracked.py" in capsys.readouterr().err


def test_preflight_refuses_an_untracked_file(repo, capsys) -> None:
    """The reproduced fail-open: ``git status --porcelain`` with git's default
    ``--untracked-files=normal`` DOES list untracked files, but the tracked-only
    check this command grew from (``--untracked-files=no``, the shape used by the
    gate-ceremony preflight) does not -- and an untracked ``.py`` under a scanned
    root is a file the release scan may open and no adopter can fetch."""
    (repo / "rogue.py").write_text("import os\n", encoding="utf-8")
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    err = capsys.readouterr().err
    assert "rogue.py" in err


def test_preflight_refuses_an_untracked_file_inside_an_untracked_directory(
        repo, capsys) -> None:
    """``--untracked-files=all`` rather than ``normal``: git's ``normal`` mode
    collapses an untracked directory to the directory name, which is still
    non-empty, so this pins the *listing* rather than only the refusal -- an
    operator has to see the file to fix it."""
    (repo / "sub").mkdir()
    (repo / "sub" / "rogue.py").write_text("import os\n", encoding="utf-8")
    rc, _head = security_check.repo_state_preflight()
    assert rc == 1
    assert "sub/rogue.py" in capsys.readouterr().err


def test_preflight_refuses_a_subdirectory_of_the_checkout(repo, monkeypatch,
                                                          capsys) -> None:
    """``git -C`` discovers upward: pointed at a subdirectory, every check below
    would answer about the enclosing repository, and the run would pass against
    a commit the invocation never named."""
    sub = repo / "nested"
    sub.mkdir()
    monkeypatch.setattr(security_check, "CAIRN_ROOT", sub)
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    captured = capsys.readouterr()
    assert str(sub) in captured.err and str(repo.resolve()) in captured.err
    assert captured.out == ""


def test_preflight_refuses_when_there_is_no_repository(tmp_path, monkeypatch,
                                                        capsys) -> None:
    bare = tmp_path / "no-repo"
    bare.mkdir()
    monkeypatch.setattr(security_check, "CAIRN_ROOT", bare)
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    captured = capsys.readouterr()
    assert str(bare) in captured.err
    assert captured.out == ""


def test_preflight_fails_closed_when_git_is_unavailable(repo, monkeypatch,
                                                         capsys) -> None:
    monkeypatch.setattr(security_check.shutil, "which", lambda _n: None)
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    err = capsys.readouterr().err
    assert "git" in err and "PATH" in err


def test_postflight_refuses_a_head_that_moved_mid_run(repo, capsys) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0 and head is not None
    (repo / "tracked.py").write_text("x = 3\n", encoding="utf-8")
    _setup_git("commit", "-q", "-a", "-m", "candidate changed", cwd=repo)
    moved = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"],
                                    text=True).strip()
    assert moved != head
    assert security_check.repo_state_postflight(head) == 1
    err = capsys.readouterr().err
    assert all(oid in err for oid in (head, moved))


def test_postflight_refuses_a_worktree_dirtied_mid_run(repo, capsys) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0 and head is not None
    (repo / "appeared.py").write_text("y = 1\n", encoding="utf-8")
    assert security_check.repo_state_postflight(head) == 1
    assert "appeared.py" in capsys.readouterr().err


def test_postflight_passes_when_nothing_moved(repo) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0 and head is not None
    assert security_check.repo_state_postflight(head) == 0


def test_scan_targets_are_explicit_files_and_name_the_expected_executables() -> None:
    """What each half of this test can and cannot do -- stated plainly, because
    the old name (``..._covering_shipped_surface``) claimed a property it did
    not have, and a test that names a property it lacks is worse than a missing
    test: it retires the question.

    * **The named literals CAN fail.** A file dropping out of the scan set
      fails them; the two skills tools below fail if the manifest union in
      ``scan_targets()`` is removed. Their oracle is path strings typed by a
      human, so there is no shared derivation with the subject.
    * **The real guard is elsewhere**: the on-disk oracle in
      ``tests/test_security_lint.py``
      (``test_every_templates_py_on_disk_is_release_scanned``), whose input
      ``scan_targets()`` never reads."""
    targets = set(security_check.scan_targets())
    assert "install/scaffold.py" in targets
    # Cairn's own bootstrap security tooling is itself scanned.
    assert "dev/release/security_check.py" in targets
    assert "install/verify_integrity.py" in targets
    assert "templates/modules/team-gated/_prose/links.py" in targets
    # content_scan is single-sourced as the content-security module script.
    assert "templates/modules/team-gated/_security/content/__init__.py" in targets
    # The session kernel: shipped verbatim to EVERY adoption via
    # _SKILLS_MAPPINGS, and release-unscanned for 63 days because no registry
    # loop reached it. This literal is genuine -- it fails if the manifest
    # union is removed from scan_targets().  It named two tools until the
    # subtraction sweep retired the lifecycle CLI and its planner.
    assert "templates/skills/_lib/session.py" in targets
    # Explicit files only -- no bare directory (the no-`-r` footgun).
    assert all(t.endswith(".py") for t in targets), targets


def _stub_bandit(monkeypatch, result):
    reader = security_check._release_reader()
    monkeypatch.setattr(security_check, "_release_reader", lambda: reader)
    monkeypatch.setattr(reader.__cairn_process__, "run_text", lambda *a, **k: result)


def test_fail_closed_when_bandit_absent(monkeypatch) -> None:
    """A missing Bandit FAILS (nonzero), unlike the dev gate's local skip --
    release evidence is unskippable."""
    class _Proc:
        returncode = 127
        stdout = ""
        stderr = "No module named bandit"

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1


def test_fail_closed_on_scanner_error(monkeypatch) -> None:
    class _Proc:
        returncode = 2
        stdout = ""
        stderr = "bandit: config error"

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1


def test_fail_closed_on_bandit_file_errors(monkeypatch) -> None:
    """A file Bandit could not OPEN is not a file Bandit found clean.

    Bandit records an unreadable/unparseable target in the JSON ``errors``
    array, scans the rest, and exits **0** -- so the rc-not-in-{0,1} branch
    never fires and the gate would print "clean over N shipped file(s)" over a
    file it never read. Fail closed."""
    class _Proc:
        returncode = 0
        stdout = json.dumps({
            "errors": [{"filename": "/nonexistent/missing_file.py",
                        "reason": "No such file or directory"}],
            "results": [],
        })
        stderr = ""

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1


def test_fail_closed_when_the_manifest_refuses(monkeypatch, capsys) -> None:
    """``install_manifest`` REFUSES a malformed mapping (two sources claiming
    one destination) by raising ValueError. The gate must report that as a
    security failure, not as a traceback -- a scan set that cannot be
    enumerated is not a scan set that came back empty."""
    fault = ValueError("fixture-duplicate-destination")
    def _refuse():
        raise fault

    monkeypatch.setattr(security_check, "scan_targets", _refuse)
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert str(fault) in err
    assert "Traceback" not in err


_CLEAN = "def test_ok():\n    assert True\n"
_SKIPPED = 'import pytest\n\n\ndef test_s():\n    pytest.skip("fixture skip")\n'
_SKIPIF_ACTIVE = (
    'import pytest\n\n\n@pytest.mark.skipif(True, reason="fixture")\n'
    "def test_si():\n    assert True\n")
_SKIPIF_INACTIVE = (
    'import pytest\n\n\n@pytest.mark.skipif(False, reason="fixture")\n'
    "def test_si():\n    assert True\n")
_XFAILED = ('import pytest\n\n\n@pytest.mark.xfail(reason="fixture")\n'
            "def test_xf():\n    assert False\n")
_XPASSED = ('import pytest\n\n\n@pytest.mark.xfail(reason="fixture")\n'
            "def test_xp():\n    assert True\n")
_IMPORTORSKIP_AT_COLLECTION = (
    'import pytest\npytest.importorskip("cairn_missing_release_fixture")\n')
_MODULE_SKIP_AT_COLLECTION = (
    'import pytest\npytest.skip("fixture module skip", '
    'allow_module_level=True)\n')


def _fixture_tree(tmp_path: Path, body: str) -> Path:
    """A throwaway tree carrying the real conftest plus one test module."""
    tests = tmp_path / "tests"
    tests.mkdir(parents=True)
    shutil.copy(CAIRN_ROOT / "tests" / "conftest.py",
                tests / "conftest.py")
    (tests / "test_fixture_outcome.py").write_text(body, encoding="utf-8")
    return tmp_path


def _child_env() -> dict:
    """This process's environment without the approval variables a graph run sets."""
    env = dict(os.environ)
    for name in ("CAIRN_APPROVED_TEST_FILES", "CAIRN_FULL_SUITE",
                 "CAIRN_RELEASE_GATE_ACTIVE"):
        env.pop(name, None)
    return env


def _child_pytest(root: Path, token: str | None) -> subprocess.CompletedProcess:
    env = _child_env()
    if token is not None:
        env["CAIRN_RELEASE_GATE_ACTIVE"] = token
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "tests", "-q",
         "-p", "no:cacheprovider", *graph_started_args(root)],
        cwd=str(root), env=env, capture_output=True, text=True, check=False,
    )


@pytest.mark.parametrize("body,label,node", [
    (_SKIPPED, "skipped", "test_s"), (_SKIPIF_ACTIVE, "skipped", "test_si"),
    (_XFAILED, "xfailed", "test_xf"), (_XPASSED, "xpassed", "test_xp"),
])
def test_release_mode_refuses_incomplete_evidence(tmp_path, body, label, node) -> None:
    root = _fixture_tree(tmp_path, body)
    proc = _child_pytest(root, "1")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert f"{label}:\n    tests/test_fixture_outcome.py::{node}" in proc.stderr


@pytest.mark.parametrize("body", [
    _IMPORTORSKIP_AT_COLLECTION,
    _MODULE_SKIP_AT_COLLECTION,
])
def test_release_mode_refuses_collection_time_skips(tmp_path, body) -> None:
    """Collection reports do not pass through runtest_logreport."""
    root = _fixture_tree(tmp_path, body)
    tests = root / "tests"
    (tests / "test_passing_control.py").write_text(
        _CLEAN, encoding="utf-8")
    proc = _child_pytest(root, "1")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "skipped:\n    tests/test_fixture_outcome.py" in proc.stderr


@pytest.mark.parametrize("body", [
    _IMPORTORSKIP_AT_COLLECTION,
    _MODULE_SKIP_AT_COLLECTION,
])
def test_collection_time_skips_remain_ordinary_without_the_token(
        tmp_path, body) -> None:
    root = _fixture_tree(tmp_path, body)
    tests = root / "tests"
    (tests / "test_passing_control.py").write_text(
        _CLEAN, encoding="utf-8")
    proc = _child_pytest(root, None)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "tests/test_fixture_outcome.py" not in proc.stderr


@pytest.mark.parametrize("body", [_SKIPPED, _SKIPIF_ACTIVE, _XFAILED, _XPASSED])
@pytest.mark.parametrize("token", [None, "", "0", "true", "yes", "2"])
def test_contributor_behaviour_is_unchanged_without_the_exact_token(
        tmp_path, body, token) -> None:
    """Invariant 2. Absent, empty, falsy, and plausible-but-wrong values all
    leave ordinary skip semantics alone -- a release posture that switches on
    by accident is one a contributor learns to work around."""
    root = _fixture_tree(tmp_path, body)
    proc = _child_pytest(root, token)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "tests/test_fixture_outcome.py" not in proc.stderr


def test_release_mode_leaves_an_inactive_skipif_marker_alone(tmp_path) -> None:
    """An outcome rule, NOT a marker census: a ``skipif`` whose condition is
    false ran normally and is not incomplete evidence. A census would refuse a
    release for a skip that never happened."""
    root = _fixture_tree(tmp_path, _SKIPIF_INACTIVE)
    proc = _child_pytest(root, "1")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "tests/test_fixture_outcome.py" not in proc.stderr


def test_release_mode_passes_a_fully_clean_session(tmp_path) -> None:
    root = _fixture_tree(tmp_path, _CLEAN)
    proc = _child_pytest(root, "1")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def test_native_marks_skip_exactly_the_marked_cases_on_the_other_host(tmp_path) -> None:
    root = tmp_path / "candidate"
    tests = root / "tests"
    tests.mkdir(parents=True)
    (root / "dev/release").mkdir(parents=True)
    shutil.copy(CAIRN_ROOT / "tests" / "conftest.py",
                tests / "conftest.py")
    shutil.copy(CAIRN_ROOT / "dev/release/check_release_test_members.py",
                root / "dev/release/check_release_test_members.py")
    install_graph_readers(CAIRN_ROOT, root)
    cases = ["shipped-admin", "shipped-binding-directory", "shipped-binding-leaf",
             "shipped-dot-git", "source-admin", "source-binding-directory",
             "source-binding-leaf", "source-dot-git"]
    body = (
        "import pytest\n"
        "@pytest.mark.parametrize('case', " + repr(cases) + ")\n"
        "@pytest.mark.native('nt', variants=" + repr(tuple(cases)) + ")\n"
        "def test_windows_reparse_points_refuse_binding_access(case):\n"
        "    assert case\n\n"
        "def test_windows_reparse_points_refuse_binding_access_unlisted():\n"
        "    assert True\n"
    )
    security_tests = tests / "security"
    security_tests.mkdir()
    (security_tests / "test_git_interpreter_binding_portable.py").write_text(body)
    proc = subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "tests", "-q",
         "-p", "no:cacheprovider", *graph_started_args(root)],
        cwd=str(root), env=_child_env(), capture_output=True, text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    if os.name == "posix":
        assert "1 passed" in proc.stdout
        assert "8 skipped" in proc.stdout
    else:
        assert "9 passed" in proc.stdout


def test_release_mode_does_not_overwrite_an_interrupted_exit_code(
        tmp_path) -> None:
    """A session that already ended non-zero keeps **its own** code. Collapsing
    pytest's 2 (interrupted) into 1 would report the more serious outcome as
    the less serious one -- and an interrupted session's skips are not the
    reason it must not ship."""
    root = _fixture_tree(tmp_path, _SKIPPED + (
        "\n\ndef test_interrupt():\n    raise KeyboardInterrupt\n"))
    proc = _child_pytest(root, "1")
    assert proc.returncode == 2, (
        f"expected pytest's INTERRUPTED (2), got {proc.returncode}\n"
        + proc.stdout + proc.stderr)
    assert "skipped:\n    tests/test_fixture_outcome.py::test_s" in proc.stderr


def test_release_mode_reports_skips_alongside_a_real_failure(tmp_path) -> None:
    root = _fixture_tree(tmp_path, _SKIPPED + (
        "\n\ndef test_f():\n    assert False\n"))
    proc = _child_pytest(root, "1")
    assert proc.returncode == 1
    assert "skipped:\n    tests/test_fixture_outcome.py::test_s" in proc.stderr


# ---------------------------------------------------------------------------
# the self-retiring allowlist
#
# The plan cell put these in ``test_security_lint.py``; that file carried
# another session's uncommitted edit at implementation time, and a path-scoped
# commit naming it would have taken their work under this message. Homed here
# instead -- ``run_bandit()``'s liveness rule lives in ``security_check.py``,
# which is this file's subject.
# ---------------------------------------------------------------------------

def _bandit_report(monkeypatch, results: list[dict]) -> None:
    class _Proc:
        returncode = 1 if results else 0
        stdout = json.dumps({"errors": [], "results": results})
        stderr = ""

    _stub_bandit(monkeypatch, _Proc())


def _finding(rel: str, test_id: str, severity: str) -> dict:
    return {"filename": str(CAIRN_ROOT / rel), "test_id": test_id,
            "issue_severity": severity, "line_number": 1,
            "issue_text": "fixture finding"}


def test_a_live_allowlist_entry_passes(monkeypatch, capsys) -> None:
    """Direction 1: the entry names a MEDIUM+ finding the scan reports, so the
    suppression is doing work and the gate is clean."""
    key = ("dev/tools/quality_check.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [_finding(*key, "MEDIUM")])
    assert security_check.run_bandit() == 0
    assert re.findall(r"\b\d+\b", capsys.readouterr().out)[-1] == str(len(security_check.ALLOWLIST))

    # Simulate the spelling returned by a native Windows Path after containment:
    # the public run_bandit path must still match the slash-keyed allowance.
    class _WindowsRelative:
        def __str__(self) -> str:
            return r"templates\skills\_lib\board.py"

        def as_posix(self) -> str:
            return "templates/skills/_lib/board.py"

    class _WindowsPath:
        def resolve(self):
            return self

        def relative_to(self, root):
            assert root == security_check.CAIRN_ROOT
            return _WindowsRelative()

    board_key = ("templates/skills/_lib/board.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST",
                        {board_key: "fixture rationale"})
    monkeypatch.setattr(
        security_check, "Path", lambda _filename: _WindowsPath())
    monkeypatch.setattr(security_check, "scan_targets", lambda: ["fixture.py"])
    windows_finding = _finding(*board_key, "MEDIUM")
    windows_finding["filename"] = r"C:\cairn\templates\skills\_lib\board.py"
    _bandit_report(monkeypatch, [windows_finding])
    assert security_check.run_bandit() == 0
    assert re.findall(r"\b\d+\b", capsys.readouterr().out)[-1] == str(len(security_check.ALLOWLIST))


def test_an_absent_allowlist_entry_fails_closed(monkeypatch, capsys) -> None:
    """Direction 2, the one this chunk adds: the scan reports nothing at that
    (file, test_id), so the entry is a standing permission for a future finding
    and the gate refuses until it is deleted."""
    key = ("dev/tools/quality_check.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [])
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert all(item in err for item in key)


def test_an_entry_matched_only_at_low_severity_is_not_live(monkeypatch,
                                                           capsys) -> None:
    """The subtle half. An entry whose finding Bandit reports at LOW filters
    nothing -- ``blocking`` never consults the allowlist below MEDIUM -- so
    counting it live would be exactly the fail-open the rule closes."""
    key = ("dev/tools/quality_check.py", "B404")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [_finding(*key, "LOW")])
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert all(item in err for item in key)


def test_liveness_never_derives_from_a_partially_scanned_report(monkeypatch,
                                                                capsys) -> None:
    """An unreadable target must not retire an entry by making its finding
    'absent'. The ``errors`` branch returns first, so the refusal is the scan
    error -- not a stale-entry verdict computed over a report that is missing
    the file the entry names."""
    key = ("dev/tools/quality_check.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})

    class _Proc:
        returncode = 0
        stdout = json.dumps({
            "errors": [{"filename": "/gone.py", "reason": "No such file"}],
            "results": [],
        })
        stderr = ""

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "gone.py" in err and "No such file" in err
    assert key[1] not in err


def test_blocking_findings_and_stale_entries_are_reported_together(
        monkeypatch, capsys) -> None:
    """One run, a complete repair list -- the same posture as main()'s phases."""
    stale = ("dev/tools/quality_check.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {stale: "fixture"})
    _bandit_report(monkeypatch, [_finding("install/scaffold.py", "B888",
                                          "HIGH")])
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert all(item in err for item in ("install/scaffold.py", "B888", "HIGH", *stale))


# ---------------------------------------------------------------------------
# "successfully parsed" must mean VALIDATED, not merely JSON
#
# The five shapes below were reproduced against this module's own bytes at
# 745c927 before the fix: three printed "Bandit clean over 78 shipped file(s)"
# and returned 0; two raised AttributeError -- non-zero, but a traceback where
# a security message was owed. Once the ALLOWLIST was emptied, liveness is
# vacuous, so report validation is the only thing between a malformed report
# and release PASS.
# ---------------------------------------------------------------------------

_WELL_FORMED_LOW = {
    "errors": [],
    "results": [{"filename": "dev/tools/quality_check.py", "test_id": "B404",
                 "issue_severity": "LOW", "line_number": 1,
                 "issue_text": "subprocess import"}],
}


@pytest.mark.parametrize("stdout,rc", [
    ("{}", 0),
    ('{"errors": [], "results": []}', 1),
    ('{"errors": [], "results": {}}', 0),
    ("[]", 0),
    ("null", 0),
    ('{"errors": [], "results": [{"test_id": "B1"}]}', 1),
    ('{"errors": {}, "results": []}', 0),
    ('{"errors": [], "results": [1]}', 1),
])
def test_a_malformed_report_fails_closed_with_a_message(
        monkeypatch, capsys, stdout, rc) -> None:
    class _Proc:
        returncode = rc
        stdout = ""
        stderr = ""

    _Proc.stdout = stdout
    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1
    captured = capsys.readouterr()
    problem = security_check.validate_report(json.loads(stdout), rc)
    assert problem and problem in captured.err
    assert captured.out == ""


@pytest.mark.parametrize("errors", [[1], [{}], [{"filename": None, "reason": "nope"}]])
def test_malformed_bandit_error_entries_fail_closed(
        monkeypatch, capsys, errors) -> None:
    class _Proc:
        returncode = 0
        stdout = json.dumps({"errors": errors, "results": []})
        stderr = ""

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    problem = security_check.validate_report(json.loads(_Proc.stdout), 0)
    assert problem and "errors[0]" in problem and problem in err


def test_an_unknown_severity_is_unclassifiable_not_low(monkeypatch,
                                                       capsys) -> None:
    """The fail-open both severity predicates in this repository share: a value
    in neither table reads as "below MEDIUM", so a renamed or added Bandit
    severity would be neither blocking nor liveness-confirming -- silently.
    Validation refuses the report instead."""
    body = json.loads(json.dumps(_WELL_FORMED_LOW))
    body["results"][0]["issue_severity"] = "CRITICAL"

    class _Proc:
        returncode = 1
        stdout = json.dumps(body)
        stderr = ""

    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "issue_severity" in err and "CRITICAL" in err


def test_a_well_formed_low_only_report_still_passes(monkeypatch, capsys) -> None:
    """The positive control, without which validation could be satisfied by
    refusing everything. Bandit exits **1** on Cairn's real surface today (125
    LOW findings, measured 2026-08-05), so rc=1 with findings present must
    remain clean -- only rc=1 with *nothing* in the report is a contradiction."""
    class _Proc:
        returncode = 1
        stdout = json.dumps(_WELL_FORMED_LOW)
        stderr = ""

    monkeypatch.setattr(security_check, "ALLOWLIST", {})
    _stub_bandit(monkeypatch, _Proc())
    assert security_check.run_bandit() == 0
    assert re.findall(r"\b\d+\b", capsys.readouterr().out)[-1] == "0"


@pytest.mark.skipif(not _bandit_available(), reason="bandit not installed")
def test_fail_closed_on_a_missing_target_with_real_bandit(tmp_path, monkeypatch) -> None:
    """The same fail-close, with the verdict coming from **real Bandit**
    rather than from a stub of it: a two-file scan set where one target does
    not exist. Two files, so it costs milliseconds."""
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(security_check, "CAIRN_ROOT", tmp_path)
    monkeypatch.setattr(security_check, "scan_targets",
                        lambda: ["ok.py", "gone.py"])
    assert security_check.run_bandit() == 1


@pytest.mark.skipif(not _bandit_available(), reason="bandit not installed")
def test_run_bandit_clean_with_bandit_present() -> None:
    # The shipped surface is clean of unallowlisted medium-or-higher findings.
    assert security_check.run_bandit() == 0


# ---------------------------------------------------------------------------
# The release run cannot be steered by the candidate it judges.
# ---------------------------------------------------------------------------

# Stands in for the detached checkout's checker: it records the commit it was
# given, the files beside it and the bytes of the one tracked file, so the test
# can see what the release run actually handed to it.
_CHILD_STUB = (
    "import json, os, sys\n"
    "from pathlib import Path\n"
    "Path(os.environ['CAIRN_TEST_CHILD_SEEN']).write_text(json.dumps({\n"
    "    'head': sys.argv[2], 'files': sorted(os.listdir('.')),\n"
    "    'isolated': bool(sys.flags.isolated),\n"
    "    'tracked': Path('tracked.py').read_text(encoding='utf-8')}),\n"
    "    encoding='utf-8')\n"
)


@pytest.mark.parametrize("setup, checker_runs", [
    pytest.param("none", True, id="no-hostile-setup"),
    pytest.param("fsck-severity-downgrade", False, id="fsck-severity-downgrade"),
    pytest.param("fsck-skiplist", False, id="fsck-skiplist"),
    pytest.param("smudge-filter", True, id="smudge-filter"),
    pytest.param("ignored-conftest", False, id="ignored-conftest"),
    pytest.param("fsmonitor-program", True, id="fsmonitor-program"),
    pytest.param("ambient-git-dir", True, id="ambient-git-dir"),
])
def test_candidate_config_filters_ignored_files_and_environment_cannot_steer_bandit(
        repo, tmp_path, monkeypatch, setup, checker_runs) -> None:
    """The release route uses the exact committed checkout and isolated child."""
    if sys.version_info[:2] != (3, 13):
        pytest.skip("release Bandit requires Python 3.13")
    monkeypatch.chdir(repo)
    seen = tmp_path / "checker-saw.json"
    hostile_ran = tmp_path / "hostile-ran"
    monkeypatch.setenv("CAIRN_TEST_CHILD_SEEN", str(seen))
    hostile = tmp_path / "hostile.py"
    hostile.write_text(
        "import pathlib, sys\n"
        f"pathlib.Path({str(hostile_ran)!r}).write_text('ran')\n"
        "sys.stdout.buffer.write(sys.stdin.buffer.read().replace(b'1', b'9'))\n",
        encoding="utf-8")
    hostile_command = f"{sys.executable} {hostile}"

    (repo / "dev/release").mkdir(parents=True)
    (repo / "dev/release/security_check.py").write_text(
        _CHILD_STUB, encoding="utf-8")
    if setup == "smudge-filter":
        (repo / ".gitattributes").write_text(
            "tracked.py filter=fixture\n", encoding="utf-8")
    _setup_git("add", "-A", cwd=repo)
    _setup_git("commit", "-q", "-m", "release candidate", cwd=repo)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True).stdout.strip()

    if setup == "smudge-filter":
        _setup_git("config", "filter.fixture.smudge", hostile_command, cwd=repo)
        _setup_git("config", "filter.fixture.clean", "cat", cwd=repo)
    elif setup == "ignored-conftest":
        (repo / ".git" / "info" / "exclude").write_text(
            "/conftest.py\n", encoding="utf-8")
        (repo / "conftest.py").write_text("# ignored override\n", encoding="utf-8")
    elif setup == "fsmonitor-program":
        _setup_git("config", "core.fsmonitor", hostile_command, cwd=repo)
    elif setup == "ambient-git-dir":
        other = tmp_path / "other"
        other.mkdir()
        _setup_git("init", "-q", cwd=other)
        (other / "elsewhere.py").write_text("y = 2\n", encoding="utf-8")
        _setup_git("add", "elsewhere.py", cwd=other)
        _setup_git("commit", "-q", "-m", "elsewhere", cwd=other)
        monkeypatch.setenv("GIT_DIR", str(other / ".git"))
    elif setup.startswith("fsck-"):
        tree = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD^{tree}"],
            capture_output=True, text=True, check=True).stdout.strip()
        payload = (f"tree {tree}\nparent {head}\n"
                   "committer T <t@t.invalid> 1700000000 +0000\n\nmalformed\n")
        bad = subprocess.run(
            ["git", "-C", str(repo), "hash-object", "-t", "commit", "-w",
             "--stdin", "--literally"], input=payload.encode(),
            capture_output=True, check=True).stdout.decode().strip()
        _setup_git("update-ref", "HEAD", bad, cwd=repo)
        if setup == "fsck-severity-downgrade":
            _setup_git("config", "fsck.missingAuthor", "ignore", cwd=repo)
        else:
            skip = tmp_path / "skip.txt"
            skip.write_text(bad + "\n", encoding="utf-8")
            _setup_git("config", "fsck.skipList", str(skip), cwd=repo)

    assert security_check.main(["--bandit", security_check._head_commit()]) == (0 if checker_runs else 1)

    saw = json.loads(seen.read_text(encoding="utf-8")) if seen.exists() else None
    steered = hostile_ran.exists() or (saw is not None and (
        saw["head"] != head or not saw["isolated"] or "conftest.py" in saw["files"]
        or saw["tracked"] != "x = 1\n"))
    assert (saw is not None, steered) == (checker_runs, False)


def test_direct_cut_sweep_uses_only_the_candidate_policy(tmp_path, monkeypatch, capsys):
    # The scratch checkout must not receive bytecode: an in-process import or a
    # subprocess that writes __pycache__ into it trips the cut sweep's
    # fail-closed tree check (seen on Windows).
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    repo = tmp_path / "cut"
    repo.mkdir()
    _setup_git("init", "-q", cwd=repo)
    _setup_git("config", "user.email", "t@t.invalid", cwd=repo)
    _setup_git("config", "user.name", "Tester", cwd=repo)
    (repo / "dev" / "tools").mkdir(parents=True)
    (repo / "dev" / "release").mkdir()
    sweep_files = tuple("dev/tools/_security/sweep/" + name for name in (
        "__init__.py", "policy.py", "workspace.py", "git.py", "results.py", "compatibility.py",
    ))
    for rel in (
        "dev/tools/security.py", *sweep_files,
        "dev/tools/tool_startup.py", *security_check._GIT_READER_PATHS, *security_check._SERVICE_PATHS,
        "dev/.cairn/portable_security_policy.json",
    ):
        dst = repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes((security_check.CAIRN_ROOT / rel).read_bytes())
    release_policy = repo / "dev/release/portable_security_policy.json"
    candidate_policy = b'{"schema":1,"gitleaks":{"fingerprints":["candidate-only-test-entry"]}}\n'
    release_policy.write_bytes(candidate_policy)
    (repo / "AGENTS.md").write_text("", encoding="utf-8")
    (repo / "a.txt").write_text("clean\n", encoding="utf-8")
    _setup_git("add", "-A", cwd=repo)
    _setup_git("commit", "-qm", "init", cwd=repo)

    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)
    real_loader = security_check._load_portable_sweeps_runner
    scanned = []

    def load_for_cut(root, sources):
        runner = real_loader(root, sources)
        assert set(runner.__cairn_sources__) == {Path(path).name for path in sweep_files}
        assert runner.__cairn_sweep_source__ == sources[sweep_files[0]]
        assert runner.PolicyError is runner.policy.PolicyError
        bound = runner._GIT_READ.__cairn_sources__
        assert set(bound) == set(runner._GIT_READ.PACKAGE_FILES)
        assert all(bound[name] == sources["dev/tools/_git_read/" + name] for name in bound)
        assert runner._ROOT_API["tool_dir"]() == root / "dev/tools"
        assert runner._ROOT_API["repo_root"]() == root
        real_main = runner.main
        real_policy = runner.load_policy

        def observe_policy(path):
            policy = real_policy(path)
            scanned.append((path, policy["gitleaks"]["fingerprints"]))
            return policy

        def adapter_absent(*_args):
            raise runner.MissingExecutable("fixture has no adapter")

        def scan(argv):
            args = runner.build_parser().parse_args(argv)
            assert args.target == "." and args.json
            release_policy.write_bytes(b'{"schema":1,"gitleaks":{"fingerprints":["changed-after-check"]}}\n')
            try:
                assert real_main(argv) == 5
            finally:
                release_policy.write_bytes(candidate_policy)
            return 0

        runner.load_policy = observe_policy
        runner.resolve_executable = adapter_absent
        runner.main = scan
        return runner

    monkeypatch.setattr(security_check, "_load_portable_sweeps_runner", load_for_cut)
    marker = tmp_path / "unexpected-source-ran"
    for rel in (*sweep_files, "dev/tools/tool_startup.py", "dev/tools/_git_read/reads.py",
                "dev/tools/_git_read/state.py", "dev/tools/_bounded/process/supervision.py",
                "dev/tools/_bounded/files/__init__.py", "dev/tools/_bounded/files/regular.py"):
        helper = repo / rel
        original = helper.read_bytes()
        helper.write_bytes(original + f"\nfrom pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n".encode())
        with monkeypatch.context() as changed:
            changed.setattr(security_check, "_dirty_entries", lambda: [])
            assert security_check.main(["--cut-sweep", head]) == 1
        assert rel in capsys.readouterr().err
        assert not marker.exists() and not scanned
        helper.write_bytes(original)

    assert security_check.main(["--cut-sweep", head]) == 0
    expected = [(release_policy, ["candidate-only-test-entry"])]
    with monkeypatch.context() as outside:
        outside.chdir(tmp_path)
        assert security_check.main(["--cut-sweep", head]) == 1
    assert scanned == expected
    for name, raw in (("invalid", b'{}\n'), ("oversized", b" " * (65536 + 1))):
        release_policy.write_bytes(raw)
        _setup_git("commit", "-qam", f"{name} release policy", cwd=repo)
        assert security_check.main(["--cut-sweep", security_check._head_commit()]) == 1
    release_policy.unlink()
    _setup_git("commit", "-qam", "missing release policy", cwd=repo)
    assert security_check.main(["--cut-sweep", security_check._head_commit()]) == 1
    assert scanned == expected
