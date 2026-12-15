"""`upgrade --remove-retired`: the engine's list of retired files, and what it removes.

Cairn deletes a project's copy of a file it stopped shipping only when two things
agree: the path is on the engine's own list (`_RETIRED_INSTALLS`), and the bytes
are a version Cairn shipped within the direct upgrade window (a SHA-256 digest
on that row). The project supplies
the file and the lockfile, so neither can add a name or vouch for the bytes.

The tests drive the real `scaffold.py` entry point over a real install, as
`test_roster_finalization.py` does. A project from an older Cairn is modelled by
adding the former records and files to a fresh scratch install; the bytes come
from Cairn's own git history, by the blob ids the list carries.

Guards:
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._classify_retired_records
- install._scaffold.config._RETIRED_INSTALLS
- install._scaffold.security._assert_safe_write
- install._scaffold.security._remove_unchanged_file
- install.verify_integrity.verify
- install._scaffold.upgrade._committed_copy_matches
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.upgrade._cmd_remove_retired
- install._scaffold.upgrade._git_floor_met

"""

from __future__ import annotations

import hashlib
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from install import scaffold as s  # noqa: E402
from install._scaffold import config as C  # noqa: E402
from install._scaffold.install import install_manifest

from tests._repo_root import repository_root
from tests._upgrade_fixture import _install_from_tag, _upgrade as _run_tagged_upgrade

ROOT = repository_root(Path(__file__))
EMPTY_FILE_DIGEST = hashlib.sha256(b"").hexdigest()
HEX64 = re.compile(r"[0-9a-f]{64}")
HEX40 = re.compile(r"[0-9a-f]{40}")


# ---------------------------------------------------------------------------
# The list
# ---------------------------------------------------------------------------


def _git_blob(blob: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(ROOT), "cat-file", "blob", blob],
        capture_output=True, check=False, timeout=60,
    )




# ---------------------------------------------------------------------------
# The git question: is the project's last commit holding exactly these bytes?
# ---------------------------------------------------------------------------

import os  # noqa: E402
import shutil  # noqa: E402
import stat  # noqa: E402
import time  # noqa: E402


def _remove_git_folder(path: Path) -> None:
    """Remove a `.git` folder: Windows marks Git's object files read-only, and
    will not delete one until that is lifted."""
    def make_writable(function, name, _error):
        os.chmod(name, stat.S_IWRITE)
        function(name)

    shutil.rmtree(path, onexc=make_writable)


from install._scaffold import security as SEC  # noqa: E402
from install._scaffold import upgrade as U  # noqa: E402

posix_only = pytest.mark.skipif(
    os.name == "nt", reason="the stand-in git programs here are shell scripts")
_LS = shutil.which("ls")
_WC = shutil.which("wc")
_TR = shutil.which("tr")
_ENV = shutil.which("env")
_SLEEP = shutil.which("sleep")
_YES = shutil.which("yes")


def _reset_git_floor(monkeypatch: pytest.MonkeyPatch) -> None:
    """Forget the once-per-process `git --version` answer."""
    monkeypatch.setattr(U, "_GIT_FLOOR_MET", None)


def _stand_in_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *,
                  version: str = "git version 2.54.0 (Apple Git-157)",
                  cat_file: str = "printf '%s' 'payload'",
                  name: str = "standin") -> Path:
    """Put a fake `git` first on PATH; it logs every call and answers by the script.

    Each call writes `<n>.argv` and `<n>.env` under the returned folder."""
    log = tmp_path / name / "log"
    log.mkdir(parents=True)
    bindir = tmp_path / name / "bin"
    bindir.mkdir()
    assert all((_LS, _WC, _TR, _ENV, _SLEEP, _YES)), \
        "the POSIX stand-in needs core utilities"
    ls_cmd, wc_cmd, tr_cmd, env_cmd = (
        shlex.quote(path) for path in (_LS, _WC, _TR, _ENV)
    )
    script = bindir / "git"
    script.write_text(
        "#!/bin/sh\n"
        f"n=$({ls_cmd} '{log}'/*.argv 2>/dev/null | {wc_cmd} -l | {tr_cmd} -d ' ')\n"
        f"for a in \"$@\"; do printf '%s\\n' \"$a\"; done > '{log}'/$n.argv\n"
        f"{env_cmd} > '{log}'/$n.env\n"
        "case \"$1\" in\n"
        f"  --version) printf '%s\\n' '{version}'; exit 0;;\n"
        "esac\n"
        f"{cat_file}\n",
        encoding="utf-8",
    )
    script.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    _reset_git_floor(monkeypatch)
    return log


