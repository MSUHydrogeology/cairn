# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Select audited files and compare findings to the reviewed baseline."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

from . import __cairn_git_read__, __cairn_security_sources__, root_api
from .text import home_hit_lines, home_path_pattern, load_url_allowlist, scan_file, scan_text


class _AuditPaths:
    """The audit's project paths, computed on first use in audit mode."""

    def __init__(self) -> None:
        api = root_api()
        self.repo_root = Path(api["repo_root"]())
        self.git_folder = Path(api["tool_dir"]()) / "_git_read"
        self.startup_path = Path(api.get("__cairn_startup_file__", api["__file__"]))
        settings = Path(api["settings_dir"]())
        self.roots_manifest = settings / "content_scan_roots.txt"
        self.residual_baseline = settings / "content_scan_residuals.txt"


_AUDIT_PATHS: _AuditPaths | None = None


def _audit_paths() -> _AuditPaths:
    global _AUDIT_PATHS
    if _AUDIT_PATHS is None:
        _AUDIT_PATHS = _AuditPaths()
    return _AUDIT_PATHS


def _load_verified_git_read():
    """Load this delivery's sibling Git reader package from the bytes read here."""
    try:
        api = root_api()
        folder = _audit_paths().git_folder
        module = api["load_git_reader"](
            folder.parent, startup_source=api["read_source"](
                _audit_paths().startup_path, 256 << 10, root=_audit_paths().startup_path.parent))
    except Exception:
        raise RuntimeError("git-read-binding-failed") from None
    return module


_GIT_READ = __cairn_git_read__


def _git_read():
    """The verified Git reader, loaded from its files' bytes on first use; the
    result is kept here, and ``sys.modules`` is never read and is filled only
    under a name unique to the load."""
    global _GIT_READ
    if _GIT_READ is None:
        if __cairn_security_sources__ is not None:
            raise AuditError("git-read-binding-failed")
        _GIT_READ = _load_verified_git_read()
    return _GIT_READ


_AUDIT_TEXT_EXTS = (".md", ".txt")
_DISCUSSION_ROOTS = frozenset({"dev", "docs"})

# Documented, NARROW exclusions: the vendored base-cache (scanned
# upstream in Cairn) and frozen archives. The live, project-authored
# instruction surface is never excluded.
_AUDIT_TEXT_EXCLUDE_PREFIXES = ("dev/.cairn/base/",)
_AUDIT_TEXT_EXCLUDE_SEGMENTS = ("/archive/",)

# --- Resource budgets (Important #4) --------------------------------------
# Hostile agent-loaded text must not turn the required check into an
# availability failure that *skips* or reads clean. A per-file or aggregate
# breach is a distinct LOUD failure (exit 2), never a skip.
_MAX_FILE_BYTES = 8 * 1024 * 1024          # 8 MiB per file
_MAX_TOTAL_BYTES = 128 * 1024 * 1024       # 128 MiB across the audited set
_MAX_WALL_SECONDS = 120.0                  # whole-run wall-clock ceiling

# The Git query decides which repository bytes are scanned. Its environment is
# therefore an input boundary, not harmless ambience: GIT_DIR can redirect
# repository discovery. The fixed helper selects and revalidates the operator's
# executable, then supplies a closed environment and fixed execution controls.
_GIT_TIMEOUT_SECONDS = 60


class AuditError(Exception):
    """A fail-closed condition that maps to exit 2 (the scan cannot be
    trusted to have run).

    Promises:
    - Represent an incomplete audit that must report exit 2.
    """

    def __init__(self, message: str, *, roots: tuple[str, ...] = ()) -> None:
        """Promises:
        - Preserve the audit failure message and any missing required roots.
        """
        super().__init__(message)
        self.roots = roots


# --------------------------------------------------------------------------
# Audited-roots manifest
# --------------------------------------------------------------------------

