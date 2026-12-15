# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Helpers every session step uses: output, warnings, git calls and identity.

Holds the ``lifecycle:`` printers, the one-time stale-binding warning,
``LifecycleError``, the tool-folder readers (the answer ``repo_root.tool_dir()``
gave the loader), the git wrappers, the project-root lookup, the session
identity helpers and the optional sibling-tool finder. Moved whole from
``session.py``; nothing here changes what a command does.

Promises:
- Print every ``lifecycle:`` line through one prefix.
- Raise ``LifecycleError`` for a failure the operator must act on.
- Take the tool folder only from what the package loader supplied.
- Read git only through the reader beside this tool.
"""

from __future__ import annotations

import datetime as _dt
import importlib.util
import os
import runpy
import re
import secrets
import subprocess
import tempfile
import sys
from pathlib import Path
from typing import List, Optional


#: Where machine-local lifecycle state lives (gitignored members).  Mirrors the
#: tracked ``dev/.cairn/base/`` cache convention -- ``dev/.cairn/`` is the
#: deployment's machine-state home.
_CAIRN_STATE_DIR = ("dev", ".cairn")


_PREFIX = "lifecycle:"


def _emit(message: str) -> None:
    """Print a normal progress line to stdout."""
    print(f"{_PREFIX} {message}")


#: How many *encoded* characters one field may contribute before the tail is
#: elided.  Counted after encoding, never before: the marker is unauthenticated
#: and a source-length cap would let one crafted character buy 10 columns.
_FIELD_LIMIT = 200


def _safe_field(value, *, limit=_FIELD_LIMIT):
    """Render one externally sourced single-line value inert for the stream.

    **The escaping rule is `encode_display`, above, and this function does not
    own one.**  `_safe_field` translates nothing itself: it encodes, then
    truncates.  An earlier version applied a fixed escape table and neither
    `str.isprintable()` nor a code-point range check, which is why it was
    replaced rather than wrapped.

    What that fixed table missed is not hypothetical: the combining grapheme
    joiner, the Hangul fillers, the variation selectors and the whole Tag block
    are `Mn`/`Lo`, so `str.isprintable()` calls them printable and the old table
    listed none of them -- they reached a terminal raw.  One encoder means there
    is no second, weaker path, and the board's directional drift test
    (`tests/test_session_encoder.py`, `TestDirectionalDriftGuard`)
    is what keeps the range table
    ahead of the content scanner for **both** consumers at once.

    **Elision is layered OUTSIDE the encoder, not folded into it** (the same
    cell).  It is a display concern with its own oracle -- a hostile
    4,000-character `**Status**:` value must not own the terminal -- and folding
    a length rule into a code-point rule is how one of them comes to be
    reasoned about as if it were the other.  So the encoder runs first over the
    whole value and the cut is taken from its output, which also makes the cut
    unable to split a *source* character into a half-escape that reads as
    something else.

    **The encoder lives in this module, beside its only two callers.**  It was
    reached through the planner's vocabulary loader while the planner still
    existed; that indirection is gone, and with it the failure mode where a
    session could not start because a *different* tool would not load.  What has
    not changed is the rule the indirection protected: there is exactly one
    encoder and no local escape table anywhere, because a fallback table is a
    second, weaker path that appears precisely when something is already wrong.
    """
    text = encode_display(str(value))
    if limit is not None and len(text) > limit:
        return text[:limit] + "...[+%d chars elided]" % (len(text) - limit)
    return text


def _safe_stream(text: str) -> str:
    """Render a multi-line relay inert while preserving its real line breaks."""
    # split("\n"), never splitlines(): the latter recognizes the separators
    # this helper escapes and would turn attacker-controlled data into lines.
    return "\n".join(_safe_field(line, limit=None) for line in text.split("\n"))


def _emit_section(title: str) -> None:
    """Print a section header so the relayed output is legibly grouped."""
    print(f"\n{_PREFIX} == {title} ==")


def _warn(message: str) -> None:
    """Print a non-fatal advisory to stderr (a skipped optional step, etc.)."""
    print(f"{_PREFIX} NOTE: {message}", file=sys.stderr)


_STALE_WARNED = False


def _warn_stale_once(message: str) -> None:
    """Emit a stale-interpreter warning at most once per process.

    The interpreter resolver is reached up to four times in one
    ``session-end --handoff`` (measured chain: ``_intent_whoami``,
    ``cmd_session_start``, ``_do_reflection``, ``_do_full_handoff``).
    Without this guard an adopter would see the remedy repeated up to four
    times, aggravating alarm fatigue on the one remaining detection signal
    for an absent-path tamper.
    """
    global _STALE_WARNED
    if _STALE_WARNED:
        return
    _STALE_WARNED = True
    _warn(message)


class LifecycleError(RuntimeError):
    """A fatal, *actionable* failure -- never a silent skip.

    Raised when a step cannot proceed and the operator must act (e.g. the
    command is run outside a git repository).  `main` turns it into a non-zero
    exit with the message, not a stack trace.
    """


class LockHeld(LifecycleError):
    """A lock is held by another holder and may not be taken."""


def tool_folder() -> Path:
    """Return the tool folder supplied by the session package loader.

    Promises:
    - Return the folder supplied by the loader, without searching for it.
    - Refuse a package loaded without its tool folder.
    """
    folder = getattr(sys.modules.get(__package__), "__cairn_tool_dir__", None)
    if folder is None:
        raise LifecycleError("session package was loaded without its tool folder")
    return Path(folder)


def _tool_rel() -> str:
    """The tool folder's place under the project root, for example ``dev/tools``."""
    rel = getattr(sys.modules.get(__package__), "__cairn_tool_rel__", None)
    if rel is None:
        raise LifecycleError("session package was loaded without its tool folder")
    return rel


