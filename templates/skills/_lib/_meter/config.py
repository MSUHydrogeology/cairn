# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Limits, the consent file and the small readers every component uses.

Promises:
- Refuse a configuration with unknown policy, wrong types or bad bindings.
- Read an account file only without following a link, at most its size limit, from a file with one link.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
try:
    import pwd
except ImportError:  # vendor-ok: there is no account database module on Windows
    pwd = None
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


READER_VERSION = "cairn-source-readers/9"
CODEX_CONTRACT = "49f0c6022596c361fe676a5c4738fb2be34e3a93"  # vendor-ok: pins reviewed input contract
MAX_COUNTER = 2**63 - 1
TOOLS = ("codex", "claude", "antigravity")  # vendor-ok: source adapters
CONFIG_VERSION = 1
MAX_CONFIG_BYTES = 256 * 1024
MAX_LINE = 8 * 1024 * 1024
MAX_BATCH_BYTES = 64 * 1024 * 1024
MAX_BATCH_LINES = 100_000
MAX_REREAD_BYTES = 512 * 1024 * 1024
MAX_REREAD_LINES = 1_000_000
MAX_NORMALIZED_EVENTS = 100_000
_LOG_FILENAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.jsonl\Z")
_CACHE_READ_FIELD_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
_ANTIGRAVITY_EXCLUDED_FIELDS = frozenset({
    "input_tokens", "output_tokens", "created_at", "type", "model",
    "conversationId", "conversation_id", "usage",
})
MAX_SOURCE_ROOT_DEPTH = 32
MAX_REFRESH_ENTRIES = 100_000
MAX_SOURCE_FILES = 10_000
# The antigravity attribution search (proposal
# 2026-11-22-claude-antigravity-dominant-project): per conversation,
# then per refresh. A conversation over a cap is left unattributed, never guessed; one
# the refresh cannot pay for waits. The per-conversation byte cap is 128 MiB because a
# whole count needs the whole search: measured on one Mac, 47 conversations had a median
# 1.0 MiB of searchable text, 3 were over 16 MiB, and the largest held 60 MiB without
# its `chunks/` copies. The per-refresh byte cap stays at 256 MiB. The per-conversation
# entry cap is 20,000 because the one live conversation held 5,194 entries outside
# `chunks/` (the other 46 held fewer than 5,000); the per-refresh entry cap stays at 50,000.
MAX_ATTRIBUTION_BYTES = 128 * 1024 * 1024
MAX_ATTRIBUTION_ENTRIES = 20_000
MAX_ATTRIBUTION_DEPTH = 12
MAX_ATTRIBUTION_RUN_BYTES = 256 * 1024 * 1024
MAX_ATTRIBUTION_RUN_ENTRIES = 50_000
# The project named by the most files wins when its count is at least this many times
# the next project's count (a next count of zero qualifies).
ATTRIBUTION_LEAD_FACTOR = 10
# A folder with this name, at any level, holds copies of text kept elsewhere: it is never
# opened or counted.
ATTRIBUTION_SKIPPED_FOLDER = "chunks"
MAX_ANTIGRAVITY_CONVERSATIONS = 2_000
# C7, synthetic-only on macOS from clean source commit 835dc50c, Python 3.13.13:
# The 16 x 64 MiB workload took a median 8.98 s (114.01 MiB/s). Rereading a
# 400 MiB structured log took 7.61 s with peak RSS 406 MiB. The 1 GiB cap meets
# the 512 MiB floor; peak RSS is below the 2 GiB threshold.
MAX_RUN_READ_BYTES = 1024 * 1024 * 1024
MAX_RUN_EVENTS = 200_000
FOLD_AFTER_DAYS = 14
RETAINED_EVENT_TARGET = 50_000
FOLD_FORCE_EVENTS = 80_000
MAX_RETAINED_EVENTS = 100_000
MAX_RETAINED_STAGES = 100_000
MAX_CLAIM_BYTES = 8 * 1024 * 1024
MAX_CLAIM_LINE = 64 * 1024
MAX_RUN_ID_CHARS = 4096
STAGE_NAME_MAX_CHARS = 2048
ARCHIVE_STAGE_END = "cairn-internal/archive-stage-end"
STAGE_RESERVED_NAMES = frozenset({
    "untied", "before run tracking", "before_run_tracking", "other",
})
MAX_LEDGER_BYTES = 64 * 1024 * 1024
MAX_AGENT_SUMMARIES = 1_000
MAX_AGENT_TRANSCRIPTS = 100_000
# The three counts a finished sub-agent's summary record holds (Detail D0, P1).
_SUMMARY_FIELDS = frozenset({"totalTokens", "toolUses", "durationMs"})
# The frame the tool writes around a run's id inside its summary (Detail D0, P4).
_SUMMARY_FRAME = re.compile(r"<task-id>([A-Za-z0-9]{8,64})</task-id>")
LEDGER_NAME = "ledger.json"
LEDGER_LOCK_NAME = "ledger.lock"


