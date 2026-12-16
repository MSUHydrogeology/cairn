# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate the target and describe installed distributions and dependency reachability."""

from __future__ import annotations

import importlib.metadata
import json
import re
from pathlib import Path
from typing import NamedTuple

from .. import AuditDegraded


def validate_python_package(repo_root: Path, lock: dict) -> Path:
    """Resolve + validate the ``python_package`` token from the lockfile.

    v1 contract: exactly one repo-relative package directory. Validated
    fail-closed: present, repo-relative (no ``..`` / absolute), not the repo
    root (``.``), an existing directory, and symlink-contained within the repo.
    Multi-package coverage is a documented v2 limitation.

    Promises:
    - Refuses an unset, absent, unsafe or escaping package target.
    """
    token = (lock.get("tokens") or {}).get("python_package")
    if not token or not str(token).strip():
        raise AuditDegraded(
            "python_package token is unfilled in the lockfile; cannot scan "
            "(the install preflight should have prevented this)")
    rel = str(token).strip()
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts:
        raise AuditDegraded(
            f"python_package {rel!r} is not a contained repo-relative path")
    if rel in (".", "./", ""):
        raise AuditDegraded(
            f"python_package {rel!r} is the repo root; v1 requires a single "
            "package directory, not the whole repo")
    repo_resolved = repo_root.resolve()
    target = (repo_resolved / p)
    if target.is_symlink():
        raise AuditDegraded(f"python_package {rel!r} is a symlink; refusing")
    resolved = target.resolve()
    if repo_resolved not in resolved.parents and resolved != repo_resolved:
        raise AuditDegraded(
            f"python_package {rel!r} resolves outside the repo root (escape)")
    if not resolved.is_dir():
        raise AuditDegraded(
            f"python_package {rel!r} is not an existing directory (v1 supports "
            "a single package directory; multi-package layouts are a v2 gap)")
    return resolved


#: Bounds on the conda-metadata enumeration. The directory is derived from
#: ``sys.prefix`` and its records are package-controlled input, so the read is
#: capped in both record count and per-record size.
_CONDA_META_MAX_RECORDS = 20000
_CONDA_META_MAX_RECORD_BYTES = 4 * 1024 * 1024


class LocalBuilds(NamedTuple):
    """The per-run residual classification. **No baseline is stored.**

    Promises:
    - Records local-build residual evidence and unreadable metadata.
    """

    residual: int
    not_residual: int
    unknown: int
    residual_names: tuple[str, ...]


class CondaScope(NamedTuple):
    """Quantified non-coverage: what this leg did **not** audit.

    Promises:
    - Records Conda packages outside the Python dependency check.
    """

    applicable: bool
    records: int
    conda_only: int
    unknown: int


def local_build_disposition(raw: str | None) -> str:
    """PEP 610 disposition of one distribution's ``direct_url.json`` payload.

    Returns ``"residual"``, ``"not-residual"`` or ``"unknown"``. A distribution
    qualifies as locally built **iff** its ``dir_info`` carries ``editable``
    true, **or** it carries ``vcs_info``. A non-editable local path does not
    qualify, and neither does ``archive_info`` with a ``file://`` URL: read
    literally, "installed from a local path" admits every conda-forge build
    artifact -- 241 public packages on the environment this was measured on --
    which is exactly the drift the rule exists to prevent.

    ``raw`` is **package-controlled input**, the same trust class as tool
    output. An unreadable, undecodable or unparseable payload classifies
    ``"unknown"`` -- never ``"not-residual"``, never silently skipped -- and
    UNKNOWN gates CLEAN.

    Promises:
    - Classifies provided editable or local version-control metadata.
    """
    if raw is None:
        return "not-residual"
    try:
        record = json.loads(raw)
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
        return "unknown"
    if not isinstance(record, dict):
        return "unknown"
    if record.get("vcs_info"):
        return "residual"
    dir_info = record.get("dir_info")
    if isinstance(dir_info, dict) and dir_info.get("editable") is True:
        return "residual"
    return "not-residual"


def survey_local_builds(dists=None) -> LocalBuilds:
    """Apply :func:`local_build_disposition` across the installed set.

    This is a **parent-side** read, and legitimate only because the child is
    pinned to this interpreter by the fixed argv and the closed-allowlist
    environment. Remove that pin and this silently describes a different
    environment. Nothing is stored: v1 computes the residual per run and
    reports it, because a committed baseline derived from one mutable local
    environment would make an unrepresentative classification look like a
    portable security fact.

    Promises:
    - Counts local builds and unusable distribution metadata.
    """
    residual = not_residual = unknown = 0
    names: list[str] = []
    source = importlib.metadata.distributions() if dists is None else dists
    for dist in source:
        try:
            raw = dist.read_text("direct_url.json")
        except OSError:
            unknown += 1
            continue
        disposition = local_build_disposition(raw)
        if disposition == "residual":
            residual += 1
            names.append(_dist_name(dist) or "<unnamed>")
        elif disposition == "unknown":
            unknown += 1
        else:
            not_residual += 1
    return LocalBuilds(residual, not_residual, unknown, tuple(sorted(names)))


