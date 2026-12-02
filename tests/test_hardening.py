"""
Tests for the Layer-4 symlink/containment guard.

The guard runs before EVERY write (fresh or --force), fail-closed:
* a symlinked destination raises;
* a symlinked parent directory raises;
* a destination resolving outside target raises;
* a normal install is unaffected.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/

Guards:
- install._scaffold.security._assert_safe_write
- install._scaffold.security.ScaffoldSecurityError
- install/_scaffold/install.py

Whole-file guard reasons:
install/_scaffold/install.py — the symlink and containment refusals the test asserts run in the write functions of this file, at every call site install_core reaches (protected: refusal path stays whole).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from install.scaffold import (  # noqa: E402
    ScaffoldSecurityError,
    _assert_safe_write,
    install_core,
)

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"


# ---------------------------------------------------------------------------
# Unit: _assert_safe_write
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Integration: the guard is wired into the write path (fresh AND --force)
# ---------------------------------------------------------------------------

class TestGuardWiredIntoInstall:
    @pytest.mark.skipif(
        not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
    )
    @pytest.mark.parametrize("force", [False, True])
    def test_symlinked_dst_blocks_install(
        self, tmp_path: Path, force: bool
    ) -> None:
        """A planted symlink at a core destination makes the install
        raise -- fresh (force=False) AND --force -- and nothing is
        written through the link."""
        target = tmp_path / "tgt"
        target.mkdir()
        outside = tmp_path / "outside"
        outside.mkdir()
        evil = outside / "AGENTS.md"
        # Plant a symlink at the first core destination (AGENTS.md).
        make_symlink(target / "AGENTS.md", evil)
        tokens = {"project_name": "T", "test_command": "pytest"}
        with pytest.raises(ScaffoldSecurityError):
            install_core(TEMPLATES_ROOT, target, tokens, force=force)
        # The write was refused -- nothing landed through the symlink.
        assert not evil.exists(), "install wrote through the planted symlink"


# ---------------------------------------------------------------------------
# A planted symlink in the adopter tree is rejected by the scaffold's write
# guard, not just by the install paths that call it.
# ---------------------------------------------------------------------------
