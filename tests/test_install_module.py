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


# ---------------------------------------------------------------------------
# cairn:if stripping through install
# ---------------------------------------------------------------------------
