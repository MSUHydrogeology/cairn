"""Install-path tests for the lifecycle-routine skills.

A real scaffold of a scratch adopter repo must:

* install both ``SKILL.md`` sources to ``.agents/skills/<name>/`` and the CLI to
  ``dev/tools/session.py`` -- unconditionally, with no module selected (Decision
  5: skills install like core);
* record each canonical skill artifact in ``dev/.cairn/cairn-lock.yml`` -- the two
  ``SKILL.md`` files non-verbatim (with a ``base_cache`` + ``base_hash`` -> the
  3-way-merge upgrade path) and ``dev/tools/session.py`` verbatim (hash-only, no
  base cache);
* write ``dev/.cairn/base/...`` cache entries for the non-verbatim skills;
* write the per-worktree Git-administration interpreter binding and retain the
  legacy ``dev/.cairn/local-env.json`` ignore entry;
* leave an installed, runnable CLI: ``session-start`` runs read-only.

Guards:
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.config._SKILLS_MAPPINGS
- install._scaffold.cli.main
- install/_scaffold/install.py
- templates/skills/_data/vendor_targets.yml
- templates/skills/session-start/SKILL.md
- templates/skills/session-start/drain.md
- templates/skills/session-end/SKILL.md
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py
- templates/skills/_lib/meter.py
- templates/skills/_lib/_session/skill_copies.py
- install/_scaffold/security.py

Whole-file guard reasons:
install/_scaffold/install.py — the binding writer and the link and denied-access refusals the test asserts run in this file (protected: refusal path stays whole).
templates/skills/_data/vendor_targets.yml — the install makes copies per this whole target list.
templates/skills/session-start/SKILL.md — the test compares the installed copy and its lock record's cache with this whole file.
templates/skills/session-start/drain.md — the test checks the installed copy and its lock record's cache.
templates/skills/session-end/SKILL.md — the test compares the installed copy and its lock record's cache with this whole file.
templates/skills/_lib/session.py — the test checks the installed copy is verbatim and runs it read-only.
templates/skills/_lib/git_read.py — the test checks the installed copy is verbatim.
templates/skills/_lib/meter.py — the test checks the install writes no consent or ledger for this tool and its copy is verbatim.
templates/skills/_lib/_session/skill_copies.py — the test's refusal of a skill-copy receipt that is a link is raised in this whole file (protected: refusal path stays whole).
install/_scaffold/security.py — the receipt and write reads behind that refusal run through this whole file (protected: refusal path stays whole).

Checks:
- A fresh install with no modules installs both lifecycle skills and the
  session CLI at their canonical paths.
- The lockfile records the session CLI and the git reader as verbatim files
  with a hash only, and the two skill files with a cached base for 3-way merge.
- A fresh install stores the per-checkout interpreter binding in the git
  administration folder, not in checkout content, and keeps the legacy
  local-env ignore entry.
- A fresh install creates no meter consent file and no usage ledger.
- A fan-out that hits a containment failure exits non-zero without a traceback,
  and the binding still stays out of checkout content.
- The installed session-start command runs in a git repository and reports
  that it finished gathering state.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_skills_install.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import main, read_lockfile  # noqa: E402

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "skills").exists(),
    reason="templates/skills not available",
)

SKILL_START = ".agents/skills/session-start/SKILL.md"
DRAIN = ".agents/skills/session-start/drain.md"
SKILL_END = ".agents/skills/session-end/SKILL.md"
CLI = "dev/tools/session.py"
METER = "dev/tools/meter.py"
GIT_READ = "dev/tools/git_read.py"


@pytest.fixture()
def scaffolded(tmp_path: Path) -> Path:
    target = tmp_path.resolve()
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: SkillsTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])
    assert rc == 0
    return target


def test_skills_install_to_canonical_paths(scaffolded: Path):
    for rel in (SKILL_START, DRAIN, SKILL_END, CLI, METER, GIT_READ):
        assert (scaffolded / rel).is_file(), f"missing installed artifact: {rel}"
    assert (scaffolded / METER).read_bytes() == (
        TEMPLATES_ROOT / "skills/_lib/meter.py").read_bytes()
    assert (scaffolded / GIT_READ).read_bytes() == (
        TEMPLATES_ROOT / "skills/_lib/git_read.py").read_bytes()


def test_lockfile_records_skills_with_correct_cache_policy(scaffolded: Path):
    lock = read_lockfile(scaffolded)
    assert lock is not None, "lockfile was not written on a clean install"
    by_dst = {rec["dst"]: rec for rec in lock["files"]}

    # The CLI is verbatim: hash-only, no base cache (a script is merged by the
    # hash policy, not a 3-way merge).
    cli = by_dst[CLI]
    assert cli["verbatim"] is True
    assert "hash" in cli and "base_cache" not in cli

    git_read = by_dst[GIT_READ]
    assert git_read["verbatim"] is True
    assert "hash" in git_read and "base_cache" not in git_read

    # The SKILL.md sources are substituted: base cache + base hash -> they ride
    # the same 3-way-merge upgrade path as core docs.
    for rel in (SKILL_START, DRAIN, SKILL_END):
        rec = by_dst[rel]
        assert rec["verbatim"] is False
        assert "base_cache" in rec and "base_hash" in rec
        assert (scaffolded / rec["base_cache"]).is_file()


def test_git_admin_binding_written_and_legacy_path_stays_ignored(scaffolded: Path):
    git_dir = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=scaffolded,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    cfg = Path(git_dir) / "cairn" / "local-env.json"
    assert cfg.is_file()
    data = json.loads(cfg.read_text(encoding="utf-8"))
    assert set(data) == {"interpreter"}
    assert Path(data["interpreter"]).is_absolute()

    gitignore = (scaffolded / ".gitignore").read_text(encoding="utf-8")
    assert "dev/.cairn/local-env.json" in gitignore
    assert "dev/.cairn/handoff.lock" in gitignore
    assert "dev/measurement/meter.json" in gitignore


@pytest.mark.parametrize("partial", [False, True])
@pytest.mark.parametrize(
    "denial", ["binding-inspection", "binding-parent"],
    ids=["binding-inspection", "binding-parent-access"],
)
def test_install_refuses_denied_binding_access_before_writing(
    tmp_path, monkeypatch, capsys, partial, denial,
):
    import os
    from install._scaffold import install

    target = (tmp_path / "project").resolve()
    target.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    cfg = tmp_path / "profile.yml"
    cfg.write_text(
        "project_name: BindingRefusal\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    if partial:
        (target / "dev").mkdir()
        (target / "dev" / "adopter.txt").write_text("keep\n", encoding="utf-8")

    before = {
        path.relative_to(target).as_posix(): path.read_bytes()
        for path in target.rglob("*") if path.is_file()
    }
    binding = Path(subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=target,
        check=True, capture_output=True, text=True,
    ).stdout.strip()) / "cairn" / "local-env.json"
    if denial == "binding-parent":
        binding.parent.mkdir(parents=True)
    real_lstat = os.lstat
    real_access = os.access

    def deny_binding(path, *args, **kwargs):
        if denial == "binding-inspection" and os.fspath(path) == os.fspath(binding):
            raise PermissionError("binding access denied")
        return real_lstat(path, *args, **kwargs)

    def deny_parent_access(path, mode, *args, **kwargs):
        if denial == "binding-parent" and os.fspath(path) == os.fspath(binding.parent):
            return False
        return real_access(path, mode, *args, **kwargs)

    monkeypatch.setattr(install.os, "lstat", deny_binding)
    monkeypatch.setattr(install.os, "access", deny_parent_access)
    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])
    after = {
        path.relative_to(target).as_posix(): path.read_bytes()
        for path in target.rglob("*") if path.is_file()
    }
    output = capsys.readouterr()
    assert rc == 2
    assert after == before
    assert "interpreter binding refused" in output.err
    assert "Traceback" not in output.err


def test_install_does_not_create_meter_consent_or_ledger(scaffolded: Path):
    assert not (scaffolded / ".cairn" / "meter.json").exists()
    assert not (scaffolded / ".cairn" / "meter" / "ledger.json").exists()
    assert not (scaffolded / "dev" / ".cairn" / "meter.json").exists()


def test_failed_fanout_keeps_binding_in_git_admin_and_exits_nonzero(tmp_path, capsys):
    # A containment failure during fan-out must not put machine state in
    # checkout content, and main() returns a crisp non-zero, not a traceback.
    import os
    target = tmp_path.resolve()
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: FailTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    outside = target.parent / (target.name + "-outside")
    outside.mkdir()
    # The fault: the adopter's skill-copy receipt is a link to a missing file
    # outside the project. Fan-out refuses it (measured by the Security Review
    # of the 2026-11-30 linked-.claude proposal). `.claude` must exist so
    # fan-out reaches the receipt.
    (target / ".claude").mkdir()
    receipt = target / "dev" / ".cairn" / "skill-copy-receipt.json"
    receipt.parent.mkdir(parents=True)
    os.symlink(outside / "receipt.json", receipt)
    link_before = os.readlink(receipt)

    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])

    assert rc == 2  # crisp non-zero, not a traceback
    assert "skills fan-out refused (containment)" in capsys.readouterr().err
    git_dir = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=target,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    env = Path(git_dir) / "cairn" / "local-env.json"
    assert env.is_file()
    assert not (target / "dev" / ".cairn" / "local-env.json").exists()
    assert list(outside.iterdir()) == []
    assert os.readlink(receipt) == link_before


@pytest.mark.parametrize("linked", [".agents", ".agents/skills"])
def test_linked_agents_folder_is_refused_plainly(tmp_path, capsys, linked):
    import os
    target = tmp_path.resolve()
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: LinkTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    outside = target.parent / (target.name + "-outside")
    outside.mkdir()
    if linked == ".agents/skills":
        (target / ".agents").mkdir()
    os.symlink(outside, target / linked, target_is_directory=True)

    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])

    said = capsys.readouterr()
    assert rc == 2
    assert "Traceback" not in said.out + said.err
    assert "lifecycle skills install refused (containment)" in said.err
    assert list(outside.iterdir()) == []


def test_linked_claude_folder_is_left_alone_with_a_warning(tmp_path, capsys):
    # By the Maintainer's decision of 2026-11-30 (install/SAFETY.md, residual
    # risk 3), a linked `.claude` is left alone: the install warns and succeeds.
    import os
    target = tmp_path.resolve()
    subprocess.run(["git", "init", "-q"], cwd=target, check=True)
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: LinkTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    outside = target.parent / (target.name + "-outside")
    outside.mkdir()
    (outside / "marker.txt").write_text("untouched", encoding="utf-8")
    os.symlink(outside, target / ".claude", target_is_directory=True)
    before = sorted(p.name for p in outside.iterdir())

    rc = main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])

    assert rc == 0
    said = capsys.readouterr()
    assert "preserved: `.claude` is a link or not a folder" in said.out + said.err
    assert sorted(p.name for p in outside.iterdir()) == before
    assert (outside / "marker.txt").read_text(encoding="utf-8") == "untouched"
    git_dir = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=target,
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    assert (Path(git_dir) / "cairn" / "local-env.json").is_file()
    assert not (target / "dev" / ".cairn" / "local-env.json").exists()


def test_installed_cli_runs_read_only(scaffolded: Path):
    # session-start needs a git repo to gather state.
    subprocess.run(["git", "init", "-q"], cwd=scaffolded, check=True)
    subprocess.run(["git", "add", "-A"], cwd=scaffolded, check=True,
                   capture_output=True)
    subprocess.run(
        ["git", "-c", "user.email=t@e.com", "-c", "user.name=T",
         "-c", "commit.gpgsign=false", "commit", "-q", "-m", "init"],
        cwd=scaffolded, check=True, capture_output=True,
    )
    proc = subprocess.run(
        [sys.executable, str(scaffolded / CLI), "session-start"],
        cwd=scaffolded, capture_output=True, text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert "session-start gather complete" in proc.stdout
