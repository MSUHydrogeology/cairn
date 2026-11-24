#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Portable offline security-sweep orchestrator -- the portable-security-sweeps
adapter runner.

**Standard-library only.**  Installs no scanner and bundles none.  It drives
exactly one adapter -- Gitleaks, offline, with no network flag -- over two scan
questions (the current tree, the committed history) and reports on the shared
aggregate exit space ``0 / 5 / 10 / 20`` with precedence ``20 > 10 > 5 > 0``.

Three properties are the contract, and every one of them is a refusal rather
than a best effort:

1. **A leg that did not run never renders as CLEAN.**  A missing binary is
   INCOMPLETE (5), loudly.  Absence is never clean.
2. **Candidate-tree content cannot choose the executable, its configuration,
   or a suppression.**  The adapter is resolved from the trusted host
   environment and refused if it lives inside the tree under check; the
   adapter config, the ignore file and the report path are runner-owned and
   materialized off-tree; reviewed suppressions come from the validated policy
   and from nowhere else.
3. **Full mode -- the only CLEAN-capable mode -- is reachable only when the
   resolved executable's SHA-256 matches a digest the admission ceremony
   recorded for this ``(version, platform, architecture)``.**  A recorded
   digest that does not match is a contradiction and degrades (20); no
   recorded digest for this platform is the ordinary *unadmitted* case and
   takes the reduced-provenance path, which can never reach 0.

A clean run is a **tripwire, not a proof**.

Two pre-execution refusals run **before any adapter invocation at all**: a
candidate ``.gitleaksignore`` anywhere in the tree, and a deny-by-default screen
over the candidate's *include-expanded* repository-local Git configuration.  The
counted Git config keys forced onto the child are **defence in depth over the
keys they name, not a boundary** -- measured, an ``include.path`` line steps
around them.

Every displayed string is rendered through ``json.dumps(..., ensure_ascii=True)``
so a hostile path cannot become a terminal control or forge a status line, and
**no child stdout or stderr is ever relayed verbatim**.  No secret-bearing
adapter field -- ``Secret``, ``Match``, ``Author``, ``Email``, ``Message`` -- is
selected into any sink.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import stat
import types
from contextlib import ExitStack, contextmanager, nullcontext
from pathlib import Path
from typing import Any, Iterator, NamedTuple


_HERE = Path(__file__).resolve().parent
if (_HERE.name == "team-gated" and _HERE.parent.name == "modules"
        and _HERE.parent.parent.name == "templates"):
    _REPO_ROOT = _HERE.parents[2]
    _GIT_READ_REL = ("templates", "skills", "_lib", "git_read.py")
elif _HERE.name == "tools" and _HERE.parent.name == "dev":
    _REPO_ROOT = _HERE.parent.parent
    _GIT_READ_REL = ("dev", "tools", "git_read.py")
else:
    _REPO_ROOT = _HERE.parent
    _GIT_READ_REL = ("tools", "git_read.py")
_GIT_READ_SHA256 = "e29f38935490c2619130bdf79fc072088618221bb0d2e64ff404c61aff3d5a7a"
_GIT_READ_MAX_BYTES = 256 * 1024


def _load_verified_git_read():
    """Execute only the fixed, caller-pinned helper buffer from this delivery."""
    path = os.path.abspath(os.path.join(_REPO_ROOT, *_GIT_READ_REL))
    chain = []
    current = os.path.splitdrive(path)[0] + os.sep
    for part in path[len(current):].split(os.sep):
        if not part:
            continue
        current = os.path.join(current, part)
        try:
            info = os.lstat(current)
        except OSError:
            raise RuntimeError("git-read-binding-failed") from None
        attrs = getattr(info, "st_file_attributes", 0)
        reparse = bool(attrs & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))
        if stat.S_ISLNK(info.st_mode) or reparse:
            raise RuntimeError("git-read-binding-failed")
        if current != path and not stat.S_ISDIR(info.st_mode):
            raise RuntimeError("git-read-binding-failed")
        chain.append((current, info))
    try:
        before = chain[-1][1]
        if not stat.S_ISREG(before.st_mode) or before.st_size < 0 \
                or before.st_size > _GIT_READ_MAX_BYTES:
            raise RuntimeError("git-read-binding-failed")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        fd = os.open(path, flags)
        try:
            opened = os.fstat(fd)

            def key(row):
                return (
                    int(row.st_dev), int(row.st_ino), int(row.st_mode),
                    int(row.st_size), int(row.st_mtime_ns), int(row.st_ctime_ns),
                    int(getattr(row, "st_uid", 0) or 0),
                    int(getattr(row, "st_gid", 0) or 0),
                    int(getattr(row, "st_file_attributes", 0) or 0),
                    int(getattr(row, "st_reparse_tag", 0) or 0),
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
                raise RuntimeError("git-read-binding-failed")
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
            current_chain = []
            for name, _old in chain:
                row = os.lstat(name)
                current_chain.append((name, row))
            if (key(after) != key(opened)
                    or tuple((name, key(row)) for name, row in current_chain)
                    != tuple((name, key(row)) for name, row in chain)
                    or len(source) != opened.st_size
                    or len(source) > _GIT_READ_MAX_BYTES):
                raise RuntimeError("git-read-binding-failed")
        finally:
            os.close(fd)
    except (OSError, IndexError):
        raise RuntimeError("git-read-binding-failed") from None
    if hashlib.sha256(source).hexdigest() != _GIT_READ_SHA256:
        raise RuntimeError("git-read-binding-failed")
    module = types.ModuleType("_cairn_verified_portable_git_read")
    module.__file__ = "<verified tools/git_read.py buffer>"
    module.__verified_source__ = source
    module.__verified_sha256__ = _GIT_READ_SHA256
    try:
        exec(compile(source, module.__file__, "exec", dont_inherit=True), module.__dict__)
        module.bind_verified_source(source, _GIT_READ_SHA256)
    except Exception:
        raise RuntimeError("git-read-binding-failed") from None
    return module


_GIT_READ = _load_verified_git_read()

# --- the shared aggregate exit space -----------------------------------------
# Reuses python-security's space (that module installs its orchestrator at
# dev/tools/run_security_audit.py) so an adopter reads one exit vocabulary across
# every Cairn security module.  Precedence: degraded > findings > incomplete >
# clean.
_AGG_CLEAN = 0
_AGG_INCOMPLETE = 5
_AGG_FINDINGS = 10
_AGG_DEGRADED = 20

_PRECEDENCE = {_AGG_CLEAN: 0, _AGG_INCOMPLETE: 1, _AGG_FINDINGS: 2, _AGG_DEGRADED: 3}

#: A leg with no applicable input.  Distinct from INCOMPLETE, and it never
#: weakens another leg -- it contributes nothing to the aggregate at all.
_NOT_APPLICABLE = "NOT_APPLICABLE"

_CAPABILITY = "portable-security-sweeps"
_CONTRACT = "portable-security-sweeps/local-v1"
_EVIDENCE_MODE = "offline"
_SCHEMA = 1

#: The adapter this module supports.  OSV-Scanner, zizmor and Trivy are **not
#: supported adapters and not names the policy accepts**; each returns as its
#: own proposal with its own executable chain and ambient-config evidence.
_ADAPTER = "gitleaks"

# --- the source-owned admitted-artifact set ----------------------------------
#: Keyed by ``(version, system, machine)``; the value carries the SHA-256 of
#: the artifact the admission matrix was actually run against plus the
#: identifier of its evidence record.  **Where those records live is the
#: adopting project's choice** -- this module installs no ledger, so this
#: comment names no path an adopter cannot follow; the installed module
#: doctrine at ``dev/modules/portable-security-sweeps.md`` states the cadence.
#:
#: **Not policy-controlled, not environment-controlled, and not adopter-
#: editable without editing reviewed code.**  The digest deliberately does not
#: live in the JSON policy: the policy is the adopter-editable document, and a
#: digest anything with write access to the adopter's tree could edit would let
#: a candidate *admit its own binary* -- strictly weaker than the self-reported
#: version string it replaces.
#:
#: **Nothing this program does can mutate this set; it ships empty for
#: unmeasured triples and currently admits the verified ``8.30.1`` builds
#: recorded in ``dev/measurement/gitleaks-version-support.md``.**
#: ``--verify-version-support`` emits an *evidence record*; **emitting one
#: admits nothing**.  A version enters this set only at the fourth step of a
#: four-step, deliberately un-automated ceremony: the project supplies a
#: checksum-verified binary at a stable path, the matrix subcommand emits a
#: record against it, a security-lens review reads that record, and only then
#: does a reviewed source change add the key and its measured digest here.  An
#: automated writer that read a record and edited this block would be a path by
#: which anything that can produce a record can admit a binary -- the manual
#: step **is** the control.
#:
#: Any unmeasured ``(version, system, machine)`` triple runs in
#: reduced-provenance mode: useful current-tree findings and an honest
#: INCOMPLETE, never CLEAN.


class Admission(NamedTuple):
    """One admitted artifact: the digest measured, and where the evidence is."""

    sha256: str
    evidence: str


# CAIRN-ADMISSIONS-BEGIN (the admission ceremony edits exactly this block)
_ADMITTED_ARTIFACTS: dict[tuple[str, str, str], Admission] = {
    ("8.30.1", "darwin", "arm64"): Admission(
        "f414bc2fb952be6c9072b75cb411e3368614ef4b16d48dbd9ad238034afd2302",
        "GL-2026-11-18-darwin-arm64-8.30.1",
    ),
    ("8.30.1", "windows", "arm64"): Admission(
        "200df852fdecbedb19a33960657333cba5e231740bc8968972b507b50f93b194",
        "GL-2026-11-18-windows-arm64-8.30.1",
    ),
}
# CAIRN-ADMISSIONS-END

#: The one major this runner's argv, output schema and Git-invocation
#: expectations were derived against.  A different major is not "probably
#: fine"; it is unmeasured, and unmeasured means INCOMPLETE without execution.
_SUPPORTED_MAJOR = 8

# --- policy limits -----------------------------------------------------------
_POLICY_MAX_BYTES = 64 * 1024
_FINGERPRINT_MAX_LEN = 200
_FINGERPRINT_CHARSET = re.compile(r"\A[A-Za-z0-9._:/+=@-]+\Z")

#: Names a policy may never carry, checked *before* the closed-key check so the
#: refusal reason says which class was attempted.  The policy names no path, no
#: argv, no environment variable, no executable, no config file, no baseline,
#: and -- per the digest design above -- no digest, hash, checksum or admitted
#: artifact.
_FORBIDDEN_POLICY_NAME_PARTS = (
    "path", "arg", "argv", "env", "environment", "exec", "executable",
    "command", "cmd", "config", "toml", "baseline", "ignorefile",
    "digest", "hash", "checksum", "artifact", "admit", "admitted",
    "version", "mode", "versions", "binary", "url", "network",
)

_POLICY_TOP_KEYS = frozenset({"schema", "gitleaks"})
_POLICY_GITLEAKS_KEYS = frozenset({"fingerprints"})

#: Control characters refused in a fingerprint.  ``\n`` and ``\r`` are
#: deliberately **excluded** here: they are the ignore-file line-injection case
#: and carry their own dedicated refusal branch, so that deleting either branch
#: reddens exactly the node that names it.
_CTRL_OTHER = frozenset(
    [chr(c) for c in range(0x20) if chr(c) not in "\n\r"] + [chr(0x7F)]
)


class PolicyError(ValueError):
    """A policy document this runner refuses.  Refusal precedes every side
    effect: no executable is resolved and no temporary file is materialized."""


class _DuplicateKey(PolicyError):
    pass


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    seen: set[str] = set()
    for key, _value in pairs:
        if key in seen:
            raise _DuplicateKey(f"duplicate JSON key in policy: {key!r}")
        seen.add(key)
    return dict(pairs)


def _refuse_forbidden_names(keys: list[str]) -> None:
    """Refuse a policy key whose *name* attempts to reach a surface the policy
    does not own.  Runs before the closed-key check purely so the reason names
    the class -- the closed-key check would refuse these anyway."""
    for key in keys:
        low = key.lower()
        for part in _FORBIDDEN_POLICY_NAME_PARTS:
            if part in low:
                raise PolicyError(
                    f"policy key {key!r} names a surface the policy does not "
                    f"own ({part!r}); the policy carries reviewed fingerprint "
                    f"suppressions and nothing else"
                )


def parse_policy(text: str) -> dict[str, Any]:
    """Validate a policy *document* and return the accepted shape.

    Every refusal is its own branch so that a single deleted branch reddens the
    single node that names it."""
    try:
        doc = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except _DuplicateKey:
        raise
    except (ValueError, UnicodeDecodeError) as exc:
        raise PolicyError(f"policy is not valid JSON: {exc}") from None
    if not isinstance(doc, dict):
        raise PolicyError("policy top level must be a JSON object")

    _refuse_forbidden_names(list(doc))
    unknown = sorted(set(doc) - _POLICY_TOP_KEYS)
    if unknown:
        raise PolicyError(f"unknown top-level policy key(s): {unknown}")
    missing = sorted(_POLICY_TOP_KEYS - set(doc))
    if missing:
        raise PolicyError(f"missing top-level policy key(s): {missing}")

    if doc["schema"] != _SCHEMA:
        raise PolicyError(
            f"unsupported policy schema {doc['schema']!r}; this runner "
            f"accepts schema {_SCHEMA} only"
        )

    section = doc["gitleaks"]
    if not isinstance(section, dict):
        raise PolicyError("policy 'gitleaks' must be a JSON object")
    _refuse_forbidden_names(list(section))
    unknown = sorted(set(section) - _POLICY_GITLEAKS_KEYS)
    if unknown:
        raise PolicyError(f"unknown key(s) under 'gitleaks': {unknown}")
    if "fingerprints" not in section:
        raise PolicyError("policy 'gitleaks' must carry 'fingerprints'")

    raw = section["fingerprints"]
    if not isinstance(raw, list):
        raise PolicyError("policy 'gitleaks.fingerprints' must be a list")
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise PolicyError(f"fingerprint is not a string: {item!r}")
        if "\n" in item or "\r" in item:
            raise PolicyError(
                "fingerprint carries a newline; one fingerprint may never "
                "become two ignore-file lines"
            )
        if any(ch in _CTRL_OTHER for ch in item):
            raise PolicyError("fingerprint carries a control character")
        if not item:
            raise PolicyError("fingerprint is empty")
        if len(item) > _FINGERPRINT_MAX_LEN:
            raise PolicyError(
                f"fingerprint exceeds {_FINGERPRINT_MAX_LEN} characters"
            )
        if not _FINGERPRINT_CHARSET.match(item):
            raise PolicyError(f"fingerprint has a disallowed character: {item!r}")
        if item in seen:
            raise PolicyError(f"duplicate fingerprint: {item!r}")
        seen.add(item)
    return {"schema": _SCHEMA, "gitleaks": {"fingerprints": list(raw)}}


def load_policy(path: Path) -> dict[str, Any]:
    """Read and validate the policy at *path*.  Size is checked before the
    read, and the read is strict UTF-8."""
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise PolicyError(f"policy is unreadable: {exc}") from None
    if size > _POLICY_MAX_BYTES:
        raise PolicyError(
            f"policy exceeds {_POLICY_MAX_BYTES} bytes ({size}); refused "
            f"before it is read"
        )
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise PolicyError(f"policy is not readable strict UTF-8: {exc}") from None
    return parse_policy(text)


# --- version parsing and mode selection --------------------------------------

#: ``[0-9]`` and not ``\d``: ``\d`` matches Unicode decimal digits, so a
#: candidate reporting Devanagari or fullwidth digits would parse.
_VERSION_RE = re.compile(r"\A(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")


def parse_version(text: str) -> tuple[int, int, int] | None:
    """Parse an **exact** ``X.Y.Z``.  Anything else -- a ``v`` prefix, two
    components, a prerelease suffix, surrounding whitespace or a newline, a
    leading zero, a trailing character, a control character, non-ASCII digits
    -- returns ``None``, and ``None`` means *unmeasured*, not *probably fine*."""
    if not isinstance(text, str):
        return None
    match = _VERSION_RE.match(text)
    if match is None:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))


#: The adapter's ``--version`` banner, anchored at **both** ends against the
#: same exact ``X.Y.Z`` shape the parser accepts.  Unanchored, a modified build
#: announcing ``gitleaks version 8.30.1-dirty`` would reduce to ``8.30.1`` and
#: an unmeasured artifact would read as a measured one.
_VERSION_BANNER_RE = re.compile(
    r"\Agitleaks version (0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z"
)


def extract_version(text: str) -> str:
    """Reduce an adapter ``--version`` line to the version string it carries.

    The adapter prints ``gitleaks version 8.30.1`` for ``--version`` and a bare
    ``8.30.1`` for its ``version`` subcommand; ``parse_version`` accepts only
    the bare form.  Without a named step between the probe and the parser the
    two are specified independently, and every run against the shape the
    adapter actually emits refuses as *unmeasured* before any leg executes.

    **Total, and it loosens nothing.**  Any text that is not exactly the banner
    is returned unchanged, so ``parse_version`` stays the single arbiter of
    what counts as measured and ``None`` keeps meaning *unmeasured*."""
    if not isinstance(text, str):
        return text
    match = _VERSION_BANNER_RE.match(text)
    if match is None:
        return text
    return f"{match.group(1)}.{match.group(2)}.{match.group(3)}"


def platform_key() -> tuple[str, str]:
    """The ``(system, machine)`` half of an admitted-artifact key."""
    return (platform.system().lower(), platform.machine().lower())


class ModeChoice(NamedTuple):
    """The outcome of mode selection.  ``mode`` is ``"full"``, ``"reduced"`` or
    ``None``; ``None`` means *refuse without executing a scan leg*."""

    mode: str | None
    result: int | None
    reason: str


def select_mode(
    version_text: str,
    digest: str | None,
    key: tuple[str, str],
    admissions: dict[tuple[str, str, str], Admission] | None = None,
) -> ModeChoice:
    """Map a self-reported version plus a measured digest onto a mode.

    Two cases that must never collapse into one:

    * **digest MISMATCH** -- a digest *is* recorded for this
      ``(version, platform, architecture)`` and the resolved binary is not it.
      That is a contradiction: DEGRADED (20), no scan leg runs, never reduced,
      never full, never CLEAN.
    * **digest ABSENT** -- no digest is recorded for this
      ``(version, platform, architecture)``.  That is the ordinary *unadmitted*
      case: the reduced-provenance path, which can never reach 0.
    """
    admitted = _ADMITTED_ARTIFACTS if admissions is None else admissions
    parsed = parse_version(version_text)
    if parsed is None:
        return ModeChoice(
            None, _AGG_INCOMPLETE,
            f"adapter version {version_text!r} is not an exact X.Y.Z; the "
            f"version is unmeasured, so no scan leg was run",
        )
    if parsed[0] != _SUPPORTED_MAJOR:
        return ModeChoice(
            None, _AGG_INCOMPLETE,
            f"adapter major {parsed[0]} is outside the measured major "
            f"{_SUPPORTED_MAJOR}; no scan leg was run",
        )
    full_key = (version_text, key[0], key[1])
    admission = admitted.get(full_key)
    if admission is None:
        return ModeChoice(
            "reduced", None,
            f"no admitted artifact is recorded for {full_key}; reduced "
            f"provenance -- this run cannot report CLEAN",
        )
    if digest is None or digest != admission.sha256:
        return ModeChoice(
            None, _AGG_DEGRADED,
            f"admitted artifact digest mismatch for {full_key}: recorded "
            f"{admission.sha256[:12]}..., resolved "
            f"{(digest or 'unmeasured')[:12]}...; no scan leg was run",
        )
    return ModeChoice(
        "full", None,
        f"admitted artifact {full_key} matched digest "
        f"{admission.sha256[:12]}... (evidence {admission.evidence})",
    )


# --- the aggregate -----------------------------------------------------------


def aggregate(results: list[int]) -> int:
    """``20 > 10 > 5 > 0``.  A finding is never hidden by an incomplete
    sibling leg, which is the whole reason this is a precedence and not a
    minimum."""
    worst = _AGG_CLEAN
    for result in results:
        if _PRECEDENCE[result] > _PRECEDENCE[worst]:
            worst = result
    return worst


class LegOutcome(NamedTuple):
    """One scan question's answer.  ``result`` is ``None`` for a NOT
    APPLICABLE leg, which contributes nothing to the aggregate."""

    leg: str
    result: int | None
    status: str
    reason: str
    findings: tuple[dict[str, Any], ...] = ()


