"""Tests for the fail-closed release security check (security-hardening Chunk 7).

``release/security_check.py`` is the release-facing counterpart to the dev
Bandit gate: where the gate *skips* when Bandit is absent locally, the
release check **fails closed** -- release evidence must be unskippable.

Guards:
- release/security_check.py
- dev/release/portable_security_policy.json
- tests/conftest.py
- tests/security_manifest.py
- tests/quality_gate.py

Checks:
- Fails closed when Bandit is missing, the scanner errors, a requested file cannot be read, or a blocking finding is not allowlisted.
- Refuses to run over a checkout with tracked or untracked changes, outside the checkout root, or without a full commit id.
- Attempts every checking phase after an earlier failure, so one run reports every defect.
- Runs the checking phases from a detached worktree verified against the commit, so ignored files cannot change the verdict.
- A candidate's own Git config (a weakened object check, a monitor program), filters, ignored files or GIT_* variables cannot hide corruption or change what the record run executes.
- A local run reports INCOMPLETE and exits 5; only a join of two clean records prints PASS.
- A join refuses records for different commits, a missing native identity on either host, and repeated JSON keys.
- In release mode, refuses incomplete evidence and collection-time skips; without the exact token, behaviour is unchanged.
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path, PureWindowsPath

import pytest

from tests._repo_root import repository_root

# The strict native-evidence check records and joins only a Mac and a Windows
# host (release/security_check.py refuses any other platform by design), so
# its tests have nothing to certify on Linux.
pytestmark = pytest.mark.skipif(
    sys.platform not in {"darwin", "win32"},
    reason="the strict native-evidence check supports only the Mac and Windows",
)

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from release import security_check  # noqa: E402
from tests import security_manifest  # noqa: E402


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
    with pytest.raises(security_check._RepoStateError, match="does not match"):
        security_check._verify_committed_checkout(repo, head)
    leaf.write_bytes(b"x = 2\n")
    extra = leaf.parent / "extra.py"
    extra.write_bytes(b"ignored = True\n")
    with pytest.raises(security_check._RepoStateError, match="exactly.*paths"):
        security_check._verify_committed_checkout(repo, head)
    extra.unlink()
    leaf.unlink()
    with pytest.raises(security_check._RepoStateError, match="exactly.*paths"):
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
                           match="index does not match"):
            security_check._verify_committed_checkout(repo, head)
    else:
        leaf.chmod(0o755)
        security_check._verify_committed_checkout(repo, head)
        leaf.chmod(0o644)
        with pytest.raises(security_check._RepoStateError,
                           match="wrong executable mode"):
            security_check._verify_committed_checkout(repo, head)


# Declared exception (internal hook): calls private _verify_committed_index after git update-index changes a mode; the index is built by the parent, so no public route produces this drift.
def test_committed_index_refuses_mode_drift_from_tree(repo) -> None:
    expected = security_check._committed_blobs(repo, security_check._head_commit())
    _setup_git("update-index", "--chmod=+x", "tracked.py", cwd=repo)
    with pytest.raises(security_check._RepoStateError,
                       match="index does not match.*tracked.py"):
        security_check._verify_committed_index(repo, expected)


# Declared exception (internal hook): monkeypatches the private _git_bytes_at to return unmerged, duplicate and malformed index records; no public route produces them.
@pytest.mark.parametrize("records, message", [
    (b"100644 0123456789abcdef0123456789abcdef01234567 1\ttracked.py\0",
     "non-stage-0"),
    (b"100644 0123456789abcdef0123456789abcdef01234567 0\ttracked.py\0"
     b"100644 0123456789abcdef0123456789abcdef01234567 0\ttracked.py\0",
     "repeats path"),
    (b"not an index entry\0", "malformed stage entry"),
])
def test_committed_index_refuses_unmerged_duplicate_and_malformed_entries(
        monkeypatch, repo, records: bytes, message: str) -> None:
    monkeypatch.setattr(
        security_check, "_git_bytes_at",
        lambda *_args, **_kwargs: subprocess.CompletedProcess(
            args=[], returncode=0, stdout=records, stderr=b""))
    with pytest.raises(security_check._RepoStateError, match=message):
        security_check._verify_committed_index(repo, {"tracked.py": ("100644", "0")})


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
    assert "worktree is not clean" in capsys.readouterr().err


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
    assert "worktree is not clean" in err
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
    err = capsys.readouterr().err
    assert "not the top level of a git worktree" in err
    assert "FAIL CLOSED" in err


def test_preflight_refuses_when_there_is_no_repository(tmp_path, monkeypatch,
                                                        capsys) -> None:
    bare = tmp_path / "no-repo"
    bare.mkdir()
    monkeypatch.setattr(security_check, "CAIRN_ROOT", bare)
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    assert "FAIL CLOSED" in capsys.readouterr().err


def test_preflight_fails_closed_when_git_is_unavailable(repo, monkeypatch,
                                                         capsys) -> None:
    monkeypatch.setattr(security_check.shutil, "which", lambda _n: None)
    rc, head = security_check.repo_state_preflight()
    assert (rc, head) == (1, None)
    err = capsys.readouterr().err
    assert "git was not found on PATH" in err
    assert "FAIL CLOSED" in err


def test_postflight_refuses_a_head_that_moved_mid_run(repo, capsys) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0 and head is not None
    (repo / "tracked.py").write_text("x = 3\n", encoding="utf-8")
    _setup_git("commit", "-q", "-a", "-m", "candidate changed", cwd=repo)
    assert security_check.repo_state_postflight(head) == 1
    assert "HEAD moved during the run" in capsys.readouterr().err


def test_postflight_refuses_a_worktree_dirtied_mid_run(repo, capsys) -> None:
    rc, head = security_check.repo_state_preflight()
    assert rc == 0 and head is not None
    (repo / "appeared.py").write_text("y = 1\n", encoding="utf-8")
    assert security_check.repo_state_postflight(head) == 1
    assert "modified during the run" in capsys.readouterr().err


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
    assert "release/security_check.py" in targets
    assert "install/verify_integrity.py" in targets
    assert "templates/modules/team-gated/link_check.py" in targets
    # content_scan is single-sourced as the content-security module script.
    assert "templates/modules/team-gated/content_scan.py" in targets
    # The session kernel: shipped verbatim to EVERY adoption via
    # _SKILLS_MAPPINGS, and release-unscanned for 63 days because no registry
    # loop reached it. This literal is genuine -- it fails if the manifest
    # union is removed from scan_targets().  It named two tools until the
    # subtraction sweep retired the lifecycle CLI and its planner.
    assert "templates/skills/_lib/session.py" in targets
    # Explicit files only -- no bare directory (the no-`-r` footgun).
    assert all(t.endswith(".py") for t in targets), targets


def test_fail_closed_when_bandit_absent(monkeypatch) -> None:
    """A missing Bandit FAILS (nonzero), unlike the dev gate's local skip --
    release evidence is unskippable."""
    class _Proc:
        returncode = 127
        stdout = ""
        stderr = "No module named bandit"

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1


def test_fail_closed_on_scanner_error(monkeypatch) -> None:
    class _Proc:
        returncode = 2
        stdout = ""
        stderr = "bandit: config error"

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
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

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1


def test_fail_closed_when_the_manifest_refuses(monkeypatch, capsys) -> None:
    """``install_manifest`` REFUSES a malformed mapping (two sources claiming
    one destination) by raising ValueError. The gate must report that as a
    security failure, not as a traceback -- a scan set that cannot be
    enumerated is not a scan set that came back empty."""
    def _refuse():
        raise ValueError("destination-ownership conflict")

    monkeypatch.setattr(security_check, "scan_targets", _refuse)
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "cannot enumerate the shipped surface" in err
    assert "FAIL CLOSED" in err


# ---------------------------------------------------------------------------
# Phases 3-4 -- the release-mode suite, the quality gate, and env propagation
# ---------------------------------------------------------------------------

def _spy_run(monkeypatch, rc: int = 0):
    """Replace ``subprocess.run`` inside the subject and record every call."""
    calls: list[dict] = []

    class _Proc:
        returncode = rc

    def _fake(cmd, **kwargs):
        calls.append({"cmd": list(cmd), "env": kwargs.get("env"),
                      "cwd": kwargs.get("cwd")})
        return _Proc()

    monkeypatch.setattr(security_check.subprocess, "run", _fake)
    return calls


def test_the_release_token_reaches_both_direct_children(monkeypatch) -> None:
    """**The direct half.** Both phase-3 and phase-4 children are handed the
    token EXPLICITLY and at the EXACT recognized value.

    This half is necessary and **not sufficient**: an implementation that built
    a correct dict here and still stripped the token from the real child would
    pass. The sufficient check is
    ``test_a_skipping_grandchild_makes_the_quality_gate_phase_nonzero``, which
    drives the genuine ``quality_gate -> pytest`` grandchild path."""
    calls = _spy_run(monkeypatch, rc=0)
    assert security_check.run_suite() == 0
    assert security_check.run_quality_gate() == 0
    assert len(calls) == 2
    for call in calls:
        env = call["env"]
        assert env is not None, (
            "the child environment must be passed EXPLICITLY, not inherited -- "
            f"{call['cmd']}")
        assert env[security_check.RELEASE_GATE_ENV] == \
            security_check.RELEASE_GATE_VALUE
        assert env["PYTHONDONTWRITEBYTECODE"] == "1"
        assert env["PYTEST_ADDOPTS"] == "-p no:cacheprovider"
        # A superset of the operator's environment: the quality gate's
        # order-independence sub-gate launches pytest as a grandchild with an
        # env= copied from this one, so anything dropped here never reaches it.
        assert set(os.environ) - {security_check.RELEASE_GATE_ENV} <= set(env)


def test_setting_the_token_does_not_leak_into_this_process(monkeypatch) -> None:
    """Built from a **copy**. A mutation of ``os.environ`` would make the
    parent's own pytest session release-mode too, and would survive into the
    Bandit and check_cairn phases that must not see it."""
    monkeypatch.delenv(security_check.RELEASE_GATE_ENV, raising=False)
    _spy_run(monkeypatch, rc=0)
    security_check.run_suite()
    assert security_check.RELEASE_GATE_ENV not in os.environ


def test_a_nonzero_suite_exit_is_a_refusal(monkeypatch, capsys) -> None:
    """Including the exits that are not test failures: pytest 4 is a usage
    error and 5 is "no tests collected" -- absent evidence, not a clean gate."""
    for rc in (1, 4, 5):
        _spy_run(monkeypatch, rc=rc)
        assert security_check.run_suite() == 1, rc
        assert f"exited {rc}" in capsys.readouterr().err


def test_suite_fails_closed_when_the_tests_directory_is_absent(
        tmp_path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(security_check, "CAIRN_ROOT", tmp_path)
    assert security_check.run_suite() == 1
    assert "fail closed" in capsys.readouterr().err


def test_suite_fails_closed_when_the_interpreter_cannot_be_spawned(
        monkeypatch, capsys) -> None:
    def _boom(*_a, **_k):
        raise OSError("Exec format error")

    monkeypatch.setattr(security_check.subprocess, "run", _boom)
    assert security_check.run_suite() == 1
    assert "cannot run the suite" in capsys.readouterr().err


def test_check_cairn_fails_closed_when_the_interpreter_cannot_be_spawned(
        monkeypatch, capsys) -> None:
    def _boom(*_a, **_k):
        raise OSError("Exec format error")

    monkeypatch.setattr(security_check.subprocess, "run", _boom)
    assert security_check.run_check_cairn() == 1
    assert "cannot run check_cairn" in capsys.readouterr().err


def test_quality_gate_fails_closed_when_the_script_is_absent(
        tmp_path, monkeypatch, capsys) -> None:
    (tmp_path / "tests").mkdir()
    monkeypatch.setattr(security_check, "CAIRN_ROOT", tmp_path)
    assert security_check.run_quality_gate() == 1
    assert "missing -- fail closed" in capsys.readouterr().err


def test_a_nonzero_quality_gate_exit_is_a_refusal(monkeypatch, capsys) -> None:
    _spy_run(monkeypatch, rc=1)
    assert security_check.run_quality_gate() == 1
    assert "quality_gate exited 1" in capsys.readouterr().err


# Declared exception (internal hook): monkeypatches run_bandit to raise; a phase crash cannot be produced through the public run.
def test_phase_exception_is_labelled_and_later_phases_and_postflight_run(
        monkeypatch, capsys) -> None:
    ran: list[str] = []

    def _boom():
        ran.append("bandit")
        raise RuntimeError("fixture boom")

    monkeypatch.setattr(security_check, "run_bandit", _boom)
    monkeypatch.setattr(
        security_check, "run_check_cairn",
        lambda: (ran.append("cairn"), 0)[1])
    monkeypatch.setattr(
        security_check, "run_suite", lambda: (ran.append("suite"), 0)[1])
    monkeypatch.setattr(
        security_check, "run_quality_gate", lambda: (ran.append("qg"), 0)[1])
    monkeypatch.setattr(
        security_check, "repo_state_postflight",
        lambda _h: (ran.append("postflight"), 0)[1])

    assert security_check._run_bound_phases("a" * 40) == 1
    assert ran == ["bandit", "cairn", "suite", "qg", "postflight"]
    err = capsys.readouterr().err
    assert "phase bandit raised RuntimeError" in err
    assert "fixture boom" in err


# Declared exception (internal hook): monkeypatches run_bandit to raise; a phase crash cannot be produced through the public run.
def test_phase_interrupt_is_not_normalized(monkeypatch) -> None:
    monkeypatch.setattr(
        security_check, "run_bandit",
        lambda: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        security_check._run_bound_phases("a" * 40)


def _synthetic_local_record(
        platform_name: str, head: str, nonce: str, *,
        portable_id: str = "tests/test_probe.py::test_portable",
        excluded: dict | None = None) -> dict:
    host_tag = "nt" if platform_name == "win32" else "posix"
    os_name = "nt" if host_tag == "nt" else "posix"
    native_by_id = security_check.NATIVE_POLICY_BY_ID
    ids = sorted(set(native_by_id) | {portable_id})
    orders = {}
    for label, seed in (("default", None), ("seed-0", 0)):
        outcomes = []
        for nodeid in ids:
            native = native_by_id.get(nodeid)
            if native is None or native[0] == host_tag:
                status = "PASS"
                phases = {name: {"outcome": "passed", "wasxfail": False}
                          for name in ("setup", "call", "teardown")}
            else:
                status = "SKIP"
                phases = {
                    "setup": {"outcome": "skipped", "wasxfail": False},
                    "teardown": {"outcome": "passed", "wasxfail": False},
                }
            outcomes.append({"nodeid": nodeid, "status": status,
                             "phases": phases})
        orders[label] = {"label": label, "seed": seed,
                         "collection_ids": list(ids), "outcomes": outcomes}
    return {
        "schema": 1,
        "kind": "cairn-native-local-v1",
        "head": head,
        "platform": platform_name,
        "os_name": os_name,
        "python": [3, 13, 0],
        "policy_id": security_check.NATIVE_ONLY_POLICY_ID,
        "nonce": nonce,
        "phases": {
            "bandit": "PASS", "check_cairn": "PASS",
            "release-mode suite": "PASS", "quality_gate": "PASS",
        },
        "orders": orders,
        "excluded": excluded if excluded is not None else {
            "files": sorted(security_check._RELEASE_EXCLUDED), "count": 1020},
    }


def _track_synthetic_files(monkeypatch) -> set[str]:
    """Give synthetic join records their matching tracked-file inventory."""
    record = _synthetic_local_record("darwin", "c" * 40, "a" * 64)
    files = {node.split("::", 1)[0]
             for node in record["orders"]["default"]["collection_ids"]}
    files.update(security_check._RELEASE_EXCLUDED)
    monkeypatch.setattr(security_check, "_tracked_test_files",
                        lambda _head: set(files))
    return files


# Declared exception (internal hook): reads the committed tree to isolate the
# filename filter; public --join exercises this filter with the whole manifest.
def test_tracked_test_file_filter_uses_only_committed_test_paths(
        tmp_path, monkeypatch) -> None:
    root = tmp_path / "candidate"
    paths = {
        "tests/nested/test_deep.py": "",
        "tests/security/example_test.py": "",
        "tests/_helper.py": "",
        "tests/fixtures/sample_fixture.py": "",
        "docs/test_document.py": "",
    }
    for rel, body in paths.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    _setup_git("init", "-q", cwd=root)
    _setup_git("add", "-A", cwd=root)
    _setup_git("commit", "-q", "-m", "tracked test filter fixture", cwd=root)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    head = security_check._head_commit()
    assert security_check._tracked_test_files(head) == {
        "tests/nested/test_deep.py",
        "tests/security/example_test.py",
    }


def test_join_reports_shipped_only_selection(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    _track_synthetic_files(monkeypatch)
    head = "c" * 40
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    mac, windows = tmp_path / "mac.json", tmp_path / "windows.json"
    mac.write_text(json.dumps(_synthetic_local_record("darwin", head, "a" * 64)),
                   encoding="utf-8")
    windows.write_text(json.dumps(_synthetic_local_record("win32", head, "b" * 64)),
                       encoding="utf-8")

    assert security_check.main(["--join", str(mac), str(windows)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert any(line ==
               f"security_check: PASS (shipped-only) -- Mac and Windows evidence joined at {head}."
               for line in lines)
    assert "NOT CERTIFIED (shipped-only release selection): 1020 tests in 16 files were not run. They run when their own files change." in lines
    assert [line for line in lines if line.startswith("  tests/")] == [
        f"  {path}" for path in sorted(security_check._RELEASE_EXCLUDED)
    ]


@pytest.mark.parametrize("fault", [
    "tracked-uncollected", "collected-untracked", "listed-untracked",
    "host-counts-differ",
])
def test_join_refuses_a_tracked_selection_mismatch(
        tmp_path, monkeypatch, capsys, fault) -> None:
    _pretend_python_313(monkeypatch)
    tracked = _track_synthetic_files(monkeypatch)
    head = "c" * 40
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    mac_record = _synthetic_local_record("darwin", head, "a" * 64)
    windows_record = _synthetic_local_record("win32", head, "b" * 64)
    if fault == "tracked-uncollected":
        tracked.add("tests/test_tracked_extra.py")
    elif fault == "collected-untracked":
        node = "tests/test_untracked_extra.py::test_extra"
        phases = {name: {"outcome": "passed", "wasxfail": False}
                  for name in ("setup", "call", "teardown")}
        for record in (mac_record, windows_record):
            for order in record["orders"].values():
                order["collection_ids"].append(node)
                order["outcomes"].append({
                    "nodeid": node, "status": "PASS", "phases": phases,
                })
    elif fault == "listed-untracked":
        tracked.remove(sorted(security_check._RELEASE_EXCLUDED)[0])
    elif fault == "host-counts-differ":
        windows_record["excluded"]["count"] += 1
    mac, windows = tmp_path / "mac.json", tmp_path / "windows.json"
    mac.write_text(json.dumps(mac_record), encoding="utf-8")
    windows.write_text(json.dumps(windows_record), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert "refused" in capsys.readouterr().err


def _pretend_python_313(monkeypatch) -> None:
    """Exercise the strict 3.13 record path on any supported test interpreter."""
    from types import SimpleNamespace

    monkeypatch.setattr(
        security_check, "sys",
        SimpleNamespace(version_info=(3, 13, 0), platform=sys.platform,
                        stdout=sys.stdout, stderr=sys.stderr),
    )


# Declared exception (internal hook): exercises the isolated collect-only
# measurement helper, which has no public route short of a complete --record.
def test_excluded_test_measurement_counts_and_refuses_incomplete_files(
        tmp_path, monkeypatch) -> None:
    root = tmp_path / "candidate"
    tests = root / "tests"
    tests.mkdir(parents=True)
    one = "tests/test_excluded_one.py"
    two = "tests/test_excluded_two.py"
    one_path, two_path = root / one, root / two
    one_path.write_text(
        "def test_first():\n    assert True\n\n"
        "def test_second():\n    assert True\n", encoding="utf-8")
    two_path.write_text("# no tests\n", encoding="utf-8")

    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED", frozenset({one}))
    measured = security_check._measure_excluded_tests(root)
    assert measured == {"files": [one], "count": 2}

    with monkeypatch.context() as empty:
        empty.setattr(security_check, "_RELEASE_EXCLUDED", frozenset())
        empty.setattr(security_check.subprocess, "run",
                      lambda *args, **kwargs: pytest.fail("empty list ran pytest"))
        assert security_check._measure_excluded_tests(root) == {
            "files": [], "count": 0,
        }

    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED",
                        frozenset({one, two}))
    with pytest.raises(ValueError, match="no test IDs"):
        security_check._measure_excluded_tests(root)

    two_path.write_text("def test_syntax(:\n    pass\n", encoding="utf-8")
    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED", frozenset({two}))
    with pytest.raises(ValueError, match="collection failed"):
        security_check._measure_excluded_tests(root)

    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED",
                        frozenset({"tests/test_missing.py"}))
    with pytest.raises(ValueError, match="not a file"):
        security_check._measure_excluded_tests(root)


def _first_roster_row_per_host_and_file() -> list[tuple[str, str]]:
    """One roster row for each (host, test file): 36 cases, not 713.

    The join refuses a missing identity by comparing sets, and every case below
    re-checks the whole roster, so more rows add count, not coverage. Cut on
    2026-11-10 (Maintainer: fewer tests that do not test a promise).
    """
    seen: set[tuple[str, str]] = set()
    rows: list[tuple[str, str]] = []
    for host, nodeid in security_manifest.NATIVE_ONLY_NODE_IDS:
        key = (host, nodeid.split("::", 1)[0])
        if key not in seen:
            seen.add(key)
            rows.append((host, nodeid))
    return rows


@pytest.mark.parametrize(
    ("host_tag", "nodeid"),
    _first_roster_row_per_host_and_file(),
    ids=lambda value: value.replace("/", "_").replace("::", "-")[:120],
)
def test_join_refuses_each_native_identity_missing_from_all_host_orders(
        tmp_path, monkeypatch, capsys, host_tag: str, nodeid: str) -> None:
    """A sampled roster member, removed from both host records, is refused.

    One roster row per host and test file is a separate real-join omission
    control (the full roster has 713 rows).

    The expected set comes from the reviewed source tuple, before any records
    are built or mutated. Each parametrized case gets its own temporary copy;
    the same identity is removed from both orders in both host records, so no
    order or counterpart-set mismatch can explain refusal. These are
    record-validation runs, not suite executions.
    """
    from tests import security_manifest

    _pretend_python_313(monkeypatch)
    head = "c" * 40
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    expected_by_host = security_manifest.validated_native_only_nodes()
    expected_rows = security_manifest.NATIVE_ONLY_NODE_IDS
    expected_ids = {expected_node for _expected_host, expected_node
                    in expected_rows}
    assert nodeid in expected_ids
    assert (host_tag, nodeid) in expected_rows
    assert nodeid in expected_by_host[host_tag]
    assert expected_ids == set().union(*expected_by_host.values())

    mac_record = _synthetic_local_record("darwin", head, "a" * 64)
    windows_record = _synthetic_local_record("win32", head, "b" * 64)
    records = {"posix": mac_record, "nt": windows_record}
    expected_collected = expected_ids | {
        "tests/test_probe.py::test_portable"}
    for record in records.values():
        for order in record["orders"].values():
            assert set(order["collection_ids"]) == expected_collected
            assert {row["nodeid"] for row in order["outcomes"]} == expected_collected

    for record in records.values():
        for order in record["orders"].values():
            order["collection_ids"].remove(nodeid)
            order["outcomes"] = [
                row for row in order["outcomes"] if row["nodeid"] != nodeid
            ]
    expected_after = expected_collected - {nodeid}
    all_order_sets = []
    for record in records.values():
        for order in record["orders"].values():
            assert set(order["collection_ids"]) == expected_after
            assert {row["nodeid"] for row in order["outcomes"]} == expected_after
            all_order_sets.append(set(order["collection_ids"]))
    assert all(order_ids == expected_after for order_ids in all_order_sets)

    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"
    mac.write_text(json.dumps(mac_record), encoding="utf-8")
    windows.write_text(json.dumps(windows_record), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert capsys.readouterr().err.strip() == (
        "security_check: join refused (local record omits fixed native IDs) "
        "-- FAIL CLOSED."
    )


def test_missing_native_roster_control_is_specific(
        tmp_path, monkeypatch, capsys) -> None:
    """A valid pair passes; identical omissions fail only while roster is fixed."""
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    from tests import security_manifest

    host_tag, nodeid = security_manifest.NATIVE_ONLY_NODE_IDS[0]
    assert nodeid in security_manifest.validated_native_only_nodes()[host_tag]
    mac_record = _synthetic_local_record("darwin", head, "a" * 64)
    windows_record = _synthetic_local_record("win32", head, "b" * 64)
    records = {"posix": mac_record, "nt": windows_record}
    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"

    def _write_pair() -> None:
        mac.write_text(json.dumps(mac_record), encoding="utf-8")
        windows.write_text(json.dumps(windows_record), encoding="utf-8")

    _write_pair()
    assert security_check.main(["--join", str(mac), str(windows)]) == 0
    assert "PASS" in capsys.readouterr().out

    for record in records.values():
        for order in record["orders"].values():
            order["collection_ids"].remove(nodeid)
            order["outcomes"] = [
                row for row in order["outcomes"] if row["nodeid"] != nodeid
            ]
    _write_pair()
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert capsys.readouterr().err.strip() == (
        "security_check: join refused (local record omits fixed native IDs) "
        "-- FAIL CLOSED."
    )

    # With the exact same matched collections but all remaining outcomes
    # passed, disabling the fixed-roster maps makes the omission join. This is
    # a negative test control, not a production option or path.
    for record in records.values():
        for order in record["orders"].values():
            for row in order["outcomes"]:
                row["status"] = "PASS"
                row["phases"] = {
                    name: {"outcome": "passed", "wasxfail": False}
                    for name in ("setup", "call", "teardown")
                }
    _write_pair()
    with monkeypatch.context() as control:
        control.setattr(security_check, "_NATIVE_POLICY",
                        {"nt": frozenset(), "posix": frozenset()})
        control.setattr(security_check, "NATIVE_POLICY_BY_ID", {})
        control.setattr(security_check, "NATIVE_POLICY_ROWS", ())
        assert security_check.main(["--join", str(mac), str(windows)]) == 0
    assert "PASS" in capsys.readouterr().out


def test_join_main_accepts_one_complete_native_record_per_host(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"
    mac.write_text(json.dumps(_synthetic_local_record("darwin", head, "a" * 64)))
    windows.write_text(json.dumps(_synthetic_local_record("win32", head, "b" * 64)))
    assert security_check.main(["--join", str(mac), str(windows)]) == 0
    output = capsys.readouterr().out
    assert "PASS" in output and head in output


@pytest.mark.parametrize("object_format", ["sha1", "sha256"])
def test_public_join_accepts_real_git_object_formats(
        tmp_path, monkeypatch, capsys, object_format: str) -> None:
    """The public join binds valid host records to real SHA-1/SHA-256 HEADs."""
    _pretend_python_313(monkeypatch)
    root = tmp_path / "candidate"
    root.mkdir()
    _setup_git("init", "-q", f"--object-format={object_format}", cwd=root)
    (root / "tracked.py").write_text("value = 1\n", encoding="utf-8")
    _setup_git("add", "tracked.py", cwd=root)
    _setup_git("commit", "-q", "-m", f"{object_format} fixture", cwd=root)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    _track_synthetic_files(monkeypatch)
    head = security_check._head_commit()
    assert len(head) == security_check._OBJECT_FORMAT_WIDTH[object_format]

    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"
    mac.write_text(json.dumps(
        _synthetic_local_record("darwin", head, "a" * 64)), encoding="utf-8")
    windows.write_text(json.dumps(
        _synthetic_local_record("win32", head, "b" * 64)), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 0
    output = capsys.readouterr().out
    assert "PASS" in output and head in output


@pytest.mark.parametrize("fault", [
    "missing-id", "duplicate-outcome", "wrong-sha", "wrong-platform",
    "roster-drift", "failed-phase", "substituted-order", "portable-skip",
    "malformed-head-width", "malformed-head-hex", "malformed-head-type",
    "missing-excluded", "listed-name-missing", "shipped-file-added",
    "excluded-count-zero", "excluded-count-bool", "excluded-count-too-small",
    "order-collected-excluded",
])
def test_join_main_refuses_mutated_native_records(
        tmp_path, monkeypatch, capsys, fault) -> None:
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    mac_record = _synthetic_local_record("darwin", head, "a" * 64)
    windows_record = _synthetic_local_record("win32", head, "b" * 64)
    if fault == "missing-id":
        mac_record["orders"]["default"]["collection_ids"].pop()
        mac_record["orders"]["default"]["outcomes"].pop()
    elif fault == "duplicate-outcome":
        rows = mac_record["orders"]["default"]["outcomes"]
        rows.append(rows[-1].copy())
    elif fault == "wrong-sha":
        windows_record["head"] = "d" * 40
    elif fault == "wrong-platform":
        windows_record["platform"] = "darwin"
        windows_record["os_name"] = "posix"
    elif fault == "roster-drift":
        mac_record["policy_id"] = "sha256:" + "0" * 64
    elif fault == "failed-phase":
        windows_record["phases"]["quality_gate"] = "FAIL"
    elif fault == "substituted-order":
        mac_record["orders"]["default"]["label"] = "seed-0"
    elif fault == "portable-skip":
        row = next(row for row in mac_record["orders"]["default"]["outcomes"]
                   if row["nodeid"].endswith("::test_portable"))
        row["status"] = "SKIP"
        row["phases"] = {
            "setup": {"outcome": "skipped", "wasxfail": False},
            "teardown": {"outcome": "passed", "wasxfail": False},
        }
    elif fault == "malformed-head-width":
        mac_record["head"] = "c" * 39
    elif fault == "malformed-head-hex":
        mac_record["head"] = "g" * 40
    elif fault == "malformed-head-type":
        mac_record["head"] = 123
    elif fault == "missing-excluded":
        mac_record.pop("excluded")
    elif fault == "listed-name-missing":
        mac_record["excluded"]["files"].pop()
    elif fault == "shipped-file-added":
        mac_record["excluded"]["files"].append(
            "tests/test_security_marker.py")
        mac_record["excluded"]["files"].sort()
    elif fault == "excluded-count-zero":
        mac_record["excluded"]["count"] = 0
    elif fault == "excluded-count-bool":
        mac_record["excluded"]["count"] = True
    elif fault == "excluded-count-too-small":
        mac_record["excluded"]["count"] = len(mac_record["excluded"]["files"]) - 1
    elif fault == "order-collected-excluded":
        excluded_id = sorted(security_check._RELEASE_EXCLUDED)[0] + "::test_added"
        phases = {name: {"outcome": "passed", "wasxfail": False}
                  for name in ("setup", "call", "teardown")}
        for order in mac_record["orders"].values():
            order["collection_ids"].append(excluded_id)
            order["outcomes"].append({
                "nodeid": excluded_id, "status": "PASS", "phases": phases,
            })
    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"
    mac.write_text(json.dumps(mac_record), encoding="utf-8")
    windows.write_text(json.dumps(windows_record), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert "refused" in capsys.readouterr().err


def test_join_accepts_only_zero_count_for_an_empty_exclusion_list(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED", frozenset())
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    empty = {"files": [], "count": 0}
    mac_record = _synthetic_local_record("darwin", head, "a" * 64,
                                         excluded=empty)
    windows_record = _synthetic_local_record("win32", head, "b" * 64,
                                             excluded=empty)
    mac, windows = tmp_path / "mac.json", tmp_path / "windows.json"
    mac.write_text(json.dumps(mac_record), encoding="utf-8")
    windows.write_text(json.dumps(windows_record), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 0
    empty_output = capsys.readouterr().out
    assert "security_check: PASS --" in empty_output
    assert "NOT CERTIFIED" not in empty_output
    assert "shipped-only" not in empty_output

    mac_record["excluded"] = {
        "files": ["tests/test_fixture_nonempty.py"], "count": 1,
    }
    mac.write_text(json.dumps(mac_record), encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert "refused" in capsys.readouterr().err


def test_join_rejects_duplicate_json_keys_recursively(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    _track_synthetic_files(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    mac = tmp_path / "mac.json"
    windows = tmp_path / "windows.json"
    mac.write_text('{"outer":{"schema":1,"schema":1}}', encoding="utf-8")
    windows.write_text(json.dumps(_synthetic_local_record("win32", head, "b" * 64)),
                       encoding="utf-8")
    assert security_check.main(["--join", str(mac), str(windows)]) == 1
    assert "duplicate JSON object key" in capsys.readouterr().err


def test_main_refuses_when_only_the_postflight_fails(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, "b" * 40))
    def _run(_head, context, summary):
        summary.write_text(json.dumps(_synthetic_local_record(
            sys.platform, "b" * 40, context["nonce"])), encoding="utf-8")
        return 0
    monkeypatch.setattr(security_check, "_run_in_detached_checkout", _run)
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 1)
    assert security_check.main(["--record", str(
        tmp_path / "postflight-record.json")]) == 1
    assert "FAIL" in capsys.readouterr().err


def test_main_stops_at_a_failed_preflight_and_runs_no_phase(
        tmp_path, monkeypatch) -> None:
    """The preflight *stops the command*. Scanning a dirty tree and then
    reporting the dirt would waste a five-minute run and, worse, print scanner
    output an operator could mistake for release evidence."""
    _pretend_python_313(monkeypatch)
    ran: list[str] = []
    for name in ("run_bandit", "run_check_cairn", "run_suite",
                 "run_quality_gate"):
        monkeypatch.setattr(security_check, name,
                            (lambda n: lambda: (ran.append(n), 0)[1])(name))
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (1, None))
    assert security_check.main(["--record", str(
        tmp_path / "preflight-record.json")]) == 1
    assert ran == []


def test_main_reports_local_incomplete_and_exit_five(
        tmp_path, monkeypatch, capsys) -> None:
    """A successful single-host run writes a record but cannot print PASS."""
    _pretend_python_313(monkeypatch)
    head = "c" * 40
    detached: list[str] = []
    monkeypatch.setattr(security_check, "repo_state_preflight",
                        lambda: (0, head))
    def _run(bound, context, summary):
        detached.append(bound)
        summary.write_text(json.dumps(_synthetic_local_record(
            sys.platform, head, context["nonce"])), encoding="utf-8")
        return 0
    monkeypatch.setattr(security_check, "_run_in_detached_checkout", _run)
    monkeypatch.setattr(security_check, "repo_state_postflight", lambda _h: 0)
    output = tmp_path / "local-record.json"
    assert security_check.main(["--record", str(output)]) == 5
    assert detached == [head]
    out = capsys.readouterr().out
    assert "INCOMPLETE" in out and "PASS" not in out and head in out
    assert json.loads(output.read_text(encoding="utf-8"))["head"] == head


# Declared exception (internal hook): runs the public record and join entrypoints, but a tree byte change is injected between the detached materialization and the child through a subproces.
def test_committed_fixture_connects_real_record_and_join_entrypoints(
        tmp_path, monkeypatch, capfd) -> None:
    """Run the actual runner over a committed, deliberately tiny fixture."""
    if sys.version_info[:2] != (3, 13):
        pytest.skip("connected strict-runner fixture requires Python 3.13")
    if sys.platform not in {"darwin", "win32"}:
        pytest.skip("strict local fixture records require a native host")

    from importlib.util import module_from_spec, spec_from_file_location

    root, fixture_policy_id, fixture_nodeids = _connected_runner_fixture(tmp_path)
    fixture_excluded = "tests/test_security_fixture_excluded.py"
    policy_path = root / "tests" / "security_manifest.py"
    spec = spec_from_file_location("_connected_security_fixture_manifest", policy_path)
    assert spec is not None and spec.loader is not None
    fixture_manifest = module_from_spec(spec)
    spec.loader.exec_module(fixture_manifest)
    fixture_nodes = fixture_manifest.validated_native_only_nodes()
    fixture_rows = tuple((host, nodeid)
                         for host in ("nt", "posix")
                         for nodeid in sorted(fixture_nodes[host]))
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    monkeypatch.setattr(security_check, "_RELEASE_EXCLUDED",
                        frozenset({fixture_excluded}))
    monkeypatch.setattr(security_check, "NATIVE_ONLY_POLICY_ID", fixture_policy_id)
    monkeypatch.setattr(security_check, "_NATIVE_POLICY", fixture_nodes)
    monkeypatch.setattr(security_check, "NATIVE_POLICY_ROWS", fixture_rows)
    monkeypatch.setattr(
        security_check, "NATIVE_POLICY_BY_ID",
        {nodeid: (host, nodeid) for host, nodeid in fixture_rows},
    )

    # The real preflight refuses a byte change before any phase or record is
    # produced. Restore the exact committed bytes, then use the same entrypoint
    # for the positive connected run.
    changed_fixture_test = root / "tests" / "test_security_fixture.py"
    committed_fixture_test = changed_fixture_test.read_bytes()
    changed_fixture_test.write_bytes(committed_fixture_test + b"# modified\n")
    refused_record = tmp_path / "dirty-record.json"
    assert security_check.main(["--record", str(refused_record)]) == 1
    assert not refused_record.exists()
    assert "worktree is not clean" in capfd.readouterr().err
    changed_fixture_test.write_bytes(committed_fixture_test)

    # Change a tracked byte only after the real runner has materialized and
    # verified its detached worktree, immediately before it launches the
    # committed child. The subprocess still runs; the child's preflight and
    # the parent's detached-tree verification must both refuse the change.
    detached_mutations: list[tuple[Path, bytes, bytes]] = []
    real_subprocess_run = subprocess.run

    def _mutate_detached_before_child(command, *args, **kwargs):
        if (isinstance(command, (list, tuple)) and len(command) > 2
                and command[2] == security_check._BOUND_HEAD_ARG
                and not detached_mutations):
            checkout = Path(kwargs["cwd"])
            path = checkout / "tests" / "test_security_fixture.py"
            original = path.read_bytes()
            changed = original + b"# detached byte mutation\n"
            assert changed != original
            path.write_bytes(changed)
            detached_mutations.append((path, original, changed))
        return real_subprocess_run(command, *args, **kwargs)

    detached_record = tmp_path / "detached-mutated-record.json"
    with monkeypatch.context() as mutation:
        mutation.setattr(security_check.subprocess, "run",
                         _mutate_detached_before_child)
        assert security_check.main(["--record", str(detached_record)]) == 1
    detached_err = capfd.readouterr().err
    assert len(detached_mutations) == 1
    assert not detached_record.exists()
    assert "worktree is not clean" in detached_err
    assert "does not match commit" in detached_err
    assert detached_mutations[0][1] != detached_mutations[0][2]
    assert not detached_mutations[0][0].exists()

    scratch_paths: list[Path] = []
    real_mkdtemp = security_check.tempfile.mkdtemp

    def _observe_scratch(*args, **kwargs):
        path = Path(real_mkdtemp(*args, **kwargs))
        if path.name.startswith("cairn-native-evidence-"):
            scratch_paths.append(path)
        return str(path)

    monkeypatch.setattr(security_check.tempfile, "mkdtemp", _observe_scratch)
    local_path = tmp_path / "local-record.json"
    assert security_check.main(["--record", str(local_path)]) == 5
    local = json.loads(local_path.read_text(encoding="utf-8"))
    assert local["excluded"] == {"files": [fixture_excluded], "count": 2}
    assert local["policy_id"] == fixture_policy_id
    assert local["phases"] == {
        "bandit": "PASS", "check_cairn": "PASS",
        "release-mode suite": "PASS", "quality_gate": "PASS",
    }
    assert local["orders"]["default"]["seed"] is None
    assert local["orders"]["seed-0"]["seed"] == 0
    expected = set(fixture_nodeids)
    for order in local["orders"].values():
        assert set(order["collection_ids"]) == expected
        assert {row["nodeid"] for row in order["outcomes"]} == expected
        assert not any(node.split("::", 1)[0] == fixture_excluded
                       for node in order["collection_ids"])
    assert not local_path.resolve().is_relative_to(root.resolve())
    assert len(scratch_paths) == 1
    raw_report_paths = [scratch_paths[0] / "default.json",
                        scratch_paths[0] / "seed-0.json"]
    assert all(not path.resolve().is_relative_to(root.resolve())
               for path in raw_report_paths)
    assert not scratch_paths[0].exists()  # closed and removed after validation
    output = capfd.readouterr().out
    assert "INCOMPLETE" in output
    assert "security_check: PASS" not in output
    for subgate in ("order-independence", "neutrality", "redundancy"):
        assert f"[{subgate}]" in output

    # The other-host record is synthetic join-validation data. It proves the
    # same explicit join path accepts two structurally valid counterparts; it
    # does not claim native execution on the other host.
    head = local["head"]
    other_host = "win32" if sys.platform == "darwin" else "darwin"
    counterpart = _synthetic_local_record(
        other_host, head, "b" * 64, portable_id=fixture_nodeids[2],
        excluded=local["excluded"])
    counterpart_path = tmp_path / "counterpart-record.json"
    counterpart_path.write_text(json.dumps(counterpart), encoding="utf-8")
    paths = ([local_path, counterpart_path] if sys.platform == "darwin"
             else [counterpart_path, local_path])
    assert security_check.main(["--join", *(str(path) for path in paths)]) == 0
    joined = capfd.readouterr().out
    assert f"PASS (shipped-only) -- Mac and Windows evidence joined at {head}." in joined
    assert "NOT CERTIFIED (shipped-only release selection): 2 tests in 1 files were not run." in joined
    assert f"  {fixture_excluded}" in joined


# ---------------------------------------------------------------------------
# the release-mode outcome rule, and the decisive half of env propagation
#
# The subject here is a **conftest plugin**, so it can only be exercised by an
# actual pytest session. Every test below copies the REAL
# ``tests/conftest.py`` into a throwaway tree and runs a child
# pytest over it: a re-implementation of the hooks in a fixture would be a
# check verified by a second copy of the thing it judges.
# ---------------------------------------------------------------------------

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


def _connected_runner_fixture(tmp_path: Path) -> tuple[Path, str, tuple[str, ...]]:
    """Build a small clean Git fixture from committed runner components.

    It retains the real scanner, checker, quality gate, collection hook and
    scaffold manifest. Only the fixture's suite and native roster are reduced
    so the actual record entry point can connect both pytest processes without
    running Cairn's full suite.
    """
    root = tmp_path / "candidate"
    root.mkdir()
    archive = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD"], cwd=CAIRN_ROOT,
        capture_output=True, check=False,
    )
    assert archive.returncode == 0, archive.stderr.decode("utf-8", "replace")
    with tarfile.open(fileobj=io.BytesIO(archive.stdout), mode="r:") as source:
        source.extractall(root, filter="data")

    test_root = root / "tests"
    conftest = (test_root / "conftest.py").read_bytes()
    manifest = (test_root / "security_manifest.py").read_text(encoding="utf-8")
    package_init = test_root / "__init__.py"
    init_bytes = package_init.read_bytes() if package_init.is_file() else None
    closure_paths = security_check._CEREMONY_CLOSURE_PY
    closure = {rel: (root / rel).read_bytes() for rel in closure_paths}
    tools = {path.name: path.read_bytes() for path in test_root.glob("*.py")
             if not path.name.startswith(("test_", "_", "conftest"))
             and path.name != "security_manifest.py"}
    tools["test_tiers.json"] = (test_root / "test_tiers.json").read_bytes()

    posix_id = "tests/test_security_fixture.py::test_native_posix"
    windows_id = "tests/test_security_fixture.py::test_native_windows"
    portable_id = "tests/test_security_fixture.py::test_portable"
    rows = (("nt", windows_id), ("posix", posix_id))
    canonical = "".join(f"{host}\t{node}\n" for host, node in rows)
    policy_id = "sha256:" + hashlib.sha256(canonical.encode("ascii")).hexdigest()

    start = manifest.index("NATIVE_ONLY_NODE_IDS: tuple[tuple[str, str], ...] = (")
    end = manifest.index("\n\nNATIVE_ONLY_POLICY_ID = ", start)
    replacement = (
        "NATIVE_ONLY_NODE_IDS: tuple[tuple[str, str], ...] = (\n"
        f"    ('nt', {windows_id!r}),\n"
        f"    ('posix', {posix_id!r}),\n"
        ")"
    )
    manifest = manifest[:start] + replacement + manifest[end:]
    old_identity = 'NATIVE_ONLY_POLICY_ID = "'
    identity_start = manifest.index(old_identity) + len(old_identity)
    identity_end = manifest.index('"', identity_start)
    manifest = (manifest[:identity_start] + policy_id
                + manifest[identity_end:])
    manifest += (
        '\nRELEASE_EXCLUDED_TESTS = '
        '(("tests/test_security_fixture_excluded.py", '
        '("release/x.py",), "Fixture."),)\n'
    )
    old_count_guard = (
        'if len(grouped["nt"]) != 28 or len(grouped["posix"]) != 314:'
    )
    assert manifest.count(old_count_guard) == 1
    manifest = manifest.replace(
        old_count_guard,
        'if len(grouped["nt"]) != 1 or len(grouped["posix"]) != 1:',
    )

    shutil.rmtree(test_root)
    test_root.mkdir(parents=True)
    (test_root / "conftest.py").write_bytes(conftest)
    (test_root / "security_manifest.py").write_text(manifest, encoding="utf-8")
    if init_bytes is not None:
        (test_root / "__init__.py").write_bytes(init_bytes)
    for name, data in tools.items():
        (test_root / name).write_bytes(data)
    for rel, data in closure.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (test_root / "test_security_fixture.py").write_text(
        "def test_native_posix():\n    assert True\n\n"
        "def test_native_windows():\n    assert True\n\n"
        "def test_portable():\n    assert True\n",
        encoding="utf-8",
    )
    (test_root / "test_security_fixture_excluded.py").write_text(
        "def test_excluded_one():\n    assert True\n\n"
        "def test_excluded_two():\n    assert False\n",
        encoding="utf-8",
    )

    # Markdown links in the full repository are irrelevant to this narrow
    # fixture. Keep one simple tracked page so check_cairn exercises its real
    # tracked-Markdown path without pointing into the reduced test tree.
    for path in root.rglob("*.md"):
        if path.is_relative_to(root / "templates"):
            path.write_text("Fixture template.\n", encoding="utf-8")
        else:
            path.unlink()
    scanner_config = root / "dev" / ".cairn" / "scanner-check-allow.json"
    if scanner_config.is_file():
        scanner_config.write_text(
            '{"links": [], "internal_refs": []}\n', encoding="utf-8")
    (root / "README.md").write_text("Security runner fixture.\n", encoding="utf-8")
    _setup_git("init", "-q", cwd=root)
    _setup_git("add", "-A", cwd=root)
    _setup_git("commit", "-q", "-m", "connected security runner fixture", cwd=root)
    return root, policy_id, (posix_id, windows_id, portable_id)


def _child_pytest(root: Path, token: str | None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.pop(security_check.RELEASE_GATE_ENV, None)
    if token is not None:
        env[security_check.RELEASE_GATE_ENV] = token
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "tests", "-q",
         "-p", "no:cacheprovider"],
        cwd=str(root), env=env, capture_output=True, text=True, check=False,
    )


def _native_child_pytest(root: Path, env: dict[str, str],
                         *extra_args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "tests", "-q",
         "-p", "no:cacheprovider", *extra_args],
        cwd=str(root), env=env, capture_output=True, text=True, check=False,
    )


def _release_collection_fixture(tmp_path: Path, manifest_line: str) -> Path:
    root = _fixture_tree(tmp_path / "candidate", _CLEAN)
    shutil.copy(CAIRN_ROOT / "tests" / "security_manifest.py",
                root / "tests" / "security_manifest.py")
    manifest = root / "tests" / "security_manifest.py"
    with manifest.open("a", encoding="utf-8") as stream:
        stream.write("\n" + manifest_line + "\n")
    tests = root / "tests"
    (tests / "test_fixture_excluded.py").write_text(
        "def test_excluded_failure_must_not_run():\n    assert False\n",
        encoding="utf-8")
    (tests / "test_fixture_kept.py").write_text(
        "def test_kept():\n    assert True\n", encoding="utf-8")
    return root


def _strict_collection_env(report_dir: Path, *, full_suite: bool = False) -> dict[str, str]:
    report_dir.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.pop("CAIRN_FULL_SUITE", None)
    for name in security_check._NATIVE_CONTEXT_ENV_NAMES:
        env.pop(name, None)
    env[security_check.RELEASE_GATE_ENV] = security_check.RELEASE_GATE_VALUE
    env[security_check.NATIVE_RUN_NONCE_ENV] = "a" * 64
    env[security_check.NATIVE_RUN_HEAD_ENV] = "b" * 40
    env[security_check.NATIVE_RUN_POLICY_ENV] = security_check.NATIVE_ONLY_POLICY_ID
    env[security_check.NATIVE_RUN_DEFAULT_REPORT_ENV] = str(report_dir / "default.json")
    env[security_check.NATIVE_RUN_SEED0_REPORT_ENV] = str(report_dir / "seed-0.json")
    if full_suite:
        env["CAIRN_FULL_SUITE"] = "1"
    return env


def _collected_ids(output: str) -> set[str]:
    return {line.strip() for line in output.splitlines()
            if line.strip().startswith("tests/") and "::" in line}


def test_the_conftest_recognizes_the_same_token_pair() -> None:
    """The token is a two-file contract and the conftest holds its own literals
    (it must import before ``sys.path`` reaches the repo root). This is what
    keeps the two sides equal."""
    import importlib.util

    path = CAIRN_ROOT / "tests" / "conftest.py"
    spec = importlib.util.spec_from_file_location("_cairn_conftest_probe", path)
    assert spec is not None and spec.loader is not None
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)      # a fresh module object: pytest
    # registers plugins by identity, so this does not double-register hooks.
    assert probe.RELEASE_GATE_ENV == security_check.RELEASE_GATE_ENV
    assert probe.RELEASE_GATE_VALUE == security_check.RELEASE_GATE_VALUE
    assert probe._NATIVE_CONTEXT_ENV_NAMES == security_check._NATIVE_CONTEXT_ENV_NAMES


@pytest.mark.parametrize("seed,report_name", [
    (None, "default.json"), (0, "seed-0.json"),
], ids=["default-order", "seed-zero-order"])
def test_strict_release_collection_ignores_exact_listed_file(
        tmp_path, seed, report_name) -> None:
    excluded = "tests/test_fixture_excluded.py"
    root = _release_collection_fixture(
        tmp_path,
        'RELEASE_EXCLUDED_TESTS = (("tests/test_fixture_excluded.py", '
        '("release/x.py",), "Fixture."),)',
    )
    env = _strict_collection_env(tmp_path / "reports")
    args = ["--collect-only"]
    if seed is not None:
        args.append(f"--quality-gate-shuffle-seed={seed}")
    proc = _native_child_pytest(root, env, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    ids = _collected_ids(proc.stdout)
    report = json.loads((tmp_path / "reports" / report_name).read_text())
    assert not any(node.startswith(excluded + "::") for node in ids)
    assert not any(node.startswith(excluded + "::")
                   for node in report["collection_input_ids"])
    assert any(node.startswith("tests/test_fixture_kept.py::")
               for node in ids)


def test_strict_release_collection_ignores_broad_override(
        tmp_path) -> None:
    excluded = "tests/test_fixture_excluded.py"
    root = _release_collection_fixture(
        tmp_path,
        'RELEASE_EXCLUDED_TESTS = (("tests/test_fixture_excluded.py", '
        '("release/x.py",), "Fixture."),)',
    )
    env = _strict_collection_env(tmp_path / "reports", full_suite=True)
    proc = _native_child_pytest(root, env, "--collect-only")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert not any(node.startswith(excluded + "::")
                   for node in _collected_ids(proc.stdout))


@pytest.mark.parametrize("mode", ["release-token", "full-suite", "neither"])
def test_non_strict_collection_keeps_listed_file(tmp_path, mode) -> None:
    excluded = "tests/test_fixture_excluded.py"
    root = _release_collection_fixture(
        tmp_path,
        'RELEASE_EXCLUDED_TESTS = (("tests/test_fixture_excluded.py", '
        '("release/x.py",), "Fixture."),)',
    )
    env = dict(os.environ)
    env.pop("CAIRN_FULL_SUITE", None)
    env.pop(security_check.RELEASE_GATE_ENV, None)
    for name in security_check._NATIVE_CONTEXT_ENV_NAMES:
        env.pop(name, None)
    if mode == "release-token":
        env[security_check.RELEASE_GATE_ENV] = security_check.RELEASE_GATE_VALUE
    elif mode == "full-suite":
        env["CAIRN_FULL_SUITE"] = "1"
    proc = _native_child_pytest(root, env, "--collect-only")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert any(node.startswith(excluded + "::")
               for node in _collected_ids(proc.stdout))


def test_strict_release_collection_accepts_empty_exclusion_list(tmp_path) -> None:
    root = _release_collection_fixture(
        tmp_path, "RELEASE_EXCLUDED_TESTS = ()")
    env = _strict_collection_env(tmp_path / "reports")
    proc = _native_child_pytest(root, env, "--collect-only")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert any(node.startswith(
        "tests/test_fixture_excluded.py::")
        for node in _collected_ids(proc.stdout))


def test_strict_release_collection_refuses_malformed_exclusion_list(tmp_path) -> None:
    root = _release_collection_fixture(
        tmp_path, 'RELEASE_EXCLUDED_TESTS = (("/x.py", ("release/x.py",), "Fixture."),)')
    env = _strict_collection_env(tmp_path / "reports")
    proc = _native_child_pytest(root, env, "--collect-only")
    assert proc.returncode != 0
    assert "invalid strict native release selection" in proc.stderr


@pytest.mark.parametrize("body,label", [
    (_SKIPPED, "skipped"), (_SKIPIF_ACTIVE, "skipped"),
    (_XFAILED, "xfailed"), (_XPASSED, "xpassed"),
])
def test_release_mode_refuses_incomplete_evidence(tmp_path, body, label) -> None:
    root = _fixture_tree(tmp_path, body)
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode != 0, proc.stdout + proc.stderr
    assert "RELEASE MODE" in proc.stderr
    assert label in proc.stderr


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
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode != 0, proc.stdout + proc.stderr
    assert "RELEASE MODE" in proc.stderr
    assert "skipped" in proc.stderr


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
    assert "RELEASE MODE" not in proc.stderr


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
    assert "RELEASE MODE" not in proc.stderr


def test_release_mode_leaves_an_inactive_skipif_marker_alone(tmp_path) -> None:
    """An outcome rule, NOT a marker census: a ``skipif`` whose condition is
    false ran normally and is not incomplete evidence. A census would refuse a
    release for a skip that never happened."""
    root = _fixture_tree(tmp_path, _SKIPIF_INACTIVE)
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "RELEASE MODE" not in proc.stderr


def test_release_mode_passes_a_fully_clean_session(tmp_path) -> None:
    root = _fixture_tree(tmp_path, _CLEAN)
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode == 0, proc.stdout + proc.stderr


@pytest.mark.parametrize("seed,order,report_name", [
    (None, "default", "default.json"),
    (0, "seed-0", "seed-0.json"),
])
@pytest.mark.parametrize("head", ["b" * 40, "c" * 64], ids=["sha1", "sha256"])
def test_native_context_writes_external_report_for_actual_order(
        tmp_path, seed, order, report_name, head) -> None:
    root = _fixture_tree(tmp_path / "candidate", _CLEAN)
    shutil.copy(CAIRN_ROOT / "tests" / "security_manifest.py",
                root / "tests" / "security_manifest.py")
    report_dir = tmp_path.parent / f"{tmp_path.name}-reports"
    report_dir.mkdir()
    env = dict(os.environ)
    for name in security_check._NATIVE_CONTEXT_ENV_NAMES:
        env.pop(name, None)
    env[security_check.RELEASE_GATE_ENV] = security_check.RELEASE_GATE_VALUE
    env[security_check.NATIVE_RUN_NONCE_ENV] = "a" * 64
    env[security_check.NATIVE_RUN_HEAD_ENV] = head
    env[security_check.NATIVE_RUN_POLICY_ENV] = security_check.NATIVE_ONLY_POLICY_ID
    env[security_check.NATIVE_RUN_DEFAULT_REPORT_ENV] = str(report_dir / "default.json")
    env[security_check.NATIVE_RUN_SEED0_REPORT_ENV] = str(report_dir / "seed-0.json")
    args = [] if seed is None else [f"--quality-gate-shuffle-seed={seed}"]
    proc = _native_child_pytest(root, env, *args)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads((report_dir / report_name).read_text(encoding="utf-8"))
    assert report["order"] == order
    assert report["seed"] is seed
    assert report["head"] == head
    assert report["collection_input_ids"] == report["collected_ids"]
    assert len(report["runtime_reports"]) == 3
    assert {row["when"] for row in report["runtime_reports"]} == {
        "setup", "call", "teardown"}


@pytest.mark.parametrize("head", [
    "a" * 39, "a" * 41, "a" * 63, "a" * 65, "g" * 40,
])
def test_conftest_native_context_refuses_malformed_head(
        tmp_path, head: str) -> None:
    root = _fixture_tree(tmp_path / "candidate", _CLEAN)
    shutil.copy(CAIRN_ROOT / "tests" / "security_manifest.py",
                root / "tests" / "security_manifest.py")
    report_dir = tmp_path.parent / f"{tmp_path.name}-bad-head-reports"
    report_dir.mkdir()
    env = dict(os.environ)
    for name in security_check._NATIVE_CONTEXT_ENV_NAMES:
        env.pop(name, None)
    env[security_check.RELEASE_GATE_ENV] = security_check.RELEASE_GATE_VALUE
    env[security_check.NATIVE_RUN_NONCE_ENV] = "a" * 64
    env[security_check.NATIVE_RUN_HEAD_ENV] = head
    env[security_check.NATIVE_RUN_POLICY_ENV] = security_check.NATIVE_ONLY_POLICY_ID
    env[security_check.NATIVE_RUN_DEFAULT_REPORT_ENV] = str(report_dir / "default.json")
    env[security_check.NATIVE_RUN_SEED0_REPORT_ENV] = str(report_dir / "seed-0.json")
    proc = _native_child_pytest(root, env)
    assert proc.returncode != 0
    assert "malformed strict native evidence identity" in proc.stderr


def test_fixed_policy_skips_only_exact_opposite_platform_ids(tmp_path) -> None:
    root = tmp_path / "candidate"
    tests = root / "tests"
    tests.mkdir(parents=True)
    shutil.copy(CAIRN_ROOT / "tests" / "conftest.py",
                tests / "conftest.py")
    shutil.copy(CAIRN_ROOT / "tests" / "security_manifest.py",
                tests / "security_manifest.py")
    cases = ["shipped-admin", "shipped-binding-directory", "shipped-binding-leaf",
             "shipped-dot-git", "source-admin", "source-binding-directory",
             "source-binding-leaf", "source-dot-git"]
    body = (
        "import pytest\n"
        "@pytest.mark.parametrize('case', " + repr(cases) + ")\n"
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
         "-p", "no:cacheprovider"],
        cwd=str(root), capture_output=True, text=True, check=False,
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
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode == 2, (
        f"expected pytest's INTERRUPTED (2), got {proc.returncode}\n"
        + proc.stdout + proc.stderr)
    assert "RELEASE MODE" in proc.stderr, (
        "the refusal report must still print -- an operator repairing a failing "
        "release run needs to see the skips too")


def test_release_mode_reports_skips_alongside_a_real_failure(tmp_path) -> None:
    root = _fixture_tree(tmp_path, _SKIPPED + (
        "\n\ndef test_f():\n    assert False\n"))
    proc = _child_pytest(root, security_check.RELEASE_GATE_VALUE)
    assert proc.returncode == 1
    assert "RELEASE MODE" in proc.stderr


def _quality_gate_tree(tmp_path: Path, body: str) -> Path:
    """A throwaway tree carrying the real conftest AND the real quality gate."""
    root = _fixture_tree(tmp_path, body)
    for name in ("quality_gate.py", "quality_gate_unused_def_whitelist.py"):
        shutil.copy(CAIRN_ROOT / "tests" / name, root / "tests" / name)
    return root


@pytest.mark.parametrize("body,expect_refusal", [
    (_SKIPPED, True), (_XFAILED, True), (_XPASSED, True), (_CLEAN, False),
])
def test_the_release_token_survives_the_real_grandchild_launcher(
        tmp_path, monkeypatch, body, expect_refusal) -> None:
    """**The decisive half.** The chain under test is the real one:

    ``security_check.run_quality_gate()`` -> ``tests/quality_gate.py`` ->
    ``pytest`` -> ``tests/conftest.py``

    The middle link launches pytest with an ``env=`` built as an **additive
    copy** of its own environment (``quality_gate.py``: ``env =
    os.environ.copy()`` plus the broad-run override, then
    ``subprocess.run(cmd, ..., env=env)``), so the token reaches the grandchild
    by being *carried forward* through a process ``security_check`` handed an
    explicit environment. The copy is what makes that true: a fresh mapping
    would name only the override and drop the release token, and this test is
    what would notice. Nothing in
    ``test_the_release_token_reaches_both_direct_children`` would notice that
    link being broken -- a correct dict handed to a child that strips it
    satisfies the direct check and fails the release gate silently.

    Every part is genuine except the tree: the real quality gate, the real
    conftest, a real pytest, and ``run_quality_gate()``'s own environment
    construction."""
    root = _quality_gate_tree(tmp_path, body)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    monkeypatch.delenv(security_check.RELEASE_GATE_ENV, raising=False)
    rc = security_check.run_quality_gate()
    assert rc == (1 if expect_refusal else 0)


def test_the_grandchild_is_clean_without_the_token(tmp_path, monkeypatch) -> None:
    """The other direction of the same chain, and the guard against a test that
    passes for the wrong reason: with the token removed from the child
    environment builder, the identical skipping fixture is *accepted*. So the
    refusal above is the token's doing, not the fixture merely being red."""
    root = _quality_gate_tree(tmp_path, _SKIPPED)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", root)
    monkeypatch.setattr(security_check, "_release_child_env",
                        lambda: {k: v for k, v in os.environ.items()
                                 if k != security_check.RELEASE_GATE_ENV})
    assert security_check.run_quality_gate() == 0


