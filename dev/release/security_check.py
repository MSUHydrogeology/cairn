#!/usr/bin/env python3
"""Run Cairn's release Bandit scan or portable security sweep.

Bandit derives its targets from the published install manifest and Cairn's
development surfaces. The release entry executes the committed checker in
an exact-byte detached checkout using Python 3.13. The cut sweep verifies
its committed runner and policy in the clean cut clone.

Promises:
- Refuse an absent, incomplete or blocking Bandit result on the release path.
- Bind release Bandit to the requested clean commit and verified child checkout.
- Run the direct cut sweep only with the exact committed runner and policy.
"""
from __future__ import annotations

import hashlib
import json
import locale
import os
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from contextvars import ContextVar
from collections.abc import Iterator, Mapping
from pathlib import Path

CAIRN_ROOT = Path(__file__).resolve().parents[2]
_LAUNCHER_TOOLS = CAIRN_ROOT / 'dev/tools'
sys.path.insert(0, str(CAIRN_ROOT))

from install._scaffold.config import (  # noqa: E402  (trust anchor: narrowest owner)
    _MODULE_MAPPINGS,
)
from install._scaffold.install import install_manifest  # noqa: E402
from install._scaffold.layout_catalog import LAYOUT_INSTALLS  # noqa: E402
_BLOCKING_SEVERITIES = {"MEDIUM", "HIGH"}

#: The **closed** set of severities a Bandit report may carry. Read from the
#: scanner's own source -- ``bandit.core.constants.RANKING`` under Bandit 1.9.4
#: -- not guessed, and hard-coded rather than imported because this module must
#: load on a machine with no Bandit installed (that is the whole point of the
#: fail-closed absence branch below).
#:
#: A value outside this set is **unclassifiable evidence**, not a
#: low-severity finding. Both severity predicates in this repository treat an
#: unknown value as "below MEDIUM", so a renamed or added Bandit severity would
#: be neither blocking nor liveness-confirming -- silently. Rejecting the report
#: at validation is one rule instead of teaching every predicate a fallback.
_KNOWN_SEVERITIES = frozenset({"UNDEFINED", "LOW", "MEDIUM", "HIGH"})

#: Fields every finding must carry for the rules below to mean anything.
_REQUIRED_FINDING_FIELDS = ("filename", "test_id", "issue_severity",
                            "line_number", "issue_text")
_REQUIRED_ERROR_FIELDS = ("filename", "reason")

#: Triaged-acceptable Bandit findings, keyed by (repo-relative file,
#: test_id), each with a mandatory rationale. The single source of truth
#: for both this release command and the dev gate.
#:
#: **Self-retiring.** ``run_bandit`` fails closed on any key here that the
#: scan does not actually report at blocking severity. A suppression that no
#: longer suppresses anything is not harmless: it is a standing permission for
#: a *future* finding at that (file, test_id), granted by a rationale written
#: about code that has since changed, and nothing would say so. Rationale
#: stays mandatory; liveness is an **additional** condition, not a substitute.
#:
#: On 2026-08-05 the sole entry
#: (``templates/modules/team-gated/link_check.py``, ``B310``) was measured
#: absent from the report -- Bandit 1.9.4 under Python 3.13.13 reports only
#: LOW findings there -- and was deleted rather than left as a latch. Its
#: rationale (the opt-in, SSRF-guarded external-link probe) is preserved in
#: that module and in ``SECURITY.md``'s documented residual risks. The list is
#: empty since Pulse's one XML parse left with its test comparison; an entry
#: added later is subject to the same report-liveness check.
ALLOWLIST: dict[tuple[str, str], str] = {}


def _is_full_sha(value: object) -> bool:
    """Accept only complete SHA-1 or SHA-256 Git object IDs."""
    return (type(value) is str and len(value) in {40, 64}
            and all(c in "0123456789abcdef" for c in value))


class _RepoStateError(RuntimeError):
    """A repository fact the command could not establish.

    Never converted into "the fact does not hold" -- an unestablishable state
    is a fail-closed condition of its own, which is why every raiser reports
    the git stderr rather than returning a bare False.
    """


#: Git config forced onto every invocation below: an in-repo ``.git/config``
#: key must not be able to steer, or execute during, the state check that
#: decides whether a release may be cut. Command-line ``-c`` outranks system,
#: global, repository and worktree config.
_STERILE_GIT_CONFIG: dict[str, str] = {
    "core.useReplaceRefs": "false",   # refs/replace/<sha> forges `show` output
    "core.hooksPath": os.devnull,     # a hook is candidate-supplied execution
    "core.fsmonitor": "false",        # a monitor program runs during `status`
    "core.quotePath": "false",        # non-ASCII paths must read back raw
    "diff.external": "",
    "core.pager": "cat",
}


def _sterile_git_env() -> dict[str, str]:
    """The child environment for the state-check git calls.

    Every ``GIT_*`` variable is **dropped** rather than denylisted by name.
    The steering set is large (``GIT_DIR``, ``GIT_WORK_TREE``,
    ``GIT_INDEX_FILE``, ``GIT_CONFIG_*``, ``GIT_EXTERNAL_DIFF``,
    ``GIT_OBJECT_DIRECTORY``, the pathspec flags) and grows between releases,
    so dropping the prefix and putting back what is needed fails safe where an
    enumerated denylist does not. The rest of the environment is the
    operator's and is left alone -- a scope statement, not a trust claim.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


# None means the release entry is still checking the helpers themselves.
# Outside that check, a command uses one captured reader for its lifetime.
_READER = ContextVar("release_reader", default=None)


def _release_reader():
    """Use the candidate reader once bound, or this launcher's for standalone calls."""
    reader = _READER.get()
    if reader is None:
        tools = _LAUNCHER_TOOLS
        path = tools / "tool_startup.py"
        api = runpy.run_path(str(path))
        reader = api["load_git_reader"](tools, startup_source=api["read_source"](
            path, 256 << 10, root=tools))
    return reader


def _git_at(repo_root: Path, *args: str) -> subprocess.CompletedProcess:
    """Return the text view of the same sterile Git operation."""
    result = _git_bytes_at(repo_root, *args)
    return subprocess.CompletedProcess(result.args, result.returncode,
                                       os.fsdecode(result.stdout), os.fsdecode(result.stderr))


def _git(*args: str) -> subprocess.CompletedProcess:
    """Run one Git command against the release checkout."""
    return _git_at(CAIRN_ROOT, *args)