def _logged_calls(log: Path) -> list[list[str]]:
    return [argv.read_text(encoding="utf-8").splitlines()
            for argv in sorted(
                (p for p in log.glob("*.argv") if p.stem.isdecimal()),
                key=lambda p: int(p.stem),
            )]










def _version_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str) -> tuple[bool, Path]:
    project = tmp_path / "project"
    project.mkdir()
    monkeypatch.setenv("DATA", "payload")
    # A cache left warm by an earlier node would hide the stand-in's version, so
    # the answer is read cold here: warm it first, and the stand-in must clear it.
    monkeypatch.setattr(U, "_GIT_FLOOR_MET", "met")
    log = _stand_in_git(tmp_path, monkeypatch, version=version)
    answer = U._committed_copy_matches(project, "a.py", b"payload")
    assert _logged_calls(log)[0] == ["--version"], "the version must be the first call"
    return answer, log














# ---------------------------------------------------------------------------
# The delete: one guarded leaf, through folder handles where the platform has them
# ---------------------------------------------------------------------------

BODY = b"print('shipped')\n"
HANDLES = "folder handles"
BY_PATH = "by path"
handles_only = pytest.mark.skipif(
    not (hasattr(os, "O_DIRECTORY") and hasattr(os, "O_NOFOLLOW")
         and {os.open, os.unlink, os.rmdir, os.stat} <= os.supports_dir_fd),
    reason="this platform has no folder-relative unlink (dir_fd); the by-path "
           "branch runs instead and the handle tests cannot",
)


@pytest.fixture(params=[pytest.param(HANDLES, marks=handles_only), BY_PATH])
def branch(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> str:
    """Run a test over both removal branches.

    `by path` is forced on POSIX by hiding `rmdir` from `os.supports_dir_fd`."""
    if request.param == BY_PATH:
        monkeypatch.setattr(os, "supports_dir_fd", set(os.supports_dir_fd) - {os.rmdir})
    return request.param


def _project_file(tmp_path: Path, rel: str = "a/b/tool.py") -> tuple[Path, Path]:
    target = (tmp_path / "project").resolve()
    path = target / rel
    path.parent.mkdir(parents=True)
    path.write_bytes(BODY)
    return target, path


def _supports_wrapped_dir_fd(monkeypatch: pytest.MonkeyPatch, original, replacement) -> None:
    """Keep the handle branch selected when its os.open/stat callable is wrapped."""
    supported = set(os.supports_dir_fd)
    if original in supported:
        supported.add(replacement)
    monkeypatch.setattr(os, "supports_dir_fd", supported)


def _removal(path: Path, target: Path, expected: bytes = BODY, **kwargs: object) -> str:
    try:
        removed = SEC._remove_unchanged_file(path, target, expected, **kwargs)
    except SEC.ScaffoldSecurityError:
        return "refused"
    return "removed" if removed else "kept"












# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.




# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.




# ---------------------------------------------------------------------------
# A project from an older Cairn
# ---------------------------------------------------------------------------

import functools  # noqa: E402
import json  # noqa: E402

from install._scaffold.config import strip_conditional_regions  # noqa: E402
from install._scaffold.slotmerge import substitute_tokens  # noqa: E402
from install.verify_integrity import verify  # noqa: E402
from tests._windows_programs import make_symlink

LOCK_REL = "dev/.cairn/cairn-lock.yml"
SCRIPT = "dev/tools/evolution_infer.py"
SCRIPT_2 = "dev/tools/verify_stems.py"
NESTED_SCRIPT = "dev/tools/_meter/ledger.py"
INCIDENT_GUIDE = "dev/modules/incident-trackers.md"
PLAIN_MARKDOWN = "dev/modules/incident_log_template.md"
RULES = "RULES.md"
ROWS = {row[1]: row for row in C._RETIRED_INSTALLS}
MATCHES_NONE = "matches none of the versions this Cairn knows"
CANNOT_TELL = "cannot show it is unchanged"
PROFILE = (
    "project_name: RetiredFilesTest\n"
    "test_command: pytest\n"
    "python_package: retired_test\n"
    "preset: solo-greenfield\n"
)


@functools.lru_cache(maxsize=None)
def _shipped_versions(dst: str) -> tuple[bytes, ...]:
    """Every version of the template for *dst* the list knows, oldest first."""
    versions = []
    for _digest, _commit, blob in ROWS[dst][3]:
        result = _git_blob(blob)
        assert result.returncode == 0, f"git has no blob {blob}"
        versions.append(result.stdout)
    return tuple(versions)


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _git(project: Path, *args: str, check: bool = True) -> str:
    done = subprocess.run(
        ["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t",
         "-c", "commit.gpgsign=false", *args],
        capture_output=True, text=True, check=check,
    )
    return done.stdout.strip()


def _commit_all(project: Path, message: str = "state") -> None:
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "--allow-empty", "-m", message)


