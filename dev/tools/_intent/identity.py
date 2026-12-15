#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — identity / session subsystem.

Per-session agent-identity resolution: env-var + static-config sources, the
session-token digest, and the harness-session registry. The shared reader checks account consent.

Promises:
- Resolve the agent identity from the available harness session, explicit configuration and fallback sources.
- Derive a per-session token from the complete harness session identifier.
- Read a delegated agent's log only when the account's meter consent file is enabled.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import List, Optional, Tuple

from .shared import _kernel


#: Highest-priority agent-identity override env var.  An explicit
#: escape hatch for tests / one-offs; a *global* export re-introduces
#: the shared-identity footgun (it shadows the per-session tier below),
#: so the auto-release path warns when it shadows an available session
#: var, and the doctrine flags global exports as not-recommended.
AGENT_ENV_VAR = "CAIRN_AGENT"


#: Default JSON identity-config path (stdlib JSON, no third-party dep).
#: Keys (all optional):
#:   * ``agent`` -- a static identity string (lowest-priority tier).
#:   * ``harness_session_vars`` -- a list of ``[tool_tag, env_var]``
#:     pairs **appended** to the built-in registry below, so an adopter
#:     on a different harness registers its session env var without
#:     editing this file.
DEFAULT_CONFIG_PATH = Path("~/.cairn/agent.json")


#: Built-in harness session-scoped env vars, in (tool_tag, env_var)
#: order.  Each identifies the *current session* of one agent harness;
#: the derived identity is per-session-unique, so concurrent same-tool
#: sessions get distinct identities and auto-release never cross-releases
#: between them.  Adopters extend this set via the JSON config's
#: ``harness_session_vars`` key (see :func:`effective_harness_vars`).
HARNESS_SESSION_VARS: Tuple[Tuple[str, str], ...] = (
    ("claude", "CLAUDE_CODE_SESSION_ID"),
    ("codex", "CODEX_THREAD_ID"),
    ("antigravity", "ANTIGRAVITY_CONVERSATION_ID"),
    ("antigravity", "ANTIGRAVITY_TRAJECTORY_ID"),
)


def _session_digest(raw_session_id: Optional[str]) -> Optional[str]:
    """The per-session token: the 8-hex ``sha256`` slice of a raw harness
    session id, or ``None`` when the raw id is missing / empty /
    whitespace-only.

    The id is **hashed in full**, never prefix-sliced: harness session
    ids may be time-ordered (e.g. UUIDv7, whose leading bytes are a
    timestamp shared by near-simultaneous sessions), so a prefix would
    collapse exactly the concurrent same-tool sessions this identity
    model exists to separate.  Hashing the whole id is harness-neutral
    and keeps the written token safe + bounded regardless of the raw
    id's shape.

    This token is the single per-session value the rest of the system
    keys on: :func:`_session_identity` tags it (``<tool_tag>-<token>``)
    for the intent log's ``agent`` field, and :func:`resolve_session_token`
    exposes it bare for any other per-session surface that wants to link
    back to the same session (e.g. the reflections channel's
    ``<session>`` filename token).
    """
    if not raw_session_id or not raw_session_id.strip():
        return None
    return hashlib.sha256(
        raw_session_id.strip().encode("utf-8"),
    ).hexdigest()[:8]


def _session_identity(
    tool_tag: str, raw_session_id: Optional[str],
) -> Optional[str]:
    """Form a bounded, per-session agent identity from a raw session id.

    Returns ``None`` when ``raw_session_id`` is missing / empty /
    whitespace-only, so the caller falls through to the next resolution
    tier.  Otherwise returns ``<tool_tag>-<token>``, where ``<token>`` is
    the :func:`_session_digest` per-session hash.
    """
    digest = _session_digest(raw_session_id)
    if digest is None:
        return None
    return f"{tool_tag}-{digest}"


