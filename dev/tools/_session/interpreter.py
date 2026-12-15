# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The interpreter binding: which Python the session tool runs sub-tools under.

**This module is a trust root, and that is why it is separate.**
`resolve_interpreter` reads a per-worktree Git-administration binding and the
caller then *executes* the path it returns. It is a strict
shape validator for the record and executable path. It establishes nothing
about Python identity or provenance. Git supplies the binding location through
a scrubbed environment. Links or reparse points on the record path are refused.
The interpreter path may follow links, subject to the tracked-program check.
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

from collections import deque
import json
import os
import stat
import sys
import unicodedata
from pathlib import Path
from typing import Optional, Tuple


_REBIND_REMEDY = "Run python dev/tools/session.py environment init --replace to preview a new binding."


_INTERPRETER_TRACKED = (
    "Git tracks the interpreter, a path it uses, or a file in its environment, "
    "so a checkout can change what runs. This run uses the current interpreter. "
    + _REBIND_REMEDY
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


def _program_locations(path: Path):
    """Yield the locations traversed and the parent of each link or final file."""
    current = Path(path.anchor)
    pending = deque(path.parts[1:])
    links = 0
    while pending:
        part = pending.popleft()
        if part == "..":
            current = current.parent
            continue
        location = current / part
        try:
            info = os.lstat(location)
        except (FileNotFoundError, NotADirectoryError):
            info = None
        if info is None or not linked(info):
            # Windows can spell an existing component with a short (8.3) name.
            current = location.resolve(strict=True) if os.name == "nt" and info else location
            yield current, not pending
            continue
        yield location, True
        links += 1
        if links > 40:
            raise OSError("too many interpreter links")
        target = os.readlink(location)
        if os.name == "nt" and target.startswith("\\\\?\\"):
            target = "\\\\" + target[8:] if target.startswith("\\\\?\\UNC\\") else target[4:]
        target = Path(target)
        if target.anchor:
            anchored = current / target
            if not anchored.is_absolute():
                raise ValueError("relative Windows drive in interpreter link")
            current = Path(anchored.anchor)
            target = anchored.relative_to(current)
        pending.extendleft(reversed(target.parts))


def _program_environment(folder: Path) -> Optional[Path]:
    """Find the nearest Python or Conda environment above this location."""
    for candidate in (folder, *folder.parents):
        for marker in ("pyvenv.cfg", "conda-meta"):
            try:
                os.lstat(candidate / marker)
            except (FileNotFoundError, NotADirectoryError):
                continue
            return candidate
    return None


def _binding_git_path(git, root: Path, args: tuple[str, ...]) -> Path:
    result = git.run_git(str(root), args, timeout=_BINDING_GIT_TIMEOUT_SECONDS)
    if not result.ok:
        raise ValueError("Git could not verify the worktree location")
    lines = result.stdout.decode("utf-8").splitlines()
    if len(lines) != 1 or not Path(lines[0]).is_absolute():
        raise ValueError("Git returned an invalid worktree location")
    return Path(lines[0])


def _binding_worktrees(git, root: Path, locations):
    """Find worktrees of this repository along the walked program path."""
    folders = {location.parent for location, _check_environment in locations}
    enclosing = {parent for folder in folders for parent in folder.parents}
    candidates = set()
    for folder in folders - enclosing:
        # A recorded program can be stale. Ask about its nearest extant folder.
        for parent in (folder, *folder.parents):
            try:
                directory = stat.S_ISDIR(parent.stat().st_mode)
            except (FileNotFoundError, NotADirectoryError):
                continue
            if directory:
                candidates.update(Path(path) for path in git.worktree_exclusions(parent))
                break

    common_args = ("rev-parse", "--path-format=absolute", "--git-common-dir")
    common = None
    for candidate in sorted(candidates):
        if root.samefile(candidate):
            continue
        try:
            (candidate / ".git").lstat()
        except FileNotFoundError:
            continue  # worktree_exclusions also identifies bare repositories
        if common is None:
            common = _binding_git_path(git, root, common_args)
        if not common.samefile(_binding_git_path(git, candidate, common_args)):
            continue
        top = _binding_git_path(git, candidate, ("rev-parse", "--show-toplevel"))
        if not top.samefile(candidate):
            raise ValueError("Git reported a different worktree root")
        yield candidate


def _binding_index_hit(git, root: Path, locations, program_folders) -> bool:
    paths = set()
    environments = set()
    root_name = _canonical_caseless(root.resolve().as_posix()).rstrip("/")
    root_prefix = root_name + "/"
    for location, _check_environment in locations:
        name = _canonical_caseless(location.as_posix())
        if name.startswith(root_prefix):
            paths.add(name[len(root_prefix):])
    for folder in program_folders:
        env_name = _canonical_caseless(folder.as_posix()).rstrip("/")
        if env_name == root_name or root_name.startswith(env_name + "/"):
            environments.add("")
        elif env_name.startswith(root_prefix):
            environments.add(env_name[len(root_prefix):] + "/")

    proc = git.run_git(str(root), ("ls-files", "-z", "--cached", "--stage"),
                       timeout=_BINDING_GIT_TIMEOUT_SECONDS, output_limit=64 * 1024 * 1024)
    if proc.state != "completed" or proc.returncode != 0:
        raise ValueError("Git could not read the worktree index")
    interpreter_hit = False
    for record in proc.stdout.split(b"\0"):
        if not record:
            continue
        head, tab, raw_path = record.partition(b"\t")
        if not tab or not head:
            raise ValueError("Git returned an invalid index entry")
        entry = raw_path.decode("utf-8", "replace")
        folded = _canonical_caseless(entry)
        if folded in paths or any(folded.startswith(prefix) for prefix in environments):
            interpreter_hit = True
    return interpreter_hit


def _binding_untrusted(root: Path, cfg: Path,
                       interpreter: Optional[Path] = None) -> Optional[str]:
    """Refuse a binding that depends on a path Git tracks in the project."""
    try:
        git = load_git_read_helper()
        locations = tuple(_program_locations(Path(interpreter).absolute())) if interpreter is not None else ()
        program_folders = {
            folder for location, check_environment in locations
            if check_environment and (folder := _program_environment(location.parent)) is not None
        }
        interpreter_hit = _binding_index_hit(git, root, locations, program_folders)
        for owner in _binding_worktrees(git, root, locations):
            if _binding_index_hit(git, owner, locations, program_folders):
                interpreter_hit = True
    except (OSError, RuntimeError, ValueError):
        return _BINDING_UNVERIFIED
    return _INTERPRETER_TRACKED if interpreter_hit else None



def is_tracked_program(root: Path, path: Path) -> bool:
    """Check whether a checkout can change a program or its environment.

    Promises:
    - Check the program, every link traversed, and the nearest Python or Conda
      environment against the caller's index and the indexes of enclosing
      worktrees of the same repository.
    - Refuse if the path or index cannot be checked.
    """
    result = _binding_untrusted(root, root, path)
    if result == _BINDING_UNVERIFIED:
        raise LifecycleError(result)
    return result is not None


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
    """Surface missing worktree bindings once, with the preview command."""
    global _MISSING_BINDING_WARNED
    if _MISSING_BINDING_WARNED:
        return
    _MISSING_BINDING_WARNED = True
    _warn(
        "no per-worktree Git interpreter binding -- using the current "
        "interpreter. At the Git worktree root, run python dev/tools/session.py "
        "environment init to preview the binding."
    )


LOCAL_ENV_SECTIONS = frozenset({"interpreters", "compilers", "folders", "settings", "declarations", "credentials"})


class _OutsideWorktree(Exception):
    def __init__(self, status: str, *, git_missing: bool = False):
        super().__init__(status)
        self.git_missing = git_missing


def environment_pairs(pairs):
    """Build a JSON object for an environment record or command value.

    Promises:
    - Refuse duplicate keys without displaying the key or its contents.
    """
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError('a name appears twice')
        seen[key] = value
    return seen


def load_local_env(root: Path, *, inspect_only: bool = False):
    """Load the Git-admin record without warnings.

    Promises:
    - Return its path, state (missing, non-regular, or parsed), and parsed value.
    - Refuse linked, changing, unreadable, or malformed records, including repeated keys.
    - With inspect_only, check the path without parsing, report a regular file
      as present, and distinguish a worktree subfolder from no worktree.
    """
    try:
        cfg = _git_binding_path(root)
    except _OutsideWorktree as exc:
        if inspect_only:
            return root / ".git" / "cairn" / "local-env.json", str(exc), None
        if exc.git_missing:
            raise LifecycleError("git interpreter discovery failed") from exc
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
    if inspect_only:
        return cfg, "present", None
    shown_cfg = encode_display_path(cfg)
    try:
        raw = read_regular_bytes(cfg)
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=environment_pairs)
    except (OSError, ValueError, RecursionError) as exc:
        raise LifecycleError(
            f"{shown_cfg} is not readable JSON: {encode_display(str(exc))}.  It must be "
            '{"interpreter": "/abs/path/to/python"}. To start a new record, delete '
            f'{shown_cfg}, then run python dev/tools/session.py environment init.'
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


def check_interpreter_path(value, shown_cfg: str) -> str:
    """Check the shape and availability of the named interpreter path.

    Promises:
    - Follow links and return present for an executable regular file or absent
      for a missing target. Refuse malformed or uninspectable paths.
    """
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
        mode = interp.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return "absent"
    except (OSError, ValueError) as exc:
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" could not be inspected '
            f'({encode_display(str(exc))}): {shown_interp}.  '
            f"Refusing rather than guessing.  {_REBIND_REMEDY}"
        ) from exc
    if not stat.S_ISREG(mode) or not os.access(interp, os.X_OK):
        raise LifecycleError(
            f'{shown_cfg}: "interpreter" is not an executable file: {shown_interp}.  '
            f"{_REBIND_REMEDY}"
        )
    return "present"