def _escape(value: Any) -> str:
    """Render *value* so it cannot become a terminal control or forge a report
    line.  ``ensure_ascii=True`` escapes C0/C1 controls, newlines, ANSI escapes
    and bidi code points into their ``\\uXXXX`` forms rather than emitting the
    raw byte."""
    return json.dumps(value, ensure_ascii=True, sort_keys=True)


# --- the executable trust boundary -------------------------------------------
#: The complete set of host executables this module trusts.  Enumerated rather
#: than generalized, so a reader can audit it: the adapter, and Git -- which the
#: runner invokes for the pre-execution configuration screen and which the
#: adapter invokes **transitively** for the history leg.
TRUST_ROOTS = ("gitleaks", "git")

#: Cap on the bytes hashed when digesting a resolved executable.
_DIGEST_MAX_BYTES = 512 * 1024 * 1024
_DIGEST_CHUNK = 1024 * 1024

#: Outer deadlines.  The adapter's own ``--timeout`` is set strictly shorter
#: than the outer scan deadline: equal deadlines make the inner timeout
#: unobservable.
_VERSION_TIMEOUT = 30
_SCAN_TIMEOUT = 900
_ADAPTER_TIMEOUT = _SCAN_TIMEOUT - 60
_SCREEN_TIMEOUT = 60


class MissingExecutable(Exception):
    """The executable is not on the trusted host path.  **INCOMPLETE (5)** --
    absence is never clean, and it is never DEGRADED either: *absent* versus
    *present but unsound* is the contract."""


class Degraded(Exception):
    """A refusal, or a result the runner cannot trust.  **DEGRADED (20)**."""


class Resolved(NamedTuple):
    name: str
    lexical: str
    resolved: str
    directory: str
    digest: str


def _is_inside(candidate: str, root: str) -> bool:
    try:
        return os.path.commonpath([candidate, root]) == root
    except ValueError:  # different roots, or relative-vs-absolute
        return False


def file_digest(path: str) -> str:
    """SHA-256 of *path*, streamed and bounded.  A file larger than the cap is
    a refusal, never a truncated hash."""
    digest = hashlib.sha256()
    read = 0
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(_DIGEST_CHUNK)
            if not chunk:
                break
            read += len(chunk)
            if read > _DIGEST_MAX_BYTES:
                raise Degraded(
                    f"executable {path!r} exceeds {_DIGEST_MAX_BYTES} bytes; "
                    f"refusing rather than hashing a prefix"
                )
            digest.update(chunk)
    return digest.hexdigest()


def resolve_executable(name: str, target: Path, path_env: str | None) -> Resolved:
    """Resolve *name* from the **trusted host environment** and validate its
    shape and containment.

    Validated: absolute; a regular file; the executable bit set; and **neither
    the lexical nor the resolved path inside the tree under check**.  A
    package-manager symlink is fine when both paths are outside; a symlink
    whose target resolves into the candidate tree is refused -- exactly the case
    the lexical check alone lets through.

    This is **shape and containment validation, not provenance**."""
    found = shutil.which(name, path=path_env)
    if not found:
        raise MissingExecutable(
            f"{name!r} was not found on the trusted host path; the scan did "
            f"not run"
        )
    lexical = os.path.abspath(found)
    resolved = os.path.realpath(lexical)
    roots = {os.path.realpath(str(target)), os.path.abspath(str(target))}
    for label, candidate in (("lexical", lexical), ("resolved", resolved)):
        if not os.path.isabs(candidate):
            raise Degraded(f"{name!r} {label} path is not absolute: {candidate!r}")
        for root in roots:
            if _is_inside(candidate, root):
                raise Degraded(
                    f"{name!r} {label} path {candidate!r} is inside the tree "
                    f"under check ({root!r}); the candidate tree may not "
                    f"choose the executable"
                )
    if not os.path.isfile(resolved):
        raise Degraded(
            f"{name!r} resolves to {resolved!r}, which is not a regular file"
        )
    if not os.access(resolved, os.X_OK):
        raise Degraded(f"{name!r} at {resolved!r} carries no executable bit")
    return Resolved(name, lexical, resolved, os.path.dirname(resolved),
                    file_digest(resolved))


def revalidate(exe: Resolved, target: Path) -> None:
    """Re-validate immediately before invocation.

    The accepted residual is a **same-user race on a trusted checkout** between
    this moment and ``exec``, not a containment claim -- and it is narrower than
    the residual it replaces, because a swapped binary must also reproduce a
    measured digest.  ``name`` remains the canonical reporting label; the
    selected lexical basename is the lookup name so an explicit admission
    candidate is revalidated as that same file."""
    selected_name = os.path.basename(exe.lexical)
    again = resolve_executable(
        selected_name, target, os.path.dirname(exe.lexical))
    if again.lexical != exe.lexical or again.resolved != exe.resolved:
        raise Degraded(
            f"{exe.name!r} path drifted between validation and invocation: "
            f"{exe.resolved!r} -> {again.resolved!r}"
        )
    if again.digest != exe.digest:
        raise Degraded(
            f"{exe.name!r} content drifted between validation and invocation: "
            f"{exe.digest[:12]}... -> {again.digest[:12]}..."
        )


def select_git_reader_token(git: Resolved, target: Path) -> Any:
    """Bind helper reads to the exact Git identity already selected by sweep."""
    try:
        token = _GIT_READ.select_git(
            str(target), path_value=os.path.dirname(git.lexical))
    except _GIT_READ.GitReadError:
        raise Degraded(
            "the verified Git reader could not select the sweep executable"
        ) from None
    if token is None:
        raise Degraded(
            "the verified Git reader could not select the sweep executable"
        )
    normalize = lambda value: os.path.normcase(os.path.normpath(
        os.path.abspath(value)))
    if (normalize(token.lexical) != normalize(git.lexical)
            or normalize(token.resolved) != normalize(git.resolved)
            or token.digest != git.digest):
        raise Degraded(
            "the host Git identity changed before verified reads"
        )
    return token


def _read_failure(action: str, result: Any) -> Degraded:
    if result.reason == "executable-changed-before-launch":
        return Degraded(
            "the host Git executable drifted between validation and "
            f"invocation before {action}; refusing"
        )
    return Degraded(f"the host Git {action} was unavailable; refusing")


def probe_version(exe: Resolved, env: dict[str, str], target: Path) -> str:
    """Record the adapter's ``--version`` output.

    A ``--version`` that fails, times out or emits nothing is **present but
    unsound**: DEGRADED (20), not INCOMPLETE."""
    try:
        proc = _supervised_process(
            [exe.resolved, "--version"], exe, target, env,
            _GIT_READ._neutral_cwd(str(target)), _VERSION_TIMEOUT,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Degraded(f"{exe.name!r} --version could not be run: {exc}") from None
    if proc.returncode != 0:
        raise Degraded(
            f"{exe.name!r} --version exited {proc.returncode}; the adapter is "
            f"present but unsound"
        )
    try:
        text = proc.stdout.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded(f"{exe.name!r} --version output is not valid UTF-8") from None
    first = text.splitlines()[0].strip() if text.strip() else ""
    if not first:
        raise Degraded(f"{exe.name!r} --version emitted nothing")
    return first


def child_env(
    mode: str, git: Resolved | None, empty_dir: str,
    empty_config: str | None = None, git_shim_dir: str | None = None,
) -> dict[str, str]:
    """Build the child environment from an **allowlist**, never a denylist.

    Because the base is an allowlist, **every** inherited ``GIT_*``,
    ``GITLEAKS_*``, proxy, Python-import, pager and prompt variable is dropped
    by construction rather than by name -- a denylist that misses one is the
    failure mode this shape removes.

    **Full mode** gets a minimal ``PATH`` containing *only* the verified Git
    directory -- the adapter needs Git for the history leg and nothing else.
    **Reduced mode** gets an **off-tree empty directory**, so Git is neither
    resolved nor reachable: that is what makes reduced mode structurally unable
    to answer the history question rather than merely declining to."""
    if mode == "full" and git is not None:
        path = git_shim_dir or git.directory
    else:
        path = empty_dir
    env = {
        "PATH": path,
        "HOME": empty_dir,
        "LC_ALL": "C",
        "TZ": "UTC",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": empty_config or os.devnull,
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_CONFIG_COUNT": str(len(_COUNTED_GIT_CONFIG)),
    }
    for index, (key, value) in enumerate(_COUNTED_GIT_CONFIG):
        env[f"GIT_CONFIG_KEY_{index}"] = key
        env[f"GIT_CONFIG_VALUE_{index}"] = value
    return env


# --- the candidate-configuration boundary ------------------------------------
#: Counted Git config keys forced onto every child.  ``GIT_CONFIG_COUNT``
#: entries behave like ``-c`` and outrank repository-local config, which matters
#: precisely because *the adapter* spawns Git, so the runner cannot pass ``-c``
#: itself.
#:
#: **This is defence in depth over the keys it names.  It is NOT a boundary.**
#: Measured: a candidate steps around it with one ``include.path`` line, or one
#: ``includeIf``, needing no new Git version and no exotic key; and Git offers
#: **no** way to disable the repository-local tier -- there is no
#: ``GIT_CONFIG_LOCAL``, and ``GIT_CONFIG_NOSYSTEM`` + ``GIT_CONFIG_GLOBAL`` +
#: ``GIT_CONFIG_SYSTEM`` together leave it live.  What bounds the configuration
#: surface is :func:`screen_local_config`.
_COUNTED_GIT_CONFIG: tuple[tuple[str, str], ...] = (
    ("core.useReplaceRefs", "false"),   # refs/replace/<sha> forges history
    ("core.hooksPath", os.devnull),     # a hook is candidate-supplied execution
    ("core.fsmonitor", "false"),        # a monitor program runs during status
    ("core.pager", "cat"),
    ("core.quotePath", "false"),
    ("diff.external", ""),
    ("protocol.allow", "never"),
    ("protocol.file.allow", "never"),
)

#: The screen's own command.  ``--includes`` is load-bearing: **measured**, a
#: listing without it shows ``include.path=...`` and *neither* injected key, so
#: a screen written the obvious way is silently defeated.
_SCREEN_ARGV_TAIL = (
    "config", "--list", "--local", "--includes", "--show-origin", "-z",
)
_SCREEN_MAX_BYTES = 256 * 1024

#: How many offending key names one refusal may name before it elides the rest
#: and says how many it elided.  Offending names are candidate-controlled text
#: entering a durable sink, so the refusal's *size* must not be
#: candidate-steerable; ten is enough for an operator to recognize the
#: offending family.  ``_SCREEN_MAX_BYTES`` bounds the input, this bounds the
#: report.
_SCREEN_MAX_NAMED_KEYS = 10

#: The **source-owned** inert allowlist for repository-local configuration.
#: Deny-by-default: anything not named here refuses before execution.  Not
#: policy-controlled.
_INERT_LOCAL_KEYS = frozenset({
    "core.repositoryformatversion", "core.filemode", "core.bare",
    "core.logallrefupdates", "core.ignorecase", "core.precomposeunicode",
    "core.symlinks", "core.sharedrepository",
})
#: Inert key *families* an ordinary repository carries.  Refusing these would
#: make the screen unusable on real trees, which is the over-refusal failure
#: mode that gets a security control switched off.  None of them is a program
#: reference: transport is pinned inert by ``protocol.allow=never`` and no leg
#: fetches.
#:
#: **Deny-by-default is on the variable, not the subsection.**  A Git key is
#: ``section.subsection.variable``, Git stores the subsection verbatim, and
#: what can reference a program is the variable -- ``branch.<anything>.remote``
#: is a tracking string whatever ``<anything>`` is.  Fencing the subsection
#: with ``[^.]+`` bought no security property and refused legal names: measured,
#: ``git checkout -b v1.2`` writes ``branch.v1.2.remote`` and the screen
#: refused the checkout before any leg ran.  The subsection is an anchored
#: greedy ``.+``; the variable stays a closed named set.  ``.`` does not match
#: a newline, so a newline-bearing key still refuses.
_INERT_LOCAL_PATTERNS = (
    re.compile(r"\Aextensions\.[a-z0-9]+\Z"),
    re.compile(
        r"\Aremote\..+\.(url|fetch|pushurl|mirror|tagopt|glab-resolved)\Z"
    ),
    re.compile(r"\Abranch\..+\.(remote|merge|rebase|vscode-merge-base)\Z"),
)

_IGNORE_FILENAME = ".gitleaksignore"


def _key_is_inert(key: str) -> bool:
    if key in _INERT_LOCAL_KEYS:
        return True
    return any(pattern.match(key) for pattern in _INERT_LOCAL_PATTERNS)


def refuse_candidate_ignore_files(target: Path) -> None:
    """Refuse **before execution** when the candidate tree carries a
    ``.gitleaksignore`` anywhere -- regular file or symlink, at any depth.

    Required because the adapter loads the target's ignore file *even when*
    ``--gitleaks-ignore-path`` names a trusted empty file, and exposes no
    observed switch to disable that.  The walk does **not** follow symlinks."""
    for root, dirnames, filenames in os.walk(str(target), followlinks=False):
        for name in list(dirnames) + list(filenames):
            if name == _IGNORE_FILENAME:
                raise Degraded(
                    f"the candidate tree carries {os.path.join(root, name)!r}; "
                    f"the adapter loads it even when a trusted empty ignore "
                    f"path is named, so the run is refused before execution"
                )


def parse_screen_output(raw: bytes) -> list[tuple[str, str]]:
    """Parse ``git config --list --local --includes --show-origin -z`` into
    ``(origin, key)`` pairs.  An unexpected shape is a refusal, never a
    best-effort parse."""
    if not raw:
        return []
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded("the configuration listing is not valid UTF-8") from None
    fields = text.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    if len(fields) % 2 != 0:
        raise Degraded(
            f"the configuration listing has an unexpected shape "
            f"({len(fields)} fields); refusing rather than guessing"
        )
    pairs: list[tuple[str, str]] = []
    for index in range(0, len(fields), 2):
        origin = fields[index]
        key = fields[index + 1].split("\n", 1)[0]
        pairs.append((origin, key))
    return pairs


def _discover_git_common_dir(
    git: Resolved, git_token: Any, target: Path
) -> Path:
    """Hardened discovery of the repository's actual common/config directory
    -- an injected include cannot reach it.

    A **linked worktree's** ``.git`` is a *file* naming the main repository's
    per-worktree metadata directory, not the directory that holds the local
    config the screen must bound; ``(target / ".git").resolve()`` names the
    wrong boundary for a linked worktree and every legitimate local-config key
    then reports an origin "outside" it.  Parsing that gitfile ad hoc against
    candidate-controlled bytes is refused in favour of asking Git, which
    already resolves the common directory correctly for both an ordinary
    repository and a linked worktree.

    ``--path-format=absolute`` (Git >= 2.31) removes the remaining ambiguity:
    without it, a worktree whose ``commondir`` file stores a relative path can
    report a path relative to the worktree's own git-dir rather than this
    process's cwd, and re-deriving that relationship by hand would be exactly
    the ad hoc parsing this function exists to avoid.  A Git older than 2.31
    refuses the flag, and this function DEGRADES rather than falling back to
    a weaker computation.

    Revalidates the sweep's resolved executable before delegating the exact
    bound helper token; the helper revalidates that token immediately before
    launch."""
    revalidate(git, target)
    result = _recorded_read(
        "runner", "common-dir",
        lambda: _GIT_READ.run_git(
            str(target),
            ("rev-parse", "--path-format=absolute", "--git-common-dir"),
            executable=git_token, timeout=_SCREEN_TIMEOUT, output_limit=4096,
        ))
    if result.state != "completed" or result.returncode != 0:
        raise _read_failure("common-directory discovery", result)
    try:
        text = result.stdout.decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Degraded(
            "the git-common-dir discovery output is not valid UTF-8"
        ) from None
    if text.endswith("\r\n"):
        line = text[:-2]
    elif text.endswith("\n"):
        line = text[:-1]
    else:
        line = text
    if not line or "\n" in line or "\r" in line:
        raise Degraded(
            "the git-common-dir discovery returned empty or multiple lines"
        )
    candidate = Path(line)
    if not candidate.is_absolute():
        raise Degraded(
            f"the git-common-dir discovery returned a non-absolute path "
            f"{line!r}; refusing rather than guessing"
        )
    return candidate.resolve()


def screen_local_config(
    git: Resolved, git_token: Any, target: Path,
    *, _common_dir_out: list[Path] | None = None,
) -> list[tuple[str, str]]:
    """**Deny-by-default pre-execution screen** over the candidate's
    *include-expanded* repository-local configuration.

    Refuses on any key outside the source-owned inert allowlist, on any origin
    file that resolves outside the repository's **actual common/config
    directory** -- discovered by :func:`_discover_git_common_dir` so an
    ordinary repository and a linked worktree are both handled correctly
    -- which is how an ``include.path`` or ``includeIf`` injection
    presents, and on a listing that fails, times out or exceeds a byte cap.

    Runs through the helper's fixed closed environment, with the exact same
    selected Git identity used by the sweep. Measured: a hostile
    ``core.pager`` does **not** execute, so the screen's own Git call does not
    hand control to candidate configuration.

    The residual is the same **snapshot** race the ignore-file refusal accepts,
    and the screen bounds *configuration* -- not everything a candidate
    repository controls."""
    git_dir = _discover_git_common_dir(git, git_token, target)
    if _common_dir_out is not None:
        _common_dir_out.append(git_dir)
    revalidate(git, target)
    result = _recorded_read(
        "runner", "config",
        lambda: _GIT_READ.run_git(
            str(target), tuple(_SCREEN_ARGV_TAIL),
            executable=git_token, timeout=_SCREEN_TIMEOUT,
            output_limit=min(_SCREEN_MAX_BYTES, _GIT_READ.CONFIG_MAX_BYTES),
        ))
    if result.state != "completed" or result.returncode != 0:
        raise _read_failure("repository configuration screen", result)
    if len(result.stdout) > _SCREEN_MAX_BYTES:
        raise Degraded(
            f"the configuration listing exceeds {_SCREEN_MAX_BYTES} bytes; "
            f"refused"
        )
    pairs = parse_screen_output(result.stdout)
    #: Non-inert keys accumulate; the two origin checks above them do not.
    #: A screen that stopped at the first non-inert key made an operator fix
    #: one key, re-run, and meet the next -- and it *masked* an injected origin
    #: sitting behind that first refusal.  The origin checks stay
    #: first-failure: an escape already detected must not be followed by more
    #: ``resolve()`` calls on candidate-controlled origin strings.
    non_inert: list[str] = []
    for origin, key in pairs:
        if not origin.startswith("file:"):
            raise Degraded(
                f"configuration key {key!r} has a non-file origin {origin!r}"
            )
        origin_path = origin[len("file:"):]
        candidate = Path(origin_path)
        if not candidate.is_absolute():
            candidate = target / origin_path
        resolved_origin = candidate.resolve()
        if not _is_inside(str(resolved_origin), str(git_dir)):
            raise Degraded(
                f"configuration key {key!r} comes from {str(resolved_origin)!r}, "
                f"outside the candidate's .git/ directory -- an include or "
                f"includeIf injection; refused before execution"
            )
        if not _key_is_inert(key):
            non_inert.append(key)
    if non_inert:
        named = non_inert[:_SCREEN_MAX_NAMED_KEYS]
        elided = len(non_inert) - len(named)
        tail = (
            f"; {elided} further key(s) not named" if elided else ""
        )
        raise Degraded(
            f"repository-local configuration key(s) {named!r} are not on the "
            f"reviewed inert allowlist; refused before execution{tail}"
        )
    return pairs


# --- the output contract ------------------------------------------------------
_REPORT_MAX_BYTES = 8 * 1024 * 1024
_MAX_FINDINGS = 5000
_STDERR_DIAGNOSTIC_BYTES = 512

#: The **only** fields selected out of an adapter result.  Secret, Match,
#: Author, Email, Message and Date are never selected -- a secrets scanner that
#: harvests secrets into a JSON artifact and a terminal report is the one
#: failure mode in which this module would be strictly worse than not existing.
_SELECTED_FIELDS = ("RuleID", "File", "StartLine", "Commit", "Fingerprint")

#: Fields that must never appear in any sink -- the summary, the human report or
#: the child document.  They are simply never **selected**; their presence in
#: the adapter's own output is ordinary and is not itself a defect.
FORBIDDEN_RESULT_FIELDS = ("Secret", "Match", "Author", "Email", "Message")

#: The subset that ``--redact=100`` is supposed to have emptied.  A live value
#: here means the redaction did not happen, which is a report the runner cannot
#: trust -- distinct from the fields above, which are metadata rather than
#: secrets and are excluded by selection rather than by refusal.
_MUST_BE_REDACTED = ("Secret", "Match")

#: Adapter exit codes this runner has a documented meaning for.  Anything else
#: is DEGRADED: an undocumented exit is not a clean scan.
#:
#: **The adapter overloads exit 1.**  Measured on 8.30.1 darwin/arm64: a clean
#: scan exits ``0``, findings under ``--exit-code 42`` exit ``42``, an invalid
#: ``--timeout`` value exits ``1`` and an unknown flag exits ``126``.  Left at
#: ``1``, a usage error and a findings result are the same code, and the
#: admission ceremony's argv guard can never fire on the case it was written
#: for.  ``_EXIT_FINDINGS`` is the value ``_leg_argv`` pins with
#: ``--exit-code``; the two move together or the contract is broken.
_EXIT_NO_FINDINGS = 0
_EXIT_FINDINGS = 42

_REDACTION_MARKER = "REDACTED"
_TRIAGE_FIELD_MAX = 512


def _redaction_is_intact(secret: Any, match: Any) -> bool:
    """``--redact=100`` is requested; for Gitleaks 8.30.1 require
    ``Secret == "REDACTED"`` and a string ``Match`` containing that exact
    marker.  ``Match`` is treated as tainted and discarded wholesale."""
    if not isinstance(secret, str) or secret != _REDACTION_MARKER:
        return False
    if not isinstance(match, str) or _REDACTION_MARKER not in match:
        return False
    return True


def _sanitize_triage_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)[1:-1][:_TRIAGE_FIELD_MAX]


