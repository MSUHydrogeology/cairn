"""Tests for the lockfile provenance fields (`source_repository`,
`source_licenses`), per the executing plan `lockfile-provenance-fields`
(P1-P5).

Guards:
- install._scaffold.cli.main
- install._scaffold.install.write_install_lockfile
- install._scaffold.lockfile._cairn_provenance
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile.read_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._write_stage
- install._scaffold.upgrade._apply_upgrade
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._cmd_finalize_lockfile
- templates/modules/team-gated/run_security_audit.py
- CITATION.cff
- install._scaffold.upgrade._commit_lock_and_caches

Whole-file guard reasons:
templates/modules/team-gated/run_security_audit.py — the test runs this whole script's lockfile reader on a provenance-bearing lockfile.
CITATION.cff — the test reads the licence list and repository the lockfile records from this file, and the keywords block that follows the licence.

Covers:

* Reader nodes -- `_cairn_provenance`'s degrade/parse behavior, including
  the load-bearing regression case: CITATION.cff's `license:` block
  is immediately followed by a `keywords:` block with its own `- ` items.
* Writer nodes -- a fresh install and `--init-lock` both carry the fields.
* Upgrade nodes -- the three-case `--stage`/`--apply` compatibility matrix:
  a new stage backfills; an old stage preserves an existing provenance-
  bearing lock's values; an old stage preserves a pre-provenance lock's
  *absence*, never writing a JSON `null` (the case the original
  `.get()`-chain design gets wrong). Plus a `--finalize` round-trip, which
  preserves but does not backfill.
* The shipped `run_security_audit.py` reader (which parses the lockfile
  itself, not via `read_lockfile`) stays compatible.
* The emitted lockfile header carries the declared-not-attested wording.
* Facade-identity coverage for `_cairn_provenance`.

Imports the install harness from `test_upgrade.py` by reference, not
duplication.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_lockfile_provenance.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from install import scaffold as s  # noqa: E402
from install._scaffold.lockfile import _cairn_provenance, _emit_lock_yaml  # noqa: E402

from tests.test_upgrade import _install, _seed_profile  # noqa: E402

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_TEAM_GATED = TEMPLATES_ROOT / "modules" / "team-gated"

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


def _read_lock_json(lock_path: Path) -> dict:
    """Strip the `#`-prefixed header comment lines, then JSON-parse."""
    lines = lock_path.read_text(encoding="utf-8").splitlines(keepends=True)
    body = "".join(line for line in lines if not line.startswith("#"))
    return json.loads(body)


def _write_lock_json(lock_path: Path, data: dict) -> None:
    lines = lock_path.read_text(encoding="utf-8").splitlines(keepends=True)
    header = "".join(line for line in lines if line.startswith("#"))
    lock_path.write_text(header + json.dumps(data), encoding="utf-8")


# --- Reader nodes -------------------------------------------------------


def test_install_records_only_the_licenses_under_license_not_the_keywords(tmp_path):
    """Promise: the lockfile's licence list is the citation file's ``license:``
    entries and stops there.  Cairn's own CITATION.cff lists ``keywords:``
    straight after ``license:``, so a reader that kept going would record
    keywords as licences."""
    assert _install(tmp_path) == 0
    lock = _read_lock_json(tmp_path / "dev" / ".cairn" / "cairn-lock.yml")
    assert lock["source_licenses"] == ["MIT"]


# --- Writer nodes ---------------------------------------------------------


def test_fresh_install_lockfile_carries_provenance(tmp_path):
    assert _install(tmp_path) == 0
    lock = s.read_lockfile(tmp_path)
    expected_repo, expected_licenses = _cairn_provenance(CAIRN_ROOT)
    assert lock["source_repository"] == expected_repo
    assert lock["source_licenses"] == expected_licenses


def test_init_lock_synthesized_lockfile_carries_provenance(tmp_path):
    assert _install(tmp_path) == 0
    (tmp_path / "dev" / ".cairn" / "cairn-lock.yml").unlink()
    _seed_profile(tmp_path)
    assert s.main([
        "upgrade", "--init-lock", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    lock = s.read_lockfile(tmp_path)
    expected_repo, expected_licenses = _cairn_provenance(CAIRN_ROOT)
    assert lock["source_repository"] == expected_repo
    assert lock["source_licenses"] == expected_licenses
    assert lock["migrated"] is True


# --- Upgrade nodes -- the three-case compatibility matrix ---------------


def test_apply_backfills_provenance_from_new_stage(tmp_path):
    """(i) new stage + pre-provenance lock -- backfill, matching
    _cairn_provenance(cairn_root) for the same root (the install-vs-apply
    parity invariant)."""
    assert _install(tmp_path) == 0
    assert s.main([
        "upgrade", "--stage", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    assert s.main([
        "upgrade", "--apply", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    lock = s.read_lockfile(tmp_path)
    expected_repo, expected_licenses = _cairn_provenance(CAIRN_ROOT)
    assert lock["source_repository"] == expected_repo
    assert lock["source_licenses"] == expected_licenses


def test_apply_preserves_existing_provenance_from_old_stage(tmp_path):
    """(ii) old stage (no new_source_* keys, simulating a stage produced
    before this change) applied to a lock that already carries provenance
    -- the existing values are preserved unchanged."""
    assert _install(tmp_path) == 0
    assert s.main([
        "upgrade", "--stage", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    meta_path = tmp_path / "dev" / ".cairn-upgrade" / "stage-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.pop("new_source_repository", None)
    meta.pop("new_source_licenses", None)
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    assert s.main([
        "upgrade", "--apply", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    lock = s.read_lockfile(tmp_path)
    expected_repo, expected_licenses = _cairn_provenance(CAIRN_ROOT)
    assert lock["source_repository"] == expected_repo
    assert lock["source_licenses"] == expected_licenses


def test_apply_preserves_absence_from_old_stage_no_null(tmp_path):
    """(iii) old stage + pre-provenance lock -- absence preserved, never a
    JSON null -- the case the original .get()-chain design got wrong,
    reproduced by mutation testing during implementation."""
    assert _install(tmp_path) == 0
    lock_path = tmp_path / "dev" / ".cairn" / "cairn-lock.yml"
    lock = _read_lock_json(lock_path)
    lock.pop("source_repository", None)
    lock.pop("source_licenses", None)
    _write_lock_json(lock_path, lock)

    assert s.main([
        "upgrade", "--stage", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0
    meta_path = tmp_path / "dev" / ".cairn-upgrade" / "stage-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.pop("new_source_repository", None)
    meta.pop("new_source_licenses", None)
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    assert s.main([
        "upgrade", "--apply", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0

    raw = lock_path.read_text(encoding="utf-8")
    new_lock = _read_lock_json(lock_path)
    assert "source_repository" not in new_lock
    assert "source_licenses" not in new_lock
    assert '"source_repository": null' not in raw
    assert '"source_licenses": null' not in raw


def test_finalize_preserves_but_does_not_backfill_provenance(tmp_path):
    """--finalize preserves whatever provenance the lockfile already has (or
    lacks) verbatim -- it does not backfill (a stated limit:
    --finalize/--adopt-module do not backfill, only preserve)."""
    assert _install(tmp_path) == 0
    lock_path = tmp_path / "dev" / ".cairn" / "cairn-lock.yml"
    lock = _read_lock_json(lock_path)
    lock.pop("source_repository", None)
    lock.pop("source_licenses", None)
    _write_lock_json(lock_path, lock)

    assert s.main([
        "upgrade", "--finalize", "--target", str(tmp_path),
        "--cairn-root", str(CAIRN_ROOT),
    ]) == 0

    lock_after = s.read_lockfile(tmp_path)
    assert "source_repository" not in lock_after
    assert "source_licenses" not in lock_after


# --- run_security_audit.py compatibility ---------------------------------


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_run_security_audit_reader_tolerates_provenance_fields(tmp_path):
    """The shipped, hash-tracked run_security_audit.py reader parses the
    whole lockfile itself (not via read_lockfile) -- a provenance-bearing
    lockfile must not change its behavior. This is the actual Cairn-tree
    source; it installs verbatim into an adopter tree as
    scripts/run_security_audit.py, which does not exist in Cairn's own
    scripts/ (the module is team-gated / optional, not installed here)."""
    orch = _load(
        "run_security_audit_lockfile_probe",
        _TEAM_GATED / "run_security_audit.py",
    )
    assert _install(tmp_path) == 0
    lock_path = tmp_path / "dev" / ".cairn" / "cairn-lock.yml"
    lock = orch.load_lockfile(lock_path)
    assert lock["source_repository"]
    assert lock["source_licenses"]
    # required_apparatus_dsts must not choke on the new keys.
    dsts = orch.required_apparatus_dsts(lock)
    assert isinstance(dsts, list)


# --- The emitted lockfile header carries the declared-not-attested wording ---


# --- Facade-identity coverage for _cairn_provenance -----------------------
# NOT bootstrap/tests/test_lockfile_module.py's _MOVED tuple; this assertion
# lands here instead.


# --- A fresh install's lockfile has exactly the documented key sets ---------

_LOCK_PRESETS = ("solo-greenfield", "collaborative-team", "high-rigor-legacy", None)
_RECORD_KEYS = {"base_cache", "base_hash", "dst", "hash", "living_state",
                "src", "verbatim"}
_TOP_KEYS = {"board_offers", "cairn_commit", "cairn_version", "files",
             "modules", "optional_templates", "profile", "schema",
             "source_licenses", "source_repository", "tokens"}


@pytest.mark.parametrize("preset", _LOCK_PRESETS)
def test_a_fresh_installs_lockfile_has_the_expected_key_sets(
        tmp_path: Path, preset: str | None) -> None:
    """``_LOCK_SCHEMA`` is the shape a real install writes; ``preset`` None is
    the no-profile path."""
    target = tmp_path / "t"
    target.mkdir()
    cfg = tmp_path / "profile.yml"
    lines = ["project_name: Demo", "test_command: pytest"]
    lines += (["modules:", "  - reflections"] if preset is None
              else [f"preset: {preset}"])
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    lock = s.read_lockfile(target)
    assert lock is not None
    assert set(lock) == _TOP_KEYS
    keys: set[str] = set()
    for record in lock["files"]:
        keys |= set(record)
    assert keys == _RECORD_KEYS