# ---------------------------------------------------------------------------
# Chunk D -- the self-retiring allowlist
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

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())


def _finding(rel: str, test_id: str, severity: str) -> dict:
    return {"filename": str(CAIRN_ROOT / rel), "test_id": test_id,
            "issue_severity": severity, "line_number": 1,
            "issue_text": "fixture finding"}


def test_a_live_allowlist_entry_passes(monkeypatch, capsys) -> None:
    """Direction 1: the entry names a MEDIUM+ finding the scan reports, so the
    suppression is doing work and the gate is clean."""
    key = ("tests/check_cairn.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [_finding(*key, "MEDIUM")])
    assert security_check.run_bandit() == 0
    assert "1 live allowlist entr" in capsys.readouterr().out

    # Simulate the spelling returned by a native Windows Path after containment:
    # the public run_bandit path must still match the slash-keyed allowance.
    class _WindowsRelative:
        def __str__(self) -> str:
            return r"templates\skills\_lib\pulse.py"

        def as_posix(self) -> str:
            return "templates/skills/_lib/pulse.py"

    class _WindowsPath:
        def resolve(self):
            return self

        def relative_to(self, root):
            assert root == security_check.CAIRN_ROOT
            return _WindowsRelative()

    pulse_key = ("templates/skills/_lib/pulse.py", "B314")
    monkeypatch.setattr(security_check, "ALLOWLIST",
                        {pulse_key: "guarded Pulse XML parsing"})
    monkeypatch.setattr(
        security_check, "Path", lambda _filename: _WindowsPath())
    monkeypatch.setattr(security_check, "scan_targets", lambda: ["fixture.py"])
    windows_finding = _finding(*pulse_key, "MEDIUM")
    windows_finding["filename"] = r"C:\cairn\templates\skills\_lib\pulse.py"
    _bandit_report(monkeypatch, [windows_finding])
    assert security_check.run_bandit() == 0
    assert "1 live allowlist entr" in capsys.readouterr().out


def test_an_absent_allowlist_entry_fails_closed(monkeypatch, capsys) -> None:
    """Direction 2, the one this chunk adds: the scan reports nothing at that
    (file, test_id), so the entry is a standing permission for a future finding
    and the gate refuses until it is deleted."""
    key = ("tests/check_cairn.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [])
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "does not report at MEDIUM+" in err
    assert "tests/check_cairn.py  B999" in err


def test_an_entry_matched_only_at_low_severity_is_not_live(monkeypatch,
                                                           capsys) -> None:
    """The subtle half. An entry whose finding Bandit reports at LOW filters
    nothing -- ``blocking`` never consults the allowlist below MEDIUM -- so
    counting it live would be exactly the fail-open the rule closes."""
    key = ("tests/check_cairn.py", "B404")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})
    _bandit_report(monkeypatch, [_finding(*key, "LOW")])
    assert security_check.run_bandit() == 1
    assert "does not report at MEDIUM+" in capsys.readouterr().err