def _git_bytes_at(repo_root: Path, *args: str,
                  input_bytes: bytes | None = None) -> subprocess.CompletedProcess:
    """Read through checked services once available. Keep bootstrap and writes independent."""
    reader = _READER.get()
    if reader is not None and args[0] not in {"read-tree", "clone", "fsck", "worktree"}:
        result = reader.read_release(repo_root, args, input_data=input_bytes)
        if result.returncode is None:
            raise _RepoStateError(f"Git read failed ({result.reason})")
        return subprocess.CompletedProcess(args, result.returncode, result.stdout, result.stderr)
    git = shutil.which("git")
    if git is None:
        raise _RepoStateError("git was not found on PATH")
    overrides = [part for k, v in _STERILE_GIT_CONFIG.items() for part in ("-c", f"{k}={v}")]
    try:
        return subprocess.run(
            [git, "-C", str(repo_root), *overrides, *args],
            capture_output=True, text=False, check=False,
            env=_sterile_git_env(), input=input_bytes,
        )
    except OSError as exc:
        raise _RepoStateError(f"could not run git ({exc})") from None


def _require_checkout_root() -> None:
    """Refuse unless ``CAIRN_ROOT`` is the top level of the worktree.

    ``git -C <path>`` **discovers upward**, so "a repository answered" is not
    "the repository this command names answered": run from a copy of the tree
    nested under some other checkout, every state check below would report on
    that outer repository and the run would pass against a commit the operator
    never named.
    """
    p = _git("rev-parse", "--show-toplevel")
    top = (p.stdout or "").strip()
    if p.returncode != 0 or not top:
        raise _RepoStateError(
            f"{CAIRN_ROOT} is not inside a git repository "
            f"({(p.stderr or '').strip() or 'git rev-parse failed'})")
    if Path(top).resolve() != CAIRN_ROOT.resolve():
        raise _RepoStateError(
            f"{CAIRN_ROOT} is not the top level of a git worktree -- git "
            f"discovered {Path(top).resolve()} by walking upward")


def _head_commit() -> str:
    """The full object id of ``HEAD`` at this repository's format, or raise."""
    p = _git("rev-parse", "--verify", "--end-of-options", "HEAD^{commit}")
    sha = (p.stdout or "").strip()
    # Width comes from the repository's object format, never a literal 40: a
    # SHA-256 repository returns a valid 64-hex HEAD, and a fixed-width check
    # rejects it before any helper is reached.
    width = _OBJECT_FORMAT_WIDTH[_repository_object_format(CAIRN_ROOT)]
    if p.returncode != 0 or len(sha) != width or any(
            c not in "0123456789abcdef" for c in sha):
        raise _RepoStateError(
            f"HEAD does not resolve to a full commit id "
            f"({(p.stderr or '').strip() or sha!r})")
    return sha


def _dirty_entries() -> list[str]:
    """Porcelain status lines for tracked **and untracked** changes."""
    p = _git("status", "--porcelain", "--untracked-files=all")
    if p.returncode != 0:
        raise _RepoStateError(
            f"could not read the worktree status "
            f"({(p.stderr or '').strip() or 'git status failed'})")
    return [ln for ln in (p.stdout or "").splitlines() if ln.strip()]


def _format_dirty(entries: list[str]) -> str:
    shown = ", ".join(ln[3:] for ln in entries[:5])
    more = f" (+{len(entries) - 5} more)" if len(entries) > 5 else ""
    return shown + more


def repo_state_preflight() -> tuple[int, str | None]:
    """Phase 1. Returns ``(rc, head)``; ``head`` is None on any refusal."""
    try:
        _require_checkout_root()
        head = _head_commit()
        dirty = _dirty_entries()
    except _RepoStateError as exc:
        print(f"security_check: repository state could not be established "
              f"({exc}) -- FAIL CLOSED. A release security run must name the "
              f"commit it is evidence about.", file=sys.stderr)
        return 1, None
    if dirty:
        print(f"security_check: worktree is not clean ({len(dirty)} tracked or "
              f"untracked change(s)) -- FAIL CLOSED. The bytes scanned must be "
              f"the bytes the tagged commit carries: "
              f"{_format_dirty(dirty)}", file=sys.stderr)
        return 1, None
    print(f"security_check: preflight OK -- clean worktree at {head}.")
    return 0, head


def repo_state_postflight(head: str) -> int:
    """Phase 1, second half: the candidate must not have moved mid-run."""
    try:
        now = _head_commit()
        dirty = _dirty_entries()
    except _RepoStateError as exc:
        print(f"security_check: repository state could not be re-established "
              f"after the phases ({exc}) -- FAIL CLOSED.", file=sys.stderr)
        return 1
    if now != head:
        print(f"security_check: HEAD moved during the run ({head} -> {now}) "
              f"-- FAIL CLOSED. The phases above measured a candidate that is "
              f"no longer checked out.", file=sys.stderr)
        return 1
    if dirty:
        print(f"security_check: the worktree was modified during the run "
              f"({len(dirty)} change(s)) -- FAIL CLOSED. "
              f"{_format_dirty(dirty)}", file=sys.stderr)
        return 1
    return 0


#: Object format -> full object-id width. The single place a width is named.
_OBJECT_FORMAT_WIDTH = {"sha1": 40, "sha256": 64}


def _repository_object_format(repo_root: Path) -> str:
    """The repository's own object format, or a refusal.

    **There is no default.** A missing, unreadable or non-repository root
    refuses rather than falling back to Git's process default of SHA-1 --
    that fallback is precisely the failure this function exists to remove.
    """
    proc = _git_at(repo_root, "rev-parse", "--show-object-format")
    fmt = (proc.stdout or "").strip()
    if proc.returncode != 0 or fmt not in _OBJECT_FORMAT_WIDTH:
        raise _RepoStateError(
            f"could not establish the object format of {str(repo_root)!r} "
            f"({(proc.stderr or '').strip() or fmt!r}); refusing rather than "
            f"assuming SHA-1")
    return fmt


def _blob_oid_at(repo_root: Path, data: bytes) -> str:
    """Ask **Git** for the blob id of *data*, under *repo_root*'s format.

    Replaces a Python reimplementation of Git's blob framing
    (``b"blob " + len + NUL + data`` hashed with sha1/sha256). Cairn does not
    reimplement a Git object algorithm when the native plumbing produces the
    same fact.

    The call is sterile and read-only by construction: **no ``-w``** (nothing
    is written to the object database), **no path argument and no ``--path``**
    (so no `.gitattributes` filter or eol conversion participates), and the
    repository is **explicit** -- there is no default root.
    """
    fmt = _repository_object_format(repo_root)
    width = _OBJECT_FORMAT_WIDTH[fmt]
    proc = _git_bytes_at(repo_root, "hash-object", "-t", "blob", "--stdin",
                         input_bytes=data)
    oid = os.fsdecode(proc.stdout or b"").strip()
    if proc.returncode != 0 or len(oid) != width or any(
            c not in "0123456789abcdef" for c in oid):
        detail = os.fsdecode(proc.stderr or b"").strip()
        raise _RepoStateError(
            f"git hash-object did not return a {width}-hex {fmt} id "
            f"({detail or oid!r})")
    return oid