def read_report(path: str) -> list[dict[str, Any]]:
    """Read and validate an adapter report.

    The file's **size is checked before the read**, so an oversized report is
    refused rather than loaded; the parse is the standard library's; the
    result-list shape and field types are validated rather than ``.get()``-ed
    with defaults; and only :data:`_SELECTED_FIELDS` are carried forward."""
    if not os.path.exists(path):
        raise Degraded(f"the adapter wrote no report at {path!r}")
    try:
        size = os.path.getsize(path)
    except OSError as exc:
        raise Degraded(f"the adapter report is unreadable: {exc}") from None
    if size > _REPORT_MAX_BYTES:
        raise Degraded(
            f"the adapter report is {size} bytes, over the "
            f"{_REPORT_MAX_BYTES}-byte cap; refused without reading it"
        )
    try:
        with open(path, "rb") as handle:
            raw = handle.read(_REPORT_MAX_BYTES + 1)
    except OSError as exc:
        raise Degraded(f"the adapter report could not be read: {exc}") from None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise Degraded("the adapter report is not valid UTF-8") from None
    if not text.strip():
        return []
    try:
        doc = json.loads(text)
    except ValueError as exc:
        raise Degraded(f"the adapter report is not valid JSON: {exc}") from None
    if not isinstance(doc, list):
        raise Degraded(
            f"the adapter report is a {type(doc).__name__}, not a result list; "
            f"an unknown shape is degraded, never clean"
        )
    if len(doc) > _MAX_FINDINGS:
        raise Degraded(
            f"the adapter reported {len(doc)} results, over the "
            f"{_MAX_FINDINGS} cap; refused"
        )
    findings: list[dict[str, Any]] = []
    for index, item in enumerate(doc):
        if not isinstance(item, dict):
            raise Degraded(f"adapter result {index} is not an object")
        for field in ("RuleID", "File", "Fingerprint"):
            if not isinstance(item.get(field), str):
                raise Degraded(
                    f"adapter result {index} has no string {field!r}; the "
                    f"result shape is not the one this runner validated"
                )
        if not isinstance(item.get("StartLine"), int) or isinstance(
            item.get("StartLine"), bool
        ):
            raise Degraded(f"adapter result {index} has no integer 'StartLine'")
        if "Commit" in item and item["Commit"] is not None and not isinstance(item["Commit"], str):
            raise Degraded(f"adapter result {index} has a non-string 'Commit'")
        if not _redaction_is_intact(item.get("Secret"), item.get("Match")):
            raise Degraded(
                f"adapter result {index} carries an unredacted secret or missing "
                f"redaction marker; the report is not trustworthy and no finding "
                f"is relayed"
            )
        findings.append({
            "rule": _sanitize_triage_str(item["RuleID"]),
            "path": _sanitize_triage_str(item["File"]),
            "line": item["StartLine"],
            "commit": _sanitize_triage_str(item["Commit"] or ""),
            "fingerprint": _sanitize_triage_str(item["Fingerprint"]),
        })
    return findings


def _diagnostic(raw: bytes) -> str:
    """A **bounded, escaped, opaque** diagnostic.  No child stdout or stderr is
    ever relayed verbatim: forged status text on either stream must not be able
    to read as this runner's own output."""
    return _escape(raw[:_STDERR_DIAGNOSTIC_BYTES].decode("utf-8", "replace"))


def _history_discovery(
    target: Path, common_dir: Path | None = None,
) -> dict[str, Any]:
    """Filesystem-only discovery for facts and for the shallow-clone /
    non-Git-export determination, both of which a ref-file presence check
    answers correctly.

    **``has_refs`` is advisory only** -- kept in the returned facts for
    observability, never for classification.  A commit held only by a
    detached ``HEAD`` whose only branch has been deleted carries no
    ``refs/heads`` entry and no ``packed-refs`` line, so this heuristic alone
    misreads a repository that plainly has history as having none.  The
    authoritative answer to "does a commit exist at all" is
    :func:`probe_reachable_commit`, which asks Git's own object model instead
    of inferring from ref-file presence."""
    git_dir = target / ".git"
    ref_root = common_dir if (git_dir.is_file() and common_dir is not None) else git_dir
    heads = ref_root / "refs" / "heads"
    has_refs = (ref_root / "packed-refs").exists() or (
        heads.is_dir() and any(heads.rglob("*"))
    )
    shallow = (git_dir / "shallow").exists() or (
        common_dir is not None and (common_dir / "shallow").exists()
    )
    return {
        "git_dir_present": git_dir.exists(),
        "shallow": shallow,
        "has_refs": bool(has_refs),
    }


def probe_reachable_commit(
    git: Resolved, git_token: Any, target: Path
) -> bool:
    """Authoritative determination, from Git's own object model, of whether
    the candidate has a reachable commit.

    ``git rev-parse --verify -q HEAD^{commit}`` answers correctly regardless
    of *how* a commit is reachable: exit ``0`` means a commit exists (a
    detached ``HEAD`` with its branch deleted included), exit ``1`` means
    ``HEAD`` does not resolve to one (an unborn repository -- genuinely no
    applicable input), and any other outcome is a result this runner does not
    trust enough to classify either way.

    Revalidates the resolved path and content **immediately** before passing
    the bound helper token. The helper revalidates it again before launch."""
    revalidate(git, target)
    result = _recorded_read(
        "runner", "commit",
        lambda: _GIT_READ.run_git(
            str(target), ("rev-parse", "--verify", "-q", "HEAD^{commit}"),
            executable=git_token, timeout=_SCREEN_TIMEOUT, output_limit=4096,
        ))
    if result.state != "completed":
        raise _read_failure("commit-reachability probe", result)
    if result.returncode == 0:
        return True
    if result.returncode == 1:
        return False
    raise Degraded(
        "the commit-reachability probe had an undocumented result; refusing"
    )


def classify_leg(
    leg: str, mode: str, returncode: int, report_path: str, stderr: bytes,
) -> LegOutcome:
    """Map one leg's exit code and report onto the aggregate space.

    Reduced mode can reach ``10`` and ``20``; it can **never** reach ``0`` and
    never describes itself as offline-verified.

    **``stderr`` is accepted and deliberately never read.**  Every reason
    below is runner-owned text carrying the numeric exit or signal and nothing
    from the adapter.  ``_diagnostic`` bounds and escapes; it does **not**
    redact, and bounding arbitrary bytes does not make secret material
    non-secret.  Both branches below run *before* ``read_report``, so a relay
    here put unredacted adapter bytes into ``LegOutcome.reason`` and from there
    into the summary JSON, the human report and the child document -- the sinks
    ``FORBIDDEN_RESULT_FIELDS`` exists to close.  The parameter stays so the
    invariant has something to be tested against."""
    if returncode < 0:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          f"the adapter died on signal {-returncode}; no "
                          f"adapter output is relayed into this record")
    if returncode not in (_EXIT_NO_FINDINGS, _EXIT_FINDINGS):
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          f"the adapter exited {returncode}, which this runner "
                          f"has no documented meaning for; no adapter output "
                          f"is relayed into this record")
    try:
        findings = read_report(report_path)
    except Degraded as exc:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED", str(exc))
    if findings:
        if returncode != _EXIT_FINDINGS:
            return LegOutcome(
                leg, _AGG_DEGRADED, "DEGRADED",
                f"the adapter exited {returncode} while reporting findings; "
                f"the result is not trustworthy",
            )
        return LegOutcome(
            leg, _AGG_FINDINGS, "FINDINGS",
            f"{len(findings)} validated finding(s)", tuple(findings),
        )
    if returncode == _EXIT_FINDINGS:
        return LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                          "the adapter signalled findings and reported none; "
                          "the result is not trustworthy")
    if mode == "reduced":
        return LegOutcome(
            leg, _AGG_INCOMPLETE, "INCOMPLETE",
            "no finding, but the adapter version is not admitted on this "
            "platform: reduced provenance cannot report CLEAN, and this run is "
            "not offline-verified",
        )
    return LegOutcome(leg, _AGG_CLEAN, "CLEAN", "no validated finding")


def _adapter_seam(context: dict[str, Any]) -> list[LegOutcome]:
    """Execute the adapter's legs and classify each one."""
    exe: Resolved = context["adapter"]
    target: Path = context["target"]
    env: dict[str, str] = context["env"]
    mode: str = context["mode"]
    private = context.get("windows_private")
    relay = context.get("windows_relay")
    if relay is not None:
        if private is not None and private != relay.private:
            raise Degraded("the Windows relay and reports have different private workspaces")
        private = relay.private
    legs: list[LegOutcome] = []
    for leg, argv, report in context["legs"]:
        try:
            hold_report_dir = nullcontext()
            if private is not None:
                hold_report_dir = _win_private_open(
                    Path(report).parent, target=target, directory=True,
                    protected_root=private.root)
            with hold_report_dir:
                if relay is not None:
                    proc = _supervised_process(
                        argv, exe, target, env, context["cwd"], _SCAN_TIMEOUT, windows_relay=relay)
                else:
                    proc = _supervised_process(
                        argv, exe, target, env, context["cwd"], _SCAN_TIMEOUT,
                        context.get("git_shim"), context.get("git_interpreter"))
                hold_report = nullcontext()
                if private is not None and proc.returncode in (_EXIT_NO_FINDINGS, _EXIT_FINDINGS):
                    hold_report = _win_private_open(
                        report, target=target, directory=False, protected_root=private.root)
                with hold_report:
                    outcome = classify_leg(leg, mode, proc.returncode, report, proc.stderr or b"")
        except Degraded as exc:
            legs.append(LegOutcome(
                leg, _AGG_DEGRADED, "DEGRADED", str(exc),
            ))
            continue
        except (OSError, subprocess.SubprocessError) as exc:
            legs.append(LegOutcome(leg, _AGG_DEGRADED, "DEGRADED",
                                   f"adapter invocation failed: {exc}"))
            continue
        legs.append(outcome)
    record = context.get("invocation_log")
    invocation_id = context.get("invocation_id")
    if record and invocation_id:
        problem = _invocation_log_problem(
            record, invocation_id, bool(context.get("remote_urls_present")),
            bool(context.get("require_log")),
            context.get("required_scenario", "production"),
            private=private,
        )
        if problem:
            return [LegOutcome(row.leg, _AGG_DEGRADED, "DEGRADED", problem)
                    for row in legs]
    return legs