def test_liveness_never_derives_from_a_partially_scanned_report(monkeypatch,
                                                                capsys) -> None:
    """An unreadable target must not retire an entry by making its finding
    'absent'. The ``errors`` branch returns first, so the refusal is the scan
    error -- not a stale-entry verdict computed over a report that is missing
    the file the entry names."""
    key = ("tests/check_cairn.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {key: "fixture rationale"})

    class _Proc:
        returncode = 0
        stdout = json.dumps({
            "errors": [{"filename": "/gone.py", "reason": "No such file"}],
            "results": [],
        })
        stderr = ""

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "could not scan" in err
    assert "does not report at MEDIUM+" not in err


def test_blocking_findings_and_stale_entries_are_reported_together(
        monkeypatch, capsys) -> None:
    """One run, a complete repair list -- the same posture as main()'s phases."""
    stale = ("tests/check_cairn.py", "B999")
    monkeypatch.setattr(security_check, "ALLOWLIST", {stale: "fixture"})
    _bandit_report(monkeypatch, [_finding("install/scaffold.py", "B888",
                                          "HIGH")])
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "unallowlisted MEDIUM+" in err
    assert "does not report at MEDIUM+" in err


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
    "results": [{"filename": "tests/check_cairn.py", "test_id": "B404",
                 "issue_severity": "LOW", "line_number": 1,
                 "issue_text": "subprocess import"}],
}


