"""Scaffold engine -- lockfile data / read / emit / classify core (scaffold-split Stage 5).

The install lockfile is the second trust anchor: ``install/verify_integrity.py``
attests the shipped Cairn apparatus against the recorded hashes. This module owns
that surface -- the lockfile path/cache/profile constants, the living-state
exclusion set, the secret-token guard, the deterministic JSON-as-YAML emit, the
stdlib-only ``read_lockfile`` parse, the Cairn version/commit/behind-by provenance
helpers, and the verbatim-script hash policy (``classify_verbatim``, deferred from
Stage 3 because it couples to ``_sha256_hex`` here).

A near-leaf: it imports only the stdlib plus the ``config`` leaf (for
``PresetError``, raised by the secret-token guard) and the ``security`` leaf
(for the one containment primitive the fork advisory's two disk reads route
through) -- downward dependencies, no cycle. It reads/serializes lockfile data
and computes hashes but performs no
adopter-tree writes (the install-time WRITER ``write_install_lockfile`` stays in
the engine -- it couples to onboarding/install symbols -- and joins install.py at
Stage 6; ``_lock_file_list`` likewise couples to the manifest). **This module**
owns no writes and no CLI/upgrade execution; importing it defines names only
(import-purity). That is an *ownership* property, not a runtime-loading
boundary: importing ``bootstrap._scaffold.lockfile`` runs the eager package facade
first, which loads the whole engine (see the
``test_trust_anchor_imports_are_owner_specific_not_runtime_isolated`` regression).
install / upgrade / verify_integrity depend on it, never the reverse.

Pure motion from the pre-split monolith (Stage 5): the symbols are unchanged; only
their home moved. ``read_lockfile`` + the lock constants migrate here as their
owning module (plan 0B.3); ``verify_integrity`` imports them from this narrow
owner. Loaded via the engine's verifying finder, so this file's real path is
confirmed within the Cairn root before it executes.

Promises:
- Refuses a lock record whose source is not a plain relative file name,
  naming the record.
- Reports a deleted core file as missing even when its record has been
  tampered with.
- Reports a forked facade with no trusted upstream as unconfirmed.
- Reports a verbatim file changed in place as locally modified.
- Needs no Python newer than 3.11.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, NamedTuple

from .config import PresetError  # the secret-token guard raises this (downward dep)
# The fork advisory reads two files off disk and must not be talked out of
# either root.  It reuses the engine's ONE containment primitive rather than
# growing a second, unreviewed copy inside this near-leaf; the
# layering assertion in tests/test_lockfile_module.py admits exactly
# {config, security} because of this line.
from .security import ScaffoldSecurityError, _assert_safe_write, _read_regular_bytes


_LOCKFILE_REL = "dev/.cairn/cairn-lock.yml"        # tracked machinery (in .cairn/ with its kin)
_BASE_CACHE_REL = "dev/.cairn/base"         # tracked raw-template cache
_PROFILE_REL = "dev/.cairn/profile.yml"     # canonical committed install-config (BOOTSTRAP.md)
_LOCK_SCHEMA = 1
# Pinned source-layout reader used by the engine's ordinary Git observations.
_GIT_READ_SHA256 = "c0c80855dbf2d2d42417f9091a88bfa3c029771d751dd91af3dbd9be581d2947"
_GIT_READ_MAX_BYTES = 256 * 1024
_GIT_READ_MODULE = None


def _git_read_helper():
    """Load only the caller-pinned source-layout Git reader bytes."""
    global _GIT_READ_MODULE
    if _GIT_READ_MODULE is not None:
        return _GIT_READ_MODULE
    import hashlib
    import os
    import stat
    import types

    path = os.path.abspath(os.path.join(
        os.path.dirname(__file__), "..", "..", "templates", "skills", "_lib",
        "git_read.py"))
    chain = []
    current = os.path.splitdrive(path)[0] + os.sep
    try:
        for part in path[len(current):].split(os.sep):
            if not part:
                continue
            current = os.path.join(current, part)
            info = os.lstat(current)
            attrs = getattr(info, "st_file_attributes", 0)
            if (stat.S_ISLNK(info.st_mode)
                    or attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)):
                raise RuntimeError("Git read helper binding failed")
            if current != path and not stat.S_ISDIR(info.st_mode):
                raise RuntimeError("Git read helper binding failed")
            chain.append((current, info))
        before = chain[-1][1]
        if (not stat.S_ISREG(before.st_mode) or before.st_size < 0
                or before.st_size > _GIT_READ_MAX_BYTES):
            raise RuntimeError("Git read helper binding failed")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path, flags)
        try:
            opened = os.fstat(fd)

            def key(row):
                owner = (
                    int(getattr(row, "st_uid", 0) or 0),
                    int(getattr(row, "st_gid", 0) or 0),
                    int(getattr(row, "st_file_attributes", 0) or 0),
                    int(getattr(row, "st_reparse_tag", 0) or 0),
                )
                if stat.S_ISDIR(row.st_mode):  # folder times are noise
                    return (int(row.st_dev), int(row.st_ino),
                            int(row.st_mode), *owner)
                return (
                    int(row.st_dev), int(row.st_ino), int(row.st_mode),
                    int(row.st_size), int(row.st_mtime_ns),
                    int(row.st_ctime_ns), *owner,
                )

            def opened_matches(path_info, descriptor_info):
                if (not stat.S_ISREG(path_info.st_mode)
                        or not stat.S_ISREG(descriptor_info.st_mode)):
                    return False
                opened_compare_key = list(key(descriptor_info))
                if os.name == "nt":
                    path_birth = getattr(path_info, "st_birthtime_ns", None)
                    descriptor_birth = getattr(
                        descriptor_info, "st_birthtime_ns", None)
                    if (type(path_birth) is not int
                            or type(descriptor_birth) is not int
                            or path_info.st_ctime_ns != path_birth
                            or path_birth != descriptor_birth):
                        return False
                    opened_compare_key[5] = descriptor_birth
                return tuple(opened_compare_key) == key(path_info)

            if not opened_matches(before, opened):
                raise RuntimeError("Git read helper binding failed")
            chunks = []
            remaining = _GIT_READ_MAX_BYTES + 1
            while remaining:
                part = os.read(fd, min(65536, remaining))
                if not part:
                    break
                chunks.append(part)
                remaining -= len(part)
            source = b"".join(chunks)
            after = os.fstat(fd)
            after_chain = [(name, os.lstat(name)) for name, _row in chain]
            if (key(after) != key(opened)
                    or tuple((name, key(row)) for name, row in after_chain)
                    != tuple((name, key(row)) for name, row in chain)
                    or len(source) != opened.st_size
                    or len(source) > _GIT_READ_MAX_BYTES):
                raise RuntimeError("Git read helper binding failed")
        finally:
            os.close(fd)
    except (OSError, IndexError):
        raise RuntimeError("Git read helper binding failed") from None
    if hashlib.sha256(source).hexdigest() != _GIT_READ_SHA256:
        raise RuntimeError("Git read helper binding failed")
    module = types.ModuleType("_cairn_verified_engine_git_read")
    module.__file__ = "<verified source git_read.py buffer>"
    module.__verified_source__ = source
    module.__verified_sha256__ = _GIT_READ_SHA256
    try:
        exec(compile(source, module.__file__, "exec", dont_inherit=True), module.__dict__)
        module.bind_verified_source(source, _GIT_READ_SHA256)
    except Exception:
        raise RuntimeError("Git read helper binding failed") from None
    _GIT_READ_MODULE = module
    return module


def _git_read_version(target: str, timeout: float = 10.0):
    """Read the pinned helper's version probe with the caller's time budget."""
    helper = _git_read_helper()
    snapshot = helper.select_git(target)
    if snapshot is None:
        return helper.ReadResult("absent", None, b"", "git-not-found")
    return helper._version_probe(snapshot, target, timeout=timeout)


#: An additive optional top-level lockfile field does NOT bump this --
#: see "Adding a lockfile field without bumping the schema" in
#: install/UPGRADE.md for the full rule and the reader-tolerance it relies on.


#: Lockfile records for these dsts carry ``living_state: true`` and are
#: **tracked for upgrade but excluded from the ``verify_integrity`` hash
#: check**.  Rationale: ``verify_integrity`` exists so a cold adopter can
#: attest the *shipped Cairn apparatus* (scripts, module/core doctrine,
#: templates) was not swapped -- a supply-chain check.  These files are not
#: apparatus, in two classes. One is **adopter-authored project state** (a
#: living roadmap, a handoff file Cairn no longer ships, the signed
#: collaboration agreement, and release history), seeded from thin templates. The
#: rest are **adopter-filled configuration** -- installed as an unconfigured
#: stub and then filled in place (the model-selection mapping, and the two
#: network-security capability policies).
#: They are the highest-churn files in a mature adopter, so including them in
#: the strict integrity set means every routine edit reds the verifier until a
#: re-finalize -- friction that says nothing about whether the *scripts* are
#: trustworthy.  They keep ``base_cache`` / ``base_hash`` so ``upgrade`` still
#: 3-way-merges a Cairn template change into the adopter's customization; only
#: the tamper check skips them.  (Note this is deliberately NOT paired with a
#: goodnight auto-``--finalize``: blessing whatever is on disk on a schedule
#: would *launder* a real apparatus swap -- the very thing the check defends --
#: so ``--finalize`` stays an explicit, deliberate re-attestation.)
#:
#: The retired collaboration agreement (dev/collaboration_agreement.md) remains here only for
#: projects that installed it earlier. Their copy is project-owned living
#: state; this path must never be reused for a shipped file. The verifier
#: honors ``living_state`` only for a ``dst`` in this authoritative set and
#: fails closed on any other record that asserts it, so a changed script
#: cannot hide by flipping its lockfile flag.
_LIVING_STATE_DSTS: frozenset[str] = frozenset({
    "CHANGELOG.md",
    # Project-authored rules are tracked and mergeable, but their changing
    # contents are not Cairn apparatus and are reviewed in the adopter's Git.
    "RULES.md",
    "dev/PLANNING.md",
    "dev/NEXT_SESSION.md",
    "dev/collaboration_agreement.md",
    # Fold 5 (foldback-drain-tooling): the model-selection mapping is
    # adopter-local configuration that the adopter fills and re-fills as
    # their model lineup evolves.  Marking it living-state means
    # verify_integrity never flags an adopter edit as tampering, and the
    # lockfile divergence check does not prevent writing on first-fill.
    "dev/.cairn/model-selection-mapping.yml",
    "dev/.cairn/measurements.json",
    # The two network-security capability
    # policies are adopter-filled configuration.  Each installs as an
    # unconfigured ``configured: false`` stub and is then filled in place with
    # local principals and operations, so hash-pinning it would report ordinary
    # configuration as tampering.  They stay tracked for upgrade -- substituted
    # installs, so they keep ``base_cache`` / ``base_hash`` and ``upgrade``
    # still 3-way-merges a Cairn stub change into the adopter's fill -- and are
    # excluded from the tamper check only.  They are explicitly **not** the
    # integrity anchor for the deployed leg: the capability facade and its four
    # engine members are verbatim, stay in the strict set, and are what the
    # dispatcher binds by digest.  The policy's own bytes are reviewed through
    # git, which the module doctrine records as a named residual.
    "dev/.cairn/api-access-policy.json",
    "dev/.cairn/web-hosting-policy.json",
    # Project-choice lines are the adopter's; Git review is the channel. Residual: a -diff, binary or linguist-generated line can hide a file's changes from diff review, this file's own included; no integrity check reads attributes, so Cairn files' hashes are unaffected.
    ".gitattributes",
})

# Paths the installer never overwrites, even with --force, and whose differing
# copy does not stop the lockfile. One path only: any other differing file still
# withholds it.
_KEPT_EXISTING_DSTS: frozenset[str] = frozenset({".gitattributes"})


#: Token names that must never be recorded in the lockfile: a
#: substitution token bearing a secret would leak it into a tracked file.
#: Matched as a **substring anywhere** in the token name (case-insensitive)
#: so camelCase / flatcase keys are caught too -- `apiKey`, `secretToken`,
#: `dbPassword`, `mysecret`, `passwdstr` all match, not only snake_case.
#: The allow-list makes false positives cheap; a silent secret leak is not.
_SECRET_TOKEN_RE = re.compile(
    r"password|passwd|secret|credential|token|key", re.IGNORECASE,
)


def _sha256_hex(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def _cairn_version(cairn_root: Path) -> str:
    """Read the Cairn version from ``CITATION.cff`` (``unknown`` if absent)."""
    cff = cairn_root / "CITATION.cff"
    if cff.exists():
        for line in cff.read_text(encoding="utf-8").splitlines():
            m = re.match(r'\s*version\s*:\s*"?([^"\s]+)"?\s*$', line)
            if m:
                return m.group(1)
    return "unknown"


def _cairn_commit(cairn_root: Path) -> str:
    """Short HEAD commit of the Cairn source, or ``unknown`` (no git)."""
    try:
        r = _git_read_helper().run_git(
            str(cairn_root), ("rev-parse", "--short", "HEAD"), timeout=10,
            output_limit=256)
    except (OSError, RuntimeError, ValueError):
        return "unknown"
    if r.state != "completed" or r.returncode != 0:
        return "unknown"
    try:
        value = r.stdout.decode("ascii", "strict").strip()
    except UnicodeError:
        return "unknown"
    return value if re.fullmatch(r"[0-9a-f]{4,64}", value) else "unknown"


def _resolve_commit_oid(cairn_root: Path, revision: str) -> str | None:
    """Resolve one caller-supplied revision to a bounded commit id safely."""
    if (not isinstance(revision, str) or not revision or len(revision) > 1024
            or any(ord(char) < 0x20 or ord(char) == 0x7f for char in revision)):
        return None
    try:
        git_read = _git_read_helper()
        version = _git_read_version(str(cairn_root), timeout=10)
        match = (re.match(rb"git version (\d+)\.(\d+)\.(\d+)", version.stdout)
                 if version.state == "completed" and version.returncode == 0 else None)
        if (match is None
                or tuple(int(part) for part in match.groups()) < (2, 45, 0)):
            return None
        result = git_read.run_git(
            str(cairn_root),
            ("rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}"),
            timeout=10, output_limit=128)
    except (OSError, RuntimeError, ValueError):
        return None
    if result.state != "completed" or result.returncode != 0:
        return None
    try:
        oid = result.stdout.decode("ascii", "strict").strip()
    except UnicodeError:
        return None
    return oid if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", oid) else None


def _cairn_provenance(cairn_root: Path) -> tuple[str, list[str]]:
    """Read the declared source repository and licenses from ``CITATION.cff``
    (``("unknown", [])`` if absent, unreadable, or keyless).

    ``source_repository`` is a single-line match on ``repository-code:``,
    mirroring :func:`_cairn_version`'s pattern. ``source_licenses`` consumes
    the indented ``- `` items immediately following a bare ``license:`` line,
    stopping at the first line that is not such an item -- CITATION.cff's own
    ``license:`` block is immediately followed by a ``keywords:`` block with
    its own ``- `` items, and a scanner that kept consuming would silently
    record keywords as licenses. A scalar ``license: MIT`` form is accepted
    as a one-element list. A consumed value containing whitespace (not a bare
    SPDX-shaped token) is dropped.

    Both values are **declarations** derived from the source tree at
    install/upgrade time, not attestations of checkout origin or
    installed-file licensing -- see ``install/UPGRADE.md``.
    """
    cff = cairn_root / "CITATION.cff"
    if not cff.exists():
        return "unknown", []
    try:
        lines = cff.read_text(encoding="utf-8").splitlines()
    except OSError:
        return "unknown", []

    repository = "unknown"
    for line in lines:
        m = re.match(r'\s*repository-code\s*:\s*"?([^"\s]+)"?\s*$', line)
        if m:
            repository = m.group(1)
            break

    licenses: list[str] = []
    for i, line in enumerate(lines):
        m = re.match(r'\s*license\s*:\s*(.*)$', line)
        if not m:
            continue
        rest = m.group(1).strip()
        if rest:
            if " " not in rest:
                licenses.append(rest)
        else:
            for nxt in lines[i + 1:]:
                item = re.match(r'\s*-\s*(.+?)\s*$', nxt)
                if not item:
                    break
                value = item.group(1).strip()
                if value and " " not in value:
                    licenses.append(value)
        break

    return repository, licenses


def _behind_by_n(cairn_root: Path, lock_commit: str | None,
                 new_commit: str | None) -> str:
    """#54 adoption->canonical drift surfacing: a one-line message for how far
    the adopter's installed Cairn ref (*lock_commit*) is behind canonical
    (*new_commit*).

    **Degrades gracefully.** If either ref is missing or the ``unknown``
    sentinel (a non-git / packaged-release source, per ``_cairn_commit``), or
    git is unavailable, it returns an explicit *unavailable* message rather
    than running a git compare on a bad ref. Informational only -- the caller
    surfaces it; it never blocks."""
    if (not lock_commit or not new_commit
            or "unknown" in (lock_commit, new_commit)):
        return ("adoption drift: behind-by-N check unavailable "
                "(git metadata missing)")
    # *lock_commit* is read from the project's lockfile and goes into a git
    # argument, where a leading `-` would be an option (`--output=<path>` made
    # `rev-list` create a file). The lockfile writer records only a short or full
    # hexadecimal commit id (Git's shortest abbreviation is 4 characters), so
    # anything else is not comparable and Git is not run. A supplied `--to` ref
    # is resolved with `--end-of-options` to a local commit id before comparison.
    if not (isinstance(lock_commit, str)
            and re.fullmatch(r"[0-9a-f]{4,40}", lock_commit)):
        return ("adoption drift: behind-by-N check unavailable "
                "(refs not comparable)")
    if lock_commit == new_commit:
        return "adoption drift: installed tree is current with canonical"
    resolved_new = _resolve_commit_oid(cairn_root, new_commit)
    if resolved_new is None:
        return "adoption drift: behind-by-N check unavailable (refs not comparable)"
    try:
        r = _git_read_helper().run_git(
            str(cairn_root), ("rev-list", "--count", f"{lock_commit}..{resolved_new}"),
            timeout=10, output_limit=256)
    except (OSError, RuntimeError, ValueError):
        return "adoption drift: behind-by-N check unavailable (git error)"
    if r.state != "completed" or r.returncode != 0:
        return ("adoption drift: behind-by-N check unavailable "
                "(refs not comparable)")
    count = r.stdout.strip()
    if not re.fullmatch(rb"[0-9]{1,20}", count):
        return "adoption drift: behind-by-N check unavailable (git error)"
    return ("adoption drift: installed tree is behind canonical by "
            f"{count.decode('ascii')} commit(s)")


def _refuse_secret_tokens(
    tokens: dict[str, str], allow: tuple[str, ...] = (),
) -> None:
    """Raise PresetError if any token name looks secret-bearing."""
    allowed = {a.lower() for a in allow}
    offending = sorted(
        name for name in tokens
        if _SECRET_TOKEN_RE.search(name) and name.lower() not in allowed
    )
    if offending:
        raise PresetError(
            "refusing to record secret-like token name(s) in the lockfile: "
            + ", ".join(offending)
            + " -- Cairn templates must not introduce secret-bearing "
            "substitution tokens (install/SAFETY.md). If a token is "
            "genuinely public, add it to the writer's allow-list."
        )


def _emit_lock_yaml(data: dict[str, Any]) -> str:
    """Serialize the lockfile as deterministic JSON (valid YAML 1.2) so it
    round-trips **stdlib-only** (no PyYAML dependency) while staying a
    parseable ``.yml``.  Tool-owned: regenerate-only, do not hand-edit."""
    import json
    header = (
        "# cairn-lock.yml -- machine-generated install lockfile "
        "(tool-owned; regenerate-only; do not hand-edit).\n"
        "# JSON-encoded (valid YAML 1.2) so it round-trips without a YAML "
        "dependency.\n"
        "# source_repository/source_licenses are declared, not attested -- "
        "see \"Adding a lockfile field without bumping the schema\" in "
        "install/UPGRADE.md (a reference in the Cairn source repository, "
        "not a file installed into this tree).\n"
    )
    return header + json.dumps(data, indent=2, sort_keys=True) + "\n"


def read_lockfile(target: Path) -> dict[str, Any] | None:
    """Read ``<target>/dev/.cairn/cairn-lock.yml`` (or None if absent/unparseable).

    Strips ``#`` comment lines, then parses the JSON body (the format
    :func:`_emit_lock_yaml` writes).

    Promises:
    - returns a mapping only for a readable, UTF-8 lockfile with a JSON
    object body; absence or malformed content returns ``None``."""
    import json
    p = target / _LOCKFILE_REL
    raw = _read_regular_bytes(p)
    if raw is None:
        return None
    try:
        body = "\n".join(
            ln for ln in raw.decode("utf-8").splitlines()
            if not ln.lstrip().startswith("#")
        )
        data = json.loads(body)
    except (ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------------------
# Verbatim-script hash policy (Part 4) -- hash check, never a text merge
# ---------------------------------------------------------------------------

def classify_verbatim(
    ours_bytes: bytes | None, lock_hash: str, theirs_bytes: bytes,
) -> str:
    """Classify a verbatim script for upgrade (no text merge, hash only).

    Returns: ``"missing"`` (not on disk); ``"locally-modified"`` (on-disk
    hash != the lockfile's recorded base hash -> flag, never clobber);
    ``"up-to-date"`` (already equals the new upstream); or ``"update"``
    (unmodified vs base and differs from upstream -> safe to update).

    The ``ours == theirs`` check runs **first** (fold-back #48): a file an
    adopter hand-synced to *exactly* the new upstream before upgrading is
    ``up-to-date``, not a fork -- even when the lockfile hash is stale (it was
    recorded against an older Cairn). Were the stale-hash check first, such a
    file would be flagged a fork on every future upgrade. ``--apply`` heals the
    stale lock hash (see ``_write_stage``/``_apply_upgrade``: ``verbatim_rehash``).
    """
    if ours_bytes is None:
        return "missing"
    if ours_bytes == theirs_bytes:
        return "up-to-date"
    ours_h = "sha256:" + _sha256_hex(ours_bytes)
    if ours_h != lock_hash:
        return "locally-modified"
    return "update"


# ---------------------------------------------------------------------------
# Forked-facade / dormant-engine detector (foldback rollup #4)
# ---------------------------------------------------------------------------

def _facade_engine_dir(dst_rel: str) -> str | None:
    """The engine-package dir a facade ``<dir>/<name>.py`` launches:
    ``<dir>/_<name>`` -- the documented facade↔engine convention (e.g.
    ``tools/intent.py`` -> ``tools/_intent``).  ``None`` for a non-``.py`` dst."""
    p = Path(dst_rel)
    if p.suffix != ".py":
        return None
    return p.with_name("_" + p.stem).as_posix()


class UpstreamSource(NamedTuple):
    """The **caller-supplied** comparison source for the fork advisory.

    The defect class this type exists to close is one sentence: *the artifact
    under verification must not supply the material used to verify it.* Every
    field here is resolved by the caller from the caller's **own** on-disk
    location -- never from the target tree, never from the target's lockfile:

    * ``templates_root`` -- the root of the trusted template checkout whose
      bytes decide the verdict.
    * ``src_for_dst`` -- the destination -> source map, built from the engine's
      own in-memory install registries (``install_manifest``), **never** from a
      lockfile record's ``src``.
    * ``ref`` -- a human-readable identifier for that checkout (its Cairn
      version), printed in the note so an operator can see whose bytes decided
      it (a residual gap).

    **Not established by this type**: containment is a *path* property. A
    tampered file **inside** ``templates_root``, or a symlinked
    ``templates_root`` itself, passes every check below by construction.
    Authenticating the checkout that supplies the comparison bytes is residual
    That is `release-authenticity`'s job, not this module's.
    """

    templates_root: Path
    src_for_dst: dict[str, str]
    ref: str | None


def forked_facade_findings(
    target: Path, lock: dict[str, Any], *,
    upstream: UpstreamSource | None,
) -> list[dict[str, Any]]:
    """Find ``verbatim`` facades whose **on-disk bytes** differ from the
    caller's trusted upstream template while their engine package ``_<name>/``
    sits **installed** under *target* -- a live-but-stale launcher running an
    un-maintained fork while the maintained engine is dormant (rollup #4).

    ``verify_integrity`` reports such a tree OK (on-disk == the finalized
    ``hash``), so the divergence is invisible without this correlation.

    *upstream* is **keyword-only and has no default**: omitting it is a
    ``TypeError``, because a caller that cannot say where its comparison bytes
    come from must not get a silent answer. Passing ``None`` is the legal,
    explicit "I have no trusted upstream" -- every finding then degrades to
    ``unconfirmed`` and is **retained**.

    Each finding is ``{"dst", "engine", "acknowledged", "kind", "reason",
    "upstream", "src_relabelled", "skew"}``:

    * ``kind`` is ``"differs-from-upstream"`` (two validated reads disagreed)
      or ``"unconfirmed"`` (no comparison was possible; the difference is from
      the *install-time baseline* recorded in the lockfile (``base_hash``,
      which ``--finalize`` leaves in place while it advances only ``hash``),
      so it is not evidence of an upstream fork).
    * ``reason`` says why an ``unconfirmed`` finding could not be confirmed.
    * ``upstream`` names the root and ref that decided (or would have decided).
    * ``src_relabelled`` / ``skew`` are **annotations on a finding that already
      exists** -- never a note of their own, so the finding set cannot grow.

    **The only suppression path** is byte-equality between two validated reads
    (``disk_bytes == upstream_bytes``). ``rec["hash"]``, ``rec["base_hash"]``,
    ``rec["src"]`` and every other lockfile field are forbidden as the
    target-side operand, and a caller may not pass precomputed hashes in to
    avoid the read. Every degradation path -- no trusted upstream, no map row,
    a missing or unreadable file on either side, a containment refusal on
    either side -- **retains** the finding as ``unconfirmed``.

    **Detection only** -- it reads, never mutates, never deletes.
    """
    # Resolve *target* ONCE, here, and use the resolved root for the
    # containment check, the destination join AND the engine-directory probe --
    # so containment can never depend on the caller's resolution ordering.
    unresolvable_target = False
    try:
        target_root = Path(target).resolve()
    except OSError:
        target_root, unresolvable_target = Path(target), True

    def _guarded_read(root: Path, rel: str, what: str) -> tuple[
            bytes | None, str | None]:
        """``(bytes, None)`` for a validated read of ``<root>/<rel>``, else
        ``(None, reason)``. Three fail-closed checks, in order:

        1. *shape* -- ``rel`` must be a non-empty, repo-relative POSIX path
           with no ``..`` component;
        2. *containment* -- ``_assert_safe_write(candidate, root)``: no
           symlinked destination, no symlinked parent, no escape from ``root``;
        3. *kind* -- the result must be an existing **regular, non-symlink**
           file.

        A refusal never suppresses: the caller turns ``reason`` into an
        ``unconfirmed`` finding that is still reported.
        """
        if not isinstance(rel, str) or not rel:
            return None, f"{what} path is missing from the record"
        head = rel.split("/", 1)[0]
        if "\\" in rel or ":" in head:
            return None, (f"{what} path is not a repo-relative POSIX path: "
                          f"{rel}")
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts:
            return None, (f"{what} path is not a repo-relative POSIX path: "
                          f"{rel}")
        candidate = root / p
        # This is a WRITE-flavoured guard used on a READ path. The three
        # checks it performs (symlinked destination, symlinked parent, escape
        # from root) are exactly the ones a read needs, and growing the
        # security leaf with a read-flavoured sibling for one caller was
        # deferred by the proposal. Trigger to revisit: a second read-side
        # caller, or any divergence between what a read and a write must refuse.
        try:
            _assert_safe_write(candidate, root)
        except ScaffoldSecurityError as exc:
            # Caught HERE, inside this module, on purpose: a malformed trusted
            # templates tree must degrade the advisory, not abort the verifier
            # that hosts it. This is the one deliberately-open edge, and it is
            # on an advisory-only surface.
            return None, f"{what} failed the containment check ({exc})"
        if candidate.is_symlink() or not candidate.is_file():
            return None, f"{what} is not an existing regular file: {rel}"
        try:
            return candidate.read_bytes(), None
        except OSError as exc:
            return None, f"{what} could not be read ({exc})"

    templates_root: Path | None = None
    if upstream is not None:
        try:
            templates_root = Path(upstream.templates_root).resolve()
        except OSError:
            templates_root = None

    # Source-version skew: an annotation, computed once, attached to
    # findings that already exist. It never creates one.
    skew: str | None = None
    if upstream is not None:
        lock_ref = lock.get("cairn_version")
        up_ref = upstream.ref
        if (isinstance(lock_ref, str) and isinstance(up_ref, str)
                and lock_ref and up_ref and lock_ref != up_ref
                and "unknown" not in (lock_ref, up_ref)):
            skew = ("source-version skew: the comparison used Cairn "
                    f"{up_ref}, while this tree records its install from "
                    f"Cairn {lock_ref}")

    findings: list[dict[str, Any]] = []
    for rec in lock.get("files") or []:
        if not rec.get("verbatim"):
            continue
        h = rec.get("hash")
        base = rec.get("base_hash")
        # CANDIDATE SELECTION IS STILL LOCK-DERIVED, and deliberately so
        # within this scope: `hash`, `base_hash`, `dst` and the engine-directory
        # probe decide *which* records are examined. A lockfile asserting
        # `hash == base_hash` evades the advisory entirely. What this change
        # fixes is the *verdict* (below), which is now decided by two reads off
        # disk. Selection stays unfixable while `base_hash` is a lockfile field
        # revisit the two together.
        if not (isinstance(h, str) and isinstance(base, str) and h != base):
            continue
        dst_rel = rec.get("dst")
        if not isinstance(dst_rel, str) or not dst_rel:
            continue
        engine_rel = _facade_engine_dir(dst_rel)
        if engine_rel is None:
            continue
        engine_dir = target_root / engine_rel
        # An installed engine = a present package dir carrying ≥1 .py module.
        if not engine_dir.is_dir() or not any(engine_dir.glob("*.py")):
            continue

        kind = "unconfirmed"
        reason: str | None = None
        compared: str | None = None
        relabelled = False

        if upstream is None:
            reason = "the caller supplied no trusted upstream"
        elif templates_root is None:
            reason = "the trusted templates root could not be resolved"
        elif unresolvable_target:
            reason = "the target root could not be resolved"
        else:
            compared = (f"{templates_root} (Cairn "
                        f"{upstream.ref or 'unknown'})")
            # The destination -> source map is the CALLER's. The lockfile's own
            # `src` is read for one purpose only: to say, as an annotation,
            # that it disagrees. It never selects the bytes.
            src_rel = upstream.src_for_dst.get(dst_rel)
            recorded_src = rec.get("src")
            if (isinstance(recorded_src, str) and isinstance(src_rel, str)
                    and recorded_src != src_rel):
                relabelled = True
            if not isinstance(src_rel, str):
                reason = ("this destination is absent from the trusted install "
                          "manifest, so no upstream template names it")
            else:
                up_bytes, why = _guarded_read(
                    templates_root, src_rel, "the upstream template")
                if up_bytes is None:
                    reason = why
                else:
                    disk_bytes, why = _guarded_read(
                        target_root, dst_rel, "the installed file")
                    if disk_bytes is None:
                        reason = why
                    elif disk_bytes == up_bytes:
                        # THE ONLY SUPPRESSION PATH: byte-equality between
                        # two validated reads. Nothing the lockfile asserts can
                        # reach this branch.
                        continue
                    else:
                        kind = "differs-from-upstream"

        findings.append({
            "dst": dst_rel,
            "engine": engine_rel,
            "acknowledged": rec.get("fork_acknowledged") is True,
            "kind": kind,
            "reason": reason,
            "upstream": compared,
            "src_relabelled": relabelled,
            "skew": skew,
        })
    return findings


def format_forked_facade_warning(
    finding: dict[str, Any], *, at_upgrade: bool,
) -> str:
    """One advisory block for a forked-facade finding.  **Advisory only** -- it
    never blocks or mutates; the adopter restores the facade from its upstream
    template to bring it back in sync with the maintained engine, or sets
    ``fork_acknowledged`` to silence it at ``verify`` time (``upgrade`` always
    re-surfaces it).

    Renders the finding's ``kind`` as a stated fact rather than leaving a reader
    to guess which comparison produced it, plus the two annotations (source-
    version skew, relabelled ``src``) when they are present. Reads every field
    with ``.get`` so a caller holding a bare ``{"dst", "engine",
    "acknowledged"}`` finding still renders (as ``unconfirmed``).

    **Text that came from the lockfile is encoded before it is printed.** The
    skew line carries the lockfile's own ``cairn_version``, and a reason can
    carry a record's path; a line break or control byte in either would
    otherwise reach the terminal as written and let a crafted lockfile add whole
    lines to this advisory (a forged ``OK``, a forged command).  Printable ASCII
    passes through unchanged, so a clean advisory reads as it always has, and the
    encoding is safe to apply twice (``verify_integrity`` encodes its findings
    too).  ``dst`` and ``engine`` are printed with ``!r``, which escapes them;
    the compared-against root and ref come from the running checkout, not the
    lockfile."""
    def plain(value: Any) -> Any:
        if isinstance(value, str) and not (value.isascii() and value.isprintable()):
            return ascii(value)[1:-1]
        return value

    where = "upgrade" if at_upgrade else "verify_integrity"
    dst = finding.get("dst")
    engine = finding.get("engine")
    compared = finding.get("upstream")
    reason = plain(finding.get("reason"))
    skew = plain(finding.get("skew"))

    if finding.get("kind") == "differs-from-upstream":
        head = (
            f"{where}: NOTE -- facade {dst!r} is forked from upstream (its "
            f"on-disk bytes differ from the upstream template) but its engine "
            f"package {engine!r} is installed.\n"
        )
        detail = f"  Compared against {compared}.\n" if compared else ""
    else:
        head = (
            f"{where}: NOTE -- facade {dst!r} differs from its install-time "
            f"baseline (hash != base_hash) but its engine package {engine!r} "
            "is installed.\n"
        )
        detail = (
            "  UNCONFIRMED -- this difference is measured against the "
            "install-time baseline in the lockfile, not against upstream: "
            f"{reason or 'no comparison was possible'}.\n"
        )
        if compared:
            detail += f"  The upstream that would have decided it: {compared}.\n"

    if skew:
        detail += f"  {skew}.\n"
    if finding.get("src_relabelled"):
        detail += (
            "  This record's own \"src\" does not name the upstream template "
            "the trusted install manifest names; the recorded \"src\" was "
            "ignored.\n"
        )

    ack_hint = (
        "" if at_upgrade else
        '  Set "fork_acknowledged": true on its lockfile record to silence '
        "this at verify time (upgrade still re-surfaces it).\n"
    )
    return (
        head + detail
        + "  You are running an un-maintained fork of the launcher while the "
        "maintained engine sits dormant; upstream engine fixes will not take "
        "effect.\n"
        "  Restore the facade from its upstream template to bring it back "
        f"in sync with the maintained engine.\n{ack_hint}"
    )