class Unavailable(Exception):
    """A closed, non-sensitive failure used at the CLI boundary."""

    def __init__(self, reason="unavailable"):
        self.reason = reason if re.fullmatch(r"[a-z][a-z0-9_]*", reason or "") else "unavailable"
        super().__init__(self.reason)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def _reject_constant(_value):
    raise ValueError


def _safe_text(value, *, limit=4096):
    if not isinstance(value, str) or not value or len(value) > limit:
        raise ValueError
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError
    return value


def _safe_alias(value):
    value = _safe_text(value, limit=80)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
        raise ValueError
    return value


def _strip_remote(value):
    value = _safe_text(value, limit=2048)
    if "://" not in value and ":" in value and "/" not in value.split(":", 1)[0]:
        # SSH form `[user@]host:path`: keep `host:path`. urlsplit would read
        # `host` as a URL scheme, so this form is normalized here instead,
        # and the normalized form normalizes to itself.
        host, _sep, path = value.partition(":")
        host = host.rsplit("@", 1)[-1]
        if not host or not path or any(ch in host for ch in "?#[]@"):
            raise ValueError
        value = f"{host.lower()}:{path.rstrip('/')}"
        if any(ch in value for ch in "\r\n\x00"):
            raise ValueError
        return value
    parsed = urlsplit(value)
    if parsed.scheme:
        if not parsed.hostname:
            raise ValueError
        value = urlunsplit((parsed.scheme.lower(), parsed.hostname.lower() +
                            (f":{parsed.port}" if parsed.port else ""),
                            parsed.path.rstrip("/"), "", ""))
    elif "@" in value or "?" in value or "#" in value:
        raise ValueError
    if not value or any(ch in value for ch in "\r\n\x00"):
        raise ValueError
    return value


def _safe_config_path(value):
    value = _safe_text(value)
    if len(value) >= 2 and value[0] in "/\\" and value[1] in "/\\":
        raise ValueError
    candidate = Path(value)
    if not candidate.is_absolute() or any(part in {".", ".."} for part in candidate.parts):
        raise ValueError
    return str(candidate)


def _is_path_within(path_text, root_text):
    candidate = Path(os.path.normcase(str(path_text)))
    root = Path(os.path.normcase(str(root_text)))
    return candidate.is_relative_to(root)


MAX_WORKDIR_MAPS = 64


def _validate_workdir_maps(value, sources, project_aliases, project_paths):
    """Check the closed list that binds a Windows folder label to a project.

    A label is compared as text and is never opened or joined to a path.
    """
    if not isinstance(value, list) or len(value) > MAX_WORKDIR_MAPS:
        raise ValueError
    tool_by_alias = {source["alias"]: source["tool"] for source in sources}
    seen, maps = set(), []
    for entry in value:
        if not isinstance(entry, dict) or set(entry) != {"source", "workdir", "project"}:
            raise ValueError
        source, project = _safe_alias(entry["source"]), _safe_alias(entry["project"])
        workdir = entry["workdir"]
        if tool_by_alias.get(source) != "codex" or project not in project_aliases:
            raise ValueError
        try:
            _windows_absolute_parts(workdir)
        except Unavailable:
            raise ValueError from None
        if workdir in project_paths or (source, workdir) in seen:
            raise ValueError
        seen.add((source, workdir))
        maps.append({"source": source, "workdir": workdir, "project": project})
    return maps