@pytest.mark.parametrize("stdout,rc,because", [
    ("{}", 0, "required key 'errors' is absent"),
    ('{"errors": [], "results": []}', 1, "contradict"),
    ('{"errors": [], "results": {}}', 0, "not a list"),
    ("[]", 0, "not an object"),
    ("null", 0, "not an object"),
    ('{"errors": [], "results": [{"test_id": "B1"}]}', 1, "missing required"),
    ('{"errors": {}, "results": []}', 0, "not a list"),
    ('{"errors": [], "results": [1]}', 1, "not an object"),
])
def test_a_malformed_report_fails_closed_with_a_message(
        monkeypatch, capsys, stdout, rc, because) -> None:
    class _Proc:
        returncode = rc
        stdout = ""
        stderr = ""

    _Proc.stdout = stdout
    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1
    captured = capsys.readouterr()
    assert "not a usable report" in captured.err
    assert because in captured.err
    assert "Bandit clean" not in captured.out, (
        "the clean line must never print over a report the command could not "
        "validate")


@pytest.mark.parametrize("errors,because", [
    ([1], "errors[0] is int, not an object"),
    ([{}], "errors[0] is missing required field"),
    ([{"filename": None, "reason": "nope"}],
     "errors[0].filename is not a string"),
])
def test_malformed_bandit_error_entries_fail_closed(
        monkeypatch, capsys, errors, because) -> None:
    class _Proc:
        returncode = 0
        stdout = json.dumps({"errors": errors, "results": []})
        stderr = ""

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "not a usable report" in err
    assert because in err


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

    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 1
    err = capsys.readouterr().err
    assert "issue_severity 'CRITICAL'" in err
    assert "unclassifiable evidence" in err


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
    monkeypatch.setattr(security_check.subprocess, "run",
                        lambda *a, **k: _Proc())
    assert security_check.run_bandit() == 0
    assert "Bandit clean" in capsys.readouterr().out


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
    # The shipped surface is clean of unallowlisted MEDIUM+ after Chunks 1-3.
    assert security_check.run_bandit() == 0


