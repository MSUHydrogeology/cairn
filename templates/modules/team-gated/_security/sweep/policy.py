# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate sweep policy, executable identities and scanner admission."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path
from typing import Any, NamedTuple


# --- the shared aggregate exit space -----------------------------------------
# Reuses python-security's space (that module installs its orchestrator at
# dev/tools/security.py audit) so an adopter reads one exit vocabulary across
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
#: doctrine at ``dev/modules/security.md`` states the cadence.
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
#: recorded in ``dev/release/gitleaks-version-support.md``.**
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
    """One admitted artifact: the digest measured, and where the evidence is.

    Promises:
    - Record the measured binary digest and its evidence identifier.
    """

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
    effect: no executable is resolved and no temporary file is materialized.

    Promises:
    - Represent a malformed policy that refuses the scan before side effects.
    """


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
    single node that names it.

    Promises:
    - Return the validated schema and reviewed fingerprints or raise PolicyError.
    """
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
    read, and the read is strict UTF-8.

    Promises:
    - Validate strict UTF-8 policy within the size cap. A bound release uses only its verified policy bytes.
    """
    bound = getattr(sys.modules[__package__], "__cairn_release_policy__", None)
    if bound is not None:
        bound_path, raw = bound
        if path != bound_path or not isinstance(raw, bytes) or len(raw) > _POLICY_MAX_BYTES:
            raise PolicyError("release policy does not match its verified input")
        try:
            return parse_policy(raw.decode("utf-8", "strict"))
        except UnicodeDecodeError:
            raise PolicyError("verified release policy is not strict UTF-8") from None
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
    -- returns ``None``, and ``None`` means *unmeasured*, not *probably fine*.

    Promises:
    - Interpret only exact numeric major, minor and patch version strings.
    """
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
    what counts as measured and ``None`` keeps meaning *unmeasured*.

    Promises:
    - Accept only the adapter's supported version-banner shapes.
    """
    if not isinstance(text, str):
        return text
    match = _VERSION_BANNER_RE.match(text)
    if match is None:
        return text
    return f"{match.group(1)}.{match.group(2)}.{match.group(3)}"


def platform_key() -> tuple[str, str]:
    """The ``(system, machine)`` half of an admitted-artifact key.

    Promises:
    - Return normalized platform and machine names for admission lookup.
    """
    return (platform.system().lower(), platform.machine().lower())


class ModeChoice(NamedTuple):
    """The outcome of mode selection.  ``mode`` is ``"full"``, ``"reduced"`` or
    ``None``; ``None`` means *refuse without executing a scan leg*.

    Promises:
    - Carry the selected scan mode or refusal and its reason.
    """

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


    Promises:
    - Distinguish a digest mismatch from an unmeasured artifact and preserve full and reduced modes.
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


# --- the executable trust boundary -------------------------------------------
#: The complete set of host executables this module trusts.  Enumerated rather
#: than generalized, so a reader can audit it: the adapter, and Git -- which the
#: runner invokes for the pre-execution configuration screen and which the
#: adapter invokes **transitively** for the history leg.
TRUST_ROOTS = ("gitleaks", "git")

#: Cap on the bytes hashed when digesting a resolved executable.
_DIGEST_MAX_BYTES = 512 * 1024 * 1024
_DIGEST_CHUNK = 1024 * 1024

class MissingExecutable(Exception):
    """The executable is not on the trusted host path.  **INCOMPLETE (5)** --
    absence is never clean, and it is never DEGRADED either: *absent* versus
    *present but unsound* is the contract.

    Promises:
    - Represent a missing host executable as incomplete evidence.
    """


class Degraded(Exception):
    """A refusal, or a result the runner cannot trust.  **DEGRADED (20)**.

    Promises:
    - Represent a refusal or an untrustworthy scan result.
    """


class Resolved(NamedTuple):
    """Promises:
    - Carry the resolved executable and the identity checked immediately before use.
    """

    name: str
    lexical: str
    resolved: str
    directory: str
    digest: str


def is_inside(candidate: str, root: str) -> bool:
    """Promises:
    - Test whether a candidate path falls inside the root.
    """
    try:
        return os.path.commonpath([candidate, root]) == root
    except ValueError:  # different roots, or relative-vs-absolute
        return False


def file_digest(path: str) -> str:
    """SHA-256 of *path*, streamed and bounded.  A file larger than the cap is
    a refusal, never a truncated hash.

    Promises:
    - Return the bounded file digest or refuse when the whole file cannot be hashed.
    """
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

    This is **shape and containment validation, not provenance**.

    Promises:
    - Select and identify a contained, trusted host executable before invocation.
    """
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
            if is_inside(candidate, root):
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
    candidate is revalidated as that same file.

    Promises:
    - Refuse an executable whose selected identity changed before invocation.
    """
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


_IGNORE_FILENAME = ".gitleaksignore"


def refuse_candidate_ignore_files(target: Path) -> None:
    """Refuse **before execution** when the candidate tree carries a
    ``.gitleaksignore`` anywhere -- regular file or symlink, at any depth.

    Required because the adapter loads the target's ignore file *even when*
    ``--gitleaks-ignore-path`` names a trusted empty file, and exposes no
    observed switch to disable that.  The walk does **not** follow symlinks.

    Promises:
    - Fail before scanning when the candidate supplies an ignore file.
    """
    for root, dirnames, filenames in os.walk(str(target), followlinks=False):
        for name in list(dirnames) + list(filenames):
            if name == _IGNORE_FILENAME:
                raise Degraded(
                    f"the candidate tree carries {os.path.join(root, name)!r}; "
                    f"the adapter loads it even when a trusted empty ignore "
                    f"path is named, so the run is refused before execution"
                )
