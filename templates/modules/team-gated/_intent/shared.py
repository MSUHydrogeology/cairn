#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — shared-core leaf.

Repo-root anchoring plus the path helpers used across the record-I/O,
identity, conflict-check, CLI, and git-hook-install subsystems. This is the
leaf of the ``_intent/`` dependency DAG: stdlib-only, no intra-package imports.

Promises:
- Resolve repository and Git administration paths for the work-intent operations.
- Reject unsafe relative paths and unusable repository targets before callers use them.
- Load the session kernel (``_session/``) lazily, once, through ``repo_root.load_package``;
  a missing or linked folder refuses with ``RuntimeError`` and runs no code from it.
"""
from __future__ import annotations

import hashlib
import os
import runpy
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import List, Optional

#: The engine sits in a package folder beside its launcher and tool_startup.py.
#: A team-gated source copy has no tool_startup.py there and uses the shared one.
_ENGINE_DIR = Path(__file__).resolve().parent
_TOOL_DIR = _ENGINE_DIR.parent
_ROOT_HELPER = _TOOL_DIR / "tool_startup.py"
if not _ROOT_HELPER.is_file():
    _ROOT_HELPER = next(p for p in _ENGINE_DIR.parents if p.name == "templates") / "skills" / "_lib" / "tool_startup.py"
_REPO_ROOT = Path(runpy.run_path(str(_ROOT_HELPER))["repo_root"]())
# The trusted caller supplies its raw filename before package execution. It is
# validation data only: it cannot choose the code anchor or a different log root.
_CLAIMS_ORIGIN = getattr(
    sys.modules.get(__package__), "__cairn_claims_origin__", Path(__file__).absolute(),
)


_KERNEL = None


def _kernel():
    """The session kernel (``_session/``), loaded on first use through ``repo_root.load_package``.

    It sits in the tool folder; a team-gated source copy has none there and uses the shared one beside
    ``tool_startup.py`` in ``templates/skills/_lib``. A missing or linked folder raises ``RuntimeError``.
    """
    global _KERNEL
    if _KERNEL is None:
        folder = _TOOL_DIR if (_TOOL_DIR / "_session").exists() else _ROOT_HELPER.parent
        name = "_cairn_intent_session_" + hashlib.sha256(
            str(folder).encode("utf-8", "surrogateescape")).hexdigest()[:12]
        _KERNEL = runpy.run_path(str(_ROOT_HELPER))["load_package"](folder, "_session", name)
    return _KERNEL


def _absolute_pointer(value: str, base: Path) -> Path:
    if os.name == "nt":
        normalized = value.replace("/", "\\")
        if normalized.startswith("\\\\") or normalized.startswith("\\??\\"):
            raise ValueError("network or device Git pointer")
    path = Path(value)
    if not path.is_absolute():
        path = base / path
    return path


def _path_key(path: Path) -> str:
    return os.path.normcase(os.path.normpath(str(Path(os.path.abspath(path)))))


def shared_intents_path() -> tuple[Path, Optional[str]]:
    """Use the main checkout log only for a fully cross-checked worktree.

    Promises:
    - Return the main checkout's ``dev/intents.jsonl`` and None only for a
      worktree whose whole ``.git`` pointer chain is verified and link-free.
    - Otherwise return this checkout's own log and a reason, and never follow a
      link or an unverified pointer to another folder. On Windows, refuse
      network and device pointer targets before inspecting them.
    """
    root = _REPO_ROOT
    local = root / "dev" / "intents.jsonl"
    dotgit = root / ".git"
    try:
        linked = _kernel().path_has_link
    except RuntimeError:
        return local, "session kernel missing or linked"
    try:
        if (linked(_CLAIMS_ORIGIN)
                or linked(root) or dotgit.is_symlink()
                or (dotgit.exists() and linked(dotgit))):
            return local, "checkout or .git path contains a link or reparse point"
        mode = os.lstat(dotgit).st_mode
        if stat.S_ISDIR(mode):
            return local, None
        if not stat.S_ISREG(mode):
            return local, ".git is not a directory or regular pointer file"
        lines = dotgit.read_text(encoding="utf-8").splitlines()
        if len(lines) != 1 or not lines[0].startswith("gitdir: "):
            return local, ".git pointer is malformed"
        admin = _absolute_pointer(lines[0][len("gitdir: "):], root)
        if linked(admin) or not admin.is_dir():
            return local, "worktree administration path is missing or linked"
        admin = Path(os.path.abspath(admin))
        commondir_file = admin / "commondir"
        if linked(commondir_file) or not commondir_file.is_file():
            return local, "worktree commondir is missing or linked"
        common_text = commondir_file.read_text(encoding="utf-8").strip()
        common = _absolute_pointer(common_text, admin)
        if linked(common) or not common.is_dir():
            return local, "common Git directory is missing or linked"
        common = Path(os.path.abspath(common))
        expected_parent = common / "worktrees"
        if _path_key(admin.parent) != _path_key(expected_parent) or not admin.name:
            return local, "administration path is not <common>/worktrees/<name>"
        backpointer = admin / "gitdir"
        if linked(backpointer) or not backpointer.is_file():
            return local, "worktree back-pointer is missing or linked"
        back = _absolute_pointer(backpointer.read_text(encoding="utf-8").strip(), admin)
        if linked(back):
            return local, "worktree back-pointer target is missing or linked"
        if _path_key(back) != _path_key(dotgit):
            return local, "worktree back-pointer does not name this .git file"
        main = common.parent
        if common.name != ".git" or _path_key(main / ".git") != _path_key(common):
            return local, "common directory is not the main checkout's .git"
        dev = main / "dev"
        if linked(main) or linked(dev) or not dev.is_dir():
            return local, "main checkout is missing or its dev directory is absent/linked"
        return main / "dev" / "intents.jsonl", None
    except (OSError, UnicodeError, ValueError, RuntimeError):  # RuntimeError: the kernel could not check a path
        return local, "Git pointer chain could not be verified"

#: Default location of the active intent log (gitignored).
INTENTS_LOG_PATH, _INTENTS_LOG_FALLBACK = shared_intents_path()
_SHARED_INTENTS_LOG_PATH = (
    INTENTS_LOG_PATH
    if INTENTS_LOG_PATH != _REPO_ROOT / "dev" / "intents.jsonl" else None
)
if _INTENTS_LOG_FALLBACK:
    sys.stderr.write(f"intent: using checkout-local claims log: {_INTENTS_LOG_FALLBACK}\n")


def normalize_path(path: str, *, repo_root: Optional[Path] = None) -> str:
    """Normalize ``path`` to repo-root-relative, forward-slash, no
    leading ``./`` or trailing slashes.

    Absolute paths inside the repo are rewritten repo-root-relative;
    paths outside are preserved as absolute (POSIX-style).  Forward
    slashes on every platform; leading ``./`` and trailing ``/``
    stripped; backslashes converted.
    """
    if not path:
        return ""
    root = repo_root if repo_root is not None else _REPO_ROOT
    cleaned = path.replace("\\", "/").strip()
    while cleaned.startswith("./"):
        cleaned = cleaned[2:]
    cleaned = cleaned.rstrip("/")
    if not cleaned:
        return ""
    abs_candidate = Path(cleaned)
    if abs_candidate.is_absolute():
        try:
            rel = abs_candidate.resolve().relative_to(root.resolve())
        except ValueError:
            return PurePosixPath(abs_candidate).as_posix()
        return PurePosixPath(rel).as_posix()
    return PurePosixPath(cleaned).as_posix()


def claim_covers(entry: str, path: str) -> bool:
    """True when a stored claim entry covers ``path``: the same name, or a
    folder entry (one ending in ``/``) that ``path`` sits under.  Does not
    normalize; callers normalize the query side only."""
    if entry == path:
        return True
    return entry.endswith("/") and path.startswith(entry)


def _names_folder(name: str, root: Path) -> bool:
    full = root / name
    return not full.is_symlink() and full.is_dir()


def claim_name(path: str, *, repo_root: Optional[Path] = None) -> str:
    """The name a query compares with stored claim entries.  An existing
    folder in the repository (not a link), or any input written with a
    trailing ``/``, keeps that ``/``.  ``normalize_path`` is unchanged."""
    name = normalize_path(path, repo_root=repo_root)
    if not name or name in (".", "..") or name.startswith("../"):
        return name
    if PurePosixPath(name).is_absolute():
        return name
    root = repo_root if repo_root is not None else _REPO_ROOT
    raw = path.replace("\\", "/").strip()
    if raw.endswith("/") or _names_folder(name, Path(root)):
        return name + "/"
    return name


def claim_entry(path: str, *, repo_root: Optional[Path] = None) -> str:
    """The entry a claim stores for ``path``.  Refuses the repository root,
    a folder above it, a path outside it, a link, and an input ending in
    ``/`` whose folder does not exist.  A name that is not yet a file
    stays an exact-file entry."""
    name = normalize_path(path, repo_root=repo_root)
    root = Path(repo_root if repo_root is not None else _REPO_ROOT)
    if (not name or name in (".", "..") or name.startswith("../")
            or ".." in name.split("/")
            or PurePosixPath(name).is_absolute()):
        raise ValueError(
            f"refusing claim on {path!r}: it names the repository root, a "
            f"folder above it, a '..' segment, or a path outside the repository")
    if (root / name).is_symlink():
        raise ValueError(f"refusing claim on {path!r}: it is a link")
    raw = path.replace("\\", "/").strip()
    if raw.endswith("/") and not _names_folder(name, root):
        raise ValueError(f"refusing claim on {path!r}: no such folder")
    return claim_name(path, repo_root=repo_root)


def _read_nul_delimited_paths(path: str) -> List[str]:
    """Read a NUL-delimited path file (``git diff-tree ... -z`` output)."""
    p = Path(path)
    if not p.exists():
        return []
    raw = p.read_bytes()
    if not raw:
        return []
    parts = raw.split(b"\x00")
    if parts and parts[-1] == b"":
        parts = parts[:-1]
    return [b.decode("utf-8", errors="replace") for b in parts]
