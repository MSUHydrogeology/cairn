"""Upgrade carries module-internal file additions to already-adopted modules
(plan `2026-06-10-claude-cairn-scaffold-upgrade-module-additions`).

The classifier auto-adds new core/skills files but, before this change, never
new files belonging to a module the adopter has ALREADY adopted -- so a module
that split a single tool into a facade + a sibling package upstream (the
`lifecycle_metrics.py` -> `_lifecycle_metrics/` case) could not be consumed via
`scaffold.py upgrade`. This pins the `new-module` add path and the Codex-review
hardening: the canonical source-key namespace, expected-absence through apply,
occupied-destination collision + duplicate-destination ownership, `--to`
registry contract, and the UTF-8-text-only constraint).

Guards:
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.install._module_task_blocks
- install._scaffold.install.reconcile_generated_blocks
- install.verify_integrity.verify
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install.install_manifest
- install._scaffold.upgrade._cmd_adopt_collisions
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._cmd_remove_retired
- install._scaffold.config._RETIRED_INSTALLS
- templates/modules/team-gated/prose.py::main
- templates/modules/team-gated/_prose/links.py::main

Checks:
- Stage reports files newly shipped inside an already-adopted module, and
  apply installs them only at absent destinations, and never re-adds a tracked module file the adopter deleted.
- Applied lock records preserve each destination's canonical source key and
  verbatim flag.
- `upgrade --adopt-collisions` keeps staged fork bytes and then applies the
  rest of the upgrade. An adopter can adapt and restage a CHANGELOG before
  keeping it as a fork.
- Adoption appends its task after the existing board bytes and updates the
  module inventory. Upgrades preserve measurement records and project content.
"""
from __future__ import annotations

import sys
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install import scaffold as s  # noqa: E402
from install._scaffold.config import _MODULE_MAPPINGS  # noqa: E402
from tests._upgrade_fixture import (  # noqa: E402
    _PKG_DSTS,
    _commit_all,
    _install,
    _install_from_tag,
    _lock_payload,
    _make_pre_split,
    _prepare_new_core_upgrade,
    _upgrade,
    _write_lock,
)

TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_SECURITY_GUIDE = "dev/modules/security.md"
_STAGED_GUIDE = "dev/.cairn-upgrade/files/" + _SECURITY_GUIDE

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "modules" / "team-gated" / "_intent").exists(),
    reason="the _intent split package is not in templates",
)


def _src_for(dst: str) -> str:
    """The canonical lockfile source key for a `_lifecycle_metrics/` dst --
    install records `f"modules/{spec.src}"` (the canonical namespace)."""
    return "modules/team-gated/_intent/" + dst.rsplit("/", 1)[1]