def _load_config(config_path: Optional[Path] = None) -> Optional[dict]:
    """Load the JSON identity config; return a dict or ``None``.

    ``None`` on any failure (missing file, malformed JSON, non-object
    top level) -- identity resolution then falls through.
    """
    target = config_path
    if target is None:
        home = os.environ.get("HOME")
        if not home:
            # No HOME -- try the documented default literally so an
            # explicit override path still works on platforms without
            # HOME set.
            target = DEFAULT_CONFIG_PATH.expanduser()
        else:
            target = (Path(home) / ".cairn" / "agent.json")
    target = target.expanduser()
    if not target.exists():
        return None
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def effective_harness_vars(
    config: Optional[dict] = None,
) -> Tuple[Tuple[str, str], ...]:
    """Return the built-in registry plus any adopter extensions.

    Adopter extensions come from the JSON config's
    ``harness_session_vars`` key -- a list of ``[tool_tag, env_var]``
    pairs.  Malformed entries are skipped.  This is how an adopter on a
    new harness registers its session env var **without editing this
    file** (the portability contract).
    """
    extras: List[Tuple[str, str]] = []
    if config is not None:
        raw = config.get("harness_session_vars")
        if isinstance(raw, list):
            for entry in raw:
                if (
                    isinstance(entry, (list, tuple))
                    and len(entry) == 2
                    and isinstance(entry[0], str)
                    and isinstance(entry[1], str)
                    and entry[0].strip()
                    and entry[1].strip()
                ):
                    extras.append((entry[0].strip(), entry[1].strip()))
    return HARNESS_SESSION_VARS + tuple(extras)


#: Upper bound on raw run/session identifier length accepted for hashing.
MAX_RUN_ID_CHARS = 4096


def _has_control_chars(value: str) -> bool:
    """Return True if *value* contains any C0, DEL, or C1 control character."""
    return any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in value)


def _clean_run_id(raw_run_id: str) -> str:
    if not isinstance(raw_run_id, str):
        raise ValueError("run id must be a string")
    cleaned = raw_run_id.strip()
    if not cleaned:
        raise ValueError("run id must be non-empty")
    if len(cleaned) > MAX_RUN_ID_CHARS:
        raise ValueError(f"run id exceeds {MAX_RUN_ID_CHARS} characters")
    if _has_control_chars(cleaned):
        raise ValueError("run id contains control characters")
    return cleaned


def run_fingerprint(raw_run_id: str) -> str:
    """Return the legacy Meter fingerprint without logging a native ID."""
    payload = json.dumps(["run", _clean_run_id(raw_run_id)], ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _meter_enabled():
    """True only when ``~/.cairn/meter.json`` is a small regular JSON file with ``"enabled": true``.

    A missing, linked, unreadable, oversized or invalid file means False, so
    no agent log is read without the account's meter consent.
    """
    path = Path.home() / ".cairn" / "meter.json"
    try:
        raw = _kernel().read_regular_bytes(path, 65536, root=path.parent)
        value = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, RuntimeError):
        return False
    return isinstance(value, dict) and value.get("enabled") is True


def _recent_claude_agents(session):
    """True when the session has an agent transcript written in the last five minutes."""
    # Agent log folder layout read by the existing Meter adapter
    root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "projects"
    cutoff = time.time() - 300
    for path in root.glob(f"*/{session}/subagents/agent-*.jsonl"):
        try:
            if path.stat().st_mtime >= cutoff:
                return True
        except OSError:
            continue
    return False


def _tail_lines(path):
    """Return the last 256 KB of a transcript as lines, or ``None`` if unreadable."""
    try:
        with path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            handle.seek(max(0, handle.tell() - 262144))
            return handle.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return None


def _latest_shell_calls(lines):
    """Return ``(record, [(tool_use id, command), ...])`` for the newest shell call record."""
    for line in reversed(lines):
        if '"tool_use"' not in line or '"command"' not in line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue
        content = (record.get("message") or {}).get("content")
        calls = [(item.get("id"), item.get("input", {}).get("command", "")) for item in content
                 if isinstance(item, dict) and item.get("type") == "tool_use"
                 ] if isinstance(content, list) else []
        if calls:
            return record, calls
    return None, []


def _is_declaration(text, argv):
    return isinstance(text, str) and "intent.py" in text and all(arg in text for arg in argv)


