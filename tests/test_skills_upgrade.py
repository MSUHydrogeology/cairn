"""Upgrade round-trip for the lifecycle-routine skills (Chunk 4.5 of the
executing plan `2026-06-01-claude-cairn-vendor-neutral-skills`).

The canonical skill artifacts participate in the shipped
upgrade machinery exactly like a ``core/`` file --

* a substituted ``SKILL.md`` an adopter customized **rides the token-/slot-aware
  3-way merge** and the verbatim CLI (``dev/tools/session.py``) follows the **hash
  policy** -- both pinned in ``test_upgrade_side_door_parity.py``
  (``test_adopter_edit_survives_an_upstream_change``).

Guards:
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile.read_lockfile
- install._scaffold.config._SKILLS_GITIGNORE
- install._scaffold.security._assert_safe_write
- install._scaffold.install.seed_gitignore
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.install_skills
- install._scaffold.install.fan_out_skills
- install._scaffold.install._assert_ordinary_skill_path
- install._scaffold.install.load_vendor_targets
- install._scaffold.lockfile.classify_verbatim
- install._scaffold.security._write_by_replacing
- install._scaffold.merge.merge_file
- install/_scaffold/upgrade.py
- install/_scaffold/skill_copy_receipts.py
- templates/skills/_lib/skill_copy_receipts.py
- templates/skills/_data/vendor_targets.yml
- templates/skills/session-start/SKILL.md
- templates/skills/session-end/SKILL.md
- templates/skills/_lib/session.py
- templates/skills/_lib/meter.py

Whole-file guard reasons:
install/_scaffold/upgrade.py — the stage and apply refusals over a linked .gitignore, the skill-copy refresh and the stale-hash heal run through this file (protected: refusal path stays whole).
install/_scaffold/skill_copy_receipts.py — the receipt rules that decide refresh, preserve and refuse run in this whole file (protected: refusal path stays whole).
templates/skills/_lib/skill_copy_receipts.py — the test checks the shipped receipts helper against the engine's whole copy.
templates/skills/_data/vendor_targets.yml — the upgrade makes copies per this whole target list.
templates/skills/session-start/SKILL.md — the upgrade merges and records this whole file and the test checks the result.
templates/skills/session-end/SKILL.md — the upgrade merges and records this whole file and the test checks the result.
templates/skills/_lib/session.py — the test checks the verbatim hash policy and the stale-hash heal on this whole file.
templates/skills/_lib/meter.py — the test checks the upgrade adds and records this whole verbatim file.

Checks:
- ``upgrade --plan`` lists the skill files an upgrade will add as new files. (bootstrap/UPGRADE.md:513-530)
- An upgrade that adds the skills records them in the lockfile and installs them into the vendor read-path. (bootstrap/UPGRADE.md:513-530)
- The stage metadata for a new file holds only references to it, never its contents. (bootstrap/UPGRADE.md:530)
- The skills ignore entry is written once, even when ``--apply`` seeds it again. (bootstrap/UPGRADE.md:513-520)
- ``--stage`` and ``--apply`` refuse, and write nothing, when ``.gitignore`` is a link; ``--plan`` still writes nothing. (bootstrap/UPGRADE.md:513-520)
- A verbatim file that matches upstream but records a stale hash is healed on apply. (bootstrap/UPGRADE.md:513-520)

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_skills_upgrade.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install import scaffold as s  # noqa: E402
from tests._windows_programs import make_symlink

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "skills").exists(),
    reason="templates/skills not available",
)

SKILL_START = ".agents/skills/session-start/SKILL.md"
METER = "dev/tools/meter.py"


def _install(target: Path) -> None:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ]) == 0


# ---------------------------------------------------------------------------
# Fold-back #47: a pre-skills adopter (lockfile predates the skills) acquires
# the skills on upgrade -- detected as `new-core`, brought in, copied to the
# alternate harness path, and recorded in the lockfile. Fold-back #48: a
# verbatim file hand-synced to
# exactly the new upstream is `up-to-date`, not a fork, and its stale lock hash
# heals on apply.
# ---------------------------------------------------------------------------

SKILL_END = ".agents/skills/session-end/SKILL.md"
LIFECYCLE = "dev/tools/session.py"
_SKILL_DSTS = {SKILL_START, SKILL_END, LIFECYCLE, METER}


def _make_pre_skills(target: Path) -> None:
    """Mutate a freshly-installed tree to look like a **pre-skills adopter**:
    drop the skills entries from the lockfile and delete the on-disk skill
    files + their base caches, so the lockfile no longer knows the skills exist
    (the state an adopter who bootstrapped before skills lands in)."""
    import shutil

    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] not in _SKILL_DSTS]
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")
    for rel in (".agents", LIFECYCLE, METER, "dev/.cairn/base/.agents"):
        p = target / rel
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()


def test_pre_skills_apply_records_skills_in_lockfile_and_copies_them(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_skills(target)
    # A vendor read-path present -> the copy route emits files when its parent
    # already exists.
    (target / ".claude").mkdir(exist_ok=True)

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0

    # On disk and copied to the claude-code read-path.
    assert (target / SKILL_START).exists()
    assert (target / LIFECYCLE).exists()
    copied = target / ".claude/skills/session-start/SKILL.md"
    assert copied.is_file() and not copied.is_symlink()
    assert copied.read_bytes() == (target / SKILL_START).read_bytes()
    # Recorded in the lockfile (the whole point of #47).
    lock = s.read_lockfile(target)
    dsts = {r["dst"] for r in lock["files"]}
    assert _SKILL_DSTS <= dsts, f"missing from lock: {_SKILL_DSTS - dsts}"
    # Mergeable SKILL.md re-seeded its base cache; verbatim CLI did not.
    assert (target / "dev/.cairn/base" / SKILL_START).exists()
    cli_rec = next(r for r in lock["files"] if r["dst"] == LIFECYCLE)
    assert cli_rec["verbatim"] is True and "base_cache" not in cli_rec
    assert (target / METER).read_bytes() == (
        TEMPLATES_ROOT / "skills/_lib/meter.py").read_bytes()
    assert not (target / ".cairn" / "meter.json").exists()
    assert not (target / ".cairn" / "meter" / "ledger.json").exists()


def test_apply_refreshes_an_existing_skill_copy_without_adding_a_skill(tmp_path: Path):
    target = tmp_path.resolve()
    (target / ".claude").mkdir(exist_ok=True)
    _install(target)
    canonical = target / SKILL_START
    copied = target / ".claude/skills/session-start/SKILL.md"
    assert copied.read_bytes() == canonical.read_bytes()

    canonical.write_text("adopter canonical revision\n", encoding="utf-8")
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    stage = json.loads(
        (target / "dev/.cairn-upgrade/stage-metadata.json").read_text(encoding="utf-8")
    )
    assert SKILL_START not in stage["new_entries"]
    assert s.main(base + ["--apply"]) == 0

    assert copied.is_file() and not copied.is_symlink()
    assert copied.read_bytes() == canonical.read_bytes()


def test_apply_preserves_edited_and_unowned_skill_copy_files(tmp_path: Path):
    target = tmp_path.resolve()
    (target / ".claude").mkdir(exist_ok=True)
    _install(target)
    copied = target / ".claude/skills/session-start/SKILL.md"
    adopter_file = target / ".claude/skills/session-start/adopter-note.md"
    copied.write_text("adopter edit\n", encoding="utf-8")
    adopter_file.write_text("adopter-owned file\n", encoding="utf-8")
    receipt = target / "dev/.cairn/skill-copy-receipt.json"
    receipt_before = receipt.read_bytes()

    canonical = target / SKILL_START
    canonical.write_text("adopter canonical revision\n", encoding="utf-8")
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0

    assert copied.read_text(encoding="utf-8") == "adopter edit\n"
    assert adopter_file.read_text(encoding="utf-8") == "adopter-owned file\n"
    assert receipt.read_bytes() == receipt_before


def test_stage_metadata_new_entries_are_refs_only(tmp_path: Path):
    """Plan-review rec 4b: stage-metadata carries only references for new-core
    files (src / verbatim / base_cache), never file bodies."""
    import json

    target = tmp_path.resolve()
    _install(target)
    _make_pre_skills(target)
    assert s.main([
        "upgrade", "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--stage",
    ]) == 0

    meta = json.loads(
        (target / "dev/.cairn-upgrade/stage-metadata.json").read_text())
    new_entries = meta["new_entries"]
    assert _SKILL_DSTS <= set(new_entries)
    for info in new_entries.values():
        assert set(info) <= {"src", "verbatim", "base_cache"}, info


def test_skills_gitignore_seeded_idempotently_on_apply(tmp_path: Path):
    """Plan-review rec 4a: skills .gitignore seeding routes through the
    idempotent seed_gitignore -- the entry the install already seeded is not
    duplicated when --apply re-seeds it."""
    target = tmp_path.resolve()
    _install(target)            # the install seeds the skills .gitignore entries
    _make_pre_skills(target)
    pre = s._SKILLS_GITIGNORE[0]
    gi = target / ".gitignore"
    assert gi.read_text().splitlines().count(pre) == 1, "install should seed once"

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    # --apply re-seeds via the idempotent seed_gitignore -> still exactly one.
    assert gi.read_text().splitlines().count(pre) == 1


#: What a hostile checkout could make `.gitignore` point at: a stand-in for a
#: file elsewhere on the machine that the seed must never append to.
_OUTSIDE_BYTES = b"# a file that belongs to someone else\nalias ll='ls -l'\n"

#: The one-line remedy every refusal of a linked `.gitignore` carries.
_REMEDY = "replace the link with a regular file, then re-run"


def _link_gitignore_outside(target: Path, outside: Path) -> None:
    """Replace the installed ``.gitignore`` with a link to *outside*."""
    outside.parent.mkdir(parents=True, exist_ok=True)
    outside.write_bytes(_OUTSIDE_BYTES)
    (target / ".gitignore").unlink()
    make_symlink(target / ".gitignore", outside)


def test_stage_over_a_linked_gitignore_refuses_before_staging_anything(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    """``--stage`` seeds the ignore entry for its review surface as its last
    step. A linked ``.gitignore`` must stop it before the review surface is
    written, not after: a stage that exists but could not be ignored invites a
    broad ``git add`` to commit it."""
    target = tmp_path.resolve()
    _install(target)
    _make_pre_skills(target)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock_before = lock_path.read_bytes()
    capsys.readouterr()

    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(CAIRN_ROOT), "--stage"])

    err = capsys.readouterr().err
    assert rc == 2, err
    assert ".gitignore seed refused (containment)" in err
    assert "symlinked destination" in err
    assert _REMEDY in err
    assert not (target / "dev" / ".cairn-upgrade").exists()
    assert lock_path.read_bytes() == lock_before
    assert outside.read_bytes() == _OUTSIDE_BYTES


def test_apply_over_a_linked_gitignore_refuses_before_applying_anything(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
):
    """An upgrade that adds skills seeds ``.gitignore`` after the files are
    swapped in and the lockfile has advanced. A link planted after ``--stage``
    must stop ``--apply`` before the first of those writes: a refusal that
    arrives once the upgrade is applied reports a failure for work that
    happened. The stage is left intact so the apply can be re-run once the
    link is replaced."""
    target = tmp_path.resolve()
    _install(target)
    _make_pre_skills(target)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    stage_meta = target / "dev" / ".cairn-upgrade" / "stage-metadata.json"
    stage_before = stage_meta.read_bytes()
    # The apply's first write is the profile self-heal, which materializes the
    # committed config from a lockfile profile when the config is absent. Set
    # that up so a refusal that came after it would show.
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock = s.read_lockfile(target)
    lock["profile"] = {"axes": {
        "age": "greenfield", "size": "small", "complexity": "simple",
        "language": "single", "human_team": "solo", "agent_team": "single"}}
    lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
    profile_path = target / "dev" / ".cairn" / "profile.yml"
    profile_path.unlink(missing_ok=True)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_before = lock_path.read_bytes()
    capsys.readouterr()

    rc = s.main(base + ["--apply"])

    err = capsys.readouterr().err
    assert rc == 2, err
    assert ".gitignore seed refused (containment)" in err
    assert "symlinked destination" in err
    assert _REMEDY in err
    assert not (target / SKILL_START).exists(), "the staged skills were applied"
    assert not (target / LIFECYCLE).exists(), "the staged skills were applied"
    assert lock_path.read_bytes() == lock_before, "the lockfile advanced"
    assert not profile_path.exists(), "the profile self-heal wrote before the refusal"
    assert stage_meta.read_bytes() == stage_before, "the stage was consumed"
    assert outside.read_bytes() == _OUTSIDE_BYTES


def test_plan_over_a_linked_gitignore_stays_read_only_and_unaffected(
    tmp_path: Path,
):
    """``--plan`` writes nothing, so a linked ``.gitignore`` is not its
    business."""
    target = tmp_path.resolve()
    _install(target)
    _make_pre_skills(target)
    outside = tmp_path / "elsewhere" / "startup-file"
    _link_gitignore_outside(target, outside)
    lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
    lock_before = lock_path.read_bytes()

    rc = s.main(["upgrade", "--target", str(target),
                 "--cairn-root", str(CAIRN_ROOT), "--plan"])

    assert rc == 0
    assert not (target / "dev" / ".cairn-upgrade").exists()
    assert lock_path.read_bytes() == lock_before
    assert outside.read_bytes() == _OUTSIDE_BYTES


def test_verbatim_stale_hash_heals_on_apply(tmp_path: Path):
    """#48 end-to-end: a verbatim file on-disk == upstream but with a stale
    lockfile hash heals to the on-disk hash on apply (no content swap)."""
    target = tmp_path.resolve()
    _install(target)
    stale = "sha256:" + "0" * 64
    lock = s.read_lockfile(target)
    for r in lock["files"]:
        if r["dst"] == LIFECYCLE:
            r["hash"] = stale
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0

    healed = s.read_lockfile(target)
    rec = next(r for r in healed["files"] if r["dst"] == LIFECYCLE)
    on_disk = "sha256:" + s._sha256_hex((target / LIFECYCLE).read_bytes())
    assert rec["hash"] == on_disk
    assert rec["hash"] != stale
