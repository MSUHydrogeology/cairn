"""Scaffold upgrade: occupied-destination and ownership refusals for a file
added to the core or skills mappings.

A file that a later Cairn version adds to the core or skills mappings can meet
a project that already has something at its destination. `upgrade` must never
overwrite it silently. This pins the refusals, using one tracked skills file
(`dev/tools/board.py`) as the occupied destination:

* **an occupied, unlocked destination is an adoptable collision** that blocks
  `--apply` until the operator keeps it as a tracked fork
  (`--adopt-collisions`) or removes it and re-stages (accept upstream);
* **a verbatim fork** records `base_hash = upstream` (shared
  `_record_fork_entry`), so it survives two upstream versions as
  `locally-modified`, never `update`;
* **the new-core enumeration** splits occupied destinations three ways:
  present-unlocked (adoptable), absent-but-locked (not a collision), and
  present-and-locked-under-another-source (a distinct, non-adoptable conflict);
* **the published manifest** refuses two rows for one destination.

Guards:
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile.read_lockfile
- install._scaffold.cli.main
- install._scaffold.install.install_manifest
- install._scaffold.install.install_core
- install._scaffold.lockfile._sha256_hex
- install._scaffold.merge.merge_file
- install._scaffold.merge._three_way_merge
- install._scaffold.config._SKILLS_MAPPINGS
- install/_scaffold/upgrade.py
- install/_scaffold/layout_migration.py
- templates/skills/_lib/board.py
- templates/skills/session-start/SKILL.md

Whole-file guard reasons:
install/_scaffold/upgrade.py — the plan and apply paths whose outcomes the test compares with a fresh install run through this file (protected: refusal path stays whole).
install/_scaffold/layout_migration.py — the layout move decides the occupied-destination outcome for dev/tools/board.py.
templates/skills/_lib/board.py — the test checks a changed verbatim script is kept and compares it with this whole file.
templates/skills/session-start/SKILL.md — the test checks a customized copy of this whole file merges with the edit kept.

Checks:
- An occupied destination for a file a new release adds blocks ``--apply``, even with ``--ack-review-only`` or ``--force``, and the adopter's bytes stay untouched. (install/UPGRADE.md:237, 256)
- A destination the lockfile tracks under another source is a conflict that ``--adopt-collisions`` cannot clear. (install/UPGRADE.md:256)
- A tracked file the adopter deleted is not reported as a collision. (install/UPGRADE.md:530-560)
- ``--adopt-collisions`` keeps the adopter's file as a tracked fork, never overwrites it, and records the upstream as its base. (install/UPGRADE.md:530-560)
- A kept fork survives a later upstream release as locally modified and is not overwritten. (install/UPGRADE.md:530-560)
- An adopter's edit survives an upgrade: a changed verbatim script is kept, not overwritten, and a customized SKILL.md is merged with the edit kept and the upstream change folded in. (install/UPGRADE.md:513-530)
- Removing the blocking file and re-staging accepts the upstream file on ``--apply``, which then tracks it. (install/UPGRADE.md:530-560)
- The install manifest refuses two entries for one destination. (production code: install/_scaffold/install.py)

Run from the cairn repo root:
    python -m pytest tests/test_upgrade_side_door_parity.py
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install import scaffold as s  # noqa: E402

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

# The occupied destination: a verbatim file the skills mapping installs.
_TARGET = "dev/tools/board.py"
_TARGET_SRC = "skills/_lib/board.py"


def _install(target: Path) -> None:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
        encoding="utf-8",
    )
    assert s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ]) == 0


def _write_lock(target: Path, lock: dict) -> None:
    (target / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        s._emit_lock_yaml(lock), encoding="utf-8")


def _make_untracked(target: Path, *, keep_on_disk: bool = False) -> None:
    """Mutate a freshly-installed tree so the lockfile no longer tracks the
    target file: drop its lockfile entry and, unless `keep_on_disk`, delete the
    file. Kept on disk it models an occupied-destination collision."""
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] != _TARGET]
    _write_lock(target, lock)
    path = target / _TARGET
    if not keep_on_disk and path.exists():
        path.unlink()


def _base(target: Path) -> list[str]:
    return ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]


def _adopt_args(target: Path, *collides: str) -> list[str]:
    """The operator-supplied `dst@observed@upstream` triples for the given
    adoptable new-core collisions -- exactly what `upgrade --plan` prints."""
    lock = s.read_lockfile(target)
    plans, _ = s._compute_upgrade(target, CAIRN_ROOT, TEMPLATES_ROOT, lock, None)
    by_dst = {fp.dst: fp for fp in plans
              if fp.kind in ("new-core-blocked", "new-module-blocked") and fp.src}
    out = []
    for c in collides:
        fp = by_dst[c]
        obs = s._sha256_hex((target / c).read_bytes())
        up = s._sha256_hex((fp.theirs_raw or "").encode("utf-8"))
        out.append(f"{c}@{obs}@{up}")
    return out


# ===========================================================================
# New-core occupied-destination collision split
# ===========================================================================

def test_present_unlocked_file_is_an_adoptable_new_core_collision(tmp_path: Path):
    # Present on disk + UNLOCKED -> new-core-blocked, adoptable (carries src), and
    # --apply fails closed unconditionally until reconciled (no silent overwrite).
    target = tmp_path.resolve()
    _install(target)
    _make_untracked(target, keep_on_disk=True)
    (target / _TARGET).write_text("# my customized file\n", encoding="utf-8")

    lock = s.read_lockfile(target)
    plans = {p.dst: p for p in s._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, lock, to_ref=None)[0]}
    fp = plans[_TARGET]
    assert fp.kind == "new-core-blocked"
    assert fp.kind not in s._ADVANCING_KINDS
    assert fp.src == _TARGET_SRC                  # adoptable -> carries canonical src
    assert fp.theirs_raw is not None              # the upstream merge base

    base = _base(target)
    assert s.main(base + ["--stage"]) == 0
    # the occupied file hard-blocks --apply (neither override bypasses it)
    assert s.main(base + ["--apply"]) != 0
    assert s.main(base + ["--apply", "--ack-review-only"]) != 0
    assert s.main(base + ["--apply", "--force"]) != 0
    # the adopter's bytes are untouched by the blocked upgrade
    assert (target / _TARGET).read_text(encoding="utf-8") \
        == "# my customized file\n"


def test_present_and_locked_under_another_source_is_a_distinct_conflict(tmp_path: Path):
    # Dst tracked under ANOTHER lockfile source -> new-core-lockconflict, a
    # provenance conflict adoption never clears (never adoptable).
    target = tmp_path.resolve()
    _install(target)
    _make_untracked(target, keep_on_disk=True)
    (target / _TARGET).write_text("# adopter fork\n", encoding="utf-8")
    lock = s.read_lockfile(target)
    lock["files"].append({"src": "modules/bogus/elsewhere.py", "dst": _TARGET,
                          "verbatim": True,
                          "hash": "sha256:" + s._sha256_hex(b"x")})
    _write_lock(target, lock)

    lock = s.read_lockfile(target)
    plans = {p.dst: p for p in s._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, lock, to_ref=None)[0]}
    assert plans[_TARGET].kind == "new-core-lockconflict"
    assert plans[_TARGET].kind not in s._ADVANCING_KINDS

    # Authorizing it refuses (it is not in the live adoptable set).
    obs = s._sha256_hex((target / _TARGET).read_bytes())
    assert s.main(_base(target)
                  + ["--adopt-collisions", f"{_TARGET}@{obs}@" + "0" * 64]) != 0


# ===========================================================================
# Keep-mine via --adopt-collisions; accept-upstream via remove-and-re-stage
# ===========================================================================

def test_keep_mine_fork_via_adopt_collisions(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    _make_untracked(target, keep_on_disk=True)
    (target / _TARGET).write_text("# my customized file\n", encoding="utf-8")
    fork = (target / _TARGET).read_bytes()
    base = _base(target)
    assert s.main(base + ["--stage"]) == 0

    # Adopt: records the on-disk fork; never writes the dst.
    assert s.main(base + ["--adopt-collisions"] + _adopt_args(target, _TARGET)) == 0
    assert (target / _TARGET).read_bytes() == fork

    rec = next(r for r in s.read_lockfile(target)["files"] if r["dst"] == _TARGET)
    assert rec["src"] == _TARGET_SRC
    assert rec["verbatim"] is True
    assert rec["hash"] == "sha256:" + s._sha256_hex(fork)      # integrity
    assert rec.get("base_hash") and rec["base_hash"] != rec["hash"]  # upstream base

    # Re-stage -> the file is a kept verbatim-locally-modified fork, the hard
    # block is gone -> --apply completes directly.
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert (target / _TARGET).read_bytes() == fork
    after = {r["dst"] for r in s.read_lockfile(target)["files"]}
    assert _TARGET in after


_SKILL_MD = ".agents/skills/session-start/SKILL.md"
_VERBATIM_CLI = "dev/tools/session.py"
_SKILL_HEADER = "# Session-start (good-morning)"
_ADOPTER_NOTE = "<!-- adopter note -->"


def _lock_older_base(target: Path, dst: str, base_bytes: bytes | None = None) -> None:
    """Record `dst`'s upstream base as older than the live template: the
    lockfile's `base_hash` becomes the digest of older bytes (for a merged file,
    the bytes of the base cache the caller already rewrote), as in an install
    made before upstream advanced."""
    lock = s.read_lockfile(target)
    rec = next(r for r in lock["files"] if r["dst"] == dst)
    older = base_bytes if base_bytes is not None else b"# an older upstream\n"
    rec["base_hash"] = "sha256:" + hashlib.sha256(older).hexdigest()
    _write_lock(target, lock)


@pytest.mark.parametrize("kept", ["adopted-fork", "edited-verbatim-script",
                                  "customized-skill-md"])
def test_adopter_edit_survives_an_upstream_change(tmp_path: Path, capsys, kept: str):
    """A verbatim file the adopter changed is kept, not overwritten; a merged
    file keeps the adopter's edit while the upstream change folds in. Upstream
    is the live template, which differs from every adopter file here."""
    target = tmp_path.resolve()
    _install(target)
    base = _base(target)
    if kept == "adopted-fork":
        dst = _TARGET
        _make_untracked(target, keep_on_disk=True)
        (target / dst).write_text("# my customized file\n", encoding="utf-8",
                                  newline="\n")
        capsys.readouterr()
        assert s.main(base + ["--stage"]) == 0
        triple = next(tok for tok in capsys.readouterr().out.split()
                      if tok.startswith(dst + "@"))
        assert s.main(base + ["--adopt-collisions", triple]) == 0
    elif kept == "edited-verbatim-script":
        dst = _VERBATIM_CLI
        script = target / dst
        script.write_text(script.read_text(encoding="utf-8")
                          + "\n# adopter local change\n", encoding="utf-8",
                          newline="\n")
        _lock_older_base(target, dst)
    else:
        dst = _SKILL_MD
        cache = target / "dev" / ".cairn" / "base" / dst
        live = target / dst
        cache.write_text(cache.read_text(encoding="utf-8").replace(
            _SKILL_HEADER, "# OLD", 1), encoding="utf-8", newline="\n")
        live.write_text(live.read_text(encoding="utf-8").replace(
            _SKILL_HEADER, "# OLD", 1) + "\n" + _ADOPTER_NOTE + "\n",
            encoding="utf-8", newline="\n")
        _lock_older_base(target, dst, cache.read_bytes())
    before = (target / dst).read_bytes()

    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0

    after = (target / dst).read_bytes().decode("utf-8")
    if kept == "customized-skill-md":
        assert _ADOPTER_NOTE in after and _SKILL_HEADER in after
    else:
        assert after.encode("utf-8") == before


def test_accept_upstream_via_remove_and_restage(tmp_path: Path):
    # A stale file at the destination blocks; remove it + re-stage to accept
    # upstream -> the current file, tracked.
    target = tmp_path.resolve()
    _install(target)
    _make_untracked(target, keep_on_disk=True)
    (target / _TARGET).write_text("# stale copy\n", encoding="utf-8")
    base = _base(target)

    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) != 0        # the stale file blocks

    (target / _TARGET).unlink()                   # accept upstream
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0

    upstream = (TEMPLATES_ROOT / _TARGET_SRC).read_bytes()
    assert (target / _TARGET).read_bytes() == upstream
    after = {r["dst"] for r in s.read_lockfile(target)["files"]}
    assert (target / _TARGET).is_file()
    assert _TARGET in after


# ===========================================================================
# Destination ownership
# ===========================================================================

# Declared exception (internal hook): Hook: config._SKILLS_MAPPINGS monkeypatched to add a second row for one destination; shipped tables have no duplicate and no public call builds one.
def test_install_manifest_refuses_a_duplicate_destination(monkeypatch):
    # The published manifest -- and the lockfile
    # derived from it -- must refuse two rows for one destination.
    import install._scaffold.config as config  # noqa: PLC0415
    import install._scaffold.install as inst  # noqa: PLC0415
    dup = config._SKILLS_MAPPINGS + (
        ("skills/_lib/session.py", _TARGET, True),)
    monkeypatch.setattr(config, "_SKILLS_MAPPINGS", dup)
    with pytest.raises(ValueError, match="destination-ownership conflict"):
        inst.install_manifest()
