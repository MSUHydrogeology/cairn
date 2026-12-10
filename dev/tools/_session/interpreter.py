# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The interpreter binding: which Python the session tool runs sub-tools under.

**This module is a trust root, and that is why it is separate.**
`resolve_interpreter` reads a per-worktree Git-administration binding and the
caller then *executes* the path it returns. It is a strict
shape validator -- absoluteness, schema, symlink-freedom, the executable bit --
and deliberately not an authenticator: it establishes nothing about Python
identity or provenance. Git supplies the binding location through a scrubbed
environment, and linked or reparse-point paths are refused. The named
interpreter is still refused when git tracks it (see `_binding_untrusted`).
Changes to its schema,
validation order, fallback disposition, warning visibility, or subprocess use
take a Security Review.

Moved whole from ``session.py`` with its constants; nothing here changes what a
command does.

Promises:
- Refuse an unreadable interpreter binding with a plain message, never a
  traceback.
- Stop trusting an interpreter inside the project once a checkout replaces
  it, and fall back audibly.
"""

from __future__ import annotations

import json
import os
import stat
import sys
import unicodedata
from pathlib import Path
from typing import Optional, Tuple


_REBIND_REMEDY = (
    "To refresh it, delete local-env.json under this worktree's Git "
    "administration, then re-run the Cairn scaffold install."
)


def _probe_interpreter(interp: Path) -> str:
    """Classify a recorded path: "symlinked" / "absent" / "present".

    Every inspection step lives here so the caller wraps the whole
    classification in one ``except OSError``.  The symlink walk itself raises
    on an unreadable parent, so guarding only the ``stat()`` probe would leave
    that case an uncaught traceback.
    """
    if path_has_link(interp):        # may raise OSError or LifecycleError
        return "symlinked"
    try:
        interp.stat()
    except (FileNotFoundError, NotADirectoryError):
        return "absent"
    return "present"


_INTERPRETER_TRACKED = (
    "the interpreter named by the Git administration binding is inside the project and "
    "tracked by git, so a checkout can replace it.  It was not used: this run uses "
    "the current interpreter.  To fix it: name an interpreter that git does not "
    "track (then re-run the Cairn scaffold install "
    "from the interpreter you want)."
)
_BINDING_UNVERIFIED = (
    "could not verify whether the project tracks the selected interpreter; "
    "refusing to run a sub-tool. Check that git works in this folder."
)

#: How long the question to git may take before it counts as "could not ask".
_BINDING_GIT_TIMEOUT_SECONDS = 30

def _canonical_caseless(text: str) -> str:
    """Fold *text* the way a case- and normalization-insensitive volume does
    (Unicode "canonical caseless matching"): decompose, fold case, decompose,
    fold case, decompose.  ``\u017f`` (long s) becomes ``s`` and a composed letter
    equals its decomposed form -- two spellings git keeps apart and such a volume
    opens as one file.  Compatibility look-alikes (full-width letters) are
    deliberately not folded: no volume treats them as the same name."""
    if text.isascii():
        return text.lower()
    folded = unicodedata.normalize("NFD", text)
    folded = unicodedata.normalize("NFD", folded.casefold())
    return unicodedata.normalize("NFD", folded.casefold())


def _binding_untrusted(root: Path, cfg: Path,
                       interpreter: Optional[Path] = None) -> Optional[str]:
    """Refuse a binding that names an executable tracked in the project."""
    interpreter_target: Optional[str] = None
    if interpreter is not None:
        try:
            root_prefix = _canonical_caseless(root.resolve().as_posix()).rstrip("/") + "/"
        except (OSError, ValueError):
            root_prefix = None
        folded_interpreter = _canonical_caseless(Path(interpreter).as_posix())
        if root_prefix is not None and folded_interpreter.startswith(root_prefix):
            interpreter_target = folded_interpreter[len(root_prefix):]
    try:
        proc = _load_git_read_helper().run_git(
            str(root), ("ls-files", "-z", "--cached", "--stage"),
            timeout=_BINDING_GIT_TIMEOUT_SECONDS, output_limit=64 * 1024 * 1024)
    except LifecycleError:
        return _BINDING_UNVERIFIED
    if proc.state != "completed" or proc.returncode != 0:
        return _BINDING_UNVERIFIED
    interpreter_hit = False
    for record in proc.stdout.split(b"\0"):
        if not record:
            continue
        head, tab, raw_path = record.partition(b"\t")
        if not tab or not head:
            return _BINDING_UNVERIFIED
        entry = raw_path.decode("utf-8", "replace")
        folded = _canonical_caseless(entry)
        gitlink = head.split(b" ", 1)[0] == b"160000"
        if interpreter_target is not None and (
                folded == interpreter_target
                or (gitlink and interpreter_target.startswith(folded + "/"))):
            interpreter_hit = True
    return _INTERPRETER_TRACKED if interpreter_hit else None



def is_tracked_program(root: Path, path: Path) -> bool:
    """Check whether Git tracks a program inside the worktree.

    Promises:
    - Return whether Git tracks the path, and refuse if Git cannot be checked.
    """
    result = _binding_untrusted(root, root, path)
    if result == _BINDING_UNVERIFIED:
        raise LifecycleError(result)
    return result is not None


def _identity(st: os.stat_result) -> Tuple[int, int]:
    """What the disk calls one file: device and inode."""
    return (st.st_dev, st.st_ino)


def _has_identity(path: Path, identity: Tuple[int, int]) -> bool:
    """True if *path* (not followed, if it is a link) is the file *identity*.

    An inode of 0 is no answer (some disks report it for every file), so it never
    matches: the names are then the only test."""
    if identity[1] == 0:
        return False
    try:
        return _identity(os.lstat(path)) == identity
    except (OSError, ValueError):
        return False


_UNTRUSTED_WARNED = False
_MISSING_BINDING_WARNED = False


def _warn_untrusted_once(message: str) -> None:
    """Say once per process that the binding was not used (the resolver is
    reached several times in one run; `_warn_stale_once` does the same)."""
    global _UNTRUSTED_WARNED
    if _UNTRUSTED_WARNED:
        return
    _UNTRUSTED_WARNED = True
    _warn(message)


def _warn_missing_binding_once() -> None:
    """Surface missing worktree bindings once, with the install remedy."""
    global _MISSING_BINDING_WARNED
    if _MISSING_BINDING_WARNED:
        return
    _MISSING_BINDING_WARNED = True
    _warn(
        "no per-worktree Git interpreter binding -- using the current "
        "interpreter; initialize Git at the project root and rerun the "
        "scaffold install to record this environment."
    )


LOCAL_ENV_SECTIONS = frozenset({"interpreters", "compilers", "folders", "settings", "credentials"})


def load_local_env(root: Path):
    """Load the Git-admin record without warnings.

    Promises:
    - Return its path, state (missing, non-regular, or parsed), and parsed value.
    - Refuse linked, unreadable, or malformed records.
    """
    cfg = _git_binding_path(root)
    if cfg is None:
        return None, "missing", None
    if path_has_link(cfg):
        raise LifecycleError("Git interpreter binding path contains a link or reparse point; refusing to run a sub-tool")
    try:
        cfg_stat = os.lstat(cfg)
    except FileNotFoundError:
        return cfg, "missing", None
    except OSError as exc:
        raise LifecycleError(f"Git interpreter binding could not be inspected: {encode_display(str(exc))}") from exc
    if not stat.S_ISREG(cfg_stat.st_mode):
        return cfg, "non-regular", None
    shown_cfg = encode_display_path(cfg)
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LifecycleError(
            f"{shown_cfg} is not readable JSON: {encode_display(str(exc))}.  It must be "
            '{{"interpreter": "/abs/path/to/python"}}.'
        ) from exc
    return cfg, "parsed", data


def validate_local_env_keys(data, shown_cfg: str) -> None:
    """Validate only top-level keys, leaving section contents to their reader.

    Promises:
    - Require the interpreter key and refuse unknown keys with update guidance.
    """
    if not isinstance(data, dict) or "interpreter" not in data:
        raise LifecycleError(f'{shown_cfg} must be a JSON object with an "interpreter" key.')
    if set(data) - LOCAL_ENV_SECTIONS - {"interpreter"}:
        raise LifecycleError(f"{shown_cfg} has an unknown section; update Cairn to read it.")


def resolve_interpreter(root: Path) -> Tuple[str, str]:
    """Resolve the project interpreter the routines invoke sub-tools with.

    Resolve-don't-bake: the interpreter binding lives under this exact
    worktree's Git administration directory, outside checkout content.

    **The trust-root contract, corrected on the record.**
    The per-worktree ``cairn/local-env.json`` is an **operationally trusted
    executable binding**. It is mutable and not authenticated, so it carries no
    provenance or integrity signal. ``resolve_interpreter`` is a strict
    **shape validator, not an authenticator**: it enforces absoluteness, a
    known top-level keys, control-char rejection, no parent-traversal (``..``)
    segment, symlink-freedom, existence, and the executable bit -- but it
    checks **neither Python identity nor binary provenance**.  Any absolute,
    present, non-symlinked, executable regular file is accepted and
    executed.

    Git discovery uses a scrubbed environment and requires the supplied root
    to match the exact worktree root. Links and reparse points in `.git` or the
    binding path refuse. `_binding_untrusted` also refuses an executable inside
    the project if git tracks it. A copied Git administration directory or a
    delivered regular `.git` pointer can supply a binding; those origins remain
    trusted inputs (`bootstrap/SAFETY.md`).

    A structurally-valid-but-absent path **degrades** with a warning
    (``"fallback-stale"``, below).  Every other violation **refuses before
    running anything** (a `LifecycleError`) at every call site **except**
    ``_intent_whoami``'s optional-tool fallback, which surfaces the refusal
    as a warning and continues under the current interpreter (the intent
    tool is optional and repository-controlled).

    Returns ``(interpreter_path, source)`` where source is ``"local-env.json"``
    or ``"fallback"``. When the binding is absent or this is not the exact
    worktree root, the **runtime resolver
    fallback** is the interpreter currently running this CLI -- safe because
    *this* tool is standard-library only, a rationale scoped to this tool's
    own execution and not to whatever sub-tool the resolved interpreter is
    later used to run -- and the caller surfaces install guidance so the
    hidden binding is never silently assumed.

    Promises:
    - Refuses malformed or linked binding inputs before sub-tool execution and
      warns on the documented runtime-fallback paths.
    - Does not claim Python identity or binary provenance.
    """
    cfg, state, data = load_local_env(root)
    if state == "missing":
        _warn_missing_binding_once()
        return sys.executable, "fallback"
    if state == "non-regular":
        raise LifecycleError("Git interpreter binding is not a regular file; refusing to run a sub-tool")
    shown_cfg = encode_display_path(cfg)
    validate_local_env_keys(data, shown_cfg)
    value = data["interpreter"]
    if not isinstance(value, str) or not value.strip():
        raise LifecycleError(f'{shown_cfg}: "interpreter" must be a non-empty string.')
    # Reject NUL / control characters only.  We invoke as an explicit argv list
    # (never a shell), so shell metacharacters in a path are inert, and spaces
    # are legitimate in real filesystem paths (`My Drive`, OneDrive, profile
    # dirs).  An appended-argument string like "/usr/bin/python -c ..." is not
    # a real path (nothing exists there), so under the revised classifier it
    # DEGRADES as an absent path -- it is never executed, only named in a
    # warning -- not "caught" by any fatal check.
    if any(ord(ch) < 0x20 or ch == "\x7f" for ch in value):
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" must not contain control characters.'
        )
    interp = Path(value)
    # `value` is the binding's own text and only C0 controls and DEL were
    # rejected above, so everything printed from it goes through the encoder
    shown_interp = encode_display_path(interp)
    if not interp.is_absolute():
        raise LifecycleError(f'{shown_cfg}: "interpreter" must be an absolute path.')
    if ".." in interp.parts:
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" must not contain a parent-traversal '
            f"(..) segment: {shown_interp}.  {_REBIND_REMEDY}"
        )
    try:
        shape = _probe_interpreter(interp)
    except (OSError, ValueError, LifecycleError) as exc:       # EACCES / ELOOP / ENAMETOOLONG / a
        # string that cannot be a path (a lone surrogate)
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" could not be inspected '
            f'({encode_display(str(exc))}): {shown_interp}.  '
            f"Refusing rather than guessing.  {_REBIND_REMEDY}"
        ) from exc
    if shape == "symlinked":
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" must not be reached through a symlink '
            f"(leaf or parent).  {_REBIND_REMEDY}"
        )
    if shape == "absent":
        _warn_stale_once(
            f'{shown_cfg}: recorded interpreter "{shown_interp}" no longer exists -- your '
            f"environment was likely rebuilt.  Using the current interpreter "
            f"({encode_display_path(sys.executable)}) for this run.  {_REBIND_REMEDY}"
        )
        return sys.executable, "fallback-stale"
    if not interp.is_file() or not os.access(interp, os.X_OK):
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" is not an executable file: {shown_interp}.  '
            f"{_REBIND_REMEDY}"
        )
    untrusted = _binding_untrusted(root, cfg, interp)
    if untrusted == _BINDING_UNVERIFIED:
        raise LifecycleError(untrusted)
    if untrusted is not None:
        _warn_untrusted_once(untrusted)
        return sys.executable, "fallback-untrusted"
    return str(interp), "local-env.json"


def _git_binding_path(root: Path) -> Optional[Path]:
    """Return this exact worktree's Git-admin binding, or None outside its root."""
    root = root.resolve()
    dotgit = root / ".git"
    pointer_admin: Optional[Path] = None
    if dotgit.exists() or dotgit.is_symlink():
        if dotgit.is_symlink() or (getattr(os.path, "isjunction", None)
                                   and os.path.isjunction(dotgit)):
            raise LifecycleError(".git is a link or reparse point; refusing interpreter discovery")
        try:
            mode = os.lstat(dotgit).st_mode
        except OSError as exc:
            raise LifecycleError(".git could not be inspected") from exc
        if stat.S_ISREG(mode):
            pointer_admin = _read_git_pointer(root, dotgit)
        elif not stat.S_ISDIR(mode):
            raise LifecycleError(".git is not a directory or regular Git pointer file")
    git_read = _load_git_read_helper()
    version = git_read.read_version(str(root))
    if version.state != "completed" or version.returncode != 0:
        raise LifecycleError("git interpreter discovery failed")
    top = git_read.run_git(str(root), ("rev-parse", "--show-toplevel"),
                           timeout=_BINDING_GIT_TIMEOUT_SECONDS)
    if top.state != "completed" or top.returncode != 0:
        if not git_read.worktree_exclusions(str(root)) \
                and not (dotgit.exists() or dotgit.is_symlink()):
            return None
        raise LifecycleError("git could not resolve the worktree root")
    gitdir = git_read.run_git(str(root), ("rev-parse", "--absolute-git-dir"),
                              timeout=_BINDING_GIT_TIMEOUT_SECONDS)
    if gitdir.state != "completed" or gitdir.returncode != 0:
        raise LifecycleError("git could not resolve the Git administration path")
    try:
        top_path = Path(top.stdout.decode("utf-8", "strict").strip()).resolve()
        admin = Path(gitdir.stdout.decode("utf-8", "strict").strip())
    except (UnicodeError, OSError, ValueError) as exc:
        raise LifecycleError("git returned an unreadable interpreter location") from exc
    if top_path != root:
        return None
    if pointer_admin is not None:
        try:
            if pointer_admin.resolve(strict=True) != admin.resolve(strict=True):
                raise LifecycleError(".git pointer and Git administration path disagree")
        except OSError as exc:
            raise LifecycleError(".git pointer target could not be verified") from exc
    return admin / "cairn" / "local-env.json"


def _read_git_pointer(root: Path, dotgit: Path) -> Path:
    """Read a regular `.git` pointer and reject linked/reparse target components."""
    try:
        lines = dotgit.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise LifecycleError(".git pointer could not be read") from exc
    if len(lines) != 1 or not lines[0].startswith("gitdir: "):
        raise LifecycleError(".git is not a valid regular Git pointer file")
    value = lines[0][len("gitdir: "):]
    if not value:
        raise LifecycleError(".git pointer has no administration path")
    pointer = Path(value)
    if not pointer.is_absolute():
        pointer = dotgit.parent / pointer
    pointer = Path(os.path.abspath(pointer))
    if path_has_link(pointer):
        raise LifecycleError(".git pointer target contains a link or reparse point")
    try:
        if not stat.S_ISDIR(os.stat(pointer).st_mode):
            raise LifecycleError(".git pointer target is not a directory")
    except OSError as exc:
        raise LifecycleError(".git pointer target could not be inspected") from exc
    return pointer


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .contained import path_has_link  # noqa: E402
from .encoder import encode_display, encode_display_path  # noqa: E402
from .shared import (  # noqa: E402
    LifecycleError,
    _load_git_read_helper,
    _warn,
    _warn_stale_once,
)