def _dist_name(dist) -> str | None:
    try:
        return dist.metadata["Name"]
    except (KeyError, TypeError, OSError):
        return None


def canonical_name(name: str) -> str:
    """PEP 503 canonical form, so ``scikit_learn`` and ``scikit-learn`` are one
    name across the two inventories.

    Promises:
    - Normalize a distribution name to lowercase with common separators.
    """
    return re.sub(r"[-_.]+", "-", name).strip("-").lower()


def installed_distribution_names() -> set[str]:
    """Promises:
    - Returns the observable names of Python distributions.
    """
    names = set()
    for dist in importlib.metadata.distributions():
        name = _dist_name(dist)
        if name:
            names.add(canonical_name(name))
    return names


# --------------------------------------------------------------------------
# The declared dependency closure -- a reachability axis for triage, never a
# gate. See ``resolve_declared_closure`` for the authority and the failure
# direction; the annotation it feeds decides nothing.
# --------------------------------------------------------------------------

#: Traversal bounds. Distribution metadata is package-controlled input, so the
#: walk is capped in both breadth and depth. The numbers are far above any real
#: closure -- a scientific stack enumerates a few hundred distributions and the
#: deepest real chains run tens of nodes -- so a legitimate closure never trips
#: a cap, while hostile or looping metadata cannot drive an unbounded walk.
#: Exceeding either cap makes the WHOLE closure unknown, never a truncated one:
#: a partial closure silently mislabels everything it did not reach.
_CLOSURE_NODE_CAP = 2000
_CLOSURE_DEPTH_CAP = 32

#: A PEP 508 requirement's distribution name, anchored at the start of the
#: stripped requirement. Anchoring is the point: an unanchored search finds a
#: name inside a version specifier or a marker, which is how a hand-built
#: closure produced entries like ``cffi~`` and ``mdurl~``.
_REQUIREMENT_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")

#: Environment-marker tokens. ``extra`` has to be recognised as a *variable*
#: rather than as text, so quoted strings are one token and bare identifiers
#: are another; a substring test for ``extra ==`` cannot tell the two apart.
_MARKER_TOKEN_RE = re.compile(
    r"""(?P<str>'[^']*'|"[^"]*")
      | (?P<op>===|==|!=|<=|>=|~=|<|>|\(|\)|,)
      | (?P<name>[A-Za-z_][A-Za-z0-9_.]*)
      | (?P<ws>\s+)""",
    re.VERBOSE,
)


def _split_requirement_marker(text: str) -> tuple[str, str | None]:
    """Split a PEP 508 requirement at its marker separator, quote-aware.

    The separator is the first ``;`` **outside** a quoted string. A naive
    ``split(";")`` cuts inside a quoted marker value and hands the parser a
    fragment."""
    quote = None
    for index, char in enumerate(text):
        if quote is not None:
            if char == quote:
                quote = None
        elif char in "'\"":
            quote = char
        elif char == ";":
            return text[:index], text[index + 1:]
    return text, None


def _tokenize_marker(marker: str) -> list[tuple[str, str]] | None:
    """Marker text -> ``(kind, text)`` tokens, or ``None`` if it does not
    tokenize. Whitespace is dropped, so adjacency is spacing-independent."""
    tokens: list[tuple[str, str]] = []
    position = 0
    while position < len(marker):
        match = _MARKER_TOKEN_RE.match(marker, position)
        if match is None:
            return None
        position = match.end()
        if match.lastgroup != "ws":
            tokens.append((match.lastgroup, match.group()))
    return tokens


def _marker_extra_disposition(marker: str) -> str:
    """How an environment marker bears on extras: ``included``,
    ``extras-gated``, ``unreadable`` or ``whole-closure-unknown``.

    Only an **equality** against the bare ``extra`` variable, in either operand
    order, gates a requirement on an extra. ``extra`` inside quotes is a value
    and means nothing here. Any other unquoted use of the variable is an
    expression whose truth this walk cannot decide, and deciding it wrongly
    would put a distribution in or out of the closure on a guess -- so it makes
    the whole closure unknown instead. Non-extras markers are included without
    evaluation: this is a triage axis, and a requirement excluded because it is
    Windows-only would read as out-of-closure on Linux, which is worse than
    including it."""
    tokens = _tokenize_marker(marker)
    if tokens is None:
        return "unreadable"
    for index, (kind, text) in enumerate(tokens):
        if kind != "name" or text != "extra":
            continue
        following = tokens[index + 1] if index + 1 < len(tokens) else None
        after = tokens[index + 2] if index + 2 < len(tokens) else None
        preceding = tokens[index - 1] if index >= 1 else None
        before = tokens[index - 2] if index >= 2 else None
        if following == ("op", "==") and after is not None and after[0] == "str":
            return "extras-gated"
        if preceding == ("op", "==") and before is not None and before[0] == "str":
            return "extras-gated"
        return "whole-closure-unknown"
    return "included"


