"""Tests for adopter licensing compliance.

* every shipped ``templates/**/*.py`` manifest source carries the
  SPDX/copyright header within its first 3 lines (after any shebang);
  every self-hosted twin under ``scripts/``/``tools/`` carries the identical
  header AND stays byte-identical to its ``templates/`` source, so a header
  applied to one side of a pair cannot silently diverge them.
* the notice installs to a scratch target, is recorded in the lockfile
  ``files[]``, and appears in ``--manifest``.

Guards:
- install._scaffold.install.install_manifest
- install._scaffold.install.write_install_lockfile
- install._scaffold.install.install_core
- install._scaffold.install._install_one
- install._scaffold.install._lock_file_list
- install._scaffold.cli.main
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- templates/core/NOTICE.md

Whole-file guard reasons:
templates/core/NOTICE.md — the test verifies the licensing notice as an installed artifact.

Not guarded, by design: the SPDX-header and twin-parity tests read every
`templates/**/*.py` manifest source and every `dev/tools/` twin. A folder entry
does not select on a Python edit and listing each file would only mirror the
manifest, so an edit to one of those files does not rerun this test.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_notice_install.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from install.scaffold import install_manifest, main  # noqa: E402
from install._scaffold.lockfile import read_lockfile  # noqa: E402

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))

_HEADER_TOKEN = "SPDX-License-Identifier: MIT"

# Cairn's own tools that never ship: release certification, the Consumer
# and the test-VM tool (tests/check_cairn.py keeps the same three).
_OWN_ONLY_SCRIPTS = (
    "dev/tools/consumer.py",
    "dev/tools/graph_release.py",
    "dev/tools/vm.py",
)


def _manifest_py_sources() -> list[str]:
    """Every ``templates/**/*.py`` manifest source, as a repo-relative path."""
    rows = install_manifest(modules=None)
    return sorted(
        f"templates/{src}" for src, _dst, _verbatim in rows if src.endswith(".py")
    )


def _self_hosted_twins() -> list[tuple[str, str]]:
    """``(destination, templates_source)`` pairs for every ``dev/tools/`` file
    this repo's own self-hosted tree carries that mirrors a manifest source
    byte-for-byte."""
    rows = install_manifest(modules=None)
    by_dest = {dst: src for src, dst, _verbatim in rows if src.endswith(".py")}
    twins = []
    for path in (CAIRN_ROOT / "dev" / "tools").rglob("*.py"):
        dst = path.relative_to(CAIRN_ROOT).as_posix()
        src = by_dest.get(dst)
        if src is not None and (CAIRN_ROOT / "templates" / src).is_file():
            twins.append((dst, f"templates/{src}"))
    return sorted(twins)


# A copy of a template carries no pin of its own; this test holds it. These
# run on every commit or in the signing ceremony, so they must be found.
_REQUIRED_TWINS = (
    "dev/tools/claim_check.py",
    "dev/tools/intent.py",
    "dev/tools/_intent/hooks.py",
    "dev/tools/session.py",
    "dev/tools/git_read.py",
    "dev/tools/verify_stems.py",
)


def _has_header(path: Path) -> bool:
    with path.open(encoding="utf-8") as fh:
        head = [next(fh, "") for _ in range(4)]
    return any(_HEADER_TOKEN in line for line in head)


def test_every_template_py_source_carries_spdx_header():
    missing = [
        src for src in _manifest_py_sources()
        if not _has_header(CAIRN_ROOT / src)
    ]
    assert not missing, "missing SPDX header:\n" + "\n".join(missing)


def test_every_self_hosted_twin_stays_byte_identical_to_its_source():
    """A header applied to one side of a twin pair but not the other (or applied differently)
    would silently diverge Cairn's own self-hosted tree from what
    ``install.py``'s divergence/base-hash check expects."""
    twins = _self_hosted_twins()
    found = {dst for dst, _src in twins}
    assert twins, "no self-hosted twins found; the search folder is wrong"
    assert not [name for name in _REQUIRED_TWINS if name not in found], found
    mismatches = []
    for dst, src in twins:
        dst_bytes = (CAIRN_ROOT / dst).read_bytes()
        src_bytes = (CAIRN_ROOT / src).read_bytes()
        if dst_bytes != src_bytes:
            mismatches.append(f"{dst} != {src}")
    assert not mismatches, "twin parity broken:\n" + "\n".join(mismatches)


def test_own_only_dev_scripts_are_not_shipped():
    """Sanity guard on the population split: these files must have zero
    manifest rows, or they aren't
    actually 'own-only' and belong in the propagating-set tests above."""
    rows = install_manifest(modules=None)
    shipped_dsts = {dst for _src, dst, _verbatim in rows}
    shipped = [rel for rel in _OWN_ONLY_SCRIPTS if rel in shipped_dsts]
    assert not shipped, f"expected these to be unshipped, but found in manifest: {shipped}"


# --- The NOTICE.md install path ------------------------------------------------


def test_notice_is_a_core_mapping():
    """NOTICE.md installs unconditionally, like AGENTS.md -- no module
    selection should be able to skip it."""
    rows = install_manifest(modules=None)
    notice_rows = [row for row in rows if row[1] == "NOTICE.md"]
    assert notice_rows == [("core/NOTICE.md", "NOTICE.md", False)]


@pytest.fixture
def _scratch_install(tmp_path: Path) -> Path:
    cfg = tmp_path / "profile.yml"
    cfg.write_text(
        "project_name: NoticeTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    rc = main([
        "--config", str(cfg), "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])
    assert rc == 0
    return tmp_path


def test_notice_installs_to_a_scratch_target(_scratch_install: Path):
    installed = _scratch_install / "NOTICE.md"
    assert installed.is_file()
    assert installed.read_text(encoding="utf-8") == (
        (CAIRN_ROOT / "templates" / "core" / "NOTICE.md").read_text(encoding="utf-8")
    )


def test_notice_is_recorded_in_the_lockfile(_scratch_install: Path):
    lock = read_lockfile(_scratch_install)
    assert lock is not None
    notice_recs = [rec for rec in lock["files"] if rec["dst"] == "NOTICE.md"]
    assert len(notice_recs) == 1, "expected exactly one NOTICE.md lockfile record"
    assert notice_recs[0]["src"] == "core/NOTICE.md"
    assert notice_recs[0]["hash"].startswith("sha256:")
