"""Focused contracts for upgrade inputs, merge decisions and saved state.

Guards:
- install._scaffold.merge.parse_slots
- install._scaffold.merge.merge_file
- install._scaffold.lockfile.classify_verbatim
- install._scaffold.lockfile.read_lockfile
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_init_lock
"""

from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path

import pytest

from install._scaffold.install import write_install_lockfile
from install._scaffold.lockfile import classify_verbatim, read_lockfile
from install._scaffold.merge import SlotError, merge_file, parse_slots
from install._scaffold.upgrade import cmd_upgrade
from tests._repo_root import repository_root


def test_lockfile_caches_raw_templates_for_mergeable_files_only(tmp_path: Path) -> None:
    target = tmp_path / "project"
    cairn_root = tmp_path / "publisher"
    templates = cairn_root / "templates"
    raw = "# {{project_name}}\n"
    raw_guide = templates / "core" / "AGENTS.md"
    raw_guide.parent.mkdir(parents=True)
    raw_guide.write_bytes(raw.encode("utf-8"))
    target.mkdir()
    (target / "AGENTS.md").write_bytes(b"# Demo\n")
    script = b"# Example shipped script\n"
    raw_script = templates / "skills" / "_lib" / "tool_startup.py"
    raw_script.parent.mkdir(parents=True)
    raw_script.write_bytes(script)
    installed_script = target / "dev" / "tools" / "tool_startup.py"
    installed_script.parent.mkdir(parents=True)
    installed_script.write_bytes(script)

    written = write_install_lockfile(
        target, cairn_root, templates,
        tokens={"project_name": "Demo"}, modules=[], optional=[], profile={},
    )
    lock = read_lockfile(target)
    assert written is not None and lock is not None
    records = {record["dst"]: record for record in lock["files"]}
    assert set(records) == {"AGENTS.md", "dev/tools/tool_startup.py"}
    guide = records["AGENTS.md"]
    assert (target / guide["base_cache"]).read_bytes() == raw.encode("utf-8")
    assert "base_cache" not in records["dev/tools/tool_startup.py"]
    assert not list((target / "dev" / ".cairn" / "base").rglob("*.py"))


def test_parse_slots_returns_name_and_body() -> None:
    slots = parse_slots("a\n<!-- cairn:slot x -->\nB\n<!-- cairn:end x -->\nc\n")
    assert [(slot.name, slot.body) for slot in slots] == [("x", "B")]


@pytest.mark.parametrize("text", [
    "<!-- cairn:slot a -->\n<!-- cairn:end a -->\n"
    "<!-- cairn:slot a -->\n<!-- cairn:end a -->\n",
    "<!-- cairn:slot a -->\n<!-- cairn:slot b -->\n"
    "<!-- cairn:end b -->\n<!-- cairn:end a -->\n",
    "<!-- cairn:end a -->\n",
    "<!-- cairn:slot a -->\n<!-- cairn:end b -->\n",
    "<!-- cairn:slot a -->\nbody\n",
])
def test_parse_slots_rejects_malformed_layout(text: str) -> None:
    with pytest.raises(SlotError):
        parse_slots(text)


_BASE = ("# {{project_name}}\nIntro.\n"
         "<!-- cairn:slot n -->\nPH\n<!-- cairn:end n -->\nFoot.\n")
_OURS = ("# Demo\nIntro.\n"
         "<!-- cairn:slot n -->\nMINE\n<!-- cairn:end n -->\nFoot.\n")
_TOKENS = {"project_name": "Demo"}


def test_clean_fold_preserves_slot() -> None:
    theirs = _BASE.replace("Intro.\n", "Intro.\nNEW doctrine.\n")
    result = merge_file(_BASE, theirs, _OURS, _TOKENS)
    assert result.status == "clean"
    assert "MINE" in result.merged and "NEW doctrine." in result.merged
    assert "PH" not in result.merged


def test_slot_survives_prose_rewrite() -> None:
    theirs = _BASE.replace("Intro.", "Rewritten intro.").replace("Foot.", "New foot.")
    result = merge_file(_BASE, theirs, _OURS, _TOKENS)
    assert "MINE" in result.merged


def test_true_conflict_emits_markers() -> None:
    ours = _OURS.replace("Intro.", "Intro (ours).")
    theirs = _BASE.replace("Intro.", "Intro (theirs).")
    result = merge_file(_BASE, theirs, ours, _TOKENS)
    assert result.status == "conflict"
    assert "<<<<<<< ours" in result.merged and ">>>>>>> theirs" in result.merged


def test_slot_removed_fail_closed() -> None:
    theirs = "# {{project_name}}\nIntro.\nFoot.\n"
    result = merge_file(_BASE, theirs, _OURS, _TOKENS)
    assert result.status == "slot-removed"


def test_empty_slot_body_transplants_faithfully() -> None:
    base = ("# {{project_name}}\n"
            "<!-- cairn:slot n -->\n\n<!-- cairn:end n -->\nFoot.\n")
    ours = "# Demo\n<!-- cairn:slot n -->\n<!-- cairn:end n -->\nFoot.\n"
    theirs = base.replace("Foot.", "New foot.")
    result = merge_file(base, theirs, ours, _TOKENS)
    assert result.status == "clean", (result.status, result.merged)
    assert "New foot." in result.merged
    assert parse_slots(result.merged)[0].body == ""


def test_needs_value_is_non_advancing() -> None:
    theirs = _BASE.replace("Intro.", "Owner: {{owner_email}}")
    result = merge_file(_BASE, theirs, _OURS, _TOKENS)
    assert result.status == "needs-value"


