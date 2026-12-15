# SPDX-License-Identifier: MIT
"""Select and revalidate Git outside the repositories it will inspect."""
from __future__ import annotations

import os
import stat

from . import EXECUTABLE_MAX_BYTES, GitReadError, Snapshot, files


def _path_identity(path: str) -> tuple[str, str]:
    lexical = files.absolute(path)
    try:
        resolved = os.path.realpath(lexical, strict=True)
        info = os.stat(resolved, follow_symlinks=False)
    except (OSError, TypeError):
        raise GitReadError("executable-unavailable") from None
    if not stat.S_ISREG(info.st_mode) or files.is_reparse(info):
        raise GitReadError("executable-not-regular")
    if os.name != "nt" and not (info.st_mode & 0o111):
        raise GitReadError("executable-not-executable")
    return lexical, os.path.normpath(resolved)


def _under(path: str, root: str) -> bool:
    path = os.path.normcase(os.path.normpath(path))
    root = os.path.normcase(os.path.normpath(root))
    try:
        return os.path.commonpath((path, root)) == root
    except ValueError:
        return False


def worktree_exclusions(target: str | os.PathLike[str]) -> tuple[str, ...]:
    """Promises:
    - Return enclosing worktree and bare repository roots for both spellings
      of the target. Refuse unavailable targets and unreadable markers.
    """
    lexical_target = files.absolute(target)
    try:
        resolved_target = os.path.realpath(lexical_target, strict=True)
        os.stat(resolved_target)
    except OSError:
        raise GitReadError("target-path-unavailable") from None
    roots: set[str] = set()
    paths = tuple(dict.fromkeys((lexical_target, resolved_target)))
    for value in paths:
        try:
            info = os.stat(value)
            start = value if stat.S_ISDIR(info.st_mode) else os.path.dirname(value)
        except OSError:
            raise GitReadError("target-path-unavailable") from None
        chain = files.component_chain(start)
        for directory in reversed(chain):
            try:
                marker = os.path.join(directory, ".git")
                try:
                    os.lstat(marker)
                    roots.add(os.path.normcase(os.path.abspath(directory)))
                    roots.add(os.path.normcase(os.path.realpath(directory)))
                except FileNotFoundError:
                    pass
                except OSError:
                    raise GitReadError("repository-marker-unreadable") from None
                present = []
                for name in ("HEAD", "config", "objects", "refs"):
                    try:
                        os.lstat(os.path.join(directory, name))
                        present.append(name)
                    except FileNotFoundError:
                        pass
                    except OSError:
                        raise GitReadError("repository-marker-unreadable") from None
                if len(present) == 4:
                    roots.add(os.path.normcase(os.path.abspath(directory)))
                    roots.add(os.path.normcase(os.path.realpath(directory)))
            except GitReadError:
                raise
    return tuple(sorted(roots))


def merged_worktree_exclusions(target: str | os.PathLike[str],
                                additional_roots: tuple[str | os.PathLike[str], ...] = ()) -> tuple[str, ...]:
    """Promises:
    - Return worktree exclusions for the target and additional roots.
    """
    roots: set[str] = set()
    for path in (target, *additional_roots):
        roots.update(worktree_exclusions(path))
    return tuple(sorted(roots))


def assert_off_target(lexical: str, resolved: str, exclusions: tuple[str, ...]) -> None:
    """Promises:
    - Raise ``GitReadError`` when either spelling of a path lies under any of
      *exclusions*; return None otherwise.
    """
    for candidate in (lexical, resolved):
        for root in exclusions:
            if _under(candidate, root):
                raise GitReadError("git-inside-inspected-repository")


def snapshot_executable(path: str) -> Snapshot:
    """Promises:
    - Return the identity, metadata and SHA-256 of the regular executable at
      *path* and its resolved target.
    - Raise ``GitReadError`` when the path, its components or the target
      change while it is read, or the target is over the size limit.
    """
    lexical, resolved = _path_identity(path)
    before_chain = files.lstat_chain(lexical, leaf_regular=True, allow_path_links=True)
    # The resolved target is opened directly: symlinked PATH entries are
    # allowed only when both spellings remain stable and outside the target.
    identity_key, digest = files.checked_digest(resolved, EXECUTABLE_MAX_BYTES)
    current_resolved = os.path.realpath(lexical, strict=True)
    current_chain = files.lstat_chain(lexical, leaf_regular=True, allow_path_links=True)
    if (os.path.normcase(current_resolved) != os.path.normcase(resolved)
            or tuple(files.executable_component_key(row) for row in current_chain)
            != tuple(files.executable_component_key(row) for row in before_chain)):
        raise GitReadError("executable-path-changed")
    info = os.stat(resolved, follow_symlinks=False)
    if (int(info.st_dev), int(info.st_ino)) != (identity_key[0], identity_key[1]):
        raise GitReadError("executable-identity-changed")
    return Snapshot(lexical, resolved, (identity_key[0], identity_key[1]),
                     identity_key[3], identity_key[4], identity_key[5], identity_key[2],
                     digest)


def select_git_with_exclusions(target: str | os.PathLike[str], path_value: str | None,
                                exclusions: tuple[str, ...]) -> Snapshot | None:
    """Promises:
    - Select Git from an absolute search path or refuse a candidate under an excluded root.
    """
    if path_value is None:
        path_value = os.environ.get("PATH", "")
    if not isinstance(path_value, str) or "\x00" in path_value:
        raise GitReadError("invalid-path-environment")
    leaf = "git.exe" if os.name == "nt" else "git"
    for entry in path_value.split(os.pathsep):
        if not entry or not os.path.isabs(entry):
            continue
        candidate = os.path.join(entry, leaf)
        if not os.path.lexists(candidate):
            continue
        lexical, resolved = _path_identity(candidate)
        assert_off_target(lexical, resolved, exclusions)
        return snapshot_executable(lexical)
    return None


def select_git(target: str | os.PathLike[str], path_value: str | None = None) -> Snapshot | None:
    """Promises:
    - Return the first Git snapshot found on an absolute PATH entry or None
      if absent. Refuse a candidate inside an inspected repository.
    """
    return select_git_with_exclusions(target, path_value, worktree_exclusions(target))


def snapshot_still_matches(snapshot: Snapshot) -> bool:
    """Promises:
    - Return true only when a fresh ``snapshot_executable`` of the same path
      equals *snapshot*; raise ``GitReadError`` when it cannot be taken.
    """
    current = snapshot_executable(snapshot.lexical)
    return current == snapshot