def test_retired_security_files_wait_for_a_complete_cutover(tmp_path):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection="modules:\n  - content-security\n")
    old_script = project / "dev/tools/content_scan.py"
    old_guide = project / "dev/modules/content-security.md"
    original_guide = old_guide.read_bytes()
    original_script = old_script.read_bytes()
    lock = project / "dev/.cairn/cairn-lock.yml"
    security_paths = {"dev/modules/content-security.md", "dev/tools/content_scan.py"}
    original_records = [record for record in s.read_lockfile(project)["files"]
                        if record["dst"] in security_paths]

    attempted = _run_tagged_upgrade(project, "--remove-retired")
    assert attempted.returncode != 0
    assert all(path in attempted.stdout for path in security_paths)
    assert old_guide.read_bytes() == original_guide and old_script.read_bytes() == original_script
    assert [record for record in s.read_lockfile(project)["files"]
            if record["dst"] in security_paths] == original_records
    lock_before_stage = lock.read_bytes()
    staged = _run_tagged_upgrade(project, "--stage")
    assert staged.returncode == 0, staged.stdout + staged.stderr
    new_launcher = project / "dev/tools/security.py"
    staged_launcher = project / "dev/.cairn-upgrade/files/dev/tools/security.py"
    # Model an interruption after the launcher write and before publishing the lock.
    new_launcher.write_bytes(staged_launcher.read_bytes())
    attempted = _run_tagged_upgrade(project, "--remove-retired")
    assert attempted.returncode != 0 and old_script.is_file()
    attempted = _run_tagged_upgrade(project, "--finalize", "dev/tools/content_scan.py")
    assert attempted.returncode != 0 and lock.read_bytes() == lock_before_stage
    new_launcher.unlink()
    applied = _run_tagged_upgrade(project, "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr

    # A local edit remains even after verified release copies may be removed.
    old_guide.write_bytes(original_guide + b"\nLocal instructions retained for reference.\n")
    _commit_all(project, "complete security cutover")
    removed = _run_tagged_upgrade(project, "--remove-retired")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not old_script.exists()
    assert b"Local instructions retained" in old_guide.read_bytes()


_PROSE_SELECTION = ("modules:\n  - content-security\n  - claim-check\n"
                    "  - doc-drift-prevention\n  - model-selection\n")
_CLAIM_TOOL = "dev/tools/claim_check.py"
_PROSE_TOOL = "dev/tools/prose.py"
_MODEL_TOOL = "dev/tools/check_model_selection.py"
_MODEL_MAPPING = "dev/.cairn/model-selection-mapping.yml"


def test_retired_tools_wait_for_published_replacements(tmp_path):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection=_PROSE_SELECTION +
                                "  - issue-capture\nforge: github\n")
    old_scripts = {_CLAIM_TOOL, _MODEL_TOOL, "dev/tools/link_check.py", "dev/tools/sync_doc_snippets.py",
                   "dev/tools/prose_diff.py", "dev/tools/exact_replace.py",
                   "dev/tools/bootstrap_github_labels.py"}
    mapping = b"mapping:\n  - tier: medium\n    models: [project-model]\n"
    (project / _MODEL_MAPPING).write_bytes(mapping)
    _commit_all(project, "fill project model mapping")
    before = {dst: _records(project)[dst] for dst in old_scripts}
    expected = {_PROSE_TOOL, "dev/tools/_prose/claims.py", "dev/tools/_session/model_selection.py"}
    preview = _run_tagged_upgrade(project, "--plan", "--full-list")
    assert preview.returncode == 0, preview.stderr
    assert all(dst in preview.stdout for dst in expected), preview.stdout
    assert "retired, kept" in preview.stdout
    stage = _run_tagged_upgrade(project, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    staged = project / "dev/.cairn-upgrade/files"
    assert all((staged / dst).is_file() for dst in expected)
    # Even an explicitly applied stage cannot substitute the living model map.
    stage_meta = staged.parent / "stage-metadata.json"
    original_stage = stage_meta.read_bytes()
    edited_stage = json.loads(original_stage)
    edited_stage["staged_files"].append(_MODEL_MAPPING)
    edited_stage["kinds"][_MODEL_MAPPING] = "clean"
    substitute = staged / _MODEL_MAPPING
    substitute.parent.mkdir(parents=True, exist_ok=True)
    substitute.write_bytes(b"mapping: []\n")
    stage_meta.write_bytes(json.dumps(edited_stage).encode())
    refused = _run_tagged_upgrade(project, "--apply", "--force")
    assert refused.returncode != 0 and _MODEL_MAPPING in refused.stderr
    assert (project / _MODEL_MAPPING).read_bytes() == mapping
    stage_meta.write_bytes(original_stage)
    substitute.unlink()
    # An interrupted file write has no corresponding published record.
    future_launcher = project / _PROSE_TOOL
    future_launcher.write_bytes((staged / _PROSE_TOOL).read_bytes())
    attempted = _run_tagged_upgrade(project, "--remove-retired")
    assert "kept" in attempted.stdout and all((project / dst).is_file() for dst in old_scripts)
    assert {dst: _records(project)[dst] for dst in old_scripts} == before
    future_launcher.unlink()

    # Removal can publish unrelated retirements. Review a fresh stage against
    # that lock, even though the tools this test tracks all stayed in place.
    refreshed = _run_tagged_upgrade(project, "--stage")
    assert refreshed.returncode == 0, refreshed.stdout + refreshed.stderr
    applied = _run_tagged_upgrade(project, "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    records = _records(project)
    assert all(records[dst]["hash"] == _sha((project / dst).read_bytes()) for dst in expected)
    assert (project / _MODEL_MAPPING).read_bytes() == mapping
    (project / "example.md").write_text("# Example\n", encoding="utf-8")
    for command in ((_PROSE_TOOL, "check", "example.md"), ("dev/tools/session.py", "check-models")):
        result = subprocess.run([sys.executable, *command], cwd=project, capture_output=True, text=True)
        assert result.returncode == 0, result.stdout + result.stderr

    kept = "dev/tools/exact_replace.py"
    contents = (project / kept).read_bytes() + b"\n# project edit\n"
    (project / kept).write_bytes(contents)
    _commit_all(project, "complete cutover and keep a local tool edit")
    removed = _run_tagged_upgrade(project, "--remove-retired")
    assert all(not (project / dst).exists() for dst in old_scripts - {kept}), removed.stdout + removed.stderr
    assert (project / kept).read_bytes() == contents and _records(project)[kept] == before[kept]
    assert old_scripts.intersection(_records(project)) == {kept}
    finalized = _run_tagged_upgrade(project, "--finalize", kept)
    assert finalized.returncode == 0, finalized.stdout + finalized.stderr
    assert verify(project) == 0


@pytest.mark.parametrize("replacement", ["missing", "linked"])
def test_unusable_replacement_cannot_retire_or_finalize_old_checker(tmp_path, replacement):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection=_PROSE_SELECTION)
    for flag in ("--stage", "--apply"):
        result = _run_tagged_upgrade(project, flag)
        assert result.returncode == 0, result.stdout + result.stderr
    assert _read_lock(project)["tokens"]["claim_check_command"] == "python dev/tools/prose.py claims"
    old_script = project / _CLAIM_TOOL
    old_record = _records(project)[_CLAIM_TOOL]
    old_data = old_script.read_bytes()
    launcher = project / "dev/tools/_prose/claims.py"
    trusted = launcher.read_bytes()
    # The record keeps the exact expected digest despite the unusable destination.
    launcher.unlink()
    if replacement == "linked":
        copy = project / "claims-copy.py"
        copy.write_bytes(trusted)
        make_symlink(launcher, copy)

    removed = _run_tagged_upgrade(project, "--remove-retired")
    assert _CLAIM_TOOL in removed.stdout and old_script.read_bytes() == old_data
    assert _records(project)[_CLAIM_TOOL] == old_record
    # A local edit would change the hash if either finalize route ignored pending.
    old_script.write_bytes(old_data + b"\n# adopter edit\n")
    for flags in (("--finalize", _CLAIM_TOOL), ("--finalize", "--force")):
        _run_tagged_upgrade(project, *flags)
        assert _records(project)[_CLAIM_TOOL] == old_record
    # A missing retired destination is also pending, and must keep its record.
    old_script.unlink()
    scoped = _run_tagged_upgrade(project, "--finalize", _CLAIM_TOOL)
    assert scoped.returncode == 0, scoped.stdout + scoped.stderr
    assert _records(project)[_CLAIM_TOOL] == old_record


def test_acknowledging_issue_guide_review_cannot_retire_its_live_setup_script(tmp_path):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection=(
        "modules:\n  - content-security\n  - issue-capture\nforge: github\n"))
    guide = "dev/modules/issue-capture.md"
    script = "dev/tools/bootstrap_github_labels.py"
    live = (project / guide).read_bytes()
    assert b"bootstrap_github_labels.py" in live
    (project / _records(project)[guide]["base_cache"]).unlink()
    _commit_all(project, "model an unavailable issue guide ancestor")
    for flags in (("--stage",), ("--apply", "--ack-review-only")):
        result = _run_tagged_upgrade(project, *flags)
        assert result.returncode == 0, result.stdout + result.stderr
    record = _records(project)[guide]
    assert record["base_hash"] == _sha((ROOT / "templates/modules/team-gated/issue-capture.md").read_bytes())
    assert (project / guide).read_bytes() == live
    before = (project / script).read_bytes()
    refused = _run_tagged_upgrade(project, "--remove-retired")
    assert script in refused.stdout and (project / script).read_bytes() == before