def _own_claude_agent_id(session, argv):
    """Find this delegated agent's native id from its own transcript.

    The harness gives an agent no id variable, so look in the parent session's
    ``subagents`` folder for the one recently written transcript whose latest
    shell call is this very command.  Return ``None`` unless exactly one
    transcript matches.
    """
    # Agent log folder layout read by the existing Meter adapter
    root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "projects"
    cutoff = time.time() - 300
    found = set()
    for path in root.glob(f"*/{session}/subagents/agent-*.jsonl"):
        try:
            if path.stat().st_mtime < cutoff:
                continue
        except OSError:
            continue
        lines = _tail_lines(path)
        record, calls = _latest_shell_calls(lines or [])
        if any(_is_declaration(text, argv) for _, text in calls) and isinstance(record.get("agentId"), str):
            found.add(record["agentId"])
    return found.pop() if len(found) == 1 else None


def _is_main_claude_session(session, argv):
    """True when the main session's newest shell call is this command and is still running.

    A call with a ``tool_result`` already written is an earlier, finished
    declaration (a parent that declared and then launched a delegated agent),
    so it does not count.
    """
    # Agent log folder layout read by the existing Meter adapter
    root = Path(os.environ.get("CLAUDE_CONFIG_DIR") or "~/.claude").expanduser() / "projects"
    for path in root.glob(f"*/{session}.jsonl"):
        lines = _tail_lines(path)
        _, calls = _latest_shell_calls(lines or [])
        for call_id, text in calls:
            if (_is_declaration(text, argv) and isinstance(call_id, str)
                    and not any('"tool_result"' in line and json.dumps(call_id) in line for line in lines)):
                return True
    return False


def stage_fingerprint(provider=None, kind=None, raw=None, parent=None):
    """Bind a stage to one native provider and run identity."""
    return stage_identity(provider, kind, raw, parent)[0]