def _committed_blobs(repo_root: Path, head: str) -> dict[str, tuple[str, str]]:
    """Return ``path -> (mode, oid)`` for every committed blob at *head*."""
    proc = _git_bytes_at(repo_root, "ls-tree", "-r", "-z", "--full-tree", head)
    if proc.returncode != 0:
        detail = os.fsdecode(proc.stderr or b"").strip()
        raise _RepoStateError(
            f"could not enumerate committed tree {head} "
            f"({detail or 'git ls-tree failed'})")
    entries: dict[str, tuple[str, str]] = {}
    for record in (proc.stdout or b"").split(b"\0"):
        if not record:
            continue
        try:
            metadata, raw_path = record.split(b"\t", 1)
            raw_mode, raw_kind, raw_oid = metadata.split(b" ", 2)
        except ValueError as exc:
            raise _RepoStateError(
                "git ls-tree returned a malformed NUL-delimited record") from exc
        rel = os.fsdecode(raw_path)
        path = Path(rel)
        if path.is_absolute() or not path.parts or ".." in path.parts:
            raise _RepoStateError(
                f"committed tree contains unsafe path {rel!r}")
        if raw_kind != b"blob":
            raise _RepoStateError(
                f"committed path {rel!r} is {os.fsdecode(raw_kind)!r}, not a "
                "self-contained blob (submodules are not release evidence)")
        if rel in entries:
            raise _RepoStateError(f"committed tree repeats path {rel!r}")
        entries[rel] = (raw_mode.decode("ascii"), raw_oid.decode("ascii"))
    if not entries:
        raise _RepoStateError("committed tree contains no blobs")
    return entries


def _checkout_leaf_paths(repo_root: Path) -> set[str]:
    """Enumerate every non-directory worktree object except Git metadata."""
    leaves: set[str] = set()
    try:
        for base, dirs, files in os.walk(repo_root, followlinks=False):
            base_path = Path(base)
            if base_path == repo_root:
                dirs[:] = [name for name in dirs if name != ".git"]
                files = [name for name in files if name != ".git"]
            for name in list(dirs):
                candidate = base_path / name
                if candidate.is_symlink():
                    leaves.add(candidate.relative_to(repo_root).as_posix())
                    dirs.remove(name)
            for name in files:
                leaves.add((base_path / name).relative_to(repo_root).as_posix())
    except OSError as exc:
        raise _RepoStateError(
            f"could not enumerate detached checkout bytes ({exc})") from None
    return leaves


def _read_committed_payloads(
        repo_root: Path,
        entries: Mapping[str, tuple[str, str]]) -> dict[str, bytes]:
    """Read every requested blob in one ``git cat-file --batch`` exchange."""
    ordered = list(entries.items())
    request = b"".join(oid.encode("ascii") + b"\n"
                       for _rel, (_mode, oid) in ordered)
    proc = _git_bytes_at(
        repo_root, "cat-file", "--batch", input_bytes=request)
    if proc.returncode != 0:
        detail = os.fsdecode(proc.stderr or b"").strip()
        raise _RepoStateError(
            f"could not read committed blobs ({detail or 'git cat-file failed'})")
    output = proc.stdout or b""
    cursor = 0
    payloads: dict[str, bytes] = {}
    for rel, (_mode, expected_oid) in ordered:
        line_end = output.find(b"\n", cursor)
        if line_end < 0:
            raise _RepoStateError("git cat-file returned a truncated header")
        header = output[cursor:line_end].split(b" ")
        if len(header) != 3:
            raise _RepoStateError(
                f"git cat-file returned a malformed header for {rel!r}")
        raw_oid, raw_kind, raw_size = header
        try:
            size = int(raw_size)
        except ValueError as exc:
            raise _RepoStateError(
                f"git cat-file returned a malformed size for {rel!r}") from exc
        cursor = line_end + 1
        end = cursor + size
        if end >= len(output) or output[end:end + 1] != b"\n":
            raise _RepoStateError(
                f"git cat-file returned a truncated payload for {rel!r}")
        if raw_oid.decode("ascii") != expected_oid or raw_kind != b"blob":
            raise _RepoStateError(
                f"git cat-file returned the wrong object for {rel!r}")
        payloads[rel] = output[cursor:end]
        cursor = end + 1
    if cursor != len(output):
        raise _RepoStateError("git cat-file returned unexpected trailing bytes")
    return payloads


def _materialize_committed_checkout(repo_root: Path, head: str) -> None:
    """Populate a ``--no-checkout`` worktree directly from committed blobs.

    Normal checkout invokes configured smudge filters before any verifier can
    inspect their result. Reading objects with ``cat-file`` avoids executing
    those repository-local programs at all.
    """
    entries = _committed_blobs(repo_root, head)
    payloads = _read_committed_payloads(repo_root, entries)
    root = repo_root.resolve(strict=True)
    for rel, (mode, _oid) in entries.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        data = payloads[rel]
        if mode == "120000":
            target = Path(os.fsdecode(data))
            if target.is_absolute():
                raise _RepoStateError(
                    f"committed symlink {rel!r} has an absolute target")
            resolved = (path.parent / target).resolve(strict=False)
            if resolved != root and root not in resolved.parents:
                raise _RepoStateError(
                    f"committed symlink {rel!r} resolves outside the detached "
                    "checkout")
            os.symlink(os.fsdecode(data), path)
        elif mode in {"100644", "100755"}:
            path.write_bytes(data)
            path.chmod(0o755 if mode == "100755" else 0o644)
        else:
            raise _RepoStateError(
                f"committed path {rel!r} has unsupported mode {mode!r}")


def _populate_committed_index(repo_root: Path, head: str) -> None:
    """Make Git's status baseline describe *head* without checking files out.

    ``worktree add --no-checkout`` creates an empty per-worktree index. The
    exact-byte materializer writes the committed files itself, so leaving that
    index empty makes the child preflight report every path as deleted. A plain
    ``read-tree`` updates only the index; it does not run checkout filters or
    replace the blob materialization and verification below.
    """
    proc = _git_at(repo_root, "read-tree", "--reset", head)
    if proc.returncode != 0:
        raise _RepoStateError(
            "could not populate detached checkout index "
            f"({(proc.stderr or '').strip() or 'git read-tree failed'})")