def _validate_reader_settings(raw_tools):
    """Check the optional reader settings of the consent file; defaults apply to what is absent."""
    ag_defaults = {
        "log_filename": "transcript.jsonl",
        "cache_read_field": None,
        "lead_factor": ATTRIBUTION_LEAD_FACTOR,
        "max_bytes": MAX_ATTRIBUTION_BYTES,
        "max_entries": MAX_ATTRIBUTION_ENTRIES,
    }
    if raw_tools is not None:
        if type(raw_tools) is not dict or set(raw_tools) - {"antigravity"}:  # vendor-ok: source adapter settings
            raise ValueError
        if "antigravity" in raw_tools:  # vendor-ok: source adapter settings
            ag = raw_tools["antigravity"]
            allowed_ag = {"log_filename", "cache_read_field", "lead_factor",
                          "max_bytes", "max_entries"}
            if type(ag) is not dict or set(ag) - allowed_ag:
                raise ValueError
            if "log_filename" in ag:
                filename = ag["log_filename"]
                if (not isinstance(filename, str)
                        or not _LOG_FILENAME_RE.fullmatch(filename)):
                    raise ValueError
                _windows_component(filename)
                ag_defaults["log_filename"] = filename
            if "cache_read_field" in ag:
                field = ag["cache_read_field"]
                if field is not None:
                    if (not isinstance(field, str)
                            or not _CACHE_READ_FIELD_RE.fullmatch(field)
                            or field in _ANTIGRAVITY_EXCLUDED_FIELDS):
                        raise ValueError
                ag_defaults["cache_read_field"] = field
            if "lead_factor" in ag:
                lf = ag["lead_factor"]
                if type(lf) is not int or lf < 2 or lf > 1_000:
                    raise ValueError
                ag_defaults["lead_factor"] = lf
            if "max_bytes" in ag:
                mb = ag["max_bytes"]
                if type(mb) is not int or mb < 1 or mb > MAX_ATTRIBUTION_BYTES:
                    raise ValueError
                ag_defaults["max_bytes"] = mb
            if "max_entries" in ag:
                me = ag["max_entries"]
                if type(me) is not int or me < 1 or me > MAX_ATTRIBUTION_ENTRIES:
                    raise ValueError
                ag_defaults["max_entries"] = me
    return {"antigravity": ag_defaults}  # vendor-ok: source adapter settings


def validate_config_bytes(raw):
    """Validate only the closed local opt-in schema; never imply collection."""
    try:
        if not isinstance(raw, bytes) or len(raw) > MAX_CONFIG_BYTES:
            raise ValueError
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object,
                           parse_constant=_reject_constant)
        required = {"version", "enabled", "sources", "projects"}
        if (not isinstance(value, dict) or not required <= set(value)
                or set(value) - required - {"requested_accounts", "models_config", "workdir_maps", "tools"}):
            raise ValueError
        if type(value["version"]) is not int or value["version"] != CONFIG_VERSION:
            raise ValueError
        if type(value["enabled"]) is not bool:
            raise ValueError
        if not isinstance(value["sources"], list) or not isinstance(value["projects"], list):
            raise ValueError
        source_aliases, source_roots, project_aliases, project_paths = set(), set(), set(), set()
        sources = []
        for source in value["sources"]:
            if not isinstance(source, dict) or set(source) != {"alias", "tool", "root"}:
                raise ValueError
            alias, tool = _safe_alias(source["alias"]), source["tool"]
            root = _safe_config_path(source["root"])
            identity = (tool, root)
            if tool not in TOOLS or alias in source_aliases or identity in source_roots:
                raise ValueError
            source_aliases.add(alias)
            source_roots.add(identity)
            sources.append({"alias": alias, "tool": tool, "root": root})
        projects = []
        for project in value["projects"]:
            if not isinstance(project, dict) or set(project) != {"alias", "path", "remote"}:
                raise ValueError
            alias = _safe_alias(project["alias"])
            project_path = _safe_config_path(project["path"])
            if alias in project_aliases or project_path in project_paths:
                raise ValueError
            project_aliases.add(alias)
            project_paths.add(project_path)
            projects.append({"alias": alias, "path": project_path,
                             "remote": _strip_remote(project["remote"])})
        requested = value.get("requested_accounts", {})
        if not isinstance(requested, dict):
            raise ValueError
        if set(requested) - source_aliases:
            raise ValueError
        accounts = {}
        for alias, account in requested.items():
            accounts[_safe_alias(alias)] = _safe_text(account, limit=256)
        result = {"version": CONFIG_VERSION, "enabled": value["enabled"],
                  "sources": sources, "projects": projects,
                  "requested_accounts": accounts,
                  "tools": _validate_reader_settings(value.get("tools"))}
        if "workdir_maps" in value:
            result["workdir_maps"] = _validate_workdir_maps(
                value["workdir_maps"], sources, project_aliases, project_paths)
        if "models_config" in value:
            try:
                models_config = _safe_config_path(value["models_config"])
            except ValueError:
                raise Unavailable("config_invalid") from None
            for root in (*(item["root"] for item in sources),
                         *(item["path"] for item in projects)):
                if _is_path_within(models_config, root):
                    raise Unavailable("config_invalid")
            result["models_config"] = models_config
        return result
    except Unavailable:
        raise
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError,
            OverflowError, AttributeError):
        raise Unavailable from None