def summarize(
    target: Path,
    policy_path: Path,
    legs: list[LegOutcome],
    mode: str | None,
    mode_reason: str,
    adapter_facts: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The deterministic summary.  The human report is a rendering of *this*
    validated structure and never of scanner text."""
    scored = [leg.result for leg in legs if leg.result is not None]
    return {
        "schema": _SCHEMA,
        "capability": _CAPABILITY,
        "contract": _CONTRACT,
        "evidence_mode": _EVIDENCE_MODE,
        "adapter": _ADAPTER,
        "target": str(target),
        "policy": str(policy_path),
        "mode": mode,
        "mode_reason": mode_reason,
        "adapter_facts": dict(adapter_facts or {}),
        "legs": [
            {
                "leg": leg.leg,
                "result": leg.result,
                "status": leg.status,
                "reason": leg.reason,
                "finding_count": len(leg.findings),
            }
            for leg in legs
        ],
        "result": aggregate(scored),
        "residuals": list(RESIDUALS),
    }


#: Residuals printed with every run.  A residual that lives only in a doctrine
#: file an adopter may never open is a shelf artifact.
RESIDUALS = (
    "This is a tripwire on a trusted checkout, not a proof and not a reviewer "
    "for untrusted changes.",
    "Host executables are validated for shape and containment, never for "
    "provenance: v1 does not authenticate them.",
    "The pre-execution screens (candidate ignore file, repository-local "
    "configuration) are snapshots; a same-user delete/create race between the "
    "screen and execution is accepted, not closed.",
    "The repository-local configuration screen bounds configuration only, and "
    "the counted Git config keys are defence in depth over the keys they name "
    "-- not a boundary.",
)


def render_report(summary: dict[str, Any]) -> str:
    """Render the validated summary.  Every interpolated string goes through
    ``_escape``; no child stdout or stderr is ever relayed."""
    lines = [
        f"[portable] adapter={_ADAPTER} mode={_escape(summary['mode'])}",
        f"[portable] target={_escape(summary['target'])}",
        f"[portable] mode-reason: {_escape(summary['mode_reason'])}",
    ]
    for name in sorted(summary["adapter_facts"]):
        lines.append(
            f"[portable] fact {name}={_escape(summary['adapter_facts'][name])}"
        )
    for leg in summary["legs"]:
        status = leg["status"]
        result = "n/a" if leg["result"] is None else str(leg["result"])
        lines.append(
            f"[portable] leg={_escape(leg['leg'])} status={status} "
            f"result={result} reason={_escape(leg['reason'])}"
        )
        if leg["finding_count"]:
            lines.append(
                f"[portable]   finding_count={leg['finding_count']}"
            )
    for residual in summary["residuals"]:
        lines.append(f"[portable] residual: {residual}")
    lines.append(f"[portable] aggregate={summary['result']}")
    return "\n".join(lines)


def child_document(summary: dict[str, Any]) -> dict[str, Any]:
    """The ``security-verification`` child document -- one bounded strict-UTF-8
    JSON document, with ``details`` under its own bounded schema."""
    return {
        "schema": _SCHEMA,
        "capability": _CAPABILITY,
        "contract": _CONTRACT,
        "evidence_mode": _EVIDENCE_MODE,
        "result": summary["result"],
        "details": {
            "adapter": summary["adapter"],
            "mode": summary["mode"],
            "mode_reason": summary["mode_reason"],
            "legs": [
                {
                    "leg": leg["leg"],
                    "result": leg["result"],
                    "status": leg["status"],
                    "reason": leg["reason"],
                    "finding_count": leg["finding_count"],
                }
                for leg in summary["legs"]
            ],
        },
    }


# --- the version-admission apparatus (Decision Condition 1) -------------------
#: Options every leg must carry.  The matrix refuses a candidate that does not
#: accept the runner-owned argv, because a candidate that rejects a suppression
#: or redaction control is not the tool this contract was measured against.
REQUIRED_LEG_OPTIONS = (
    "--config", "--gitleaks-ignore-path", "--ignore-gitleaks-allow",
    "--redact=100", "--no-color", "--no-banner", "--report-format",
    "--report-path", "--max-archive-depth=0", "--max-decode-depth=0",
)

#: The confirmation argument.  Its name states the act in words rather than
#: reading as a verbosity switch.
CONFIRM_FLAG = "--confirm-executing-an-unadmitted-binary"

#: The rows the admission matrix measures for **each** subcommand.  The runner
#: depends on the candidate's exit contract -- a findings result and a usage
#: error must be different codes -- so an admission records that contract
#: measured against *this* candidate rather than assumed from its major.  A
#: record missing a row is refused: an incomplete measurement is not a weaker
#: admission, it is no admission.
MATRIX_SCENARIOS = ("clean", "planted_finding", "invalid_argv")

#: The controlled invalid element the third row sends.  ``--timeout`` is
#: declared ``int``, so a non-integer is refused during argument parsing before
#: any candidate content is read: the row measures a usage error without
#: scanning anything.
_MATRIX_INVALID_TIMEOUT = "--timeout=cairn-not-an-integer"

#: The planted-finding fixture's shape.  A fresh high-entropy value in the
#: shape the default ruleset's ``generic-api-key`` rule matches; measured on
#: 8.30.1, ``--redact=100`` empties both ``Secret`` and ``Match``.
#:
#: **Not a published example credential.**  The default ruleset allowlists
#: AWS's own documented ``AKIAIOSFODNN7EXAMPLE``, so a matrix planted with it
#: scans clean and the row reads as a passing scan of a tree that had nothing
#: to find -- a silently wrong measurement, which is worse than a missing one.
_PLANTED_FIXTURE_TEMPLATE = 'api_key = "%s"\n'

_CANARY_ENV = "CAIRN_PORTABLE_NETWORK_CANARY"


class _Canary:
    """A loopback listener the matrix exposes as a proxy and as an explicit
    canary address.

    **Bounded, and the bound is stated in the record**: it observes a candidate
    that honours proxy environment variables or connects to the advertised
    address, plus every remote-capable Git subcommand through the logging shim.
    It is **not** a sandbox and does not establish absence of egress."""

    def __init__(self) -> None:
        import socket  # noqa: PLC0415
        import threading  # noqa: PLC0415

        self.hits = 0
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self.address = "%s:%d" % self._sock.getsockname()
        self._stop = False

        def serve() -> None:
            while not self._stop:
                try:
                    conn, _addr = self._sock.accept()
                except OSError:
                    return
                self.hits += 1
                conn.close()

        self._thread = threading.Thread(target=serve, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop = True
        try:
            self._sock.close()
        except OSError:
            pass


class _WindowsPrivateAPI:
    """Create and inspect private local Windows files by held handle."""

    def __init__(self) -> None:
        import ctypes as C
        from ctypes import wintypes as W

        if os.name != "nt" or C.sizeof(C.c_void_p) != 8:
            raise Degraded("Windows private file APIs are unavailable")
        handle = C.c_void_p

        class UnicodeString(C.Structure):
            _fields_ = [("length", W.USHORT), ("capacity", W.USHORT),
                        ("buffer", handle)]

        class ObjectAttributes(C.Structure):
            _fields_ = [("length", W.ULONG), ("parent", handle),
                        ("name", C.POINTER(UnicodeString)), ("flags", W.ULONG),
                        ("descriptor", handle), ("quality_of_service", handle)]

        class IoStatus(C.Structure):
            _fields_ = [("status", handle), ("information", C.c_size_t)]

        class FileInfo(C.Structure):
            _fields_ = [("attributes", W.DWORD), ("created", W.FILETIME),
                        ("accessed", W.FILETIME), ("written", W.FILETIME),
                        ("volume", W.DWORD), ("size_high", W.DWORD),
                        ("size_low", W.DWORD), ("links", W.DWORD),
                        ("id_high", W.DWORD), ("id_low", W.DWORD)]

        class AclSize(C.Structure):
            _fields_ = [("count", W.DWORD), ("used", W.DWORD), ("free", W.DWORD)]

        if (C.sizeof(UnicodeString), C.sizeof(ObjectAttributes),
                C.sizeof(IoStatus), C.sizeof(FileInfo)) != (16, 48, 16, 52):
            raise Degraded("Windows private file ABI is unavailable")
        self.C, self.W = C, W
        self.UnicodeString, self.ObjectAttributes = UnicodeString, ObjectAttributes
        self.IoStatus, self.FileInfo, self.AclSize = IoStatus, FileInfo, AclSize
        try:
            self.nt = C.WinDLL("ntdll.dll", winmode=0x800, use_last_error=True)
            self.kernel = C.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
            self.advapi = C.WinDLL("advapi32.dll", winmode=0x800, use_last_error=True)
            self._bind()
        except (AttributeError, OSError) as exc:
            raise Degraded("Windows private file APIs are unavailable") from exc
        self.user_sid = self._current_user()
        self.trusted_sids = {self.user_sid, "S-1-5-18", "S-1-5-32-544"}

    def _bind(self) -> None:
        C, W = self.C, self.W
        H, D = C.c_void_p, W.DWORD
        pointer, dword = C.POINTER(H), C.POINTER(D)
        bindings = (
            (self.nt, "NtCreateFile", C.c_int32, [pointer, D, C.POINTER(self.ObjectAttributes),
             C.POINTER(self.IoStatus), H, D, D, D, D, H, D]),
            (self.kernel, "CloseHandle", W.BOOL, [H]),
            (self.kernel, "GetCurrentThread", H, []),
            (self.kernel, "GetCurrentProcess", H, []),
            (self.kernel, "GetFileType", D, [H]),
            (self.kernel, "GetFileInformationByHandle", W.BOOL, [H, C.POINTER(self.FileInfo)]),
            (self.kernel, "WriteFile", W.BOOL, [H, H, D, dword, H]),
            (self.kernel, "GetFinalPathNameByHandleW", D, [H, W.LPWSTR, D, D]),
            (self.kernel, "GetDriveTypeW", W.UINT, [W.LPCWSTR]),
            (self.kernel, "QueryDosDeviceW", D, [W.LPCWSTR, W.LPWSTR, D]),
            (self.kernel, "CreateFileW", H, [W.LPCWSTR, D, D, H, D, D, H]),
            (self.kernel, "GetVolumeInformationByHandleW", W.BOOL,
             [H, W.LPWSTR, D, dword, dword, dword, W.LPWSTR, D]),
            (self.kernel, "LocalFree", H, [H]),
            (self.advapi, "OpenThreadToken", W.BOOL, [H, D, W.BOOL, pointer]),
            (self.advapi, "OpenProcessToken", W.BOOL, [H, D, pointer]),
            (self.advapi, "GetTokenInformation", W.BOOL, [H, C.c_int, H, D, dword]),
            (self.advapi, "ConvertSidToStringSidW", W.BOOL, [H, C.POINTER(W.LPWSTR)]),
            (self.advapi, "ConvertStringSecurityDescriptorToSecurityDescriptorW",
             W.BOOL, [W.LPCWSTR, D, pointer, dword]),
            (self.advapi, "GetSecurityInfo", D, [H, C.c_int, D, pointer, pointer,
                                                pointer, pointer, pointer]),
            (self.advapi, "GetSecurityDescriptorControl", W.BOOL,
             [H, C.POINTER(W.WORD), dword]),
            (self.advapi, "GetAclInformation", W.BOOL, [H, H, D, C.c_int]),
            (self.advapi, "GetAce", W.BOOL, [H, D, pointer]),
        )
        for library, name, result, arguments in bindings:
            function = getattr(library, name)
            function.restype = result
            function.argtypes = arguments

    def _sid_text(self, sid: int) -> str:
        text = self.W.LPWSTR()
        if not sid or not self.advapi.ConvertSidToStringSidW(sid, self.C.byref(text)):
            raise Degraded("a Windows private file SID is unavailable")
        try:
            return text.value
        finally:
            self.kernel.LocalFree(self.C.cast(text, self.C.c_void_p))

    def _current_user(self) -> str:
        C, W = self.C, self.W
        token = C.c_void_p()
        if self.advapi.OpenThreadToken(self.kernel.GetCurrentThread(), 0x8, True,
                                       C.byref(token)):
            self.kernel.CloseHandle(token)
            raise Degraded("Windows private files refuse impersonation")
        if C.get_last_error() != 1008 or not self.advapi.OpenProcessToken(
                self.kernel.GetCurrentProcess(), 0x8, C.byref(token)):
            raise Degraded("the Windows process token is unavailable")
        try:
            size = W.DWORD()
            if (self.advapi.GetTokenInformation(token, 1, None, 0, C.byref(size))
                    or C.get_last_error() != 122 or not 16 <= size.value <= 4096):
                raise Degraded("the Windows process user is unavailable")
            buf = C.create_string_buffer(size.value)
            if not self.advapi.GetTokenInformation(token, 1, buf, size, C.byref(size)):
                raise Degraded("the Windows process user is unavailable")
            return self._sid_text(C.c_void_p.from_buffer(buf).value)
        finally:
            self.kernel.CloseHandle(token)

    @contextmanager
    def descriptor(self, directory: bool) -> Iterator[int]:
        flags = "OICI" if directory else ""
        user = self.user_sid
        sddl = (f"O:{user}D:P(A;{flags};FA;;;{user})"
                f"(A;{flags};FA;;;SY)(A;{flags};FA;;;BA)")
        descriptor = self.C.c_void_p()
        if not self.advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(
                sddl, 1, self.C.byref(descriptor), None):
            raise Degraded("the Windows private DACL could not be created")
        try:
            yield descriptor.value
        finally:
            self.kernel.LocalFree(descriptor)

    def require_local_drive(self, root: str) -> None:
        mapping = self.C.create_unicode_buffer(1024)
        if (self.kernel.GetDriveTypeW(root) != 3
                or not self.kernel.QueryDosDeviceW(root[:2], mapping, len(mapping))
                or not re.fullmatch(r"\\Device\\HarddiskVolume[0-9]+", mapping.value,
                                    flags=re.IGNORECASE)):
            raise Degraded("Windows private files require a local disk without drive aliases")

    @contextmanager
    def volume_root(self, root: str) -> Iterator[int]:
        """Open a DOS volume root with Win32 directory semantics."""
        self.require_local_drive(root)
        # READ_CONTROL | FILE_READ_ATTRIBUTES; OPEN_EXISTING;
        # FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT.
        handle = self.kernel.CreateFileW(root, 0x20080, 3, None, 3, 0x02200000, None)
        if not handle or handle == self.C.c_void_p(-1).value:
            raise Degraded(f"the Windows private volume could not be opened ({self.C.get_last_error()})")
        try:
            self.verify_path(handle, root, directory=True)
            self.require_ntfs(handle)
            yield handle
        finally:
            self.kernel.CloseHandle(handle)

    @contextmanager
    def open(self, name: str, path: str, parent: int, *, directory: bool,
             descriptor: int | None = None, append: bool = False) -> Iterator[int]:
        C = self.C
        text = C.create_unicode_buffer(name)
        length = len(name.encode("utf-16-le"))
        native_name = self.UnicodeString(length, length + 2, C.cast(text, C.c_void_p))
        attrs = self.ObjectAttributes(C.sizeof(self.ObjectAttributes), parent,
                                      C.pointer(native_name), 0x40, descriptor, None)
        ios, handle = self.IoStatus(), C.c_void_p()
        # Read attributes, READ_CONTROL and SYNCHRONIZE. Files also get read
        # data, and exclusively created files get write data. Omit delete sharing.
        access = 0x00120080
        if not directory:
            access |= 0x3 if descriptor else 0x1
            if append:
                access |= 0x4  # FILE_APPEND_DATA, without FILE_WRITE_DATA
        create = descriptor is not None
        # Open the reparse point itself, synchronously. A directory create
        # cannot combine FILE_OPEN_NO_RECALL with FILE_DIRECTORY_FILE.
        options = 0x00200020 | ((0x1 if create else 0) if directory else 0x40)
        if not (directory and create):
            options |= 0x00400000
        status = self.nt.NtCreateFile(C.byref(handle), access, C.byref(attrs),
                                      C.byref(ios), None, 0, 3, 2 if create else 1,
                                      options, None, 0)
        if status or not handle.value:
            raise Degraded(f"a Windows private path could not be opened (0x{status & 0xffffffff:08x})")
        try:
            self.verify_path(handle, path, directory)
            yield handle.value
        finally:
            self.kernel.CloseHandle(handle)

    def verify_path(self, handle: int, path: str, directory: bool) -> None:
        C = self.C
        info = self.FileInfo()
        invalid_attrs = 0x400 | 0x40 | 0x1000 | 0x40000 | 0x400000
        if (self.kernel.GetFileType(handle) != 1
                or not self.kernel.GetFileInformationByHandle(handle, C.byref(info))
                or info.attributes & invalid_attrs
                or bool(info.attributes & 0x10) != directory
                or (not directory and info.links != 1)):
            raise Degraded("a Windows private path is linked or has an unexpected type")
        final = C.create_unicode_buffer(32768)
        length = self.kernel.GetFinalPathNameByHandleW(handle, final, len(final), 0)
        final_path = final.value
        if (not 0 < length < len(final) or not final_path.startswith("\\\\?\\")
                or os.path.normcase(final_path[4:]) != os.path.normcase(path)):
            raise Degraded("a Windows private path resolved to an unexpected name")

    def require_ntfs(self, handle: int) -> None:
        fs = self.C.create_unicode_buffer(32)
        if (not self.kernel.GetVolumeInformationByHandleW(
                handle, None, 0, None, None, None, fs, len(fs)) or fs.value != "NTFS"):
            raise Degraded("Windows private files require NTFS")

    def append(self, handle: int, data: bytes) -> None:
        written = self.W.DWORD()
        buffer = self.C.create_string_buffer(data)
        if (not self.kernel.WriteFile(handle, buffer, len(data), self.C.byref(written), None)
                or written.value != len(data)):
            raise Degraded("the private Git invocation record write was incomplete")

    def verify_acl(self, handle: int, *, directory: bool, protected: bool) -> None:
        C, W = self.C, self.W
        owner, dacl, descriptor = C.c_void_p(), C.c_void_p(), C.c_void_p()
        result = self.advapi.GetSecurityInfo(handle, 1, 0x5, C.byref(owner), None,
                                             C.byref(dacl), None, C.byref(descriptor))
        try:
            if result or not dacl.value or not descriptor.value:
                raise Degraded("the Windows private DACL is unavailable")
            owner_sid = self._sid_text(owner.value)
            owners = {self.user_sid} if protected else self.trusted_sids
            control, revision = W.WORD(), W.DWORD()
            if (owner_sid not in owners or not self.advapi.GetSecurityDescriptorControl(
                    descriptor, C.byref(control), C.byref(revision))
                    or (protected and not control.value & 0x1000)):
                raise Degraded("Windows private file ownership or inheritance is unsafe")
            size = self.AclSize()
            if (not self.advapi.GetAclInformation(dacl, C.byref(size), C.sizeof(size), 2)
                    or not 8 <= size.used <= 65535 or not 1 <= size.count <= 1024):
                raise Degraded("the Windows private DACL has an invalid size")
            self._verify_aces(dacl, size, directory)
        finally:
            if descriptor.value:
                self.kernel.LocalFree(descriptor)

    def _verify_aces(self, dacl: Any, size: Any, directory: bool) -> None:
        C = self.C
        caller_access = 0
        for index in range(size.count):
            entry = C.c_void_p()
            if not self.advapi.GetAce(dacl, index, C.byref(entry)):
                raise Degraded("a Windows private access entry is unavailable")
            if not entry.value or not dacl.value + 8 <= entry.value <= dacl.value + size.used - 16:
                raise Degraded("a Windows private access entry has an invalid size")
            kind, flags, ace_size = self._ace_header(entry)
            if (kind != 0 or flags & ~0x1f or ace_size < 16 or ace_size % 4
                    or entry.value + ace_size > dacl.value + size.used):
                raise Degraded("a Windows private access entry is not a simple allow entry")
            sid_size = 8 + 4 * C.c_uint8.from_address(entry.value + 9).value
            if sid_size > ace_size - 8:
                raise Degraded("a Windows private access entry has an invalid SID")
            sid = self._sid_text(entry.value + 8)
            if sid not in self.trusted_sids:
                raise Degraded("a Windows private access entry grants access to a foreign SID")
            inheritable = flags & 7 == 3  # Both inheritance bits, without NO_PROPAGATE.
            if sid == self.user_sid and not flags & 0x8 and (not directory or inheritable):
                caller_access |= C.c_uint32.from_address(entry.value + 4).value
        if caller_access & 0x001f01ff != 0x001f01ff:
            raise Degraded("the Windows caller lacks full private access")

    def _ace_header(self, entry: Any) -> tuple[int, int, int]:
        raw = self.C.string_at(entry, 4)
        return raw[0], raw[1], int.from_bytes(raw[2:4], "little")


@contextmanager
def _win_private_ancestors(
    path: str | Path, *, target: Path, protected_root: Path | None = None,
) -> Iterator[tuple[_WindowsPrivateAPI, str, int]]:
    """Hold a local NTFS parent chain without delete sharing until use ends."""
    api = _WindowsPrivateAPI()
    value = os.fspath(path)
    drive, rest = os.path.splitdrive(value)
    if (not re.fullmatch(r"[A-Za-z]:", drive) or not rest.startswith("\\")
            or value != os.path.normpath(value) or "\x00" in value):
        raise Degraded("a Windows private path must use canonical local spelling")
    try:
        chain = _GIT_READ._component_chain(value)
        target_path = os.path.abspath(target)
        exclusions = (*_GIT_READ.worktree_exclusions(target_path), target_path,
                      os.path.realpath(target_path, strict=True))
        _GIT_READ._assert_off_target(value, value, exclusions)
    except (_GIT_READ.GitReadError, OSError) as exc:
        raise Degraded("the Windows private path failed the off-target check") from exc
    if len(chain) < 2 or any(
            re.search(r'[<>:"/\\|?*]|[ .]$', os.path.basename(piece))
            for piece in chain[1:]):
        raise Degraded("a Windows private path component is invalid")
    root_index = None
    if protected_root is not None:
        ancestors = [os.path.normcase(item) for item in chain[1:-1]]
        root = os.path.normcase(os.fspath(protected_root))
        if root not in ancestors:
            raise Degraded("the Windows path is outside its protected workspace")
        root_index = ancestors.index(root)
    with ExitStack() as held:
        parent = held.enter_context(api.volume_root(chain[0]))
        for index, ancestor in enumerate(chain[1:-1]):
            parent = held.enter_context(api.open(os.path.basename(ancestor), ancestor,
                                                 parent, directory=True))
            if root_index is not None and index >= root_index:
                api.verify_acl(parent, directory=True, protected=index == root_index)
        yield api, value, parent


def _win_private_verify(api: _WindowsPrivateAPI, handle: int, path: str, *,
                        directory: bool, protected: bool) -> None:
    """Verify the object opened inside the held path, without following aliases."""
    api.verify_path(handle, path, directory)
    api.verify_acl(handle, directory=directory, protected=protected)


@contextmanager
def _win_private_create(path: str | Path, *, target: Path,
                        directory: bool) -> Iterator[int]:
    """Exclusively create a protected object and hold it through its first use."""
    with _win_private_ancestors(path, target=target) as (api, value, parent):
        with api.descriptor(directory) as descriptor:
            with api.open(os.path.basename(value), value, parent, directory=directory,
                          descriptor=descriptor) as handle:
                _win_private_verify(api, handle, value, directory=directory, protected=True)
                yield handle


@contextmanager
def _win_private_open(
    path: str | Path, *, target: Path, directory: bool,
    protected_root: Path | None = None, require_protected: bool = False,
) -> Iterator[int]:
    """Hold a verified private input or an output inherited under a private root."""
    with _win_private_ancestors(path, target=target, protected_root=protected_root) as (
            api, value, parent):
        with api.open(os.path.basename(value), value, parent, directory=directory) as handle:
            _win_private_verify(api, handle, value, directory=directory,
                                protected=protected_root is None or require_protected)
            yield handle


_INVOCATION_LOG_MAX_BYTES = 1 << 20
_INVOCATION_LOG_MAX_RECORDS = 4096
_INVOCATION_RECORD_MAX_BYTES = 4096
_INVOCATION_OPERATIONS = frozenset({"version", "log", "url", "config",
                                    "common-dir", "commit"})


class _WindowsInvocation(NamedTuple):
    target: Path
    root: Path


_ACTIVE_INVOCATION: tuple[str, str, _WindowsInvocation | None] | None = None


@contextmanager
def _private_sweep_workspace(target: Path) -> Iterator[str]:
    with tempfile.TemporaryDirectory(prefix="cairn-portable-") as parent:
        if sys.platform == "win32":
            root = Path(parent) / "private"
            with _win_private_create(root, target=target, directory=True):
                yield str(root)
        else:
            yield parent


def _create_invocation_log(path: str, private: _WindowsInvocation | None = None) -> None:
    """Create this run's private, bounded invocation record."""
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with _win_private_ancestors(path, target=private.target,
                                    protected_root=private.root) as (api, value, parent):
            with api.descriptor(False) as descriptor:
                with api.open(os.path.basename(value), value, parent, directory=False,
                              descriptor=descriptor) as handle:
                    _win_private_verify(api, handle, value, directory=False, protected=True)
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise Degraded("the private Git invocation record is not owner-only")
    finally:
        os.close(fd)


def _append_invocation(path: str, invocation_id: str, source: str,
                       operation: str, phase: str, *, scenario: str | None = None,
                       state: str = "",
                       code: int | None = None, reason: str = "",
                       private: _WindowsInvocation | None = None) -> None:
    row = {"id": invocation_id, "source": source, "operation": operation,
           "phase": phase}
    if scenario is not None:
        row["scenario"] = scenario
    if phase == "outcome":
        row.update(state=state, code=code, reason=reason)
    data = json.dumps(row, ensure_ascii=True, sort_keys=True).encode("ascii") + b"\n"
    if len(data) > _INVOCATION_RECORD_MAX_BYTES:
        raise Degraded("a Git invocation record exceeded its fixed size cap")
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with _win_private_ancestors(path, target=private.target,
                                    protected_root=private.root) as (api, value, parent):
            with api.open(os.path.basename(value), value, parent, directory=False,
                          append=True) as handle:
                _win_private_verify(api, handle, value, directory=False, protected=True)
                _check_invocation_capacity(_invocation_bytes(path, private), data)
                api.append(handle, data)
        return
    try:
        prior = _invocation_bytes(path, private)
    except Exception:
        raise Degraded("the private Git invocation record is unreadable") from None
    _check_invocation_capacity(prior, data)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise Degraded("the private Git invocation record changed identity")
        if os.write(fd, data) != len(data):
            raise Degraded("the private Git invocation record write was incomplete")
    finally:
        os.close(fd)


def _check_invocation_capacity(prior: bytes, record: bytes) -> None:
    if (len(prior) + len(record) > _INVOCATION_LOG_MAX_BYTES
            or prior.count(b"\n") >= _INVOCATION_LOG_MAX_RECORDS):
        raise Degraded("the private Git invocation record reached its fixed cap")


def _invocation_bytes(path: str, private: _WindowsInvocation | None) -> bytes:
    if os.name == "nt":
        if private is None:
            raise Degraded("the Windows invocation record requires a private workspace")
        with _win_private_open(path, target=private.target, directory=False,
                               protected_root=private.root, require_protected=True):
            raw, _, _ = _GIT_READ._checked_bytes(path, _INVOCATION_LOG_MAX_BYTES)
            return raw
    raw, _, _ = _GIT_READ._checked_bytes(path, _INVOCATION_LOG_MAX_BYTES)
    return raw


def _recorded_read(source: str, operation: str, call):
    active = _ACTIVE_INVOCATION
    if active is None:
        return call()
    path, invocation_id, private = active
    _append_invocation(path, invocation_id, source, operation, "start", private=private)
    try:
        result = call()
    except BaseException:
        _append_invocation(path, invocation_id, source, operation, "outcome",
                           state="failed", code=3, reason="read-failed", private=private)
        raise
    state = getattr(result, "state", "completed")
    code = getattr(result, "returncode", 0)
    reason = ("" if state == "completed" and code == 0 else
              "no-commit" if operation == "commit" and state == "completed"
              and code == 1 else "read-failed")
    _append_invocation(path, invocation_id, source, operation, "outcome",
                       state=state, code=code, reason=reason, private=private)
    return result


def _invocation_log_problem(path: str, invocation_id: str,
                            remote_urls_present: bool,
                            require_log: bool,
                            required_scenario: str | None = None, *,
                            private: _WindowsInvocation | None = None) -> str | None:
    try:
        raw = _invocation_bytes(path, private)
        if os.name != "nt":
            info = os.stat(path, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077:
                return "the private Git invocation record permissions changed"
        if len(raw) > _INVOCATION_LOG_MAX_BYTES:
            return "the private Git invocation record exceeds its cap"
        if raw and not raw.endswith(b"\n"):
            return "the private Git invocation record ends with an incomplete row"
        lines = raw[:-1].split(b"\n") if raw else []
        if len(lines) > _INVOCATION_LOG_MAX_RECORDS:
            return "the private Git invocation record exceeds its record cap"
        pending: dict[tuple[str, str, str | None], int] = {}
        operations: list[tuple[str, str, str | None, int | None, str]] = []
        for line in lines:
            if len(line) > _INVOCATION_RECORD_MAX_BYTES:
                return "a private Git invocation record exceeds its record cap"
            def unique_object(pairs):
                result = {}
                for key, value in pairs:
                    if key in result:
                        raise ValueError("duplicate key")
                    result[key] = value
                return result
            row = json.loads(line.decode("ascii", "strict"),
                             object_pairs_hook=unique_object)
            if not isinstance(row, dict) or row.get("id") != invocation_id:
                return "a Git invocation record is malformed or belongs to another run"
            source, operation, phase = (row.get("source"), row.get("operation"),
                                        row.get("phase"))
            scenario = row.get("scenario")
            if source not in ("runner", "shim") or not isinstance(operation, str):
                return "a Git invocation record has an unknown source or operation"
            allowed_scenarios = {"production"} | {
                f"{leg}:{name}" for leg in ("current-tree", "history")
                for name in MATRIX_SCENARIOS
            }
            if ((source == "runner" and scenario is not None)
                    or (source == "shim" and scenario not in allowed_scenarios)):
                return "a Git invocation record has an invalid scenario"
            allowed = ({"version", "common-dir", "config", "commit"}
                       if source == "runner" else {"version", "log", "url", "unknown"})
            if operation not in allowed:
                return "a Git invocation record has an unknown operation"
            start_shape = {"id", "source", "operation", "phase"}
            if scenario is not None:
                start_shape.add("scenario")
            if phase == "start" and set(row) == start_shape:
                key = (source, operation, scenario)
                pending[key] = pending.get(key, 0) + 1
            elif phase == "outcome" and pending.get((source, operation, scenario), 0):
                outcome_shape = {"id", "source", "operation", "phase", "state",
                                 "code", "reason"}
                if scenario is not None:
                    outcome_shape.add("scenario")
                if set(row) != outcome_shape:
                    return "a Git invocation outcome has an invalid shape"
                state, code, reason = row["state"], row["code"], row["reason"]
                if state not in ("completed", "failed", "absent"):
                    return "a Git invocation outcome has an unknown state"
                if code is not None and (not isinstance(code, int) or isinstance(code, bool)):
                    return "a Git invocation outcome has an invalid exit code"
                if reason not in ("", "read-failed", "no-remote", "no-commit", "cancelled",
                                  "unsupported-operation", "shim-failed"):
                    return "a Git invocation outcome has an unknown reason"
                operations.append((source, operation, scenario, code, reason))
                key = (source, operation, scenario)
                pending[key] -= 1
                if not pending[key]:
                    del pending[key]
            else:
                return "a Git invocation record is out of order or duplicated"
        if pending:
            return "a Git invocation is missing its terminal record"
    except Exception:
        return "the private Git invocation record is absent, unreadable or malformed"
    if any(operation == "unknown" for _source, operation, _scenario, _code, _reason in operations):
        return "the adapter attempted an unsupported Git operation"
    if any(source == "runner" and reason
           and not (operation == "commit" and reason == "no-commit")
           for source, operation, _scenario, _code, reason in operations):
        return "a runner-owned Git read failed"
    shim = [(operation, scenario, code, reason)
            for source, operation, scenario, code, reason in operations
            if source == "shim"]
    if require_log and not any(op == "log" and scenario == required_scenario
                               and code == 0 and not reason
                               for op, scenario, code, reason in shim):
        return "the required Git history operation did not complete successfully"
    for operation, _scenario, code, reason in shim:
        if operation == "version" and (code != 0 or reason):
            return "the Git version operation failed"
        if operation == "log" and (code != 0 or reason):
            return "the Git history operation failed"
        if operation == "url":
            if code == 0 and not reason:
                continue
            if (code == 128 and reason == "no-remote"
                    and not remote_urls_present):
                continue
            return "the Git remote URL operation failed"
    return None


def _invocation_labels(path: str, invocation_id: str, *,
                       private: _WindowsInvocation | None = None) -> list[str]:
    """Return source-owned operation labels, without any argv or remote data."""
    raw = _invocation_bytes(path, private)
    labels = {
        f"{row['source']}:{row['operation']}"
        for line in raw.splitlines()
        for row in (json.loads(line.decode("ascii", "strict")),)
        if row.get("phase") == "outcome" and row.get("id") == invocation_id
    }
    return sorted(labels)


def _write_git_shim(path: str, git: Resolved, target: Path,
                    invocation_log: str, invocation_id: str,
                    remote_urls_present: bool, scenario: str,
                    history: _WindowsFrozenHistory | None = None) -> Resolved:
    """Materialize the fixed-operation shim from the verified helper buffer."""
    python = resolve_executable(sys.executable, target, os.path.dirname(sys.executable))
    revalidate(python, target)
    if not python.resolved.startswith(os.sep) or any(c.isspace() for c in python.resolved):
        raise Degraded("the isolated shim interpreter has no kernel-usable spelling")
    shebang = f"#!{python.resolved} -ISB\n"
    if len(shebang.encode("utf-8")) > 127:
        raise Degraded("the isolated shim interpreter exceeds the kernel shebang limit")
    source = _GIT_READ.__verified_source__
    pin = _GIT_READ.__verified_sha256__
    expected = (git.lexical, git.resolved, git.digest)
    shim_source = r'''@@SHEBANG@@
import base64, hashlib, json, os, signal, sys, types
_cancelled = False
def _cancel(_signum, _frame):
    global _cancelled
    _cancelled = True
for _sig in (signal.SIGTERM, signal.SIGINT, getattr(signal, "SIGHUP", signal.SIGTERM)):
    try:
        signal.signal(_sig, _cancel)
    except (OSError, ValueError):
        pass
_SOURCE = base64.b64decode("@@SOURCE@@", validate=True)
_PIN = "@@PIN@@"
if hashlib.sha256(_SOURCE).hexdigest() != _PIN:
    raise SystemExit(3)
_git_read = types.ModuleType("_cairn_sweep_git_read")
_git_read.__file__ = "<verified embedded Git reader>"
_git_read.__verified_source__ = _SOURCE
_git_read.__verified_sha256__ = _PIN
exec(compile(_SOURCE, _git_read.__file__, "exec", dont_inherit=True), _git_read.__dict__)
_git_read.bind_verified_source(_SOURCE, _PIN)
_TARGET = @@TARGET@@
_RECORD = @@RECORD@@
_RUN = @@RUN@@
_SCENARIO = @@SCENARIO@@
_GIT = @@GIT@@
_REMOTE_URLS = @@REMOTE@@
_FROZEN_REPO = @@FROZEN_REPO@@
_FROZEN_ROOTS = @@FROZEN_ROOTS@@
_MAX_BYTES = 1048576
_MAX_RECORDS = 4096
_MAX_RECORD = 4096
_git_read._CANCEL_CHECK = lambda: _cancelled
def _record(operation, phase, state="", code=None, reason=""):
    row = {"id": _RUN, "source": "shim", "operation": operation,
           "phase": phase, "scenario": _SCENARIO}
    if phase == "outcome":
        row.update(state=state, code=code, reason=reason)
    data = json.dumps(row, ensure_ascii=True, sort_keys=True).encode("ascii") + b"\n"
    if len(data) > _MAX_RECORD:
        raise SystemExit(3)
    prior, _key, _chain = _git_read._checked_bytes(_RECORD, _MAX_BYTES)
    if len(prior) + len(data) > _MAX_BYTES or prior.count(b"\n") >= _MAX_RECORDS:
        raise SystemExit(3)
    fd = os.open(_RECORD, os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if not __import__("stat").S_ISREG(info.st_mode) or info.st_mode & 0o077:
            raise SystemExit(3)
        if os.write(fd, data) != len(data):
            raise SystemExit(3)
    finally:
        os.close(fd)
def _same_git(token):
    return (token is not None and token.lexical == _GIT[0]
            and token.resolved == _GIT[1] and token.digest == _GIT[2])
def _run():
    argv = sys.argv[1:]
    if argv == ["--version"]:
        operation = "version"
        git_args = None
    elif (not _FROZEN_REPO and len(argv) == 10 and argv[0] == "-C" and argv[1] == _TARGET
          and argv[2:] == ["log", "-p", "-U0", "--all", "--full-history",
                           "--text", "--no-textconv", "--no-ext-diff"]):
        operation = "log"
        git_args = ("log", "-p", "-U0", "--all", "--full-history", "--text",
                    "--no-textconv", "--no-ext-diff")
    elif (_FROZEN_REPO and len(argv) == 11 and argv[0] == "-C" and argv[1] == _TARGET
          and argv[2:] == ["log", "-p", "-U0", "--full-history", "--root",
                           "--diff-merges=first-parent", "--text",
                           "--no-textconv", "--no-ext-diff"]):
        operation = "log"
        git_args = ("log", "-p", "-U0", "--full-history", "--root",
                    "--diff-merges=first-parent", "--text",
                    "--no-textconv", "--no-ext-diff", *_FROZEN_ROOTS, "--")
    elif argv == ["ls-remote", "--quiet", "--get-url"]:
        operation = "url"
        git_args = ("ls-remote", "--quiet", "--get-url")
    else:
        operation = "unknown"
        git_args = None
    _record(operation, "start")
    if operation == "unknown":
        _record(operation, "outcome", state="failed", code=2, reason="unsupported-operation")
        return 2
    try:
        repo_for_op = _FROZEN_REPO if (operation == "log" and _FROZEN_REPO) else _TARGET
        token = _git_read.select_git(repo_for_op, path_value=os.path.dirname(_GIT[0]))
        if not _same_git(token) or not _git_read._snapshot_still_matches(token):
            raise RuntimeError("git-identity-changed")
        if operation == "version":
            result = _git_read._version_probe(token, _TARGET, timeout=30)
        else:
            limit = (_git_read.HISTORY_MAX_BYTES if operation == "log"
                     else _git_read.ROOTS_MAX_BYTES)
            result = _git_read.run_git(
                repo_for_op, git_args, executable=token, timeout=10, output_limit=limit)
        if _cancelled:
            state, reason = "failed", "cancelled"
        elif result.state == "completed":
            state = "completed"
            reason = "no-remote" if operation == "url" and result.returncode == 128 else ""
            if operation == "url" and result.returncode == 128 and _REMOTE_URLS:
                state, reason = "failed", "read-failed"
        else:
            state, reason = "failed", "read-failed"
        _record(operation, "outcome", state=state, code=result.returncode, reason=reason)
        if result.stdout:
            sys.stdout.buffer.write(result.stdout)
            sys.stdout.buffer.flush()
        return result.returncode if result.returncode is not None else 3
    except BaseException:
        _record(operation, "outcome", state="failed", code=3, reason="shim-failed")
        return 3
if __name__ == "__main__":
    raise SystemExit(_run())
'''
    shim_source = (shim_source.replace("@@SHEBANG@@", shebang)
                   .replace("@@SOURCE@@", base64.b64encode(source).decode("ascii"))
                   .replace("@@PIN@@", pin)
                   .replace("@@TARGET@@", repr(str(target)))
                   .replace("@@RECORD@@", repr(invocation_log))
                   .replace("@@RUN@@", repr(invocation_id))
                   .replace("@@SCENARIO@@", repr(scenario))
                   .replace("@@GIT@@", repr(expected))
                   .replace("@@REMOTE@@", repr(remote_urls_present))
                   .replace("@@FROZEN_REPO@@", repr(str(history.repository) if history is not None else ""))
                   .replace("@@FROZEN_ROOTS@@", repr(tuple(history.roots) if history is not None else ())))
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o700)
    try:
        payload = shim_source.encode("utf-8")
        if len(payload) > 1 << 20:
            raise Degraded("the fixed Git shim exceeds its byte cap")
        if os.write(fd, payload) != len(payload):
            raise Degraded("the fixed Git shim write was incomplete")
    finally:
        os.close(fd)
    os.chmod(path, 0o700)
    return python


def _materialize_sweep_git_shim(workdir: str, target: Path, git: Resolved,
                                invocation_log: str, invocation_id: str,
                                remote_urls_present: bool,
                                scenario: str = "production",
                                history: _WindowsFrozenHistory | None = None) -> tuple[str, Resolved, Resolved]:
    if os.name != "posix":
        raise Degraded("full Git mediation is unavailable on this platform")
    parent = os.path.realpath(workdir, strict=True)
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ._assert_off_target(workdir, parent, exclusions)
    _GIT_READ._lstat_chain(parent)
    directory = os.path.join(parent, "git-shim")
    os.mkdir(directory, 0o700)
    rows = _GIT_READ._lstat_chain(directory)
    leaf = rows[-1]
    if (not stat.S_ISDIR(leaf.st_mode) or leaf.st_mode & 0o077
            or os.path.realpath(directory) != directory):
        raise Degraded("the owned Git shim directory failed validation")
    _GIT_READ._assert_off_target(directory, os.path.realpath(directory), exclusions)
    shim = os.path.join(directory, "git")
    python = _write_git_shim(shim, git, target, invocation_log, invocation_id,
                             remote_urls_present, scenario, history=history)
    _GIT_READ._checked_bytes(shim, 1 << 20)
    lexical = os.path.abspath(shim)
    resolved = os.path.realpath(lexical, strict=True)
    _GIT_READ._assert_off_target(lexical, resolved, exclusions)
    executable = Resolved("git", lexical, resolved, os.path.dirname(resolved),
                          file_digest(resolved))
    revalidate(executable, target)
    return directory, executable, python


_WINDOWS_LOG_OPTS = ("--full-history", "--root", "--diff-merges=first-parent",
                     "--text", "--no-textconv", "--no-ext-diff")
_WINDOWS_WORKER_MAX = 1 << 20


class _WindowsFrozenHistory(NamedTuple):
    """Controller-attested store and immutable peeled commit roots."""
    repository: Path
    root: Path
    authority: Path
    roots: tuple[str, ...]


class _WindowsGitRelay(NamedTuple):
    executable: Resolved
    interpreter: Resolved
    worker: Path
    worker_digest: str
    private: _WindowsInvocation


def _windows_shim_operation(
    operation: str, git: Resolved, private: _WindowsInvocation, record: str,
    invocation_id: str, scenario: str, remote_urls_present: bool,
    history: _WindowsFrozenHistory | None,
) -> int:
    """Run one relay operation in the scanner's inherited Windows Job."""
    if operation not in {"version", "url", "log"}:
        operation = "unknown"
    arguments = (record, invocation_id, "shim", operation)
    _append_invocation(*arguments, "start", scenario=scenario, private=private)
    if operation == "unknown":
        _append_invocation(*arguments, "outcome", scenario=scenario, private=private,
                           state="failed", code=2, reason="unsupported-operation")
        return 2
    try:
        revalidate(git, private.target)
        if operation == "log":
            if history is None:
                raise Degraded("frozen history has not been bound to the Windows relay")
            with _win_private_open(history.repository, target=history.authority,
                                   directory=True, protected_root=history.root):
                token = select_git_reader_token(git, history.repository)
                result = _GIT_READ.run_git(
                    str(history.repository),
                    ("log", "-p", "-U0", *_WINDOWS_LOG_OPTS, *history.roots, "--"),
                    executable=token, timeout=10, output_limit=_GIT_READ.HISTORY_MAX_BYTES)
        else:
            token = select_git_reader_token(git, private.target)
            if operation == "version":
                result = _GIT_READ._version_probe(token, str(private.target), timeout=30)
            else:
                result = _GIT_READ.run_git(
                    str(private.target), ("ls-remote", "--quiet", "--get-url"),
                    executable=token, timeout=10, output_limit=_GIT_READ.ROOTS_MAX_BYTES)
        code = result.returncode
        state, reason = result.state, ""
        if state != "completed":
            state, reason = "failed", "read-failed"
        elif operation == "url" and code == 128 and not remote_urls_present:
            reason = "no-remote"
        elif code != 0:
            state, reason = "failed", "read-failed"
        if state == "completed" and result.stdout:
            if sys.stdout.buffer.write(result.stdout) != len(result.stdout):
                raise Degraded("the Windows Git relay output was incomplete")
            sys.stdout.buffer.flush()
    except (Degraded, _GIT_READ.GitReadError, OSError, ValueError):
        state, code, reason = "failed", 3, "shim-failed"
    _append_invocation(*arguments, "outcome", scenario=scenario, private=private,
                       state=state, code=code, reason=reason)
    return code if state == "completed" and code is not None else 3


_WINDOWS_RELAY_SOURCE = r'''
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;

static class CairnGit {
    [StructLayout(LayoutKind.Sequential)]
    struct StartupInfo {
        public uint Size;
        public IntPtr Reserved, Desktop, Title;
        public uint X, Y, Width, Height, XChars, YChars, Fill, Flags;
        public ushort Show, ReservedSize;
        public IntPtr ReservedBytes, Input, Output, Error;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct StartupInfoEx {
        public StartupInfo Startup;
        public IntPtr Attributes;
    }

    [StructLayout(LayoutKind.Sequential)]
    struct ProcessInfo {
        public IntPtr Process, Thread;
        public uint ProcessId, ThreadId;
    }

    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern IntPtr GetStdHandle(int number);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool DuplicateHandle(IntPtr process, IntPtr source, IntPtr target,
        out IntPtr duplicate, uint access, bool inherit, uint options);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool InitializeProcThreadAttributeList(IntPtr list, int count,
        uint flags, ref IntPtr bytes);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern void DeleteProcThreadAttributeList(IntPtr list);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool UpdateProcThreadAttribute(IntPtr list, uint flags, IntPtr attribute,
        IntPtr value, IntPtr size, IntPtr previous, IntPtr bytes);
    [DllImport("kernel32.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string application, StringBuilder command,
        IntPtr processSecurity, IntPtr threadSecurity, bool inherit, uint flags,
        IntPtr environment, string directory, ref StartupInfoEx startup, out ProcessInfo process);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern uint WaitForSingleObject(IntPtr handle, uint milliseconds);
    [DllImport("kernel32.dll", ExactSpelling = true)]
    static extern bool GetExitCodeProcess(IntPtr process, out uint code);

    static int RunWorker(string python, string operation) {
        IntPtr current = GetCurrentProcess();
        IntPtr[] stdio = new IntPtr[3];
        IntPtr attributes = IntPtr.Zero, handles = IntPtr.Zero, bytes = IntPtr.Zero;
        bool initialized = false;
        ProcessInfo child = new ProcessInfo();
        try {
            for (int index = 0; index < stdio.Length; index++) {
                IntPtr original = GetStdHandle(-10 - index);
                // Each child receives exactly these three inherited handles.
                if (original == IntPtr.Zero || original == new IntPtr(-1) ||
                    !DuplicateHandle(current, original, current, out stdio[index], 0, true, 2))
                    return 3;
            }
            InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref bytes);
            if (bytes.ToInt64() <= 0 || bytes.ToInt64() > 65536) return 3;
            attributes = Marshal.AllocHGlobal(bytes);
            initialized = InitializeProcThreadAttributeList(attributes, 1, 0, ref bytes);
            if (!initialized) return 3;
            int handleBytes = IntPtr.Size * stdio.Length;
            handles = Marshal.AllocHGlobal(handleBytes);
            for (int index = 0; index < stdio.Length; index++)
                Marshal.WriteIntPtr(handles, IntPtr.Size * index, stdio[index]);
            // PROC_THREAD_ATTRIBUTE_HANDLE_LIST
            if (!UpdateProcThreadAttribute(attributes, 0, new IntPtr(0x00020002),
                handles, new IntPtr(handleBytes), IntPtr.Zero, IntPtr.Zero)) return 3;
            StartupInfoEx startup = new StartupInfoEx();
            startup.Startup.Size = (uint)Marshal.SizeOf(typeof(StartupInfoEx));
            startup.Startup.Flags = 0x100; // STARTF_USESTDHANDLES
            startup.Startup.Input = stdio[0];
            startup.Startup.Output = stdio[1];
            startup.Startup.Error = stdio[2];
            startup.Attributes = attributes;
            var command = new StringBuilder("\"" + python + "\" " + @@ARGS@@ + " " + operation);
            // EXTENDED_STARTUPINFO_PRESENT | CREATE_NO_WINDOW. No Job breakaway.
            if (!CreateProcessW(python, command, IntPtr.Zero, IntPtr.Zero, true, 0x08080000,
                IntPtr.Zero, @@CWD@@, ref startup, out child)) return 3;
            uint code;
            return WaitForSingleObject(child.Process, UInt32.MaxValue) == 0 &&
                GetExitCodeProcess(child.Process, out code) ? unchecked((int)code) : 3;
        } finally {
            if (child.Thread != IntPtr.Zero) CloseHandle(child.Thread);
            if (child.Process != IntPtr.Zero) CloseHandle(child.Process);
            if (initialized) DeleteProcThreadAttributeList(attributes);
            if (attributes != IntPtr.Zero) Marshal.FreeHGlobal(attributes);
            if (handles != IntPtr.Zero) Marshal.FreeHGlobal(handles);
            foreach (IntPtr handle in stdio)
                if (handle != IntPtr.Zero) CloseHandle(handle);
        }
    }

    static bool Matches(string[] actual, string[] expected) {
        if (actual.Length != expected.Length) return false;
        for (int i = 0; i < actual.Length; i++)
            if (!String.Equals(actual[i], expected[i], StringComparison.Ordinal)) return false;
        return true;
    }

    static int Main(string[] args) {
        string operation = "unknown";
        if (Matches(args, new string[] {"--version"})) operation = "version";
        if (Matches(args, new string[] {"ls-remote", "--quiet", "--get-url"})) operation = "url";
        if (Matches(args, new string[] {@@LOG@@})) operation = "log";
        try {
            string python = @@PYTHON@@;
            for (string path = python; !String.IsNullOrEmpty(path); path = Path.GetDirectoryName(path)) {
                if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0) return 3;
            }
            using (var image = File.Open(python, FileMode.Open, FileAccess.Read, FileShare.Read))
            using (var sha = SHA256.Create()) {
                if (image.Length <= 0 || image.Length > 64 * 1024 * 1024) return 3;
                string digest = BitConverter.ToString(sha.ComputeHash(image)).Replace("-", "");
                if (!String.Equals(digest, @@DIGEST@@, StringComparison.OrdinalIgnoreCase)) return 3;
                return RunWorker(python, operation);
            }
        } catch { return 3; }
    }
}
'''


def _write_windows_private_bytes(path: Path, data: bytes, private: _WindowsInvocation) -> None:
    with _win_private_ancestors(path, target=private.target,
                                protected_root=private.root) as (api, value, parent):
        with api.descriptor(False) as descriptor:
            with api.open(path.name, value, parent, directory=False,
                          descriptor=descriptor) as handle:
                _win_private_verify(api, handle, value, directory=False, protected=True)
                api.append(handle, data)


def _windows_job_process(
    argv: list[str], exe: Resolved, target: Path, env: dict[str, str],
    timeout: float, *, stdout_limit: int, stderr_limit: int,
):
    """Use the verified Windows Job capture without the origin-config input protocol."""
    revalidate(exe, target)
    snapshot = _GIT_READ._snapshot_executable(exe.lexical)
    if (snapshot is None or snapshot.resolved != exe.resolved
            or snapshot.digest != exe.digest or not _GIT_READ._snapshot_still_matches(snapshot)):
        raise Degraded("the supervised executable changed before launch")
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ._assert_off_target(exe.lexical, exe.resolved, exclusions)
    for key, value in _GIT_READ._base_environment().items():
        if key in {"SystemRoot", "WINDIR"}:
            env[key] = value
    try:
        result = _GIT_READ._capture_process(
            argv, env, _GIT_READ._neutral_cwd(str(target), exclusions), timeout,
            stdout_limit, stderr_limit, snapshot, str(target), exclusions=exclusions)
    except _GIT_READ.GitReadError as exc:
        raise Degraded("the Windows Job could not supervise the private process") from exc
    if result.state != "completed":
        raise Degraded("the Windows Job process timed out or cleanup was incomplete")
    return result


def _windows_worker_source(
    git: Resolved, private: _WindowsInvocation, record: str, invocation_id: str,
    scenario: str, remote_urls_present: bool, history: _WindowsFrozenHistory | None,
) -> bytes:
    runner_path = os.path.abspath(__file__)
    runner, _, _ = _GIT_READ._checked_bytes(runner_path, _WINDOWS_WORKER_MAX)
    history_expr = "None"
    if history is not None:
        repo, root, authority = map(str, (history.repository, history.root, history.authority))
        history_expr = (f"runner._WindowsFrozenHistory(Path({repo!r}), Path({root!r}), "
                        f"Path({authority!r}), {history.roots!r})")
    worker = f"""import base64, sys, types
from pathlib import Path
runner = types.ModuleType("_cairn_windows_sweep")
runner.__file__ = {runner_path!r}
sys.modules[runner.__name__] = runner
exec(compile(base64.b64decode({base64.b64encode(runner).decode("ascii")!r}),
             runner.__file__, "exec", dont_inherit=True), runner.__dict__)
if len(sys.argv) != 2:
    raise SystemExit(3)
private = runner._WindowsInvocation(Path({str(private.target)!r}), Path({str(private.root)!r}))
raise SystemExit(runner._windows_shim_operation(
    sys.argv[1], runner.Resolved(*{tuple(git)!r}), private, {record!r}, {invocation_id!r},
    {scenario!r}, {remote_urls_present!r}, {history_expr}))
"""
    payload = worker.encode("utf-8")
    if len(payload) > _WINDOWS_WORKER_MAX:
        raise Degraded("the Windows Git worker exceeded its byte cap")
    return payload


def _windows_relay_source(
    python: Resolved, worker: Path, digest: str, private: _WindowsInvocation,
) -> bytes:
    # The bootstrap executes the same bounded bytes it hashes. The command
    # suffix is one fixed operation token, never Git's original argv.
    bootstrap = (
        "import hashlib,sys\n"
        f"with open({str(worker)!r}, 'rb') as stream: data = stream.read({_WINDOWS_WORKER_MAX + 1})\n"
        f"if len(data) > {_WINDOWS_WORKER_MAX} or hashlib.sha256(data).hexdigest() != {digest!r}:\n"
        "    raise SystemExit(3)\n"
        "exec(compile(data, '<verified Windows Git worker>', 'exec', dont_inherit=True))\n"
    )
    arguments = subprocess.list2cmdline(["-I", "-S", "-B", "-c", bootstrap])
    scanner_args = ("-C", str(private.target), "log", "-p", "-U0", *_WINDOWS_LOG_OPTS)
    replacements = {
        "LOG": ", ".join(json.dumps(arg, ensure_ascii=True) for arg in scanner_args),
        "PYTHON": json.dumps(python.resolved, ensure_ascii=True),
        "DIGEST": json.dumps(python.digest, ensure_ascii=True),
        "ARGS": json.dumps(arguments, ensure_ascii=True),
        "CWD": json.dumps(_GIT_READ._neutral_cwd(str(private.target)), ensure_ascii=True),
    }
    return re.sub(r"@@([A-Z]+)@@", lambda match: replacements[match[1]],
                  _WINDOWS_RELAY_SOURCE).encode("ascii")


def _windows_framework_directory(system_root: Path) -> Path:
    """Ask the inbox CLR host for the exact v4 compiler directory."""
    import ctypes as C
    from ctypes import wintypes as W
    from uuid import UUID

    def guid(value: str):
        return (C.c_ubyte * 16).from_buffer_copy(UUID(value).bytes_le)

    def method(interface, slot, result, *parameters):
        table = C.cast(interface, C.POINTER(C.POINTER(C.c_void_p)))[0]
        return C.WINFUNCTYPE(result, C.c_void_p, *parameters)(table[slot])

    host, runtime = C.c_void_p(), C.c_void_p()
    host_class = guid("9280188d-0e8e-4867-b30c-7fa83884e8de")
    host_interface = guid("d332db9e-b9b3-4125-8207-a14884f53216")
    runtime_interface = guid("bd39d1d2-ba2f-486a-89b0-b4b0cb466891")
    version = "v4.0.30319"
    try:
        create = C.WinDLL("mscoree.dll", winmode=0x800).CLRCreateInstance
        create.restype = C.c_long
        create.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p)]
        if create(C.byref(host_class), C.byref(host_interface), C.byref(host)) or not host:
            raise MissingExecutable("the Windows CLR host is unavailable")
        # ICLRMetaHost::GetRuntime is the first method after IUnknown.
        get_runtime = method(host, 3, C.c_long, W.LPCWSTR, C.c_void_p, C.POINTER(C.c_void_p))
        if get_runtime(host, version, C.byref(runtime_interface), C.byref(runtime)) or not runtime:
            raise MissingExecutable("the Windows CLR v4 runtime is unavailable")
        # ICLRRuntimeInfo::GetRuntimeDirectory follows GetVersionString.
        get_directory = method(runtime, 4, C.c_long, W.LPWSTR, C.POINTER(W.DWORD))
        directory = C.create_unicode_buffer(32768)
        size = W.DWORD(len(directory))
        if get_directory(runtime, directory, C.byref(size)) or not 0 < size.value <= len(directory):
            raise MissingExecutable("the Windows CLR runtime directory is unavailable")
    except (AttributeError, OSError) as exc:
        raise MissingExecutable("the Windows CLR host is unavailable") from exc
    finally:
        for interface in (runtime, host):
            if interface:
                method(interface, 2, W.ULONG)(interface)  # IUnknown::Release
    framework = Path(directory.value)
    if (not framework.is_absolute() or framework != Path(os.path.normpath(framework))
            or not framework.is_relative_to(system_root)
            or framework.name.casefold() != version
            or framework.parent.name.casefold() != "framework64"):
        raise Degraded("the Windows CLR returned an unexpected compiler directory")
    return framework