def _verify_committed_index(
        repo_root: Path,
        expected: Mapping[str, tuple[str, str]]) -> None:
    """Require every stage-0 index entry to match the committed tree.

    Windows does not expose Git's executable flag through ``stat``. The index
    remains a useful mode source there, provided its complete path/mode/object
    set is compared and any unmerged or ambiguous entry refuses.
    """
    proc = _git_bytes_at(repo_root, "ls-files", "--stage", "-z")
    if proc.returncode != 0:
        detail = os.fsdecode(proc.stderr or b"").strip()
        raise _RepoStateError(
            "could not enumerate detached checkout index "
            f"({detail or 'git ls-files failed'})")
    entries: dict[str, tuple[str, str]] = {}
    for record in (proc.stdout or b"").split(b"\0"):
        if not record:
            continue
        try:
            metadata, raw_path = record.split(b"\t", 1)
            raw_mode, raw_oid, raw_stage = metadata.split(b" ", 2)
            mode = raw_mode.decode("ascii")
            oid = raw_oid.decode("ascii")
            stage = raw_stage.decode("ascii")
        except (ValueError, UnicodeDecodeError) as exc:
            raise _RepoStateError(
                "git ls-files returned a malformed stage entry") from exc
        rel = os.fsdecode(raw_path)
        if not rel or stage != "0":
            raise _RepoStateError(
                f"detached checkout index has a non-stage-0 entry for {rel!r}")
        if rel in entries:
            raise _RepoStateError(
                f"detached checkout index repeats path {rel!r}")
        entries[rel] = (mode, oid)
    if entries != dict(expected):
        missing = sorted(set(expected) - set(entries))[:5]
        extra = sorted(set(entries) - set(expected))[:5]
        changed = sorted(path for path in set(entries) & set(expected)
                         if entries[path] != expected[path])[:5]
        raise _RepoStateError(
            "detached checkout index does not match the committed tree "
            f"(missing={missing}, extra={extra}, changed={changed})")


def _checkout_bytes(root: Path, rel: str, mode: str) -> bytes:
    """Read a checked regular file or the literal target of a contained link."""
    path = root / rel
    try:
        metadata = path.lstat()
        if mode == "120000":
            if not stat.S_ISLNK(metadata.st_mode):
                raise _RepoStateError(
                    f"committed symlink {rel!r} is not a symlink on disk")
            data = os.fsencode(os.readlink(path))
            resolved = path.resolve(strict=True)
            if resolved != root and root not in resolved.parents:
                raise _RepoStateError(
                    f"committed symlink {rel!r} resolves outside the "
                    "detached checkout")
        elif mode in {"100644", "100755"}:
            if not stat.S_ISREG(metadata.st_mode):
                raise _RepoStateError(
                    f"committed file {rel!r} is not a regular file on disk")
            if os.name != "nt":
                is_executable = bool(metadata.st_mode & stat.S_IXUSR)
                if is_executable != (mode == "100755"):
                    raise _RepoStateError(
                        f"committed file {rel!r} has the wrong executable mode")
            data = path.read_bytes()
        else:
            raise _RepoStateError(
                f"committed path {rel!r} has unsupported mode {mode!r}")
    except _RepoStateError:
        raise
    except (OSError, RuntimeError) as exc:
        raise _RepoStateError(
            f"could not read detached checkout path {rel!r} ({exc})") from None
    return data


def _verify_initial_blobs(root: Path, head: str,
                          expected: dict[str, tuple[str, str]]) -> dict[str, bytes]:
    """Bind the observed bytes to Git IDs before loading the checked reader."""
    width = _OBJECT_FORMAT_WIDTH[_repository_object_format(root)]
    fingerprints = {}
    paths = bytearray()
    try:
        parent = Path(tempfile.gettempdir()).resolve(strict=True)
        if parent.is_relative_to(root):
            raise _RepoStateError("choose a temporary directory outside the checkout")
        with tempfile.TemporaryDirectory(dir=parent, prefix="cairn-blobs-") as temp:
            # Git's line protocol sees only generated names. It never reopens
            # project paths or follows a project symlink to read its contents.
            for index, (rel, (mode, _)) in enumerate(expected.items()):
                data = _checkout_bytes(root, rel, mode)
                copy = Path(temp) / str(index)
                name = os.fsencode(copy.as_posix())
                if b"\n" in name or b"\r" in name or name.startswith(b'"'):
                    raise _RepoStateError("ambiguous temporary path for git hash-object")
                with copy.open("xb") as output:
                    if output.write(data) != len(data):
                        raise _RepoStateError(f"incomplete temporary copy of {rel!r}")
                paths.extend(name + b"\n")
                fingerprints[rel] = hashlib.sha256(data).digest()
            proc = _git_bytes_at(root, "hash-object", "--no-filters", "--stdin-paths",
                                 input_bytes=bytes(paths))
    except OSError as exc:
        raise _RepoStateError(f"could not stage checkout bytes for Git ({exc})") from None

    lines = (proc.stdout or b"").split(b"\n")
    if proc.returncode or len(lines) != len(expected) + 1 or lines.pop() != b"":
        raise _RepoStateError(f"git hash-object failed or returned an invalid list for {head}")
    for (rel, (_, oid)), actual in zip(expected.items(), lines, strict=True):
        if len(oid) != width or not _is_full_sha(oid) or actual != oid.encode("ascii"):
            raise _RepoStateError(
                f"detached checkout path {rel!r} does not match commit {head}")
    return fingerprints


_CheckoutReference = tuple[str, dict[str, tuple[str, str]], dict[str, bytes]]


def _verify_committed_checkout(repo_root: Path, head: str,
                               reference: _CheckoutReference | None = None) -> _CheckoutReference:
    """Require exactly the committed paths, modes, link targets, and bytes.

    Each process asks Git to identify its first read. Later reads compare
    fresh bytes against that verified read, including in the parent's second
    checkout. Never rely on status, checkout filters, or file timestamps.
    """
    try:
        root = repo_root.resolve(strict=True)
    except OSError as exc:
        raise _RepoStateError(
            f"detached checkout root cannot be resolved ({exc})") from None
    expected = _committed_blobs(root, head)
    if os.name == "nt":
        _verify_committed_index(root, expected)
    actual = _checkout_leaf_paths(root)
    expected_paths = set(expected)
    if actual != expected_paths:
        missing = sorted(expected_paths - actual)[:5]
        extra = sorted(actual - expected_paths)[:5]
        raise _RepoStateError(
            "detached checkout does not contain exactly the committed paths "
            f"(missing={missing}, extra={extra})")

    if reference is None:
        return head, expected, _verify_initial_blobs(root, head, expected)
    initial_head, entries, fingerprints = reference
    if head != initial_head or expected != entries:
        raise _RepoStateError(f"checkout tree changed since verification of {initial_head}")
    for rel, (mode, _) in expected.items():
        data = _checkout_bytes(root, rel, mode)
        if hashlib.sha256(data).digest() != fingerprints[rel]:
            raise _RepoStateError(
                f"detached checkout path {rel!r} does not match commit {head}")
    return reference