_SOURCE_PACKAGE = None


def _source_location(startup):
    """Return the trusted read root and the installed or template reader folder."""
    root = tool_folder()
    if _tool_rel() == "templates/skills/_lib":
        root = startup["repo_root"]() / "templates"
        return root, root / "modules" / "default-on" / "_source_analysis"
    return root, root / "_source_analysis"


def source_syntax(startup):
    """Load just the standalone Python syntax reader for a Code Map worker.

    Promises:
    - Execute only bounded regular source from the installed Python syntax module.
    - Do not load any other language reader.
    """

    root, folder = _source_location(startup)
    path = folder / "languages" / "python_syntax.py"
    data = startup["read_source"](path, 1024 * 1024, root=root)
    return startup["load_source"]("_cairn_python_syntax", path, data)


def source_package(startup):
    """Return the source readers belonging to this installation.

    Promises:
    - Build the package from bounded regular files read under this delivery only.
    - Keep its namespace separate from other installations. Refuse a missing,
      redirected or substituted member before using the package.
    - Verify the registered members, package bindings and root reader aliases
      on each call.
    """
    global _SOURCE_PACKAGE

    root, folder = _source_location(startup)
    if _SOURCE_PACKAGE is None:
        try:
            package = startup["load_source_package"](
                "_cairn_source_analysis", folder,
                lambda name: startup["read_source"](folder / name, 1024 * 1024, root=root),
                child_package="languages")
        except (OSError, ImportError, SyntaxError, RuntimeError, ValueError) as exc:
            raise LifecycleError("source readers are unavailable. Check the _source_analysis installation.") from exc
        modules = package.__cairn_modules__
        bindings = tuple((path, module.__name__, module) for path, module in modules.items())
        _SOURCE_PACKAGE = package, package.__cairn_sources__, modules, bindings
    package, sources, modules, bindings = _SOURCE_PACKAGE
    changed = "the loaded source readers changed. Restart with the installed tools."
    if (getattr(package, "__cairn_sources__", None) is not sources
            or getattr(package, "__cairn_modules__", None) is not modules):
        raise LifecycleError(changed)
    for path, key, module in bindings:
        if (sys.modules.get(key) is not module or getattr(module, "__name__", None) != key
                or getattr(module, "__file__", None) != str(folder / path)):
            raise LifecycleError(changed)
        if (path.rsplit("/", 1)[-1] == "__init__.py"
                and (getattr(module, "__path__", None) != []
                     or getattr(getattr(module, "__spec__", None), "submodule_search_locations", None) != [])):
            raise LifecycleError(changed)
        if module is not package:
            parent, _, leaf = key.rpartition(".")
            if (getattr(sys.modules.get(parent), leaf, None) is not module
                    or (parent != package.__name__ and getattr(package, leaf, None) is not module)):
                raise LifecycleError(changed)
    return package


_SERVICES = {}