@pytest.mark.parametrize("checks", [
    [], ["content-security"], ["security-verification"],
    ["api-access-security", "content-security", "web-hosting-security"],
], ids=["omitted", "content", "verification", "network"])
def test_legacy_security_upgrades_preserve_recorded_duties(tmp_path, checks):
    selection = "modules:\n" + "".join(f"  - {check}\n" for check in checks) if checks else "modules: []\n"
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection=selection)
    settings = {}
    for rel in ("content_scan_roots.txt", "content_scan_residuals.txt", "content_scan_allowlist.txt",
                "api-access-policy.json", "web-hosting-policy.json"):
        path = project / "dev/.cairn" / rel
        if path.is_file():
            previous = path.read_bytes()
            modified = previous + (b"\n" if rel.endswith(".json") else b"\n# local setting\n")
            path.write_bytes(modified)
            settings[path] = modified
    if settings:
        _commit_all(project)
    stage = _upgrade(project, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    if "content-security" not in checks:
        metadata = json.loads((project / "dev/.cairn-upgrade/stage-metadata.json")
                              .read_text(encoding="utf-8"))
        transition = metadata["security_transition"]
        assert transition["add_content"]
        assert "content-security" in transition["modules"]
        assert transition["settings"]["checks"] == sorted(checks)
    if checks == ["content-security"]:
        lock_path = project / "dev/.cairn/cairn-lock.yml"
        original_lock = lock_path.read_bytes()
        previous_guide = project / "dev/modules/content-security.md"
        original_guide = previous_guide.read_bytes()
        staged_guide = project / _STAGED_GUIDE
        rendered = staged_guide.read_bytes()
        modified = rendered + b"\nLocal staged guide change.\n"
        staged_guide.write_bytes(modified)
        denied = _upgrade(project, "--apply", "--force", "--ack-review-only")
        assert denied.returncode != 0 and _SECURITY_GUIDE in denied.stderr
        assert lock_path.read_bytes() == original_lock
        assert previous_guide.read_bytes() == original_guide
        assert not (project / _SECURITY_GUIDE).exists()
        assert not (project / "dev/tools/security.py").exists()
        staged_guide.write_bytes(rendered)
    applied = _upgrade(project, "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert (project / "dev/tools/security.py").is_file()
    assert all(path.read_bytes() == data for path, data in settings.items())
    lock = _lock_payload(project)
    assert lock["security"] == {"checks": sorted(checks)}
    full = bool(set(checks) - {"content-security"})
    assert ("security" in lock["modules"]) is full
    assert (project / "dev/tools/_security/verify/__init__.py").is_file() is full
    if checks == ["security-verification"]:
        verification = subprocess.run(
            [sys.executable, "-I", str(project / "dev/tools/security.py"), "verify", "local"],
            capture_output=True, text=True, cwd=project, timeout=25)
        assert verification.returncode == 0, verification.stdout + verification.stderr
        assert "NOT_APPLICABLE" in verification.stdout
    if "api-access-security" in checks:
        installed_network = {entry["dst"] for entry in lock["files"]
                             if "/_security/network/" in entry["dst"]}
        assert {path.parent for path in map(Path, installed_network)} == {
            Path("dev/tools/_security/network")}
        assert "dev/tools/_security/network/net.py" in installed_network
    _commit_all(project)
    finalized = _upgrade(project, "--finalize")
    assert finalized.returncode == 0, finalized.stdout + finalized.stderr
    assert _lock_payload(project)["security"] == lock["security"]
    stage = _upgrade(project, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    metadata = json.loads((project / "dev/.cairn-upgrade/stage-metadata.json").read_bytes())
    assert metadata["security_transition"]["settings"] == lock["security"]


def test_edited_security_review_handoff_binds_the_reviewed_result(tmp_path):
    project = _install_from_tag(tmp_path, tag="v0.11.0", selection="modules:\n  - security-review\n")
    legacy = project / "dev/modules/security-review.md"
    trigger = b"\nThe laboratory Maintainer reviews changes to sample access roles.\n"
    original = legacy.read_bytes() + trigger
    legacy.write_bytes(original)
    _commit_all(project)
    lock = project / "dev/.cairn/cairn-lock.yml"
    before = lock.read_bytes()
    profile = project / "dev/.cairn/profile.yml"
    before_profile = profile.read_bytes() if profile.is_file() else None
    profile.write_text("project_name: Demo\ntest_command: pytest\nmodules: []\n", encoding="utf-8")
    stage = _upgrade(project, "--stage")
    assert stage.returncode == 0, stage.stdout + stage.stderr
    denied = _upgrade(project, "--apply", "--force", "--ack-review-only")
    assert denied.returncode != 0 and "dev/.cairn/profile.yml" in denied.stderr
    if before_profile is None:
        profile.unlink()
    else:
        profile.write_bytes(before_profile)
    assert _upgrade(project, "--stage").returncode == 0
    legacy.write_bytes(original + b"\nChanged since review.\n")
    denied = _upgrade(project, "--apply", "--force", "--ack-review-only")
    assert denied.returncode != 0 and "--stage" in denied.stderr
    assert legacy.read_bytes() == original + b"\nChanged since review.\n"
    guide_refusal = denied.stderr
    legacy.write_bytes(original)
    guide = project / _STAGED_GUIDE
    staged = guide.read_bytes()
    metadata = project / "dev/.cairn-upgrade/stage-metadata.json"
    original_metadata = metadata.read_bytes()
    changed = json.loads(original_metadata)
    changed["security_transition"]["settings"]["checks"] = []
    metadata.write_text(json.dumps(changed), encoding="utf-8")
    denied = _upgrade(project, "--apply", "--force")
    assert denied.returncode != 0 and "--stage" in denied.stderr
    assert denied.stderr != guide_refusal
    assert guide.read_bytes() == staged and json.loads(metadata.read_bytes()) == changed
    metadata.write_bytes(original_metadata)
    assert b"<<<<<<< ours" in staged
    unresolved = hashlib.sha256(staged).hexdigest()
    denied = _upgrade(project, "--apply", "--security-guide-sha256", unresolved, "--force")
    assert denied.returncode != 0 and _SECURITY_GUIDE in denied.stderr
    reviewed = staged.split(b"\n<<<<<<< ours", 1)[0] + trigger
    authorized = hashlib.sha256(reviewed).hexdigest()
    guide.write_bytes(reviewed.replace(trigger, b"\n"))
    denied = _upgrade(project, "--apply", "--security-guide-sha256", authorized, "--force")
    assert denied.returncode != 0 and "--security-guide-sha256" in denied.stderr
    assert lock.read_bytes() == before
    assert legacy.read_bytes() == original
    assert not (project / _SECURITY_GUIDE).exists()
    guide.write_bytes(reviewed)
    applied = _upgrade(project, "--apply", "--security-guide-sha256", authorized, "--force")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert (project / _SECURITY_GUIDE).read_bytes() == reviewed
    assert legacy.read_bytes() == original


def test_security_adoption_preserves_the_guide_and_refuses_an_executable_collision(tmp_path):
    target = tmp_path.resolve()
    profile = target / "profile.yml"
    profile.write_text("project_name: Demo\ntest_command: pytest\npreset: scientific-project\n",
                       encoding="utf-8")
    assert s.main(["--config", str(profile), "--target", str(target), "--allow-dev"]) == 0
    installed_profile = target / "dev/.cairn/profile.yml"
    installed_profile.write_bytes(profile.read_bytes().replace(
        b"preset: scientific-project", b"preset: scientific-team"))
    staged = _upgrade(target, "--stage")
    assert staged.returncode == 0, staged.stdout + staged.stderr
    applied = _upgrade(target, "--apply")
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert "security" not in _lock_payload(target)["modules"]
    assert _lock_payload(target)["security"]["checks"] == ["content-security"]
    guide = target / _SECURITY_GUIDE
    local_note = b"A local content-review instruction.\n"
    guide.write_bytes(local_note + b"\n" + guide.read_bytes())
    original = guide.read_bytes()
    before = _lock_payload(target)
    executable = target / "dev/tools/_security/sweep/__init__.py"
    executable.parent.mkdir(parents=True)
    executable.write_bytes(b"# different pre-existing executable\n")
    denied = _upgrade(target, "--adopt-module", "security")
    assert denied.returncode != 0
    assert executable.relative_to(target).as_posix() in denied.stderr
    assert executable.read_bytes() == b"# different pre-existing executable\n"
    assert _lock_payload(target) == before and guide.read_bytes() == original
    executable.unlink()
    adopted = _upgrade(target, "--adopt-module", "security")
    assert adopted.returncode == 0, adopted.stdout + adopted.stderr
    assert _lock_payload(target)["security"]["checks"] == [
        "content-security", "security-review", "security-verification"]
    assert local_note in guide.read_bytes()
    assert b"python dev/tools/security.py verify local" in guide.read_bytes()


# ---------------------------------------------------------------------------
# canonical source-key namespace + positive add
# ---------------------------------------------------------------------------

def test_pre_split_apply_records_package_in_lockfile(tmp_path: Path, capsys):
    target = tmp_path.resolve()
    _install(target)
    _make_pre_split(target)

    def files_on_disk() -> set[str]:
        rels = {p.relative_to(target).as_posix()
                for p in target.rglob("*") if p.is_file()}
        return {r for r in rels if not r.startswith("dev/.cairn")}

    tracked_before = {r["dst"] for r in s.read_lockfile(target)["files"]}
    on_disk_before = files_on_disk()

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    staged = capsys.readouterr().out
    assert re.search(rf"\b{len(_PKG_DSTS)}: [^\n]*{re.escape(_PKG_DSTS[0])}", staged)
    assert s.main(base + ["--apply"]) == 0

    # On disk and recorded in the lockfile under the canonical src.
    lock = s.read_lockfile(target)
    by_dst = {r["dst"]: r for r in lock["files"]}
    for dst in _PKG_DSTS:
        assert (target / dst).exists(), f"missing on disk: {dst}"
        assert dst in by_dst, f"missing from lockfile: {dst}"
        assert by_dst[dst]["src"] == _src_for(dst)
        assert by_dst[dst]["verbatim"] is True

    # Opt-in preserved: only the adopted module's missing files came in -- no
    # file of a module the adopter never adopted was added or tracked.
    assert (set(by_dst) - tracked_before, files_on_disk() - on_disk_before) == (
        set(_PKG_DSTS), set(_PKG_DSTS))


# ---------------------------------------------------------------------------
# new-upstream only: a deliberately-deleted tracked file stays deleted
# ---------------------------------------------------------------------------

def test_upgrade_never_re_adds_a_tracked_module_file_the_adopter_deleted(tmp_path: Path):
    target = tmp_path.resolve()
    _install(target)
    # The adopter deliberately deletes tracked module files; the lockfile still
    # records them.
    for dst in _PKG_DSTS:
        (target / dst).unlink()
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert not any((target / dst).exists() for dst in _PKG_DSTS)
    assert s.main(base + ["--apply"]) == 0
    assert not any((target / dst).exists() for dst in _PKG_DSTS)


@pytest.mark.parametrize("board_bytes", ["lf", "crlf-bom-no-final-newline"])
def test_adoption_appends_task_preserving_exact_prefix_and_updates_inventory(
    tmp_path: Path, board_bytes: str,
) -> None:
    """First adoption appends one task and never normalizes existing board bytes."""
    target = tmp_path.resolve()
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: AdoptionDiscovery\ntest_command: pytest\n"
        "preset: solo-greenfield\n", encoding="utf-8")
    assert s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    planning_path = target / "dev/PLANNING.md"
    original = planning_path.read_bytes()
    if board_bytes == "crlf-bom-no-final-newline":
        original = b"\xef\xbb\xbf" + original.replace(b"\n", b"\r\n").rstrip(b"\r\n")
        planning_path.write_bytes(original)
    else:
        original = original.rstrip(b"\n")
        planning_path.write_bytes(original)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--adopt-module", "dual-review"]) == 0
    planning = planning_path.read_bytes()
    inventory = (target / "dev/modules/README.md").read_text(encoding="utf-8")
    assert planning.startswith(original)
    assert planning[len(original):].decode("utf-8").startswith(
        "\n* [ ] **dual-review**" if not original.endswith(b"\n") else
        "* [ ] **dual-review**")
    assert "module-task" not in planning.decode("utf-8")
    assert "module id=dual-review" in inventory
    lock = s.read_lockfile(target)
    assert lock is not None and "dual-review" in lock["modules"]
    assert "dev/modules/README.md" in {record["dst"] for record in lock["files"]}


def test_adoption_accepts_migrated_unrecoverable_baselines(tmp_path: Path) -> None:
    target = tmp_path.resolve()
    _install(target)
    lock_path = target / s._LOCKFILE_REL
    lock_path.unlink()
    profile = target / "dev/.cairn/profile.yml"
    profile.write_bytes((target / "profile.yml").read_bytes())
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--init-lock"]) == 0
    migrated = s.read_lockfile(target)
    assert migrated["migrated"] is True
    assert any(rec.get("unrecoverable_base") and "base_cache" not in rec
               for rec in migrated["files"])
    assert s.main(base + ["--adopt-module", "dual-review"]) == 0
    assert s.main(base + ["--adopt-module", "dual-review"]) == 0


# ===========================================================================
# adopt-as-fork: `upgrade --adopt-collisions` (plan
# `2026-06-10-claude-cairn-upgrade-collision-adopt-as-fork`, Revised proposal)
# ===========================================================================

def _staged_collision(target: Path, *collides: str) -> list[str]:
    """Install, drop the package, leave `collides` on disk as adopter forks, and
    `--stage`. Returns the base CLI argv. Each collide gets distinct fork bytes."""
    _install(target)
    _make_pre_split(target, keep_on_disk=collides)
    for c in collides:
        (target / c).write_text(f"# adopter fork of {c}\n", encoding="utf-8")
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    return base


def _adopt_args(target: Path, *collides: str) -> list[str]:
    """The operator-supplied `dst@observed@upstream` triples for the given
    adoptable collisions -- exactly what `upgrade --plan` prints for the operator
    to review and copy (the authorization channel an actor cannot rewrite)."""
    lock = s.read_lockfile(target)
    plans, _ = s._compute_upgrade(target, CAIRN_ROOT, TEMPLATES_ROOT, lock, None)
    by_dst = {fp.dst: fp for fp in plans
              if fp.kind == "new-module-blocked" and fp.src}
    out = []
    for c in collides:
        fp = by_dst[c]
        obs = s._sha256_hex((target / c).read_bytes())
        up = s._sha256_hex((fp.theirs_raw or "").encode("utf-8"))
        out.append(f"{c}@{obs}@{up}")
    return out


def test_new_foldback_template_is_manifested_and_upgrades(tmp_path: Path, capsys):
    dst = "dev/upstream/foldback.md"
    src = "core/dev/upstream/foldback.md"
    target = tmp_path.resolve()
    _install(target)
    lock = s.read_lockfile(target)
    lock["files"] = [r for r in lock["files"] if r["dst"] != dst]
    _write_lock(target, lock)
    (target / dst).unlink(missing_ok=True)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert (target / dst).is_file()
    record = next(r for r in s.read_lockfile(target)["files"] if r["dst"] == dst)
    assert record["src"] == src
    capsys.readouterr()
    assert s.main(["--manifest"]) == 0
    assert f"{dst}\t{src}\t" in capsys.readouterr().out


def _printed_core_adoption_triple(output: str, dst: str) -> str:
    match = re.search(re.escape(dst) + r"@[0-9a-f]{64}@[0-9a-f]{64}", output)
    assert match, f"stage did not print the ready-to-use {dst} adoption command"
    return match.group(0)


def test_new_core_changelog_collision_can_be_kept_as_a_fork(
    tmp_path: Path, capsys,
):
    dst, src = "CHANGELOG.md", "core/CHANGELOG.md"
    target = tmp_path.resolve()
    _prepare_new_core_upgrade(target, dst)
    history = b"# Existing project content\r\n\r\nKeep these bytes.\r\n"
    (target / dst).write_bytes(history)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]

    assert s.main(base + ["--stage"]) == 0
    output = capsys.readouterr().out
    assert dst in output and "--adopt-collisions" in output
    assert "--to" not in output
    staged = target / s._STAGING_REL / "review-only"
    assert (staged / (dst + ".ours")).read_bytes() == history
    assert (staged / (dst + ".theirs")).is_file()
    triple = _printed_core_adoption_triple(output, dst)
    assert s.main(base + ["--adopt-collisions", triple]) == 0
    assert (target / dst).read_bytes() == history

    rec = next(r for r in s.read_lockfile(target)["files"]
               if r["dst"] == dst)
    assert rec["src"] == src
    assert rec["hash"] == "sha256:" + s._sha256_hex(history)
    assert rec.get("living_state") is True
    assert rec.get("base_hash") != rec["hash"]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert (target / dst).read_bytes() == history

    from install.verify_integrity import verify
    updated = history + "\nRelease notes: \u8bb0\u5f55.\n".encode("utf-8")
    (target / dst).write_bytes(updated)
    assert verify(target) == 0
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert (target / dst).read_bytes() == updated


def test_adapted_changelog_is_restaged_before_collision_adoption(
    tmp_path: Path, capsys,
):
    dst, src = "CHANGELOG.md", "core/CHANGELOG.md"
    target = tmp_path.resolve()
    _prepare_new_core_upgrade(target, dst)
    changelog = target / dst
    original = b"# Existing history\n\nOld format.\n"
    changelog.write_bytes(original)
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]

    assert s.main(base + ["--stage"]) == 0
    first_command = _printed_core_adoption_triple(capsys.readouterr().out, dst)
    adapted = (
        "# Changelog\n\n### Major changes\n\n"
        "- **Changed** — Adapted history.\n"
    ).encode("utf-8")
    changelog.write_bytes(adapted)

    # The digest from before the edit cannot authorize the new bytes.
    assert s.main(base + ["--adopt-collisions", first_command]) != 0
    assert changelog.read_bytes() == adapted
    assert not any(r["dst"] == dst
                   for r in s.read_lockfile(target)["files"])
    capsys.readouterr()

    # Re-stage binds a new command to the edited bytes the adopter reviews.
    assert s.main(base + ["--stage"]) == 0
    second_command = _printed_core_adoption_triple(capsys.readouterr().out, dst)
    assert second_command != first_command
    staged = target / s._STAGING_REL / "review-only"
    assert (staged / (dst + ".ours")).read_bytes() == adapted
    assert (staged / (dst + ".theirs")).is_file()
    assert s.main(base + ["--adopt-collisions", second_command]) == 0
    assert changelog.read_bytes() == adapted

    rec = next(r for r in s.read_lockfile(target)["files"]
               if r["dst"] == dst)
    assert rec["src"] == src
    assert rec["hash"] == "sha256:" + s._sha256_hex(adapted)
    assert rec.get("base_hash") != rec["hash"]