class _ObjectIntegrityError(_RepoStateError):
    """Structural object corruption. Distinct from a scanner finding.

    `fsck` proves structural object integrity -- **not** authorization, not
    safety, not signature validity. The type keeps those claims apart in the
    result labels.
    """


def _fsck_from_sterile_context(repo_root: Path) -> None:
    """Validate the object graph from a context the candidate cannot configure.

    **Why not just run `fsck --strict` in the candidate repository.** Measured
    on git 2.53.0 against a reachable commit written with
    `hash-object -t commit -w --stdin --literally` and no `author` line:

      * default `--strict` refuses it (exit 1) -- correct;
      * repo-local `fsck.missingAuthor=ignore` makes it pass (exit 0);
      * repo-local `fsck.skipList=<file naming the oid>` also makes it pass.

    A command-line pin defeats the first and **not the second**: `fsck.skipList`
    is multi-valued, so `-c fsck.skipList=/dev/null` *accumulates* with the
    candidate's entry rather than replacing it. No enumeration of `fsck.*`
    closes this -- the family grows, and one member is immune to the technique.

    So the graph is checked from a **sterile bare clone**, which inherits the
    objects and none of the candidate's `.git/config`. Measured: the same
    malformed object refuses there with `missingAuthor`, exit 1. The clone is
    `--local`, so objects are hardlinked rather than copied.
    """
    with tempfile.TemporaryDirectory(prefix="cairn-fsck-") as parent:
        sterile = Path(parent) / "sterile.git"
        clone = _git_at(repo_root, "clone", "--bare", "--local", "--quiet",
                        str(repo_root), str(sterile))
        if clone.returncode != 0:
            raise _ObjectIntegrityError(
                f"could not build a sterile context for object validation "
                f"({(clone.stderr or '').strip()})")
        proc = _git_at(sterile, "fsck", "--strict", "--no-dangling")
        if proc.returncode != 0:
            raise _ObjectIntegrityError(
                "git fsck --strict reported object corruption in the "
                "repository being released -- FAIL CLOSED. This is a "
                "structural object-integrity failure, not a scanner finding "
                "and not a signature verdict.\n"
                f"{(proc.stdout or '').strip()}\n{(proc.stderr or '').strip()}")


@contextmanager
def _detached_checkout(head: str, reference: _CheckoutReference, *,
                       parent_repo: Path | None = None) -> Iterator[Path]:
    """Yield an exact-byte detached worktree from the selected repository."""
    if parent_repo is None:
        parent_repo = CAIRN_ROOT
    # Before materialising anything executable from this repository, prove its
    # object graph is structurally sound -- from a context the candidate cannot
    # configure away. Fails closed.
    _fsck_from_sterile_context(parent_repo)
    with tempfile.TemporaryDirectory(prefix="cairn-release-") as parent:
        checkout = Path(parent) / "checkout"
        added = False
        try:
            proc = _git_at(parent_repo, "worktree", "add", "--detach", "--no-checkout",
                           str(checkout), head)
            if proc.returncode != 0:
                raise _RepoStateError(
                    "could not create detached release checkout "
                    f"({(proc.stderr or '').strip() or 'git worktree add failed'})")
            added = True
            _populate_committed_index(checkout, head)
            _materialize_committed_checkout(checkout, head)
            _verify_committed_checkout(checkout, head, reference)
            yield checkout
            _verify_committed_checkout(checkout, head, reference)
        finally:
            if added:
                proc = _git_at(parent_repo, "worktree", "remove", "--force", str(checkout))
                if proc.returncode != 0:
                    raise _RepoStateError(
                        "could not remove detached release checkout "
                        f"({(proc.stderr or '').strip() or 'git worktree remove failed'})")


def scan_targets() -> list[str]:
    """The executable surface to scan, derived from Cairn's source of truth:
    every **verbatim** (byte-for-byte, un-substituted) ``.py`` in the
    published install manifest -- the artifacts an adopter runs as code --
    plus Cairn's own development and release executables and the whole
    scaffold engine package, as explicit files. A newly shipped script is
    covered automatically through the install manifest.

    The registry loop below (``_MODULE_MAPPINGS``) is strictly redundant once
    the manifest union lands -- every verbatim ``.py`` it names is also a
    verbatim ``.py`` in the published manifest, and that subset relation, not
    any count, is what is durable -- and is **retained on purpose**: it is a
    ``set.add`` call into the same accumulator, so "this change cannot shrink
    the scanned surface" is true by inspection rather than by measurement. It
    is defence in depth, not a second guard: what actually catches a shipped
    ``.py`` falling out of this set is the on-disk oracle in
    ``tests/test_security_lint.py``, whose input this function never
    reads.

    Promises:
    - Include every shipped verbatim Python file and Cairn's own release
      and installer executables, including the scaffold engine and local
      quality checker packages.
    """
    targets: set[str] = {"dev/tools/quality_check.py"}
    for specs in _MODULE_MAPPINGS.values():
        for spec in specs:
            if spec.verbatim and spec.src.endswith(".py"):
                targets.add(f"templates/modules/{spec.src}")
    # Cairn's executable sources and the installed copies that used to live
    # under scripts/. Include the latter at either known path during migration.
    for sub in ("install", "dev/release"):
        targets.update(
            p.relative_to(CAIRN_ROOT).as_posix()
            for p in (CAIRN_ROOT / sub).glob("*.py")
        )
    targets.update(p.relative_to(CAIRN_ROOT).as_posix() for p in (CAIRN_ROOT / "tests").glob("*.py")
                   if not p.name.startswith(("test_", "_", "conftest")))
    for _, _, old_dst, _, _, new_dst in LAYOUT_INSTALLS:
        if old_dst.startswith("scripts/") and old_dst.count("/") == 1 and old_dst.endswith(".py"):
            targets.update(path for path in (old_dst, new_dst) if (CAIRN_ROOT / path).is_file())
    # The scaffold engine package (post-split): RECURSE it -- every module
    # under install/_scaffold/ is
    # privileged implementation, equal in authority to the old monolith, so the
    # non-recursive install/*.py glob above would leave the engine's guts
    # unscanned after the split. tests/ (intentional attack fixtures)
    # stays excluded. A no-op until the package exists (Stage 0B), so the Bandit
    # surface is unchanged today.
    for package in ("install/_scaffold", "dev/tools/_quality_check"):
        targets.update(
            p.relative_to(CAIRN_ROOT).as_posix()
            for p in (CAIRN_ROOT / package).rglob("*.py")
        )
    # Every verbatim .py the scaffold ACTUALLY installs, from the published
    # install manifest -- the same enumeration adopters depend on through
    # `scaffold.py --manifest`. Two facts here are load-bearing:
    #   * `modules=None` means the FULL published catalog. A module subset
    #     would silently shrink the scanned surface, and nothing downstream
    #     would say so.
    #   * This is a UNION WITH the registry loop above, never a
    #     replacement for them. That framing is what makes "coverage cannot
    #     shrink" checkable by inspection instead of by measurement.
    # It closes a real, 63-day-old miss: `_SKILLS_MAPPINGS` ships the two
    # session-lifecycle tools unconditionally to every adoption and no loop
    # above reaches them (scan-coverage plan, Chunk B / proposal items 1-2).
    for src, _dst, verbatim in install_manifest(modules=None):
        if verbatim and src.endswith(".py"):
            targets.add(f"templates/{src}")
    return sorted(targets)


