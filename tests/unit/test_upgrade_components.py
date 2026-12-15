"""Focused contracts for upgrade inputs, merge decisions and saved state.

Guards:
- install._scaffold.merge.parse_slots
- install._scaffold.merge.merge_file
- install._scaffold.lockfile.classify_verbatim
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._write_stage
- install._scaffold.upgrade._apply_upgrade
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.upgrade._render_review_inventory
- install._scaffold.upgrade._inventory_stage_bytes
- install._scaffold.upgrade._print_upgrade_report
- install._scaffold.upgrade._release_span_note
- install._scaffold.upgrade._old_tool_hook_notes
- install._scaffold.install._render_module_inventory
- install._scaffold.upgrade._record_discovery_outputs
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.upgrade._documentation_plan_move_lines
- install._scaffold.upgrade._reconcile_upgrade_inventory
- install._scaffold.upgrade._resolve_vendor_wrapper

"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import pytest

from install._scaffold import merge as merge_module
from install._scaffold import upgrade as upgrade_module
from install._scaffold.cli import main as install_main
from install._scaffold.config import PresetError
from install._scaffold.install import _render_module_inventory, write_install_lockfile
from install._scaffold.lockfile import classify_verbatim, read_lockfile
from install._scaffold.merge import SlotError, merge_file, parse_slots
from install._scaffold.upgrade import cmd_upgrade
from tests._release_tags import release_module_tables
from tests._repo_root import repository_root
from tests._upgrade_fixture import _install_from_tag, _upgrade as _run_tagged_upgrade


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


def _slot_block(name: str, body: str = "Body.\n") -> str:
    return f"<!-- cairn:slot {name} -->\n{body}<!-- cairn:end {name} -->\n"


_SLOT_REPORT_BASE = "head\n" + _slot_block("kept") + "tail\n"


def _merge_slot_report(theirs: str, ours: str = _SLOT_REPORT_BASE):
    return merge_file(_SLOT_REPORT_BASE, theirs, ours, {})


def _added_names(*names: str) -> str:
    return "head\n" + _slot_block("kept") + "".join(_slot_block(n) for n in names) + "tail\n"


# Declared exception (internal hook): the parser raises a non-slot error during
# the name read only under this hook.
def test_reading_added_names_catches_only_the_slot_error(monkeypatch: pytest.MonkeyPatch):
    """Only a malformed slot is excused when names are read.  Any other failure
    in that step is a defect and must reach the caller, not become "no names"."""
    real_parse = merge_module.parse_slots
    calls = []

    def failing_on_the_name_read(text):
        calls.append(text)
        # Calls 1 and 2 are the strict parses of the adopter file and of the
        # token-filled new text; the third is the first parse the name read makes.
        if len(calls) == 3:
            raise ValueError("not a slot error")
        return real_parse(text)

    monkeypatch.setattr(merge_module, "parse_slots", failing_on_the_name_read)
    with pytest.raises(ValueError, match="not a slot error"):
        _merge_slot_report(_added_names("added-one"))
    assert len(calls) == 3


# Declared exception (internal hook): the test simulates an unavailable merge
# tool. The other outcomes use ordinary merge inputs.
def test_needs_value_slot_removed_and_error_carry_no_names(monkeypatch: pytest.MonkeyPatch):
    added = _slot_block("added-one")

    needs_value = _merge_slot_report("head\n{{new_token}}\n" + _slot_block("kept") + added + "tail\n")
    assert needs_value.status == "needs-value"
    assert "new_token" in needs_value.detail
    assert "added-one" not in needs_value.detail

    # `kept` is filled by the adopter and gone upstream: slot-removed returns first.
    filled = "head\n" + _slot_block("kept", "Adopter text.\n") + "tail\n"
    removed = _merge_slot_report("head\n" + added + "tail\n", ours=filled)
    assert removed.status == "slot-removed"
    assert "kept" in removed.detail
    assert "added-one" not in removed.detail

    def refuse(*_args, **_kwargs):
        raise RuntimeError("git merge-file unavailable: test")

    monkeypatch.setattr(merge_module, "_three_way_merge", refuse)
    errored = _merge_slot_report("head\n" + _slot_block("kept") + added + "tail\n")
    assert errored.status == "error"
    assert errored.detail == "git merge-file unavailable: test"

def _filled(name: str, body: str) -> str:
    return "head\n" + _slot_block(name, body) + "tail\n"


def test_merge_result_names_a_filled_slot_whose_placeholder_changed():
    result = merge_file(_filled("kept", "Old placeholder.\n"),
                        _filled("kept", "New placeholder.\n"),
                        _filled("kept", "Adopter text.\n"), {})
    assert result.status == "clean"
    assert result.changed == "kept"
    assert result.detail == ""
    assert "Adopter text." in result.merged and "placeholder" not in result.merged


def test_a_conflict_carries_the_changed_slot_too():
    base = _filled("kept", "Old placeholder.\n")
    theirs = _filled("kept", "New placeholder.\n").replace("head", "release head")
    ours = _filled("kept", "Adopter text.\n").replace("head", "adopter head")
    result = merge_file(base, theirs, ours, {})
    assert result.status == "conflict"
    assert result.changed == "kept"


def test_a_slot_the_install_filled_from_a_token_is_not_the_adopters_text():
    """The old placeholder with tokens filled is what the install wrote, so an
    adopter body equal to it is unfilled; any other body is the adopter's."""
    base = _filled("kept", "Use {{project_name}}.\n")
    theirs = _filled("kept", "Use {{project_name}} well.\n")
    tokens = {"project_name": "Demo"}
    unfilled = merge_file(base, theirs, _filled("kept", "Use Demo.\n"), tokens)
    assert unfilled.status == "clean" and unfilled.changed == ""
    filled = merge_file(base, theirs, _filled("kept", "Our own words.\n"), tokens)
    assert filled.status == "clean" and filled.changed == "kept"


def test_a_slot_new_in_the_release_or_unchanged_is_not_a_changed_placeholder():
    base = _filled("kept", "Old placeholder.\n")
    ours = _filled("kept", "Adopter text.\n")
    same = merge_file(base, _filled("kept", "Old placeholder.\n"), ours, {})
    assert same.changed == ""
    theirs = "head\n" + _slot_block("kept", "Old placeholder.\n") \
        + _slot_block("fresh") + "tail\n"
    added = merge_file(base, theirs, ours, {})
    assert added.changed == "" and added.detail == "fresh"


def test_statuses_that_name_no_slots_carry_no_changed_slots():
    base = _filled("kept", "Old placeholder.\n")
    needs_value = merge_file(
        base, _filled("kept", "New placeholder.\n") + "{{new_token}}\n",
        _filled("kept", "Adopter text.\n"), {})
    assert needs_value.status == "needs-value" and needs_value.changed == ""
    removed = merge_file(
        base, "head\ntail\n", _filled("kept", "Adopter text.\n"), {})
    assert removed.status == "slot-removed" and removed.changed == ""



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
    assert "--config" not in output and "--init-lock" not in output.split("--stage", 1)[-1]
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
    pytest.param(b"size: small\n", b"", "size", id="missing-axis"),
    pytest.param(b"size: small\n", b"size: enormous\n", "enormous", id="invalid-axis"),
    pytest.param(b'"Demo"', b'"<your project name>"', "project_name", id="placeholder"),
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
        advice = capsys.readouterr().err
        assert "dev/strategy/" in advice and "dev/.cairn/" in advice


_REVIEW_DOCUMENT = "dev/README.md"
_STAGE_DIRECTORY = "dev/.cairn-upgrade"
_STAGE_METADATA = "stage-metadata.json"
_LOCK_PATH = "dev/.cairn/cairn-lock.yml"
_VERBATIM_TOOL = "dev/tools/tool_startup.py"


def _put_publisher_inventory(publisher: Path) -> None:
    inventory = publisher / "templates" / "core" / "dev" / "modules" / "README.md"
    inventory.parent.mkdir(parents=True)
    inventory.write_bytes(b"<!-- cairn:generated-modules:start -->\n"
                          b"<!-- cairn:generated-modules:end -->\n")
    # The stage command verifies the selected publisher's inventory renderer.
    running_root = repository_root(Path(__file__))
    for name in ("config.py", "install.py"):
        relative = Path("install") / "_scaffold" / name
        copy = publisher / relative
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes((running_root / relative).read_bytes())


@pytest.fixture
def review_only_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    upstream = publisher / "templates" / "core" / _REVIEW_DOCUMENT
    upstream.parent.mkdir(parents=True)
    upstream.write_bytes(b"# {{project_name}}\nNew upstream prose.\n")
    _put_publisher_inventory(publisher)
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
    assert "[warn]" in output and "review-only" in output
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
    assert any(_REVIEW_DOCUMENT in line and "review-only" in line
               for line in output.splitlines())