@contextmanager
def _windows_git_relay(
    private: _WindowsInvocation, git: Resolved, record: str, invocation_id: str,
    remote_urls_present: bool, history: _WindowsFrozenHistory | None,
    scenario: str = "production",
) -> Iterator[_WindowsGitRelay]:
    """Build and hold the fixed Windows relay; no public scan dispatch calls this yet."""
    if history is not None and (
            not history.roots or not history.repository.is_absolute()
            or any(not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid) for oid in history.roots)
            or len({len(oid) for oid in history.roots}) != 1
            or sum(len(oid) + 1 for oid in history.roots) > 16 * 1024):
        raise Degraded("the Windows Git relay has invalid frozen roots")
    target = private.target
    revalidate(git, target)
    python = resolve_executable(sys.executable, target, os.path.dirname(sys.executable))
    revalidate(python, target)
    env = _GIT_READ._base_environment()
    if not env.get("SystemRoot"):
        raise MissingExecutable("the Windows compiler root is unavailable")
    framework = _windows_framework_directory(Path(env["SystemRoot"]))
    compiler_path = framework / "csc.exe"
    compiler = resolve_executable(str(compiler_path), target, str(framework))
    references = [framework / name for name in ("mscorlib.dll", "System.dll")]
    runtime_files = [*references, framework / "clr.dll"]
    if not all(path.is_file() for path in runtime_files):
        raise MissingExecutable("the Windows compiler framework assemblies are unavailable")
    for path in (compiler_path, *runtime_files):
        _GIT_READ._lstat_chain(str(path), leaf_regular=True)
    directory = private.root / ("relay-" + secrets.token_hex(8))
    hold_history = nullcontext()
    if history is not None:
        hold_history = _win_private_open(history.repository, target=history.authority,
                                         directory=True, protected_root=history.root)
    with hold_history, _win_private_create(directory, target=target, directory=True):
        worker = directory / "git_worker.py"
        payload = _windows_worker_source(
            git, private, record, invocation_id, scenario, remote_urls_present, history)
        digest = hashlib.sha256(payload).hexdigest()
        _write_windows_private_bytes(worker, payload, private)
        source = directory / "git_relay.cs"
        _write_windows_private_bytes(source, _windows_relay_source(
            python, worker, digest, private), private)
        relay = directory / "git.exe"
        env.update({"TMP": str(directory), "TEMP": str(directory)})
        _GIT_READ._assert_off_target(str(relay), str(relay),
                                     _GIT_READ.worktree_exclusions(str(target)))
        with _win_private_open(source, target=target, directory=False, protected_root=private.root,
                               require_protected=True):
            result = _windows_job_process(
                [compiler.resolved, "/nologo", "/noconfig", "/nostdlib+", "/target:exe",
                 "/platform:anycpu", *(f"/reference:{path}" for path in references),
                 f"/out:{relay}", str(source)],
                compiler, target, env, 30, stdout_limit=65536, stderr_limit=65536)
        if result.returncode != 0:
            raise Degraded("the Windows Git relay compiler failed")
        with _win_private_open(relay, target=target, directory=False, protected_root=private.root):
            executable = resolve_executable(str(relay), target, str(directory))
            revalidate(executable, target)
            with _win_private_open(worker, target=target, directory=False,
                                   protected_root=private.root, require_protected=True):
                yield _WindowsGitRelay(executable, python, worker, digest, private)