def _rel(filename: str) -> str:
    try:
        return Path(filename).resolve().relative_to(CAIRN_ROOT).as_posix()
    except ValueError:
        return filename


def is_blocking(finding: Mapping[str, object]) -> bool:
    """**The** blocking predicate over one Bandit finding.

    Exported and called by every consumer -- the release command's suppression
    filter and its allowlist-liveness set here, and (intended) the dev gate in
    ``tests/test_security_lint.py``, which today re-spells severity
    through its own ``_SEVERITY_RANK`` table. The single-sourcing comment on
    that import has always been true of the *data* (``ALLOWLIST``,
    ``scan_targets``) and silent about the *predicate*: two spellings of "is
    this finding blocking" that agree only by having been copied.
    """
    return finding.get("issue_severity") in _BLOCKING_SEVERITIES


def finding_key(finding: Mapping[str, object]) -> tuple[str, str]:
    """The allowlist key of one finding -- the other half of the rule that was
    spelled twice. Normalization lives here, once."""
    return (_rel(str(finding["filename"])), str(finding["test_id"]))


def validate_report(report: object, returncode: int) -> str | None:
    """Semantic validation of a Bandit report. ``None`` means usable.

    "Successfully parsed" must mean a *validated* report, not merely valid
    JSON. Measured against this module's own bytes at ``745c927``, five
    malformations all produced release evidence: ``{}`` with rc 0,
    ``{"errors": [], "results": []}`` with **rc 1**, and
    ``{"errors": [], "results": {}}`` with rc 0 each printed
    ``Bandit clean over 78 shipped file(s)`` and returned 0; ``[]`` and
    ``null`` raised ``AttributeError`` -- non-zero, but a traceback rather than
    a security message. A scanner failure or an incompatible Bandit could
    therefore become release ``PASS``.

    This is semantic checking of a shape the scanner already produces, not a
    schema dependency: nothing is imported to do it.
    """
    if not isinstance(report, dict):
        return (f"top-level JSON is {type(report).__name__}, not an object")
    for field in ("errors", "results"):
        if field not in report:
            return f"required key {field!r} is absent"
        if not isinstance(report[field], list):
            return (f"{field!r} is {type(report[field]).__name__}, not a list "
                    f"-- a mapping-valued {field!r} reads as 'nothing found'")
    for i, error in enumerate(report["errors"]):
        if not isinstance(error, dict):
            return f"errors[{i}] is {type(error).__name__}, not an object"
        missing = [k for k in _REQUIRED_ERROR_FIELDS if k not in error]
        if missing:
            return f"errors[{i}] is missing required field(s) {missing}"
        for field in _REQUIRED_ERROR_FIELDS:
            if not isinstance(error[field], str):
                return f"errors[{i}].{field} is not a string"
    for i, finding in enumerate(report["results"]):
        if not isinstance(finding, dict):
            return f"results[{i}] is {type(finding).__name__}, not an object"
        missing = [k for k in _REQUIRED_FINDING_FIELDS if k not in finding]
        if missing:
            return f"results[{i}] is missing required field(s) {missing}"
        for field in ("filename", "test_id", "issue_severity", "issue_text"):
            if not isinstance(finding[field], str):
                return f"results[{i}].{field} is not a string"
        if (not isinstance(finding["line_number"], int)
                or isinstance(finding["line_number"], bool)):
            return f"results[{i}].line_number is not an integer"
        severity = finding["issue_severity"]
        if severity not in _KNOWN_SEVERITIES:
            return (f"results[{i}] has issue_severity {severity!r}, outside "
                    f"the known set {sorted(_KNOWN_SEVERITIES)} -- "
                    f"unclassifiable evidence, not a low-severity finding")
    # An exit code that contradicts its own report. Bandit exits 1 when it has
    # findings to report, so 1 with nothing in `results` AND nothing in
    # `errors` means the exit code and the body disagree, and one of them is
    # wrong. Only this direction is refused: the converse (rc 0 with findings
    # present) is legitimate under Bandit's severity-threshold flags, and
    # refusing it would be a false refusal rather than a closed hole.
    if returncode == 1 and not report["results"] and not report["errors"]:
        return ("bandit exited 1 -- which it does when it has findings to "
                "report -- with zero results and zero errors; the exit code "
                "and the report contradict each other")
    return None