def test_adopt_collisions_records_fork_and_unblocks(tmp_path: Path):
    target = tmp_path.resolve()
    collide = _PKG_DSTS[1]
    base = _staged_collision(target, collide)
    auth = _adopt_args(target, collide)
    fork_bytes = (target / collide).read_bytes()

    # Adopt: records the on-disk fork; never writes the dst.
    assert s.main(base + ["--adopt-collisions"] + auth) == 0
    assert (target / collide).read_bytes() == fork_bytes   # fork preserved

    # Attestation closure: tracked, hash=on-disk fork, base_hash=upstream (differ).
    rec = next(r for r in s.read_lockfile(target)["files"] if r["dst"] == collide)
    assert rec["src"] == _src_for(collide)
    assert rec["verbatim"] is True
    assert rec["hash"] == "sha256:" + s._sha256_hex(fork_bytes)
    assert rec.get("base_hash") and rec["base_hash"] != rec["hash"]

    # Re-stage -> adopted collide is a verbatim-locally-modified fork (kept), the
    # siblings add as new-module, hard block gone -> --apply completes directly.
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert (target / collide).read_bytes() == fork_bytes
    for d in _PKG_DSTS:
        assert (target / d).exists()
    after = s.read_lockfile(target)
    assert all(any(r["dst"] == d for r in after["files"]) for d in _PKG_DSTS)


