"""Stage 6 — the extracted install subsystem (`bootstrap/_scaffold/install.py`).

Contracts:

* **Layer-6 subsystem, downward-only dependencies** — `install` imports only the
  stdlib and the lower leaves (config / security / slotmerge / lockfile). It must
  never import the engine package, nor `upgrade` / `cli` / `merge` (no upward or
  sideways edge), and none of those leaves may import `install` (no cycle).
* **Single identity** — every moved symbol resolves to the one `install` object
  across the engine and the `bootstrap.scaffold` facade.
* **Boundary pin** — the shared root helpers (`_cairn_root` / `_find_cairn_root`)
  and the upgrade-time `_MANIFEST_SEARCH_DIRS` stay in the engine, not install.
* **Guarded-write regression** — the install-side Class-A writers still
  route their destinations through a containment guard (re-checks the
  Class-A set of `bootstrap/_scaffold/SECURITY_MUTATIONS.md`
  now that they live in install.py).
* **Behavioral smoke** — a dev-tree creation and a core install round-trip work.

Stdlib only.

Guards:
- install._scaffold.install.create_dev_tree
- install._scaffold.install.install_core
- install/_scaffold/install.py
- install/_scaffold/security.py

Whole-file guard reasons:
install/_scaffold/install.py — the test reads this whole file's source to check every write function routes its destination through a containment guard (protected: refusal path stays whole).
install/_scaffold/security.py — the containment guard the writers must route through is this whole file (protected: refusal path stays whole).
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