def test_classify_verbatim_against_saved_hash() -> None:
    script = b"print('x')\n"
    digest = "sha256:" + sha256(script).hexdigest()
    assert classify_verbatim(script, digest, b"print('v2')\n") == "update"
    assert classify_verbatim(b"forked\n", digest, b"v2\n") == "locally-modified"
    assert classify_verbatim(script, digest, script) == "up-to-date"
    assert classify_verbatim(None, digest, script) == "missing"


def test_plan_refuses_a_target_without_a_lockfile(tmp_path: Path) -> None:
    (tmp_path / "dev").mkdir()
    cairn_root = repository_root(Path(__file__))
    result = cmd_upgrade([
        "--target", str(tmp_path), "--plan", "--cairn-root", str(cairn_root),
    ])
    assert result == 1


@pytest.fixture
def prelock_project(tmp_path: Path) -> tuple[Path, Path]:
    target = tmp_path / "project"
    publisher = tmp_path / "publisher"
    guide = publisher / "templates" / "core" / "AGENTS.md"
    guide.parent.mkdir(parents=True)
    guide.write_bytes(b"# {{project_name}}\nNew upstream prose.\n")
    target.mkdir()
    (target / "AGENTS.md").write_bytes(b"# Demo\nLocal prose.\n")
    return target, publisher


_AXES = {
    "age": "greenfield", "size": "small", "complexity": "simple",
    "language": "single", "human_team": "solo", "agent_team": "single",
}
_PROFILE_HEADER = 'project_name: "Demo"\ntest_command: "pytest"\n'


def _put_profile(target: Path, **axes: str) -> Path:
    profile = target / "dev" / ".cairn" / "profile.yml"
    profile.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f"{axis}: {value}\n" for axis, value in (_AXES | axes).items())
    profile.write_bytes((_PROFILE_HEADER + body).encode("utf-8"))
    return profile


def _upgrade_project(project: tuple[Path, Path], flag: str) -> int:
    target, publisher = project
    return cmd_upgrade(["--target", str(target), "--cairn-root", str(publisher), flag])


def test_init_lock_marks_mergeable_files_unrecoverable(prelock_project: tuple[Path, Path]) -> None:
    target, _ = prelock_project
    _put_profile(target)

    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock = read_lockfile(target)
    assert lock is not None and lock["migrated"] is True
    mergeable = [record for record in lock["files"] if not record["verbatim"]]
    assert mergeable and all(record.get("unrecoverable_base") for record in mergeable)


def test_init_lock_then_plan_is_review_only(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = prelock_project
    _put_profile(target)
    assert _upgrade_project(prelock_project, "--init-lock") == 0
    capsys.readouterr()

    _upgrade_project(prelock_project, "--plan")

    assert "review-only" in capsys.readouterr().out


def test_migration_note_never_advises_reinstalling_over_the_tree(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = prelock_project
    _put_profile(target)

    assert _upgrade_project(prelock_project, "--init-lock") == 0

    output = capsys.readouterr().out
    assert "review-only" in output
    assert not re.search(r"re-?install", output, re.IGNORECASE)
    assert "--stage" in output


def test_init_lock_without_config_writes_a_template_and_refuses(
    prelock_project: tuple[Path, Path],
) -> None:
    target, _ = prelock_project

    assert _upgrade_project(prelock_project, "--init-lock") != 0
    assert read_lockfile(target) is None
    profile = (target / "dev" / ".cairn" / "profile.yml").read_text(encoding="utf-8")
    assert "<small|medium|large>" in profile
    assert "age: greenfield" in profile
    assert "agent_team: single" in profile


def test_init_lock_embeds_the_full_profile(prelock_project: tuple[Path, Path]) -> None:
    target, _ = prelock_project
    overrides = {"size": "large", "complexity": "complex"}
    _put_profile(target, **overrides)

    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock = read_lockfile(target)
    assert lock is not None
    assert lock["profile"]["axes"] == _AXES | overrides
    assert lock["tokens"]["project_name"] == "Demo"


@pytest.mark.parametrize(("before", "after", "diagnostic"), [
    pytest.param(b"size: small\n", b"", "missing axis", id="missing-axis"),
    pytest.param(b"size: small\n", b"size: enormous\n", "invalid axis", id="invalid-axis"),
    pytest.param(b'"Demo"', b'"<your project name>"', "placeholder", id="placeholder"),
])
def test_init_lock_rejects_invalid_profile(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
    before: bytes, after: bytes, diagnostic: str,
) -> None:
    target, _ = prelock_project
    profile = _put_profile(target)
    profile.write_bytes(profile.read_bytes().replace(before, after))

    assert _upgrade_project(prelock_project, "--init-lock") == 1
    assert read_lockfile(target) is None
    assert diagnostic in capsys.readouterr().err


@pytest.mark.parametrize(("location", "revision"), [
    pytest.param(".cairn", "abc1234", id="current"),
    pytest.param("strategy", "def5678", id="legacy"),
])
def test_init_lock_recovers_the_commit_from_the_manifest(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
    location: str, revision: str,
) -> None:
    target, _ = prelock_project
    _put_profile(target)
    home = target / "dev" / location
    home.mkdir(exist_ok=True)
    (home / "demo-fidelity-manifest.yml").write_bytes(f'cairn_commit: "{revision}"\n'.encode())

    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock = read_lockfile(target)
    assert lock is not None and lock["cairn_commit"] == revision
    if location == "strategy":
        assert "legacy" in capsys.readouterr().err