def test_measurement_registry_survives_upgrade_and_support_is_checked(tmp_path: Path):
    from install.verify_integrity import main as verify

    target = tmp_path.resolve()
    _install(target)
    registry = target / "dev/.cairn/measurements.json"
    edited = '{"example":{"kind":"snapshot","value":1,"as_of":"2026-01-01"}}\n'
    registry.write_text(edited)
    assert verify(["--target", str(target)]) == 0
    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    assert registry.read_text() == edited
    assert verify(["--target", str(target)]) == 0
    support = target / "dev/tools/_prose/measurements.py"
    support.write_text(support.read_text() + "\n# altered\n")
    assert verify(["--target", str(target)]) != 0


@pytest.mark.parametrize("tag", ["v0.10.1", "v0.11.0"])
def test_retirement_removes_only_committed_stock_measurement_scripts(tmp_path: Path, tag: str):
    project = _install_from_tag(
        tmp_path, tag=tag, selection="modules:\n  - claim-check\n  - documentation-plan\n",
    )
    old_verifier = "dev/tools/verify_counts.py"
    old_registry_reader = "dev/tools/measurements.py"
    old_estimator = "dev/tools/token_budget.py"
    originals = {rel: (project / rel).read_bytes()
                 for rel in (old_verifier, old_registry_reader, old_estimator)}
    registry = project / "dev/.cairn/measurements.json"
    populated = b'{"example":{"kind":"snapshot","value":1,"as_of":"2026-01-01"}}\n'
    registry.write_bytes(populated)
    _commit_all(project)
    for phase in ("--stage", "--apply"):
        changed = _upgrade(project, phase)
        assert changed.returncode == 0, changed.stdout + changed.stderr
    assert registry.read_bytes() == populated
    _commit_all(project)

    def records():
        return {entry["dst"]: entry for entry in _lock_payload(project)["files"]}

    before = records()
    if tag == "v0.11.0":
        edited = {
            old_verifier: originals[old_verifier] + b"\n# committed local edit\n",
            old_registry_reader: originals[old_registry_reader] + b"\n# project edit\n",
            old_estimator: b"# a copy Cairn never shipped\n",
        }
        for rel, contents in edited.items():
            (project / rel).write_bytes(contents)
        _commit_all(project)
        # Matching disk bytes do not establish that the committed file matches.
        (project / old_verifier).write_bytes(originals[old_verifier])
        edited[old_verifier] = originals[old_verifier]
        kept = _upgrade(project, "--remove-retired")
        assert kept.returncode == 0, kept.stdout + kept.stderr
        assert {rel: (project / rel).read_bytes() for rel in edited} == edited
        assert {rel: records()[rel] for rel in edited} == {rel: before[rel] for rel in edited}
        for rel, contents in originals.items():
            (project / rel).write_bytes(contents)
        _commit_all(project)

    removed = _upgrade(project, "--remove-retired")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not any((project / rel).exists() for rel in originals)
    assert set(originals).isdisjoint(records())
    assert registry.read_bytes() == populated