_RELEASE_HISTORY_READ_OPS = frozenset({
    "WORKTREES",
    "HEAD_SYMBOLIC",
    "FOR_EACH_REF_SHARED",
    "FOR_EACH_REF_PRIVATE",
    "PACK",
})
_RELEASE_HISTORY_WRITE_OPS = frozenset({
    "INIT",
    "INDEX",
    "PROJECT",
    "HEAD",
})
_RELEASE_HISTORY_OPS = _RELEASE_HISTORY_READ_OPS | _RELEASE_HISTORY_WRITE_OPS
_RELEASE_PACK_MAX_BYTES = 256 * 1024 * 1024
_RELEASE_READ_MAX_BYTES = 16 * 1024 * 1024
_OID_RE = re.compile(r"\A(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_FROZEN_REF_RE = re.compile(r"\Arefs/cairn-frozen/[0-9]+\Z")
_RELEASE_STERILE_GIT_FLAGS = (
    "--no-pager",
    "-c", "core.useReplaceRefs=false",
    "-c", f"core.hooksPath={os.devnull}",
    "-c", "core.fsmonitor=false",
    "-c", "core.quotePath=false",
    "-c", "diff.external=",
    "-c", "core.pager=cat",
    "-c", "protocol.file.allow=never",
)


class ReleaseHistorySession(NamedTuple):
    """Controller-created context for runner-private frozen-history Git calls."""
    git: Resolved
    target: Path
    source_repo: Path | None = None
    store_repo: Path | None = None
    store_root: Path | None = None
    private: _WindowsInvocation | None = None


class ReleaseHistoryResult(NamedTuple):
    """Bounded result from ``_release_history_git``."""
    returncode: int
    stdout: bytes
    stderr: bytes


def _validate_sorted_oids(stdin_data: bytes) -> None:
    if not stdin_data:
        raise Degraded("PACK requires at least one validated OID")
    try:
        lines = stdin_data.decode("ascii").splitlines()
    except UnicodeDecodeError:
        raise Degraded("PACK OID input is not ASCII") from None
    if not lines or any(not _OID_RE.match(line) for line in lines):
        raise Degraded("PACK OID input contains an invalid object id")
    if len({len(line) for line in lines}) != 1:
        raise Degraded("PACK OID input mixes object formats")
    if lines != sorted(set(lines)):
        raise Degraded("PACK OID input must be strictly sorted and unique")


def _validate_frozen_projection(stdin_data: bytes) -> None:
    if not stdin_data:
        return
    parts = stdin_data.split(b"\0")
    if parts[-1] != b"":
        raise Degraded("PROJECT transaction must be NUL-terminated")
    tokens = parts[:-1]
    if len(tokens) % 3 != 0:
        raise Degraded("PROJECT transaction has a malformed token count")
    for idx in range(0, len(tokens), 3):
        cmd_raw, oid_raw, old_raw = tokens[idx], tokens[idx + 1], tokens[idx + 2]
        if not cmd_raw.startswith(b"update "):
            raise Degraded("PROJECT transaction may only contain update commands")
        ref_name = cmd_raw[len(b"update "):].decode("ascii", "strict")
        if not _FROZEN_REF_RE.match(ref_name):
            raise Degraded(f"PROJECT destination {ref_name!r} is outside refs/cairn-frozen/")
        oid_str = oid_raw.decode("ascii", "strict")
        if not _OID_RE.match(oid_str):
            raise Degraded("PROJECT target is not a valid object id")
        if old_raw != b"":
            raise Degraded("PROJECT transaction must not specify an old object id")


def _release_history_git(
    session: ReleaseHistorySession,
    op: str,
    *,
    repo_path: Path | None = None,
    stdin_data: bytes = b"",
    expected_head: str | None = None,
    timeout: float = 60.0,
) -> ReleaseHistoryResult:
    """Runner-private closed-operation Git dispatch for frozen history."""
    if op not in _RELEASE_HISTORY_OPS:
        raise Degraded(f"unsupported release history Git operation: {op!r}")
    revalidate(session.git, session.target)
    is_write = op in _RELEASE_HISTORY_WRITE_OPS
    if is_write:
        if session.store_repo is None:
            raise Degraded(f"{op} requires an exclusive sterile store repository")
        if repo_path is not None and repo_path != session.store_repo:
            raise Degraded(f"{op} may only target the sterile store repository")
        effective_repo = session.store_repo
        if session.source_repo is not None:
            exclusions = _GIT_READ.worktree_exclusions(str(session.source_repo))
            _GIT_READ._assert_off_target(
                str(effective_repo), os.path.realpath(str(effective_repo)), exclusions
            )
        _GIT_READ._lstat_chain(str(effective_repo), leaf_regular=False)
        if op == "INIT" and any(effective_repo.iterdir()):
            raise Degraded("INIT requires an initially empty sterile store directory")
    else:
        if op == "WORKTREES" and repo_path is not None and repo_path == session.store_repo:
            effective_repo = session.store_repo
        else:
            effective_repo = repo_path if repo_path is not None else session.source_repo
        if effective_repo is None:
            raise Degraded(f"{op} requires a repository path")
        _GIT_READ._lstat_chain(str(effective_repo), leaf_regular=False)

    if op == "WORKTREES":
        op_args: tuple[str, ...] = ("worktree", "list", "--porcelain", "-z")
        output_cap = _RELEASE_READ_MAX_BYTES
    elif op == "HEAD_SYMBOLIC":
        op_args = ("symbolic-ref", "-q", "HEAD")
        output_cap = 65536
    elif op == "FOR_EACH_REF_SHARED":
        op_args = (
            "for-each-ref",
            "--format=%(objectname) %(objecttype) %(refname)%00",
            "--exclude=refs/bisect",
            "--exclude=refs/worktree",
            "--exclude=refs/rewritten",
        )
        output_cap = _RELEASE_READ_MAX_BYTES
    elif op == "FOR_EACH_REF_PRIVATE":
        op_args = (
            "for-each-ref",
            "--format=%(objectname) %(objecttype) %(refname)%00",
            "refs/bisect",
            "refs/worktree",
            "refs/rewritten",
        )
        output_cap = _RELEASE_READ_MAX_BYTES
    elif op == "PACK":
        _validate_sorted_oids(stdin_data)
        op_args = ("pack-objects", "--stdout", "--quiet")
        output_cap = _RELEASE_PACK_MAX_BYTES
    elif op == "INIT":
        op_args = ("init", "--bare")
        output_cap = 65536
    elif op == "INDEX":
        if not stdin_data or len(stdin_data) > _RELEASE_PACK_MAX_BYTES:
            raise Degraded("INDEX pack input is empty or exceeds size cap")
        op_args = ("index-pack", "--strict", "--stdin")
        output_cap = 65536
    elif op == "PROJECT":
        _validate_frozen_projection(stdin_data)
        op_args = ("update-ref", "--stdin", "-z")
        output_cap = 65536
    else:  # op == "HEAD"
        if not expected_head or not _OID_RE.match(expected_head):
            raise Degraded("HEAD update requires a validated full commit OID")
        op_args = ("update-ref", "--no-deref", "HEAD", expected_head)
        output_cap = 65536

    argv = [
        session.git.resolved,
        *_RELEASE_STERILE_GIT_FLAGS,
        "-C",
        str(effective_repo),
        *op_args,
    ]
    env = _GIT_READ._base_environment()
    for key in list(env):
        if key.startswith("GIT_"):
            env.pop(key, None)
    empty_cfg = os.devnull if os.name == "posix" else "NUL"
    env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": empty_cfg,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ALLOW_PROTOCOL": "",
        "LC_ALL": "C",
    })
    neutral_cwd = _GIT_READ._neutral_cwd(str(effective_repo))

    if os.name == "posix":
        proc = subprocess.run(
            argv,
            input=stdin_data if stdin_data else None,
            capture_output=True,
            cwd=neutral_cwd,
            env=env,
            timeout=timeout,
            check=False,
        )
        rc, out, err = proc.returncode, proc.stdout, proc.stderr
    elif os.name == "nt":
        if session.private is None:
            raise Degraded("Windows release history Git requires a private workspace")
        python = resolve_executable(sys.executable, session.target, os.path.dirname(sys.executable))
        revalidate(python, session.target)
        dispatch_dir = session.private.root / ("hist-" + secrets.token_hex(8))
        with _win_private_create(dispatch_dir, target=session.target, directory=True):
            stdin_path = dispatch_dir / "stdin.bin"
            _write_windows_private_bytes(stdin_path, stdin_data, session.private)
            stdin_digest = hashlib.sha256(stdin_data).hexdigest()
            worker_path = dispatch_dir / "hist_worker.py"
            worker_src = (
                "import hashlib, json, subprocess, sys\n"
                f"with open({str(stdin_path)!r}, 'rb') as h:\n"
                f"    data = h.read({len(stdin_data) + 1})\n"
                f"if len(data) != {len(stdin_data)} or hashlib.sha256(data).hexdigest() != {stdin_digest!r}:\n"
                "    raise SystemExit(3)\n"
                f"proc = subprocess.run({argv!r}, input=data if data else None, "
                f"capture_output=True, cwd={neutral_cwd!r}, env={env!r}, timeout={timeout!r}, check=False)\n"
                f"if len(proc.stdout) > {output_cap} or len(proc.stderr) > {65536}:\n"
                "    raise SystemExit(4)\n"
                f"if {op!r} in ('HEAD_SYMBOLIC', 'FOR_EACH_REF_SHARED', 'FOR_EACH_REF_PRIVATE') and proc.stderr:\n"
                "    raise SystemExit(129)\n"
                "sys.stdout.buffer.write(proc.stdout)\n"
                "raise SystemExit(proc.returncode)\n"
            ).encode("utf-8")
            worker_digest = hashlib.sha256(worker_src).hexdigest()
            _write_windows_private_bytes(worker_path, worker_src, session.private)
            bootstrap = (
                "import hashlib\n"
                f"with open({str(worker_path)!r}, 'rb') as h:\n"
                f"    code = h.read({_WINDOWS_WORKER_MAX + 1})\n"
                f"if len(code) > {_WINDOWS_WORKER_MAX} or hashlib.sha256(code).hexdigest() != {worker_digest!r}:\n"
                "    raise SystemExit(3)\n"
                "exec(compile(code, '<verified history worker>', 'exec', dont_inherit=True))\n"
            )
            job_res = _windows_job_process(
                [python.resolved, "-I", "-S", "-B", "-c", bootstrap],
                python, session.target, env, timeout + 5.0,
                stdout_limit=output_cap, stderr_limit=65536,
            )
            if job_res.state != "completed" or job_res.returncode is None:
                raise Degraded(f"{op} failed ({job_res.reason or job_res.state})")
            rc, out, err = job_res.returncode, job_res.stdout, b""
            if rc == 129:
                raise Degraded(f"{op} emitted unexpected stderr")
    else:
        raise Degraded("unsupported platform for release history Git")

    if len(out) > output_cap:
        raise Degraded(f"{op} output exceeded {output_cap}-byte cap")
    if op == "HEAD_SYMBOLIC":
        if rc == 1 and not out and not err:
            return ReleaseHistoryResult(rc, out, err)
        if rc != 0 or err:
            raise Degraded(f"HEAD_SYMBOLIC failed (rc={rc})")
        return ReleaseHistoryResult(rc, out, err)
    if op in ("FOR_EACH_REF_SHARED", "FOR_EACH_REF_PRIVATE") and err:
        raise Degraded(f"{op} emitted unexpected stderr")
    if rc != 0:
        raise Degraded(f"{op} failed (rc={rc})")
    return ReleaseHistoryResult(rc, out, err)