def _requirement_edge(raw: str) -> tuple[str, str | None]:
    """One ``Requires-Dist`` line -> ``(disposition, normalized name | None)``.

    Dispositions: ``include`` (follow the edge), ``skip`` (extras-gated, not
    part of the default closure), ``unreadable`` (the edge cannot be named, so
    neither it nor anything beyond it is known), ``whole-closure-unknown``.

    An unnameable edge takes the **unreadable** disposition rather than the
    absent one. The distinction decides what the un-reached distributions are
    called: an absent requirement is genuinely not in the closure, while an
    edge that could not be read might have led anywhere, so calling the
    remainder ``out-of-closure`` would assert something this walk never
    established."""
    requirement, marker = _split_requirement_marker(raw.strip())
    match = _REQUIREMENT_NAME_RE.match(requirement.strip())
    if match is None:
        return "unreadable", None
    if marker is not None:
        disposition = _marker_extra_disposition(marker)
        if disposition != "included":
            return ("skip" if disposition == "extras-gated" else disposition), None
    return "include", canonical_name(match.group())


def _root_distributions(top_level: str) -> list[str] | None:
    """The installed distributions providing an importable top-level package,
    PEP 503-normalized, or ``None`` if the mapping cannot be read.

    ``packages_distributions()`` is the authority deliberately: it reports what
    is **installed**, which is the same world the audited leg reports on. A
    project file such as ``pyproject.toml`` describes what was *declared*, and
    a declared-versus-installed mismatch would silently reclassify real
    findings."""
    try:
        mapping = importlib.metadata.packages_distributions()
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return [canonical_name(name) for name in mapping.get(top_level, ())]


def _distribution_requirements(name: str) -> list[str] | None:
    """One installed distribution's ``Requires-Dist`` lines, or ``None`` when
    its metadata cannot be read. Called only for names already known to be
    installed, so ``None`` always means unreadable, never absent."""
    try:
        dist = importlib.metadata.distribution(name)
        return list(dist.requires or ())
    except Exception:  # noqa: BLE001 -- package-controlled metadata; any read
        return None    # failure is UNKNOWN, never an absent requirement


def resolve_declared_closure(
    python_package: Path,
) -> tuple[frozenset[str], frozenset[str]] | None:
    """The distributions reachable from the project's own package, and the
    distributions whose reachability could not be decided.

    Returns ``(in_closure, unknown)`` as PEP 503-normalized names, or ``None``
    when the **whole** closure is unknown -- a traversal cap exceeded, an
    ``extra`` expression this walk will not guess at, or a root that does not
    resolve to exactly one installed distribution.

    **Authority**: the installed metadata graph, rooted at the distribution
    providing the top-level package the lockfile's ``python_package`` names.

    **Failure direction, and why it is the whole point**: every *walk* failure
    moves a distribution toward ``unknown``, never toward ``in-closure`` or
    ``out-of-closure``. The one systematic exception is not a failure: an edge
    gated on an optional extra is not descended -- installed extras are not
    recoverable from metadata -- so a distribution reached only through an
    extra annotates ``out-of-closure`` rather than ``unknown``. That is a
    deliberate policy, disclosed in ``security.md``, and it is why the
    label is worded as *not on the unconditional path*. The result feeds a *reachability annotation* on a
    report and gates nothing -- no exit code, no tier, no coverage count -- so
    being wrong costs triage order, not coverage. That tolerance exists only
    because the annotation decides nothing; if it ever gates what is reported,
    this walk is no longer safe to be this approximate.

    Promises:
    - Resolves the bounded declared dependency closure or reports unknown.
    """
    discoverable = installed_distribution_names()
    roots = _root_distributions(python_package.name)
    if roots is None or len(roots) != 1:
        # Zero (or an ambiguous several) means the project's own package is not
        # identifiable in this environment, so nothing here can be partitioned.
        return None

    in_closure: set[str] = set()
    unknown_seeds: set[str] = set()
    remainder_unknown = False
    visited: set[str] = set()
    # A list plus a read index is the queue: breadth-first, no import.
    frontier: list[tuple[str, int]] = [(roots[0], 0)]
    head = 0
    while head < len(frontier):
        name, depth = frontier[head]
        head += 1
        if name in visited:
            continue          # the visited set is what terminates cycles
        visited.add(name)
        if len(visited) > _CLOSURE_NODE_CAP or depth > _CLOSURE_DEPTH_CAP:
            return None
        requirements = _distribution_requirements(name)
        if requirements is None:
            unknown_seeds.add(name)
            remainder_unknown = True
            continue
        in_closure.add(name)
        for raw in requirements:
            disposition, required = _requirement_edge(raw)
            if disposition == "whole-closure-unknown":
                return None
            if disposition == "unreadable":
                remainder_unknown = True
                continue
            if disposition == "skip":
                continue
            if required in discoverable:
                frontier.append((required, depth + 1))
            # An absent requirement terminates this branch contributing
            # nothing: it is not installed, so it is not in the audited set
            # either, and nothing downstream of it exists here to mislabel.

    if remainder_unknown:
        # An edge that could not be read might have reached anything the walk
        # did not, so the entire un-reached remainder is unknown rather than
        # out-of-closure. The reached set is still established and keeps its
        # in-closure answer.
        unknown = ((frozenset(discoverable) | frozenset(unknown_seeds))
                   - frozenset(in_closure))
    else:
        unknown = frozenset()
    return frozenset(in_closure), unknown