def test_scratch_install_and_upgrade_preserve_project_content(tmp_path: Path):
    import json
    import subprocess

    target = tmp_path.resolve()
    _install(target, include_report=True)
    scratch = target / 'dev/scratch'
    assert (scratch / 'README.md').is_file() and (scratch / '.gitignore').is_file()
    user = target / 'project.txt'
    user.write_text('keep me')
    subprocess.run(['git', '-C', str(target), 'init', '-q'], check=True)
    note = scratch / 'draft.txt'
    note.write_text('temporary')
    assert subprocess.run(['git', '-C', str(target), 'check-ignore', '-q', 'dev/scratch/draft.txt']).returncode == 0
    base = ['upgrade', '--target', str(target), '--cairn-root', str(CAIRN_ROOT)]
    assert s.main(base + ['--stage']) == 0
    assert s.main(base + ['--apply']) == 0
    assert user.read_text() == 'keep me' and note.read_text() == 'temporary'
    assert (scratch / 'README.md').is_file() and (scratch / '.gitignore').is_file()
    (target / 'kept.md').write_text('See dev/tools/prose.py\n')
    subprocess.run(['git', '-C', str(target), 'add', '-A'], check=True)
    paths = subprocess.check_output(['git', '-C', str(target), 'ls-files'], text=True).splitlines()
    kept = ['AGENTS.md', 'project.txt', 'kept.md']
    scope = scratch / 'release-scope.json'
    scope.write_text(json.dumps({'kept': kept, 'development': [p for p in paths if not p.startswith('dev/') and p not in kept]}))
    report = subprocess.run([sys.executable, str(target / 'dev/tools/prose.py'), 'links',
                             '--root', str(target), '--release-boundary', str(scope)],
                            capture_output=True, text=True)
    assert report.returncode == 0 and 'dev reference: kept.md' in report.stdout
    destinations = {row['dst'] for row in s.read_lockfile(target)['files']}
    assert {'AGENTS.md', 'OPERATOR.md', 'NOTICE.md', 'VENDOR.md',
            'dev/scratch/README.md', 'dev/scratch/.gitignore'} <= destinations
    tests = target / 'tests'
    tests.mkdir()
    (tests / 'test_release.py').write_text('from pathlib import Path\ndef test_project():\n    assert (Path(__file__).resolve().parents[1] / "project.txt").read_text() == "keep me"\n')
    shutil.rmtree(target / 'dev')
    result = subprocess.run([sys.executable, '-m', 'pytest', '-q', 'tests'], cwd=target,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


# ---------------------------------------------------------------------------
# Retired modules: coordination-tiers -> work-intents, testing-discipline -> test-graph
# ---------------------------------------------------------------------------

def test_an_install_with_the_retired_modules_keeps_its_files_and_gains_the_successors(
        tmp_path: Path, capsys):
    target = tmp_path.resolve()
    _install(target)
    new_dsts = {spec.dst for name in ("work-intents", "test-graph")
                for spec in _MODULE_MAPPINGS[name]
                if spec.src.startswith("default-on/")}
    # Model an older install: the old module names, and none of the successors' new files.
    lock = s.read_lockfile(target)
    lock["modules"] = [{"work-intents": "coordination-tiers", "test-graph": "testing-discipline"}
                       .get(name, name) for name in lock["modules"]]
    lock["files"] = [r for r in lock["files"] if r["dst"] not in new_dsts]
    _write_lock(target, lock)
    for dst in new_dsts:
        (target / dst).unlink()
    profile = target / "dev/.cairn/profile.yml"
    profile.write_text("project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n"
                       "modules_add:\n  - testing-discipline  # old name\n", encoding="utf-8")
    kept = {r["dst"]: (target / r["dst"]).read_bytes() for r in lock["files"]
            if (target / r["dst"]).is_file()}

    base = ["upgrade", "--target", str(target), "--cairn-root", str(CAIRN_ROOT)]
    assert s.main(base + ["--stage"]) == 0
    assert s.main(base + ["--apply"]) == 0
    capsys.readouterr()

    after = s.read_lockfile(target)
    assert "coordination-tiers" not in after["modules"]
    assert "testing-discipline" not in after["modules"]
    assert {"work-intents", "test-graph"} <= set(after["modules"])
    assert new_dsts <= {r["dst"] for r in after["files"]}
    assert all((target / dst).is_file() for dst in new_dsts)
    assert {dst: (target / dst).read_bytes() for dst in kept} == kept
    assert "  - test-graph  # old name\n" in profile.read_text(encoding="utf-8")