def bounded_service(name):
    """Return a service bound to this Session installation.

    Promises:
    - Reuse each service within this package, sharing inspection with process.
    - Raise LifecycleError if the requested service cannot be loaded.
    """
    if name not in _SERVICES:
        try:
            load = sys.modules[__package__].__cairn_load_service__
            inspection = bounded_service("inspection") if name == "process" else None
            _SERVICES[name] = load(name, folder=tool_folder(), inspection=inspection)
        except (AttributeError, ImportError, OSError, RuntimeError, SyntaxError, ValueError) as exc:
            raise LifecycleError(f"could not load the {name} service") from exc
    return _SERVICES[name]


_GIT_READ_MODULE = None


_GIT_READ_SOURCE_MAX = 1024 * 1024


def load_git_read_helper():
    """Load this delivery's sibling Git reader package once and return it.

    Promises:
    - Read ``tool_startup.py`` and each file of ``_git_read/`` beside it with
      the startup reader and build the package from those bytes with
      ``load_source_package``, passing the startup bytes for the Windows worker.
    - Raise ``LifecycleError`` when a file is missing, linked, oversized or
      fails to load.
    """
    global _GIT_READ_MODULE
    if _GIT_READ_MODULE is not None:
        return _GIT_READ_MODULE
    read_source = sys.modules[__package__].__cairn_read_source__

    folder = tool_folder()
    package = folder / "_git_read"
    try:
        startup_file = folder / "tool_startup.py"
        startup_path = str(startup_file)
        startup_source = read_source(startup_file, _GIT_READ_SOURCE_MAX, root=folder)
        # Run the bytes just read from a private copy, as the release check does.
        with tempfile.TemporaryDirectory(prefix="cairn-session-startup-") as private:
            copy = Path(private) / "tool_startup.py"
            copy.write_bytes(startup_source)
            startup = runpy.run_path(
                str(copy), init_globals={"__cairn_startup_file__": startup_path})
        module = startup["load_source_package"](
            "_cairn_verified_session_git_read", package,
            lambda name: startup["read_source"](package / name, _GIT_READ_SOURCE_MAX, root=folder),
            startup_source=startup_source)
    except Exception:
        raise LifecycleError("Git read helper binding failed") from None
    _GIT_READ_MODULE = module
    return module


def _repo_root(start: Optional[Path] = None) -> Path:
    """Return the git repository root containing `start` (default: cwd).

    Resolved via `git rev-parse` so it is correct regardless of where the
    installed `tools/session.py` sits relative to the working directory.
    """
    cwd = start if start is not None else Path.cwd()
    git_read = load_git_read_helper()
    result = git_read.run_git(str(cwd), ("rev-parse", "--show-toplevel"))
    if result.state == "absent":
        raise LifecycleError(
            "git was not found on PATH; the lifecycle routines need git to "
            "gather session state.")
    if result.state != "completed" or result.returncode != 0:
        raise LifecycleError(
            "not inside a git repository -- run the lifecycle routines from "
            "within the project checkout.")
    try:
        return Path(result.stdout.decode("utf-8", "strict").strip())
    except UnicodeError:
        raise LifecycleError("Git returned an unreadable repository root") from None


def _git_env() -> dict:
    """A noninteractive, no-pager, no-remote-prompt git environment.

    Keeps git from blocking on a pager or a credential prompt inside a
    non-interactive agent subshell.  (The full subprocess allowlist + network
    block is a security-chunk concern; this is the minimal hygiene the gather
    steps need.)
    """
    env = dict(os.environ)
    env["GIT_PAGER"] = "cat"
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(args: List[str], root: Path) -> str:
    """Run a read-only git command at `root` and return its stdout.

    Raises `LifecycleError` (actionable) rather than leaking a traceback.
    """
    result = load_git_read_helper().run_git(str(root), tuple(args),
                                             output_limit=64 * 1024 * 1024)
    if result.state != "completed" or result.returncode != 0:
        raise LifecycleError("Git read failed; session state is unavailable")
    text = result.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    return _safe_stream(text)