@pytest.fixture(scope="session")
def pristine_install(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh install of this Cairn, committed in git; tests copy it."""
    base = tmp_path_factory.mktemp("pristine")
    target = base / "project"
    target.mkdir()
    profile = base / "profile.yml"
    profile.write_text(PROFILE, encoding="utf-8")
    assert s.main(["--config", str(profile), "--target", str(target),
                   "--cairn-root", str(ROOT), "--allow-dev"]) == 0
    _git(target, "init", "-q", "-b", "main")
    _commit_all(target, "install")
    return target


@pytest.fixture
def project(pristine_install: Path, tmp_path: Path) -> Path:
    copy = tmp_path / "project"
    shutil.copytree(pristine_install, copy, symlinks=True)
    return copy


def _read_lock(project: Path) -> dict:
    lock = s.read_lockfile(project)
    assert lock is not None
    return lock


def _write_lock(project: Path, lock: dict) -> None:
    # LF, as the installer writes it: the project's `.gitattributes` asks for LF
    # and the dirty-tree check hashes the bytes it finds.
    (project / LOCK_REL).write_text(s._emit_lock_yaml(lock), encoding="utf-8", newline="\n")


def _add_record(project: Path, record: dict) -> None:
    lock = _read_lock(project)
    lock["files"].append(record)
    _write_lock(project, lock)


def _script_record(dst: str, data: bytes, *, base: bytes | None = None) -> dict:
    return {"dst": dst, "src": ROWS[dst][0], "verbatim": True,
            "hash": _sha(data), "base_hash": _sha(data if base is None else base)}


def _add_script(project: Path, dst: str = SCRIPT, data: bytes | None = None, *,
                base: bytes | None = None, write: bool = True) -> Path:
    """Model a project that installed *dst* from an older Cairn."""
    data = _shipped_versions(dst)[-1] if data is None else data
    path = project / dst
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    _add_record(project, _script_record(dst, data, base=base))
    return path


def _rebuilt(project: Path, cache: bytes) -> bytes:
    """The text an install writes for a Markdown template: sized, then tokens."""
    lock = _read_lock(project)
    tokens = {str(k): str(v) for k, v in (lock.get("tokens") or {}).items()}
    axes = U._embedded_axes(lock.get("profile"))
    text = cache.decode("utf-8")
    text = strip_conditional_regions(text, axes) if axes else text
    return substitute_tokens(text, tokens).encode("utf-8")


def _add_markdown(project: Path, dst: str = INCIDENT_GUIDE, *,
                  cache: bytes | None = None, file: bytes | None = None,
                  write_cache: bool = True, write_file: bool = True,
                  base_cache: str | None = None) -> tuple[Path, Path]:
    """Model a project that installed the Markdown file *dst* from an older Cairn."""
    cache = _shipped_versions(dst)[-1] if cache is None else cache
    file = _rebuilt(project, cache) if file is None else file
    cache_rel = f"dev/.cairn/base/{dst}"
    path, cache_path = project / dst, project / cache_rel
    if write_file:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(file)
    if write_cache:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_bytes(cache)
    record = {"dst": dst, "src": ROWS[dst][0], "verbatim": False,
              "hash": _sha(file), "base_hash": _sha(cache),
              "base_cache": base_cache or cache_rel}
    if dst in s._LIVING_STATE_DSTS:
        record["living_state"] = True
    _add_record(project, record)
    return path, cache_path


def _upgrade(capsys: pytest.CaptureFixture[str], project: Path, *flags: str,
             ) -> tuple[int, str, str]:
    code = s.main(["upgrade", "--target", str(project), *flags,
                   "--cairn-root", str(ROOT)])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def _kind_names(report: str, label: str) -> list[str]:
    """The names a report line `<label>  N: a, b` carries; [] if there is none."""
    found = re.search(rf"^\s*{re.escape(label)}\s+\d+: (.*)$", report, re.M)
    return [] if found is None else [n.strip() for n in found.group(1).rstrip(".").split(",")]


def _flag(report: str, dst: str) -> str | None:
    found = re.search(rf"^\s*\[flag\] {re.escape(dst)}: (.*)$", report, re.M)
    return None if found is None else found.group(1)


def _tree_state(root: Path) -> dict[str, str]:
    """Every file and link under *root* (git's own folder included) with its bytes."""
    state: dict[str, str] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        # Git's background maintenance creates this lock for a moment.
        if path.parent == root / ".git" / "objects" and path.suffix == ".lock":
            continue
        if path.is_symlink():
            state[rel] = "link->" + os.readlink(path)
        elif path.is_file():
            state[rel] = hashlib.sha256(path.read_bytes()).hexdigest()
        else:
            state[rel] = "dir"
    return state


# ---------------------------------------------------------------------------
# The classifier, through `--plan`
# ---------------------------------------------------------------------------

















def test_stage_and_apply_leave_retired_files_and_records_alone(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)
    _add_script(project, SCRIPT_2, data=_shipped_versions(SCRIPT_2)[-1] + b"#\n")
    _add_markdown(project, INCIDENT_GUIDE, write_file=False, write_cache=False)
    _commit_all(project)
    lock_before = _read_lock(project)
    files_before = {d: (project / d).read_bytes() for d in (SCRIPT, SCRIPT_2)}
    for flag in ("--stage", "--apply"):
        code, out, err = _upgrade(capsys, project, flag)
        assert code == 0, (flag, out, err)
    retired = {SCRIPT, SCRIPT_2, INCIDENT_GUIDE}
    after = {r["dst"]: r for r in _read_lock(project)["files"] if r["dst"] in retired}
    before = {r["dst"]: r for r in lock_before["files"] if r["dst"] in retired}
    assert after == before
    assert {d: (project / d).read_bytes() for d in (SCRIPT, SCRIPT_2)} == files_before






# ---------------------------------------------------------------------------
# The step: `upgrade --remove-retired`
# ---------------------------------------------------------------------------

def _step(capsys: pytest.CaptureFixture[str], project: Path, *flags: str,
          ) -> tuple[int, str, str]:
    return _upgrade(capsys, project, "--remove-retired", *flags)


def _records(project: Path) -> dict[str, dict]:
    return {r["dst"]: r for r in _read_lock(project)["files"]}


def _old_project(project: Path) -> tuple[Path, Path]:
    """An untouched script and an untouched Markdown copy, committed."""
    script = _add_script(project, SCRIPT)
    markdown, _cache = _add_markdown(project, INCIDENT_GUIDE)
    _commit_all(project)
    return script, markdown


@pytest.mark.parametrize(("tag", "edit", "removable"), [
    ("v0.10.0", b"", True),
    ("v0.9.1", b"", False),
    ("v0.10.0", b"# mine\n", False),
], ids=["supported", "expired", "edited"])
def test_pulse_removal_respects_release_window_and_local_edits(
    project: Path, capsys: pytest.CaptureFixture[str], tag: str, edit: bytes, removable: bool,
) -> None:
    pulse = "dev/tools/pulse.py"
    shipped = _git_blob(f"{tag}:templates/skills/_lib/pulse.py")
    assert shipped.returncode == 0
    data = shipped.stdout + edit
    script = _add_script(project, pulse, data, base=shipped.stdout)
    _commit_all(project)
    record = _records(project)[pulse]
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    if removable:
        assert not script.exists() and pulse not in _records(project)
    else:
        assert script.read_bytes() == data and _records(project)[pulse] == record
    assert verify(project) == 0


def test_an_untouched_script_is_removed_its_record_cleared_and_integrity_passes(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    script = _add_script(project, SCRIPT)
    nested = _add_script(project, NESTED_SCRIPT)
    sibling = nested.with_name("keep.txt")
    sibling.write_text("mine", encoding="utf-8")
    _commit_all(project)
    assert verify(project) == 0
    others = {d: r for d, r in _records(project).items() if d not in (SCRIPT, NESTED_SCRIPT)}
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    assert not script.exists() and not nested.exists()
    assert sibling.is_file(), "a file the project added next to it stays"
    assert nested.parent.is_dir()
    records = _records(project)
    assert SCRIPT not in records and NESTED_SCRIPT not in records
    assert {d: r for d, r in records.items()} == others
    assert verify(project) == 0
    assert SCRIPT in out and NESTED_SCRIPT in out
    # Rerunning must preserve the remaining lock entries and the adopter file.
    code, out, _err = _step(capsys, project)
    assert code == 0 and _records(project) == others, out
    assert sibling.read_text(encoding="utf-8") == "mine"


def test_an_untouched_skill_copy_helper_from_an_older_cairn_is_removed(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """``dev/tools/skill_copy_receipts.py`` (v0.10.0 and v0.10.1) now lives in the
    session package, so a project's unedited copy is retired like any other."""
    helper = "dev/tools/skill_copy_receipts.py"
    script = _add_script(project, helper)
    _commit_all(project)
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    assert not script.exists()
    assert helper not in _records(project)
    assert verify(project) == 0






def test_an_untouched_coupling_report_is_removed_and_an_edited_one_is_kept_and_the_plan_still_runs(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    """The coupling report is now ``test_graph.py coupling``, so an unedited
    ``test_coupling.py`` from a supported release goes with its lock record; one the
    project edited is kept, named, and the upgrade plan still runs (no layout
    row points at a file no release ships)."""
    tool = "dev/tools/test_coupling.py"
    versions = _shipped_versions(tool)
    script = _add_script(project, tool, versions[0])
    expired_dst = "scripts/test_coupling.py"
    expired_src = "modules/team-gated/test_coupling.py"
    expired = _git_blob(f"v0.7.0:templates/{expired_src}")
    assert expired.returncode == 0
    expired_path = project / expired_dst
    expired_path.parent.mkdir(exist_ok=True)
    expired_path.write_bytes(expired.stdout)
    digest = _sha(expired.stdout)
    expired_record = {"dst": expired_dst, "src": expired_src, "verbatim": True,
                      "hash": digest, "base_hash": digest}
    _add_record(project, expired_record)
    _commit_all(project)
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    assert not script.exists() and tool not in _records(project)
    assert expired_path.read_bytes() == expired.stdout
    assert _records(project)[expired_dst] == expired_record
    assert verify(project) == 0

    script = _add_script(project, tool, versions[-1] + b"# mine\n", base=versions[-1])
    _commit_all(project)
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    assert script.is_file() and script.read_bytes().endswith(b"# mine\n")
    assert tool in _records(project)
    assert re.search(rf"kept\s+{re.escape(tool)}", out), out
    code, out, err = _upgrade(capsys, project, "--plan")
    assert code == 0, (out, err)




@pytest.mark.parametrize(("tag", "removable"), [
    ("v0.7.0", False), ("v0.8.0", False), ("v0.11.0", True),
])
def test_remove_retired_removes_only_rules_starters_in_the_upgrade_window(
    project: Path, capsys: pytest.CaptureFixture[str], tag: str, removable: bool,
) -> None:
    template = _git_blob(f"{tag}:templates/core/RULES.md")
    assert template.returncode == 0
    path, cache = _add_markdown(project, RULES, cache=template.stdout)
    _commit_all(project)
    original = path.read_bytes()
    record = _records(project)[RULES]
    code, out, err = _upgrade(capsys, project, "--plan")
    assert code == 0, (out, err)
    label = "retired, untouched" if removable else "retired, kept"
    assert _kind_names(out, label) == [RULES], out
    code, out, err = _step(capsys, project)
    assert code == 0, (out, err)
    if removable:
        assert not path.exists() and not cache.exists()
        assert RULES not in _records(project)
    else:
        assert path.read_bytes() == original and cache.read_bytes() == template.stdout
        assert _records(project)[RULES] == record
    assert verify(project) == 0










# Declared exception (internal hook): Hook: SEC.os.unlink patched to a silent no-op; no public route makes unlink succeed without removing the file.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.






# Declared exception (internal hook): Hook: U._commit_lock_and_caches raises to model a stop between removal and lockfile write; no public way to interrupt there.
def test_a_stop_before_the_lockfile_write_heals_on_rerun(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    script, markdown = _old_project(project)
    lock_before = (project / LOCK_REL).read_bytes()

    def stop(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("stopped before the lockfile was written")

    monkeypatch.setattr(U, "_commit_lock_and_caches", stop)
    with pytest.raises(RuntimeError):
        _step(capsys, project)
    assert not script.exists() and not markdown.exists(), "files go first"
    assert (project / LOCK_REL).read_bytes() == lock_before, "the lockfile goes last"
    monkeypatch.undo()
    assert verify(project) == 1, "records for files already gone show as missing"
    code, out, _err = _step(capsys, project)
    assert code == 0, out
    assert SCRIPT not in _records(project) and INCIDENT_GUIDE not in _records(project)
    assert verify(project) == 0




def test_plan_names_exactly_the_files_the_step_removes(
    project: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)                                              # untouched
    _add_script(project, SCRIPT_2, data=_shipped_versions(SCRIPT_2)[-1] + b"#\n")   # matches none
    _add_script(project, NESTED_SCRIPT, write=False)                          # gone
    _add_markdown(project, INCIDENT_GUIDE)                                    # untouched
    _add_markdown(project, PLAIN_MARKDOWN, cache=b"# unlisted\n")             # cannot tell
    _commit_all(project)
    _code, plan, _err = _upgrade(capsys, project, "--plan")
    promised = set(_kind_names(plan, "retired, untouched"))
    deleted = set(_kind_names(plan, "retired, already deleted"))
    kept = set(_kind_names(plan, "retired, kept"))
    assert promised == {SCRIPT, INCIDENT_GUIDE} and kept == {SCRIPT_2, PLAIN_MARKDOWN}
    before = {d: (project / d).exists() for d in promised | deleted | kept}
    before_records = set(_records(project))
    code, out, _err = _step(capsys, project)
    assert code == 0, out
    removed = {d for d, existed in before.items() if existed and not (project / d).exists()}
    cleared = before_records - set(_records(project))
    assert removed == promised
    assert cleared == promised | deleted
    assert all((project / d).exists() for d in kept)














def _spy(path: Path, marker: Path) -> str:
    path.write_text(f"#!/bin/sh\necho ran >> '{marker}'\nexit 1\n", encoding="utf-8")
    path.chmod(0o755)
    return str(path)






def _swap_for_link_after_the_decision(
    monkeypatch: pytest.MonkeyPatch, project: Path, folder: str, outside: Path,
) -> None:
    """After the step has decided what to remove, put a link where *folder* was."""
    real = U._classify_retired_records
    swapped = False

    def decide_then_swap(*args: object, **kwargs: object) -> list:
        nonlocal swapped
        decided = real(*args, **kwargs)
        if not kwargs.get("git_gate") or swapped:
            return decided
        swapped = True
        moved = project / (folder + "-moved")
        os.rename(project / folder, moved)
        make_symlink(project / folder, outside, target_is_directory=True)
        return decided

    monkeypatch.setattr(U, "_classify_retired_records", decide_then_swap)


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.




# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# ---------------------------------------------------------------------------
# `upgrade --finalize` over retired records
# ---------------------------------------------------------------------------

def _finalize(capsys: pytest.CaptureFixture[str], project: Path, *flags: str,
              ) -> tuple[int, str, str]:
    return _upgrade(capsys, project, "--finalize", *flags)










# ---------------------------------------------------------------------------
# The guide and the printed line
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Every deletion goes through the guarded leaf, and a swap inside the guard changes nothing
# ---------------------------------------------------------------------------

def _swap_inside_the_guard_after_the_decision(
    monkeypatch: pytest.MonkeyPatch, project: Path, watched: Path, folder: str,
    outside: Path,
) -> list[bool]:
    """After the step has decided, the first containment check of *watched* is
    followed by a swap of *folder* for a link to *outside*.

    The check is patched where the leaf calls it and where the step module
    calls it, so a removal that runs its own check by path is caught as well."""
    real_guard = SEC._assert_safe_write
    real_decide = U._classify_retired_records
    state = {"armed": False}
    swapped: list[bool] = []

    def guard(dst: Path, target: Path) -> None:
        real_guard(dst, target)
        if state["armed"] and not swapped and Path(dst) == watched:
            swapped.append(True)
            os.rename(project / folder, project / (folder + "-moved"))
            make_symlink(project / folder, outside, target_is_directory=True)

    def decide(*args: object, **kwargs: object) -> list:
        decided = real_decide(*args, **kwargs)
        state["armed"] = True
        return decided

    monkeypatch.setattr(SEC, "_assert_safe_write", guard)
    monkeypatch.setattr(U, "_assert_safe_write", guard)
    monkeypatch.setattr(U, "_classify_retired_records", decide)
    return swapped


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


# Declared exception (internal hook): injects a race, swap or OS error inside internal guarded removal primitive; no public way to produce it.


def test_a_hand_deleted_file_is_cleared_by_the_step_a_scoped_finalize_or_a_bare_finalize(
    project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    _add_script(project, SCRIPT)
    _commit_all(project)

    def deleted_copy(name: str) -> Path:
        copy = tmp_path / name
        shutil.copytree(project, copy, symlinks=True)
        (copy / SCRIPT).unlink()
        return copy

    bare = deleted_copy("bare")
    code, _out, err = _finalize(capsys, bare)
    assert code == 0, err
    assert SCRIPT not in _records(bare), "the deletion is not a file finalize hashes"
    scoped = deleted_copy("scoped")
    assert _finalize(capsys, scoped, SCRIPT)[0] == 0 and SCRIPT not in _records(scoped)
    step = deleted_copy("step")
    assert _step(capsys, step)[0] == 0 and SCRIPT not in _records(step)
    committed = deleted_copy("committed")
    _commit_all(committed)
    assert _finalize(capsys, committed)[0] == 0 and SCRIPT not in _records(committed)