def run_bandit() -> int:
    """Promises:
    - Run Bandit on the derived targets. Refuse a pass on an invalid inventory,
      a missing scanner or a scan failure.
    """
    # `install_manifest` REFUSES a malformed mapping (duplicate destinations)
    # by raising ValueError. This wrapper is legibility, not new safety:
    # main() wraps run_bandit() in no handler, so an uncaught ValueError
    # already exits non-zero -- it buys a security message instead of a
    # traceback (scan-coverage plan, Chunk B / proposal item 2).
    try:
        scanned = scan_targets()
    except ValueError as exc:
        print("security_check: cannot enumerate the shipped surface "
              f"({exc}) -- FAIL CLOSED.", file=sys.stderr)
        return 1
    targets = [str(CAIRN_ROOT / t) for t in scanned]
    try:
        proc = _release_reader().__cairn_process__.run_text(
            [sys.executable, "-I", "-B", "-m", "bandit", "-q", "-f", "json", *targets],
            timeout=None, cwd=str(CAIRN_ROOT), encoding=locale.getpreferredencoding(False),
        )
    except (OSError, RuntimeError, UnicodeError) as exc:
        print(f"security_check: cannot run bandit ({exc}) -- FAIL CLOSED.",
              file=sys.stderr)
        return 1
    if (proc.returncode == 127
            or "No module named bandit" in proc.stderr
            or "No module named 'bandit'" in proc.stderr):
        print("security_check: bandit is NOT installed -- FAIL CLOSED. A "
              "release security gate must not be skippable; install bandit "
              "(pip install bandit) and re-run.", file=sys.stderr)
        return 1
    if proc.returncode not in (0, 1):
        print(f"security_check: bandit error (rc={proc.returncode}) -- fail "
              f"closed.\n{proc.stderr[:800]}", file=sys.stderr)
        return 1
    try:
        report = json.loads(proc.stdout)
    except json.JSONDecodeError:
        print("security_check: bandit output was not JSON -- fail closed.",
              file=sys.stderr)
        return 1
    # Validation comes BEFORE the errors check, liveness, and suppression --
    # every rule below reads fields this establishes are present and
    # classifiable. A report the command cannot validate is not a report that
    # came back clean.
    problem = validate_report(report, proc.returncode)
    if problem is not None:
        print(f"security_check: bandit output is not a usable report "
              f"({problem}) -- FAIL CLOSED. A report the command cannot "
              f"validate is not a report that came back clean.",
              file=sys.stderr)
        return 1
    # A file Bandit could not READ is not a file Bandit found clean. Bandit
    # records such a failure (missing file, unparseable source) in the JSON
    # `errors` array, scans the rest, and exits 0 -- so the rc branch above
    # never fires and the run reports clean over a file it never opened.
    # Fail closed here, BEFORE allowlist filtering, matching the scanner-error
    # posture above.
    errors = report.get("errors") or []
    if errors:
        detail = "\n".join(
            f"  {_rel(str(e.get('filename', '?')))}: {e.get('reason', '?')}"
            for e in errors
        )
        print("security_check: bandit could not scan "
              f"{len(errors)} requested file(s) -- fail closed. A file the "
              "scanner never opened is not a file it found clean.\n" + detail,
              file=sys.stderr)
        return 1
    # `results` is a list of field-complete findings with classifiable
    # severities: validate_report() established that above, so `.get(... ) or
    # []` defaulting -- which is what let a mapping-valued `results` read as
    # "nothing found" -- is gone.
    results = report["results"]
    blocking = [
        f"  [{f['test_id']} {f['issue_severity']}] {_rel(f['filename'])}:"
        f"{f['line_number']}  {f['issue_text']}"
        for f in results
        if is_blocking(f) and finding_key(f) not in ALLOWLIST
    ]
    # Allowlist liveness. Derived from the **successfully parsed** report only
    # -- every earlier fail-closed branch has already returned, so a partial or
    # unreadable scan can never retire an entry by making its finding "absent".
    #
    # The predicate and the key rule are the SAME functions suppression uses one
    # line above, not a second spelling of them: a liveness set that could
    # disagree with the filter it is meant to describe is how an entry gets
    # called live while suppressing nothing. Blocking severity only, because
    # that is the sole thing the allowlist filters.
    observed = {finding_key(f) for f in results if is_blocking(f)}
    stale = sorted(key for key in ALLOWLIST if key not in observed)
    rc = 0
    if blocking:
        print("security_check: unallowlisted MEDIUM+ Bandit finding(s):\n"
              + "\n".join(blocking), file=sys.stderr)
        rc = 1
    if stale:
        print("security_check: ALLOWLIST entr(ies) the scan does not report at "
              "MEDIUM+ -- fail closed. A suppression that suppresses nothing is "
              "a standing permission for a future finding, granted by a "
              "rationale written about code that has since changed. Delete "
              "it:\n"
              + "\n".join(f"  {path}  {test_id}" for path, test_id in stale),
              file=sys.stderr)
        rc = 1
    if rc:
        return rc
    print(f"security_check: Bandit clean over {len(targets)} shipped file(s) "
          f"({len(ALLOWLIST)} live allowlist entr(ies)).")
    return 0


_SWEEP_DIR = "dev/tools/_security/sweep/"
_SWEEP_PATHS = tuple(_SWEEP_DIR + name for name in (
    "__init__.py", "policy.py", "workspace.py", "git.py", "results.py", "compatibility.py"))
_SWEEP_RUNNER_PATH = _SWEEP_PATHS[0]
_SECURITY_LAUNCHER_PATH = "dev/tools/security.py"
_STARTUP_PATH = "dev/tools/tool_startup.py"
_GIT_READER_DIR = "dev/tools/_git_read/"
_GIT_READER_PATHS = tuple(_GIT_READER_DIR + name for name in (
    "__init__.py", "state.py", "paths.py", "worker.py", "reads.py", "hook_index.py"))
_SERVICE_PATHS = tuple("dev/tools/_bounded/" + name for name in (
    "inspection.py", "files/__init__.py", "files/checked.py", "files/regular.py", "files/windows.py",
    "process/__init__.py", "process/supervision.py", "process/jobs.py", "process/posix.py", "process/windows.py"))
_RELEASE_SWEEP_POLICY_PATH = "dev/release/portable_security_policy.json"


def _load_portable_sweeps_runner(root: Path, sources: Mapping[str, bytes]):
    """Load the runner and its dependencies from the checked candidate bytes."""
    startup_path = str(root / _STARTUP_PATH)
    startup_source = sources[_STARTUP_PATH]
    # Bootstrap the shared byte loader from a private copy of the captured
    # helper. Resolve project paths from its original, checked location.
    with tempfile.TemporaryDirectory(prefix="cairn-security-startup-") as folder:
        helper = Path(folder) / "tool_startup.py"
        helper.write_bytes(startup_source)
        startup = runpy.run_path(
            str(helper), init_globals={"__cairn_startup_file__": startup_path})
    folder = root / "dev/tools"
    services = startup["captured_services"](folder, {
        rel.removeprefix("dev/tools/"): sources[rel] for rel in _SERVICE_PATHS})
    git_read = startup["load_git_reader"](
        folder, startup_source=startup_source, services=services,
        sources={rel.removeprefix(_GIT_READER_DIR): sources[rel] for rel in _GIT_READER_PATHS})
    return startup["load_source_package"](
        "_cairn_portable_sweeps", root / _SWEEP_DIR,
        {rel.removeprefix(_SWEEP_DIR): sources[rel] for rel in _SWEEP_PATHS},
        startup_source=startup_source,
        attrs={"__cairn_startup_api__": startup, "__cairn_git_read__": git_read,
               "__cairn_sweep_source__": sources[_SWEEP_RUNNER_PATH]})