def _intent_whoami(root: Path, *, session_token: bool = False) -> Optional[str]:
    """Return ``intent.py whoami`` output, or ``None`` if unavailable.

    The coordination/intent tool is **optional** (team-gated): a missing or
    unusable tool is a clean ``None``, never a crash -- the default-on lifecycle
    skill must not hard-require it.  With ``session_token=True`` the bare
    per-session digest is returned (``whoami --session-token``); otherwise the
    full ``<tool_tag>-<digest>`` identity.
    """
    intent_tool = _sibling_tool("intent.py")
    if intent_tool is None:
        return None
    try:
        interpreter, _ = resolve_interpreter(root)
    except LifecycleError as exc:
        _warn(
            f"interpreter binding refused ({exc}); running the optional "
            f"intent tool under the current interpreter instead."
        )
        interpreter = sys.executable
    cmd = [interpreter, str(intent_tool), "whoami"]
    if session_token:
        cmd.append("--session-token")
    try:
        proc = subprocess.run(
            cmd, cwd=str(root), capture_output=True, text=True,
            check=False, env=_git_env(),
        )
    except OSError:
        return None  # intent tool unusable -> caller falls back
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def _resolve_agent(root: Path) -> str:
    """Resolve the agent identifier used in the reflection filename.

    Resolution order, parallel to ``_resolve_session`` so the
    ``<agent>-<session>`` tail reconstructs the intent log's identity:

    1. an explicit ``CAIRN_AGENT`` override;
    2. else the coordination/intent identity -- ``intent.py whoami`` -- with its
       trailing ``-<session_digest>`` stripped to leave the tool tag (so e.g.
       ``claude-e84b19df`` -> ``claude``), when that tool is installed;
    3. else the neutral default ``agent``.

    The value becomes part of a filename, so it is **sanitized to a safe slug**
    (`[A-Za-z0-9._-]` only): an unsanitized value such as ``../../etc/x`` must
    not be able to redirect the reflection write outside ``dev/reflections/``
    (path-containment).  An empty / fully-stripped value falls back to
    ``agent``.
    """
    raw = os.environ.get("CAIRN_AGENT", "").strip()
    if not raw:
        identity = _intent_whoami(root)
        if identity:
            # intent identity is "<tool_tag>-<8-hex digest>"; strip a genuine
            # digest suffix so <agent> is the tool tag and <agent>-<session>
            # reconstructs the identity.  Strip only an exact 8-hex tail, so a
            # hyphenated tool tag or a digest-less identity is left intact.
            head, _, tail = identity.rpartition("-")
            raw = head if head and re.fullmatch(r"[0-9a-f]{8}", tail) else identity
    slug = re.sub(r"[^A-Za-z0-9._-]", "-", raw).strip(".-")
    return slug or "agent"


def _resolve_session(root: Path) -> str:
    """Resolve the per-session token in the reflection filename (fold-back #46).

    Without a session-distinct segment, two concurrent same-agent sessions
    scaffold the *same* ``<date>-<agent>.md`` and clobber each other -- the
    collision #46 fixed in the reflections doctrine but that this CLI had not
    yet honored (#50).  Resolution order, per the reflections doctrine:

    1. an explicit ``CAIRN_SESSION`` override (parallels ``CAIRN_AGENT``);
    2. else the coordination/intent per-session token -- ``intent.py whoami
       --session-token`` (the 8-hex digest of the harness session id) when that
       tool is installed, so the ``<agent>-<session>`` tail reconstructs the
       intent log's ``agent`` field;
    3. else a short **random** token.

    The fallback is random -- never a shared or persisted value -- so two
    concurrent same-agent sessions never resolve the same token (a persisted
    per-checkout token would re-introduce the very collision).  The trade is
    that re-running in one session may scaffold a *second* reflection rather
    than re-opening the first; a new file is recoverable, a clobber is not.
    Sanitized to a filename-safe slug (path-containment).
    """
    raw = os.environ.get("CAIRN_SESSION", "").strip()
    if not raw:
        token = _intent_whoami(root, session_token=True)
        if token:
            raw = token
    if not raw:
        raw = secrets.token_hex(4)
    slug = re.sub(r"[^A-Za-z0-9._-]", "-", raw).strip(".-")
    return slug or secrets.token_hex(4)


def _today() -> str:
    """Today's date as ``YYYY-MM-DD`` (local)."""
    return _dt.date.today().isoformat()


def _sibling_tool(name: str) -> Optional[Path]:
    """Return an installed sibling tool (e.g. ``intent.py``) if present.

    The lifecycle CLI orchestrates other Cairn tools that may or may not be
    installed (they are separate modules).  A missing optional tool is a
    skip-with-note, never a crash -- the default-on lifecycle skill must not
    hard-require a team-gated module.
    """
    candidate = tool_folder() / name
    return candidate if candidate.is_file() else None


def _state_dir(root: Path) -> Path:
    return root.joinpath(*_CAIRN_STATE_DIR)


# Names from components that import this one are bound last, so a cycle of
# calls between components resolves once every definition exists.
from .encoder import encode_display  # noqa: E402
from .interpreter import resolve_interpreter  # noqa: E402