_ROOTS_SENTINEL = "# content-scan-roots v1"
_ROOTS_SENTINEL_RE = re.compile(r"^#\s*content-scan-roots\s+v(\d+)\s*$")
_REQUIRED_ROOT_GAP = "no tracked .md or .txt files to the audited set"
_REQUIRED_ROOT_ADVICE = (
    "If one exists but Git does not track it, review it and then add it with "
    "`git add` (do not force-add an ignored file). Otherwise, restore it or "
    "fix `content_scan_roots.txt`."
)


def load_audit_roots(manifest_path: Path | None = None,
                     repo_root: Path | None = None) -> list[tuple[str, bool]]:
    """Parse the audited-roots manifest -> ``(repo-relative root, required)``.

    Each non-comment line is one repo-relative path (a file or a directory). A
    leading ``!`` marks the root **required**: a required root that is
    absent or contributes no tracked text is a coverage gap that fails the scan
    (enforced in :func:`audited_text_files`); an unmarked root is optional
    (scanned when present, silently absent otherwise). Validated fail-closed:
    the canonical sentinel must head the file; a root must not be absolute, must
    not contain a ``..`` segment, and must resolve *inside* the repo (no symlink
    escape). A missing / sentinel-less / empty / containment-violating manifest
    raises :class:`AuditError` (exit 2). Returns entries in file order.
    ``None`` arguments take the project's own paths.

    Promises:
    - Return ``(repo-relative root, required)`` for each manifest line in file
      order; a leading ``!`` marks a root required.
    - Raise ``AuditError`` for a missing, unreadable, sentinel-less or empty
      manifest, and for a root that is absolute, has a ``..`` segment or resolves
      outside the repository.
    """
    if manifest_path is None:
        manifest_path = _audit_paths().roots_manifest
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    try:
        text = manifest_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise AuditError(
            f"audited-roots manifest is missing: {manifest_path}") from exc
    except OSError as exc:
        raise AuditError(
            f"audited-roots manifest is unreadable: {exc}") from exc

    nonblank = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not nonblank or nonblank[0] != _ROOTS_SENTINEL:
        if nonblank and _ROOTS_SENTINEL_RE.match(nonblank[0]):
            raise AuditError(
                f"audited-roots manifest has an unsupported sentinel "
                f"{nonblank[0]!r}; only the exact {_ROOTS_SENTINEL!r} is "
                "accepted (no parser migration for other versions yet)")
        raise AuditError(
            "audited-roots manifest missing its canonical sentinel header "
            f"(first non-blank line must be exactly {_ROOTS_SENTINEL!r})")

    repo_resolved = repo_root.resolve()
    roots: list[tuple[str, bool]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        required = entry.startswith("!")
        rel = entry[1:].strip() if required else entry
        if not rel:
            continue
        p = Path(rel)
        if p.is_absolute() or ".." in p.parts or rel.startswith("-"):
            raise AuditError(
                f"audited root {rel!r} is not a contained repo-relative path "
                "(absolute, contains '..', or begins with '-' and could be "
                "parsed as a Git option)")
        # Containment: the (possibly non-existent) target must resolve inside
        # the repo. A symlinked root that points outside is rejected here.
        resolved = (repo_resolved / p).resolve()
        if resolved != repo_resolved and repo_resolved not in resolved.parents:
            raise AuditError(
                f"audited root {rel!r} resolves outside the repo root "
                f"({resolved}) -- refusing (symlink / escape)")
        # Keep the manifest's repo-relative identity in Git's canonical
        # forward-slash form on every host platform.
        roots.append((p.as_posix(), required))
    if not roots:
        raise AuditError(
            "audited-roots manifest declares no roots (an empty audited set "
            "is a failure, not a clean pass)")
    return roots


# --------------------------------------------------------------------------
# Audited file set (git-tracked, contained, budget-checked)
# --------------------------------------------------------------------------

def _resolve_git(repo_root: Path):
    """Select the validated operator Git once and retain its verified snapshot.

    This is not provenance authentication. Package-manager symlinks are fine
    when the helper can revalidate their resolved executable outside the tree
    being scanned.
    """
    found = shutil.which("git", path=os.environ.get("PATH"))
    if not found:
        raise AuditError("git is unavailable on the operator PATH")
    lexical = Path(found)
    if not lexical.is_absolute():
        raise AuditError(f"git resolved to a non-absolute path: {found!r}")
    try:
        resolved = lexical.resolve(strict=True)
        repo_resolved = repo_root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise AuditError(f"git or repository path could not be resolved: {exc}") from exc
    if resolved == repo_resolved or repo_resolved in resolved.parents:
        raise AuditError(
            f"git resolves inside the repository under scan ({resolved}); "
            "candidate-tree content may not choose the executable")
    if not resolved.is_file() or not os.access(resolved, os.X_OK):
        raise AuditError(
            f"git at {resolved} is not an executable regular file")
    try:
        snapshot = _git_read().select_git(
            str(repo_root), path_value=str(lexical.parent))
    except _git_read().GitReadError:
        raise AuditError(
            "git could not be safely resolved for audited-tree discovery") from None
    if snapshot is None:
        raise AuditError("git is unavailable on the operator PATH")
    if (os.path.normcase(snapshot.lexical) != os.path.normcase(str(lexical))
            or os.path.normcase(snapshot.resolved) != os.path.normcase(str(resolved))):
        raise AuditError("git identity changed during audited-tree validation")
    return snapshot


def _git_tracked(repo_root: Path, roots: list[str],
                 git_executable=None) -> list[str]:
    """List only the caller's literal roots through the selected helper snapshot."""
    snapshot = git_executable if git_executable is not None else _resolve_git(repo_root)
    if not roots:
        raise AuditError(
            "audited roots were empty; cannot resolve a trustworthy audited set")
    literal_roots = tuple(":(literal)" + root for root in roots)
    result = _git_read().run_git(
        str(repo_root), ("-c", "core.quotePath=false", "ls-files", "-z", "--",
                         *literal_roots),
        executable=snapshot, timeout=_GIT_TIMEOUT_SECONDS,
        output_limit=_git_read().HISTORY_MAX_BYTES)
    if result.state != "completed" or result.returncode != 0:
        raise AuditError(
            "git ls-files over the audited roots failed; cannot resolve a "
            "trustworthy audited set")
    try:
        return [rel for rel in os.fsdecode(result.stdout).split("\0") if rel]
    except (OSError, UnicodeError):
        raise AuditError(
            "git ls-files over the audited roots returned unusable data; "
            "cannot resolve a trustworthy audited set") from None


def _passes_audit_filters(rel: str) -> bool:
    """Whether *rel* has an audited extension and sits outside the documented
    exclusions."""
    if not rel.endswith(_AUDIT_TEXT_EXTS):
        return False
    if any(rel.startswith(p) for p in _AUDIT_TEXT_EXCLUDE_PREFIXES):
        return False
    if any(seg in ("/" + rel) for seg in _AUDIT_TEXT_EXCLUDE_SEGMENTS):
        return False
    return True


def _in_audit_roots(rel: str, roots: list[tuple[str, bool]]) -> bool:
    """Whether repo-relative *rel* is a root or sits under one of *roots* (as
    :func:`load_audit_roots` returns them)."""
    for root, _required in roots:
        if rel == root or rel.startswith(root.rstrip("/") + "/"):
            return True
    return False


def audited_text_files(repo_root: Path | None = None,
                       manifest_path: Path | None = None) -> list[Path]:
    """The deterministic audited text surface: git-tracked ``.md`` / ``.txt``
    under the manifest roots, plus the manifest itself, minus the documented
    exclusions, each contained (no symlink / escape) and within the per-file
    byte budget. Raises :class:`AuditError` (exit 2) on any untrustworthy
    condition, including a resolved-empty set.

    Promises:
    - Return the sorted tracked ``.md`` and ``.txt`` paths under the manifest roots
      and the manifest itself, minus the documented exclusions, each inside the
      repository with no link and within the per-file byte budget.
    - Raise ``AuditError`` for an untrustworthy condition: a required root that is
      absent or has no tracked text, a link or escape, an oversized file, or an
      empty result.
    - Use the captured Git reader for verified scans. Reject a missing
      reader before looking for any files on disk.
    """
    if __cairn_security_sources__ is not None:
        _git_read()
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    if manifest_path is None:
        manifest_path = _audit_paths().roots_manifest
    root_entries = load_audit_roots(manifest_path, repo_root)
    roots = [rel for rel, _req in root_entries]
    required_roots = [rel for rel, req in root_entries if req]
    repo_resolved = repo_root.resolve()
    git_executable = _resolve_git(repo_root)
    print(f"content_scan: Git executable {git_executable.resolved} (identity and "
          "containment validated; provenance not authenticated).")

    _passes_filters = _passes_audit_filters

    # The roots' OWN contribution decides the empty-set failure: if the named
    # roots resolve to zero tracked text files, the scan did not actually scan
    # the declared surface -> fail closed (exit 2). This is checked BEFORE the
    # manifest self-add, so manifest-self-inclusion cannot mask empty roots.
    root_rels = {
        rel for rel in _git_tracked(repo_root, roots, git_executable)
        if _passes_filters(rel)
    }

    # Every REQUIRED root must be present AND contribute >= 1 tracked
    # text file. A missing or empty required root silently shrinks coverage --
    # fail closed, naming the gap. (A file-root contributes itself; a dir-root
    # contributes anything beneath it.)
    missing_roots = []
    for req in required_roots:
        prefix = req.rstrip("/") + "/"
        if not any(r == req or r.startswith(prefix) for r in root_rels):
            missing_roots.append(req)
    if missing_roots:
        noun, verb = ("root", "adds") if len(missing_roots) == 1 else ("roots", "add")
        names = ", ".join(repr(root) for root in missing_roots)
        raise AuditError(
            f"The required {noun} ({names}) {verb} {_REQUIRED_ROOT_GAP}. "
            f"{_REQUIRED_ROOT_ADVICE}",
            roots=tuple(missing_roots))

    if not root_rels:
        raise AuditError(
            "the audited roots resolved to zero tracked text files -- an empty "
            "audited set is a failure, not a clean pass (the scanner did not "
            "actually scan the declared surface)")
    tracked = set(root_rels)
    # The manifest is itself in the audited set: a hostile edit to the
    # roots file must be scanned. Add it (when tracked under the repo) on top of
    # the roots' contribution.
    try:
        manifest_rel = manifest_path.resolve().relative_to(repo_resolved).as_posix()
        if manifest_rel in set(_git_tracked(
                repo_root, [manifest_rel], git_executable)):
            tracked.add(manifest_rel)
    except ValueError:
        pass  # manifest outside the repo (unusual); roots-only set

    files: list[Path] = []
    for rel in sorted(tracked):
        if not _passes_filters(rel):
            continue
        abs_p = repo_root / rel
        # Per-file containment (Important #3): reject symlinks and non-regular
        # files, and confirm the real path stays inside the repo. A tracked
        # symlink beneath a valid root that points at a secret / huge file
        # outside the repo is refused here, not followed.
        if abs_p.is_symlink():
            raise AuditError(
                f"audited path {rel!r} is a symlink; refusing to follow it "
                "(containment)")
        if not abs_p.is_file():
            continue
        resolved = abs_p.resolve()
        if repo_resolved not in resolved.parents:
            raise AuditError(
                f"audited path {rel!r} resolves outside the repo root "
                f"({resolved}) -- refusing (containment)")
        try:
            size = abs_p.stat().st_size
        except OSError as exc:
            raise AuditError(f"cannot stat audited path {rel!r}: {exc}") from exc
        if size > _MAX_FILE_BYTES:
            raise AuditError(
                f"audited path {rel!r} is {size} bytes, over the per-file "
                f"budget ({_MAX_FILE_BYTES}); refusing (resource budget)")
        files.append(abs_p)

    if not files:
        raise AuditError(
            "the audited set resolved to zero files -- an empty set is a "
            "failure, not a clean pass (the scanner did not actually scan)")
    total = sum(p.stat().st_size for p in files)
    if total > _MAX_TOTAL_BYTES:
        raise AuditError(
            f"audited set totals {total} bytes, over the aggregate budget "
            f"({_MAX_TOTAL_BYTES}); refusing (resource budget)")
    return files


# --------------------------------------------------------------------------
# Reviewed-residual baseline (multiset trust anchor)
# --------------------------------------------------------------------------

_FINGERPRINT_RE = re.compile(r"^[^\s#]+:[a-z][a-z0-9-]*:[0-9a-f]{12}$")
_BASELINE_SENTINEL = "# content-scan-residual-baseline v1"
_BASELINE_SENTINEL_RE = re.compile(
    r"^#\s*content-scan-residual-baseline\s+v(\d+)\s*$")


def _flag_fingerprint(repo_root: Path, rel: str, line_no: int,
                      pattern_id: str, line: str | None = None) -> str:
    """The residual-list key of a flag.  *line* is the line's text when the
    bytes are not on disk (staged bytes); otherwise it is read from disk."""
    rel = Path(rel).as_posix()
    if line is None:
        try:
            line = (repo_root / rel).read_text(
                encoding="utf-8", errors="replace").splitlines()[line_no - 1]
        except (OSError, IndexError):
            line = ""
    code_hash = hashlib.sha256(line.strip().encode("utf-8")).hexdigest()[:12]
    return f"{rel}:{pattern_id}:{code_hash}"


def _parse_baseline_text(text: str):
    counts: Counter = Counter()
    bad: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        fp = line.split("#", 1)[0].strip()
        if _FINGERPRINT_RE.match(fp):
            counts[fp] += 1
        else:
            bad.append(line)
    return counts, bad


def load_residual_baseline_checked(path: Path | None = None):
    """Availability-checked load -> ``(ok, Counter, reason)``.

    The reviewed baseline is the trust anchor separating NEW from known; its
    unavailability is an execution failure, not an advisory pass. Missing /
    unreadable / malformed / sentinel-less -> ``ok=False`` (exit 2). A
    deliberately-empty baseline is supported ONLY as a present file whose first
    non-blank line is exactly the canonical sentinel, matched by exact equality
    (an unsupported version fails closed, never a silent reinterpretation).

    Promises:
    - Return ``(ok, Counter, reason)``; ``ok`` is False, with a reason and an empty
      counter, for a baseline that is missing, unreadable, malformed or without
      exactly the canonical sentinel as its first non-blank line.
    - Accept an empty baseline only as a present file with that sentinel; never
      reinterpret an unsupported sentinel version.
    """
    if path is None:
        path = _audit_paths().residual_baseline
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return False, Counter(), f"reviewed baseline file is missing: {path}"
    except OSError as exc:
        return False, Counter(), f"reviewed baseline is unreadable: {exc}"
    nonblank = [ln.strip() for ln in text.splitlines() if ln.strip()]
    sentinel_shaped = [ln for ln in nonblank if _BASELINE_SENTINEL_RE.match(ln)]
    if not nonblank or nonblank[0] != _BASELINE_SENTINEL:
        if nonblank and _BASELINE_SENTINEL_RE.match(nonblank[0]):
            return (False, Counter(),
                    f"reviewed baseline has an unsupported sentinel "
                    f"{nonblank[0]!r}; only {_BASELINE_SENTINEL!r} is accepted")
        return (False, Counter(),
                "reviewed baseline missing its canonical sentinel header "
                f"(first non-blank line must be exactly {_BASELINE_SENTINEL!r})")
    if len(sentinel_shaped) != 1:
        return (False, Counter(),
                f"reviewed baseline has {len(sentinel_shaped)} sentinel-shaped "
                "lines (exactly one required)")
    counts, bad = _parse_baseline_text(text)
    if bad:
        return (False, counts,
                f"reviewed baseline has {len(bad)} malformed entr(y/ies); "
                f"first: {bad[0]!r}")
    return True, counts, ""


# --------------------------------------------------------------------------
# The scan
# --------------------------------------------------------------------------

def _scan_urls_for_adopter_rel(rel: str) -> bool:
    """Whether *rel* receives the strict URL detector in an adopter tree.

    The exception is deliberately narrower than the enabled class: only known
    discussion roots disable URL scanning. Everything else, including an
    unknown role, a typo such as ``doc/``, and root-level
    instruction files, stays enabled. This mapping is adopter-layout-specific;
    Cairn's source-tree caller correctly keeps its separate ``templates/**``
    classifier.
    """
    parts = Path(rel).parts
    return not parts or parts[0] not in _DISCUSSION_ROOTS

def run_content_scan(files: list[Path], repo_root: Path | None = None,
                     baseline_path: Path | None = None,
                     deadline: float | None = None):
    """In-process injection scan over ``files``, compared as a multiset against
    the reviewed baseline.

    Returns ``(exit, all_flags, new_flags, stale)`` -- ``0`` clean / ``1``
    advisory findings / ``2`` scan failure or baseline unavailable / ``3``
    STALE baseline authority. ``deadline`` is an absolute ``time.monotonic``
    ceiling, checked **before and after each file** -- a COOPERATIVE budget
    it cannot interrupt a single pathological file mid-scan (that would
    need a killable subprocess; out of v1 scope), but a one-file overrun is
    caught on the post-file check and fails closed (exit 2) rather than
    completing and reporting clean. Exceeding it is a resource-budget failure.

    URL scanning is disabled only for known ``dev/**`` and ``docs/**``
    discussion prose. Unknown roles fail closed to URL scanning enabled. The
    accepted bare-URL prose blind spot is stated in the module contract above.

    Promises:
    - Return ``(exit, all_flags, new_flags, stale)``: 0 clean, 1 advisory
      findings, 2 scan failure or unavailable baseline, 3 stale baseline
      authority.
    - Compare flags to the reviewed baseline as a multiset; a flag beyond it is
      NEW and an entry with no flag is stale.
    - Return exit 2 rather than a clean result when the deadline passes before or
      after a file.
    """
    if repo_root is None:
        repo_root = _audit_paths().repo_root
    if baseline_path is None:
        baseline_path = _audit_paths().residual_baseline
    baseline_ok, baseline, why = load_residual_baseline_checked(baseline_path)
    if not baseline_ok:
        print(f"content_scan: BASELINE UNAVAILABLE -- {why}. Failing the audit "
              "rather than treating every flag as advisory-NEW.", file=sys.stderr)
        return 2, [], [], []

    def _over_budget() -> bool:
        if deadline is not None and time.monotonic() > deadline:
            print("content_scan: WALL-CLOCK BUDGET EXCEEDED -- refusing "
                  "(cooperative resource budget); a partial / overrun scan must "
                  "not read clean.", file=sys.stderr)
            return True
        return False

    try:
        allow = load_url_allowlist()
        all_flags = []
        for p in files:
            if _over_budget():                       # before the file
                return 2, [], [], []
            rel = p.relative_to(repo_root).as_posix()
            for fl in scan_file(
                    p, scan_urls=_scan_urls_for_adopter_rel(rel),
                    url_allowlist=allow):
                fp = _flag_fingerprint(repo_root, rel, fl.line, fl.pattern_id)
                all_flags.append((rel, fl, fp))
            if _over_budget():                       # after the file, never mid-file
                return 2, [], [], []
    except Exception as exc:  # noqa: BLE001 -- ANY scan error is a failure
        print(f"content_scan: SCAN FAILED ({exc!r}) -- treating as a scanner "
              "failure (exit 2).", file=sys.stderr)
        return 2, [], [], []

    current = Counter(fp for _r, _fl, fp in all_flags)
    seen: Counter = Counter()
    new_flags = []
    for rel, fl, fp in all_flags:
        seen[fp] += 1
        if seen[fp] > baseline.get(fp, 0):
            new_flags.append((rel, fl, fp))
    stale = sorted(
        (fp, baseline[fp] - current.get(fp, 0))
        for fp in baseline if baseline[fp] > current.get(fp, 0)
    )
    if stale:
        return 3, all_flags, new_flags, stale
    if all_flags:
        return 1, all_flags, new_flags, stale
    return 0, all_flags, new_flags, stale


# --------------------------------------------------------------------------
# The commit-time check (shared by the pre-commit hook, archive.py and the
# release check)

#: Fixed sentences for a check that could not run.  A note never carries
#: exception text, a path or a folder name.
_NOTE_NO_HOME = "the home-path check could not run: no usable home folder"
_NOTE_HOME_FILE = "the home-path check failed on a file and was skipped for it"
_NOTE_INSTRUCTIONS = "the instruction checks could not run"
_NOTE_INSTRUCTIONS_FILE = ("an instruction check failed on a file and was "
                           "skipped for it")
_NOTE_TIME = "the instruction checks ran out of time"


def _commit_instruction_hits(repo_root: Path, files, hits: list, note) -> None:
    """The existing detectors over the files inside the audit's scope, with the
    audit's URL rule and time limit, minus flags on the residual list."""
    paths = _audit_paths()
    roots = load_audit_roots(paths.roots_manifest, repo_root)
    try:
        manifest_rel = paths.roots_manifest.resolve().relative_to(
            repo_root.resolve()).as_posix()
    except ValueError:
        manifest_rel = None
    ok, baseline, _why = load_residual_baseline_checked(paths.residual_baseline)
    remaining = Counter(baseline) if ok else Counter()
    allow = load_url_allowlist()
    deadline = time.monotonic() + _MAX_WALL_SECONDS
    for path, data in files:
        rel = Path(path).as_posix()
        if not (_in_audit_roots(rel, roots) or rel == manifest_rel):
            continue
        if not _passes_audit_filters(rel):
            continue
        if time.monotonic() > deadline:
            note(_NOTE_TIME)
            break
        try:
            text = data.decode("utf-8", errors="replace")
            text_lines = text.splitlines()
            for fl in scan_text(text, scan_urls=_scan_urls_for_adopter_rel(rel),
                                url_allowlist=allow):
                line = text_lines[fl.line - 1] if fl.line <= len(text_lines) else ""
                fp = _flag_fingerprint(repo_root, rel, fl.line, fl.pattern_id, line)
                if remaining[fp] > 0:
                    remaining[fp] -= 1
                    continue
                hits.append((path, fl.line, fl.pattern_id))
        except Exception:  # noqa: BLE001 -- one file must not drop the others
            note(_NOTE_INSTRUCTIONS_FILE)


def check_commit_text(repo_root, files, *, instruction_checks: bool = True):
    """Check ``(path, bytes)`` pairs for the committer's home path and, when
    *instruction_checks* is on, for the scanner's own flags.  Return
    ``(hits, notes)``.

    Promises:
    - For each (path, bytes) pair, run the ``home-path`` check first, on every
      file, NUL bytes included (decoded as UTF-8 with replacement, and also as
      UTF-16 when the bytes hold NUL); a marker clears it only in ``.md`` and
      only on the marker's own line and the next, never by block.
    - When instruction checks are on, then run the existing detectors on files
      inside the audit's scope with the audit's URL rule, within the audit's
      time limit, not counting a flag on the residual list.
    - Keep a failure in one file or one check from dropping any other result.
    - Return the hits as ``(path, line, pattern id)`` and a fixed note for each
      check that could not run, never exception text or a folder name.
    """
    repo_root = Path(repo_root)
    files = list(files)
    hits: list[tuple[str, int, str]] = []
    notes: list[str] = []

    def note(text: str) -> None:
        if text not in notes:
            notes.append(text)

    try:
        pattern, _reason = home_path_pattern()
    except Exception:  # noqa: BLE001
        pattern = None
    if pattern is None:
        note(_NOTE_NO_HOME)
    else:
        for path, data in files:
            try:
                lines = home_hit_lines(path, data, pattern)
            except Exception:  # noqa: BLE001 -- isolate per file
                note(_NOTE_HOME_FILE)
                continue
            hits.extend((path, n, "home-path") for n in sorted(lines))
    if instruction_checks:
        try:
            _commit_instruction_hits(repo_root, files, hits, note)
        except Exception:  # noqa: BLE001 -- a failed check is a note
            note(_NOTE_INSTRUCTIONS)
    return hits, notes