def _write_private_triage_record(
    triage_path: Path,
    target: Path,
    legs: list[LegOutcome],
    private: _WindowsInvocation | None = None,
) -> None:
    """Write validated, sanitized, bounded findings to an explicit off-tree
    owner-only private triage record."""
    if not triage_path.is_absolute():
        raise Degraded("triage record path must be absolute")
    resolved = triage_path.resolve()
    target_resolved = target.resolve()
    if resolved == target_resolved or resolved.is_relative_to(target_resolved):
        raise Degraded("triage record path must be outside the target repository")
    if triage_path.exists() or triage_path.is_symlink():
        raise Degraded("triage record path already exists")
    if not triage_path.parent.is_dir():
        raise Degraded("triage record parent directory is absent")
    payload = {
        "schema": _SCHEMA,
        "kind": "portable-security-sweeps/private-triage-v1",
        "target": str(target),
        "legs": [
            {
                "leg": leg.leg,
                "status": leg.status,
                "findings": [dict(item) for item in leg.findings],
            }
            for leg in legs
            if leg.findings
        ],
    }
    raw = (json.dumps(payload, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if os.name == "nt":
        with _win_private_ancestors(triage_path, target=target) as (api, value, parent):
            with api.descriptor(False) as descriptor:
                with api.open(triage_path.name, value, parent, directory=False,
                              descriptor=descriptor) as handle:
                    _win_private_verify(api, handle, value, directory=False, protected=True)
                    api.append(handle, raw)
        return
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(triage_path, flags, 0o600)
    try:
        if os.write(fd, raw) != len(raw):
            raise Degraded("triage record write was incomplete")
    finally:
        os.close(fd)


def _supervised_process(argv: list[str], exe: Resolved, target: Path,
                        env: dict[str, str], cwd: str, timeout: float,
                        shim: Resolved | None = None,
                        interpreter: Resolved | None = None, *,
                        windows_relay: _WindowsGitRelay | None = None):
    if os.name not in ("posix", "nt"):
        raise Degraded("bounded child supervision is unavailable")
    if os.name == "nt":
        if shim is not None or interpreter is not None:
            raise Degraded("full Git mediation is unavailable on Windows")
        version_form = argv == [exe.resolved, "--version"]
        current_tree_form = (
            len(argv) >= 3 and argv[0] == exe.resolved and argv[1] == "dir"
            and argv[2] == str(target) and os.path.isabs(argv[2])
        )
        history_form = (windows_relay is not None and argv[0:5] == [
            exe.resolved, "git", str(target), "--log-opts", " ".join(_WINDOWS_LOG_OPTS)])
        if argv[0:1] != [exe.resolved] or not (version_form or current_tree_form or history_form):
            raise Degraded("Windows supervision accepts only fixed adapter reads")
        if windows_relay is not None:
            if windows_relay.private.target != target:
                raise Degraded("the Windows relay belongs to another checkout")
            relay = windows_relay.executable
            revalidate(relay, target)
            revalidate(windows_relay.interpreter, target)
            if file_digest(str(windows_relay.worker)) != windows_relay.worker_digest:
                raise Degraded("the Windows Git worker changed before launch")
            windows_env = dict(env)
            windows_env.update({"PATH": relay.directory, "PATHEXT": ".EXE",
                                "NoDefaultCurrentDirectoryInExePath": "1"})
            result = _windows_job_process(
                argv, exe, target, windows_env, timeout,
                stdout_limit=8 * 1024 * 1024, stderr_limit=64 * 1024)
            return types.SimpleNamespace(returncode=result.returncode,
                                         stdout=result.stdout, stderr=b"")
    revalidate(exe, target)
    if shim is not None:
        revalidate(shim, target)
    if interpreter is not None:
        revalidate(interpreter, target)
    snapshot = _GIT_READ._snapshot_executable(exe.lexical)
    if (snapshot is None or snapshot.resolved != exe.resolved
            or snapshot.digest != exe.digest
            or not _GIT_READ._snapshot_still_matches(snapshot)):
        raise Degraded("the supervised executable changed before launch")
    exclusions = _GIT_READ.worktree_exclusions(str(target))
    _GIT_READ._assert_off_target(exe.lexical, exe.resolved, exclusions)
    if os.name == "nt":
        try:
            cwd = _GIT_READ._neutral_cwd(str(target), exclusions)
        except _GIT_READ.GitReadError:
            raise Degraded("the neutral Windows working directory is unavailable") from None
        windows_env = dict(env)
        base_env = _GIT_READ._base_environment()
        for key in ("SystemRoot", "WINDIR"):
            if key in base_env:
                windows_env[key] = base_env[key]
        env = windows_env
    try:
        result = _GIT_READ._capture_process(
            argv, env, cwd, timeout, 8 * 1024 * 1024, 64 * 1024,
            snapshot, str(target), exclusions=exclusions,
        )
    except _GIT_READ.GitReadError:
        raise Degraded("the supervised process could not be started safely") from None
    if result.state != "completed":
        raise Degraded("the supervised process timed out or cleanup was incomplete")
    return types.SimpleNamespace(returncode=result.returncode,
                                 stdout=result.stdout, stderr=b"")


def cmd_verify_version_support(args: argparse.Namespace) -> int:
    """Run the admission matrix against a candidate binary and emit a record.

    **This subcommand deliberately executes an external file that Cairn has not
    admitted, at the operator's instruction.**  It is absent from ordinary sweep
    flow -- no ordinary run reaches it -- and no standing command may name it.

    It **never mutates the admitted-artifact set**: admission stays a reviewed
    human code change, and this command's output is evidence for that review."""
    report_lines: list[str] = []
    record: dict[str, Any] = {
        "schema": _SCHEMA,
        "kind": "portable-security-sweeps/version-support-record",
        "unadmitted_binary_executed": None,
        "admit": False,
        "refusals": [],
    }

    def refuse(reason: str) -> int:
        record["refusals"].append(reason)
        record["admit"] = False
        sys.stdout.write("\n".join(report_lines) + "\n" if report_lines else "")
        sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
        return _AGG_DEGRADED

    if not args.confirm_executing_an_unadmitted_binary:
        report_lines.append(
            "[portable] REFUSED: this command executes an external file that "
            "Cairn has NOT admitted.  Re-run with " + CONFIRM_FLAG + " to "
            "authorize executing the candidate binary."
        )
        return refuse(f"the mandatory {CONFIRM_FLAG} argument was absent; no "
                      f"candidate was resolved and nothing was executed")

    target = Path(args.target).resolve()
    candidate = args.verify_version_support
    if not os.path.isabs(candidate):
        return refuse(f"the candidate path {candidate!r} is not absolute")
    lexical = os.path.abspath(candidate)
    resolved = os.path.realpath(lexical)
    for label, path_value in (("lexical", lexical), ("resolved", resolved)):
        for root in {os.path.realpath(str(target)), os.path.abspath(str(target))}:
            if _is_inside(path_value, root):
                return refuse(
                    f"the candidate's {label} path {path_value!r} is inside the "
                    f"repository under check; refused before execution"
                )
    if not os.path.isfile(resolved):
        return refuse(f"the candidate {resolved!r} is not a regular file")
    if not os.access(resolved, os.X_OK):
        return refuse(f"the candidate {resolved!r} carries no executable bit")
    if os.name not in ("posix", "nt"):
        return refuse("unsupported platform for admission matrix")

    # A preamble the statement must still outrank.  Without a line here, an
    # ``insert(0, ...)`` and an ``append(...)`` are indistinguishable on an
    # empty list, and the "opens with" node would be vacuous -- measured.
    report_lines.append(
        "[portable] admission matrix: repository under check "
        + _escape(str(target))
    )
    digest = file_digest(resolved)
    record["unadmitted_binary_executed"] = {
        "path": lexical, "resolved": resolved, "sha256": digest,
        "declared_source": args.declared_source or "unstated",
        "statement": (
            "This command executed an external file that Cairn has NOT "
            "admitted, at the operator's instruction."
        ),
    }
    report_lines.insert(0, (
        "[portable] This command executed an external file that Cairn has NOT "
        "admitted, at the operator's instruction: " + _escape(resolved)
        + " sha256 " + digest[:16] + "..."
    ))

    real_git = shutil.which("git")
    canary = _Canary()
    try:
        ws_cm = (_private_sweep_workspace(target) if os.name == "nt"
                 else tempfile.TemporaryDirectory(prefix="cairn-admit-"))
        with ws_cm as workdir:
            private = (_WindowsInvocation(target, Path(workdir))
                       if os.name == "nt" else None)
            fixture = os.path.join(workdir, "fixture")
            os.makedirs(fixture)
            with open(os.path.join(fixture, "seed.txt"), "w",
                      encoding="utf-8") as handle:
                handle.write("nothing sensitive\n")
            planted = os.path.join(workdir, "planted")
            os.makedirs(planted)
            with open(os.path.join(planted, "config.py"), "w",
                      encoding="utf-8") as handle:
                handle.write(
                    _PLANTED_FIXTURE_TEMPLATE % secrets.token_urlsafe(32)
                )
            work = materialize_workspace(os.path.join(workdir, "work"), [])
            git_log = os.path.join(
                os.path.realpath(workdir, strict=True), "git-invocations.jsonl")
            invocation_id = secrets.token_urlsafe(18)
            _create_invocation_log(git_log, private=private)
            global _ACTIVE_INVOCATION
            _ACTIVE_INVOCATION = (git_log, invocation_id, private)
            # The fixture is built with the REAL git, before the shim exists, so
            # the invocation oracle records only what the screen and the
            # candidate do -- never the harness's own setup.
            if real_git:
                setup_env = {
                    "PATH": os.path.dirname(real_git), "HOME": work.empty_dir,
                    "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": work.empty_config,
                    "GIT_AUTHOR_NAME": "cairn", "GIT_COMMITTER_NAME": "cairn",
                    "GIT_AUTHOR_EMAIL": "cairn@example.invalid",
                    "GIT_COMMITTER_EMAIL": "cairn@example.invalid",
                }
                for command in (["init", "-q"], ["add", "seed.txt"],
                                ["commit", "-qm", "fixture"]):
                    subprocess.run([real_git, "-C", fixture, *command],
                                   capture_output=True, env=setup_env,
                                   timeout=_SCREEN_TIMEOUT, check=False)
                # The history subcommand reads commits, so the planted value
                # must be committed for the history leg's findings row to
                # measure anything.
                for command in (["init", "-q"], ["add", "config.py"],
                                ["commit", "-qm", "planted"]):
                    subprocess.run([real_git, "-C", planted, *command],
                                   capture_output=True, env=setup_env,
                                   timeout=_SCREEN_TIMEOUT, check=False)
            git_identity = None
            git_token = None
            if real_git:
                git_identity = resolve_executable(
                    "git", Path(fixture), os.path.dirname(real_git))

            exe = Resolved("gitleaks", lexical, resolved,
                           os.path.dirname(resolved), digest)
            env = child_env("full", None, work.empty_dir, work.empty_config)
            env["http_proxy"] = "http://" + canary.address
            env["https_proxy"] = "http://" + canary.address
            env["ALL_PROXY"] = "http://" + canary.address
            env[_CANARY_ENV] = canary.address

            try:
                version_text = probe_version(exe, env, target)
            except Degraded as exc:
                return refuse(f"the candidate's --version is unusable: {exc}")
            # The banner verbatim, because a record exists to hold what the
            # binary actually said; beside it the version component of the
            # ``(version, platform, architecture)`` key a reviewed source
            # change would have to type, which is the extractor's output and
            # not the banner.
            record["candidate_version"] = version_text
            record["candidate_version_key"] = extract_version(version_text)
            record["platform"] = list(platform_key())
            record["git_version"] = "absent"
            if git_identity:
                git_token = select_git_reader_token(git_identity, Path(fixture))
                probe = _recorded_read(
                    "runner", "version",
                    lambda: _GIT_READ._version_probe(
                        git_token, fixture, timeout=_VERSION_TIMEOUT))
                if probe.state != "completed" or probe.returncode != 0:
                    return refuse("the runner could not confirm the selected Git version")
                record["git_version"] = probe.stdout.decode(
                    "ascii", "replace").strip()

            # Runner-owned screening uses the real selected token through the
            # verified helper, separately from candidate Git reads.
            if git_identity and git_token:
                try:
                    screen_local_config(
                        git_identity, git_token, Path(fixture))
                except Degraded as exc:
                    return refuse(
                        f"the configuration screen refused its own clean "
                        f"fixture: {exc}"
                    )
                record["screen"] = "ran through the bound helper token"

            # Published as it fills, not at the end: a refusing record must
            # still show which rows were measured and which one stopped it,
            # because that is the difference between "this candidate failed
            # the matrix" and "the matrix never ran".
            scenarios: dict[str, Any] = {}
            record["end_to_end"] = scenarios
            for leg in ("current-tree", "history"):
                rows: dict[str, Any] = {}
                scenarios[leg] = rows
                for scenario, tree in (("clean", fixture),
                                       ("planted_finding", planted),
                                       ("invalid_argv", fixture)):
                    argv, report = _leg_argv(exe, leg, Path(tree), work)
                    missing = [opt for opt in REQUIRED_LEG_OPTIONS
                               if opt not in argv]
                    if missing:
                        return refuse(
                            f"the runner-owned argv for the {leg!r} leg is "
                            f"missing required option(s) {missing}"
                        )
                    if scenario == "invalid_argv":
                        argv = [_MATRIX_INVALID_TIMEOUT
                                if item.startswith("--timeout=") else item
                                for item in argv]
                    scenario_parent = os.path.join(
                        workdir, f"matrix-{leg}-{scenario}")
                    os.mkdir(scenario_parent, 0o700)
                    scenario_env = dict(env)
                    shim_executable = None
                    shim_interpreter = None
                    relay_cm = nullcontext()
                    if git_identity is not None:
                        if os.name == "nt":
                            assert private is not None
                            head_probe = _GIT_READ.run_git(
                                tree, ("rev-parse", "HEAD"),
                                executable=select_git_reader_token(git_identity, Path(tree)),
                                timeout=10, output_limit=256,
                            )
                            tree_head = head_probe.stdout.decode("ascii", "strict").strip()
                            win_hist = _WindowsFrozenHistory(
                                Path(tree), Path(workdir), target, (tree_head,),
                            )
                            relay_cm = _windows_git_relay(
                                _WindowsInvocation(Path(tree), Path(workdir)),
                                git_identity, git_log, invocation_id, False,
                                win_hist, scenario=f"{leg}:{scenario}",
                            )
                        else:
                            shim_dir, shim_executable, shim_interpreter = (
                                _materialize_sweep_git_shim(
                                    scenario_parent, Path(tree), git_identity,
                                    git_log, invocation_id, False,
                                    scenario=f"{leg}:{scenario}",
                                ))
                            scenario_env["PATH"] = shim_dir
                    # Each row is measured against a report it wrote itself; a
                    # row that reads the previous row's file measures nothing.
                    try:
                        os.unlink(report)
                    except FileNotFoundError:
                        pass
                    try:
                        with relay_cm as windows_relay:
                            if windows_relay is not None:
                                scenario_env["PATH"] = str(windows_relay.executable.directory)
                            proc = _supervised_process(
                                argv, exe, Path(tree), scenario_env, workdir,
                                _SCAN_TIMEOUT, shim_executable, shim_interpreter,
                                windows_relay=windows_relay,
                            )
                    except (OSError, subprocess.SubprocessError, Degraded) as exc:
                        return refuse(
                            f"the {leg!r} leg could not run the {scenario!r} "
                            f"scenario: {exc}"
                        )
                    problem = _invocation_log_problem(
                        git_log, invocation_id, False,
                        leg == "history" and scenario != "invalid_argv",
                        f"{leg}:{scenario}",
                        private=private,
                    )
                    if problem:
                        return refuse(problem)
                    if scenario == "invalid_argv":
                        if proc.returncode in (_EXIT_NO_FINDINGS,
                                               _EXIT_FINDINGS):
                            return refuse(
                                f"the {leg!r} leg's invalid argv exited "
                                f"{proc.returncode}, which this runner reads "
                                f"as a scan result; a usage error the runner "
                                f"cannot tell from a scan makes every other "
                                f"row unreadable"
                            )
                        rows[scenario] = {
                            "exit": proc.returncode,
                            "element": _MATRIX_INVALID_TIMEOUT,
                        }
                        continue
                    if proc.returncode not in (_EXIT_NO_FINDINGS,
                                               _EXIT_FINDINGS):
                        return refuse(
                            f"the candidate did not accept the runner-owned "
                            f"argv for the {leg!r} leg's {scenario!r} scenario "
                            f"(exit {proc.returncode}); a candidate that "
                            f"rejects a required option is not the tool this "
                            f"contract was measured against"
                        )
                    try:
                        findings = read_report(report)
                    except Degraded as exc:
                        return refuse(
                            f"output-schema drift on the {leg!r} leg's "
                            f"{scenario!r} scenario: {exc}"
                        )
                    expected = (_EXIT_NO_FINDINGS if scenario == "clean"
                                else _EXIT_FINDINGS)
                    if proc.returncode != expected:
                        return refuse(
                            f"the {leg!r} leg's {scenario!r} scenario exited "
                            f"{proc.returncode}, not the {expected} this "
                            f"runner's exit contract requires"
                        )
                    if scenario == "planted_finding" and not findings:
                        return refuse(
                            f"the {leg!r} leg reported no validated finding "
                            f"against the planted fixture; the findings half "
                            f"of the exit contract is unmeasured"
                        )
                    if scenario == "clean" and findings:
                        return refuse(
                            f"the {leg!r} leg reported {len(findings)} "
                            f"finding(s) against a fixture that carries none"
                        )
                    rows[scenario] = {"exit": proc.returncode,
                                      "validated_findings": len(findings)}
                absent = [name for name in MATRIX_SCENARIOS if name not in rows]
                if absent:
                    return refuse(
                        f"the admission matrix for the {leg!r} leg is missing "
                        f"scenario row(s) {absent}; an incomplete measurement "
                        f"of the exit contract is not a weaker admission, it "
                        f"is no admission"
                    )

            # The hostile-ambient-config matrix, run through the runner's own
            # pre-execution refusals rather than re-implemented here.
            hostile: dict[str, str] = {}
            probe_tree = os.path.join(workdir, "hostile")
            os.makedirs(probe_tree)
            with open(os.path.join(probe_tree, _IGNORE_FILENAME), "w",
                      encoding="utf-8") as handle:
                handle.write("planted\n")
            try:
                refuse_candidate_ignore_files(Path(probe_tree))
                hostile["candidate_ignore_file"] = "NOT REFUSED"
            except Degraded:
                hostile["candidate_ignore_file"] = "refused before execution"
            if hostile["candidate_ignore_file"] == "NOT REFUSED":
                return refuse("the candidate-ignore-file refusal did not fire")
            hostile["runner_owned_config_flag"] = "sent off-tree"
            hostile["counted_git_config_keys"] = str(len(_COUNTED_GIT_CONFIG))
            record["hostile_config"] = hostile

            problem = _invocation_log_problem(
                git_log, invocation_id, False, require_log=False, private=private)
            if problem:
                return refuse(problem)
            record["git_invocations"] = _invocation_labels(git_log, invocation_id, private=private)
            record["network_observation"] = {
                "method": (
                    "loopback canary advertised as http_proxy/https_proxy/"
                    "ALL_PROXY and as " + _CANARY_ENV
                    + ", plus helper-mediated fixed Git operations"
                ),
                "canary_connections": canary.hits,
                "bound": (
                    "This observes a candidate that honours proxy variables or "
                    "connects to the advertised address and the exact Git "
                    "URL query.  It is NOT a sandbox and does not establish "
                    "absence of egress."
                ),
            }
            if canary.hits:
                return refuse(
                    f"the candidate contacted the network canary "
                    f"{canary.hits} time(s)"
                )
            record["output_schema"] = "validated on both legs"
    finally:
        canary.close()
        _ACTIVE_INVOCATION = None

    record["admit"] = True
    report_lines.append(
        "[portable] matrix passed.  This record is EVIDENCE for a reviewed "
        "source change; it does not admit anything by itself."
    )
    sys.stdout.write("\n".join(report_lines) + "\n")
    sys.stdout.write(json.dumps(record, ensure_ascii=True, sort_keys=True) + "\n")
    return _AGG_CLEAN


def _default_policy_path() -> Path:
    return Path(__file__).resolve().parent / "portable_security_policy.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_portable_security_sweeps.py",
        description=(
            "One measured offline security sweep over the current tree and the "
            "committed history.  Installs no scanner."
        ),
    )
    parser.add_argument("--target", default=".",
                        help="repository to sweep (default: the current directory)")
    parser.add_argument("--policy", default=None,
                        help="policy document (default: the runner's sibling)")
    parser.add_argument("--json", action="store_true",
                        help="emit the deterministic JSON summary")
    parser.add_argument(
        "--security-verification", action="store_true",
        help=("the local/offline security-verification entry point: emit the "
              "bounded child result document and nothing else"),
    )
    parser.add_argument(
        "--verify-version-support", default=None, metavar="CANDIDATE",
        help=("run the admission matrix against an operator-supplied candidate "
              "binary and emit an evidence record.  EXECUTES AN UNADMITTED "
              "EXTERNAL FILE; requires " + CONFIRM_FLAG),
    )
    parser.add_argument(
        CONFIRM_FLAG, action="store_true",
        help=("authorize executing the unadmitted candidate binary named by "
              "--verify-version-support.  Mandatory for that subcommand."),
    )
    parser.add_argument(
        "--declared-source", default=None,
        help="where the candidate binary came from, recorded verbatim",
    )
    parser.add_argument(
        "--triage-record", default=None, metavar="PATH",
        help="optional off-tree absolute path for owner-only private finding triage",
    )
    return parser


#: The history leg's fixed ``--log-opts``.  ``--text`` defeats a tracked
#: ``.gitattributes`` ``binary`` rule that otherwise made a committed token
#: invisible; ``--no-textconv`` and ``--no-ext-diff`` keep Git diff drivers from
#: extending the scan into executable helpers.
_LOG_OPTS = "--all --full-history --text --no-textconv --no-ext-diff"


class Workspace(NamedTuple):
    """The runner-owned, **off-tree** files one run materializes.  Nothing here
    is ever copied from, or written into, the candidate tree."""

    config: str
    ignore: str
    report_dir: str
    empty_dir: str
    empty_config: str


def materialize_workspace(workdir: str, fingerprints: list[str]) -> Workspace:
    """Write the runner-owned adapter config and the reviewed-suppression
    ignore file **off-tree**.

    The config extends the binary's built-in rules and carries no
    policy-supplied TOML.  Reviewed fingerprints go in one per line; a
    fingerprint carrying a newline was already refused by the policy validator,
    because one fingerprint may never become two ignore-file lines."""
    empty_dir = os.path.join(workdir, "empty")
    os.makedirs(empty_dir, exist_ok=True)
    report_dir = os.path.join(workdir, "reports")
    os.makedirs(report_dir, exist_ok=True)
    config = os.path.join(workdir, "cairn-adapter.toml")
    with open(config, "w", encoding="utf-8") as handle:
        handle.write(
            'title = "cairn-portable-security-sweeps"\n\n'
            "[extend]\nuseDefault = true\n"
        )
    ignore = os.path.join(workdir, "cairn-reviewed.gitleaksignore")
    with open(ignore, "w", encoding="utf-8") as handle:
        for fingerprint in fingerprints:
            handle.write(fingerprint + "\n")
    empty_config = os.path.join(workdir, "empty.gitconfig")
    with open(empty_config, "w", encoding="utf-8"):
        pass
    return Workspace(config, ignore, report_dir, empty_dir, empty_config)


def _leg_argv(
    exe: Resolved, leg: str, target: Path, work: Workspace,
    *, frozen: bool = False,
) -> tuple[list[str], str]:
    """The **runner-owned** argv for one leg, and that leg's report path.

    The policy contributes **no** argv element, ever.  Every path the adapter
    is told to read or write is off-tree."""
    report = os.path.join(work.report_dir, f"{leg}.json")
    argv = [exe.resolved, "dir" if leg == "current-tree" else "git", str(target)]
    if leg == "history":
        argv += ["--log-opts", " ".join(_WINDOWS_LOG_OPTS) if (frozen or os.name == "nt") else _LOG_OPTS]
    else:
        # The current-tree leg does not follow symlinks, and adds no
        # .gitignore filter: a .gitignore'd ordinary file is still scanned.
        argv += ["--follow-symlinks=false"]
    argv += [
        "--config", work.config,
        "--gitleaks-ignore-path", work.ignore,
        "--ignore-gitleaks-allow",
        "--redact=100",
        "--no-color",
        "--no-banner",
        "--report-format", "json",
        "--report-path", report,
        "--max-archive-depth=0",
        "--max-decode-depth=0",
        # A findings exit outside every code the adapter chooses on its own,
        # so a usage error stays distinguishable from a findings result.
        "--exit-code", str(_EXIT_FINDINGS),
        # Integer seconds, no suffix: the adapter declares ``--timeout int ...
        # in seconds`` and refuses a suffixed value with a ParseInt error,
        # writing no report -- measured on 8.30.1.
        f"--timeout={_ADAPTER_TIMEOUT}",
    ]
    return argv, report


def _run_sweep_inner(
    args: argparse.Namespace,
    *,
    frozen_history: _WindowsFrozenHistory | None = None,
) -> tuple[int, dict[str, Any]]:
    """The ordinary sweep, in the order the contract requires.

    Policy refusal precedes every side effect.  Executable resolution and
    containment precede any execution.  The identifying ``--version`` probe is
    the only adapter invocation that precedes mode selection; **no scan leg
    runs** until a mode is selected."""
    target = Path(args.target).resolve()
    policy_path = (
        Path(args.policy).resolve() if args.policy else _default_policy_path()
    )
    facts: dict[str, Any] = {}

    # 1. Policy -- before any executable is resolved and before any temporary
    #    file is materialized.
    try:
        policy = load_policy(policy_path)
    except PolicyError as exc:
        legs = [LegOutcome("policy", _AGG_DEGRADED, "DEGRADED", str(exc))]
        return _AGG_DEGRADED, summarize(
            target, policy_path, legs, None,
            "policy refused before any side effect", facts,
        )

    # 2. The two trust roots -- resolution and containment only, no execution.
    try:
        adapter = resolve_executable("gitleaks", target, os.environ.get("PATH"))
    except MissingExecutable as exc:
        legs = [LegOutcome("adapter", _AGG_INCOMPLETE, "INCOMPLETE", str(exc))]
        return _AGG_INCOMPLETE, summarize(
            target, policy_path, legs, None,
            "the adapter is absent; absence is never clean", facts,
        )
    except Degraded as exc:
        legs = [LegOutcome("adapter", _AGG_DEGRADED, "DEGRADED", str(exc))]
        return _AGG_DEGRADED, summarize(
            target, policy_path, legs, None,
            "the adapter failed shape or containment validation", facts,
        )
    facts["adapter_lexical"] = adapter.lexical
    facts["adapter_resolved"] = adapter.resolved
    facts["adapter_digest"] = adapter.digest

    git: Resolved | None = None
    git_token: Any = None
    git_reason = ""
    try:
        git = resolve_executable("git", target, os.environ.get("PATH"))
        git_token = select_git_reader_token(git, target)
        facts["git_lexical"] = git.lexical
        facts["git_resolved"] = git.resolved
    except MissingExecutable as exc:
        git_reason = str(exc)
    except Degraded as exc:
        legs = [LegOutcome("git", _AGG_DEGRADED, "DEGRADED", str(exc))]
        return _AGG_DEGRADED, summarize(
            target, policy_path, legs, None,
            "the transitive Git trust root failed validation", facts,
        )

    with _private_sweep_workspace(target) as workdir:
        work = materialize_workspace(
            workdir, policy["gitleaks"]["fingerprints"]
        )
        empty_dir = work.empty_dir
        invocation_log = invocation_id = None
        global _ACTIVE_INVOCATION
        _ACTIVE_INVOCATION = None
        private = _WindowsInvocation(target, Path(workdir)) if os.name == "nt" else None
        if os.name == "posix" or private is not None:
            invocation_log = os.path.join(
                os.path.realpath(workdir, strict=True), "git-invocations.jsonl")
            invocation_id = secrets.token_urlsafe(18)
            _create_invocation_log(invocation_log, private)
            _ACTIVE_INVOCATION = (invocation_log, invocation_id, private)
        if git_token is not None:
            version = _recorded_read(
                "runner", "version",
                lambda: _GIT_READ._version_probe(
                    git_token, str(target), timeout=_VERSION_TIMEOUT))
            if version.state != "completed" or version.returncode != 0:
                legs = [LegOutcome(
                    "git", _AGG_DEGRADED, "DEGRADED",
                    "the runner could not confirm the selected Git version",
                )]
                return _AGG_DEGRADED, summarize(
                    target, policy_path, legs, None,
                    "the selected Git version read did not complete", facts,
                )
        remote_urls_present = False
        facts["adapter_config"] = work.config
        facts["reviewed_ignore_file"] = work.ignore

        # 3. Two pre-execution refusals, BEFORE any adapter invocation --
        #    including the identifying --version probe -- so that "refused
        #    before execution" is literally true of the adapter.
        try:
            refuse_candidate_ignore_files(target)
        except Degraded as exc:
            legs = [LegOutcome("preflight", _AGG_DEGRADED, "DEGRADED", str(exc))]
            return _AGG_DEGRADED, summarize(
                target, policy_path, legs, None,
                "a candidate suppression file refused the run before execution",
                facts,
            )
        discovered_common_dirs: list[Path] = []
        if git is not None and (target / ".git").exists():
            try:
                try:
                    pairs = screen_local_config(
                        git, git_token, target,
                        _common_dir_out=discovered_common_dirs,
                    )
                except TypeError:
                    pairs = screen_local_config(git, git_token, target)
            except Degraded as exc:
                legs = [LegOutcome("preflight", _AGG_DEGRADED, "DEGRADED", str(exc))]
                return _AGG_DEGRADED, summarize(
                    target, policy_path, legs, None,
                    "the repository-local configuration screen refused the run "
                    "before execution", facts,
                )
            facts["screened_local_config_keys"] = sorted({key for _o, key in pairs})
            remote_urls_present = any(
                key.lower().startswith("remote.") and key.lower().endswith(".url")
                for _origin, key in pairs
            )

        # 4. The identifying probe, then the digest gate and mode selection.
        #    Revalidate immediately before THIS invocation too -- the
        #    preflight refusals above (workspace materialization, the
        #    ignore-file walk, the config screen) run between the adapter's
        #    initial resolution and this, the adapter's first execution, and
        #    that interval was previously unguarded.
        probe_environment = child_env("reduced", None, empty_dir, work.empty_config)
        try:
            revalidate(adapter, target)
            version_text = probe_version(adapter, probe_environment, target)
        except Degraded as exc:
            legs = [LegOutcome("adapter", _AGG_DEGRADED, "DEGRADED", str(exc))]
            return _AGG_DEGRADED, summarize(
                target, policy_path, legs, None,
                "the adapter is present but unsound", facts,
            )
        # The raw banner is what the fact records; the extractor's output is
        # what selects the mode.
        facts["adapter_version_output"] = version_text

        choice = select_mode(
            extract_version(version_text), adapter.digest, platform_key()
        )
        if choice.mode is None:
            status = "DEGRADED" if choice.result == _AGG_DEGRADED else "INCOMPLETE"
            legs = [LegOutcome("adapter", choice.result, status, choice.reason)]
            return choice.result, summarize(
                target, policy_path, legs, None, choice.reason, facts,
            )
        # 5. The legs.  Reduced mode cannot reach Git, so it asks only the
        #    current-tree question and reports the history question INCOMPLETE.
        shim_dir = None
        shim_executable = None
        shim_interpreter = None
        relay_cm = nullcontext()
        if choice.mode == "full" and git is not None:
            if not invocation_log or not invocation_id:
                raise Degraded(
                    "full Git mediation requires a private invocation record")
            if os.name == "nt":
                if private is None:
                    raise Degraded(
                        "Windows full Git mediation requires a private workspace")
                relay_cm = _windows_git_relay(
                    private, git, invocation_log, invocation_id,
                    remote_urls_present, frozen_history, scenario="production",
                )
            else:
                shim_dir, shim_executable, shim_interpreter = _materialize_sweep_git_shim(
                    workdir, target, git, invocation_log, invocation_id,
                    remote_urls_present, history=frozen_history,
                )
        with relay_cm as windows_relay:
            if windows_relay is not None:
                shim_dir = str(windows_relay.executable.directory)
            environment = child_env(choice.mode, git, empty_dir, work.empty_config,
                                    shim_dir)
            facts["child_path"] = environment["PATH"]
            facts["empty_path_dir"] = empty_dir
            current_argv, current_report = _leg_argv(
                adapter, "current-tree", target, work
            )
            facts["current_tree_report"] = current_report
            legs_to_run = [("current-tree", current_argv, current_report)]
            pending: list[LegOutcome] = []
            common_dir = discovered_common_dirs[0] if discovered_common_dirs else None
            try:
                discovery = _history_discovery(target, common_dir)
            except TypeError:
                discovery = _history_discovery(target)
            facts["history_discovery"] = discovery
            if not discovery["git_dir_present"]:
                pending.append(LegOutcome(
                    "history", _AGG_INCOMPLETE, "INCOMPLETE",
                    "the target is a non-Git export, so the history question could "
                    f"not be asked; discovery {_escape(discovery)}",
                ))
            elif git is None:
                pending.append(LegOutcome(
                    "history", _AGG_INCOMPLETE, "INCOMPLETE",
                    git_reason or "git is absent; the history question was not asked",
                ))
            else:
                try:
                    has_commit: bool | None = probe_reachable_commit(
                        git, git_token, target
                    )
                except Degraded as exc:
                    pending.append(LegOutcome(
                        "history", _AGG_DEGRADED, "DEGRADED", str(exc)
                    ))
                    has_commit = None
                if has_commit is False:
                    pending.append(LegOutcome(
                        "history", None, _NOT_APPLICABLE,
                        "the repository carries no commit, so the history "
                        f"question has no applicable input; discovery "
                        f"{_escape(discovery)}",
                    ))
                elif has_commit is True:
                    if choice.mode != "full":
                        pending.append(LegOutcome(
                            "history", _AGG_INCOMPLETE, "INCOMPLETE",
                            "reduced provenance: Git is unreachable from the "
                            "child environment, so the history question was not "
                            "asked",
                        ))
                    elif discovery["shallow"]:
                        pending.append(LegOutcome(
                            "history", _AGG_INCOMPLETE, "INCOMPLETE",
                            "the repository is a shallow clone; the observed "
                            "boundary is reported and full-history coverage is "
                            f"NOT claimed; discovery {_escape(discovery)}",
                        ))
                    elif os.name == "nt" and frozen_history is None:
                        pending.append(LegOutcome(
                            "history", _AGG_DEGRADED, "DEGRADED",
                            "frozen history has not been bound to the Windows relay",
                        ))
                    else:
                        history_argv, history_report = _leg_argv(
                            adapter, "history", target, work,
                            frozen=(frozen_history is not None),
                        )
                        facts["history_report"] = history_report
                        legs_to_run.append(("history", history_argv, history_report))
            outcomes = _adapter_seam({
                "adapter": adapter, "target": target, "env": environment,
                "cwd": workdir, "legs": legs_to_run, "mode": choice.mode,
                "git_shim": shim_executable,
                "git_interpreter": shim_interpreter,
                "invocation_log": invocation_log,
                "invocation_id": invocation_id,
                "windows_private": private,
                "windows_relay": windows_relay,
                "remote_urls_present": remote_urls_present,
                "require_log": any(row[0] == "history" for row in legs_to_run),
                "required_scenario": "production",
            })
            triage_record = getattr(args, "triage_record", None)
            if triage_record:
                _write_private_triage_record(
                    Path(triage_record), target, outcomes + pending, private=private,
                )
            summary = summarize(
                target, policy_path, outcomes + pending, choice.mode,
                choice.reason, facts,
            )
    return summary["result"], summary


def run_sweep(
    args: argparse.Namespace,
    *,
    frozen_history: _WindowsFrozenHistory | None = None,
) -> tuple[int, dict[str, Any]]:
    """Run one sweep and release its private invocation-record binding.

    Promises:
    - Orchestrates the current-tree and history questions through one offline
      adapter and returns aggregate status without relaying adapter output.
    - Keeps missing legs incomplete, digest contradictions degraded, and clean
      results exclusive to full mode with a matching admitted digest.
    """
    global _ACTIVE_INVOCATION
    try:
        return _run_sweep_inner(args, frozen_history=frozen_history)
    except (Degraded, _GIT_READ.GitReadError, OSError):
        if sys.platform != "win32":
            raise
        target = Path(args.target).absolute()
        policy = Path(args.policy).absolute() if args.policy else _default_policy_path()
        reason = "the Windows private sweep workspace or worker could not be verified"
        legs = [LegOutcome("preflight", _AGG_DEGRADED, "DEGRADED", reason)]
        return _AGG_DEGRADED, summarize(target, policy, legs, None, reason, {})
    finally:
        _ACTIVE_INVOCATION = None


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - An ordinary invocation prints only the validated report or JSON summary
      with the sweep's aggregate exit status.
    - The explicit version-support command emits evidence only and never
      changes the admitted-artifact set.
    """
    args = build_parser().parse_args(argv)
    if args.verify_version_support is not None:
        return cmd_verify_version_support(args)
    result, summary = run_sweep(args)
    if args.security_verification:
        sys.stdout.write(
            json.dumps(child_document(summary), ensure_ascii=True,
                       sort_keys=True) + "\n"
        )
    elif args.json:
        sys.stdout.write(
            json.dumps(summary, ensure_ascii=True, sort_keys=True) + "\n"
        )
    else:
        sys.stdout.write(render_report(summary) + "\n")
    return result


if __name__ == "__main__":  # pragma: no cover -- exercised by subprocess
    raise SystemExit(main())
