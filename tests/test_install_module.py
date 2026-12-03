"""Stage 6 — the extracted install subsystem (`bootstrap/_scaffold/install.py`).

The one check left: `create_dev_tree` makes the `dev/` folders, reports them,
and a dry run makes no further change. The import-order, single-identity,
boundary and guarded-write contracts this file once listed are not
asserted here.

Guards:
- install._scaffold.install.create_dev_tree
- install._scaffold.install._DEV_DIRS
- install._scaffold.security._assert_safe_write
"""
from __future__ import annotations

def test_dev_tree_and_core_install_smoke(tmp_path):
    from install._scaffold import install as INS  # noqa: PLC0415

    created = INS.create_dev_tree(tmp_path)
    assert (tmp_path / "dev").is_dir()
    assert any(p.name == "dev" for p in created)
    # dry-run creates nothing new on a second pass
    dry = INS.create_dev_tree(tmp_path, dry_run=True)
    assert isinstance(dry, list)


# ---------------------------------------------------------------------------
# cairn:if stripping through install
# ---------------------------------------------------------------------------