def resolve_interpreter(root: Path) -> Tuple[str, str]:
    """Resolve the project interpreter the routines invoke sub-tools with.

    This worktree's Git administration contains the executable binding in
    ``cairn/local-env.json``. The binding is mutable and unauthenticated. A
    copied Git administration directory or a delivered regular ``.git`` pointer
    can supply a binding (`bootstrap/SAFETY.md`). Git discovery uses a scrubbed
    environment, and links or reparse points on the record path are refused.

    Promises:
    - Refuse malformed bindings and bindings that cannot be verified before
      sub-tool execution. Warn and return the current interpreter when a binding
      is missing, its target is stale, or a checkout can replace its program.
    - Return an accepted interpreter by its recorded path so its environment
      remains active. Establish only path shape and checkout tracking, without
      authenticating the binding or checking Python identity or provenance.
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
    if check_interpreter_path(value, shown_cfg) == "absent":
        _warn_stale_once(
            f'{shown_cfg}: recorded interpreter "{encode_display_path(value)}" no longer exists -- your '
            f"environment was likely rebuilt.  Using the current interpreter "
            f"({encode_display_path(sys.executable)}) for this run.  {_REBIND_REMEDY}"
        )
        return sys.executable, "fallback-stale"
    if is_tracked_program(root, Path(value)):
        _warn_untrusted_once(_INTERPRETER_TRACKED)
        return sys.executable, "fallback-untrusted"
    return value, "local-env.json"


def _git_binding_path(root: Path) -> Path:
    """Return this worktree's Git-admin binding, with a separate outside status."""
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
    git_read = load_git_read_helper()
    version = git_read.read_version(str(root))
    if version.state == "absent" and not (dotgit.exists() or dotgit.is_symlink()) \
            and not git_read.worktree_exclusions(str(root)):
        raise _OutsideWorktree("skipped-no-worktree", git_missing=True)
    if version.state != "completed" or version.returncode != 0:
        raise LifecycleError("git interpreter discovery failed")
    top = git_read.run_git(str(root), ("rev-parse", "--show-toplevel"),
                           timeout=_BINDING_GIT_TIMEOUT_SECONDS)
    if top.state != "completed" or top.returncode != 0:
        if top.state == "completed" and not git_read.worktree_exclusions(str(root)) \
                and not (dotgit.exists() or dotgit.is_symlink()):
            raise _OutsideWorktree("skipped-no-worktree")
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
        raise _OutsideWorktree("skipped-not-root")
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
from .contained import linked, path_has_link, read_regular_bytes  # noqa: E402
from .encoder import encode_display, encode_display_path  # noqa: E402
from .shared import (  # noqa: E402
    LifecycleError,
    load_git_read_helper,
    _warn,
    _warn_stale_once,
)