# ---------------------------------------------------------------------------
# Plan `git-native-security-foundations`, Chunk A: Git owns object ids.
# `_blob_oid` reimplemented Git's blob framing in Python; it is now
# `git hash-object --stdin` against an explicitly-named repository.
# ---------------------------------------------------------------------------


def _init_repo(path: Path, object_format: str) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", f"--object-format={object_format}",
                    "-b", "main", str(path)], check=True, capture_output=True)
    return path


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
    "    'tracked': Path('tracked.py').read_text(encoding='utf-8')}),\n"
    "    encoding='utf-8')\n"
)


@pytest.mark.parametrize("setup, checker_runs", [
    pytest.param("none", True, id="no-hostile-setup"),
    pytest.param("fsck-severity-downgrade", False, id="fsck-severity-downgrade"),
    pytest.param("fsck-skiplist", False, id="fsck-skiplist"),
    pytest.param("smudge-filter", True, id="smudge-filter"),
    pytest.param("ignored-conftest", True, id="ignored-conftest"),
    pytest.param("fsmonitor-program", True, id="fsmonitor-program"),
    pytest.param("ambient-git-dir", True, id="ambient-git-dir"),
])
def test_candidate_config_filters_ignored_files_and_environment_cannot_steer_the_record(
        repo, tmp_path, monkeypatch, setup, checker_runs) -> None:
    """``--record`` on a candidate that tries to steer it.

    A candidate whose repository config hides corruption never reaches the
    checker; every other attempt (a smudge filter, an ignored root file, a
    monitor program in config, a redirected ``GIT_DIR``) leaves the checker
    running on the committed commit and bytes alone, with the attempt never
    executed.  The control row shows the route reaches the checker at all."""
    if sys.version_info[:2] != (3, 13) or sys.platform not in {"darwin", "win32"}:
        pytest.skip("the strict local record runs on a native Python 3.13 host")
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

    (repo / "release").mkdir()
    (repo / "release" / "security_check.py").write_text(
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

    security_check.main(["--record", str(tmp_path / "record.json")])

    saw = json.loads(seen.read_text(encoding="utf-8")) if seen.exists() else None
    steered = hostile_ran.exists() or (saw is not None and (
        saw["head"] != head or "conftest.py" in saw["files"]
        or saw["tracked"] != "x = 1\n"))
    assert (saw is not None, steered) == (checker_runs, False)


def test_freeze_history_writes_sibling_pack_and_manifest_on_linked_worktree(
        tmp_path, monkeypatch, capsys) -> None:
    """--freeze-history works from a complete linked worktree, creates the
    deterministic sibling .pack before the manifest, and refuses overwrite."""
    _pretend_python_313(monkeypatch)
    repo = tmp_path / "repo"
    repo.mkdir()
    _setup_git("init", "-q", cwd=repo)
    _setup_git("config", "user.email", "t@t.invalid", cwd=repo)
    _setup_git("config", "user.name", "Tester", cwd=repo)
    (repo / "a.txt").write_text("clean\n", encoding="utf-8")
    _setup_git("add", "a.txt", cwd=repo)
    _setup_git("commit", "-qm", "init", cwd=repo)
    wt = tmp_path / "linked-wt"
    _setup_git("worktree", "add", "-b", "wt-branch", str(wt), cwd=repo)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", wt)
    monkeypatch.chdir(wt)
    manifest_path = tmp_path / "out" / "cut-history.json"
    manifest_path.parent.mkdir()
    rc = security_check.main(["--freeze-history", str(manifest_path)])
    assert rc == 0, capsys.readouterr().err
    pack_path = tmp_path / "out" / "cut-history.pack"
    assert pack_path.is_file() and manifest_path.is_file()
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert doc["kind"] == "cairn-frozen-history-v1"
    assert doc["pack"]["size"] == pack_path.stat().st_size
    assert {h["scope"] for h in doc["heads"]} == {"main", f"worktrees/{wt.name}"}
    # Second freeze to same path refuses
    assert security_check.main(["--freeze-history", str(manifest_path)]) == 1


def test_freeze_history_refuses_shallow_repo(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    _setup_git("init", "-q", cwd=upstream)
    _setup_git("config", "user.email", "t@t.invalid", cwd=upstream)
    _setup_git("config", "user.name", "Tester", cwd=upstream)
    (upstream / "a.txt").write_text("1\n", encoding="utf-8")
    _setup_git("add", "a.txt", cwd=upstream)
    _setup_git("commit", "-qm", "c1", cwd=upstream)
    (upstream / "a.txt").write_text("2\n", encoding="utf-8")
    _setup_git("add", "a.txt", cwd=upstream)
    _setup_git("commit", "-qm", "c2", cwd=upstream)
    shallow = tmp_path / "shallow"
    subprocess.run(
        ["git", "clone", "--depth=1", f"file://{upstream}", str(shallow)],
        check=True, capture_output=True,
    )
    monkeypatch.setattr(security_check, "CAIRN_ROOT", shallow)
    monkeypatch.chdir(shallow)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    assert security_check.main(
        ["--freeze-history", str(out_dir / "cut-history.json")]
    ) == 1
    assert "shallow" in capsys.readouterr().err.lower()


def test_history_roots_refuses_tampered_pack_and_live_drift(
        tmp_path, monkeypatch, capsys) -> None:
    _pretend_python_313(monkeypatch)
    repo = tmp_path / "repo"
    repo.mkdir()
    _setup_git("init", "-q", cwd=repo)
    _setup_git("config", "user.email", "t@t.invalid", cwd=repo)
    _setup_git("config", "user.name", "Tester", cwd=repo)
    (repo / "a.txt").write_text("clean\n", encoding="utf-8")
    _setup_git("add", "a.txt", cwd=repo)
    _setup_git("commit", "-qm", "init", cwd=repo)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    manifest_path = out_dir / "cut-history.json"
    assert security_check.main(["--freeze-history", str(manifest_path)]) == 0
    pack_path = out_dir / "cut-history.pack"
    saved_pack = pack_path.read_bytes()
    # Tamper pack bytes -> --record must refuse
    pack_path.write_bytes(saved_pack + b"\x00")
    rec_path = tmp_path / "mac.json"
    assert security_check.main(
        ["--record", str(rec_path), "--history-roots", str(manifest_path)]
    ) == 1
    assert "mismatch" in capsys.readouterr().err.lower()
    assert not rec_path.exists()
    # Restore pack, add a new branch (live drift) -> --record must refuse
    pack_path.write_bytes(saved_pack)
    _setup_git("branch", "extra-drifted-ref", cwd=repo)
    assert security_check.main(
        ["--record", str(rec_path), "--history-roots", str(manifest_path)]
    ) == 1
    assert "differs" in capsys.readouterr().err.lower()


def _init_frozen_pipeline_repo(tmp_path: Path, name: str = "repo") -> tuple[Path, Path, str, str, str]:
    """Create a synthetic repo with an annotated tag and a detached linked worktree HEAD."""
    repo = tmp_path / name
    repo.mkdir()
    _setup_git("init", "-q", cwd=repo)
    _setup_git("config", "user.email", "t@t.invalid", cwd=repo)
    _setup_git("config", "user.name", "Tester", cwd=repo)
    (repo / "dev" / "tools").mkdir(parents=True)
    (repo / "dev" / "release").mkdir()
    (repo / "release").mkdir()
    src_runner = security_check.CAIRN_ROOT / "dev" / "tools" / "run_portable_security_sweeps.py"
    src_policy = security_check.CAIRN_ROOT / "dev" / "tools" / "portable_security_policy.json"
    src_git_read = security_check.CAIRN_ROOT / "dev" / "tools" / "git_read.py"
    (repo / "dev" / "tools" / "run_portable_security_sweeps.py").write_bytes(
        src_runner.read_bytes()
    )
    (repo / "dev" / "tools" / "portable_security_policy.json").write_bytes(
        src_policy.read_bytes()
    )
    (repo / "dev" / "release" / "portable_security_policy.json").write_bytes(
        b'{"schema":1,"gitleaks":{"fingerprints":["candidate-only-test-entry"]}}\n'
    )
    (repo / "dev" / "tools" / "git_read.py").write_bytes(
        src_git_read.read_bytes()
    )
    (repo / "a.txt").write_text("clean\n", encoding="utf-8")
    _setup_git("add", "-A", cwd=repo)
    _setup_git("commit", "-qm", "init", cwd=repo)

    # Create a side branch with an annotated tag, then delete the branch so only the tag holds it.
    _setup_git("checkout", "-qb", "side-tag-branch", cwd=repo)
    (repo / "tagged.txt").write_text("tag-content\n", encoding="utf-8")
    _setup_git("add", "tagged.txt", cwd=repo)
    _setup_git("commit", "-qm", "tagged-commit", cwd=repo)
    _setup_git("tag", "-a", "v0.1-annotated", "-m", "annotated release tag", cwd=repo)
    tag_oid = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "refs/tags/v0.1-annotated"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    _setup_git("checkout", "-q", "master", cwd=repo)
    _setup_git("branch", "-D", "side-tag-branch", cwd=repo)

    # Create a detached linked worktree with its own commit not on any branch.
    wt = tmp_path / f"{name}-detached-wt"
    _setup_git("worktree", "add", "--detach", str(wt), "HEAD", cwd=repo)
    _setup_git("config", "user.email", "t@t.invalid", cwd=wt)
    _setup_git("config", "user.name", "Tester", cwd=wt)
    (wt / "wt_only.txt").write_text("detached-wt-content\n", encoding="utf-8")
    _setup_git("add", "wt_only.txt", cwd=wt)
    _setup_git("commit", "-qm", "detached-wt-commit", cwd=wt)
    wt_head = subprocess.run(
        ["git", "-C", str(wt), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()

    # Write a minimal bound checker stub on main so _run_in_detached_frozen_checkout
    # executes inside a real detached sterile-store worktree.
    stub = (
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "rec = json.loads(Path(os.environ['CAIRN_TEST_BOUND_RECORD_FILE']).read_text(encoding='utf-8'))\n"
        "rec['nonce'] = os.environ['CAIRN_NATIVE_RUN_NONCE']\n"
        "rec['head'] = sys.argv[2]\n"
        "rec['python'] = list(sys.version_info[:3])\n"
        "Path(sys.argv[4]).write_text(json.dumps(rec), encoding='utf-8')\n"
    )
    (repo / "release" / "security_check.py").write_text(stub, encoding="utf-8")
    _setup_git("add", "release/security_check.py", cwd=repo)
    _setup_git("commit", "-qm", "add-bound-stub", cwd=repo)
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return repo, wt, head, tag_oid, wt_head


def test_direct_cut_sweep_uses_only_the_candidate_policy(tmp_path, monkeypatch):
    repo, _wt, head, _tag, _wt_head = _init_frozen_pipeline_repo(tmp_path)
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)
    real_loader = security_check._load_portable_sweeps_runner
    scanned = []

    def load_for_cut(root, **kwargs):
        runner = real_loader(root, **kwargs)

        def scan(argv):
            args = runner.build_parser().parse_args(argv)
            policy = root / args.policy
            assert policy == root / "dev/release/portable_security_policy.json"
            assert args.target == "." and args.json
            scanned.append(policy)
            return 0

        runner.main = scan
        return runner

    monkeypatch.setattr(security_check, "_load_portable_sweeps_runner", load_for_cut)
    assert security_check.main(["--cut-sweep", head]) == 0
    release_policy, = scanned
    with monkeypatch.context() as outside:
        outside.chdir(tmp_path)
        assert security_check.main(["--cut-sweep", head]) == 1
    assert scanned == [release_policy]
    release_policy.write_bytes(b'{}\n')
    _setup_git("commit", "-qam", "invalid release policy", cwd=repo)
    assert security_check.main(["--cut-sweep", security_check._head_commit()]) == 1
    release_policy.unlink()
    _setup_git("commit", "-qam", "missing release policy", cwd=repo)
    assert security_check.main(["--cut-sweep", security_check._head_commit()]) == 1
    assert scanned == [release_policy]


def test_frozen_history_end_to_end_cross_host_and_projection_tamper(
        tmp_path, monkeypatch, capsys) -> None:
    """Full --freeze-history -> --record --history-roots (including second-host
    clone with differing source/refs) -> --join --history-roots pipeline, plus
    tamper refusal on manifest['objects']."""
    if sys.version_info[:2] != (3, 13):
        _pretend_python_313(monkeypatch)
        monkeypatch.setattr(security_check.sys, "executable", sys.executable, raising=False)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    repo, _wt, head, tag_oid, wt_head = _init_frozen_pipeline_repo(tmp_path, "host1")
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)

    out_dir = tmp_path / "frozen"
    out_dir.mkdir()
    manifest_path = out_dir / "cut-history.json"
    assert security_check.main(["--freeze-history", str(manifest_path)]) == 0, capsys.readouterr().err
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected_proj = security_check._expected_store_projection(manifest)

    seen_store_objs: list[set[str]] = []
    real_loader = security_check._load_portable_sweeps_runner

    def _patched_loader(root: Path, **kwargs):
        mod = real_loader(root, **kwargs)
        if root.resolve() != repo.resolve() and root.resolve() != clone.resolve():
            def _fake_run_sweep(args, frozen_history=None):
                assert frozen_history is not None
                assert Path(args.policy).resolve() == root / "dev/release/portable_security_policy.json"
                objs = set(subprocess.run(
                    ["git", "-C", str(frozen_history.repository), "rev-list",
                     "--objects", "--no-object-names", "--all", "HEAD"],
                    capture_output=True, text=True, check=True,
                ).stdout.splitlines())
                seen_store_objs.append(objs)
                return 0, {
                    "result": 0,
                    "mode": "full",
                    "legs": [
                        {"leg": "current-tree", "status": "CLEAN", "result": 0, "finding_count": 0},
                        {"leg": "history", "status": "CLEAN", "result": 0, "finding_count": 0},
                    ],
                    "adapter_facts": {
                        "adapter_version_output": "8.30.1",
                        "adapter_digest": "d" * 64,
                    },
                }
            mod.run_sweep = _fake_run_sweep
        return mod

    # Prepare a second-host checkout with different source path and an extra local branch.
    clone = tmp_path / "host2"
    subprocess.run(["git", "clone", "-q", str(repo), str(clone)], check=True)
    _setup_git("branch", "host2-local-only", cwd=clone)

    monkeypatch.setattr(security_check, "_load_portable_sweeps_runner", _patched_loader)
    bound_rec_file = tmp_path / "bound-record.json"
    bound_rec_file.write_text(json.dumps(
        _synthetic_local_record(sys.platform, head, "0" * 64)
    ), encoding="utf-8")
    monkeypatch.setenv("CAIRN_TEST_BOUND_RECORD_FILE", str(bound_rec_file))

    mac_rec_path = tmp_path / "mac.json"
    assert security_check.main(
        ["--record", str(mac_rec_path), "--history-roots", str(manifest_path)]
    ) == 5, capsys.readouterr().err
    mac_doc = json.loads(mac_rec_path.read_text(encoding="utf-8"))
    hs = mac_doc["history_sweep"]
    assert hs["sweep"]["adapter_digest"] == "d" * 64
    assert hs["projection_before"] == expected_proj
    assert hs["projection_after"] == expected_proj
    # Annotated tag object and detached linked worktree HEAD must both be in the sterile store.
    assert tag_oid in seen_store_objs[0]
    assert wt_head in seen_store_objs[0]

    # Second host checkout with differing source/refs must still succeed in --record.
    monkeypatch.setattr(security_check, "CAIRN_ROOT", clone)
    monkeypatch.chdir(clone)
    other_platform = "win32" if sys.platform == "darwin" else "darwin"
    other_os = "nt" if other_platform == "win32" else "posix"
    other_stub_rec = _synthetic_local_record(other_platform, head, "0" * 64)
    win_rec_path = tmp_path / "win-raw.json"
    # _run_local_record checks record["platform"] == sys.platform; write host2's record
    # on host1's platform first, then re-label as the counterpart host for the join check.
    assert security_check.main(
        ["--record", str(win_rec_path), "--history-roots", str(manifest_path)]
    ) == 5, capsys.readouterr().err
    win_doc = json.loads(win_rec_path.read_text(encoding="utf-8"))
    assert win_doc["history_sweep"]["projection_before"] == expected_proj
    win_doc["platform"] = other_platform
    win_doc["os_name"] = other_os
    win_doc["orders"] = other_stub_rec["orders"]
    win_join_path = tmp_path / "win.json"
    win_join_path.write_text(json.dumps(win_doc), encoding="utf-8")

    # Join on host1 (matching manifest source/refs) passes.
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)
    _track_synthetic_files(monkeypatch)
    assert security_check.main(
        ["--join", str(mac_rec_path), str(win_join_path), "--history-roots", str(manifest_path)]
    ) == 0, capsys.readouterr().err
    assert "PASS" in capsys.readouterr().out

    original_records = {path: path.read_bytes() for path in (mac_rec_path, win_join_path)}
    for key in ("policy_sha256", "runner_sha256"):
        for path, original in original_records.items():
            record = json.loads(original)
            record["history_sweep"]["sweep"][key] = "a" * 64
            path.write_text(json.dumps(record), encoding="utf-8")
        assert security_check.main(
            ["--join", str(mac_rec_path), str(win_join_path), "--history-roots", str(manifest_path)]
        ) == 1
        assert "candidate policy or runner" in capsys.readouterr().err
    for path, original in original_records.items():
        path.write_bytes(original)

    # Tamper manifest['objects']['count'] -> --record must refuse.
    tampered_manifest = tmp_path / "tampered.json"
    tampered_pack = tmp_path / "tampered.pack"
    tampered_pack.write_bytes((out_dir / "cut-history.pack").read_bytes())
    bad_doc = dict(manifest)
    bad_doc["objects"] = {"count": manifest["objects"]["count"] + 1,
                          "objects_sha256": manifest["objects"]["objects_sha256"]}
    tampered_manifest.write_text(json.dumps(bad_doc), encoding="utf-8")
    refused_rec = tmp_path / "refused.json"
    assert security_check.main(
        ["--record", str(refused_rec), "--history-roots", str(tampered_manifest)]
    ) == 1
    assert "projection" in capsys.readouterr().err.lower()
    assert not refused_rec.exists()


def test_frozen_history_refuses_finding_on_detached_wt_and_shallow_worktree(
        tmp_path, monkeypatch, capsys) -> None:
    """A finding on a detached linked worktree HEAD blocks --record, and a
    shallow linked worktree is refused during inventory collection."""
    _pretend_python_313(monkeypatch)
    monkeypatch.setattr(security_check.sys, "executable", sys.executable, raising=False)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    repo, wt, head, _tag_oid, wt_head = _init_frozen_pipeline_repo(tmp_path, "sec")
    monkeypatch.setattr(security_check, "CAIRN_ROOT", repo)
    monkeypatch.chdir(repo)

    out_dir = tmp_path / "frozen"
    out_dir.mkdir()
    manifest_path = out_dir / "cut-history.json"
    assert security_check.main(["--freeze-history", str(manifest_path)]) == 0, capsys.readouterr().err

    real_loader = security_check._load_portable_sweeps_runner

    def _finding_loader(root: Path, **kwargs):
        mod = real_loader(root, **kwargs)
        if root.resolve() != repo.resolve():
            def _finding_run_sweep(_args, frozen_history=None):
                assert frozen_history is not None
                # Confirm the detached worktree commit is reachable from the sterile store.
                commits = subprocess.run(
                    ["git", "-C", str(frozen_history.repository), "rev-list", "--all", "HEAD"],
                    capture_output=True, text=True, check=True,
                ).stdout.splitlines()
                assert wt_head in commits
                return 10, {
                    "result": 10,
                    "mode": "full",
                    "legs": [
                        {"leg": "current-tree", "status": "CLEAN", "result": 0, "finding_count": 0},
                        {"leg": "history", "status": "FINDINGS", "result": 10, "finding_count": 1},
                    ],
                }
            mod.run_sweep = _finding_run_sweep
        return mod

    monkeypatch.setattr(security_check, "_load_portable_sweeps_runner", _finding_loader)
    bound_rec_file = tmp_path / "bound-record.json"
    bound_rec_file.write_text(json.dumps(
        _synthetic_local_record(sys.platform, head, "0" * 64)
    ), encoding="utf-8")
    monkeypatch.setenv("CAIRN_TEST_BOUND_RECORD_FILE", str(bound_rec_file))
    rec_path = tmp_path / "blocked.json"
    assert security_check.main(
        ["--record", str(rec_path), "--history-roots", str(manifest_path)]
    ) == 1
    assert "did not pass clean" in capsys.readouterr().err.lower()
    assert not rec_path.exists()

    # Mark the linked worktree's gitdir as shallow -> --freeze-history must refuse.
    wt_gdir = Path(subprocess.run(
        ["git", "-C", str(wt), "rev-parse", "--path-format=absolute", "--git-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip())
    (wt_gdir / "shallow").write_text(wt_head + "\n", encoding="utf-8")
    shallow_manifest = out_dir / "shallow.json"
    assert security_check.main(["--freeze-history", str(shallow_manifest)]) == 1
    assert "shallow" in capsys.readouterr().err.lower()
