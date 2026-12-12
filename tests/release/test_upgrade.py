"""
Tests for Cairn installation, lockfile migration, module adoption and upgrade.

Guards:
- install/scaffold.py
- install/_scaffold/upgrade.py
- install/_scaffold/install.py
- install/_scaffold/lockfile.py
- install/_scaffold/config.py
- install/_scaffold/merge.py
- install/_scaffold/security.py
- install/_scaffold/slotmerge.py
- install/_scaffold/layout_migration.py
- install/_scaffold/layout_catalog.py
- install._scaffold.cli.main
- install/verify_integrity.py
- templates/skills/_lib/git_read.py
- templates/core/AGENTS.md
- templates/core/OPERATOR.md
- templates/core/VENDOR.md
- templates/core/dev/modules/README.md
- templates/core/dev/rules/README.md
- templates/modules/team-gated/code_map.py
- tests._release_tags.release_module_tables
- tests._upgrade_fixture._commit_all
- tests._upgrade_fixture._install_from_tag
- tests._upgrade_fixture._lock_payload
- tests._upgrade_fixture._pinned_checkout
- tests._upgrade_fixture._upgrade
- tests._upgrade_fixture._apply_layout_migration

Whole-file guard reasons:
install/scaffold.py -- every test runs the installer and the upgrade verbs through its `main`, or by path as a subprocess.
install/_scaffold/upgrade.py -- plan, stage, apply, init-lock, finalize and adopt-module are each asserted, with their refusals.
install/_scaffold/install.py -- every install and the files it writes, the lockfile rows and the refusals before writing are asserted.
install/_scaffold/lockfile.py -- the lockfile the tests read, compare and rewrite is made and read here, including the secret-name refusal.
install/_scaffold/config.py -- profile, preset, token and module gating decide what installs and what an upgrade changes.
install/_scaffold/merge.py -- slot parsing and the three-way merge are what keep local slot content or expose conflicts.
install/_scaffold/security.py -- the stage, write and read helpers behind the refusals (linked paths, hostile filesystem changes, no overwrite of protected data).
install/_scaffold/slotmerge.py -- token substitution and module merges run on every install and every staged file.
install/_scaffold/layout_migration.py -- the last test upgrades a pre-layout checkout through its plan and receipt.
install/_scaffold/layout_catalog.py -- the data that migration reads; a changed row changes the receipt and the moved files.
install/verify_integrity.py -- the tests assert `verify` returns 0 after install, finalize and apply, and that it flags a stale hash.
templates/skills/_lib/git_read.py -- the installer loads it by path for the version probe, the commit id and every dirty-tree read.
templates/core/AGENTS.md -- the slot, profile-gating and merge cases read its slots and headings.
templates/core/OPERATOR.md -- upgrades introduce its run-rules slot and keep local edits when surrounding prose changes.
templates/core/VENDOR.md -- read by the wrapper cases that record it as the source of `CLAUDE.md`.
templates/core/dev/modules/README.md -- the review-inventory cases read it and build malformed copies of it.
templates/core/dev/rules/README.md -- upgrades introduce its project rule index slot.
templates/modules/team-gated/code_map.py -- compared byte for byte with the installed copy.

Not guarded: `examples/scientific-minimal/` (the last test copies it as the adopter project; its assertions read the installed `AGENTS.md` and the lockfile, not the example's files; the selector also leaves a folder entry unresolved), `CITATION.cff` (copied into a scratch cairn root; the selector does not read root files outside its list, a probe edit selected nothing) and the other `templates/` sources an install copies. The tests assert their count, hashes and slots through the files above, not their text. `install/_scaffold/_guard.py` loads with the engine but no assertion reads it.

Checks:
- Installation selects the requested profile and writes a lockfile whose
  hashes match installed files; mergeable files retain raw template bases.
- Profile changes update gated files without losing required operational
  sections, and an unchanged profile upgrades cleanly.
- ``upgrade --plan`` is read-only and reports adopter-visible merge states;
  staging and merging preserve local slot content or expose conflicts and
  review-only work for human review.
- ``upgrade --apply`` advances only a valid, complete stage. Stale or corrupt
  stages, unresolved conflicts, malformed paths, conflicting dirty work and
  hostile filesystem changes refuse without overwriting protected data.
- ``upgrade --init-lock`` migrates lockless installs into a reviewable lock,
  preserving profile values and identifying content it cannot recover.
- ``upgrade --plan`` warns when an installed fidelity manifest cites a stale
  lock and prefers the canonical manifest home over its legacy location.
- ``upgrade --finalize`` records the installed content and resolved wrapper
  path while retaining the upstream base needed to detect later forks.
- ``upgrade --adopt-module`` records only known opt-in modules, preserves their
  on-disk content and refuses unknown modules or missing/unsafe required data.
- Install and module adoption refuse token names that look secret before
  writing or recording project state; the public lockfile writer allows an
  explicit ``allow_secret_tokens`` list of names.

Run from the cairn repo root:
    python -B dev/tools/test_graph.py run --files tests/release/test_upgrade.py
"""

from __future__ import annotations

import hashlib
import json
import io
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path, PureWindowsPath

import pytest

from install import scaffold as s  # noqa: E402
from install import verify_integrity  # noqa: E402

from tests._release_tags import release_module_tables
from tests._repo_root import repository_root
from tests._upgrade_fixture import (
    _INV_END,
    _INV_PATH,
    _INV_START,
    _apply_layout_migration,
    _commit_all,
    _install_from_tag,
    _lock_payload,
    _pinned_checkout,
    _upgrade,
)

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


def _install(target: Path, preset: str = "solo-greenfield") -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        f"project_name: Demo\ntest_command: pytest\npreset: {preset}\n"
    )
    return s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])


def _seed_profile(target: Path, **overrides: str) -> Path:
    """Write a complete six-axis dev/.cairn/profile.yml so `init-lock` can run
    (init-lock now requires a committed install-config)."""
    axes = {"age": "greenfield", "size": "small", "complexity": "simple",
            "language": "single", "human_team": "solo", "agent_team": "single"}
    axes.update(overrides)
    lines = ['project_name: "Demo"', 'test_command: "pytest"']
    lines += [f"{k}: {v}" for k, v in axes.items()]
    p = target / "dev" / ".cairn" / "profile.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p


#: The two flag details a verbatim file that stays ``verbatim-locally-modified``
#: carries (diagnostic text only; neither changes how the file is classified).
_VERBATIM_CRLF_DETAIL = (
    "differs only in line endings (core.autocrlf?); see UPGRADE.md")
#: Stable fragments of the fork detail, not the whole sentence (a copy edit must
#: not fail the tests): what it compares against, and the three commands it names.
_VERBATIM_FORK_DETAIL_FRAGMENTS = (
    "install baseline", "--finalize", "--stage", "--apply")


def _assert_fork_detail(detail: str) -> None:
    """The fork flag says what differs and what to do (66.1), and is not the
    line-ending text."""
    for fragment in _VERBATIM_FORK_DETAIL_FRAGMENTS:
        assert fragment in detail, (fragment, detail)
    assert "line endings" not in detail, detail


# ---------------------------------------------------------------------------
# Lockfile + base cache
# ---------------------------------------------------------------------------