_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_O_NONBLOCK = getattr(os, "O_NONBLOCK", 0)
# Mac and Linux walk a folder by open handles, so no path is read again after a
# check. Windows lacks them (no O_NOFOLLOW, no handle-relative open): it walks by path.
_DIR_FD_WALK = bool(_O_NOFOLLOW and _O_DIRECTORY and os.open in os.supports_dir_fd
                    and os.scandir in os.supports_fd)
# Windows reparse tags that redirect a folder or file: a symbolic link, a mount point.
_REPARSE_REDIRECTS = frozenset({0xA000000C, 0xA0000003})
_REPARSE_ATTRIBUTE = 0x400
LOCK_TAKEOVER_SECONDS = 900


def _fixed_user_home():
    """The account's home: the account database on Mac and Linux, Python's own home on Windows."""
    try:
        if pwd is not None:
            uid = os.getuid()
            if uid != os.geteuid():
                raise Unavailable
            home = Path(pwd.getpwuid(uid).pw_dir)
        else:
            home = Path.home()
        if not home.is_absolute() or any(part in {".", ".."} for part in home.parts):
            raise Unavailable
        return home
    except Unavailable:
        raise
    except (OSError, KeyError, TypeError, ValueError, AttributeError, RuntimeError):
        raise Unavailable from None


def _is_link(info):
    """True for a link or, on Windows, an entry the system redirects (link or mount point)."""
    if stat.S_ISLNK(info.st_mode):
        return True
    attributes = getattr(info, "st_file_attributes", 0)
    return bool(attributes & _REPARSE_ATTRIBUTE
                and getattr(info, "st_reparse_tag", 0) in _REPARSE_REDIRECTS)


def _read_limited(path, limit, reason="unavailable", *, nofollow=False):
    """Read at most `limit` bytes from one open; a longer file is refused."""
    try:
        fd = os.open(path, os.O_RDONLY | _O_BINARY | (_O_NOFOLLOW if nofollow else 0))
        try:
            chunks, total = [], 0
            while True:
                block = os.read(fd, min(64 * 1024, limit + 1 - total))
                if not block:
                    break
                total += len(block)
                if total > limit:
                    raise Unavailable(reason)
                chunks.append(block)
        finally:
            os.close(fd)
        return b"".join(chunks)
    except Unavailable:
        raise
    except (OSError, ValueError):
        raise Unavailable(reason) from None