def _verified_release_sweep_inputs(root: Path, head: str):
    """Load the candidate runner and validate the explicit candidate policy."""
    root = root.resolve(strict=True)
    committed = _committed_blobs(root, head)
    executable_paths = (_SECURITY_LAUNCHER_PATH, *_SWEEP_PATHS, _STARTUP_PATH,
                        *_GIT_READER_PATHS, *_SERVICE_PATHS)
    for rel in (*executable_paths, _RELEASE_SWEEP_POLICY_PATH):
        entry = committed.get(rel)
        path = root / rel
        if (entry is None or entry[0] not in {"100644", "100755"}
                or path.resolve(strict=True) != path
                or not stat.S_ISREG(path.lstat().st_mode)):
            raise ValueError(f"candidate sweep input is not a regular committed file: {rel}")

    sources = _read_committed_payloads(root, {rel: committed[rel] for rel in executable_paths})
    for rel, data in sources.items():
        with (root / rel).open("rb") as stream:
            matches = stream.read(len(data) + 1) == data
        if _blob_oid_at(root, data) != committed[rel][1] or not matches:
            raise ValueError("sweep executable differs from the candidate: " + rel)
    runner = _load_portable_sweeps_runner(root, sources)
    _READER.set(runner._GIT_READ)

    policy_entry = committed[_RELEASE_SWEEP_POLICY_PATH]
    limit = runner._POLICY_MAX_BYTES
    size = _git_bytes_at(root, "cat-file", "-s", policy_entry[1])
    policy_path = root / _RELEASE_SWEEP_POLICY_PATH
    if (size.returncode != 0 or not size.stdout.strip().isdigit()
            or int(size.stdout) > limit or policy_path.stat().st_size > limit):
        raise ValueError("candidate release sweep policy size could not be verified")
    policy_bytes = _read_committed_payloads(
        root, {_RELEASE_SWEEP_POLICY_PATH: policy_entry},
    )[_RELEASE_SWEEP_POLICY_PATH]
    if _blob_oid_at(root, policy_bytes) != policy_entry[1]:
        raise ValueError("release sweep policy differs from the candidate")
    with policy_path.open("rb") as stream:
        if stream.read(limit + 1) != policy_bytes:
            raise ValueError("release sweep policy differs from the candidate")
    try:
        runner.parse_policy(policy_bytes.decode("utf-8", "strict"))
    except ValueError:
        raise ValueError("candidate release sweep policy is invalid") from None
    runner.__cairn_release_policy__ = policy_path, policy_bytes
    return runner, {
        "policy_sha256": hashlib.sha256(policy_bytes).hexdigest(),
        "runner_sha256": hashlib.sha256(sources[_SWEEP_RUNNER_PATH]).hexdigest(),
    }


def _run_cut_sweep(expected_head: str) -> int:
    """Run the ordinary portable sweep in the fresh Mac cut clone."""
    try:
        _require_checkout_root()
        if Path.cwd().resolve() != CAIRN_ROOT.resolve():
            raise ValueError("run from the verified cut clone root")
        head = _head_commit()
        if head != expected_head or _dirty_entries():
            raise ValueError("use a clean cut clone at the full expected candidate commit")
        runner, _ = _verified_release_sweep_inputs(CAIRN_ROOT, head)
        result = runner.main(["--target", ".", "--policy", _RELEASE_SWEEP_POLICY_PATH, "--json"])
    except (_RepoStateError, OSError, RuntimeError, ValueError) as exc:
        print(f"security_check: cut sweep refused ({exc}) -- FAIL CLOSED.", file=sys.stderr)
        return 1
    return result if result else repo_state_postflight(head)


_BANDIT_CHILD = "--_cairn-bound-bandit"


def _run_bound_bandit(expected_head: str) -> int:
    """Run the committed scanner with the exact checkout already established."""
    try:
        if sys.version_info[:2] != (3, 13) or _head_commit() != expected_head:
            raise ValueError("use Python 3.13 at the requested full release commit")
        reference = _verify_committed_checkout(CAIRN_ROOT, expected_head)
        _READER.set(_release_reader())
        result = run_bandit()
        _verify_committed_checkout(CAIRN_ROOT, expected_head, reference)
        return result
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"security_check: bound Bandit refused ({exc}).", file=sys.stderr)
        return 1


def _run_release_bandit(expected_head: str) -> int:
    """Execute only the verified candidate's Bandit route and report its commit."""
    if sys.version_info[:2] != (3, 13):
        print("security_check: release Bandit requires Python 3.13.", file=sys.stderr)
        return 1
    status, head = repo_state_preflight()
    if status:
        return status
    if head != expected_head:
        print("security_check: Bandit requires the requested current commit.", file=sys.stderr)
        return 1
    try:
        reference = _verify_committed_checkout(CAIRN_ROOT, head)
        _READER.set(_release_reader())
        with _detached_checkout(head, reference) as checkout:
            result = _release_reader().__cairn_process__.run(
                [sys.executable, "-I", "-B", str(checkout / "dev/release/security_check.py"),
                 _BANDIT_CHILD, head],
                cwd=checkout, env=_sterile_git_env(), timeout=None, stdout=None, stderr=None)
            if result.state != "completed":
                raise RuntimeError(result.reason)
        if repo_state_postflight(head) != 0:
            return 1
        _verify_committed_checkout(CAIRN_ROOT, head, reference)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"security_check: release Bandit refused ({exc}).", file=sys.stderr)
        return 1
    if result.returncode != 0:
        return 1
    print(f"security_check: release Bandit clean at {head}.")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Dispatch one check for the named full commit ID and restore the previous
      reader on return. Return 2 for invalid arguments.
    """
    args = [] if argv is None else argv
    if len(args) == 2 and _is_full_sha(args[1]):
        option, head = args
        token = _READER.set(None)
        try:
            if option == "--bandit":
                return _run_release_bandit(head)
            if option == _BANDIT_CHILD:
                return _run_bound_bandit(head)
            if option == "--cut-sweep":
                return _run_cut_sweep(head)
        finally:
            _READER.reset(token)
    print("Usage: security_check.py --bandit <full candidate> | "
          "--cut-sweep <full candidate>", file=sys.stderr)
    return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