class TestLockfile:
    def test_round_trip(self, tmp_path: Path) -> None:
        assert _install(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        assert lock is not None
        assert lock["cairn_version"] and lock["files"]
        # every recorded hash matches the on-disk file
        for rec in lock["files"]:
            on_disk = (tmp_path / rec["dst"]).read_bytes()
            assert rec["hash"] == "sha256:" + s._sha256_hex(on_disk), rec["dst"]





# ---------------------------------------------------------------------------
# Profile-sized assembly: the lockfile's
# expected-clean-install `would` is stripped with the SAME embedded profile the
# install stripped the on-disk file with, so a profile-stripped install writes a
# clean lockfile (would == on-disk) and verifies clean -- while base_cache keeps
# the RAW (with-directive) template for the 3-way merge to reconstruct + restrip.
# ---------------------------------------------------------------------------

class TestProfileSizedAssembly:
    # A genuinely profile-optional region: kept only for multi-human teams.
    # The sentinel is deliberately unique so it cannot collide with real
    # template prose (the real AGENTS.md already discusses human contributors).
    _SENTINEL = "PROFILE_SIZED_ASSEMBLY_GATED_SENTINEL"
    _REGION = (
        "\n<!-- cairn:if human_team in small-multi,large-multi -->\n"
        f"## {_SENTINEL}\n"
        "Team-coordination prose only multi-human adopters carry.\n"
        "<!-- cairn:endif -->\n"
    )

    def _cairn_with_directive(self, tmp_path: Path) -> Path:
        """Copy the real templates tree into a tmp cairn-root and append a
        cairn:if region to core/AGENTS.md (gating has not yet reached the real
        template, so we inject one to exercise the strip end-to-end)."""
        croot = tmp_path / "cairn"
        shutil.copytree(TEMPLATES_ROOT, croot / "templates")
        (croot / "install" / "_scaffold").mkdir(parents=True)
        for name in ("config.py", "install.py"):
            shutil.copy2(CAIRN_ROOT / "install" / "_scaffold" / name,
                         croot / "install" / "_scaffold" / name)
        cff = CAIRN_ROOT / "CITATION.cff"
        if cff.exists():
            shutil.copy2(cff, croot / "CITATION.cff")
        agents = croot / "templates" / "core" / "AGENTS.md"
        agents.write_bytes(
            (agents.read_text(encoding="utf-8") + self._REGION).encode("utf-8"))
        return croot

    @staticmethod
    def _install_from(target: Path, croot: Path, preset: str) -> int:
        target.mkdir(parents=True, exist_ok=True)
        cfg = target / "profile.yml"
        cfg.write_text(
            f"project_name: Demo\ntest_command: pytest\npreset: {preset}\n")
        return s.main([
            "--config", str(cfg), "--target", str(target),
            "--cairn-root", str(croot), "--allow-dev",
        ])

    def test_solo_strips_region_lockfile_and_verify_clean(
        self, tmp_path: Path
    ) -> None:
        croot = self._cairn_with_directive(tmp_path)
        target = tmp_path / "solo"
        assert self._install_from(target, croot, "solo-greenfield") == 0
        agents = (target / "AGENTS.md").read_text(encoding="utf-8")
        # the gated region is stripped from the solo install, markers and all
        assert self._SENTINEL not in agents
        assert "cairn:if" not in agents and "cairn:endif" not in agents
        # would == on-disk: the lockfile is written (not fail-closed-diverged)
        lock = s.read_lockfile(target)
        assert lock is not None
        rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
        on_disk = (target / "AGENTS.md").read_bytes()
        assert rec["hash"] == "sha256:" + s._sha256_hex(on_disk)
        # base_cache keeps the RAW (with-directive) template -- strip is a
        # reconstruction-time concern, not baked into the cache (it is restripped)
        cache = (target / rec["base_cache"]).read_text(encoding="utf-8")
        assert "cairn:if human_team" in cache
        # the tamper check attests the stripped install clean
        assert verify_integrity.verify(target) == 0

    def test_multi_keeps_region_lockfile_and_verify_clean(
        self, tmp_path: Path
    ) -> None:
        croot = self._cairn_with_directive(tmp_path)
        target = tmp_path / "multi"
        # collaborative-team resolves human_team=small-multi -> region kept
        assert self._install_from(target, croot, "collaborative-team") == 0
        agents = (target / "AGENTS.md").read_text(encoding="utf-8")
        assert self._SENTINEL in agents              # kept for the team
        assert "cairn:if" not in agents and "cairn:endif" not in agents
        lock = s.read_lockfile(target)
        assert lock is not None
        rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
        on_disk = (target / "AGENTS.md").read_bytes()
        assert rec["hash"] == "sha256:" + s._sha256_hex(on_disk)
        assert verify_integrity.verify(target) == 0

    def test_same_profile_upgrade_is_a_clean_noop(self, tmp_path: Path) -> None:
        """The previously-49-failing surface: a profile-stripped (solo) install
        upgrades against the same upstream + same profile with NOTHING to
        re-stage -- base, theirs and ours all agree on the stripped region, so
        the merge is a clean no-op (no spurious conflict / locally-modified)."""
        croot = self._cairn_with_directive(tmp_path)
        target = tmp_path / "solo"
        assert self._install_from(target, croot, "solo-greenfield") == 0
        assert s.main(["upgrade", "--target", str(target), "--stage",
                       "--cairn-root", str(croot)]) == 0
        staged = target / "dev" / ".cairn-upgrade" / "files"
        # AGENTS.md is not re-staged: the stripped ancestor matches the install
        assert not (staged / "AGENTS.md").exists()
        assert verify_integrity.verify(target) == 0

    def test_profile_change_solo_to_multi_reincludes_region(
        self, tmp_path: Path
    ) -> None:
        """An adopter who flips solo -> multi and upgrades gets the
        gated region cleanly RE-INCLUDED (a clean ADD relative to the
        old-profile base), with a local customization preserved, the lockfile
        profile re-embedded to the new profile, and verify clean -- no clobber."""
        croot = self._cairn_with_directive(tmp_path)
        target = tmp_path / "adopter"
        assert self._install_from(target, croot, "solo-greenfield") == 0
        agents_path = target / "AGENTS.md"
        assert self._SENTINEL not in agents_path.read_text(encoding="utf-8")
        # the adopter customizes a line NEAR THE TOP (far from the end-appended
        # gated region, so the two changes land in different merge hunks) ...
        lines = agents_path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines.insert(1, "<!-- LOCAL CUSTOMIZATION: keep me -->\n")
        agents_path.write_bytes("".join(lines).encode("utf-8"))
        # ... and flips their committed profile from solo to multi-human.
        prof = target / "dev" / ".cairn" / "profile.yml"
        prof.parent.mkdir(parents=True, exist_ok=True)
        prof.write_text(
            "project_name: Demo\ntest_command: pytest\n"
            "age: greenfield\nsize: small\ncomplexity: simple\n"
            "language: single\nhuman_team: small-multi\nagent_team: single\n",
            encoding="utf-8")
        assert s.main(["upgrade", "--target", str(target), "--stage",
                       "--cairn-root", str(croot)]) == 0
        assert s.main(["upgrade", "--target", str(target), "--apply",
                       "--cairn-root", str(croot)]) == 0
        merged = agents_path.read_text(encoding="utf-8")
        assert self._SENTINEL in merged                       # region re-included
        assert "LOCAL CUSTOMIZATION: keep me" in merged       # customization kept
        # the advanced lockfile re-embeds the NEW profile + verify attests clean
        lock2 = s.read_lockfile(target)
        assert lock2["profile"]["axes"]["human_team"] == "small-multi"
        rec = next(r for r in lock2["files"] if r["dst"] == "AGENTS.md")
        assert rec["hash"] == "sha256:" + s._sha256_hex(agents_path.read_bytes())
        assert verify_integrity.verify(target) == 0


# ---------------------------------------------------------------------------
# Template gating safety: core AGENTS.md carries every operative rule for
# every profile. Human-contributor guidance is selected as an optional file.
# ---------------------------------------------------------------------------

class TestTemplateGatingSafety:
    def _template(self) -> str:
        return (TEMPLATES_ROOT / "core" / "AGENTS.md").read_text(
            encoding="utf-8")





# ---------------------------------------------------------------------------
# Slot parser fail-closed
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Merge engine
# ---------------------------------------------------------------------------

class TestMerge:
    BASE = ("# {{project_name}}\nIntro.\n"
            "<!-- cairn:slot n -->\nPH\n<!-- cairn:end n -->\nFoot.\n")
    OURS = ("# Demo\nIntro.\n"
            "<!-- cairn:slot n -->\nMINE\n<!-- cairn:end n -->\nFoot.\n")
    TOK = {"project_name": "Demo"}








# ---------------------------------------------------------------------------
# Verbatim hash policy (Part 4)
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# upgrade subcommand: modes + safety contract
# ---------------------------------------------------------------------------

class TestUpgradeModes:
    def _diverge_base(self, target: Path) -> None:
        """Model an *old install + adopter customization*: the cached base
        AND the adopter's file both carry the old header (so it matches the
        old base), while the current upstream template carries the new
        header -> a real upstream change folds into ours, and ours' added
        line is preserved, with no conflict."""
        base = target / "dev" / ".cairn" / "base" / "AGENTS.md"
        base.write_text(
            base.read_text(encoding="utf-8").replace("# AGENTS.md", "# OLD", 1),
            encoding="utf-8", newline="\n")
        a = target / "AGENTS.md"
        a.write_text(
            a.read_text(encoding="utf-8").replace("# AGENTS.md", "# OLD", 1)
            + "\n<!-- keep me -->\n", encoding="utf-8", newline="\n")
        lock = s.read_lockfile(target)
        rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
        rec["base_hash"] = "sha256:" + s._sha256_hex(base.read_bytes())
        (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
            s._emit_lock_yaml(lock), encoding="utf-8")


    def test_stage_then_apply(self, tmp_path: Path) -> None:
        assert _install(tmp_path) == 0
        self._diverge_base(tmp_path)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        staged = tmp_path / "dev" / ".cairn-upgrade" / "files" / "AGENTS.md"
        assert staged.exists() and "keep me" in staged.read_text()
        assert "OLD" not in staged.read_text()  # upstream header folded
        assert s.main(["upgrade", "--target", str(tmp_path), "--apply",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        ag = tmp_path / "AGENTS.md"
        assert "keep me" in ag.read_text() and "# OLD" not in ag.read_text()
        assert not (tmp_path / "dev" / ".cairn-upgrade").exists()  # cleaned
        # apply ADVANCED the machine authority -- the lockfile hash
        # now matches the applied file, and the base cache is the new
        # upstream raw template (not the old "# OLD" base).
        lock = s.read_lockfile(tmp_path)
        rec = next(r for r in lock["files"] if r["dst"] == "AGENTS.md")
        assert rec["hash"] == "sha256:" + s._sha256_hex(ag.read_bytes())
        base = tmp_path / "dev" / ".cairn" / "base" / "AGENTS.md"
        assert "# OLD" not in base.read_text()  # base advanced
        assert rec["base_hash"] == "sha256:" + s._sha256_hex(base.read_bytes())
        # A second upgrade on the now-current tree is a no-op (clean loop).
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        sd = tmp_path / "dev" / ".cairn-upgrade" / "files"
        assert not (sd.exists() and any(sd.rglob("*")))  # nothing to re-stage









    # ---- B-C-1: clean matches and clean merges with existing differences
    # `--plan` previously lumped every clean merge into one `clean` row,
    # hiding whether the current file differed from the rendered template.
    # The split distinguishes a match from a clean merge with existing
    # differences, which can include content filled by the installer.



    def test_finalize_makes_customized_install_verifiable(
        self, tmp_path: Path
    ) -> None:
        """A *customized* install -- a filled slot /
        edited doc plus the ``VENDOR.md -> CLAUDE.md`` wrapper rename -- fails
        ``verify_integrity`` because the lockfile records the clean-install
        hashes (and the absent VENDOR.md).  ``upgrade --finalize`` advances each
        record's ``hash`` to the committed on-disk content and resolves the
        wrapper dst, so the verifier attests the tree the adopter actually
        ships.  The upgrade ancestor (``base_cache`` / ``base_hash``) is left
        intact."""
        from install.verify_integrity import verify

        assert _install(tmp_path) == 0
        ag = tmp_path / "AGENTS.md"
        ag.write_text(ag.read_text() + "\n<!-- adopter customization -->\n")
        (tmp_path / "VENDOR.md").rename(tmp_path / "CLAUDE.md")  # adopter rename
        # Before finalize: integrity fails (edited hash + missing VENDOR.md).
        assert verify(tmp_path) == 1
        assert s.main(["upgrade", "--finalize", "--target", str(tmp_path),
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        # After finalize: integrity attests the customized tree.
        assert verify(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        dsts = {r["dst"] for r in lock["files"]}
        assert "CLAUDE.md" in dsts and "VENDOR.md" not in dsts
        # The wrapper's hash advanced to the on-disk (renamed) file.
        wrapper = next(r for r in lock["files"] if r["src"] == "core/VENDOR.md")
        assert wrapper["hash"] == "sha256:" + s._sha256_hex(
            (tmp_path / "CLAUDE.md").read_bytes())
        # Idempotent: a second finalize changes nothing and still verifies.
        assert s.main(["upgrade", "--finalize", "--target", str(tmp_path),
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert verify(tmp_path) == 0


    def test_renamed_wrapper_apply_advances_to_resolved_dst(
        self, tmp_path: Path
    ) -> None:
        """A renamed-wrapper adopter
        (``VENDOR.md -> CLAUDE.md``) that stages and applies an upgrade must
        have its wrapper record advanced to the real on-disk dst (CLAUDE.md),
        not left dangling at VENDOR.md.  Without the apply-time heal,
        ``verify_integrity`` after ``--apply`` fails on the missing VENDOR.md."""
        from install.verify_integrity import verify

        assert _install(tmp_path) == 0
        (tmp_path / "VENDOR.md").rename(tmp_path / "CLAUDE.md")  # adopter rename
        self._diverge_base(tmp_path)  # give the upgrade something to stage
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert s.main(["upgrade", "--target", str(tmp_path), "--apply",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        lock = s.read_lockfile(tmp_path)
        dsts = {r["dst"] for r in lock["files"]}
        assert "CLAUDE.md" in dsts and "VENDOR.md" not in dsts, (
            "apply should resolve the wrapper record to its on-disk dst"
        )
        assert verify(tmp_path) == 0












# ---------------------------------------------------------------------------
# Verbatim file equal to the template at the lockfile's recorded commit
# ---------------------------------------------------------------------------

def _git_reads_recorded_release() -> bool:
    """True when ``git`` is on PATH and is 2.45 or newer (the safe Git reader
    refuses older versions, so the recorded-release read cannot run)."""
    import subprocess
    try:
        said = subprocess.run(["git", "--version"], capture_output=True,
                              text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    m = re.match(r"git version (\d+)\.(\d+)", said)
    return m is not None and (int(m.group(1)), int(m.group(2))) >= (2, 45)


@pytest.mark.skipif(not _git_reads_recorded_release(),
                    reason="needs git 2.45 or newer")
class TestVerbatimEqualToRecordedRelease:
    """A verbatim file whose bytes equal both the lockfile ``hash`` and the
    template at the lockfile's ``cairn_commit`` was never edited, so it is an
    update even when ``base_hash`` is stale. The commit comes from the project's
    lockfile, so only a plain hexadecimal id may reach Git."""

    def _git(self, scratch: Path, *args: str) -> str:
        import subprocess
        return subprocess.run(
            ["git", "-C", str(scratch), "-c", "user.name=t",
             "-c", "user.email=t@example.test", "-c", "commit.gpgsign=false",
             *args],
            check=True, capture_output=True, text=True).stdout.strip()

    def _world(self, tmp_path: Path) -> tuple[Path, Path, dict, dict, str]:
        """A project installed from CAIRN_ROOT and a scratch source repository
        whose one commit holds the same ``templates/``. One verbatim template
        then changes in the scratch working tree only, so the project copy
        equals the template at the scratch commit and differs from the new
        upstream. The record's ``base_hash`` is stale."""
        project = tmp_path / "proj"
        project.mkdir()
        assert _install(project) == 0
        scratch = tmp_path / "scratch"
        shutil.copytree(TEMPLATES_ROOT, scratch / "templates")
        self._git(scratch, "init", "-q")
        self._git(scratch, "add", "-A")
        self._git(scratch, "commit", "-q", "-m", "recorded release")
        commit = self._git(scratch, "rev-parse", "HEAD")
        lock = s.read_lockfile(project)
        vrec = next(r for r in lock["files"] if r.get("verbatim")
                    and (project / r["dst"]).is_file())
        changed = scratch / "templates" / vrec["src"]
        changed.write_bytes(changed.read_bytes() + b"\n# upstream change\n")
        assert vrec["hash"] == "sha256:" + s._sha256_hex(
            (project / vrec["dst"]).read_bytes())
        vrec["base_hash"] = "sha256:" + "0" * 64   # well formed, not this file's
        lock["cairn_commit"] = commit
        return project, scratch, lock, vrec, commit

    def _plan(self, project: Path, scratch: Path, lock: dict, dst: str):
        plans, _ = s._compute_upgrade(
            project, scratch, scratch / "templates", lock, to_ref=None)
        return next(p for p in plans if p.dst == dst)








# ---------------------------------------------------------------------------
# --init-lock migration
# ---------------------------------------------------------------------------

class TestInitLock:




    def test_review_pairs_leave_no_placeholder_the_install_filled(
        self, tmp_path: Path,
    ) -> None:
        """A review-only pair is for spotting what changed, so ``.theirs``
        carries the tokens an install of this profile fills.  On a migrated
        tree nobody has edited, every ``{{token}}`` left in a ``.theirs`` must
        therefore also be in its ``.ours`` -- a template-only placeholder such
        as ``{{author}}`` stays on both sides; one the install filled would
        read as a change the adopter never made."""
        assert _install(tmp_path) == 0
        (tmp_path / "dev" / ".cairn" / "cairn-lock.yml").unlink()
        import shutil
        shutil.rmtree(tmp_path / "dev" / ".cairn")
        _seed_profile(tmp_path)
        assert s.main(["upgrade", "--target", str(tmp_path), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        review = tmp_path / "dev" / ".cairn-upgrade" / "review-only"
        pairs = [(th, th.with_name(th.name[:-len(".theirs")] + ".ours"))
                 for th in sorted(review.rglob("*.theirs"))]
        pairs = [(th, ours) for th, ours in pairs if ours.exists()]
        assert pairs, "the migrated tree staged no review pairs"
        placeholder = re.compile(r"\{\{[a-z_]+\}\}")
        unfilled = {
            str(th.relative_to(review)): sorted(extra)
            for th, ours in pairs
            if (extra := set(placeholder.findall(th.read_text(encoding="utf-8")))
                - set(placeholder.findall(ours.read_text(encoding="utf-8"))))
        }
        assert unfilled == {}, unfilled
        # Outside slot bodies and the independently rendered inventory block,
        # the two sides are byte-equal: tokens, sizing and markers all match.
        slot_body = re.compile(
            r"(<!-- cairn:slot (\S+) -->).*?(<!-- cairn:end \2 -->)", re.S)
        inventory_body = re.compile(
            r"(<!-- cairn:generated-modules:start -->).*?"
            r"(<!-- cairn:generated-modules:end -->)", re.S)
        def outside_slots(path: Path) -> str:
            text = slot_body.sub(r"\1\3", path.read_text(encoding="utf-8"))
            return inventory_body.sub(r"\1\2", text)
        differing = [str(th.relative_to(review)) for th, ours in pairs
                     if outside_slots(th) != outside_slots(ours)]
        assert differing == [], differing
        inventory_theirs = (review / "dev/modules/README.md.theirs").read_text()
        installed_modules = s.read_lockfile(tmp_path)["modules"]
        assert [line for line in inventory_theirs.splitlines()
                if line.startswith("<!-- cairn:module id=")] == [
                    f"<!-- cairn:module id={name} -->"
                    for name in installed_modules]

    def _migrate(self, target: Path, *profile_lines: str) -> Path:
        """Install, drop the lockfile, and migrate with the given extra
        profile lines; return where ``--stage`` writes the review pairs."""
        assert _install(target) == 0
        import shutil
        shutil.rmtree(target / "dev" / ".cairn")
        prof = _seed_profile(target)
        if profile_lines:
            prof.write_text(prof.read_text() + "\n".join(profile_lines) + "\n")
        assert s.main(["upgrade", "--target", str(target), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        return target / "dev" / ".cairn-upgrade" / "review-only"

    def _inventory_review_case(self, target: Path, modules: list[str]) -> tuple[Path, bytes, dict[str, bytes]]:
        review = self._migrate(target)
        lock_path = target / "dev" / ".cairn" / "cairn-lock.yml"
        lock = s.read_lockfile(target)
        lock["modules"] = modules
        lock_path.write_text(s._emit_lock_yaml(lock), encoding="utf-8")
        inventory = target / "dev" / "modules" / "README.md"
        inventory.write_text(inventory.read_text() + "\nlocal inventory note\n",
                             encoding="utf-8")
        rec = next(r for r in lock["files"]
                   if r["dst"] == "dev/modules/README.md")
        ancestor_bytes = {str(path.relative_to(target)): path.read_bytes()
                          for path in (target / "dev/.cairn/base").rglob("*")
                          if path.is_file()}
        return review, inventory.read_bytes(), ancestor_bytes
















    def test_untracked_wrapper_warning_gives_a_recovery_that_works(
        self, tmp_path: Path, capsys
    ) -> None:
        """Following the warning's own advice must end with the wrapper
        tracked.  The lockfile is written in the same run that warns, and
        --init-lock refuses once one exists, so renaming alone cannot work;
        a re-install over the tree writes no lockfile at all."""
        assert _install(tmp_path) == 0
        (tmp_path / "VENDOR.md").unlink()
        (tmp_path / "dev" / ".cairn" / "cairn-lock.yml").unlink()
        import shutil
        shutil.rmtree(tmp_path / "dev" / ".cairn")
        _seed_profile(tmp_path)
        capsys.readouterr()
        assert s.main(["upgrade", "--target", str(tmp_path), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        err = capsys.readouterr().err
        assert not re.search(r"re-?install", err, re.IGNORECASE)
        assert "delete dev/.cairn/cairn-lock.yml" in err
        # Do what it says: put the wrapper at a known name, drop the lockfile
        # that run wrote, and migrate again.
        wrapper = sorted(s._KNOWN_VENDOR_WRAPPERS)[0]
        (tmp_path / wrapper).write_text(
            (CAIRN_ROOT / "templates" / "core" / "VENDOR.md").read_text())
        (tmp_path / "dev" / ".cairn" / "cairn-lock.yml").unlink()
        assert s.main(["upgrade", "--target", str(tmp_path), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        dsts = {r["dst"] for r in s.read_lockfile(tmp_path)["files"]}
        assert wrapper in dsts


class TestInitLockFullProfile:
    """init-lock-full-profile: init-lock embeds the **full six-axis**
    profile (fail-with-template when no config; validate axes against `_AXES`) and
    recovers `cairn_commit` from the `dev/.cairn/` manifest home (legacy
    `dev/strategy/` fallback)."""

    def _prelock(self, tmp_path: Path) -> None:
        assert _install(tmp_path) == 0
        import shutil
        shutil.rmtree(tmp_path / "dev" / ".cairn")  # simulate a pre-lockfile tree









# ---------------------------------------------------------------------------
# #44 (cairn-upgrade-flow-hardening): review-only files owe a by-hand merge.
# The flow must surface them per-file, stage a theirs/ours review pair OUTSIDE
# files/, and fail-close --apply until they are reconciled.
# ---------------------------------------------------------------------------

class TestReviewOnlyMerge:
    def _init_locked(self, target: Path) -> None:
        """Install, then synthesize a migrated lockfile -- so every
        token-substituted file is unrecoverable-base -> review-only."""
        assert _install(target) == 0
        (target / "dev" / ".cairn" / "cairn-lock.yml").unlink()
        import shutil
        shutil.rmtree(target / "dev" / ".cairn")
        _seed_profile(target)
        assert s.main(["upgrade", "--target", str(target), "--init-lock",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0

    def _review_only_dst(self, target: Path) -> str:
        """A nested, non-verbatim (token-substituted) tracked file -> review-only
        after --init-lock.  Nested ('/') to exercise the parent-mkdir path."""
        lock = s.read_lockfile(target)
        nested = [r["dst"] for r in lock["files"]
                  if not r["verbatim"] and "/" in r["dst"]]
        assert nested, "expected a nested token-substituted file in the lockfile"
        return nested[0]








class TestAdoptModule:
    """`upgrade --adopt-module <name>` (#49): record an already-on-disk opt-in
    module into the lockfile so it 3-way-merges on later upgrades."""

    NAME = "architecture-review"  # team-gated, opt-in; not in solo-greenfield

    def test_adopt_installs_missing_and_records(self, tmp_path: Path) -> None:
        target = tmp_path.resolve()
        _install(target)
        assert self.NAME not in s.read_lockfile(target)["modules"]

        rc = s.main(["upgrade", "--target", str(target),
                     "--cairn-root", str(CAIRN_ROOT), "--adopt-module", self.NAME])
        assert rc == 0
        lock = s.read_lockfile(target)
        assert self.NAME in lock["modules"]
        dsts = {sp.dst for sp in s._MODULE_MAPPINGS[self.NAME]}
        recorded = {r["dst"]: r for r in lock["files"]}
        assert dsts <= set(recorded)
        for d in dsts:
            assert (target / d).is_file()           # installed from template
            rec = recorded[d]
            if not rec["verbatim"]:                 # mergeable -> base cache
                assert rec.get("base_cache")
                assert (target / rec["base_cache"]).is_file()
                assert rec.get("base_hash")




    # -- D1: required-token resolution (profile seed + lockfile authority,
    # the strict placeholder predicate, the secret-token guard) --------------

    #: `python-security` (not `architecture-review`): the one module with a
    #: declared required token (`_MODULE_REQUIRED_TOKENS`), so it is the
    #: right fixture for D1's token-resolution + refusal edge cases.
    TOKEN_NAME = "python-security"








    # -- D2: advisory on both quiet branches ----------------------------------





# ---------------------------------------------------------------------------
# Living-state integrity checks
# ---------------------------------------------------------------------------

class TestLivingStatePartition:
    """`verify_integrity` excludes adopter-authored *living-state* files (a
    living roadmap, the per-goodnight handoff, the fold-back ledger, the signed
    agreement) from the tamper check -- they are tracked for upgrade but their
    constant churn must not red the supply-chain check on the shipped
    apparatus. Captured by the modflow_tools reference adopter (finalize-cadence
    fold-up)."""





    @pytest.mark.parametrize("mode", ["apply", "finalize", "init-lock"])
    def test_old_changelog_record_migrates_without_repinning(
        self, tmp_path: Path, mode: str
    ) -> None:
        from install.verify_integrity import verify

        assert _install(tmp_path) == 0
        lock = s.read_lockfile(tmp_path)
        rec = next(r for r in lock["files"] if r["dst"] == "CHANGELOG.md")
        rec.pop("living_state", None)
        old_hash = rec["hash"]
        (tmp_path / s._LOCKFILE_REL).write_text(s._emit_lock_yaml(lock), encoding="utf-8")
        args = ["upgrade", "--target", str(tmp_path),
                "--cairn-root", str(CAIRN_ROOT)]
        if mode == "apply":
            assert s.main(args + ["--stage"]) == 0
            meta = json.loads((tmp_path / s._STAGING_REL / "stage-metadata.json").read_text())
            assert "CHANGELOG.md" not in meta["staged_files"]
            assert s.main(args + ["--apply"]) == 0
        elif mode == "finalize":
            assert s.main(args + ["--finalize", "CHANGELOG.md"]) == 0
        else:
            (tmp_path / s._LOCKFILE_REL).unlink()
            _seed_profile(tmp_path)
            assert s.main(args + ["--init-lock"]) == 0
        current = s.read_lockfile(tmp_path)
        migrated = next(r for r in current["files"] if r["dst"] == "CHANGELOG.md")
        assert migrated.get("living_state") is True
        assert migrated["hash"] == old_hash
        history = tmp_path / "CHANGELOG.md"
        history.write_bytes(history.read_bytes() + "\nRelease notes: \u8bb0\u5f55.\n".encode("utf-8"))
        assert verify(tmp_path) == 0
        script = next(r for r in current["files"] if r.get("verbatim") and r["dst"].endswith(".py"))
        path = tmp_path / script["dst"]
        path.write_bytes(path.read_bytes() + b"\n# modified script\n")
        assert verify(tmp_path) == 1


# ---------------------------------------------------------------------------
# Layer 3 (#56): the upgrade dirty-tree guard
# ---------------------------------------------------------------------------
#
# `upgrade --apply` must not silently overwrite a tracked file the adopter has
# uncommitted edits in (a concurrent session's in-flight work).  --apply
# refuses on a dirty *tracked* intersection (--force overrides); --stage only
# advises and completes; benign untracked/gitignored dirt never trips it.

import shutil  # noqa: E402
from tests._windows_programs import make_symlink


@pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
class TestDirtyTreeGuard:
    def _git(self, target: Path, *argv: str) -> None:
        import subprocess
        subprocess.run(["git", "-C", str(target), *argv],
                       check=True, capture_output=True, text=True)

    def _init_committed(self, target: Path) -> None:
        """Install, then commit the whole pristine install -> a clean tree."""
        assert _install(target) == 0
        self._git(target, "init", "-q")
        self._git(target, "config", "user.email", "t@example.com")
        self._git(target, "config", "user.name", "Test")
        self._git(target, "add", "-A")
        self._git(target, "commit", "-q", "-m", "install")

    def _stage_agents_change(self, target: Path) -> None:
        """Diverge AGENTS.md (now uncommitted-dirty vs HEAD) and stage the
        upgrade -- staged_files includes AGENTS.md, the write-set/dirt overlap."""
        TestUpgradeModes()._diverge_base(target)
        assert s.main(["upgrade", "--target", str(target), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0








class TestManifestHomeAndSelfHeal:
    """The citation check finds the manifest in `dev/.cairn/` first
    (legacy `dev/strategy/` fallback); a missing `profile.yml` self-heals
    from the lockfile (merging tokens + profile), composing with the #56
    dirty-tree guard."""







def _git_commit_install(tmp_path: Path) -> None:
    """Make `tmp_path` a committed git work tree so the #56 dirty-tree guard
    (which keys on `git status --porcelain`) is live."""
    import subprocess
    for c in (["init", "-q"], ["config", "user.email", "t@t"],
              ["config", "user.name", "t"], ["add", "-A"],
              ["commit", "-q", "-m", "install"]):
        subprocess.run(["git", "-C", str(tmp_path), *c],
                       check=True, capture_output=True, text=True)


@pytest.mark.skipif(shutil.which("git") is None, reason="git not available")
class TestFinalizeDirtyTreeGuard:
    """#56 dirty-tree guard, finalize arm: an *unscoped* whole-tree
    ``--finalize`` on a dirty tree advances the lockfile hash of every drifted
    tracked file -- including a concurrent session's uncommitted WIP -- so it
    refuses unless scoped (``--finalize <path>...``) or forced (``--force``).
    Witnessed by the modflow_tools reference adopter (a single-file re-finalize
    swept a concurrent session's facade-migration WIP)."""








class TestTrackedDirectoryCollisions:








    def test_restage_after_directory_collision_restores_regular_file(
        self, tmp_path: Path,
    ) -> None:
        assert _install(tmp_path) == 0
        dst = tmp_path / ".agents/skills/_data/vendor_targets.yml"
        original_file = dst.read_bytes()
        dst.unlink()
        dst.mkdir()
        (dst / "data").write_text("preserve")
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        saved_dir = tmp_path / "saved-directory"
        dst.rename(saved_dir)
        dst.write_bytes(original_file)
        assert s.main(["upgrade", "--target", str(tmp_path), "--stage",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert s.main(["upgrade", "--target", str(tmp_path), "--apply",
                       "--ack-review-only", "--force",
                       "--cairn-root", str(CAIRN_ROOT)]) == 0
        assert dst.is_file()
        assert dst.read_bytes() == original_file
        assert (saved_dir / "data").read_text() == "preserve"




def test_worked_example_preserves_managed_slot_through_upgrade(tmp_path: Path) -> None:
    """The documented v0.7 exercise reviews and preserves a managed slot."""
    old = tmp_path / "old"
    current = tmp_path / "current"
    project = tmp_path / "project"
    prior = "2f9fda2ba410077e2523547b8ef3c055257ea61d"

    def run(*args: str) -> str:
        result = subprocess.run(args, text=True, capture_output=True, timeout=120)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    for checkout in (old, current):
        run("git", "clone", "--no-hardlinks", "--quiet", str(CAIRN_ROOT), str(checkout))
    run("git", "-C", str(old), "checkout", "--quiet", prior)
    shutil.copytree(CAIRN_ROOT / "examples/scientific-minimal", project)
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Water budget\ntest_command: pytest\npreset: solo-greenfield\n")
    run(sys.executable, str(old / "bootstrap/scaffold.py"), "--config", str(profile),
        "--target", str(project), "--cairn-root", str(old), "--allow-dev", "--non-interactive")
    lock = s.read_lockfile(project)
    assert lock is not None and prior.startswith(lock["cairn_commit"])
    assert any(item["dst"] == "AGENTS.md" and item.get("base_cache") for item in lock["files"])
    agents = project / "AGENTS.md"
    text = agents.read_text()
    start = text.index("<!-- cairn:slot project-conventions -->")
    end = text.index("<!-- cairn:end project-conventions -->", start)
    customization = "Use millimetres per month for water-budget inputs."
    agents.write_text(text[:start] + "<!-- cairn:slot project-conventions -->\n"
                      + customization + "\n" + text[end:], newline="\n")
    command = (sys.executable, str(current / "install/scaffold.py"), "upgrade",
               "--target", str(project))
    run(*command, "--plan")
    output = run(*command, "--stage")
    receipt = re.search(r"--migration-receipt ([0-9a-f]{64})", output)
    assert receipt, output
    run(*command, "--apply", "--migration-receipt", receipt.group(1))
    run(*command, "--stage")
    staged = project / "dev/.cairn-upgrade/files/AGENTS.md"
    assert customization in staged.read_text()
    run(*command, "--apply")
    assert customization in agents.read_text()


def _install_07_from_tag(tmp_path: Path, selection: str = "preset: collaborative-team\n") -> Path:
    return _install_from_tag(tmp_path, tag="v0.7.0", selection=selection)


def _fill_slot(path: Path, name: str, body: str) -> None:
    text = path.read_text(encoding="utf-8")
    start = text.index(f"<!-- cairn:slot {name} -->\n")
    start = text.index("\n", start) + 1
    end = text.index(f"<!-- cairn:end {name} -->", start)
    path.write_text(text[:start] + body + "\n" + text[end:], encoding="utf-8", newline="\n")


@pytest.mark.parametrize("preset,recorded", [
    ("solo-greenfield", True), ("scientific-starter", False),
])
def test_rules_move_from_a_v011_project(tmp_path: Path, preset: str, recorded: bool) -> None:
    run_rule = "Check the water budget against the recorded reference."
    index_entry = "- [Inputs](inputs.md) when processing gauges."
    rules_text = f"# Local project rules\n\n{run_rule}\n\n{index_entry}\n".encode()
    project = _install_from_tag(
        tmp_path, tag="v0.11.0", selection=f"preset: {preset}\n",
        existing_rules=None if recorded else rules_text,
    )
    rules = project / "RULES.md"
    assert any(r["dst"] == rules.name for r in s.read_lockfile(project)["files"]) == recorded
    if recorded:
        rules.write_bytes(rules_text)
        _commit_all(project)
    note_start = "Cairn no longer reads RULES.md."
    for flag in ("--plan", "--stage", "--apply"):
        result = _upgrade(project, flag)
        assert result.returncode == 0, result.stdout + result.stderr
        assert rules.read_bytes() == rules_text
        note, = [line for line in result.stdout.splitlines() if line.startswith(note_start)]
        assert all(destination in note for destination in (
            "Project run rules", "OPERATOR.md", "project-conventions", "AGENTS.md",
            "dev/rules/README.md", "Before committing", "--remove-retired",
        ))
        if flag != "--apply":
            for path, slot in (("OPERATOR.md", "project-run-rules"),
                               ("dev/rules/README.md", "project-rule-index")):
                assert any("[new slot]" in line and path in line and slot in line
                           for line in result.stdout.splitlines()), result.stdout

    (project / "dev/rules/inputs.md").write_text("# Inputs\n\nUse millimetres.\n", encoding="utf-8")
    _fill_slot(project / "OPERATOR.md", "project-run-rules", run_rule)
    _fill_slot(project / "dev/rules/README.md", "project-rule-index", index_entry)
    rules.unlink()
    _commit_all(project)
    result = _upgrade(project, "--finalize")
    assert result.returncode == 0, result.stdout + result.stderr
    assert all(r["dst"] != rules.name for r in s.read_lockfile(project)["files"])
    _commit_all(project)

    result = _upgrade(project, "--adopt-module", "scientific-operator")
    assert result.returncode == 0, result.stdout + result.stderr
    assert (project / "dev/modules/scientific-operator.md").is_file()
    _commit_all(project)
    for flag in ("--plan", "--stage", "--apply"):
        result = _upgrade(project, flag)
        assert result.returncode == 0, result.stdout + result.stderr
        assert note_start not in result.stdout
    assert run_rule in (project / "OPERATOR.md").read_text(encoding="utf-8")
    assert index_entry in (project / "dev/rules/README.md").read_text(encoding="utf-8")
    assert not rules.exists()


def test_operator_slot_is_verified_finalized_and_merged_with_prose_edits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    assert _install(project) == 0
    _commit_all(project)
    operator = project / "OPERATOR.md"
    rule = "Run the water budget with the checked-in gauge list."
    _fill_slot(operator, "project-run-rules", rule)
    capsys.readouterr()
    assert verify_integrity.verify(project) == 1
    mismatch = capsys.readouterr()
    assert "OPERATOR.md" in mismatch.out + mismatch.err
    assert "Recording an edit you made" in mismatch.err
    adopter_edit = "Use the lab notebook for the run result."
    operator.write_text(f"{adopter_edit}\n\n" + operator.read_text(encoding="utf-8"),
                        encoding="utf-8", newline="\n")
    _commit_all(project)
    finalized = _upgrade(project, "--finalize", "OPERATOR.md")
    assert finalized.returncode == 0, finalized.stdout + finalized.stderr
    assert verify_integrity.verify(project) == 0
    _commit_all(project)

    source = _pinned_checkout(tmp_path)
    upstream = source / "templates/core/OPERATOR.md"
    marker = "<!-- cairn:slot project-run-rules -->"
    cairn_edit = "Record which project rule applies to the run."
    upstream.write_text(upstream.read_text(encoding="utf-8").replace(
        marker, f"{cairn_edit}\n\n{marker}", 1), encoding="utf-8", newline="\n")
    for flag in ("--stage", "--apply"):
        result = _upgrade(project, flag, root=source)
        assert result.returncode == 0, result.stdout + result.stderr
    merged = operator.read_text(encoding="utf-8")
    assert merged.startswith(adopter_edit)
    assert f"{cairn_edit}\n\n{marker}\n{rule}\n" in merged
    assert verify_integrity.verify(project) == 0


def test_a_07_lock_with_old_module_names_upgrades(tmp_path: Path) -> None:
    """A 0.7 lock (roster "coordination-tiers", "testing-discipline") upgrades
    with its layout moves proved against the v0.7.0 revision."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    plan = _upgrade(project, "--stage", root=pinned)
    assert plan.returncode == 0, plan.stdout + plan.stderr
    assert "unproved ancestry" not in plan.stdout + plan.stderr
    receipt = re.search(r"--migration-receipt ([0-9a-f]{64})", plan.stdout)
    assert receipt is not None, plan.stdout
    done = _upgrade(project, "--apply", "--migration-receipt", receipt.group(1), root=pinned)
    assert done.returncode == 0, done.stdout + done.stderr
    ordinary = _upgrade(project, "--stage", root=pinned)
    assert ordinary.returncode == 0, ordinary.stdout + ordinary.stderr
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    lock = _lock_payload(project)
    assert "coordination-tiers" not in lock["modules"]
    assert "testing-discipline" not in lock["modules"]
    assert "incident-trackers" not in lock["modules"]
    assert {"work-intents", "test-graph"} <= set(lock["modules"])
    assert (project / "tools/evolution_infer.py").is_file()
    assert not (project / "dev/tools/evolution_infer.py").exists()
    assert (project / "dev/tools/intent.py").is_file()


def test_a_historical_layout_still_moves_its_selected_tracker(tmp_path: Path) -> None:
    project = _install_07_from_tag(tmp_path, "modules:\n  - incident-trackers\n")
    pinned = _pinned_checkout(tmp_path)
    old = project / "tools/evolution_infer.py"
    assert old.is_file()
    staged = _upgrade(project, "--stage", "--to", "v0.8.0", root=pinned)
    assert staged.returncode == 0, staged.stdout + staged.stderr
    receipt = re.search(r"--migration-receipt ([0-9a-f]{64})", staged.stdout)
    assert receipt is not None, staged.stdout
    applied = _upgrade(project, "--apply", "--migration-receipt", receipt.group(1),
                       "--to", "v0.8.0", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert not old.exists()
    assert (project / "dev/tools/evolution_infer.py").is_file()
    assert "incident-trackers" in _lock_payload(project)["modules"]


def test_a_retired_owner_with_a_changed_src_is_still_unproved(tmp_path: Path) -> None:
    """The mapping does not relax the source check: a moved record whose
    recorded ``src`` no longer matches the installer row is refused."""
    import json
    project = _install_07_from_tag(tmp_path)
    lock_path = project / "dev" / ".cairn" / "cairn-lock.yml"
    lock = _lock_payload(project)
    records = [r for r in lock["files"] if r["dst"] == "tools/intent.py"]
    assert records, "the 0.7 fixture should record tools/intent.py"
    records[0]["src"] = "modules/default-on/not_the_intent_tool.py"
    lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    _commit_all(project)
    plan = _upgrade(project, "--stage")
    combined = plan.stdout + plan.stderr
    assert plan.returncode != 0
    assert "lockfile does not match the selected installer owner" in combined


def test_the_moved_documentation_plan_keeps_its_new_merge_base(tmp_path: Path) -> None:
    """After the owner's move is recorded in the lockfile and an apply, the
    documentation-plan record's merge base is keyed on its new destination and
    --plan sees no conflict for the file. The lockfile is set as the removed
    --documentation-plan-moved flag set it."""
    doc_src = "modules/default-on/documentation_plan_template.md"
    doc_old, doc_new = "docs/DOCUMENTATION_PLAN.md", "dev/DOCUMENTATION_PLAN.md"
    old_base = "dev/.cairn/base/docs/DOCUMENTATION_PLAN.md"
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    cfg = tmp_path / "profile.yml"
    cfg.write_text(
        "project_name: Moved\ntest_command: pytest\n"
        "modules:\n  - documentation-plan\n",
        encoding="utf-8",
    )
    assert s.main(["--config", str(cfg), "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT), "--non-interactive"]) == 0
    lock = _lock_payload(tmp_path)
    (rec,) = [row for row in lock["files"] if row["src"] == doc_src]
    # The adopter has not edited the file, which matches the saved ancestor;
    # upstream has since added its last line. This stage then stages the file
    # and advances its new-base (a merge that equals the file on disk is a no-op).
    template = (tmp_path / doc_new).read_bytes()
    lines = template.splitlines(keepends=True)
    ancestor = b"".join(lines[:-1])
    ours = ancestor
    base_path = tmp_path / rec["base_cache"]
    base_path.write_bytes(ancestor)
    rec["base_hash"] = "sha256:" + hashlib.sha256(ancestor).hexdigest()
    (tmp_path / doc_new).write_bytes(ours)
    rec["hash"] = "sha256:" + hashlib.sha256(ours).hexdigest()
    # The 0.8 shape: the file and its saved ancestor sit under docs/, the record names docs/.
    (tmp_path / "docs").mkdir(exist_ok=True)
    os.replace(tmp_path / doc_new, tmp_path / doc_old)
    (tmp_path / old_base).parent.mkdir(parents=True, exist_ok=True)
    os.replace(base_path, tmp_path / old_base)
    rec["base_cache"] = old_base
    os.replace(tmp_path / doc_old, tmp_path / doc_new)  # the owner's git mv
    rec["dst"] = doc_new
    (tmp_path / "dev/.cairn/cairn-lock.yml").write_bytes(
        s._emit_lock_yaml(lock).encode("utf-8"))
    _commit_all(tmp_path)
    stage = _upgrade(tmp_path, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    apply = _upgrade(tmp_path, "--apply")
    assert apply.returncode == 0, apply.stdout + apply.stderr
    (after,) = [row for row in _lock_payload(tmp_path)["files"] if row["src"] == doc_src]
    assert after["dst"] == doc_new
    assert after["base_cache"] == f"dev/.cairn/base/{doc_new}"
    assert (tmp_path / after["base_cache"]).is_file()
    plan = _upgrade(tmp_path, "--plan")
    assert plan.returncode == 0, plan.stdout + plan.stderr
    assert "conflict" not in plan.stdout.lower()






def test_moving_the_checkout_after_stage_names_the_cause(tmp_path: Path) -> None:
    """A layout apply whose Cairn checkout moved since --stage refuses, and the
    refusal names the cause (the staged and current commit), not a generic
    receipt mismatch."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    plan = _upgrade(project, "--stage", root=pinned)
    assert plan.returncode == 0, plan.stdout + plan.stderr
    receipt = re.search(r"--migration-receipt ([0-9a-f]{64})", plan.stdout)
    assert receipt is not None, plan.stdout
    subprocess.run(["git", "-C", str(pinned), "-c", "user.email=t@example.invalid",
                    "-c", "user.name=t", "commit", "-q", "--allow-empty",
                    "-m", "another session commits"], check=True)
    done = _upgrade(project, "--apply", "--migration-receipt", receipt.group(1), root=pinned)
    assert done.returncode != 0
    combined = done.stdout + done.stderr
    assert "the Cairn checkout moved since --stage" in combined


def _hook_project(tmp_path: Path, hook: str, content: bytes | None,
                  *, link_to: Path | None = None) -> Path:
    """An installed project whose git hooks folder is custom (core.hooksPath),
    with one pre-commit hook written as given, or linked."""
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "config", "core.hooksPath",
                    "custom-hooks"], check=True)
    _install(tmp_path)
    hooks = tmp_path / "custom-hooks"
    hooks.mkdir(exist_ok=True)
    path = hooks / hook
    if link_to is not None:
        os.symlink(link_to, path)
    else:
        path.write_bytes(content or b"")
    return tmp_path










def _ordinary_stage(project: Path, pinned: Path) -> None:
    stage = _upgrade(project, "--stage", root=pinned)
    assert stage.returncode == 0, stage.stdout + stage.stderr


def test_a_retired_module_leaves_the_inventory_block(tmp_path: Path) -> None:
    """A real 0.7 install: --stage and --apply drop the retired entries the old
    install rendered (coordination-tiers, testing-discipline), and the text
    outside the markers stays byte-identical."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    inv = project / _INV_PATH
    before = inv.read_text(encoding="utf-8")
    assert "id=coordination-tiers" in before
    prefix = before.split(_INV_START, 1)[0]
    suffix = before.split(_INV_END, 1)[1]
    _ordinary_stage(project, pinned)
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    after = inv.read_text(encoding="utf-8")
    assert "id=coordination-tiers" not in after
    assert "id=testing-discipline" not in after
    assert "id=incident-trackers" not in after
    assert after.startswith(prefix)
    assert after.endswith(suffix)


def test_an_edited_retired_entry_is_kept_with_a_note(tmp_path: Path) -> None:
    """A committed edit to a retired entry matches no Cairn release's rendering,
    so the entry stays, a note says so, and --stage and --apply still complete;
    the adopter's edit is kept."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    inv = project / _INV_PATH
    text = inv.read_text(encoding="utf-8")
    span = re.search(r"<!-- cairn:module id=coordination-tiers -->.*?"
                     r"<!-- cairn:module-end id=coordination-tiers -->", text, re.S).group(0)
    inv.write_text(text.replace(span, span.replace("Result: ", "Result: edited by the adopter ", 1), 1),
                   encoding="utf-8", newline="\n")
    _commit_all(project)
    stage = _upgrade(project, "--stage", root=pinned)
    combined = stage.stdout + stage.stderr
    assert stage.returncode == 0, combined
    assert "the retired inventory entry coordination-tiers is kept" in combined
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    after = inv.read_text(encoding="utf-8")
    assert "Result: edited by the adopter" in after
    assert "id=testing-discipline" not in after


def test_an_uncommitted_inventory_edit_after_stage_stops_apply(tmp_path: Path) -> None:
    """An edit to the module inventory made after --stage stops --apply, and the
    edit stays as the adopter left it."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    _ordinary_stage(project, pinned)
    inv = project / _INV_PATH
    inv.write_text(inv.read_text(encoding="utf-8") + "\nAn adopter note.\n",
                   encoding="utf-8", newline="\n")
    edited = inv.read_bytes()
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode != 0
    assert inv.read_bytes() == edited


def test_a_committed_edit_to_a_kept_entry_survives(tmp_path: Path) -> None:
    """A committed adopter edit to an entry the new roster keeps is kept byte for
    byte; the retired entries still leave the block."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    inv = project / _INV_PATH
    text = inv.read_text(encoding="utf-8")
    edited = text.replace("- **claim-check** — ", "- **claim-check** — the adopter's own words; ", 1)
    assert edited != text
    inv.write_text(edited, encoding="utf-8", newline="\n")
    _commit_all(project)
    _ordinary_stage(project, pinned)
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    after = inv.read_text(encoding="utf-8")
    assert "the adopter's own words; " in after
    assert "id=coordination-tiers" not in after


def _inventory_unit(tmp_path: Path, body_entries: list[str], below: str = "") -> tuple:
    """A synthetic inventory with the generated block holding *body_entries*."""
    from install._scaffold import upgrade as u
    (tmp_path / "dev").mkdir(exist_ok=True)
    (tmp_path / "dev" / "PLANNING.md").write_text("# Board\n", encoding="utf-8")
    inv = tmp_path / "dev" / "modules" / "README.md"
    inv.parent.mkdir(parents=True, exist_ok=True)
    inv.write_text("# Installed modules\n" + _INV_START + "\n" + "\n".join(body_entries)
                   + "\n" + _INV_END + "\n" + below, encoding="utf-8", newline="\n")
    lock = {"files": [{"dst": "dev/modules/README.md",
                       "src": "core/dev/modules/README.md", "verbatim": False}],
            "modules": ["reflections", "claim-check", "incident-trackers",
                        "coordination-tiers", "testing-discipline"]}
    return u, inv, lock


def _release_entry(name: str) -> str:
    """The entry a Cairn release tag renders for *name*, as the installer wrote it."""
    from install._scaffold.install import _render_module_inventory
    for table in release_module_tables(CAIRN_ROOT):
        if name in table:
            return _render_module_inventory([name], table=table)
    raise AssertionError(f"no release table renders {name}")






@pytest.mark.parametrize("tag", ["v0.8.1", "v0.9.0"])
def test_a_07_install_whose_lock_names_a_later_release_still_stages(tmp_path: Path, tag: str) -> None:
    """A real 0.7 install whose lock names a later release still stages: its
    retired entries match a release tag's rendering, so they leave the block."""
    project = _install_07_from_tag(tmp_path)
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    commit = subprocess.run(
        ["git", "-C", str(pinned), "rev-parse", f"{tag}^{{commit}}"],
        capture_output=True, text=True, check=True).stdout.strip()
    lock = _lock_payload(project)
    lock["cairn_commit"] = commit[:8]
    (project / "dev" / ".cairn" / "cairn-lock.yml").write_bytes(
        s._emit_lock_yaml(lock).encode("utf-8"))
    _commit_all(project)
    _ordinary_stage(project, pinned)
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    inv = (project / _INV_PATH).read_text(encoding="utf-8")
    assert "id=coordination-tiers" not in inv
    assert "id=testing-discipline" not in inv


def _0_8_documentation_plan_project(tmp_path: Path) -> Path:
    """An installed project in the 0.8 layout: the documentation plan is at
    docs/, its record names docs/, and its saved ancestor sits beside it there."""
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True)
    _install(tmp_path)
    doc_src = "modules/default-on/documentation_plan_template.md"
    lock = _lock_payload(tmp_path)
    (rec,) = [row for row in lock["files"] if row["src"] == doc_src]
    (tmp_path / "docs").mkdir(exist_ok=True)
    os.replace(tmp_path / "dev/DOCUMENTATION_PLAN.md", tmp_path / "docs/DOCUMENTATION_PLAN.md")
    old_base = "dev/.cairn/base/docs/DOCUMENTATION_PLAN.md"
    (tmp_path / old_base).parent.mkdir(parents=True, exist_ok=True)
    os.replace(tmp_path / rec["base_cache"], tmp_path / old_base)
    rec["dst"], rec["base_cache"] = "docs/DOCUMENTATION_PLAN.md", old_base
    (tmp_path / "dev/.cairn/cairn-lock.yml").write_bytes(
        s._emit_lock_yaml(lock).encode("utf-8"))
    return tmp_path






def _set_lock_version(project: Path, version: str) -> None:
    import json
    path = project / "dev" / ".cairn" / "cairn-lock.yml"
    header = [ln for ln in path.read_text(encoding="utf-8").splitlines()
              if ln.lstrip().startswith("#")]
    lock = _lock_payload(project)
    lock["cairn_version"] = version
    path.write_text("\n".join(header) + "\n"
                    + json.dumps(lock, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")
