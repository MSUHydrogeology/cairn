"""Focused contracts for upgrade inputs, merge decisions and saved state.

Guards:
- install._scaffold.merge.parse_slots
- install._scaffold.merge.merge_file
- install._scaffold.lockfile.classify_verbatim
- install._scaffold.lockfile.read_lockfile
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._write_stage
- install._scaffold.upgrade._apply_upgrade
"""

from __future__ import annotations

import re
import stat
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


def _upgrade_project(project: tuple[Path, Path], *flags: str) -> int:
    target, publisher = project
    return cmd_upgrade(["--target", str(target), "--cairn-root", str(publisher), *flags])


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


_REVIEW_DOCUMENT = "dev/README.md"
_STAGE_DIRECTORY = "dev/.cairn-upgrade"


@pytest.fixture
def review_only_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    upstream = publisher / "templates" / "core" / _REVIEW_DOCUMENT
    upstream.parent.mkdir(parents=True)
    upstream.write_bytes(b"# {{project_name}}\nNew upstream prose.\n")
    inventory = upstream.parent / "modules" / "README.md"
    inventory.parent.mkdir()
    inventory.write_bytes(b"<!-- cairn:generated-modules:start -->\n"
                          b"<!-- cairn:generated-modules:end -->\n")
    # The stage command verifies the selected publisher's inventory renderer.
    running_root = repository_root(Path(__file__))
    for name in ("config.py", "install.py"):
        relative = Path("install") / "_scaffold" / name
        copy = publisher / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes((running_root / relative).read_bytes())
    _put_profile(target)
    (target / _REVIEW_DOCUMENT).write_bytes(b"# Demo\nProject's own prose.\n")
    assert _upgrade_project(prelock_project, "--init-lock") == 0
    return prelock_project


def test_review_only_surfaced_per_file(
    review_only_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    capsys.readouterr()
    _upgrade_project(review_only_project, "--plan")
    output = capsys.readouterr().out
    assert "manual merge owed" in output
    assert _REVIEW_DOCUMENT in output
    assert "--ack-review-only" in output


def test_plan_writes_nothing(review_only_project: tuple[Path, Path]) -> None:
    target, _ = review_only_project

    def snapshot() -> dict[str, tuple[object, ...]]:
        entries: dict[str, tuple[object, ...]] = {}
        for path in (target, *sorted(target.rglob("*"))):
            info = path.lstat()
            mode = stat.S_IMODE(info.st_mode)
            entry = (stat.S_IFMT(info.st_mode), mode)
            if stat.S_ISLNK(info.st_mode):
                contents = (path.readlink().as_posix(),)
            elif stat.S_ISREG(info.st_mode):
                contents = (path.read_bytes(),)
            else:
                contents = ()
            entries[path.relative_to(target).as_posix()] = (*entry, *contents)
        return entries

    before = snapshot()
    assert _upgrade_project(review_only_project, "--plan") == 0
    assert not (target / _STAGE_DIRECTORY).exists()
    assert snapshot() == before


def test_stage_writes_review_only_pair(review_only_project: tuple[Path, Path]) -> None:
    target, _ = review_only_project
    assert _upgrade_project(review_only_project, "--stage") == 0
    stage = target / _STAGE_DIRECTORY
    assert (stage / "review-only" / f"{_REVIEW_DOCUMENT}.theirs").is_file()
    assert (stage / "review-only" / f"{_REVIEW_DOCUMENT}.ours").is_file()
    assert not (stage / "files" / _REVIEW_DOCUMENT).exists()


def test_stage_review_only_file_missing_only_theirs(
    review_only_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = review_only_project
    (target / _REVIEW_DOCUMENT).unlink()
    capsys.readouterr()

    assert _upgrade_project(review_only_project, "--stage") == 0
    review = target / _STAGE_DIRECTORY / "review-only"
    assert (review / f"{_REVIEW_DOCUMENT}.theirs").is_file()
    assert not (review / f"{_REVIEW_DOCUMENT}.ours").exists()
    output = capsys.readouterr().out
    assert any(_REVIEW_DOCUMENT in line and "review-only" in line and "missing on disk" in line
               for line in output.splitlines())


def test_apply_fail_closes_on_review_only(
    review_only_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = review_only_project
    assert _upgrade_project(review_only_project, "--stage") == 0
    capsys.readouterr()

    assert _upgrade_project(review_only_project, "--apply") == 1
    error = capsys.readouterr().err
    assert "not complete" in error and "--ack-review-only" in error
    assert (target / _STAGE_DIRECTORY).exists()


def test_apply_ack_review_only_overrides_and_cleans(
    review_only_project: tuple[Path, Path],
) -> None:
    target, _ = review_only_project
    lock_before = read_lockfile(target)
    assert lock_before is not None
    before = next(record for record in lock_before["files"] if record["dst"] == _REVIEW_DOCUMENT)
    assert _upgrade_project(review_only_project, "--stage") == 0
    stage = target / _STAGE_DIRECTORY
    assert (stage / "review-only").exists()

    assert _upgrade_project(review_only_project, "--apply", "--ack-review-only") == 0
    assert not stage.exists()
    lock_after = read_lockfile(target)
    assert lock_after is not None
    after = next(record for record in lock_after["files"] if record["dst"] == _REVIEW_DOCUMENT)
    assert after["hash"] == before["hash"]