def stage_identity(provider=None, kind=None, raw=None, parent=None):
    """Identify the run declaring a step.

    Promises:
    - Use explicit IDs or the environment to return (fingerprint, provider, kind, unidentified).
      Bind a delegated agent to its parent session. Never return the raw IDs.
    - Read agent logs only with Meter consent. Give a reason in ``unidentified`` when the session
      stands in for an unidentified caller, otherwise return None there.
    - For a bare run ID without a unique single-kind provider, return its legacy fingerprint
      and None for the other fields.
    - Raise ValueError for missing, invalid or ambiguous identities, a mismatched run kind
      or a missing or misplaced parent session.
    """
    # vendor-ok: process environment names for the existing Meter adapters
    variables = {
        "codex": {"thread": "CODEX_THREAD_ID"},
        "claude": {"session": "CLAUDE_CODE_SESSION_ID", "agent": "CLAUDE_CODE_AGENT_ID"},
        "antigravity": {"conversation": "ANTIGRAVITY_CONVERSATION_ID"},
    }
    if provider is None and raw is not None and kind is None and parent is None:
        # A harness with one run kind tags the run the same
        # way with or without --run; anything else keeps the legacy fingerprint.
        found = [name for name, kinds in variables.items() if len(kinds) == 1
                 and any(os.environ.get(variable, "").strip() for variable in kinds.values())]
        if len(found) != 1:
            return run_fingerprint(raw), None, None, None
        provider = found[0]
    unidentified = None
    if provider is None:
        found = [name for name, kinds in variables.items()
                 if any(os.environ.get(variable, "").strip() for variable in kinds.values())]
        if len(found) > 1:
            raise ValueError("several provider identities are present; specify --provider")
        if not found:
            raise ValueError("no native provider identity is available for this stage")
        provider, = found
    choices = variables.get(provider, {})
    if kind is None:
        if provider == "claude":
            kind = "agent" if os.environ.get(choices["agent"], "").strip() else "session"
            child = os.environ.get("CLAUDE_CODE_CHILD_SESSION", "").strip()
            session_id = os.environ.get(choices["session"], "").strip()
            if kind == "session" and session_id:
                unidentified = "the caller could not be identified"
            if kind == "session" and raw is None and session_id:
                own = None
                if not _meter_enabled():
                    unidentified = "Meter consent is off, so no agent log was read"
                else:
                    # The desktop app marks main sessions as child sessions too, so
                    # a missing agent transcript means "check the main transcript".
                    for _ in range(10 if child and _recent_claude_agents(session_id) else 0):
                        own = _own_claude_agent_id(session_id, sys.argv[1:])
                        if own is not None:
                            break
                        time.sleep(0.5)
                    if own is not None:
                        kind, raw, unidentified = "agent", own, None
                    elif _is_main_claude_session(session_id, sys.argv[1:]):
                        unidentified = None
        else:
            kind = next(iter(choices), None)
    if kind not in choices:
        raise ValueError("the run kind does not belong to this provider")
    raw = raw if raw is not None else os.environ.get(choices[kind])
    if raw is None:
        raise ValueError("the native run ID is unavailable; supply --run with the provider's ID")
    if provider == "claude" and kind == "agent":
        parent = parent if parent is not None else os.environ.get(choices["session"])
        if parent is None:
            raise ValueError("a delegated agent stage requires its native parent session")
        parent = _clean_run_id(parent)
    elif parent is not None:
        raise ValueError("--parent-session is only valid for a delegated agent")
    payload = json.dumps(["run-v2", provider, kind, _clean_run_id(raw), parent], ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest(), provider, kind, unidentified


def resolve_raw_harness_session_id(
    *, config_path: Optional[Path] = None,
) -> Optional[str]:
    """Resolve the raw current-session identifier from harness env vars only.

    Never reads ``$CAIRN_AGENT`` or static config ``agent``; returns ``None``
    when no harness session variable is populated.  Raises ``ValueError`` if a
    populated harness variable exceeds :data:`MAX_RUN_ID_CHARS` or contains
    control characters.
    """
    config = _load_config(config_path)
    for _tool_tag, session_var in effective_harness_vars(config):
        raw_val = os.environ.get(session_var)
        if raw_val is None:
            continue
        cleaned = raw_val.strip()
        if not cleaned:
            continue
        if len(cleaned) > MAX_RUN_ID_CHARS or _has_control_chars(cleaned):
            raise ValueError(
                f"harness session variable {session_var} is malformed or oversized"
            )
        return cleaned
    return None


def resolve_agent_identity(
    *,
    env_var: str = AGENT_ENV_VAR,
    config_path: Optional[Path] = None,
) -> Optional[str]:
    """Resolve the current agent identity.

    Resolution order:

    1. ``$CAIRN_AGENT`` (overrideable via ``env_var=``) -- explicit
       escape hatch.
    2. Harness session-derived identity from the **effective** registry
       (built-in + the JSON config's ``harness_session_vars`` adopter
       extensions): the first matching env var yields
       ``<tool_tag>-<8 hex of sha256(session_id)>``.
    3. The JSON config's top-level ``agent`` key (static identity).
    4. ``None``.

    Fail-soft: any resolution failure returns ``None``; the caller
    decides whether to fall back, warn, or skip.
    """
    env_val = os.environ.get(env_var)
    if env_val and env_val.strip():
        return env_val.strip()
    config = _load_config(config_path)
    for tool_tag, session_var in effective_harness_vars(config):
        derived = _session_identity(tool_tag, os.environ.get(session_var))
        if derived is not None:
            return derived
    if config is not None:
        agent = config.get("agent")
        if isinstance(agent, str) and agent.strip():
            return agent.strip()
    return None


def resolve_session_token(
    *, config_path: Optional[Path] = None,
) -> Optional[str]:
    """Resolve the bare per-session token -- the :func:`_session_digest`
    hash of the harness session id -- or ``None`` when no harness session
    var is exposed.

    This is the **token portion** of a harness-derived agent identity
    (``<tool_tag>-<token>``); :func:`resolve_agent_identity` returns the
    full identity.  Exposing the token lets a per-session surface *outside*
    the intent log reuse the same session identity: a reflections filename
    whose ``<agent>-<session>`` tail is ``<tool_tag>-<token>`` reconstructs
    the intent log's ``agent`` field exactly, so the two surfaces link.

    Resolves **only** the harness-session tier -- deliberately *not*
    ``$CAIRN_AGENT`` or the static config ``agent``.  Neither of those is
    per-session (both yield one identity shared across concurrent sessions,
    the very collision a per-session token exists to avoid), so neither
    can supply a collision-safe token; the caller falls back to a random
    token instead.
    """
    config = _load_config(config_path)
    for _tool_tag, session_var in effective_harness_vars(config):
        digest = _session_digest(os.environ.get(session_var))
        if digest is not None:
            return digest
    return None