def test_apply_fail_closes_on_review_only(
    review_only_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = review_only_project
    assert _upgrade_project(review_only_project, "--stage") == 0
    capsys.readouterr()

    assert _upgrade_project(review_only_project, "--apply") == 1
    error = capsys.readouterr().err
    assert _REVIEW_DOCUMENT in error and "--ack-review-only" in error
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


@pytest.fixture
def staged_update(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    templates = publisher / "templates"
    upstream_guide = templates / "core" / "AGENTS.md"
    upstream_guide.write_bytes(b"# {{project_name}}\nPrior upstream prose.\n")
    (target / "AGENTS.md").write_bytes(b"# Demo\nPrior upstream prose.\n")
    upstream_tool = templates / "skills" / "_lib" / "tool_startup.py"
    upstream_tool.parent.mkdir(parents=True)
    upstream_tool.write_bytes(b"# Prior upstream script\n")
    tool = target / _VERBATIM_TOOL
    tool.parent.mkdir(parents=True)
    tool.write_bytes(upstream_tool.read_bytes())
    _put_profile(target)
    assert write_install_lockfile(
        target, publisher, templates,
        tokens={"project_name": "Demo", "test_command": "pytest"},
        modules=[], optional=[], profile={"axes": _AXES},
    ) is not None

    upstream_guide.write_bytes(b"# {{project_name}}\nNew upstream prose.\n")
    upstream_tool.write_bytes(b"# New upstream script\n")
    _put_publisher_inventory(publisher)
    assert _upgrade_project(prelock_project, "--stage") == 0
    assert (target / _STAGE_DIRECTORY / "files" / "AGENTS.md").is_file()
    return prelock_project


def test_apply_leaves_base_hash_equal_to_hash_for_an_untouched_verbatim(
    staged_update: tuple[Path, Path],
) -> None:
    target, _ = staged_update
    assert _upgrade_project(staged_update, "--apply") == 0
    lock = read_lockfile(target)
    assert lock is not None
    record = next(row for row in lock["files"] if row["dst"] == _VERBATIM_TOOL)
    applied = (target / _VERBATIM_TOOL).read_bytes()
    assert applied == b"# New upstream script\n"
    assert record["hash"] == "sha256:" + sha256(applied).hexdigest()
    assert record["base_hash"] == record["hash"]


def test_apply_rejects_stale_stage(staged_update: tuple[Path, Path]) -> None:
    target, _ = staged_update
    guide, lock = target / "AGENTS.md", target / _LOCK_PATH
    guide.write_bytes(guide.read_bytes() + b"\nLater edit.\n")
    before = guide.read_bytes(), lock.read_bytes()

    assert _upgrade_project(staged_update, "--apply") == 1
    assert (guide.read_bytes(), lock.read_bytes()) == before


def test_apply_rejects_changed_ancestor_since_stage(staged_update: tuple[Path, Path]) -> None:
    target, _ = staged_update
    guide, lock = target / "AGENTS.md", target / _LOCK_PATH
    before = guide.read_bytes(), lock.read_bytes()
    cache = target / "dev" / ".cairn" / "base" / "AGENTS.md"
    cache.write_bytes(cache.read_bytes() + b"changed after stage\n")

    assert _upgrade_project(staged_update, "--apply") == 1
    assert (guide.read_bytes(), lock.read_bytes()) == before
    assert (target / _STAGE_DIRECTORY).exists()


def test_apply_rejects_changed_digest_since_stage(staged_update: tuple[Path, Path]) -> None:
    target, _ = staged_update
    guide, lock_path = target / "AGENTS.md", target / _LOCK_PATH
    lock = read_lockfile(target)
    assert lock is not None
    record = next(row for row in lock["files"] if row["dst"] == "AGENTS.md")
    record["base_hash"] = "sha256:" + "0" * 64
    lock_path.write_bytes(json.dumps(lock).encode("utf-8"))
    original_guide = guide.read_bytes()

    assert _upgrade_project(staged_update, "--apply") == 1
    assert guide.read_bytes() == original_guide
    assert read_lockfile(target) == lock
    assert (target / _STAGE_DIRECTORY).exists()


def test_apply_rejects_conflict_markers(
    staged_update: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = staged_update
    stage = target / _STAGE_DIRECTORY
    (stage / "files" / "AGENTS.md").write_bytes(b"<<<<<<< ours\nx\n=======\ny\n>>>>>>> theirs\n")
    metadata = json.loads((stage / _STAGE_METADATA).read_text(encoding="utf-8"))
    assert "AGENTS.md" in metadata["staged_files"]
    assert metadata["directory_observed"]

    assert _upgrade_project(staged_update, "--apply") == 1
    assert "AGENTS.md" in capsys.readouterr().err


def test_apply_rejects_corrupt_stage(staged_update: tuple[Path, Path]) -> None:
    target, _ = staged_update
    extra = target / _STAGE_DIRECTORY / "files" / "dev" / "README.md"
    extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_bytes(b"rogue\n")

    assert _upgrade_project(staged_update, "--apply") == 1


@pytest.mark.parametrize("change", ["missing", "literal-backslash", "metadata"])
def test_apply_keeps_path_and_exact_set_refusals(
    staged_update: tuple[Path, Path], change: str,
) -> None:
    target, _ = staged_update
    stage = target / _STAGE_DIRECTORY
    guide, lock = target / "AGENTS.md", target / _LOCK_PATH
    before = guide.read_bytes(), lock.read_bytes()
    if change == "missing":
        (stage / "files" / "AGENTS.md").unlink()
    elif change == "literal-backslash":
        rogue = stage / "files" / "dev\\rogue.md"
        rogue.parent.mkdir(parents=True, exist_ok=True)
        rogue.write_bytes(b"not a manifest entry\n")
    else:
        meta_path = stage / _STAGE_METADATA
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        metadata["staged_files"].append("dev\\..\\rogue.md")
        meta_path.write_text(json.dumps(metadata), encoding="utf-8")

    assert _upgrade_project(staged_update, "--apply") != 0
    assert (guide.read_bytes(), lock.read_bytes()) == before


@pytest.fixture
def finalizable_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    templates = publisher / "templates"
    (target / "AGENTS.md").write_bytes(b"# Demo\nNew upstream prose.\n")
    (templates / "core" / "VENDOR.md").write_bytes(b"@AGENTS.md\n")
    (target / "VENDOR.md").write_bytes(b"@AGENTS.md\n")
    source = templates / "skills" / "_lib" / "tool_startup.py"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"# Installed tool\n")
    tool = target / _VERBATIM_TOOL
    tool.parent.mkdir(parents=True)
    tool.write_bytes(source.read_bytes())
    _put_profile(target)
    assert write_install_lockfile(
        target, publisher, templates,
        tokens={"project_name": "Demo", "test_command": "pytest"},
        modules=[], optional=[], profile={"axes": _AXES},
    ) is not None
    return prelock_project


def _commit_fixture(target: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("git not available")
    for args in (
        ("init", "-q"),
        ("add", "-A"),
        ("-c", "user.email=t@example.com", "-c", "user.name=Test", "-c", "commit.gpgsign=false",
         "commit", "-q", "-m", "installed files"),
    ):
        subprocess.run(["git", "-C", str(target), *args], check=True, capture_output=True)


@pytest.fixture
def committed_project(finalizable_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, _ = finalizable_project
    _commit_fixture(target)
    return finalizable_project


def test_unscoped_finalize_refuses_on_dirty_tree(committed_project: tuple[Path, Path]) -> None:
    target, _ = committed_project
    guide = target / "AGENTS.md"
    guide.write_bytes(guide.read_bytes() + b"\n<!-- concurrent WIP -->\n")
    before = (target / _LOCK_PATH).read_bytes()

    assert _upgrade_project(committed_project, "--finalize") == 1
    assert (target / _LOCK_PATH).read_bytes() == before


def test_force_overrides_finalize_dirty_tree_guard(committed_project: tuple[Path, Path]) -> None:
    target, _ = committed_project
    guide = target / "AGENTS.md"
    guide.write_bytes(guide.read_bytes() + b"\n<!-- WIP -->\n")

    assert _upgrade_project(committed_project, "--finalize", "--force") == 0


def test_scoped_finalize_touches_only_named_records(committed_project: tuple[Path, Path]) -> None:
    target, _ = committed_project
    prior = read_lockfile(target)
    assert prior is not None
    tool_before = next(row["hash"] for row in prior["files"] if row["dst"] == _VERBATIM_TOOL)
    guide, tool = target / "AGENTS.md", target / _VERBATIM_TOOL
    guide.write_bytes(guide.read_bytes() + b"\n<!-- mine -->\n")
    tool.write_bytes(tool.read_bytes() + b"\n# concurrent WIP\n")

    assert _upgrade_project(committed_project, "--finalize", "AGENTS.md") == 0
    after = read_lockfile(target)
    assert after is not None
    hashes = {row["dst"]: row["hash"] for row in after["files"]}
    assert hashes["AGENTS.md"] == "sha256:" + sha256(guide.read_bytes()).hexdigest()
    assert hashes[_VERBATIM_TOOL] == tool_before
    assert hashes[_VERBATIM_TOOL] != "sha256:" + sha256(tool.read_bytes()).hexdigest()


def test_scoped_finalize_unknown_path_fails_closed(
    finalizable_project: tuple[Path, Path],
) -> None:
    assert _upgrade_project(finalizable_project, "--finalize", "does/not/exist.md") == 1


def test_positional_path_without_finalize_rejected(tmp_path: Path) -> None:
    assert cmd_upgrade(["--target", str(tmp_path), "AGENTS.md"]) == 2


def test_scoped_finalize_renamed_wrapper_by_recorded_name(
    finalizable_project: tuple[Path, Path],
) -> None:
    target, _ = finalizable_project
    renamed = target / "CLAUDE.md"
    (target / "VENDOR.md").rename(renamed)
    renamed.write_bytes(renamed.read_bytes() + b"\n<!-- adopter edit -->\n")

    assert _upgrade_project(finalizable_project, "--finalize", "VENDOR.md") == 0
    lock = read_lockfile(target)
    assert lock is not None
    wrapper = next(row for row in lock["files"] if row["src"] == "core/VENDOR.md")
    assert wrapper["dst"] == "CLAUDE.md"
    assert wrapper["hash"] == "sha256:" + sha256(renamed.read_bytes()).hexdigest()


_INVENTORY = "dev/modules/README.md"
_GENERATED_START = "<!-- cairn:generated-modules:start -->"
_GENERATED_END = "<!-- cairn:generated-modules:end -->"


@pytest.fixture
def review_inventory_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    _put_publisher_inventory(publisher)
    inventory = target / _INVENTORY
    inventory.parent.mkdir(parents=True)
    inventory.write_bytes((publisher / "templates" / "core" / _INVENTORY).read_bytes())
    _put_profile(target)
    assert _upgrade_project(prelock_project, "--init-lock") == 0
    return prelock_project


def _set_inventory_roster(target: Path, modules: list[str]) -> None:
    lock = read_lockfile(target)
    assert lock is not None
    lock["modules"] = modules
    (target / _LOCK_PATH).write_bytes(json.dumps(lock).encode("utf-8"))


@pytest.mark.parametrize(("modules", "expected"), [
    (["model-selection", "work-intents"], ["model-selection", "work-intents"]),
    pytest.param(["model-selection", "coordination-tiers"], ["model-selection", "work-intents"],
                 id="retired-name-reads-as-successor"),
    ([], []),
    pytest.param(["model-selection", "security-review", "fold-back-ledger", "lifecycle-metrics",
                  "incident-trackers"], ["model-selection"], id="retired-roster"),
])
def test_review_inventory_renders_selected_roster_from_current_source(
    review_inventory_project: tuple[Path, Path], modules: list[str], expected: list[str],
) -> None:
    target, _ = review_inventory_project
    _set_inventory_roster(target, modules)
    inventory, lock = target / _INVENTORY, target / _LOCK_PATH
    inventory.write_bytes(inventory.read_bytes() + b"\nlocal inventory note\n")
    installed_before, lock_before = inventory.read_bytes(), lock.read_bytes()
    stage = target / _STAGE_DIRECTORY

    assert _upgrade_project(review_inventory_project, "--stage") == 0
    metadata = json.loads((stage / _STAGE_METADATA).read_text(encoding="utf-8"))
    assert metadata["modules"] == modules
    review = stage / "review-only"
    theirs = (review / f"{_INVENTORY}.theirs").read_text(encoding="utf-8")
    ours = (review / f"{_INVENTORY}.ours").read_text(encoding="utf-8")
    assert [line for line in theirs.splitlines() if line.startswith("<!-- cairn:module id=")] == [
        f"<!-- cairn:module id={name} -->" for name in expected
    ]
    assert "local inventory note" not in theirs
    assert "local inventory note" in ours
    assert (inventory.read_bytes(), lock.read_bytes()) == (installed_before, lock_before)
    assert not (target / "dev" / ".cairn" / "base").exists()


def test_review_inventory_theirs_excludes_local_edit_when_roster_matches(
    review_inventory_project: tuple[Path, Path],
) -> None:
    target, _ = review_inventory_project
    modules = ["model-selection"]
    _set_inventory_roster(target, modules)
    inventory = target / _INVENTORY
    installed = inventory.read_text(encoding="utf-8").replace(
        _GENERATED_END, _render_module_inventory(modules) + "\n" + _GENERATED_END,
    )
    inventory.write_bytes((installed + "\nprivate local note\n").encode("utf-8"))
    before = inventory.read_bytes()

    assert _upgrade_project(review_inventory_project, "--stage") == 0
    review = target / _STAGE_DIRECTORY / "review-only"
    ours = (review / f"{_INVENTORY}.ours").read_text(encoding="utf-8")
    theirs = (review / f"{_INVENTORY}.theirs").read_text(encoding="utf-8")
    assert "private local note" in ours
    assert "private local note" not in theirs
    assert [line for line in theirs.splitlines() if line.startswith("<!-- cairn:module id=")] == [
        f"<!-- cairn:module id={name} -->" for name in modules
    ]
    assert inventory.read_bytes() == before


def test_missing_installed_inventory_has_no_ours_pair(
    review_inventory_project: tuple[Path, Path],
) -> None:
    target, _ = review_inventory_project
    _set_inventory_roster(target, ["model-selection"])
    (target / _INVENTORY).unlink()

    assert _upgrade_project(review_inventory_project, "--stage") == 0
    review = target / _STAGE_DIRECTORY / "review-only"
    assert "<!-- cairn:module id=model-selection -->" in (
        review / f"{_INVENTORY}.theirs"
    ).read_text(encoding="utf-8")
    assert not (review / f"{_INVENTORY}.ours").exists()
    assert not (target / _INVENTORY).exists()


def test_duplicate_upstream_inventory_entries_refuse_and_clean_stage(
    review_inventory_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, publisher = review_inventory_project
    _set_inventory_roster(target, ["model-selection"])
    source = publisher / "templates" / "core" / _INVENTORY
    duplicate = _render_module_inventory(["model-selection"])
    source.write_bytes(source.read_text(encoding="utf-8").replace(
        _GENERATED_END, duplicate + "\n" + duplicate + "\n" + _GENERATED_END,
    ).encode("utf-8"))
    before = (target / _INVENTORY).read_bytes()
    stage = target / _STAGE_DIRECTORY
    stage.mkdir(parents=True)
    (stage / "stale-marker").write_bytes(b"previous stage")

    assert _upgrade_project(review_inventory_project, "--stage") == 2
    assert "model-selection" in capsys.readouterr().err
    assert not stage.exists()
    assert (target / _INVENTORY).read_bytes() == before
    assert not (target / "dev" / ".cairn" / "base").exists()


@pytest.mark.parametrize("malformation", [
    "missing-template", "missing-generated", "duplicate-generated", "nested-entry",
    "unmatched-entry", "entry-outside-generated",
])
def test_malformed_upstream_inventory_refuses_without_partial_stage(
    review_inventory_project: tuple[Path, Path], malformation: str,
) -> None:
    target, publisher = review_inventory_project
    _set_inventory_roster(target, ["model-selection"])
    source = publisher / "templates" / "core" / _INVENTORY
    original = source.read_text(encoding="utf-8")
    entry = "<!-- cairn:module id=model-selection -->\n"
    end_entry = "<!-- cairn:module-end id=model-selection -->\n"
    if malformation == "missing-template":
        source.unlink()
    elif malformation == "missing-generated":
        source.write_bytes(original.replace(_GENERATED_START + "\n", "").encode("utf-8"))
    elif malformation == "duplicate-generated":
        source.write_bytes(original.replace(
            _GENERATED_START, _GENERATED_START + "\n" + _GENERATED_START,
        ).encode("utf-8"))
    else:
        variants = {
            "nested-entry": entry + "<!-- cairn:module id=work-intents -->\n"
            "<!-- cairn:module-end id=work-intents -->\n" + end_entry + _GENERATED_END,
            "unmatched-entry": entry + _GENERATED_END,
            "entry-outside-generated": _GENERATED_END + "\n" + entry + end_entry,
        }
        source.write_bytes(original.replace(_GENERATED_END, variants[malformation]).encode("utf-8"))
    stage = target / _STAGE_DIRECTORY
    stage.mkdir(parents=True)
    (stage / "stale-marker").write_bytes(b"previous stage")
    before = (target / _INVENTORY).read_bytes()

    assert _upgrade_project(review_inventory_project, "--stage") == 2
    assert not stage.exists()
    assert (target / _INVENTORY).read_bytes() == before
    assert not (target / "dev" / ".cairn" / "base").exists()


@pytest.mark.parametrize("modules", [
    pytest.param(["made-up-module"], id="unknown"),
    pytest.param(["fold-back-ledger", "made-up-module", "lifecycle-metrics"], id="mixed-unknown"),
    pytest.param(["fold-back-ledger", "fold-back-ledger"], id="duplicate-retired"),
])
def test_unknown_inventory_member_refuses_stage(
    review_inventory_project: tuple[Path, Path], modules: list[str],
) -> None:
    target, _ = review_inventory_project
    _set_inventory_roster(target, modules)

    assert _upgrade_project(review_inventory_project, "--stage") == 2
    assert not (target / _STAGE_DIRECTORY).exists()


@pytest.fixture
def historical_inventory_project(
    review_inventory_project: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path]:
    target, publisher = review_inventory_project
    _set_inventory_roster(target, ["model-selection"])
    templates = publisher / "templates"
    published = {path.relative_to(templates).as_posix()
                 for path in templates.rglob("*") if path.is_file()}
    read = upgrade_module._theirs_text

    # The fixture commits one small set of templates. Avoid asking Git about
    # every absent catalog row. The actual inventory and renderer-use checks
    # still read the committed source through the normal Git reader.
    def selected_template(root, template_root, source, ref):
        if root == publisher and ref is not None and source not in published:
            return None
        return read(root, template_root, source, ref)

    monkeypatch.setattr(upgrade_module, "_theirs_text", selected_template)
    return review_inventory_project


def test_matching_historical_renderer_stages_inventory(
    historical_inventory_project: tuple[Path, Path],
) -> None:
    target, publisher = historical_inventory_project
    _commit_fixture(publisher)

    assert _upgrade_project(historical_inventory_project, "--stage", "--to", "HEAD") == 0
    theirs = target / _STAGE_DIRECTORY / "review-only" / f"{_INVENTORY}.theirs"
    text = theirs.read_text(encoding="utf-8")
    assert "<!-- cairn:module id=model-selection -->" in text
    assert "**model-selection**" in text


def test_historical_inventory_description_is_used_for_theirs(
    historical_inventory_project: tuple[Path, Path],
) -> None:
    target, publisher = historical_inventory_project
    earlier_entry = _render_module_inventory(["model-selection"]).replace(
        "Record the team's actual model assignments.", "Historical description.",
    )
    historical = "\n".join(("# Modules", "", _GENERATED_START, earlier_entry, _GENERATED_END, ""))
    (publisher / "templates" / "core" / _INVENTORY).write_bytes(historical.encode("utf-8"))
    _commit_fixture(publisher)

    assert _upgrade_project(historical_inventory_project, "--stage", "--to", "HEAD") == 0
    theirs = target / _STAGE_DIRECTORY / "review-only" / f"{_INVENTORY}.theirs"
    assert "Historical description." in theirs.read_text(encoding="utf-8")


@pytest.mark.parametrize("filename", [
    pytest.param("install.py", id="renderer"), pytest.param("config.py", id="metadata"),
])
def test_changed_historical_inventory_source_refuses_and_cleans_stage(
    historical_inventory_project: tuple[Path, Path], filename: str, capsys: pytest.CaptureFixture[str],
) -> None:
    target, publisher = historical_inventory_project
    changed = publisher / "install" / "_scaffold" / filename
    changed.write_bytes(changed.read_bytes() + b"\n# An older source revision.\n")
    _commit_fixture(publisher)
    before = (target / _INVENTORY).read_bytes()

    assert _upgrade_project(historical_inventory_project, "--stage", "--to", "HEAD") == 2
    assert filename in capsys.readouterr().err
    assert not (target / _STAGE_DIRECTORY).exists()
    assert (target / _INVENTORY).read_bytes() == before
    assert not (target / "dev" / ".cairn" / "base").exists()


def test_review_copy_keeps_a_profile_supplied_command_token(
    prelock_project: tuple[Path, Path],
) -> None:
    target, publisher = prelock_project
    _put_publisher_inventory(publisher)
    profile = _put_profile(target)
    profile.write_bytes(profile.read_bytes() + b'claim_check_command: "make claims"\n')
    source = publisher / "templates" / "modules" / "default-on" / "claim-check.md"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"Run {{claim_check_command}}.\n")
    current = target / "dev" / "modules" / "claim-check.md"
    current.parent.mkdir(parents=True)
    current.write_bytes(b"Run make claims.\n")
    assert _upgrade_project(prelock_project, "--init-lock") == 0

    assert _upgrade_project(prelock_project, "--stage") == 0
    theirs = target / _STAGE_DIRECTORY / "review-only" / "dev" / "modules" / "claim-check.md.theirs"
    text = theirs.read_text(encoding="utf-8")
    assert "make claims" in text
    assert "{{claim_check_command}}" not in text


@pytest.mark.parametrize("override", [False, True])
def test_upgrade_migrates_stock_claim_instructions_and_keeps_an_override(tmp_path, override):
    old_command = "python dev/tools/claim_check.py"
    new_command = "python dev/tools/prose.py claims"
    custom = old_command + " --project-option"
    target = _install_from_tag(tmp_path, tag="v0.11.0", selection=(
        "modules:\n  - content-security\n  - claim-check\n" +
        (f"claim_check_command: {custom}\n" if override else "")))
    recorded = read_lockfile(target)
    assert recorded["tokens"]["claim_check_command"] == (custom if override else old_command)
    profile = target / "profile.yml"
    profile_before = profile.read_bytes()
    claim_doc = target / "dev/modules/claim-check.md"
    note = claim_doc.read_text(encoding="utf-8").partition("## Template content\n")[2]
    stock = "\n".join(line for line in note.split("\n\n")[1].splitlines() if line.startswith("> "))
    assert old_command in stock
    slot = f"Run `{custom}` on the agreed files." if override else stock
    agents = target / "AGENTS.md"
    agents_text = agents.read_text(encoding="utf-8")
    match = re.search(r"(?m)^<!-- cairn:slot claim-check -->\n(.*?)^<!-- cairn:end claim-check -->",
                      agents_text, re.S)
    assert match
    agents.write_bytes((agents_text[:match.start(1)] + slot + "\n" + agents_text[match.end(1):]).encode())
    if override:
        checker = target / "dev/tools/claim_check.py"
        checker.write_bytes(b"from pathlib import Path\nPath('override-ran').touch()\nraise SystemExit(7)\n")
    _commit_fixture(target)

    staged = _run_tagged_upgrade(target, "--stage")
    assert staged.returncode == 0, staged.stdout + staged.stderr
    if not override:
        claims = target / _STAGE_DIRECTORY / "files/dev/tools/_prose/claims.py"
        trusted_claims = claims.read_bytes()
        claims.write_bytes(trusted_claims + b"\n# altered after stage\n")
        refused = _run_tagged_upgrade(target, "--apply", "--force")
        assert refused.returncode == 1 and "upgrade --stage" in refused.stderr
        assert (target / "AGENTS.md").read_text(encoding="utf-8").find(stock) >= 0
        assert read_lockfile(target)["tokens"] == recorded["tokens"]
        claims.write_bytes(trusted_claims)
    applied = _run_tagged_upgrade(target, "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    tokens = read_lockfile(target)["tokens"]
    active = custom if override else new_command
    assert tokens == {**recorded["tokens"], "claim_check_command": active}
    assert profile.read_bytes() == profile_before
    rendered = agents.read_text(encoding="utf-8")
    assert (slot if override else active) in rendered
    assert active in claim_doc.read_text(encoding="utf-8")

    if override:
        assert "dev/tools/claim_check.py" in applied.stdout
        (target / "check.md").write_bytes(b"# Test document\n")
        combined = subprocess.run([sys.executable, "dev/tools/prose.py", "check", "check.md"],
                                  cwd=target, capture_output=True, text=True)
        marker = target / "override-ran"
        assert combined.returncode != 0
        assert custom in combined.stderr and not marker.exists()
        separate = subprocess.run([sys.executable, "dev/tools/claim_check.py", "--project-option"],
                                  cwd=target, capture_output=True, text=True)
        assert separate.returncode == 7 and marker.is_file()


def test_prose_collisions_do_not_enable_an_untrusted_default_checker(tmp_path):
    target = _install_from_tag(tmp_path, tag="v0.11.0", selection=(
        "modules:\n  - content-security\n  - claim-check\n"))
    launcher = target / "dev/tools/prose.py"
    different = b"# local command wrapper\n"
    launcher.write_bytes(different)
    lock = read_lockfile(target)
    stage = _run_tagged_upgrade(target, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    assert "dev/tools/prose.py" in stage.stdout and "dev/tools/prose.py@" not in stage.stdout
    blocked = _run_tagged_upgrade(target, "--apply", "--force", "--ack-review-only")
    assert blocked.returncode != 0 and "dev/tools/prose.py" in blocked.stderr
    assert launcher.read_bytes() == different and read_lockfile(target) == lock
    launcher.unlink()

    # The optional claims module can adopt a local component as a fork. Its
    # published record still cannot make that component Cairn's default.
    claims = target / "dev/tools/_prose/claims.py"
    claims.parent.mkdir()
    claims.write_bytes(different)
    stage = _run_tagged_upgrade(target, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    authorization = re.search(r"dev/tools/_prose/claims\.py@[0-9a-f]{64}@[0-9a-f]{64}", stage.stdout)
    assert authorization, stage.stdout + stage.stderr
    for flags in (("--adopt-collisions", authorization[0]), ("--stage",), ("--apply",)):
        result = _run_tagged_upgrade(target, *flags)
        assert result.returncode == 0, result.stdout + result.stderr
    assert launcher.is_file() and claims.read_bytes() == different
    assert read_lockfile(target)["tokens"]["claim_check_command"] == "python dev/tools/claim_check.py"
    assert "python dev/tools/claim_check.py" in (target / "dev/modules/claim-check.md").read_text()


def test_review_copy_uses_profile_neutral_core_template(
    review_only_project: tuple[Path, Path],
) -> None:
    target, publisher = review_only_project
    actual = repository_root(Path(__file__)) / "templates" / "core" / "AGENTS.md"
    (publisher / "templates" / "core" / "AGENTS.md").write_bytes(actual.read_bytes())
    assert _upgrade_project(review_only_project, "--stage") == 0
    theirs = target / _STAGE_DIRECTORY / "review-only" / "AGENTS.md.theirs"
    solo = theirs.read_bytes()
    _put_profile(target, human_team="small-multi")

    assert _upgrade_project(review_only_project, "--stage") == 0
    assert theirs.read_bytes() == solo
    assert b"cairn:if" not in solo and b"cairn:endif" not in solo


def test_init_lock_follows_vendor_rename(prelock_project: tuple[Path, Path]) -> None:
    target, _ = prelock_project
    _put_profile(target)
    (target / "CLAUDE.md").write_bytes(b"@AGENTS.md\n")

    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock = read_lockfile(target)
    assert lock is not None
    records = {record["dst"]: record for record in lock["files"]}
    assert "CLAUDE.md" in records and "VENDOR.md" not in records
    renamed = records["CLAUDE.md"]
    assert renamed["src"] == "core/VENDOR.md" and renamed.get("unrecoverable_base")


def test_init_lock_warns_on_unresolvable_wrapper(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = prelock_project
    _put_profile(target)

    assert _upgrade_project(prelock_project, "--init-lock") == 0
    error = capsys.readouterr().err
    assert "[warn]" in error and "VENDOR.md" in error and "@AGENTS.md" in error
    lock = read_lockfile(target)
    assert lock is not None
    assert {record["dst"] for record in lock["files"]} == {"AGENTS.md"}


@pytest.fixture
def plan_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    templates = publisher / "templates"
    documents = (
        "AGENTS.md", "OPERATOR.md", "NOTICE.md", "dev/README.md",
        "dev/proposals/README.md", "dev/plans/README.md", "dev/rules/README.md",
    )
    for name in documents:
        upstream, installed = templates / "core" / name, target / name
        upstream.parent.mkdir(parents=True, exist_ok=True)
        installed.parent.mkdir(parents=True, exist_ok=True)
        upstream.write_bytes(b"# {{project_name}}\n\nOld prose.\n\nFooter.\n")
        installed.write_bytes(b"# Demo\n\nOld prose.\n\nFooter.\n")
    _put_profile(target)
    (publisher / "CITATION.cff").write_bytes(b"version: 0.11.0\n")
    assert write_install_lockfile(
        target, publisher, templates,
        tokens={"project_name": "Demo", "test_command": "pytest"},
        modules=[], optional=[], profile={"axes": _AXES},
    ) is not None
    for name in documents:
        (templates / "core" / name).write_bytes(b"# {{project_name}}\n\nNew prose.\n\nFooter.\n")
    _put_publisher_inventory(publisher)
    return prelock_project


def test_plan_reports_clean_untouched_after_upstream_advance(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = plan_project
    assert b"Old prose." in (target / "NOTICE.md").read_bytes()
    capsys.readouterr()

    assert _upgrade_project(plan_project, "--plan") == 0
    output = capsys.readouterr().out
    assert any("NOTICE.md" in line and "OPERATOR.md" in line for line in output.splitlines()), output


def test_plan_summary_shows_distinct_labels(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = plan_project
    guide = target / "AGENTS.md"
    guide.write_bytes(guide.read_bytes() + b"\nProject's own note.\n")
    capsys.readouterr()

    assert _upgrade_project(plan_project, "--plan") == 0
    output = capsys.readouterr().out
    groups = [line.split(":", 1) for line in output.splitlines() if re.search(r"\d+: ", line)]
    labels = [next(header.rsplit(None, 1)[0] for header, paths in groups if name in paths)
              for name in ("AGENTS.md", "NOTICE.md")]
    assert labels[0] != labels[1]
    assert "clean-locally-modified" not in output


def test_to_ref_requires_git_source(plan_project: tuple[Path, Path]) -> None:
    assert _upgrade_project(plan_project, "--plan", "--to", "v0.1.0") == 1


def test_structural_new_modules(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    capsys.readouterr()
    assert _upgrade_project(plan_project, "--plan") == 0
    assert any("work-intents" in line and "architecture-review" in line for line in capsys.readouterr().out.splitlines())


def test_full_list_prints_every_name(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    capsys.readouterr()
    assert _upgrade_project(plan_project, "--plan") == 0
    default = capsys.readouterr().out
    assert _upgrade_project(plan_project, "--plan", "--full-list") == 0
    full = capsys.readouterr().out
    default_line = next(line for line in default.splitlines() if "NOTICE.md" in line and "OPERATOR.md" in line)
    full_line = next(line for line in full.splitlines() if "NOTICE.md" in line and "OPERATOR.md" in line)
    assert default_line.endswith("...")
    assert not full_line.endswith("...")
    assert full_line.count(",") > default_line.count(",")


def test_full_list_is_refused_with_apply(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        cmd_upgrade(["--target", str(tmp_path), "--apply", "--full-list"])
    assert exit_info.value.code == 2
    captured = capsys.readouterr()
    assert all(flag in captured.out + captured.err for flag in ("--full-list", "--plan", "--stage"))


def _set_saved_version(target: Path, version: str) -> None:
    lock = read_lockfile(target)
    assert lock is not None
    lock["cairn_version"] = version
    (target / _LOCK_PATH).write_bytes(json.dumps(lock).encode("utf-8"))


@pytest.mark.parametrize(("saved", "noted"), [
    ("0.8.0", True), ("0.8", True), ("0.9.0", False), ("0.10.0", False),
    ("0.11.0", False), ("0.12.0", False), ("1.8.0", False),
])
def test_span_note_follows_the_two_minor_band_on_plan_and_stage(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str], saved: str, noted: bool,
) -> None:
    target, _ = plan_project
    _set_saved_version(target, saved)
    capsys.readouterr()
    for flag in ("--plan", "--stage"):
        _upgrade_project(plan_project, flag)
        captured = capsys.readouterr()
        report = captured.out + captured.err
        assert "Traceback" not in report
        major_minor = ".".join(saved.split(".")[:2])
        assert any(major_minor in line and "0.11" in line and "install/UPGRADE.md" in line
                   for line in report.splitlines()) is noted, flag


def test_apply_output_has_no_span_note(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = plan_project
    _set_saved_version(target, "0.6.0")
    capsys.readouterr()
    _upgrade_project(plan_project, "--apply")
    captured = capsys.readouterr()
    report = captured.out + captured.err
    assert "Traceback" not in report
    assert not any("0.6" in line and "install/UPGRADE.md" in line for line in report.splitlines())


def test_span_note_compares_with_the_running_cairn_under_to(
    historical_inventory_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, publisher = historical_inventory_project
    version = publisher / "CITATION.cff"
    version.write_bytes(b"version: 0.9.0\n")
    _commit_fixture(publisher)
    version.write_bytes(b"version: 0.11.0\n")
    _set_saved_version(target, "0.6.0")
    capsys.readouterr()

    _upgrade_project(historical_inventory_project, "--plan", "--to", "HEAD")
    captured = capsys.readouterr()
    report = captured.out + captured.err
    assert "Traceback" not in report
    assert any("0.6" in line and "0.11" in line and "install/UPGRADE.md" in line for line in report.splitlines())


def test_the_removed_documentation_plan_flag_names_the_bridge_tag(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    assert cmd_upgrade(["--target", str(tmp_path), "--documentation-plan-moved"]) == 2
    error = capsys.readouterr().err
    assert "--documentation-plan-moved" in error
    assert "v0.10.1" in error
    assert "docs/DOCUMENTATION_PLAN.md" in error


def _install_with_no_modules(project: tuple[Path, Path]) -> int:
    target, publisher = project
    profile = target.parent / "install-profile.yml"
    profile.write_bytes((_PROFILE_HEADER + "modules: []\n").encode("utf-8"))
    return install_main([
        "--config", str(profile), "--target", str(target), "--cairn-root", str(publisher),
        "--allow-dev", "--non-interactive",
    ])


def test_fail_closed_on_divergence(prelock_project: tuple[Path, Path]) -> None:
    target, _ = prelock_project
    guide = target / "AGENTS.md"
    guide.write_bytes(b"# Demo\nNew upstream prose.\n")
    assert _install_with_no_modules(prelock_project) == 0
    assert read_lockfile(target) is not None
    (target / _LOCK_PATH).unlink()
    guide.write_bytes(guide.read_bytes() + b"\n<!-- local -->\n")

    assert _install_with_no_modules(prelock_project) == 0
    assert not (target / _LOCK_PATH).exists()


def test_public_writer_refuses_secret_tokens_without_writing_state(
    finalizable_project: tuple[Path, Path],
) -> None:
    target, publisher = finalizable_project
    lock_path = target / _LOCK_PATH
    previous_lock = lock_path.read_bytes()
    lock = read_lockfile(target)
    assert lock is not None
    cache = target / "dev" / ".cairn" / "base"

    def saved_templates() -> dict[Path, bytes]:
        return {path.relative_to(cache): path.read_bytes() for path in cache.rglob("*") if path.is_file()}

    previous_templates = saved_templates()
    for name in (
        "api_token", "secret_key", "db_password", "apiKey", "secretToken",
        "dbPassword", "mysecret", "accessKey", "passwdstr",
    ):
        with pytest.raises(PresetError):
            write_install_lockfile(
                target, publisher, publisher / "templates",
                tokens={**lock["tokens"], name: "harmless-fake-value"},
                modules=[], optional=[], profile=lock["profile"],
            )
        assert lock_path.read_bytes() == previous_lock
        assert saved_templates() == previous_templates

    assert write_install_lockfile(
        target, publisher, publisher / "templates",
        tokens={**lock["tokens"], "apiKey": "harmless-fake-value"},
        modules=[], optional=[], profile=lock["profile"], allow_secret_tokens=("apiKey",),
    ) is not None
    recorded = read_lockfile(target)
    assert recorded is not None and recorded["tokens"]["apiKey"] == "harmless-fake-value"


def test_install_over_a_migrated_tree_points_at_upgrade_not_init_lock(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = prelock_project
    _put_profile(target)
    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock_path = target / _LOCK_PATH
    before = lock_path.read_bytes()
    guide = target / "AGENTS.md"
    guide.write_bytes(guide.read_bytes() + b"\nAn adopter's own line.\n")
    capsys.readouterr()

    assert _install_with_no_modules(prelock_project) == 0
    warning = next(line for line in capsys.readouterr().err.splitlines() if "[warn]" in line and _LOCK_PATH in line)
    assert "--init-lock" not in warning
    assert "upgrade" in warning and "--plan" in warning
    assert lock_path.read_bytes() == before


def test_install_without_a_readable_lockfile_points_at_init_lock(
    finalizable_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = finalizable_project
    guide = target / "AGENTS.md"
    guide.write_bytes(guide.read_bytes() + b"\nAn adopter's own line.\n")
    lock_path = target / _LOCK_PATH
    lock_path.unlink()
    for state in ("absent", "unparseable"):
        if state == "unparseable":
            lock_path.write_bytes(b"this is not a lockfile\n")
        capsys.readouterr()

        assert _install_with_no_modules(finalizable_project) == 0
        warning = next(line for line in capsys.readouterr().err.splitlines() if "[warn]" in line and _LOCK_PATH in line)
        assert "--init-lock" in warning, (state, warning)
        assert "--plan" not in warning, (state, warning)


@pytest.fixture
def hook_plan_project(plan_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, _ = plan_project
    if shutil.which("git") is None:
        pytest.skip("git not available")
    subprocess.run(["git", "-C", str(target), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(target), "config", "core.hooksPath", "custom-hooks"], check=True)
    (target / "custom-hooks").mkdir()
    return plan_project


def test_plan_names_a_hook_calling_an_old_tool_path(
    hook_plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = hook_plan_project
    hook = target / "custom-hooks" / "pre-commit"
    hook.write_bytes(b"")
    baseline = _upgrade_project(hook_plan_project, "--plan")
    capsys.readouterr()
    hook.write_bytes(b"#!/bin/sh\npython3 tools/intent.py _precommit_check\n")

    assert _upgrade_project(hook_plan_project, "--plan") == baseline
    captured = capsys.readouterr()
    report = captured.out + captured.err
    assert "pre-commit" in report and "install-precommit --refresh" in report
    assert "_precommit_check" not in report


def test_a_linked_hook_is_named_as_unchecked(
    hook_plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = hook_plan_project
    elsewhere = target.parent / "elsewhere.sh"
    elsewhere.write_bytes(b"python3 tools/intent.py _precommit_check\n")
    os.symlink(elsewhere, target / "custom-hooks" / "pre-commit")

    _upgrade_project(hook_plan_project, "--plan")
    captured = capsys.readouterr()
    report = captured.out + captured.err
    assert "pre-commit" in report
    assert "install-precommit --refresh" not in report


def test_a_hook_with_escape_bytes_prints_no_text(
    hook_plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = hook_plan_project
    (target / "custom-hooks" / "pre-commit").write_bytes(
        b"\x1b[31mpython3 tools/intent.py \xff _precommit_check\n",
    )

    _upgrade_project(hook_plan_project, "--plan")
    captured = capsys.readouterr()
    report = captured.out + captured.err
    assert "pre-commit" in report and "install-precommit --refresh" in report
    assert "\x1b" not in report
    assert "_precommit_check" not in report


def test_a_hook_calling_the_new_path_is_not_reported(
    hook_plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = hook_plan_project
    (target / "custom-hooks" / "pre-commit").write_bytes(
        b"#!/bin/sh\npython3 dev/tools/intent.py _precommit_check\n",
    )

    _upgrade_project(hook_plan_project, "--plan")
    captured = capsys.readouterr()
    assert "install-precommit --refresh" not in captured.out + captured.err


@pytest.fixture
def active_inventory_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    _put_publisher_inventory(publisher)
    templates = publisher / "templates"
    # The retired modules select a successor that needs the shared readers.
    readers = Path("modules/default-on/_source_analysis")
    shutil.copytree(repository_root(Path(__file__)) / "templates" / readers,
                    templates / readers, ignore=shutil.ignore_patterns("__pycache__"))
    (target / "AGENTS.md").write_bytes(b"# Demo\nNew upstream prose.\n")
    inventory = target / _INVENTORY
    inventory.parent.mkdir(parents=True)
    inventory.write_bytes((templates / "core" / _INVENTORY).read_bytes())
    (target / "dev" / "PLANNING.md").write_bytes(b"# Board\n")
    _put_profile(target)
    assert write_install_lockfile(
        target, publisher, templates,
        tokens={"project_name": "Demo", "test_command": "pytest"},
        modules=[], optional=[], profile={"axes": _AXES},
    ) is not None
    _set_inventory_roster(
        target, ["reflections", "claim-check", "incident-trackers", "coordination-tiers", "testing-discipline"],
    )
    return prelock_project


@pytest.fixture(scope="module")
def tagged_module_entries() -> dict[str, str]:
    entries: dict[str, str] = {}
    names = {"coordination-tiers", "testing-discipline", "incident-trackers"}
    for table in release_module_tables(repository_root(Path(__file__))):
        for name in names & table.keys():
            entries.setdefault(name, _render_module_inventory([name], table=table))
    assert entries.keys() == names
    return entries


def _add_inventory_entries(
    target: Path, entries: list[str], *, below: str = "",
) -> None:
    text = "\n".join(("# Installed modules", _GENERATED_START, *entries, _GENERATED_END, below))
    (target / _INVENTORY).write_bytes(text.encode("utf-8"))


def test_a_kept_retired_entry_goes_back_where_it_was(
    active_inventory_project: tuple[Path, Path], tagged_module_entries: dict[str, str],
) -> None:
    target, _ = active_inventory_project
    edited = ("<!-- cairn:module id=coordination-tiers -->\n"
              "- **coordination-tiers** -- edited by the adopter.\n"
              "<!-- cairn:module-end id=coordination-tiers -->")
    _add_inventory_entries(target, [
        tagged_module_entries["testing-discipline"],
        _render_module_inventory(["reflections"]),
        _render_module_inventory(["claim-check"]),
        edited,
        tagged_module_entries["incident-trackers"],
    ])

    assert _upgrade_project(active_inventory_project, "--stage") == 0
    staged = target / _STAGE_DIRECTORY / "files" / _INVENTORY
    text = staged.read_text(encoding="utf-8")
    ids = re.findall(r"<!-- cairn:module id=([a-z0-9-]+) -->", text)
    assert ids[:3] == ["reflections", "claim-check", "coordination-tiers"]
    assert set(ids[3:]) == {"work-intents", "test-graph"}
    assert "id=incident-trackers" not in text
    assert edited in text
    assert "id=testing-discipline" not in text


def test_an_adopter_note_below_the_end_marker_is_untouched(
    active_inventory_project: tuple[Path, Path], tagged_module_entries: dict[str, str],
) -> None:
    target, _ = active_inventory_project
    quoted = tagged_module_entries["coordination-tiers"]
    note = "\nAn adopter note that quotes an old entry:\n" + quoted + "\nEnd of note.\n"
    _add_inventory_entries(target, [quoted, _render_module_inventory(["reflections"])], below=note)

    assert _upgrade_project(active_inventory_project, "--stage") == 0
    staged = target / _STAGE_DIRECTORY / "files" / _INVENTORY
    text = staged.read_text(encoding="utf-8")
    assert text.endswith(note)
    opener = "<!-- cairn:module id=coordination-tiers -->"
    assert text.count(opener) == 1
    assert text.split(_GENERATED_END, 1)[0].count(opener) == 0


def test_a_documentation_plan_still_at_docs_gets_the_bridge_not_the_steps(
    plan_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, publisher = plan_project
    older = "docs/DOCUMENTATION_PLAN.md"
    source = "modules/default-on/documentation_plan_template.md"
    selected_template = publisher / "templates" / source
    selected_template.parent.mkdir(parents=True)
    selected_template.write_bytes(b"# Documentation plan\n")
    current = target / older
    current.parent.mkdir()
    current.write_bytes(selected_template.read_bytes())
    cache_name = "dev/.cairn/base/dev/DOCUMENTATION_PLAN.md"
    cache = target / cache_name
    cache.write_bytes(selected_template.read_bytes())
    digest = "sha256:" + sha256(current.read_bytes()).hexdigest()
    lock = read_lockfile(target)
    assert lock is not None
    lock["files"].append({"dst": older, "src": source, "verbatim": False,
                          "hash": digest, "base_hash": digest, "base_cache": cache_name})
    lock["modules"] = ["documentation-plan"]
    (target / _LOCK_PATH).write_bytes(json.dumps(lock).encode("utf-8"))
    capsys.readouterr()

    _upgrade_project(plan_project, "--plan")
    output = capsys.readouterr().out
    assert older in output
    assert "v0.10.1" in output
    assert "git mv docs/DOCUMENTATION_PLAN.md" not in output


def test_stock_module_filled_slot_is_reported_without_attribution(
    prelock_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    from install._scaffold.config import security_axes
    from install._scaffold.install import install_core, install_modules, run_module_merge_pass

    target, publisher = prelock_project
    templates = publisher / "templates"
    shipped = repository_root(Path(__file__)) / "templates"
    for name in ("core/AGENTS.md", "modules/team-gated/security.md"):
        destination = templates / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shipped / name, destination)
    guide = target / "AGENTS.md"
    guide.unlink()
    tokens = {"project_name": "Demo", "test_command": "pytest"}
    modules = ["content-security", "security"]
    security = {"checks": ["security-verification"]}
    install_core(templates, target, tokens, axes=_AXES | security_axes(modules, security),
                 preset="solo-greenfield")
    install_modules(templates, target, tokens, modules, security=security)
    run_module_merge_pass(templates, target, modules, security=security, non_interactive=True)
    assert write_install_lockfile(
        target, publisher, templates, tokens=tokens, modules=modules, optional=[],
        profile={"preset": "solo-greenfield", "axes": _AXES}, security=security,
    ) is not None
    agents = guide.read_text(encoding="utf-8")
    _, start, after_start = agents.partition("<!-- cairn:slot security-verification -->")
    slot, end, _ = after_start.partition("<!-- cairn:end security-verification -->")
    assert start and end and "dev/tools/security.py verify local" in slot

    # An unchanged file appears in the report but needs no staged write.
    capsys.readouterr()
    assert _upgrade_project(prelock_project, "--plan") == 0
    out = capsys.readouterr().out
    labels = upgrade_module._KIND_DISPLAY_LABEL
    difference = labels["clean-locally-modified"]
    assert difference != labels["clean"]
    assert any(line.lstrip().startswith(difference) and "AGENTS.md" in line
               for line in out.splitlines()), out


def test_finalize_preserves_verbatim_fork_detection(
    finalizable_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    target, _ = finalizable_project
    forked = target / _VERBATIM_TOOL
    lock = read_lockfile(target)
    assert lock is not None
    prior = next(row for row in lock["files"] if row["dst"] == _VERBATIM_TOOL)
    forked.write_bytes(forked.read_bytes() + b"\n# adopter fork\n")

    assert _upgrade_project(finalizable_project, "--finalize") == 0
    saved = read_lockfile(target)
    assert saved is not None
    record = next(row for row in saved["files"] if row["dst"] == _VERBATIM_TOOL)
    assert record["hash"] == "sha256:" + sha256(forked.read_bytes()).hexdigest()
    assert record["base_hash"] == prior["base_hash"] != record["hash"]

    capsys.readouterr()
    assert _upgrade_project(finalizable_project, "--plan") == 0
    lines = capsys.readouterr().out.splitlines()
    assert any("verbatim-locally-modified" in line and _VERBATIM_TOOL in line
               for line in lines), lines
    detail = next(line for line in lines if f"[flag] {_VERBATIM_TOOL}:" in line)
    for fragment in ("--finalize", "--stage", "--apply"):
        assert fragment in detail, detail
    assert "core.autocrlf" not in detail


@pytest.mark.parametrize("kind,name", [
    ("review-only", "dev/notes.md"), ("clean", "dev/\u8bb0\u5f55.md"),
])
def test_upgrade_report_supports_legacy_console_encoding(kind, name):
    import io
    from contextlib import redirect_stdout

    from install._scaffold.upgrade import FilePlan, _print_upgrade_report

    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1252", errors="strict")
    plan = FilePlan(name, kind, None, "review this", None, None)
    with redirect_stdout(console):
        _print_upgrade_report([plan], {"new_modules": [], "removed_modules": []},
                              None, mode="stage")
    console.flush()
    text = raw.getvalue().decode("cp1252")
    assert ascii(name)[1:-1] in text
    assert plan.dst == name


def _lock_modes_project(project: tuple[Path, Path]) -> None:
    target, publisher = project
    _put_profile(target)
    assert write_install_lockfile(
        target, publisher, publisher / "templates",
        tokens={"project_name": "Demo", "test_command": "pytest"},
        modules=[], optional=[], profile={"axes": _AXES},
    ) is not None
    _put_publisher_inventory(publisher)


@pytest.fixture
def locked_modes_project(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    upstream = publisher / "templates/core/AGENTS.md"
    upstream.write_bytes(b"# {{project_name}}\nPrior upstream prose.\n")
    (target / "AGENTS.md").write_bytes(b"# Demo\nPrior upstream prose.\n")
    _lock_modes_project(prelock_project)
    upstream.write_bytes(b"# {{project_name}}\nNew upstream prose.\n")
    return prelock_project


@pytest.fixture
def locked_modes_documents(prelock_project: tuple[Path, Path]) -> tuple[Path, Path]:
    target, publisher = prelock_project
    guide_tail = b"\nStable project guidance.\n\nEnd of guidance.\n"
    prior = {
        "AGENTS.md": b"# Previous guidance\n" + guide_tail,
        "VENDOR.md": b"# OLD VENDOR\n@AGENTS.md\n",
        "dev/agent_collaboration.md": b"# Previous collaboration guidance\n",
    }
    current = {
        "AGENTS.md": b"# Current guidance\n" + guide_tail,
        "VENDOR.md": b"# Vendor wrapper\n@AGENTS.md\n",
        "dev/agent_collaboration.md": b"# Current collaboration guidance\n",
    }
    core = publisher / "templates/core"
    for name, data in prior.items():
        source, installed = core / name, target / name
        source.parent.mkdir(parents=True, exist_ok=True)
        installed.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(data)
        installed.write_bytes(data)
    _lock_modes_project(prelock_project)
    for name, data in current.items():
        (core / name).write_bytes(data)
    with (target / "AGENTS.md").open("ab") as guide:
        guide.write(b"\n<!-- keep me -->\n")
    return prelock_project


@pytest.mark.parametrize("bad_evidence", [
    "altered-cache", "missing-cache", "missing-digest", "malformed-digest",
    "unreadable-cache", "invalid-utf8", "legacy-record",
])
def test_bad_ancestor_uses_review_recovery_and_preserves_evidence(
    locked_modes_project: tuple[Path, Path], bad_evidence: str, monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = locked_modes_project
    tmp_path, publisher = project
    from install._scaffold.lockfile import _emit_lock_yaml

    lock = read_lockfile(tmp_path)
    assert lock is not None
    rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
    cache = tmp_path / rec["base_cache"]
    original_bad = cache.read_bytes()
    if bad_evidence == "altered-cache":
        cache.write_bytes(original_bad + b"altered\n")
    elif bad_evidence == "missing-cache":
        cache.unlink()
    elif bad_evidence == "missing-digest":
        rec.pop("base_hash", None)
    elif bad_evidence == "malformed-digest":
        rec["base_hash"] = "sha256:1234"
    elif bad_evidence == "unreadable-cache":
        pass
    elif bad_evidence == "invalid-utf8":
        cache.write_bytes(b"\xff\xfe invalid utf8")
        rec["base_hash"] = "sha256:" + sha256(cache.read_bytes()).hexdigest()
    elif bad_evidence == "legacy-record":
        rec.pop("base_hash", None)
    lockfile = tmp_path / _LOCK_PATH
    lockfile.write_text(_emit_lock_yaml(lock), encoding="utf-8")
    lock_before_apply = read_lockfile(tmp_path)
    bad_cache_before_apply = cache.read_bytes() if cache.exists() else None
    adopter_before = (tmp_path / "AGENTS.md").read_bytes()

    if bad_evidence == "unreadable-cache":
        # Existing read seam isolates the cache's unreadable state.
        read_regular = upgrade_module.read_regular_bytes

        def read_with_unreadable_ancestor(path: Path):
            if path == cache:
                raise PermissionError("synthetic unreadable cache")
            return read_regular(path)

        with monkeypatch.context() as patcher:
            patcher.setattr(upgrade_module, "read_regular_bytes",
                            read_with_unreadable_ancestor)
            assert _upgrade_project(project, "--stage") == 0
    else:
        assert _upgrade_project(project, "--stage") == 0
    stage = tmp_path / _STAGE_DIRECTORY
    review = stage / "review-only" / "AGENTS.md.theirs"
    assert review.is_file()
    assert (tmp_path / "AGENTS.md").read_bytes() == adopter_before
    assert "AGENTS.md" in json.loads((stage / _STAGE_METADATA).read_text())["review_only"]

    if bad_evidence == "unreadable-cache":
        rc = _upgrade_project(project, "--apply", "--ack-review-only")
        assert rc == 1  # the cache became readable after this stage snapshot
        assert (tmp_path / "AGENTS.md").read_bytes() == adopter_before
        assert read_lockfile(tmp_path) == lock_before_apply
        assert stage.exists()
        return

    # Manual reconciliation selects the displayed upstream text. Apply
    # records that result and establishes its raw upstream source as the
    # next ancestor, while the original cache remains untouched evidence.
    (tmp_path / "AGENTS.md").write_text(review.read_text(), encoding="utf-8")
    assert _upgrade_project(project, "--apply", "--ack-review-only") == 0
    lock_after = read_lockfile(tmp_path)
    assert lock_after is not None
    rec_after = next(r for r in lock_after["files"] if r["dst"] == "AGENTS.md")
    assert rec_after["base_cache"] != rec["base_cache"]
    if bad_cache_before_apply is None:
        assert not cache.exists()
    else:
        assert cache.read_bytes() == bad_cache_before_apply
    new_base = tmp_path / rec_after["base_cache"]
    assert rec_after["base_hash"] == "sha256:" + sha256(new_base.read_bytes()).hexdigest()
    assert new_base.read_bytes() == (publisher / "templates" / rec_after["src"]).read_bytes()

    assert _upgrade_project(project, "--stage") == 0
    if bad_evidence == "altered-cache":
        new_base.write_bytes(b"second corrupted ancestor")
        assert _upgrade_project(project, "--stage") == 0
        review = stage / "review-only" / "AGENTS.md.theirs"
        (tmp_path / "AGENTS.md").write_text(review.read_text(), encoding="utf-8")
        assert _upgrade_project(project, "--apply", "--ack-review-only") == 0
        second = next(r for r in read_lockfile(tmp_path)["files"]
                      if r["dst"] == "AGENTS.md")
        assert second["base_cache"] != rec_after["base_cache"]
        assert new_base.read_bytes() == b"second corrupted ancestor"
        assert cache.read_bytes() == bad_cache_before_apply
        assert (tmp_path / second["base_cache"]).read_bytes() == (
            publisher / "templates" / second["src"]).read_bytes()


def test_crlf_ancestor_is_named_in_the_review_only_reason_but_never_folded(
    locked_modes_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    """Diagnostic only: a saved ancestor whose bytes match the recorded
    digest only after CRLF becomes LF stays review-only, keeps the digest
    of its raw bytes as evidence, and merges nothing on --stage."""
    project = locked_modes_project
    tmp_path, _ = project
    base = tmp_path / "dev" / ".cairn" / "base" / "AGENTS.md"
    lf_bytes = base.read_bytes()
    assert b"\r\n" not in lf_bytes and b"\n" in lf_bytes
    crlf_bytes = lf_bytes.replace(b"\n", b"\r\n")
    base.write_bytes(crlf_bytes)
    lock = read_lockfile(tmp_path)
    assert lock is not None
    rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
    assert rec["base_hash"] == "sha256:" + sha256(lf_bytes).hexdigest()
    crlf_digest = "sha256:" + sha256(crlf_bytes).hexdigest()

    capsys.readouterr()
    assert _upgrade_project(project, "--plan") == 0
    out = capsys.readouterr().out
    reason = [ln for ln in out.splitlines()
              if "AGENTS.md" in ln and "core.autocrlf" in ln]
    assert reason, out
    assert "review-only" in reason[0] and "UPGRADE.md" in reason[0], reason

    assert _upgrade_project(project, "--stage") == 0
    stage = tmp_path / _STAGE_DIRECTORY
    assert not (stage / "files" / "AGENTS.md").exists()
    assert (stage / "review-only" / "AGENTS.md.theirs").is_file()
    metadata = json.loads((stage / _STAGE_METADATA).read_bytes())
    assert "AGENTS.md" in metadata["review_only"]
    evidence = metadata["ancestor_evidence"]["AGENTS.md"]
    assert evidence["checked_base_hash"] == crlf_digest
    assert evidence["expected_base_hash"] == rec["base_hash"]
    assert crlf_digest != rec["base_hash"]


def test_altered_ancestor_keeps_the_generic_review_only_reason(
    locked_modes_project: tuple[Path, Path], capsys: pytest.CaptureFixture[str],
) -> None:
    project = locked_modes_project
    tmp_path, _ = project
    base = tmp_path / "dev" / ".cairn" / "base" / "AGENTS.md"
    base.write_bytes(base.read_bytes() + b"x")
    capsys.readouterr()
    assert _upgrade_project(project, "--plan") == 0
    out = capsys.readouterr().out
    assert any("AGENTS.md" in line and "review-only" in line for line in out.splitlines())
    assert "core.autocrlf" not in out


def test_apply_rechecks_ancestor_before_each_destination_write(
    locked_modes_documents: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    project = locked_modes_documents
    tmp_path, _ = project
    second_dst = "VENDOR.md"
    lock_before = read_lockfile(tmp_path)
    assert lock_before is not None
    original_first = (tmp_path / "AGENTS.md").read_bytes()
    assert _upgrade_project(project, "--stage") == 0
    stage = tmp_path / _STAGE_DIRECTORY
    meta = json.loads((stage / _STAGE_METADATA).read_text())
    evidenced = [dst for dst in meta["staged_files"]
                 if dst in meta["ancestor_evidence"]]
    assert "AGENTS.md" in evidenced and second_dst in evidenced

    first_path = tmp_path / evidenced[0]
    second_evidence_dst = next(dst for dst in evidenced if dst != evidenced[0])
    second_original = (tmp_path / second_evidence_dst).read_bytes()
    second_cache = tmp_path / meta["ancestor_evidence"][second_evidence_dst]["base_cache"]
    real_write_text = Path.write_text
    changed = False

    def change_later_ancestor_after_first_write(path: Path, *args, **kwargs):
        nonlocal changed
        result = real_write_text(path, *args, **kwargs)
        if path == first_path and not changed:
            second_cache.write_bytes(second_cache.read_bytes() + b"late change\n")
            changed = True
        return result

    monkeypatch.setattr(Path, "write_text", change_later_ancestor_after_first_write)
    rc = _upgrade_project(project, "--apply")
    output = capsys.readouterr().err
    assert rc == 1 and changed
    assert evidenced[0] in output and second_evidence_dst in output and "upgrade --stage" in output
    assert first_path.read_bytes() != original_first
    assert (tmp_path / second_evidence_dst).read_bytes() == second_original
    assert read_lockfile(tmp_path) == lock_before
    assert stage.exists()


def test_slot_removed_is_not_staged(prelock_project: tuple[Path, Path]) -> None:
    """A slot-removed (or any non-advancing) file is never staged,
    so it can never be applied."""
    target, publisher = prelock_project
    upstream = publisher / "templates/core/AGENTS.md"
    before = b"# Demo\n<!-- cairn:slot zzz -->\nMINE\n<!-- cairn:end zzz -->\n"
    upstream.write_bytes(b"# {{project_name}}\n<!-- cairn:slot zzz -->\nB\n<!-- cairn:end zzz -->\n")
    guide = target / "AGENTS.md"
    guide.write_bytes(upstream.read_bytes().replace(b"{{project_name}}", b"Demo"))
    _lock_modes_project(prelock_project)
    guide.write_bytes(before)
    upstream.write_bytes(b"# {{project_name}}\n")
    assert _upgrade_project(prelock_project, "--stage") == 0
    assert not (target / _STAGE_DIRECTORY / "files" / "AGENTS.md").exists()
    assert guide.read_bytes() == before


def test_apply_accepts_windows_filesystem_path_rendering(
    locked_modes_documents: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    from pathlib import PureWindowsPath

    target, _ = locked_modes_documents
    assert _upgrade_project(locked_modes_documents, "--stage") == 0
    files = target.resolve() / _STAGE_DIRECTORY / "files"
    relative_to = Path.relative_to
    observed = []

    def windows_relative(path, *other, **kwargs):
        relative = relative_to(path, *other, **kwargs)
        if other == (files,):
            observed.append(relative.as_posix())
            return PureWindowsPath(relative.as_posix())
        return relative

    monkeypatch.setattr(Path, "relative_to", windows_relative)
    assert _upgrade_project(locked_modes_documents, "--apply") == 0
    assert observed and any("/" in name for name in observed)
    assert "keep me" in (target / "AGENTS.md").read_text(encoding="utf-8")
    lock = read_lockfile(target)
    assert lock is not None
    assert "dev/agent_collaboration.md" in {row["dst"] for row in lock["files"]}


def test_discovery_records_use_windows_posix_keys(
    prelock_project: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pathlib import PureWindowsPath

    target, publisher = prelock_project
    target = target.resolve()
    _put_publisher_inventory(publisher)
    board = "dev/PLANNING.md"
    inventory = "dev/modules/README.md"
    board_template = publisher / "templates/core" / board
    board_template.write_bytes(b"# Project board\n\n## Onboarding\n")
    for name in (board, inventory):
        installed = target / name
        installed.parent.mkdir(parents=True, exist_ok=True)
        installed.write_bytes((publisher / "templates/core" / name).read_bytes())
    profile = _put_profile(target)
    shutil.copyfile(profile, target / "profile.yml")
    assert _upgrade_project(prelock_project, "--init-lock") == 0
    lock_before = read_lockfile(target)
    assert lock_before is not None
    names = {board, inventory}
    recorded = {row["dst"]: row["hash"] for row in lock_before["files"]
                if row["dst"] in names}
    assert recorded.keys() == names

    module = "dual-review"
    module_source = "modules/team-gated/dual-review.md"
    source = publisher / "templates" / module_source
    source.parent.mkdir(parents=True)
    shipped = repository_root(Path(__file__)) / "templates"
    shutil.copyfile(shipped / module_source, source)

    relative_to = Path.relative_to
    observed = set()

    def windows_relative(path, *other, **kwargs):
        relative = relative_to(path, *other, **kwargs)
        if other == (target,):
            observed.add(relative.as_posix())
            return PureWindowsPath(relative.as_posix())
        return relative

    monkeypatch.setattr(Path, "relative_to", windows_relative)
    assert _upgrade_project(prelock_project, "--adopt-module", module) == 0
    lock = read_lockfile(target)
    assert lock is not None
    assert names <= observed
    after = {row["dst"]: row["hash"] for row in lock["files"] if row["dst"] in names}
    assert after.keys() == names
    for name, digest in after.items():
        assert digest == "sha256:" + sha256((target / name).read_bytes()).hexdigest()
        assert digest != recorded[name]
