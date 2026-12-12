"""A tagged adopter upgrade refreshes shipped inventory without replacing local text.

Guards:
- install._scaffold.cli.main
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._inventory_stage_bytes
- install._scaffold.upgrade._old_path_lines
- install._scaffold.upgrade._apply_upgrade
- install/_scaffold/layout_migration.py
- templates/core/dev/modules/README.md

Whole-file guard reasons:
install/_scaffold/layout_migration.py -- the tagged install must cross the documented layout bridge before an ordinary stage and apply.
templates/core/dev/modules/README.md -- the upgrade reads the complete shipped inventory and preserves edits around its generated block.
"""

from __future__ import annotations

import re
from pathlib import Path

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


def test_upgrade_from_0101_refreshes_only_shipped_inventory_entries(tmp_path: Path) -> None:
    project = _install_from_tag(
        tmp_path, tag="v0.10.1", selection="modules:\n  - claim-check\n  - security-verification\n",
    )
    pinned = _pinned_checkout(tmp_path)
    _apply_layout_migration(project, pinned)
    inventory = project / _INV_PATH
    original = inventory.read_bytes()
    assert b"dev/tools/run_security_verification.py" in original
    edited = original.replace(b"- **claim-check**", b"+ **claim-check**", 1)
    assert edited != original
    edited = (b"Adopter note before the inventory.\n\n" + edited
              + b"\nAdopter note after the inventory.\n")
    inventory.write_bytes(edited)
    (project / "notes.md").write_text("Run `dev/tools/run_security_verification.py`.\n",
                                     encoding="utf-8")
    board = project / "dev" / "PLANNING.md"
    _commit_all(project)

    stage = _upgrade(project, "--stage", root=pinned)
    assert stage.returncode == 0, stage.stdout + stage.stderr
    assert "inventory entry claim-check is kept" in stage.stderr
    staged_board = project / "dev/.cairn-upgrade/files/dev/PLANNING.md"
    before = (staged_board if staged_board.is_file() else board).read_text(encoding="utf-8")
    applied = _upgrade(project, "--apply", root=pinned)
    assert applied.returncode == 0, applied.stdout + applied.stderr
    assert any("'notes.md'" in line
               and "dev/tools/run_security_verification.py" in line
               and "moved to dev/tools/security_verification.py" in line
               for line in applied.stdout.splitlines()), applied.stdout
    version = _lock_payload(project)["cairn_version"]
    title = f"Decide on the optional modules listed by the upgrade to Cairn {version}."
    item_title = r"(?m)^\* \[ \] \*\*([^\n]+?)\*\*"
    prior_titles = set(re.findall(item_title, before))
    added_titles = [name for name in re.findall(item_title, board.read_text(encoding="utf-8"))
                    if name not in prior_titles]
    assert title in added_titles
    notice = re.search(r"(?m)^[^\n]*to the Maintainer now[^\n]*\n((?:  - [^\n]+\n)+)",
                       applied.stdout)
    assert notice is not None, applied.stdout
    assert [line.removeprefix("  - ") for line in notice[1].splitlines()] == added_titles

    after = inventory.read_bytes()
    assert b"dev/tools/security_verification.py" in after
    assert b"dev/tools/run_security_verification.py" not in after
    claim_entry = re.search(
        rb"<!-- cairn:module id=claim-check -->.*?<!-- cairn:module-end id=claim-check -->",
        edited, re.S,
    ).group(0)
    assert claim_entry in after
    assert after.startswith(edited.split(_INV_START.encode("ascii"), 1)[0])
    assert after.endswith(edited.split(_INV_END.encode("ascii"), 1)[1])