def _read_account_json(path, limit, *, missing_ok, reason="config_invalid"):
    """Read one account-owned config file <= `limit` without following links."""
    path = Path(path)
    try:
        parent_info = os.lstat(path.parent)
    except FileNotFoundError:
        if missing_ok:
            return None
        raise Unavailable(reason) from None
    except (OSError, ValueError):
        raise Unavailable(reason) from None
    if _is_link(parent_info) or not stat.S_ISDIR(parent_info.st_mode):
        raise Unavailable(reason)
    try:
        target_info = os.lstat(path)
    except FileNotFoundError:
        if missing_ok:
            return None
        raise Unavailable(reason) from None
    except (OSError, ValueError):
        raise Unavailable(reason) from None
    if _is_link(target_info) or not stat.S_ISREG(target_info.st_mode):
        raise Unavailable(reason)
    fd = -1
    try:
        fd = os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW | _O_NONBLOCK)
        opened = os.fstat(fd)
        if (not stat.S_ISREG(opened.st_mode)
                or opened.st_nlink != 1
                or (opened.st_dev, opened.st_ino) != (target_info.st_dev, target_info.st_ino)):
            raise Unavailable(reason)
        chunks, total = [], 0
        while True:
            block = os.read(fd, min(64 * 1024, limit + 1 - total))
            if not block:
                break
            total += len(block)
            if total > limit:
                raise Unavailable(reason)
            chunks.append(block)
        return b"".join(chunks)
    except Unavailable:
        raise
    except (OSError, ValueError):
        raise Unavailable(reason) from None
    finally:
        if fd >= 0:
            os.close(fd)


def load_config(config_path):
    """Read only ~/.cairn/meter.json; a missing file is None, anything else must validate."""
    raw = _read_account_json(config_path, MAX_CONFIG_BYTES,
                             missing_ok=True, reason="unavailable")
    if raw is None:
        return None
    return validate_config_bytes(raw)


def _windows_component(value):
    if (not isinstance(value, str) or not value or value in {".", ".."}
            or any(char in value for char in "\\/:*?\"<>|\x00")
            or value.endswith((".", " "))
            or any(ord(char) < 32 or ord(char) == 127 for char in value)):
        raise Unavailable("source_read_unavailable")
    stem = value.split(".", 1)[0].upper()
    if (stem in {"CON", "PRN", "AUX", "NUL"}
            or re.fullmatch(r"(?:COM|LPT)[1-9]", stem)):
        raise Unavailable("source_read_unavailable")
    try:
        if len(value.encode("utf-16-le")) > 510:
            raise Unavailable("source_read_unavailable")
    except UnicodeError:
        raise Unavailable("source_read_unavailable") from None
    return value


def _windows_absolute_parts(value):
    import ntpath
    if (not isinstance(value, str) or value.startswith("\\\\") or "/" in value
            or any(ord(char) < 32 or ord(char) == 127 for char in value)):
        raise Unavailable("source_read_unavailable")
    drive, tail = ntpath.splitdrive(value)
    if not re.fullmatch(r"[A-Za-z]:", drive) or not tail.startswith("\\"):
        raise Unavailable("source_read_unavailable")
    raw_parts = tail[1:].split("\\")
    if not raw_parts or any(not part for part in raw_parts):
        raise Unavailable("source_read_unavailable")
    return drive, [_windows_component(part) for part in raw_parts]


def _now_utc():
    """The run's one clock reading, an aware UTC time; tests patch it."""
    return datetime.now(timezone.utc)


def _digest(*values):
    return hashlib.sha256(json.dumps(values, ensure_ascii=True).encode()).hexdigest()


def _text(value):
    if not isinstance(value, str) or not value or len(value) > 4096:
        raise ValueError
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError
    return value


def _counter(value):
    if type(value) is not int or not 0 <= value <= MAX_COUNTER:
        raise ValueError
    return value


def _unsigned64(value):
    if type(value) is not int or not 0 <= value <= (1 << 64) - 1:
        raise ValueError
    return value


def _timestamp(value):
    value = _text(value)
    if "T" not in value:
        raise ValueError
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError
    parsed.astimezone(timezone.utc)      # a time with no UTC equivalent (year 1 or 9999) is refused
    return parsed.isoformat()


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def _constant(_value):
    raise ValueError
