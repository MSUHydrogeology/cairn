"""Fork-advisory semantics -- the comparison bytes come from the caller, never
from the tree being checked (plan ``fork-advisory-semantics``).

The detector under test is ``install/_scaffold/lockfile.py``'s
``forked_facade_findings`` / ``format_forked_facade_warning`` pair plus its two
callers (``install/verify_integrity.py`` and ``cmd_upgrade``). Before this
plan its fork test was ``hash != base_hash`` -- **both operands are fields the
tree under check writes into its own lockfile**, so a target-controlled lockfile
could suppress (or manufacture) a finding. The invariant this module exists to
pin is one sentence:

    The artifact under verification must not supply the material used to
    verify it.

Guards:
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.lockfile.forked_facade_findings
- install._scaffold.lockfile.format_forked_facade_warning
- install._scaffold.install.trusted_upstream
- install.verify_integrity.verify
- install._scaffold.lockfile._facade_engine_dir
- install._scaffold.upgrade._contained_lockfile_path
- install._scaffold.upgrade._check_lockfile_paths
- install._scaffold.upgrade._lockfile_refusal
- templates/modules/team-gated/intent.py

Whole-file guard reasons:
templates/modules/team-gated/intent.py — document

Layout
------

* **The fixture matrix** (:data:`MATRIX` + :func:`build_case`) builds a
  throwaway *target* tree (facade, optional engine package, lockfile record)
  **and** an independently-parameterised throwaway *trusted-templates* tree.
  The two are separate roots on purpose: nothing the target writes can reach
  the trusted side.
* **The golden oracle** (:data:`PRE_CHANGE_FINDINGS`) is a committed
  literal -- the finding set the **pre-change** detector produced over every
  matrix row, generated once by running the engine at the named commit in a
  throwaway ``git worktree`` (see :data:`PRE_CHANGE_ORACLE_COMMIT`) and pasted
  in. It is **never** computed at test time and never derived from
  ``forked_facade_findings``: an oracle computed by the code under test agrees
  with that code by construction, however wrong the code is.
* **Nodes.** Node numbering follows the plan's node table. Nodes that assert
  *post-change* behaviour carry a ``FLIPS AT`` marker naming the chunk whose
  commit turns them green; every node names the perturbation that makes it red.

Engine imports are **function-local** throughout. That is not style: the oracle
generator loads this module under the *pre-change* engine, where
``UpstreamSource`` and ``trusted_upstream`` do not exist yet, so a module-level
import of either would make the oracle ungeneratable from the commit it must
come from.

Stdlib only.
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import sys
from pathlib import Path
from typing import Any, NamedTuple

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))
if str(CAIRN_ROOT) not in sys.path:
    sys.path.insert(0, str(CAIRN_ROOT))

TEMPLATES_ROOT = CAIRN_ROOT / "templates"

#: The commit whose engine produced :data:`PRE_CHANGE_FINDINGS`. It predates
#: every engine edit this plan makes, so code at that commit cannot have been
#: influenced by edits that did not exist yet. Regenerating the oracle from the
#: working tree is a review finding -- the working tree is what later chunks
#: change.
PRE_CHANGE_ORACLE_COMMIT = "79df5e5"

DEFAULT_DST = "tools/intent.py"
TRUSTED_SRC = "core/tools/intent.py"
DECOY_SRC = "core/tools/decoy.py"

UPSTREAM_BODY = b'#!/usr/bin/env python3\n"""cairn facade launcher (upstream template)."""\n'
FORKED_BODY = b'#!/usr/bin/env python3\n"""cairn facade launcher (adopter fork)."""\n'


class Case(NamedTuple):
    """One built matrix row: an independently-parameterised target tree and
    trusted-templates tree, plus the lockfile the target claims."""

    name: str
    root: Path
    target: Path
    lock: dict[str, Any]
    templates_root: Path
    src_for_dst: dict[str, str]
    ref: str | None


def _sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def build_case(
    root: Path,
    name: str,
    *,
    dst: str = DEFAULT_DST,
    disk_body: bytes | None = FORKED_BODY,
    template_body: bytes | None = UPSTREAM_BODY,
    engine: str = "populated",          # populated | empty | absent
    verbatim: bool = True,
    hash_mode: str = "disk",            # disk | trusted | stale | absent
    base_mode: str = "distinct",        # distinct | equal | absent
    lock_src: str | None = "trusted",   # "trusted" | a literal | None (omit)
    source_shape: str = "regular",      # regular|absent|symlink|symlinked-parent|absolute|dotdot
    dest_shape: str = "regular",        # regular|absent|dir|symlink|symlinked-parent|absolute|dotdot
    mapped: bool = True,
    acknowledged: bool = False,
    lock_version: str | None = "9.9.9",
    upstream_ref: str | None = "9.9.9",
    decoy: bool = False,
    planted: bool = False,
) -> Case:
    """Build one matrix row under *root*.

    The escape shapes (``symlink`` / ``symlinked-parent`` / ``absolute`` /
    ``dotdot``) plant a **canary** outside the root they escape from, and the
    canary's bytes are chosen so that an *unguarded* read would make the
    detector **suppress** the finding:

    * a source-side escape canary carries the **on-disk facade** bytes, so
      reading it would compare equal and drop the note;
    * a destination-side escape canary carries the **upstream template** bytes,
      with the same consequence.

    That is what makes nodes 3 and 13 discriminating: deleting a containment
    guard causes a wrong *suppression*, not merely a lost message.
    """
    root = Path(root).resolve()
    target = root / "repo"
    templates_root = root / "upstream" / "templates"
    outside = root / "outside"
    for d in (target, templates_root, outside):
        d.mkdir(parents=True, exist_ok=True)

    # ---- source side (the trusted templates tree) ------------------------
    src_canary = disk_body if disk_body is not None else b""
    src_rel = TRUSTED_SRC
    if source_shape == "regular":
        if template_body is not None:
            _write(templates_root / src_rel, template_body)
    elif source_shape == "absent":
        pass
    elif source_shape == "symlink":
        _write(outside / "src_canary.py", src_canary)
        link = templates_root / src_rel
        link.parent.mkdir(parents=True, exist_ok=True)
        make_symlink(link, outside / "src_canary.py")
    elif source_shape == "symlinked-parent":
        src_rel = "linked/intent.py"
        _write(outside / "stree" / "intent.py", src_canary)
        make_symlink(templates_root / "linked", outside / "stree", target_is_directory=True)
    elif source_shape == "absolute":
        _write(outside / "sabs" / "intent.py", src_canary)
        src_rel = (outside / "sabs" / "intent.py").as_posix()
    elif source_shape == "dotdot":
        _write(outside / "sdd" / "intent.py", src_canary)
        src_rel = "../../outside/sdd/intent.py"
    else:  # pragma: no cover - fixture programming error
        raise ValueError(f"unknown source_shape {source_shape!r}")

    # ---- destination side (the target tree under check) ------------------
    dst_canary = template_body if template_body is not None else b""
    dst_rel = dst
    if dest_shape == "regular":
        if disk_body is not None:
            _write(target / dst_rel, disk_body)
    elif dest_shape == "absent":
        pass
    elif dest_shape == "dir":
        (target / dst_rel).mkdir(parents=True, exist_ok=True)
    elif dest_shape == "symlink":
        _write(outside / "dst_canary.py", dst_canary)
        link = target / dst_rel
        link.parent.mkdir(parents=True, exist_ok=True)
        make_symlink(link, outside / "dst_canary.py")
    elif dest_shape == "symlinked-parent":
        dst_rel = "linkdir/intent.py"
        _write(outside / "dtree" / "intent.py", dst_canary)
        make_symlink(target / "linkdir", outside / "dtree", target_is_directory=True)
    elif dest_shape == "absolute":
        _write(outside / "dabs" / "intent.py", dst_canary)
        dst_rel = (outside / "dabs" / "intent.py").as_posix()
    elif dest_shape == "dotdot":
        _write(outside / "ddd" / "intent.py", dst_canary)
        dst_rel = "../outside/ddd/intent.py"
    else:  # pragma: no cover - fixture programming error
        raise ValueError(f"unknown dest_shape {dest_shape!r}")

    # ---- the engine package beside the facade ----------------------------
    # Planted for **every** `dst`, including a non-``.py`` one, and that is
    # load-bearing rather than tidy. `_facade_engine_dir` derives the engine
    # directory the same way for any name (`<dir>/_<stem>`) and only the
    # ``.py`` suffix check stops it; if the fixture withheld the directory for
    # a non-``.py`` `dst`, that row's "no finding" would be decided by the
    # *fixture* -- the engine-directory gate would drop the record whether or
    # not the suffix check existed -- and node 6's non-``.py`` row would stay
    # green under the mutation it exists to catch. Measured 2026-08-04 on
    # CPython 3.13.13, over isolated copies of `bootstrap/`: against this file
    # as it stood *before* node 6's fixture guard was added, withholding the
    # directory and deleting the suffix check left all four node-6 rows
    # passing; with the directory planted, that same deletion reddens the
    # non-``.py`` row on node 6's verdict assertion. Node 6 now asserts this
    # directory itself, so withholding it reddens that node directly.
    if engine != "absent":
        p = Path(dst_rel)
        eng = target / p.with_name("_" + p.stem)
        eng.mkdir(parents=True, exist_ok=True)
        if engine == "populated":
            (eng / "__init__.py").write_bytes(b"")

    # ---- the lockfile record the target claims ---------------------------
    if hash_mode == "disk":
        h: str | None = _sha(disk_body if disk_body is not None else b"")
    elif hash_mode == "trusted":
        h = _sha(template_body if template_body is not None else b"")
    elif hash_mode == "stale":
        h = _sha(b"a stale recorded body\n")
    elif hash_mode == "absent":
        h = None
    else:  # pragma: no cover - fixture programming error
        raise ValueError(f"unknown hash_mode {hash_mode!r}")

    if base_mode == "distinct":
        base: str | None = "sha256:" + "a" * 64
    elif base_mode == "equal":
        base = h
    elif base_mode == "absent":
        base = None
    else:  # pragma: no cover - fixture programming error
        raise ValueError(f"unknown base_mode {base_mode!r}")

    rec: dict[str, Any] = {"dst": dst_rel, "verbatim": verbatim}
    if h is not None:
        rec["hash"] = h
    if base is not None:
        rec["base_hash"] = base
    if lock_src == "trusted":
        rec["src"] = src_rel
    elif lock_src is not None:
        rec["src"] = lock_src
    if acknowledged:
        rec["fork_acknowledged"] = True

    if decoy:
        # A file that legitimately lives *inside* the trusted templates tree
        # whose bytes equal the target's forked facade. The target relabels its
        # own record to point at it. Resolving the template through rec["src"]
        # would compare equal and suppress; resolving through the trusted map
        # reads the real template and retains the finding.
        _write(templates_root / DECOY_SRC,
               disk_body if disk_body is not None else b"")
        rec["src"] = DECOY_SRC
    if planted:
        # The target carries its own templates directory holding a lookalike
        # and re-points its record at it with a `..` escape.
        _write(target / "templates" / "lookalike.py",
               disk_body if disk_body is not None else b"")
        rec["src"] = "../../repo/templates/lookalike.py"

    lock: dict[str, Any] = {"schema": 1, "files": [rec]}
    if lock_version is not None:
        lock["cairn_version"] = lock_version

    src_for_dst = {"AGENTS.md": "core/AGENTS.md"}
    if mapped:
        src_for_dst[dst_rel] = src_rel

    return Case(name, root, target, lock, templates_root, src_for_dst,
                upstream_ref)


#: The matrix. Every row is built into its own throwaway root.
MATRIX: tuple[tuple[str, dict[str, Any]], ...] = (
    # --- the headline regression: today's two live false notes -------------
    ("clean-identical", dict(disk_body=UPSTREAM_BODY)),
    ("forked-differs", dict()),
    # --- source-version skew (annotation, never a new finding) -------------
    ("skew-identical", dict(disk_body=UPSTREAM_BODY, lock_version="0.1.0")),
    ("skew-differs", dict(lock_version="0.1.0")),
    # --- unsafe SOURCE shapes: comparison refused, finding retained --------
    ("src-absolute", dict(source_shape="absolute")),
    ("src-dotdot", dict(source_shape="dotdot")),
    ("src-symlink", dict(source_shape="symlink")),
    ("src-symlinked-parent", dict(source_shape="symlinked-parent")),
    # --- no trusted row / no source file: unconfirmed, retained ------------
    ("dst-unmapped", dict(mapped=False)),
    ("src-missing", dict(source_shape="absent")),
    # --- target-supplied lookalike / relabelled src ------------------------
    ("relabelled-planted", dict(planted=True)),
    ("relabelled-decoy", dict(decoy=True)),
    ("relabelled-clean", dict(disk_body=UPSTREAM_BODY, decoy=True)),
    # --- the candidate gate (both layouts) --------------------------------
    ("engine-absent", dict(engine="absent")),
    ("engine-empty", dict(engine="empty")),
    ("non-py-dst", dict(dst="tools/notes.txt")),
    ("non-verbatim", dict(verbatim=False)),
    ("base-equal", dict(base_mode="equal")),
    ("base-absent", dict(base_mode="absent")),
    ("hash-absent", dict(hash_mode="absent")),
    # --- the operand: a recorded hash must never decide the verdict --------
    ("hash-equals-trusted", dict(hash_mode="trusted")),
    ("hash-stale", dict(hash_mode="stale")),
    # --- unsafe DESTINATION shapes ----------------------------------------
    ("dst-missing", dict(dest_shape="absent")),
    ("dst-is-dir", dict(dest_shape="dir")),
    ("dst-absolute", dict(dest_shape="absolute")),
    ("dst-dotdot", dict(dest_shape="dotdot")),
    ("dst-symlink", dict(dest_shape="symlink")),
    ("dst-symlinked-parent", dict(dest_shape="symlinked-parent")),
    # --- the verify-time opt-out ------------------------------------------
    ("acknowledged-identical",
     dict(disk_body=UPSTREAM_BODY, acknowledged=True)),
    ("acknowledged-differs", dict(acknowledged=True)),
)

MATRIX_NAMES = tuple(name for name, _ in MATRIX)


def build_matrix(root: Path) -> list[Case]:
    """Build every matrix row under its own sub-root of *root*."""
    return [build_case(root / name, name, **kw) for name, kw in MATRIX]


def project(findings: list[dict[str, Any]], root: Path) -> list[dict[str, Any]]:
    """The oracle-comparable projection of a finding list.

    Only the three fields the **pre-change** detector produced survive, and any
    absolute path is rewritten to ``<ROOT>/...`` so the committed literal does
    not embed a per-run temporary directory.
    """
    root_s = str(Path(root).resolve())
    out = [
        {
            "dst": str(f["dst"]).replace(root_s, "<ROOT>"),
            "engine": str(f["engine"]).replace(root_s, "<ROOT>"),
            "acknowledged": bool(f["acknowledged"]),
        }
        for f in findings
    ]
    return sorted(out, key=lambda d: (d["dst"], d["engine"]))


# ---------------------------------------------------------------------------
# Golden oracle -- COMMITTED LITERAL, generated at PRE_CHANGE_ORACLE_COMMIT
# in a throwaway `git worktree` under the canonical interpreter (3.13.13).
# Do not regenerate from the working tree; do not compute at test time.
# ---------------------------------------------------------------------------
PRE_CHANGE_FINDINGS: dict[str, list[dict[str, Any]]] = {
    "acknowledged-differs": [
        {"acknowledged": True, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "acknowledged-identical": [
        {"acknowledged": True, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "base-absent": [],
    "base-equal": [],
    "clean-identical": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "dst-absolute": [
        {"acknowledged": False, "dst": "<ROOT>/outside/dabs/intent.py",
         "engine": "<ROOT>/outside/dabs/_intent"},
    ],
    "dst-dotdot": [
        {"acknowledged": False, "dst": "../outside/ddd/intent.py",
         "engine": "../outside/ddd/_intent"},
    ],
    "dst-is-dir": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "dst-missing": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "dst-symlink": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "dst-symlinked-parent": [
        {"acknowledged": False, "dst": "linkdir/intent.py",
         "engine": "linkdir/_intent"},
    ],
    "dst-unmapped": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "engine-absent": [],
    "engine-empty": [],
    "forked-differs": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "hash-absent": [],
    "hash-equals-trusted": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "hash-stale": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "non-py-dst": [],
    "non-verbatim": [],
    "relabelled-clean": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "relabelled-decoy": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "relabelled-planted": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "skew-differs": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "skew-identical": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "src-absolute": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "src-dotdot": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "src-missing": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "src-symlink": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
    "src-symlinked-parent": [
        {"acknowledged": False, "dst": "tools/intent.py",
         "engine": "tools/_intent"},
    ],
}


def write_lockfile(target: Path, lock: dict[str, Any]) -> None:
    """Write *lock* where ``read_lockfile`` / ``verify_integrity`` find it."""
    p = target / "dev" / ".cairn" / "cairn-lock.yml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(lock), encoding="utf-8")


def findings_for(case: Case, *, upstream: bool = True) -> list[dict[str, Any]]:
    """Run the detector over *case*, with or without a trusted upstream."""
    from install._scaffold.lockfile import (  # noqa: PLC0415
        UpstreamSource,
        forked_facade_findings,
    )

    up = (UpstreamSource(case.templates_root, case.src_for_dst, case.ref)
          if upstream else None)
    return forked_facade_findings(case.target, case.lock, upstream=up)


def one(case: Case, *, upstream: bool = True) -> dict[str, Any]:
    """The single finding *case* must produce (fails loudly on 0 or >1)."""
    got = findings_for(case, upstream=upstream)
    assert len(got) == 1, f"{case.name}: expected exactly one finding, got {got}"
    return got[0]


# ---------------------------------------------------------------------------
# A REAL installed tree, used by the nodes that exercise the two callers end to
# end against Cairn's own trusted manifest (rather than a synthetic one).
# ---------------------------------------------------------------------------

def install_forked_target(
    target: Path, *, disk_body: bytes = FORKED_BODY, **record_overrides: Any,
) -> dict[str, Any]:
    """Install Cairn into *target*, then plant a forked ``dev/tools/intent.py``
    beside a populated ``dev/tools/_intent/`` and record it in the lockfile.

    ``dev/tools/intent.py`` is in ``install_manifest(modules=None)`` -- the **full
    published catalog** -- even though this install selects no modules, which is
    exactly the property ``trusted_upstream`` pins: the trusted map is not
    narrowed by anything the target says about itself.
    """
    from install.scaffold import (  # noqa: PLC0415
        _emit_lock_yaml,
        main,
        read_lockfile,
    )

    cfg = target / "profile.yml"
    cfg.write_text("project_name: FA\ntest_command: pytest\nmodules: []\n",
                   encoding="utf-8")
    assert main(["--config", str(cfg), "--target", str(target),
                 "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]) == 0
    lock = read_lockfile(target)
    _write(target / "dev" / "tools" / "intent.py", disk_body)
    _write(target / "dev" / "tools" / "_intent" / "__init__.py", b"")
    record: dict[str, Any] = {
        "dst": "dev/tools/intent.py", "verbatim": True,
        "hash": _sha(disk_body), "base_hash": "sha256:" + "a" * 64,
        "src": "modules/team-gated/intent.py",
    }
    record.update(record_overrides)
    lock["files"] = [r for r in lock["files"] if r.get("dst") != "dev/tools/intent.py"]
    lock["files"].append(record)
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        _emit_lock_yaml(lock), encoding="utf-8")
    return record


def relock(target: Path, **record_overrides: Any) -> None:
    """Rewrite the planted ``dev/tools/intent.py`` record in place (no re-install)."""
    from install.scaffold import _emit_lock_yaml, read_lockfile  # noqa: PLC0415

    lock = read_lockfile(target)
    for rec in lock["files"]:
        if rec.get("dst") == "dev/tools/intent.py":
            for key, value in record_overrides.items():
                if value is None:
                    rec.pop(key, None)
                else:
                    rec[key] = value
    (target / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        _emit_lock_yaml(lock), encoding="utf-8")


def upgrade_stderr(target: Path, capsys, *extra: str) -> tuple[int, str]:
    """Run ``cmd_upgrade`` against *target* and return ``(rc, stderr)``."""
    from install._scaffold.upgrade import cmd_upgrade  # noqa: PLC0415

    capsys.readouterr()
    rc = cmd_upgrade(["--target", str(target), "--cairn-root", str(CAIRN_ROOT),
                      *(extra or ("--plan",))])
    return rc, capsys.readouterr().err


@pytest.fixture
def advisory_findings(monkeypatch):
    from install import verify_integrity
    from install._scaffold import upgrade
    from install._scaffold.lockfile import format_forked_facade_warning

    findings = []

    def record(finding, *, at_upgrade):
        findings.append((at_upgrade, finding["kind"], finding["dst"], finding["engine"]))
        return format_forked_facade_warning(finding, at_upgrade=at_upgrade)

    monkeypatch.setattr(verify_integrity, "format_forked_facade_warning", record)
    monkeypatch.setattr(upgrade, "format_forked_facade_warning", record)
    return findings


# ===========================================================================
# Remediation text.
# ===========================================================================


# ===========================================================================
# Fork advisory engine.
# ===========================================================================


def test_node11_recorded_hash_never_decides_the_verdict(
        tmp_path, capsys, advisory_findings) -> None:
    """Node 11 -- the operand case. A record whose
    ``hash`` equals the trusted template's hash while the on-disk bytes differ
    still produces a finding -- at **both** callers. This is the proposal
    Response's Reproduction B, re-run against real code.

    Perturbation: suppress on ``rec["hash"] == sha256(trusted)``.
    """
    from install import verify_integrity  # noqa: PLC0415

    # (a) the detector directly, over the fixture matrix row.
    case = build_case(tmp_path / "n11", "n11", hash_mode="trusted")
    assert case.lock["files"][0]["hash"] == _sha(UPSTREAM_BODY)
    assert one(case)["kind"] == "differs-from-upstream"

    # (b) caller 1 -- verify_integrity, end to end, on a real installed tree.
    target = tmp_path / "vi"
    target.mkdir()
    template = (CAIRN_ROOT / "templates" / "modules" / "team-gated"
                / "intent.py").read_bytes()
    install_forked_target(target, hash=_sha(template))
    capsys.readouterr()
    verify_integrity.verify(target)
    assert "dev/tools/intent.py" in capsys.readouterr().err

    # (c) caller 2 -- cmd_upgrade, same record.
    rc, err = upgrade_stderr(target, capsys)
    assert rc == 0 and "dev/tools/intent.py" in err
    assert advisory_findings == [
        (False, "differs-from-upstream", "dev/tools/intent.py", "dev/tools/_intent"),
        (True, "differs-from-upstream", "dev/tools/intent.py", "dev/tools/_intent"),
    ]


# Declared exception (internal hook): Hook: forked_facade_findings called directly so a Path.read_bytes recorder can log reads; symlink and escape fixtures. No public route exposes the rea.
@pytest.mark.parametrize("shape", ["absolute", "dotdot", "symlink", "symlinked-parent"])
def test_node13_unsafe_destination_shapes_refuse_and_retain(
        tmp_path, monkeypatch, shape) -> None:
    """Four unsafe destination shapes: the
    destination-side read is **refused before a byte is read**, so no bytes from
    outside the two roots reach the comparison, and the finding is **retained**
    as ``unconfirmed``.

    Same fixture discipline as node 3 -- the canary planted outside ``target``
    is written byte-identical to the **trusted template**, so a read that
    followed the escape would compare equal and *suppress* the finding. Three
    things are asserted, not implied: retention (``one()`` demands exactly one
    surviving finding), refusal (the reason names *which* of the guard's checks
    fired, so the escape was stopped by the guard and not by luck), and
    containment (every byte read during the call came from inside ``target`` or
    the trusted templates root, and in particular the canary was never opened).

    The containment assertion is sound because the instrument is complete:
    ``Path.read_bytes`` is the **only** byte-reading call anywhere in
    ``forked_facade_findings`` or its nested ``_guarded_read`` -- checked
    against the function's own AST, not assumed -- so a read this recorder does
    not see is a read the function does not make.

    **Explicitly NOT claimed: that nothing outside ``target`` is touched.** The
    call reaches outside ``target`` on every one of the four shapes, by two
    measured channels, neither of which is a byte read:

    * the *candidate gate* runs ahead of every guard and joins
      ``target_root / engine_rel`` unchecked, so for ``absolute``, ``dotdot``
      and ``symlinked-parent`` it stats and globs an engine directory outside
      the target -- candidate **selection** is a residual, out of this
      plan's scope and recorded at the gate in ``lockfile.py``;
    * the guard itself must ``lstat`` what it is about to refuse, so for
      ``symlink`` and ``symlinked-parent`` it ``is_symlink``-stats the escape
      target before returning its refusal.

    What the guard bounds is the **comparison**: no bytes from outside the two
    roots can decide the verdict. That is the claim these assertions carry, and
    it is the claim the code supports.

    Perturbations -- **two, one per half**, both against the hazard rather than
    this node's own body, and both run:

    * *retention/refusal*: replace the destination-side ``_guarded_read`` call
      with a bare ``(target_root / dst_rel).read_bytes()``. The canary is read,
      the comparison comes out equal, the finding is suppressed, and ``one()``
      goes red on all four shapes.
    * *containment*: leave the guarded read in place and add an **unguarded**
      ``(target_root / dst_rel).read_bytes()`` ahead of it, so the escape
      happens while the verdict is unchanged. Retention, ``kind`` and
      ``reason`` all still pass; the two containment assertions below are the
      only thing that goes red. Without this second perturbation the
      containment half would be untested by the first.
    """
    case = build_case(tmp_path / f"n13-{shape}", "n13", dest_shape=shape)

    # The escape canary: the one file outside `target` carrying the *trusted
    # template's* bytes. Located before the recorder is installed, so this
    # lookup does not pollute the read log.
    canaries = [p for p in sorted((case.root / "outside").rglob("*.py"))
                if not p.is_symlink() and p.read_bytes() == UPSTREAM_BODY]
    assert len(canaries) == 1, (
        f"{shape}: the fixture must plant exactly one escape canary carrying "
        f"the trusted template's bytes; found {canaries}")
    canary = canaries[0].resolve()

    reads: list[Path] = []
    real_read_bytes = Path.read_bytes

    def _recording_read_bytes(self, *args, **kwargs):
        reads.append(Path(self))
        return real_read_bytes(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_bytes", _recording_read_bytes)
    try:
        got = one(case)
    finally:
        monkeypatch.undo()

    assert got["kind"] == "unconfirmed", got
    suspect = got["dst"]
    if shape == "symlink":
        suspect = str(case.target.resolve() / suspect)
    elif shape == "symlinked-parent":
        suspect = str((case.target.resolve() / suspect).parent)
    assert (got["reason"] or "").removesuffix(")").endswith(suspect), got

    roots = (case.target.resolve(), case.templates_root.resolve())
    resolved = {p.resolve() for p in reads}
    # Positive control on the instrument, so the two containment assertions
    # below cannot pass on an empty log. The source side is a regular file in
    # every one of these four rows, so its read always happens *before* the
    # destination guard refuses -- an empty log would mean the recorder, not
    # the code, stopped working. (Instrument-level, by design: the hazard
    # perturbations named above are what validate the claim.)
    assert (case.templates_root / TRUSTED_SRC).resolve() in resolved, (
        f"{shape}: the recorder logged no read of the trusted template "
        f"({len(reads)} read(s) seen) -- the containment assertions below "
        f"would be vacuous")
    for read_path, actual in zip(reads, (p.resolve() for p in reads)):
        assert any(actual.is_relative_to(r) for r in roots), (
            f"{shape}: a read escaped both roots: {read_path} -> {actual}")
    assert canary not in resolved, (
        f"{shape}: the escape canary was read -- its bytes equal the trusted "
        f"template, so the finding would have been suppressed: {canary}")


# ===========================================================================
# Trusted upstream resolution and its callers.
# ===========================================================================


def test_node10_the_two_callers_differ_on_the_opt_out_and_on_to_ref(
        tmp_path, capsys, advisory_findings) -> None:
    """``verify_integrity`` honours
    ``fork_acknowledged``; ``cmd_upgrade`` does **not** (upgrade is the active
    decision point, so the tree gets no suppression lever there); and
    ``--to <ref>`` yields ``unconfirmed`` because the templates for
    that ref are not on disk.

    Perturbation: make ``cmd_upgrade`` honour ``fork_acknowledged``.
    """
    from install import verify_integrity  # noqa: PLC0415
    from install._scaffold.upgrade import cmd_upgrade  # noqa: PLC0415

    target = tmp_path / "t"
    target.mkdir()
    install_forked_target(target, fork_acknowledged=True)

    capsys.readouterr()
    verify_integrity.verify(target)
    assert not advisory_findings
    assert "dev/tools/_intent" not in capsys.readouterr().err

    rc, err = upgrade_stderr(target, capsys)
    assert rc == 0 and "dev/tools/_intent" in err

    # --to <ref>: no trusted root for that ref -> unconfirmed, still reported.
    fake_root = tmp_path / "not-a-git-checkout"
    (fake_root / "templates").mkdir(parents=True)
    capsys.readouterr()
    rc = cmd_upgrade(["--target", str(target), "--cairn-root", str(fake_root),
                      "--to", "v0.0.1", "--plan"])
    err = capsys.readouterr().err
    assert rc == 1  # --to needs a git checkout; the advisory ran first
    assert "dev/tools/_intent" in err
    assert advisory_findings == [
        (True, "differs-from-upstream", "dev/tools/intent.py", "dev/tools/_intent"),
        (True, "unconfirmed", "dev/tools/intent.py", "dev/tools/_intent"),
    ]


@pytest.mark.parametrize("overrides", [
    {"hash": None},                                   # hash removed
    {"hash": "sha256:" + "b" * 64},                   # hash rewritten
    {"base_hash": "sha256:" + "c" * 64},              # base_hash rewritten
    {"src": "modules/default-on/lifecycle_metrics.py"},   # src relabelled
    {"src": "../../../../etc/hostname"},              # src escaping
    {"fork_acknowledged": True},                      # the opt-out
])
def test_node16_f5_parametric_no_lockfile_field_can_suppress_at_upgrade(
        tmp_path, capsys, overrides) -> None:
    """Node 16 -- the parametric operand case. On a record whose disk
    bytes differ from trusted upstream, mutating ``hash``, ``base_hash``,
    ``src`` or ``fork_acknowledged`` in turn leaves the finding standing at the
    ``cmd_upgrade`` caller.

    (Removing ``hash`` drops the record from the *candidate* gate, which is
    a residual, out of scope and stated as such -- so that row asserts the honest
    outcome rather than pretending otherwise.)

    Perturbation: key suppression on any one of the four -> that parameter
    fails.
    """
    target = tmp_path / "t"
    target.mkdir()
    install_forked_target(target)
    relock(target, **overrides)

    rc, err = upgrade_stderr(target, capsys)
    if overrides == {"hash": None}:
        # Recorded rather than papered over: candidate selection is still
        # lock-derived, so a record with no `hash` is not examined at all.
        assert "tools/_intent" not in err
    elif overrides == {"src": "../../../../etc/hostname"}:
        # The whole lockfile is now shape-checked before the advisory. This
        # hostile source is refused at that boundary, so it never reaches the
        # advisory's engine candidate gate. The layout transaction reads the
        # lock ahead of the ordinary containment check, so which of the two
        # prints the refusal is not the promise; the refused exit status and
        # the named field are.
        from install.scaffold import read_lockfile  # noqa: PLC0415
        number = next(n for n, rec in enumerate(read_lockfile(target)["files"], 1) if rec.get("dst") == "dev/tools/intent.py")
        assert rc == 2, err
        assert any(f"record {number}:" in line and "'src'" in line
                   for line in err.splitlines()), err
        assert "tools/_intent" not in err
    else:
        assert "tools/_intent" in err, (
            f"{overrides} suppressed a finding it must not reach")


def test_node17_a1_trusted_upstream_takes_only_a_cairn_root(tmp_path) -> None:
    """Node 17 -- the trusted-map property, structurally.
    ``trusted_upstream`` takes exactly one parameter (``cairn_root``) and its
    ``src_for_dst`` is the destination -> source map of
    ``install_manifest(modules=None)`` -- the full published catalog, not a
    subset chosen by anything the target says.

    Perturbation: add a ``modules`` parameter, or narrow the map -> this node
    fails. It is the closest thing to a *construction* for that rule; the rule itself
    remains a written rule enforced by this node and by review, and this plan
    does not claim otherwise.
    """
    from install._scaffold.install import (  # noqa: PLC0415
        install_manifest,
        trusted_upstream,
    )

    sig = inspect.signature(trusted_upstream)
    assert list(sig.parameters) == ["cairn_root"], sig
    assert all(p.default is inspect.Parameter.empty
               for p in sig.parameters.values())

    up = trusted_upstream(CAIRN_ROOT)
    full = {dst: src for src, dst, _v in install_manifest(None)}
    assert up.src_for_dst == full
    assert up.templates_root == CAIRN_ROOT / "templates"
    # The catalog is not narrowed to what a given install selected: a
    # team-gated destination is present even though no module is installed.
    assert "dev/tools/intent.py" in up.src_for_dst
    assert len(up.src_for_dst) > len(
        {dst for src, dst, _v in install_manifest([])})


# ===========================================================================
# Node 8 -- the advisory never changes an exit code.  Green before and
# after the change; it is also the mechanical trigger: the moment someone
# makes the advisory blocking, this node fails and the target-controlled
# fork_acknowledged opt-out must be re-decided in the same change.
# Perturbation: append a string to `violations` in verify_integrity's advisory
# loop -> this node fails.
# ===========================================================================

def test_node8_advisory_never_changes_the_exit_code(tmp_path, capsys) -> None:
    from install import verify_integrity  # noqa: PLC0415

    case = build_case(tmp_path / "n8", "n8")
    write_lockfile(case.target, case.lock)

    rc = verify_integrity.verify(case.target)
    err = capsys.readouterr().err
    # A finding really is live -- otherwise the exit-code pin is vacuous.
    assert "tools/_intent" in err, err
    assert rc == 0, f"the advisory must never change the exit code; stderr:\n{err}"
