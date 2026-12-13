"""Focused public checks for release publication and the tagged keep list.

Guards:
- dev.release.check_release_publication.main
- dev.release.check_release_publication._check
- dev.release.check_release_publication._check_asset
- dev.release.check_release_publication._check_tag_name
- dev.release.check_release_publication._parse_remote_refs
- dev.release.build_release_zip.main
- dev.release.build_release_zip._release_inputs
- dev.release.check_release_publication._fetch_release_in_process
- dev.release.check_release_publication._query_remote_tag
- dev.release.check_release_publication._validate_components
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.error
import zipfile
from pathlib import Path

import pytest

from dev.release import build_release_zip
from dev.release import check_release_publication as checker

OWNER = "example"
REPOSITORY = "repo"
TAG = "v1.2.3"
GATE_COMMIT = "a" * 40
TAG_OBJECT = "b" * 40
REMOTE_URL = "https://github.com/example/repo.git"
ARCHIVE_NAME = f"cairn-{TAG}.zip"


class FakeResponse:
    def __init__(self, body: bytes, status: int = 200) -> None:
        self.body = body
        self.status = status

    def getcode(self) -> int:
        return self.status

    def read(self, limit: int = -1) -> bytes:
        return self.body if limit < 0 else self.body[:limit]

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        return None


class FakeOpener:
    def __init__(self, response=None, error=None) -> None:
        self.response = response
        self.error = error
        self.calls: list[tuple[object, int]] = []

    def open(self, request, timeout: int):
        self.calls.append((request, timeout))
        if self.error is not None:
            raise self.error
        return self.response


def _release(tag: str = TAG, *, draft: object = False,
             published_at: object = "2026-10-30T12:00:00Z") -> dict:
    return {"tag_name": tag, "draft": draft,
            "published_at": published_at}


def _install_api(monkeypatch: pytest.MonkeyPatch, *, body: bytes | None = None,
                 status: int = 200, error=None) -> FakeOpener:
    if body is None:
        body = json.dumps(_release()).encode("utf-8")
    opener = FakeOpener(FakeResponse(body, status), error)
    captured_handlers: list[object] = []

    def build_opener(*handlers):
        captured_handlers[:] = handlers
        return opener

    monkeypatch.setattr(checker.urllib.request, "build_opener", build_opener)
    monkeypatch.setattr(
        checker, "_fetch_release", checker._fetch_release_in_process)
    opener.handlers = captured_handlers
    return opener


def _remote_output(tag: str = TAG, peeled: str = GATE_COMMIT,
                   tag_object: str = TAG_OBJECT) -> str:
    plain = f"refs/tags/{tag}"
    return f"{tag_object}\t{plain}\n{peeled}\t{plain}^{{}}\n"


def _stub_public_reads(monkeypatch: pytest.MonkeyPatch, *,
                       release: dict | None = None,
                       git_stdout: str | None = None,
                       git_returncode: int = 0,
                       git_stderr: str = "") -> list[list[str]]:
    _install_api(monkeypatch, body=json.dumps(
        release if release is not None else _release()).encode("utf-8"))
    seen: list[list[str]] = []
    monkeypatch.setattr(checker, "_resolve_git", lambda: Path("/test/git"))

    def fake_run_git(git, args, *, cwd, env):
        del git, cwd, env
        seen.append(list(args))
        if "check-ref-format" in args:
            return subprocess.CompletedProcess(args, 0, "", "")
        assert "ls-remote" in args
        return subprocess.CompletedProcess(
            args, git_returncode,
            _remote_output() if git_stdout is None else git_stdout,
            git_stderr,
        )

    monkeypatch.setattr(checker, "_run_git", fake_run_git)
    return seen


def _git(args: list[str], *, cwd: Path, env: dict[str, str] | None = None,
         check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=check,
        capture_output=True, text=True,
    )


def _local_repo(tmp_path: Path, *, annotated: bool = True,
                local_instead_of: str | None = None) -> tuple[Path, str, str]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    repo = tmp_path / "remote"
    env = {
        "PATH": os.environ.get("PATH", ""),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_SYSTEM": os.devnull,
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0",
    }
    _git(["init", "-q", str(repo)], cwd=tmp_path, env=env)
    _git(["-C", str(repo), "config", "user.name", "Release test"],
         cwd=tmp_path, env=env)
    _git(["-C", str(repo), "config", "user.email", "release@example.invalid"],
         cwd=tmp_path, env=env)
    (repo / "README.md").write_text("local tag fixture\n", encoding="utf-8")
    _git(["-C", str(repo), "add", "README.md"], cwd=tmp_path, env=env)
    _git(["-C", str(repo), "commit", "-q", "-m", "fixture"],
         cwd=tmp_path, env=env)
    commit = _git(["-C", str(repo), "rev-parse", "HEAD"],
                  cwd=tmp_path, env=env).stdout.strip()
    if annotated:
        _git(["-C", str(repo), "tag", "-a", TAG, "-m", "fixture tag"],
             cwd=tmp_path, env=env)
    else:
        _git(["-C", str(repo), "tag", TAG], cwd=tmp_path, env=env)
    tag_object = _git(["-C", str(repo), "rev-parse", f"refs/tags/{TAG}"],
                      cwd=tmp_path, env=env).stdout.strip()
    if local_instead_of is not None:
        _git(["-C", str(repo), "config", "--local",
              f"url.{repo.as_uri()}.insteadOf", local_instead_of],
             cwd=tmp_path, env=env)
    return repo, commit, tag_object


def shutil_which_git() -> str:
    import shutil
    found = shutil.which("git")
    assert found is not None
    return found


def test_public_command_reports_published_release_and_remote_identity(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    seen = _stub_public_reads(monkeypatch)
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", GATE_COMMIT,
    ])
    captured = capsys.readouterr()
    assert result == 0
    assert "OK: published Release 'v1.2.3'" in captured.out
    assert f"{OWNER}/{REPOSITORY}" in captured.out
    assert GATE_COMMIT in captured.out
    assert captured.err == ""
    remote_args = seen[-1]
    assert remote_args[remote_args.index("ls-remote") + 3] == REMOTE_URL


def test_public_command_refuses_an_absent_release(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _install_api(monkeypatch, error=urllib.error.HTTPError(
        "https://api.github.com/", 404, "Not Found", None, None))
    monkeypatch.setattr(checker, "_resolve_git", lambda: Path("/test/git"))
    monkeypatch.setattr(
        checker, "_run_git",
        lambda *a, **kw: subprocess.CompletedProcess([], 0, "", ""))
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", GATE_COMMIT,
    ])
    assert result == 1
    assert "HTTP 404" in capsys.readouterr().err


@pytest.mark.parametrize("release, diagnostic", [
    (_release(draft=True), "draft must be false"),
    (_release(tag="v9.9.9"), "tag_name does not match"),
    (_release(published_at=None), "published_at"),
])
def test_public_command_refuses_unpublished_or_wrong_release(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str], release: dict,
        diagnostic: str) -> None:
    _install_api(monkeypatch, body=json.dumps(release).encode("utf-8"))
    monkeypatch.setattr(checker, "_resolve_git", lambda: Path("/test/git"))
    monkeypatch.setattr(
        checker, "_run_git",
        lambda *a, **kw: subprocess.CompletedProcess([], 0, "", ""))
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", GATE_COMMIT,
    ])
    assert result == 1
    assert diagnostic in capsys.readouterr().err


@pytest.mark.parametrize("stdout, diagnostic", [
    (_remote_output(peeled="c" * 40), "does not peel to the expected commit"),
    (f"{TAG_OBJECT}\trefs/tags/{TAG}\n", "exactly one annotated tag ref"),
    (f"{TAG_OBJECT}\trefs/tags/{TAG}\n"
     f"{'d' * 40}\trefs/tags/{TAG}\n", "duplicate tag ref"),
    (f"{TAG_OBJECT}\trefs/tags/{TAG}\n"
     f"{GATE_COMMIT}\trefs/tags/other\n", "unexpected tag ref"),
    (f"not-an-object\trefs/tags/{TAG}\n{GATE_COMMIT}\trefs/tags/{TAG}^{{}}\n",
     "malformed object id"),
    (f"{GATE_COMMIT}\trefs/tags/{TAG}\n{GATE_COMMIT}\trefs/tags/{TAG}^{{}}\n",
     "lightweight, not annotated"),
])
def test_public_command_refuses_mismatched_or_ambiguous_remote_refs(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str], stdout: str,
        diagnostic: str) -> None:
    _stub_public_reads(monkeypatch, git_stdout=stdout)
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", GATE_COMMIT,
    ])
    assert result == 1
    assert diagnostic in capsys.readouterr().err


def test_public_command_reports_remote_read_failure(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _stub_public_reads(monkeypatch, git_returncode=2,
                       git_stderr="fatal: remote read failed")
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", GATE_COMMIT,
    ])
    assert result == 1
    assert "Git remote tag read failed" in capsys.readouterr().err


def test_public_command_refuses_invalid_inputs_before_remote_reads(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(
        checker, "_resolve_git",
        lambda: pytest.fail("Git must not be resolved for invalid input"))
    _install_api(monkeypatch)
    result = checker.main([
        "--repository", "../repo", "--tag", TAG,
        "--expected-commit", "not-a-full-sha",
    ])
    assert result == 1
    assert "safe GitHub path component" in capsys.readouterr().err


def test_public_command_refuses_invalid_gate_sha_before_git_or_api(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(
        checker, "_resolve_git",
        lambda: pytest.fail("Git must not be resolved for invalid input"))
    monkeypatch.setattr(
        checker, "_fetch_release",
        lambda *a: pytest.fail("API must not be read for invalid input"))
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
        "--expected-commit", "not-a-full-sha",
    ])
    assert result == 1
    assert "full 40-hex object id" in capsys.readouterr().err


def test_invalid_git_tag_is_refused_before_release_api_read(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    git = Path(shutil_which_git())
    monkeypatch.setattr(checker, "_resolve_git", lambda: git)
    monkeypatch.setattr(
        checker, "_fetch_release",
        lambda *a: pytest.fail("invalid tag must be rejected before API read"))
    result = checker.main([
        "--repository", f"{OWNER}/{REPOSITORY}", "--tag", "bad..tag",
        "--expected-commit", GATE_COMMIT,
    ])
    assert result == 1
    assert "not a valid Git tag name" in capsys.readouterr().err


@pytest.mark.parametrize("case", ["missing", "malformed", "duplicate", "different"])
def test_publication_refuses_missing_or_ambiguous_archive_proof(
        case: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    digest = "sha256:" + "a" * 64
    asset = {"name": ARCHIVE_NAME, "digest": digest, "state": "uploaded"}
    assets = {
        "missing": [],
        "malformed": [asset | {"digest": "sha256:invalid"}],
        "duplicate": [asset, asset | {"state": "starter"}],
        "different": [asset | {"digest": "sha256:" + "b" * 64}],
    }[case]
    seen = _stub_public_reads(monkeypatch, release=_release() | {"assets": assets})
    monkeypatch.setattr(checker, "_archive_proof", lambda *_: (ARCHIVE_NAME, digest))
    assert checker.main(["--repository", f"{OWNER}/{REPOSITORY}", "--tag", TAG,
                         "--expected-commit", GATE_COMMIT, "--archive", ARCHIVE_NAME]) == 1
    report = capsys.readouterr()
    assert "asset" in report.err or "archive digest" in report.err
    assert "OK" not in report.out and not any("ls-remote" in call for call in seen)


@pytest.mark.parametrize("layout", ("moved", "missing", "both", "old-and-moved-directory"))
def test_public_zip_command_requires_one_tagged_keep_list(
        tmp_path: Path, layout: str, monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str]) -> None:
    repo, _, _ = _local_repo(tmp_path)
    old = repo / "release/keep.json"
    moved = repo / "dev/release/keep.json"
    selectors = '["README.md"]'
    for path in {
        "moved": (moved,), "missing": (), "both": (old, moved),
        "old-and-moved-directory": (old, moved / "member.txt"),
    }[layout]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(selectors, encoding="utf-8")
    (repo / "notes.txt").write_text("excluded\n", encoding="utf-8")
    _git(["add", "."], cwd=repo)
    _git(["-c", "commit.gpgsign=false", "commit", "-qm", "Keep-list fixture"], cwd=repo)
    _git(["-c", "tag.gpgsign=false", "tag", "-fa", TAG, "-m", "Fixture tag"], cwd=repo)
    commit = _git(["rev-parse", "HEAD"], cwd=repo).stdout.strip()
    archive = tmp_path / "cairn.zip"
    monkeypatch.chdir(repo)
    status = build_release_zip.main([
        "--tag", TAG, "--expected-commit", commit, "--output", str(archive),
    ])
    captured = capsys.readouterr()
    if layout == "moved":
        assert status == 0, captured.err
        with zipfile.ZipFile(archive) as zipped:
            names = [entry.filename for entry in zipped.infolist() if not entry.is_dir()]
            assert names == [f"cairn-{TAG}/README.md"]
    else:
        assert status == 1, captured.err
        assert "exactly one keep list" in captured.err
        assert not archive.exists()