def conda_non_coverage(
    prefix: Path, python_dist_names: set[str], *,
    max_records: int = _CONDA_META_MAX_RECORDS,
    max_record_bytes: int = _CONDA_META_MAX_RECORD_BYTES,
) -> CondaScope:
    """Count -- and **only** count -- the conda-managed packages this leg did
    not audit.

    **Enumeration for reporting, never a lookup.** Not one of these names is
    queried against any advisory source; the count states what was *not*
    audited, so it can never be read as coverage. Conda / native advisory
    coverage is outside this module's declared scope.

    Bounded and fail-closed: ``conda-meta/*.json`` **only** (the directory also
    holds non-JSON ``history`` and ``state`` entries, on which an unguarded
    glob-plus-parse raises); a symlinked ``conda-meta`` is refused; the record
    count and each record's size are capped; and a malformed, oversized or
    unreadable record contributes **UNKNOWN** and is reported, never silently
    dropped.

    Promises:
    - Counts Conda-only packages and unreadable metadata without querying an advisory source.
    """
    try:
        meta = Path(prefix).resolve() / "conda-meta"
        if meta.is_symlink() or not meta.is_dir():
            return CondaScope(False, 0, 0, 0)
        records = sorted(meta.glob("*.json"))
    except OSError:
        return CondaScope(False, 0, 0, 0)
    if len(records) > max_records:
        # Over the bound: report the whole set UNKNOWN rather than parse it.
        return CondaScope(True, len(records), 0, len(records))
    names: set[str] = set()
    unknown = 0
    for record in records:
        try:
            if record.is_symlink() or not record.is_file():
                unknown += 1
                continue
            if record.stat().st_size > max_record_bytes:
                unknown += 1
                continue
            payload = json.loads(record.read_text(encoding="utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            unknown += 1
            continue
        name = payload.get("name") if isinstance(payload, dict) else None
        if not isinstance(name, str) or not name.strip():
            unknown += 1
            continue
        names.add(canonical_name(name))
    conda_only = names - {canonical_name(n) for n in python_dist_names}
    return CondaScope(True, len(records), len(conda_only), unknown)


#: The three reachability labels. They describe a *triage order*, never
#: coverage: a distribution labelled ``unknown`` here is still audited, still
#: reported, and still counted exactly as it was before the label existed.
_REACH_IN = "in-closure"
_REACH_OUT = "out-of-closure"
_REACH_UNKNOWN = "unknown"


def annotate_reachability(
    reported_name: str,
    closure: tuple[frozenset[str], frozenset[str]] | None,
) -> str:
    """Label one reported distribution against the declared closure.

    ``in_closure`` is consulted first, so a name in both sets reads
    ``in-closure``. The walk cannot produce that overlap today; fixing the
    order here means the answer does not depend on that staying true.

    Promises:
    - Adds triage labels without changing dependency coverage or findings.
    """
    if closure is None:
        # A closure that could not be established says nothing about any
        # distribution, so no distribution is labelled as though it did.
        return _REACH_UNKNOWN
    in_closure, unknown = closure
    canonical = canonical_name(reported_name)
    if canonical in in_closure:
        return _REACH_IN
    if canonical in unknown:
        return _REACH_UNKNOWN
    return _REACH_OUT
