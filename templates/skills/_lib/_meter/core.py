#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Meter reader, ledger and explicit refresh/rebuild entry points (the `_meter` package body).

Internal bounded readers accept only explicitly supplied paths and bytes, and
refresh tests use synthetic roots/files and a synthetic account home. The bare
CLI status remains config-only; explicit refresh/rebuild commands use fixed OS
consent and closed receipts. Normalized global coverage remains unknown.

Promises:
- Sets a usage ledger of schema 6 to 8 aside under a new name, owner-only,
  never reads it again, and builds a new one from the logs on disk.
- Refuses a usage ledger of an older schema, and keeps it as it was.
- Refuses a hand-edited usage ledger as invalid.
- Refuses a configuration with unknown policy, wrong types or bad bindings.
- Counts usage that appears in two copies of a transcript once, and marks
  conflicting copies unknown.
- Resumes ordinary transcripts from a checked bookmark using bounded context
  and counts only appended usage.
- Keeps verified subagent links across refreshes while replies are retained,
  and leaves conflicting links untied.
- Leaves replies after a run's archive stage ends untied until it declares
  another stage, including replies that could otherwise inherit a parent stage.
- Refreshes usage from a valid ledger with older provider timing, drops that
  timing, and preserves usage and its attribution.
- Installs byte for byte as shipped, creating no consent file and no usage
  ledger.
"""

from __future__ import annotations

import hashlib
import json
from itertools import chain
import os
import re
import stat
import sys
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path, PurePosixPath
from . import report as _report

from .config import (
    ATTRIBUTION_LEAD_FACTOR,
    ATTRIBUTION_SKIPPED_FOLDER,
    FOLD_AFTER_DAYS,
    LEDGER_NAME,
    MAX_ATTRIBUTION_BYTES,
    MAX_ATTRIBUTION_DEPTH,
    MAX_ATTRIBUTION_ENTRIES,
    MAX_ATTRIBUTION_RUN_BYTES,
    MAX_ATTRIBUTION_RUN_ENTRIES,
    MAX_BATCH_BYTES,
    MAX_LEDGER_BYTES,
    MAX_LINE,
    MAX_NORMALIZED_EVENTS,
    MAX_REFRESH_ENTRIES,
    MAX_REREAD_BYTES,
    MAX_REREAD_LINES,
    MAX_RUN_EVENTS,
    MAX_RUN_READ_BYTES,
    MAX_SOURCE_FILES,
    READER_VERSION,
    TOOLS,
    Unavailable,
    _DIR_FD_WALK,
    _O_BINARY,
    _O_DIRECTORY,
    _O_NOFOLLOW,
    _O_NONBLOCK,
    _SUMMARY_FIELDS,
    _SUMMARY_FRAME,
    _constant,
    _counter,
    _digest,
    _fixed_user_home,
    _is_link,
    _now_utc,
    _object,
    _read_limited,
    _safe_alias,
    _strip_remote,
    _text,
    _timestamp,
    _windows_absolute_parts,
    load_config,
    validate_config_bytes,
)
from .linereader import (
    _ApprovedLineStream,
    _codex_uuid,
    _enumerate_antigravity,
    _enumerate_jsonl,
    _iter_approved_lines,
)
from .stages import (
    _capture_all_stages,
    _merge_delegation,
    _merge_stage_history,
    _parse_utc_instant,
    _run_key_from_raw,
    _scoped_run_key,
    _utc_stamp,
)
from .pricing import (
    _EVENT_KIND_NAMES,
    _models_for,
    _unknown_kinds,
    load_project_models,
)
from .ledger import (
    _LEDGER_EVENT_FIELDS,
    _add_vectors,
    _atomic_replace_ledger,
    _check_project_remote,
    _checkpoint_sequence_matches_direct,
    _complete_vector,
    _current_report_project,
    _dedupe_checkpoint_sequence,
    _empty_agent_runs,
    _fork_sequence_compare,
    _fork_sequence_identity,
    _gather_agent_runs,
    _load_ledger,
    _meter_area,
    _new_ledger,
    _parse_fold_day,
    _parse_start,
    _project_export_bytes,
    _recover_retained,
    _release_lock,
    _set_aside_old_ledger,
    _start_stamp,
    _take_lock,
)


_ATTRIBUTION_SUFFIXES = (".txt", ".md", ".json", ".jsonl", ".log")
_NAME_ALNUM = frozenset(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")
_NAME_BEFORE_BLOCKED = _NAME_ALNUM | frozenset(b"._-~%/")
_NAME_AFTER_BLOCKED = _NAME_ALNUM | frozenset(b"_-")


def _attribution_spellings(path):
    """The byte spellings of a project path that a saved file may hold."""
    spellings = [path.encode("utf-8", "surrogatepass")]
    if os.name == "nt":                       # JSON text doubles each backslash
        doubled = path.replace("\\", "\\\\").encode("utf-8", "surrogatepass")
        if doubled != spellings[0]:
            spellings.append(doubled)
    return spellings


def _names_project(window, spelling, at_start, at_end):
    """Whether `spelling` occurs in `window` as a whole name (plan rule 5).

    The byte before is not a letter, digit, `.`, `_`, `-`, `~`, `%` or `/`, but
    the `/` of a literal `file://` is allowed. The byte after is not a letter,
    digit, `_`, `-` or a byte of 0x80 or above; a `.` after counts as an end
    when the byte after it is not a letter, digit, `_` or `-`. A match is judged
    only when the 7 bytes before it and the 2 after it are in the window, or the
    window starts or ends the file; the overlap between windows makes that so.
    """
    size, length = len(spelling), len(window)
    position = window.find(spelling)
    while position >= 0:
        end = position + size
        if (position >= 7 or at_start) and (end + 2 <= length or at_end):
            before = window[position - 1] if position > 0 else None
            after = window[end] if end < length else None
            before_ok = (before is None or before not in _NAME_BEFORE_BLOCKED
                         or (before == 0x2F and position >= 7
                             and window[position - 7:position] == b"file://"))
            if after is None:
                after_ok = True
            elif after >= 0x80 or after in _NAME_AFTER_BLOCKED:
                after_ok = False
            elif after == 0x2E:
                following = window[end + 1] if end + 1 < length else None
                after_ok = following is None or following not in _NAME_AFTER_BLOCKED
            else:
                after_ok = True
            if before_ok and after_ok:
                return True
        position = window.find(spelling, position + 1)
    return False


def _search_attribution_file(path, identity, allowance, names, overlap, dir_fd=None):
    """Search one file's text for project names, reading at most `allowance` bytes.

    Returns (aliases named, bytes read, complete). The file must open without
    following a link or, where the platform has the flag, waiting on a pipe, and
    be the file the walk saw (same device and inode); a file larger than the
    allowance is opened but not read. With `dir_fd`, `path` is a name inside that
    open folder, so no folder path is resolved again. Never raises on a read.
    """
    named, used = set(), 0
    try:
        fd = os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW | _O_NONBLOCK,
                     **({} if dir_fd is None else {"dir_fd": dir_fd}))
    except (OSError, ValueError):
        return named, used, False
    try:
        opened = os.fstat(fd)
        if (not stat.S_ISREG(opened.st_mode)
                or (opened.st_dev, opened.st_ino) != identity
                or opened.st_size > allowance):
            return named, used, False
        size, window, base = opened.st_size, b"", 0
        while used < size:
            block = os.read(fd, min(64 * 1024, size - used))
            if not block:
                break                         # the file shrank since it was opened
            used += len(block)
            window += block
            for alias, spellings in names.items():
                if alias not in named and any(
                        _names_project(window, spelling, base == 0, used >= size)
                        for spelling in spellings):
                    named.add(alias)
            keep = min(len(window), overlap)
            base += len(window) - keep
            window = window[len(window) - keep:]
        return named, used, True
    except (OSError, ValueError):
        return named, used, False
    finally:
        os.close(fd)


def _open_search_folder(target, parent=None, identity=None):
    """An open handle on a folder, or None. Never follows a link at `target`.

    `target` is a name inside the open folder `parent`, or a path when there is
    none. The handle must be a folder and, when `identity` (device, inode) is
    given, the folder the listing saw. Only for platforms that have `_DIR_FD_WALK`.
    """
    try:
        fd = os.open(target, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_NONBLOCK,
                     **({} if parent is None else {"dir_fd": parent}))
    except (OSError, ValueError):
        return None
    try:
        opened = os.fstat(fd)
        if stat.S_ISDIR(opened.st_mode) and (
                identity is None or (opened.st_dev, opened.st_ino) == identity):
            return fd
    except OSError:
        pass
    os.close(fd)
    return None


def _conversation_project(source_root, conversation, projects, *,
                          lead_factor=None, max_bytes=None, max_entries=None,
                          declared_projects=()):  # vendor-ok: the saved files of one conversation
    """Which one listed project do a conversation's saved files name most? (plan rule 5)

    Searches the regular files under `brain/<conversation>/` (links skipped, any folder
    named `chunks` skipped unopened, at most MAX_ATTRIBUTION_DEPTH levels down,
    `max_entries` entries and `max_bytes` bytes) for each listed
    project's path text, and counts the files that name each project. When the search
    completes, the project with the most files wins if its count is at least
    `lead_factor` times the next project's. Returns
    `(alias, None, bytes read, entries)` for that project, else
    `(None, reason, bytes read, entries)` with the reason `antigravity_projects_ambiguous`
    (two or more named and none leads enough), `antigravity_search_incomplete` (a cap, an
    unreadable file or folder, a folder replaced by a link: the count is not trusted) or
    `antigravity_project_not_named`. Only the counts leave the search.

    On Mac and Linux the walk holds every folder open and opens each name inside
    its parent's handle with O_NOFOLLOW, so a folder swapped for a link after it
    was listed is refused, never followed out of the root. Windows has no such
    open (plan rule 7): it walks by path, as the log stream does.
    """
    if lead_factor is None:
        lead_factor = ATTRIBUTION_LEAD_FACTOR
    if max_bytes is None:
        max_bytes = MAX_ATTRIBUTION_BYTES
    if max_entries is None:
        max_entries = MAX_ATTRIBUTION_ENTRIES
    names = {project["alias"]: _attribution_spellings(project["path"])
             for project in projects}
    if not names:
        return None, "antigravity_project_not_named", 0, 0
    overlap = max(len(spelling) for spellings in names.values()
                  for spelling in spellings) + 8
    counts, incomplete, capped = {}, False, False
    used = entries = 0

    def walk(folder, depth):
        # `folder` is an open handle (Mac, Linux) or a path (Windows).
        nonlocal incomplete, capped, used, entries
        listing = []
        try:
            with os.scandir(folder) as scan:
                for entry in scan:
                    entries += 1
                    if entries > max_entries:
                        capped = True
                        break
                    info = entry.stat(follow_symlinks=False)
                    if not _is_link(info):
                        listing.append((entry.name, entry.path, info))
        except (OSError, ValueError):
            incomplete = True
        if capped:
            incomplete = True
            return
        folders = []
        for name, path, info in sorted(listing, key=lambda item: item[0]):
            if stat.S_ISDIR(info.st_mode):
                if name == ATTRIBUTION_SKIPPED_FOLDER:
                    continue                      # copies: never opened, never counted
                if depth >= MAX_ATTRIBUTION_DEPTH:
                    incomplete = True
                else:
                    folders.append((name, path, info))
            elif stat.S_ISREG(info.st_mode) and name.endswith(_ATTRIBUTION_SUFFIXES):
                if _DIR_FD_WALK:
                    seen = (info.st_dev, info.st_ino)
                else:
                    try:
                        walked = os.lstat(path)   # a directory entry has no file id on Windows
                    except (OSError, ValueError):
                        incomplete = True
                        continue
                    seen = (walked.st_dev, walked.st_ino)
                hit, read, complete = _search_attribution_file(
                    name if _DIR_FD_WALK else path, seen,
                    max_bytes - used, names, overlap,
                    dir_fd=folder if _DIR_FD_WALK else None)
                used += read
                for alias in hit:
                    counts[alias] = counts.get(alias, 0) + 1
                incomplete = incomplete or not complete
        for name, path, info in folders:
            if capped:
                return
            if not _DIR_FD_WALK:
                walk(path, depth + 1)
                continue
            child = _open_search_folder(name, folder, (info.st_dev, info.st_ino))
            if child is None:
                incomplete = True             # unreadable, or no longer the listed folder
                continue
            try:
                walk(child, depth + 1)
            finally:
                os.close(child)

    if _DIR_FD_WALK:
        handles = []
        try:
            for target in (source_root, "brain", conversation):
                handle = _open_search_folder(target, handles[-1] if handles else None)
                if handle is None:
                    break
                handles.append(handle)
            if len(handles) == 3:
                walk(handles[-1], 0)
            else:
                incomplete = True
        finally:
            for handle in handles:
                os.close(handle)
    else:
        walk(os.path.join(source_root, "brain", conversation), 0)
    if incomplete:
        return None, "antigravity_search_incomplete", used, entries
    if declared_projects:
        if len(declared_projects) == 1:
            declared, = declared_projects
            if declared in counts:
                return declared, None, used, entries
        return None, "antigravity_stage_project_unverified", used, entries
    if not counts:
        return None, "antigravity_project_not_named", used, entries
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    next_count = ranked[1][1] if len(ranked) > 1 else 0
    if ranked[0][1] < lead_factor * next_count:
        return None, "antigravity_projects_ambiguous", used, entries
    return ranked[0][0], None, used, entries


def _verify_copied_forks(batches):
    """Verify only the pinned fully copied legacy subagent prefix contract."""
    verified, conflicts = [], set()
    for child_batch in batches:
        fork = child_batch.get("fork_evidence")
        if fork is None:
            continue
        lineage_key = _digest("codex-lineage", fork["child_key"])
        parent_batches = [
            batch for batch in batches
            if batch is not child_batch and _is_fork_parent(batch, fork)
        ]
        prefix_raw = fork["parent_prefix"]
        prefix = _dedupe_checkpoint_sequence(prefix_raw)
        child_raw = fork["child_sequence"]
        child = _dedupe_checkpoint_sequence(child_raw)
        if (fork["invalid"] or not fork["parent_header"] or not prefix or not child
                or fork["direct_record_count"] != len(prefix_raw) + len(child_raw)
                or fork["boundary_turn_key"] is None
                or any(item["ordinal"] >= fork["boundary_line"] for item in prefix)
                or any(item["ordinal"] <= fork["boundary_line"] for item in child)
                or any(not _complete_vector(item["kinds"])
                       or not _complete_vector(item["turn_snapshot"])
                       or not _complete_vector(item["thread_snapshot"])
                       for item in prefix + child)):
            if parent_batches:
                conflicts.add(lineage_key)
            continue
        candidates = []
        for parent_batch in parent_batches:
            if set(parent_batch.get("issues", ())) & {
                    "invalid_record", "snapshot_conflict", "legacy_checkpoint_unreconciled",
                    "unsupported_record", "unsupported_or_invalid_session_metadata",
                    "conflicting_session_metadata", "conflicting_turn_context"}:
                continue
            raw_sequence = [item for item in parent_batch.get("checkpoint_sequence", [])
                        if item["owner_key"] == fork["parent_key"]
                        and item["session_key"] == fork["session_key"]
                        and item["role"] == "direct"]
            sequence = _dedupe_checkpoint_sequence(raw_sequence)
            if (sequence is None
                    or parent_batch.get("direct_record_count") != len(raw_sequence)
                    or not _checkpoint_sequence_matches_direct(sequence)
                    or len(sequence) < len(prefix)):
                continue
            if ([_fork_sequence_compare(item) for item in sequence[:len(prefix)]]
                    != [_fork_sequence_compare(item) for item in prefix]):
                continue
            proven_events = {event["event_key"] for event in parent_batch.get("events", [])
                             if event["ownership"] == "proven"}
            if not all(item["event_key"] in proven_events for item in prefix):
                continue
            candidates.append((parent_batch, sequence))
        if not candidates:
            if parent_batches:
                conflicts.add(lineage_key)
            continue
        baseline = prefix[-1]["thread_snapshot"]
        parent_root = prefix[-1]["root_key"]
        running = {name: 0 for name in _EVENT_KIND_NAMES}
        valid = all(item["root_key"] == parent_root for item in child)
        try:
            for item in child:
                if item["turn_key"] != fork["boundary_turn_key"] \
                        or item["root_key"] != parent_root:
                    valid = False
                running = _add_vectors(running, item["kinds"])
                if item["turn_snapshot"] != running:
                    valid = False
                expected_thread = _add_vectors(baseline, running)
                if item["thread_snapshot"] != expected_thread:
                    valid = False
        except (KeyError, TypeError, ValueError):
            valid = False
        if not valid:
            conflicts.add(lineage_key)
            continue
        parent_batch, parent_sequence = candidates[0]
        child_keys = {item["event_key"] for item in child}
        for event in child_batch.get("events", []):
            if event["event_key"] in child_keys:
                event["ownership"] = "proven"
                event["lineage_key"] = lineage_key
                event["reasons"] = sorted(set(event["reasons"]) - {"conflicting_binding"})
                if fork.get("child_run_key") is not None:
                    event["run_key"] = fork["child_run_key"]
                    event["run_kind"] = "session"
        verified.append({
            "contract": fork["contract"],
            "source_alias": child_batch["source_alias"],
            "child_file_key": child_batch["file_key"],
            "child_dev": child_batch["cursor"]["dev"],
            "child_ino": child_batch["cursor"]["ino"],
            "child_generation": child_batch["cursor"]["generation"],
            "child_offset": child_batch["cursor"]["offset"],
            "child_line": child_batch["cursor"]["line"],
            "parent_cursors": sorted(({
                "file_key": batch["file_key"],
                "dev": batch["cursor"]["dev"],
                "ino": batch["cursor"]["ino"],
                "generation": batch["cursor"]["generation"],
                "offset": batch["cursor"]["offset"],
                "line": batch["cursor"]["line"],
            } for batch, _sequence in candidates), key=lambda item: item["file_key"]),
            "parent_key": fork["parent_key"], "child_key": fork["child_key"],
            "session_key": fork["session_key"], "root_key": parent_root,
            "parent_header_key": fork["parent_header_key"],
            "counter_family_key": _digest(
                "codex-counter-family", fork["session_key"], parent_root),
            "boundary_turn_key": fork["boundary_turn_key"],
            "boundary_line": fork["boundary_line"],
            "direct_record_count": len(prefix) + len(child),
            "parent_prefix": [
                {**_fork_sequence_identity(item),
                 "parent_ordinal": parent_item["ordinal"]}
                for item, parent_item in zip(prefix, parent_sequence[:len(prefix)])
            ],
            "parent_terminal": {
                **_fork_sequence_identity(prefix[-1]),
                "parent_ordinal": parent_sequence[len(prefix) - 1]["ordinal"],
            },
            "child_sequence": [_fork_sequence_identity(item) for item in child],
            "child_event_keys": sorted(child_keys),
        })
    return verified, conflicts


def _start_bookmark(source, relative, enumerated, file_key):
    """Where a log ends now: its last complete line, and the source owner.

    Nothing before the returned offset is ever counted. Returns the cursor and
    the bytes read.
    """
    tail = _iter_approved_lines(
        source["root"], relative, 2 * MAX_LINE + 2, piece=True, tail=True)
    for _unused in tail:
        pass
    if tail.terminal_reason is not None:
        raise Unavailable(tail.terminal_reason)
    owner_key = None
    used = tail.bytes_read
    if source["tool"] == "codex":
        first = _iter_approved_lines(
            source["root"], relative, MAX_LINE + 1, piece=True, max_lines=1)
        owner_key = read_records("codex", first)["source_owner_key"]
        if first.terminal_reason is not None:
            raise Unavailable(first.terminal_reason)
        used += first.bytes_read
    return {
        "source_alias": source["alias"], "file_key": file_key,
        "dev": tail.open_identity["dev"], "ino": tail.open_identity["ino"],
        "generation": 1, "offset": tail.tail_offset, "line": 0,
        "size": tail.open_identity["size"],
        "mtime_ns": tail.open_identity["mtime_ns"],
        "ctime_ns": tail.open_identity["ctime_ns"],
        "digest": tail.tail_digest, "owner_key": owner_key, "event_anchor": None,
    }, used


def _counts_after_start(event, started_at, horizon_day):
    """A fresh read counts an event of unknown time, or one that is not before the
    start and whose UTC day is not before `horizon_day`."""
    if event["time_coverage"] != "known" or event["observed_at"] is None:
        return True
    observed = datetime.fromisoformat(event["observed_at"].replace("Z", "+00:00"))
    return (observed >= started_at
            and observed.astimezone(timezone.utc).date() >= horizon_day)


def _piece_cursor(source, file_key, stream, old, resumed, *, whole_log=False,
                  owner_key=None):
    """The cursor a piece read leaves behind (plan D5).

    A whole-log re-read starts at byte 0, so its `line` is the lines consumed.
    """
    consumed = stream.complete_lines
    if consumed > 0:
        offset, digest = stream.end_offset, stream.tail_digest
        line = (old["line"] if resumed and not whole_log else 0) + consumed
    elif resumed:
        offset, digest, line = old["offset"], old["digest"], old["line"]
    else:
        offset, digest, line = 0, None, 0
    if resumed:
        generation = old["generation"]
    else:
        generation = 1 if old is None else old["generation"] + 1
    identity = stream.open_identity
    return {
        "source_alias": source["alias"], "file_key": file_key,
        "dev": identity["dev"], "ino": identity["ino"],
        "generation": generation, "offset": offset, "line": line,
        "size": stream.end_offset if stream.limit_stop else identity["size"],
        "mtime_ns": identity["mtime_ns"], "ctime_ns": identity["ctime_ns"],
        "digest": digest, "owner_key": owner_key,
        "event_anchor": old.get("event_anchor") if resumed else None,
    }


def _read_codex_log(source, relative, config, budget, *, resume=None, append=False):
    """Read a checked append or a whole-log history needed for fork proof."""
    stream = _iter_approved_lines(
        source["root"], relative, budget, piece=True, max_lines=MAX_REREAD_LINES,
        resume=resume, reread=resume is not None and not append,
        context="codex" if append else None)
    batch = read_records("codex", stream, config=config,
                         source_aliases=[source["alias"]], source_root=source["root"])
    return stream, batch


def _codex_limit_reason(stream, budget):
    """Why a whole-log read stopped: permanently too large or temporarily over budget."""
    if budget >= MAX_REREAD_BYTES or stream.complete_lines >= MAX_REREAD_LINES:
        return "source_too_large"
    return "catching_up"


def _kept_events(batch):
    """The events of a batch that may count: all, or those a re-read made after
    its bookmark (the batch holds every event of the log, plan D8)."""
    first = batch.get("first_counted", 1)
    if first <= 1:
        return list(batch["events"])
    last_line = batch["event_last_line"]
    return [event for event in batch["events"]
            if last_line[event["event_key"]] >= first]


def _is_fork_parent(batch, fork):
    """The parent test of `_verify_copied_forks`, for one batch and one child."""
    return (not batch.get("incremental")
            and batch.get("source_alias") in fork["source_aliases"]
            and batch.get("fork_evidence") is None
            and bool(batch.get("source_header_valid"))
            and batch.get("source_owner_key") == fork["parent_key"]
            and batch.get("source_session_key") == fork["session_key"]
            and batch.get("source_header_key") == fork["parent_header_key"])


def _read_fork_parents(source, config, files, previous, source_batches, spent):
    """Read, as context only, the parents of this source's fork children when no
    log of the run supplies them (plan D8).

    A parent is a prior cursor of the same alias whose owner is the child's
    parent, whose log is in this run's enumeration and was not read this run; at
    most 4 per child. Returns the context batches, the file keys of children to
    drop (a parent the run cannot pay for), and the bytes read.
    """
    located = {_digest("cursor", source["alias"], relative): (relative, enumerated)
               for relative, enumerated in files}
    read_keys = {batch["file_key"] for batch in source_batches if not batch.get("incremental")}
    contexts, dropped, used = [], set(), 0
    for child in sorted((batch for batch in source_batches
                         if batch.get("fork_evidence") is not None),
                        key=lambda batch: batch["file_key"]):
        fork = child["fork_evidence"]
        if any(_is_fork_parent(batch, fork) for batch in source_batches + contexts):
            continue
        wanted = sorted((cursor for cursor in previous.values()
                         if cursor["source_alias"] == source["alias"]
                         and cursor["owner_key"] == fork["parent_key"]
                         and cursor["file_key"] in located
                         and cursor["file_key"] not in read_keys),
                        key=lambda cursor: cursor["file_key"])[:4]
        short = False
        for cursor in wanted:
            relative, enumerated = located[cursor["file_key"]]
            left = MAX_RUN_READ_BYTES - spent - used
            if enumerated["size"] > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES):
                continue                      # too large: the child stays unverified
            if enumerated["size"] > left:
                short = True
                continue
            budget = min(MAX_REREAD_BYTES, left)
            stream, parent = _read_codex_log(source, relative, config, budget)
            used += stream.bytes_read
            if stream.terminal_reason == "source_read_unavailable":
                short = True          # a parent that cannot be read leaves the child for later
                continue
            if stream.terminal_reason is not None:
                raise Unavailable(stream.terminal_reason)
            read_keys.add(cursor["file_key"])
            if stream.limit_stop:
                short = short or _codex_limit_reason(stream, budget) == "catching_up"
                continue
            if ("source_budget_exceeded" in parent["issues"]
                    or parent.get("fork_evidence") is not None):
                continue
            parent["source_alias"] = source["alias"]
            parent["file_key"] = cursor["file_key"]
            parent["cursor"] = dict(cursor)
            parent["context_only"] = True
            contexts.append(parent)
        if short:
            dropped.add(child["file_key"])
    return contexts, dropped, used


def _scan_approved_sources(config, prior_cursors, *, starts, now, fold_horizon=None,
                           agent_runs=None, stages=(), recovery=None,
                           retained=()):
    ag_cfg = config["tools"]["antigravity"]  # vendor-ok: source adapter settings
    ag_log_filename = ag_cfg.get("log_filename", "transcript.jsonl")
    ag_cache_read_field = ag_cfg.get("cache_read_field")
    ag_lead_factor = ag_cfg.get("lead_factor", ATTRIBUTION_LEAD_FACTOR)
    ag_max_bytes = ag_cfg.get("max_bytes", MAX_ATTRIBUTION_BYTES)
    ag_max_entries = ag_cfg.get("max_entries", MAX_ATTRIBUTION_ENTRIES)
    previous = {cursor["file_key"]: cursor for cursor in prior_cursors}
    declared_projects = {}
    for stage in stages:
        declared_projects.setdefault(stage["run_key"], set()).add(stage["project_alias"])
    start_rows = {row["source_alias"]: row["started_at"] for row in starts}
    had_start = set(start_rows)
    now_stamp = _start_stamp(now)
    batches, cursors, reasons = [], {}, set()
    context_batches = []          # parents read only to verify a fork; never counted
    total_entries = total_files = total_bytes = run_events = 0
    attribution_bytes = attribution_entries = 0
    horizon_day = now.astimezone(timezone.utc).date() - timedelta(days=FOLD_AFTER_DAYS)
    if fold_horizon is not None:
        horizon_day = max(horizon_day, _parse_fold_day(fold_horizon))
    recovery_since = int(datetime.combine(horizon_day, datetime.min.time(),
                                          tzinfo=timezone.utc).timestamp()) * 1_000_000_000
    aliases_seen = set()
    excluded = [source["root"] for source in config["sources"]]
    excluded.extend(project["path"] for project in config["projects"])
    for source in sorted(config["sources"], key=lambda item: item["alias"]):
        if source["alias"] in aliases_seen:
            raise Unavailable
        aliases_seen.add(source["alias"])
        start_rows.setdefault(source["alias"], now_stamp)
        started_at = _parse_start(start_rows[source["alias"]])
        started_ns = int(started_at.timestamp()) * 1_000_000_000
        conversations = {}        # each conversation's attribution, once per refresh
        if source["tool"] == "antigravity":  # vendor-ok: its own bounded walker
            # Its entries and files charge only the attribution caps, so a large
            # folder here can never fail the refresh for another source.
            files, entries, waiting = _enumerate_antigravity(
                source["root"], log_filename=ag_log_filename)
            attribution_entries += entries
            if waiting:
                reasons.add("catching_up")
        else:
            files, entries = _enumerate_jsonl(source["root"])
            total_entries += entries
            total_files += len(files)
            if total_entries > MAX_REFRESH_ENTRIES or total_files > MAX_SOURCE_FILES:
                raise Unavailable("source_budget_exceeded")
        first_batch = len(batches)
        for relative, enumerated in files:
            file_key = _digest("cursor", source["alias"], relative)
            old = previous.get(file_key)
            if enumerated is None:
                if old is not None:
                    cursors[file_key] = dict(old)
                    reasons.add("catching_up")
                continue
            if enumerated["size"] < 0:
                raise Unavailable
            unchanged = old is not None and all(
                    old[name] == enumerated[name]
                    for name in ("dev", "ino", "size", "mtime_ns", "ctime_ns"))
            replay = (recovery is not None and old is not None and old["line"] > 0
                      and old.get("event_anchor") in recovery["event_keys"]
                      and enumerated["mtime_ns"] >= recovery_since)
            if replay and not unchanged:
                # Use the ordinary updater for an append, replacement or unfinished log.
                reasons.add("retained_recovery_partial")
                replay = False
            if unchanged and not replay:
                cursors[file_key] = dict(old)
                continue
            remaining = MAX_RUN_READ_BYTES - total_bytes
            if remaining <= 0 or run_events >= MAX_RUN_EVENTS:
                reasons.add("catching_up")
                if old is not None:
                    cursors[file_key] = dict(old)
                continue
            if (old is None
                    and (source["alias"] not in had_start
                         or enumerated["mtime_ns"] < started_ns)):
                bookmark_reservation = (2 * MAX_LINE + 2
                                        + (MAX_LINE + 1 if source["tool"] == "codex"
                                           else 0))
                if remaining < bookmark_reservation:
                    reasons.add("catching_up")
                    continue
                try:
                    cursors[file_key], used = _start_bookmark(
                        source, relative, enumerated, file_key)
                except Unavailable as exc:
                    if exc.reason == "source_read_unavailable":
                        reasons.add("catching_up")       # left for the next run
                    elif source["tool"] == "antigravity":  # vendor-ok: one long line skips one log
                        reasons.add("source_too_large")  # a line over MAX_LINE: this log only
                    else:
                        raise
                    continue
                total_bytes += used
                continue
            if source["tool"] == "codex":
                appended = False
                if old is not None and not replay and old["offset"] and old["owner_key"]:
                    resume = {name: old[name] for name in ("dev", "ino", "offset", "digest")}
                    stream, batch = _read_codex_log(
                        source, relative, config, min(MAX_BATCH_BYTES, remaining),
                        resume=resume, append=True)
                    total_bytes += stream.bytes_read
                    remaining = MAX_RUN_READ_BYTES - total_bytes
                    if stream.terminal_reason is not None:
                        reasons.add("catching_up")
                        cursors[file_key] = dict(old)
                        continue
                    if (stream.resume_failure is None and batch["source_header_valid"]
                            and batch["source_owner_key"] == old["owner_key"]
                            and batch["fork_evidence"] is None
                            and "source_budget_exceeded" not in batch["issues"]):
                        appended = resumed = True
                        batch["incremental"] = True
                        cursors[file_key] = _piece_cursor(
                            source, file_key, stream, old, resumed,
                            owner_key=batch["source_owner_key"])
                        if stream.limit_stop:
                            reasons.add("catching_up")
                if not appended:
                    # An unavailable append context or copied history can still
                    # use the bounded whole-log proof.
                    if enumerated["size"] > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES):
                        reasons.add("source_too_large")
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    if enumerated["size"] > remaining:
                        reasons.add("catching_up")
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    resumed = old is not None and not replay
                    resume = None if not resumed else {
                        "dev": old["dev"], "ino": old["ino"],
                        "offset": old["offset"], "digest": old["digest"]}
                    while True:
                        budget = min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES - total_bytes)
                        stream, batch = _read_codex_log(
                            source, relative, config, budget, resume=resume)
                        total_bytes += stream.bytes_read
                        if stream.terminal_reason == "source_read_unavailable":
                            break
                        if stream.terminal_reason is not None:
                            raise Unavailable(stream.terminal_reason)
                        if stream.resume_failure in {"file_replaced", "cursor_past_end"}:
                            # Decided before any line was read: read the log afresh.
                            reasons.add("resume_failed_" + stream.resume_failure)
                            resumed, resume = False, None
                            continue
                        break
                    if stream.terminal_reason is not None:
                        reasons.add("catching_up")       # unreadable: left for the next run
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    skipped = None
                    if stream.limit_stop:
                        skipped = _codex_limit_reason(stream, budget)
                    elif "source_budget_exceeded" in batch["issues"]:
                        skipped = "source_too_large"
                    if skipped is not None:
                        reasons.add(skipped)
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    if stream.resume_failure is not None:
                        # The batch just read is a fresh read of the whole log.
                        reasons.add("resume_failed_" + stream.resume_failure)
                        resumed = False
                    if resumed:
                        batch["first_counted"] = stream.checkpoint_line + 1
                    cursors[file_key] = _piece_cursor(
                        source, file_key, stream, old, resumed, whole_log=True,
                        owner_key=batch["source_owner_key"])
            else:
                attribution = None
                if source["tool"] == "antigravity":  # vendor-ok: one search per conversation
                    conversation = relative.split("/")[1]
                    decided = conversations.get(conversation)
                    if decided is None:
                        if (attribution_bytes + ag_max_bytes > MAX_ATTRIBUTION_RUN_BYTES
                                or total_bytes + ag_max_bytes > MAX_RUN_READ_BYTES
                                or attribution_entries + ag_max_entries
                                > MAX_ATTRIBUTION_RUN_ENTRIES):
                            decided = "wait"
                        else:
                            named, unnamed, searched, listed = _conversation_project(
                                source["root"], conversation, config["projects"],
                                lead_factor=ag_lead_factor,
                                max_bytes=ag_max_bytes,
                                max_entries=ag_max_entries,
                                declared_projects=declared_projects.get(
                                    _scoped_run_key("antigravity", "conversation", conversation), ()))
                            attribution_bytes += searched
                            total_bytes += searched
                            attribution_entries += listed
                            decided = (named, unnamed)
                        conversations[conversation] = decided
                    if decided == "wait":
                        reasons.add("catching_up")       # left for the next run
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    attribution = {conversation: decided}
                resumed = old is not None and not replay
                resume = None if not resumed else {
                    "dev": old["dev"], "ino": old["ino"],
                    "offset": old["offset"], "digest": old["digest"]}
                while True:
                    stream = _iter_approved_lines(
                        source["root"], relative,
                        min(MAX_BATCH_BYTES, MAX_RUN_READ_BYTES - total_bytes),
                        piece=True, resume=resume,
                        context=source["tool"] if resume is not None and resume["offset"] else None)
                    batch = read_records(
                        source["tool"], stream, config=config,
                        source_aliases=[source["alias"]],
                        source_root=source["root"],
                        attribution=attribution,
                        cache_read_field=(ag_cache_read_field
                                          if source["tool"] == "antigravity" else None))  # vendor-ok: source adapter settings
                    total_bytes += stream.bytes_read
                    if stream.terminal_reason in {"source_read_unavailable", "source_changed"}:
                        break
                    if stream.terminal_reason is not None:
                        if source["tool"] == "antigravity":  # vendor-ok: one long line skips one log
                            break                    # skipped below, never raised
                        raise Unavailable(stream.terminal_reason)
                    if stream.resume_failure is None or source["tool"] == "antigravity":
                        break
                    reasons.add("resume_failed_" + stream.resume_failure)
                    resumed, resume = False, None
                    if total_bytes >= MAX_RUN_READ_BYTES:
                        break
                if stream.terminal_reason is not None:
                    # Unreadable: left for the next run. An antigravity log with a line
                    # over MAX_LINE is skipped, keeping its old position, so one long
                    # line there never stops the refresh for another tool.
                    reasons.add("catching_up" if stream.terminal_reason
                                in {"source_read_unavailable", "source_changed"} else "source_too_large")
                    if old is not None:
                        cursors[file_key] = dict(old)
                    continue
                if stream.resume_failure is not None:
                    reasons.add("catching_up")
                    cursors[file_key] = dict(old)
                    continue
                cursors[file_key] = _piece_cursor(
                    source, file_key, stream, old, resumed)
                if stream.limit_stop:
                    reasons.add("catching_up")
            if replay:
                replay_cursor = cursors[file_key]
                cursors[file_key] = dict(old)
                # Replays never advance a bookmark or publish a prefix from a changed file.
                if any(replay_cursor[key] != old[key] for key in
                       ("dev", "ino", "offset", "digest", "line", "size", "mtime_ns", "ctime_ns")):
                    reasons.add("retained_recovery_partial")
                    continue
                batch["replay"] = True
            elif source["tool"] == "codex" or not resumed or old["offset"] == 0:
                # These readers already admitted this file from byte zero.
                batch["can_anchor"] = True
            run_events += len(_kept_events(batch))
            batch["source_alias"] = source["alias"]
            batch["file_key"] = file_key
            batch["cursor"] = dict(cursors[file_key])
            if not resumed or source["tool"] == "antigravity":  # vendor-ok: copies keep their original time
                batch["started_at"] = started_at
            batches.append(batch)
            if agent_runs is not None and not replay:
                _gather_agent_runs(agent_runs, batch)
        if source["tool"] == "codex":
            parents, dropped, used = _read_fork_parents(
                source, config, files, previous, batches[first_batch:],
                total_bytes)
            total_bytes += used
            context_batches.extend(parents)
            if dropped:
                # A child is never counted unverified for lack of budget.
                reasons.add("catching_up")
                batches[first_batch:] = [
                    batch for batch in batches[first_batch:]
                    if batch["file_key"] not in dropped]
                for file_key in dropped:
                    if file_key in previous:
                        cursors[file_key] = dict(previous[file_key])
                    else:
                        del cursors[file_key]
    for batch in batches:
        reasons.update(batch["issues"])
    verified_forks, fork_conflicts = _verify_copied_forks(batches + context_batches)
    verified_lineages = {
        _digest("codex-lineage", proof["child_key"])
        for proof in verified_forks
    }
    if any(
        batch.get("fork_evidence") is not None
        and _digest("codex-lineage", batch["fork_evidence"]["child_key"])
        not in verified_lineages | fork_conflicts
        for batch in batches
    ):
        reasons.add("fork_parent_unavailable")
    for batch in batches:
        fork = batch.get("fork_evidence")
        if fork is None:
            continue
        lineage_key = _digest("codex-lineage", fork["child_key"])
        if lineage_key in verified_lineages:
            continue
        child_event_keys = {item["event_key"] for item in fork["child_sequence"]}
        for event in batch.get("events", []):
            if event["event_key"] in child_event_keys:
                event["ownership"] = "unknown"
                event["session_digest"] = None
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["lineage_key"] = None
                event["run_key"] = None
                event["run_scope"] = None
                event["delegation"] = None
                event["run_kind"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"])
                                          | {"conflicting_binding"})
    claude_aliases = {source["alias"] for source in config["sources"] if source["tool"] == "claude"}
    retained_delegations = _attach_delegations(batches + context_batches, retained, claude_aliases)
    for batch in batches:
        # Counting is decided only now, after every fork was verified on whole batches.
        kept = _kept_events(batch)
        if "started_at" in batch:
            kept = [event for event in kept
                    if _counts_after_start(event, batch["started_at"], horizon_day)]
        if batch.get("can_anchor") and kept:
            # Keep the latest known retained event as proof that recovery may reopen this file.
            key = max(kept, key=lambda row: row["observed_at"] or "")["event_key"]
            cursors[batch["file_key"]]["event_anchor"] = key
        batch["events"] = kept
    incoming = _merge_event_batches(chain(
        (batch for batch in batches if not batch.get("replay")),
        ({"events": retained_delegations},)))
    if recovery is not None:
        recovery["events"] = _merge_event_batches(
            {"events": [row for row in batch["events"] if row["event_key"] in recovery["event_keys"]]}
            for batch in batches if batch.get("replay"))
    if len(incoming) > MAX_RUN_EVENTS + MAX_NORMALIZED_EVENTS:
        raise Unavailable
    return (incoming, sorted(cursors.values(), key=lambda item: item["file_key"]),
            reasons, verified_forks, fork_conflicts,
            [{"source_alias": alias, "started_at": start_rows[alias]}
             for alias in sorted(start_rows)])


def _refresh_ledger(home, *, report_current_directory=None, recover_recent=False):
    """Run one explicit refresh, optionally returning fresh usage bytes in memory.

    The Meter writes nothing into a project: the report is built from the ledger.
    """
    area = token = None
    try:
        config = load_config(Path(home) / ".cairn" / "meter.json")
        if config is None:
            return {"status": "disabled", "reason": "config_missing"}
        if not config["enabled"]:
            return {"status": "disabled", "reason": "disabled"}
        models, models_status = load_project_models(config)
        report_project = (_current_report_project(config, report_current_directory)
                          if report_current_directory is not None else None)
        area = _meter_area(home)
        token = _take_lock(area)
        ledger_path = area / LEDGER_NAME
        old_raw = (_read_limited(ledger_path, MAX_LEDGER_BYTES, "ledger_invalid")
                   if ledger_path.exists() else None)
        now = _now_utc()
        old_raw = _set_aside_old_ledger(area, ledger_path, old_raw, now)
        prior = _load_ledger(old_raw, now)
        (incoming_stages, project_remotes, capture_status,
         stage_skipped_by_alias) = _capture_all_stages(config)
        old_remotes = {row["alias"]: row["remote"] for row in prior["project_remotes"]}
        new_remotes = {row["alias"]: row["remote"] for row in project_remotes}
        changed_remotes = {alias for alias in old_remotes if old_remotes[alias] != new_remotes.get(alias)}
        scan_stages = _merge_stage_history(prior["stages"], incoming_stages, set(new_remotes), changed_remotes)
        recovery = None
        if recover_recent:
            recovery = {"event_keys": {row["event_key"] for row in prior["events"]}}
        runs = {"transcripts": set(), "summaries": set(), "unclassified": 0}
        (incoming_events, cursors, scan_reasons, verified_forks, fork_conflicts,
         starts) = _scan_approved_sources(
            config, prior["cursors"], starts=prior["starts"], now=now,
            fold_horizon=prior["fold_horizon"], agent_runs=runs,
            stages=scan_stages, recovery=recovery, retained=prior["events"])
        if recovery is not None:
            prior, incomplete = _recover_retained(prior, recovery, scan_stages, changed_remotes)
            if incomplete:
                scan_reasons.add("retained_recovery_partial")
        elif "retained_recovery_partial" in prior["coverage"]["reasons"]:
            scan_reasons.add("retained_recovery_partial")
        candidate = _new_ledger(prior, config, incoming_events, cursors,
                                incoming_stages, project_remotes,
                                capture_status, scan_reasons, verified_forks,
                                fork_conflicts, starts=starts, now=now, agent_runs=runs,
                                models=models,
                                stage_skipped_lines=stage_skipped_by_alias,
                                models_status=models_status)
        result = _atomic_replace_ledger(area, candidate)
        current_aggregate = None
        for project in sorted(config["projects"], key=lambda item: item["alias"]):
            _check_project_remote(project, candidate)
            if report_project is not None and project["alias"] == report_project["alias"]:
                current_aggregate = _project_export_bytes(candidate, config,
                                                          project["alias"],
                                                          _models_for(models, project["alias"]))
        partial_reason = next((name for name in ("catching_up", "source_too_large",
                                                 "retained_recovery_partial")
                               if name in candidate["coverage"]["reasons"]
                               and (name != "retained_recovery_partial" or recover_recent)), None)
        output = {"status": "partial" if partial_reason else result,
                  "reason": partial_reason or "none", "events": len(candidate["events"]),
                  "stages": len(candidate["stages"]), "coverage": "unknown"}
        if report_current_directory is not None:
            output["current_project_aggregate"] = current_aggregate
            if config.get("requested_accounts"):
                output["requested_accounts_ignored"] = True
        return output
    except Unavailable as exc:
        return {"status": "unavailable", "reason": exc.reason,
                "coverage": "unknown"}
    except (OSError, ValueError, TypeError, OverflowError, KeyError):
        return {"status": "unavailable", "reason": "ledger_unavailable",
                "coverage": "unknown"}
    finally:
        if token is not None:
            _release_lock(area, token)


def reconcile_checkpoints(checkpoints, *, baseline):
    """Calculate one counter's deltas after a separately established baseline.

    The caller must establish source identity, ordering, lineage and completeness;
    this arithmetic alone proves none of them. Unknown or invalid inputs cannot
    produce a partial total. This function does not read or persist any data.
    """
    if not isinstance(checkpoints, (list, tuple)) or not checkpoints:
        return None
    try:
        previous = _counter(baseline)
        deltas = []
        for checkpoint in checkpoints:
            current = _counter(checkpoint)
            if current < previous:
                return None
            deltas.append(current - previous)
            previous = current
    except ValueError:
        return None
    return {"deltas": deltas, "total": sum(deltas), "last_checkpoint": previous}


def _codex_usage(data):  # vendor-ok: normalize the supported input protocol
    raw = {key: _counter(data[key]) for key in (
        "input_tokens", "cached_input_tokens", "output_tokens",
        "reasoning_output_tokens", "total_tokens",
    )}
    if (raw["cached_input_tokens"] > raw["input_tokens"]
            or raw["reasoning_output_tokens"] > raw["output_tokens"]
            or raw["total_tokens"] != raw["input_tokens"] + raw["output_tokens"]):
        raise ValueError
    # Absence is not a measured zero, even though the producer defaults it.
    if "cache_write_input_tokens" in data:
        write = _counter(data["cache_write_input_tokens"])
        if write != 0:
            # Its inclusion in input is not established by the pinned type alone.
            raise ValueError
    else:
        write = None
    return {
        "fresh_input": raw["input_tokens"] - raw["cached_input_tokens"],
        "cache_read": raw["cached_input_tokens"],
        "cache_write": None if write is None else 0,
        "output": raw["output_tokens"],
    }


def _codex_header(payload):  # vendor-ok: validate the supported input protocol
    thread = _codex_uuid(payload["id"])
    session_value = payload["session_id"] if "session_id" in payload else thread
    session = _codex_uuid(session_value)
    attached = payload.get("attached_thread", False)
    if type(attached) is not bool or attached:
        raise ValueError
    fork_fields = ("forked_from_id", "parent_thread_id")
    forked = any(payload.get(field) is not None for field in fork_fields)
    if any(payload.get(field) is not None for field in (
            "forked_from_ordinal_exclusive", "history_base",
            "subagent_history_start_ordinal")):
        raise ValueError
    if forked:
        parent = _codex_uuid(payload["parent_thread_id"])
        if session != parent or thread == parent or payload.get("thread_source") != "subagent":
            raise ValueError
        source = payload.get("source")
        if not isinstance(source, dict) or set(source) != {"subagent"}:
            raise ValueError
        subagent = source["subagent"]
        if not isinstance(subagent, dict) or set(subagent) != {"thread_spawn"}:
            raise ValueError
        spawn = subagent["thread_spawn"]
        expected_spawn = {"parent_thread_id": parent, "depth": 1}
        mode = payload.get("history_mode")
        if mode == "paginated" and payload.get("forked_from_id") is None:
            if (not isinstance(spawn, dict)
                    or type(spawn.get("depth")) is not int or spawn["depth"] != 1
                    or _codex_uuid(spawn.get("parent_thread_id")) != parent):
                raise ValueError
            kind = "paginated_subagent"
        elif (mode == "legacy" and _codex_uuid(payload["forked_from_id"]) == parent
              and spawn == expected_spawn):
            kind = "copied_legacy_subagent"
        else:
            raise ValueError
        return (thread, session), {
            "kind": kind, "child": thread, "parent": parent,
            "session": session,
        }
    if (payload["source"] not in {"cli", "vscode", "exec", "mcp"}
            or payload.get("thread_source") not in {None, "user"}
            or payload.get("history_mode") not in {"legacy", "paginated"}):
        raise ValueError
    return (thread, session), None


def _codex_header_key(owner, payload):
    """Hash only the stable validated owner-protocol fields for copied-header comparison."""
    source = payload["source"]
    if payload.get("history_mode") == "paginated" and payload.get("thread_source") == "subagent":
        source = {"subagent": {"thread_spawn": {"parent_thread_id": owner[1], "depth": 1}}}
    return _digest("codex-header", owner[0], owner[1], source,
                   payload.get("thread_source"),
                   payload.get("history_mode"),
                   payload.get("attached_thread", False),
                   payload.get("forked_from_id"),
                   payload.get("parent_thread_id"))


def _codex_project_for(cwd, source_alias, projects, workdir_maps):
    """Return the project whose path is `cwd`, else the one mapped from `(source_alias, cwd)`.

    The label is compared as text only; the pair, not the label, is the key.
    """
    if cwd is None:
        return None
    matches = [item for item in projects if item.get("path") == cwd]
    if not matches and source_alias is not None:
        names = {entry["project"] for entry in workdir_maps
                 if entry["source"] == source_alias and entry["workdir"] == cwd}
        matches = [item for item in projects if item.get("alias") in names]
    return matches[0] if len(matches) == 1 else None


def _codex_context(payload, owner, source_alias=None, workdir_maps=()):  # vendor-ok: validate the supported input protocol
    turn = _text(payload["turn_id"])
    root_value = payload.get("root_turn_id")
    root = turn if root_value is None else _text(root_value)
    cwd = payload.get("cwd")
    if cwd is not None:
        cwd = _text(cwd)
        if os.name == "nt":
            try:
                _windows_absolute_parts(cwd)
            except Unavailable:
                raise ValueError from None
        elif (not cwd.startswith("/")
              or any(part in {".", ".."} for part in cwd.split("/"))):
            mapped = any(entry["source"] == source_alias and entry["workdir"] == cwd
                         for entry in workdir_maps)
            if not mapped:
                raise ValueError
    model = payload.get("model")
    if model is not None:
        model = _safe_alias(model)
    return {"turn": turn, "root": root, "cwd": cwd, "model": model,
            "owner": owner}


def _project_for_folder(cwd, projects):
    """Return the one configured project whose path holds `cwd` as text, or None.

    The folder is never opened, linked or resolved; it is compared as text.
    """
    if not isinstance(cwd, str):
        return None
    try:
        cwd = _text(cwd)
    except ValueError:
        return None
    if os.name == "nt":
        try:
            _windows_absolute_parts(cwd)
        except Unavailable:
            return None
        sep = "\\"
    else:
        if not cwd.startswith("/") or any(part in {".", ".."} for part in cwd.split("/")):
            return None
        sep = "/"
    containing = []
    for project in projects:
        path = project.get("path")
        if not isinstance(path, str):
            continue
        if cwd == path:
            containing.append(project)
            continue
        prefix = path if path.endswith(sep) else path + sep
        if cwd.startswith(prefix):
            rest = cwd[len(prefix):]
            if rest and all(rest.split(sep)):
                containing.append(project)
    return containing[0] if len(containing) == 1 else None


def _codex_identity(payload):  # vendor-ok: extract the supported input protocol
    thread = _codex_uuid(payload["thread_id"])
    session = _codex_uuid(payload["session_id"])
    turn = _text(payload["turn_id"])
    root = _text(payload["root_turn_id"])
    response = _text(payload["response_id"])
    return thread, session, turn, root, response


def _codex_direct(payload):  # vendor-ok: extract the supported input protocol
    thread, session, turn, root, response = _codex_identity(payload)
    kinds = _codex_usage(payload["usage"])
    return thread, session, turn, root, response, kinds


def _claude_usage(data):  # vendor-ok: normalize the supported input protocol
    kinds = {out: _counter(data[key]) for out, key in (
        ("fresh_input", "input_tokens"), ("output", "output_tokens"),
        ("cache_write", "cache_creation_input_tokens"),
        ("cache_read", "cache_read_input_tokens"),
    )}
    _claude_cache_ttl(data, kinds["cache_write"])
    return kinds


def _antigravity_usage(record, *, cache_read_field=None):  # vendor-ok: normalize the supported input protocol
    """The kinds of one antigravity token record, or None when it holds neither token field.

    One field, or a number that is not a non-negative whole number (a boolean
    included), raises ValueError. Both cache kinds stay unknown (None) unless a
    configured `cache_read_field` is present on the record.
    """
    names = ("input_tokens", "output_tokens")
    present = [name in record for name in names]
    if not any(present):
        return None
    if not all(present):
        raise ValueError
    kinds = _unknown_kinds()
    kinds["fresh_input"] = _counter(record["input_tokens"])
    kinds["output"] = _counter(record["output_tokens"])
    if cache_read_field is not None and cache_read_field in record:
        kinds["cache_read"] = _counter(record[cache_read_field])
    return kinds


def _antigravity_conversation_id(conversation, lines):  # vendor-ok: the conversation a log belongs to
    """The canonical conversation id of a batch, or None when there is no usable one.

    The `conversation` keyword (synthetic lines) wins; otherwise the id is the
    second part of the stream's relative path (`brain/<id>/...`).
    """
    value = conversation
    if value is None:
        relative = getattr(lines, "relative", None)
        if isinstance(relative, str):
            parts = PurePosixPath(relative).parts
            value = parts[1] if len(parts) >= 2 else None
    try:
        return _codex_uuid(value)
    except (ValueError, TypeError):
        return None


def _antigravity_attribution(entry):  # vendor-ok: one conversation's attribution
    """A conversation's attribution, `(project alias, None)` or `(None, reason)`; else ValueError."""
    if not isinstance(entry, tuple) or len(entry) != 2:
        raise ValueError
    alias, reason = entry
    if (alias is None) == (reason is None):
        raise ValueError
    if alias is not None:
        _safe_alias(alias)
    elif not isinstance(reason, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", reason):
        raise ValueError
    return alias, reason


def _claude_cache_ttl(data, cache_write=None):  # vendor-ok: retain supported input protocol detail
    if "cache_creation" not in data:
        return {"five_minute": None, "one_hour": None}
    ttl = data["cache_creation"]
    if (not isinstance(ttl, dict)
            or set(ttl) != {"ephemeral_5m_input_tokens", "ephemeral_1h_input_tokens"}):
        raise ValueError
    five = _counter(ttl["ephemeral_5m_input_tokens"])
    hour = _counter(ttl["ephemeral_1h_input_tokens"])
    if cache_write is not None and five + hour != cache_write:
        raise ValueError
    return {"five_minute": five, "one_hour": hour}


def _short_session_digest(raw_id):
    """Match the existing intent session digest without importing its writer."""
    if not isinstance(raw_id, str) or not raw_id.strip():
        return None
    return hashlib.sha256(raw_id.strip().encode("utf-8")).hexdigest()[:8]


def _event_record(*, tool, event_key, aliases, thread, session=None, turn=None,
                  root=None, timestamp=None, time_known=False, kinds=None,
                  project_alias=None, project_state="unknown", ownership="unknown",
                  model=None, model_provenance="unknown", effective_model=None,
                  cache_write_ttl=None, session_digest=None, reasons=(),
                  run_key=None, run_kind="unknown", run_scope=None):
    reason_set = set(reasons)
    if ("conflicting_binding" in reason_set or run_key is None
            or run_kind not in {"session", "subagent"}):
        resolved_run_key = None
        resolved_run_kind = "unknown"
    else:
        resolved_run_key = run_key
        resolved_run_kind = run_kind
    return {
        "event_key": event_key,
        "source_aliases": sorted(set(aliases)),
        "thread_key": _digest(tool, thread) if thread else None,
        "session_digest": session_digest,
        "session_key": _digest(tool, session) if session else None,
        "turn_key": _digest(tool, thread, turn) if thread and turn else None,
        "root_turn_key": _digest(tool, session, root) if session and root else None,
        "run_key": resolved_run_key,
        "run_kind": resolved_run_kind,
        "run_scope": run_scope if resolved_run_key is not None else None,
        "delegation": None,
        "observed_at": timestamp,
        "time_coverage": "known" if time_known else "unknown",
        "kinds": dict(kinds) if kinds is not None else _unknown_kinds(),
        "cache_write_ttl": (dict(cache_write_ttl) if cache_write_ttl is not None
                            else {"five_minute": None, "one_hour": None}),
        "project_alias": project_alias,
        "project_association": project_state,
        "ownership": ownership,
        "model": model,
        "model_provenance": model_provenance,
        "effective_model": effective_model,
        "account": None,
        "lineage_key": None,
        "reasons": sorted(reason_set),
    }


def _merge_normalized_event(existing, incoming):
    """Merge copied responses without choosing between conflicts."""
    existing["source_aliases"] = sorted(set(existing["source_aliases"])
                                        | set(incoming["source_aliases"]))
    existing["reasons"] = sorted(set(existing["reasons"]) | set(incoming["reasons"]))
    if (existing["kinds"] != incoming["kinds"]
            or existing["cache_write_ttl"] != incoming["cache_write_ttl"]):
        existing["kinds"] = _unknown_kinds()
        existing["cache_write_ttl"] = {"five_minute": None, "one_hour": None}
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_usage"})
    binding_fields = ("thread_key", "session_digest", "session_key", "turn_key", "root_turn_key",
                      "run_key", "run_kind", "run_scope", "project_alias", "project_association",
                      "ownership", "model", "model_provenance", "effective_model")
    if any(existing[field] != incoming[field] for field in binding_fields):
        existing["thread_key"] = None
        existing["session_key"] = None
        existing["session_digest"] = None
        existing["turn_key"] = None
        existing["root_turn_key"] = None
        existing["run_key"] = None
        existing["run_scope"] = None
        existing["delegation"] = None
        existing["run_kind"] = "unknown"
        existing["project_alias"] = None
        existing["project_association"] = "unknown"
        existing["ownership"] = "unknown"
        existing["model"] = None
        existing["model_provenance"] = "unknown"
        existing["effective_model"] = None
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_binding"})
    elif existing["lineage_key"] is None:
        existing["lineage_key"] = incoming["lineage_key"]
    elif (incoming["lineage_key"] is not None
          and existing["lineage_key"] != incoming["lineage_key"]):
        existing["run_key"] = None
        existing["run_scope"] = None
        existing["delegation"] = None
        existing["run_kind"] = "unknown"
        existing["reasons"] = sorted(set(existing["reasons"]) | {"conflicting_binding"})
    if existing["observed_at"] != incoming["observed_at"]:
        existing["observed_at"] = None
        existing["time_coverage"] = "unknown"
        existing["reasons"] = sorted(set(existing["reasons"]) | {"ambiguous_time"})
    reasons = set(existing["reasons"])
    if "conflicting_binding" not in reasons:
        _merge_delegation(existing, incoming, reasons)
    existing["reasons"] = sorted(reasons)


def _merge_event_batches(batches):
    """Deduplicate normalized events across files; never reconcile private history."""
    merged = {}
    for batch in batches:
        for event in batch.get("events", ()):
            if not isinstance(event, dict) or set(event) != _LEDGER_EVENT_FIELDS:
                raise ValueError("unsupported normalized event")
            key = event["event_key"]
            if key not in merged:
                merged[key] = {name: (value.copy() if isinstance(value, (dict, list)) else value)
                               for name, value in event.items()}
            else:
                _merge_normalized_event(merged[key], event)
    return list(merged.values())


def _usage_values(record):
    """Return every value stored under a `usage` key inside the record.

    Walks without recursion: a list is used as a stack over dict values and
    list items, so a deeply nested record cannot exhaust the call stack.
    """
    found = []
    pending = [record]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            if "usage" in item:
                found.append(item["usage"])
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return found


def _summary_shape(value):
    if not isinstance(value, dict) or set(value) != _SUMMARY_FIELDS:
        return False
    try:
        for name in _SUMMARY_FIELDS:
            _counter(value[name])
    except ValueError:
        return False
    return True


def _summary_run(record):
    """Return the digest of the run a finished sub-agent's summary names.

    None when the record's usage values are not the summary shape. "" when the
    frame names no run, or more than one. The id is read only inside the frame.
    """
    values = _usage_values(record)
    if not values or not all(_summary_shape(value) for value in values):
        return None
    found = set()
    pending = [record]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str):
            for match in _SUMMARY_FRAME.finditer(item):
                found.add(match.group(1))
                if len(found) > 1:
                    return ""
    if len(found) != 1:
        return ""
    return _digest("agent-id", next(iter(found)))


def _claude_delegation(record, projects, launch_requests, results):
    """Recognize a native Agent tool request and its matching successful result."""
    if record.get("isSidechain") is True or record.get("type") not in {"assistant", "user"}:
        return
    project = _project_for_folder(record.get("cwd"), projects)
    message = record.get("message")
    entries = message.get("content") if isinstance(message, dict) else None
    if project is None or not isinstance(entries, list):
        return
    session = _text(record["sessionId"])
    parent = _scoped_run_key("claude", "session", session)
    for item in entries:
        if not isinstance(item, dict):
            continue
        if (record["type"] == "assistant" and item.get("type") == "tool_use"
                and item.get("name") in {"Agent", "Task"}):
            request = (parent, _text(item["id"]))
            proof = (_text(record["uuid"]), project["alias"], _utc_stamp(record["timestamp"]))
            launch_requests.setdefault(request, set()).add(proof)
        result = record.get("toolUseResult")
        if (record["type"] == "user" and item.get("type") == "tool_result"
                and item.get("is_error", False) is False and isinstance(result, dict)
                and "agentId" in result):
            request = (parent, _text(item["tool_use_id"]))
            matches = launch_requests.get(request, ())
            if len(matches) != 1:
                continue
            (source_id, alias, started), = matches
            if (record.get("sourceToolAssistantUUID") == source_id and alias == project["alias"]
                    and _parse_utc_instant(_utc_stamp(record["timestamp"])) >= _parse_utc_instant(started)):
                child = _scoped_run_key("claude", "agent", result["agentId"], session)
                if child is not None and parent is not None:
                    results.setdefault(request, set()).add((child, parent, source_id, alias, started))


def _codex_delegation(record, owner, contexts, projects, creation_remote,
                      source_alias=None, workdir_maps=()):
    """Accept a provider spawn only in its own parent thread and turn context."""
    payload = record["payload"]
    parent = _codex_uuid(payload["sender_thread_id"])
    child = _codex_uuid(payload["new_agent_thread_id"])
    turn = _text(payload["turn_id"])
    entry = contexts.get((owner, turn))
    if child == parent or owner != (parent, parent) or not entry or entry[1]["root"] != turn:
        return None
    match = _codex_project_for(entry[1].get("cwd"), source_alias, projects, workdir_maps)
    if match is not None and (creation_remote is None or creation_remote == match["remote"]):
        proof = (_scoped_run_key("codex", "thread", child),
                 _scoped_run_key("codex", "thread", parent),
                 match["alias"], _utc_stamp(record["timestamp"]))
        return proof, (owner, turn)
    return None


def _attach_delegations(batches, retained, claude_aliases):
    """Join agreeing native parent and child records in the same approved source."""
    candidates = {}
    claude_proofs = {}
    claude_conflicts = set()
    for batch in batches:
        for child, parent, project, started in batch.get("native_spawns", ()):
            alias = batch["source_alias"]
            candidates.setdefault((alias, child), set()).add((parent, project, started))
            if batch["tool"] == "claude":
                claude_proofs.setdefault((alias, child, project), set()).add((parent, started))

    children = []
    for row in retained:
        if (row["ownership"] != "proven" or row["run_kind"] != "subagent"
                or row["project_alias"] is None or row["run_scope"] is None):
            continue
        aliases = claude_aliases.intersection(row["source_aliases"])
        if not aliases:
            continue
        children.append(row)
        for alias in aliases:
            key = (alias, row["run_scope"], row["project_alias"])
            if "delegation_conflict" in row["reasons"]:
                claude_conflicts.add(key)
            link = row["delegation"]
            if link is not None:
                claude_proofs.setdefault(key, set()).add((link["parent_scope"], link["started_at"]))

    def verified_claude_link(row, aliases):
        keys = [(alias, row["run_scope"], row["project_alias"]) for alias in aliases]
        found = set().union(*(claude_proofs.get(key, ()) for key in keys))
        if len(found) > 1 or any(key in claude_conflicts for key in keys):
            return None, True
        if found and row["observed_at"] is not None:
            (parent, started), = found
            if _parse_utc_instant(row["observed_at"]) >= _parse_utc_instant(started):
                return {"parent_scope": parent, "started_at": started}, False
        return None, False

    for batch in batches:
        parents = batch.get("native_parents", {})
        alias = batch["source_alias"]
        for row in batch.get("events", ()):
            child = row.get("run_scope")
            if child not in parents or row["ownership"] != "proven":
                continue
            if batch["tool"] == "claude":
                link, conflict = verified_claude_link(row, (alias,))
                if conflict:
                    row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
                elif link is not None and link["parent_scope"] == parents[child]:
                    row["delegation"] = link
                continue
            found = candidates.get((alias, child), ())
            if len(found) != 1:
                continue
            (parent, project, started), = found
            if parents[child] == parent and row["project_alias"] == project:
                row["delegation"] = {"parent_scope": parent, "started_at": started}
    revisions = []
    for row in children:
        link, conflict = verified_claude_link(row, claude_aliases.intersection(row["source_aliases"]))
        if conflict and "delegation_conflict" not in row["reasons"]:
            revisions.append({**row, "delegation": None,
                              "reasons": sorted(set(row["reasons"]) | {"delegation_conflict"})})
        elif link is not None and row["delegation"] != link:
            revisions.append({**row, "delegation": link})
    return revisions


def _resumed_metadata(tool, stream):
    """Replay bounded provider metadata in memory, without counting its usage."""
    header = [stream.resume_header] if stream.resume_header else []
    if tool == "antigravity":
        return header
    kinds = {"session_meta", "turn_context", "event_msg"} if tool == "codex" else {"assistant", "user"}
    for raw in stream.resume_window.splitlines(keepends=True):
        if not any(f'"{kind}"'.encode("ascii") in raw for kind in kinds):
            continue
        try:
            record = json.loads(raw.decode("utf-8"), object_pairs_hook=_object,
                                parse_constant=_constant)
        except (ValueError, UnicodeError, RecursionError):
            continue
        if not isinstance(record, dict) or record.get("type") not in kinds:
            continue
        if tool == "codex" and record.get("type") == "event_msg":
            payload = record.get("payload")
            if not isinstance(payload, dict) or payload.get("type") != "collab_agent_spawn_end":
                continue
        if raw.endswith(b"\n"):
            header.append(raw)
    return header


def read_records(tool, lines, *, config=None, source_aliases=(), source_root=None,
                 conversation=None, attribution=None, cache_read_field=None):
    """Normalize a bounded source batch without exposing raw IDs or paths.

    `lines` may be synthetic bytes or an exhausted `_ApprovedLineStream`. Any
    terminal reader failure invalidates the entire batch. This normalizer is not
    a collector or a ledger input while global coverage remains unknown.

    The last two keywords serve the antigravity reader only. `conversation` is
    the id of the conversation synthetic lines belong to (a stream's id is the
    second part of its relative path). `attribution` maps a conversation id to
    a pair, the project alias its saved files name (or None) and the reason it
    names none; without it, or without the conversation in it, no reply is read.
    """
    if tool not in TOOLS:
        raise ValueError("unsupported source")
    issues, contexts, candidates = set(), {}, []
    agent_transcripts, agent_summaries, agent_unclassified = set(), set(), 0
    native_spawns, native_parents, claude_requests = set(), {}, {}
    codex_spawns, claude_results = set(), {}
    config_supplied = config is not None

    def verify_project(project, excluded_roots):
        # The project's remote is the one the user wrote in the consent file.
        return project["remote"], None
    owner = None
    active_owner = None
    source_header_key = None
    parent_header_key = None
    fork_metadata = None
    native_parent = None
    fork_marker = None
    fork_parent_header = False
    fork_invalid = False
    line_ordinal = 0
    checkpoint_sequence = []
    direct_record_count = 0
    owner_conflict = False
    header_eligible = True
    creation_remote = None
    creation_remote_conflict = False
    aliases = []
    source_root_approved = False
    projects = []
    source_alias = None
    workdir_maps = ()
    verified_projects = {}
    excluded_roots = []
    if config is not None:
        try:
            config = validate_config_bytes(json.dumps(config, allow_nan=False).encode("utf-8"))
        except (TypeError, ValueError, UnicodeError, Unavailable, RecursionError,
                OverflowError):
            config = None
            issues.add("invalid_record")
    if config_supplied and config is None:
        return {"schema": READER_VERSION, "tool": tool, "events": [],
                "coverage": "unknown", "identity_coverage": "unknown",
                "ownership_coverage": "unknown", "issues": ["invalid_record"],
                "agent_runs": _empty_agent_runs()}
    if isinstance(config, dict) and not config["enabled"]:
        return {"schema": READER_VERSION, "tool": tool, "events": [],
                "coverage": "unknown", "identity_coverage": "unknown",
                "ownership_coverage": "unknown", "issues": ["disabled"],
                "agent_runs": _empty_agent_runs()}
    if isinstance(config, dict) and isinstance(source_aliases, (list, tuple, set)):
        if any(not isinstance(alias, str) for alias in source_aliases):
            source_aliases = ()
            issues.add("invalid_record")
        sources = [source for source in config.get("sources", [])
                   if isinstance(source, dict) and source.get("tool") == tool]
        input_root = source_root
        if input_root is None and isinstance(lines, _ApprovedLineStream):
            input_root = lines.root
        try:
            input_root = str(Path(os.path.abspath(input_root))) if input_root is not None else None
        except (TypeError, ValueError, OSError):
            input_root = None
        root_aliases = {source.get("alias") for source in sources
                        if input_root is not None and source.get("root") == input_root}
        source_root_approved = bool(root_aliases)
        aliases = sorted((set(source_aliases) & root_aliases) if source_aliases
                         else root_aliases)
        projects = [project for project in config.get("projects", [])
                    if isinstance(project, dict)]
        source_alias = aliases[0] if len(aliases) == 1 else None
        workdir_maps = config.get("workdir_maps", ())
        excluded_roots = [source.get("root") for source in config.get("sources", [])
                          if isinstance(source, dict)]
        excluded_roots.extend(project.get("path") for project in projects)
    elif config is not None:
        issues.add("invalid_record")

    antigravity_id = (_antigravity_conversation_id(conversation, lines)
                      if tool == "antigravity" else None)  # vendor-ok: one id per log
    kind = None
    ag_parent = ag_started = ag_model = None  # vendor-ok: a delegated run names its parent in its first message
    stream = lines if isinstance(lines, _ApprovedLineStream) else None
    prefix_size = 0
    if stream is not None and stream.context:
        body = iter(stream)
        first = next(body, None)
        prefix = _resumed_metadata(tool, stream) if stream.resume_failure is None else []
        prefix_size = len(prefix)
        lines = chain(prefix, () if first is None else (first,), body)
    for line in lines:
        kind = None
        line_ordinal += 1
        try:
            if not isinstance(line, bytes) or len(line) > MAX_LINE or not line.endswith(b"\n"):
                raise ValueError
            record = json.loads(line.decode("utf-8"), object_pairs_hook=_object,
                                parse_constant=_constant)
            if not isinstance(record, dict):
                raise ValueError
            kind = record.get("type")
            if tool == "claude" and source_root_approved:
                try:
                    _claude_delegation(record, projects, claude_requests, claude_results)
                except (KeyError, TypeError, ValueError, OverflowError):
                    issues.add("delegation_proof_unavailable")
            if line_ordinal <= prefix_size and tool == "claude":
                continue
            if tool == "antigravity":  # vendor-ok: producer token-record shape
                if line_ordinal == 1 and antigravity_id is not None:
                    found = re.search(r"\[Message\][^\n]*? sender=([0-9A-Fa-f-]{36})",
                                      record.get("content") if isinstance(record.get("content"), str) else "")
                    try:
                        parent = _codex_uuid(found.group(1)) if found else None
                        ag_started = _utc_stamp(record.get("created_at"))
                    except (ValueError, TypeError, OverflowError):
                        parent = None
                    ag_parent = _scoped_run_key("antigravity", "conversation", parent) \
                        if parent not in (None, antigravity_id) else None
                if line_ordinal <= prefix_size:
                    continue
                # A reply is a complete token record with a zone-aware time; a
                # line with neither token field is skipped (a `usage` key shows
                # a changed format); anything half-formed is closed and uncounted.
                try:
                    kinds = _antigravity_usage(
                        record, cache_read_field=cache_read_field)
                    if kinds is not None:
                        timestamp = _timestamp(record.get("created_at"))
                        if "model" in record:
                            record_model = _safe_alias(record["model"])
                            model_provenance = "usage_record"
                            effective_model = record_model
                            ag_model = record_model
                        else:
                            # no model on the record: price it as the conversation's latest named model
                            record_model = ag_model
                            model_provenance = "unknown" if ag_model is None else "selected_context"
                            effective_model = None
                except (ValueError, TypeError, OverflowError):
                    issues.add("invalid_record")
                    continue
                if kinds is None:
                    if _usage_values(record):
                        issues.add("unsupported_usage_contract")
                    continue
                if antigravity_id is None:
                    issues.add("invalid_record")
                    continue
                if any(name in record and record[name] != antigravity_id
                       for name in ("conversationId", "conversation_id")):
                    issues.add("conflicting_binding")
                    continue
                try:
                    folder_alias, folder_reason = _antigravity_attribution(
                        attribution.get(antigravity_id)
                        if isinstance(attribution, dict) else None)
                except ValueError:
                    issues.add("invalid_record")
                    continue
                reasons = set()
                bound = None
                # The same instant in two spellings (`Z` or an offset) is one reply.
                instant = datetime.fromisoformat(timestamp).astimezone(
                    timezone.utc).isoformat()
                event_key = _digest(tool, antigravity_id, instant,
                                    kinds["fresh_input"], kinds["output"])
                if folder_alias is None:
                    reasons.add(folder_reason)
                else:
                    folder_project = next(
                        (item for item in projects if item.get("alias") == folder_alias),
                        None) if source_root_approved else None
                    if folder_project is None:
                        reasons.add("project_path_unapproved")
                    else:
                        cache_key = (folder_project.get("alias"), folder_project.get("path"))
                        if cache_key not in verified_projects:
                            verified_projects[cache_key] = verify_project(folder_project,
                                                                          excluded_roots)
                        current_remote, remote_reason = verified_projects[cache_key]
                        if remote_reason is None:
                            bound = folder_project
                        else:
                            reasons.add(remote_reason)
                ag_run_key = _run_key_from_raw(antigravity_id)
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases,
                    thread=antigravity_id, session=antigravity_id,
                    session_digest=_short_session_digest(antigravity_id),
                    timestamp=timestamp, time_known=True, kinds=kinds,
                    reasons=reasons,
                    model=record_model,
                    model_provenance=model_provenance,
                    effective_model=effective_model,
                    project_alias=bound["alias"] if bound else None,
                    project_state="current_local_verified" if bound else "unknown",
                    ownership="proven" if bound else "unknown",
                    run_key=ag_run_key,
                    run_kind=("unknown" if ag_run_key is None
                              else "subagent" if ag_parent is not None else "session"),
                    run_scope=_scoped_run_key("antigravity", "conversation", antigravity_id))
                if ag_parent is not None and candidate["run_scope"] is not None:
                    candidate["delegation"] = {"parent_scope": ag_parent, "started_at": ag_started}
                candidates.append((candidate, tuple(candidate["kinds"].items()),
                                   (antigravity_id, None, None, None), None, line_ordinal))
                continue
            if tool == "claude":  # vendor-ok: producer assistant usage shape
                if kind != "assistant":
                    if kind in {"user", "system", "progress", "file-history-snapshot"}:
                        continue
                    if not _usage_values(record):
                        continue
                    run = _summary_run(record)
                    try:
                        session_key = _digest(tool, _text(record["sessionId"]))
                    except (KeyError, ValueError):
                        session_key = None
                    if not run or session_key is None:
                        issues.add("agent_runs_incomplete")
                        agent_unclassified += 1
                        continue
                    agent_summaries.add((session_key, run))
                    continue
                message = record["message"]
                session = _text(record["sessionId"])
                if record.get("isSidechain") is True:
                    claude_run_key = _run_key_from_raw(record.get("agentId"))
                    claude_run_kind = ("subagent" if claude_run_key is not None else "unknown")
                    claude_scope = _scoped_run_key("claude", "agent", record.get("agentId"), session)
                    if claude_scope is not None:
                        native_parents[claude_scope] = _scoped_run_key("claude", "session", session)
                    try:
                        agent_key = _digest("agent-id", _text(record["agentId"]))
                    except (KeyError, ValueError):
                        pass
                    else:
                        agent_transcripts.add((_digest(tool, session), agent_key))
                else:
                    claude_run_key = _run_key_from_raw(session)
                    claude_run_kind = ("session" if claude_run_key is not None else "unknown")
                    claude_scope = _scoped_run_key("claude", "session", session)
                message_id = _text(message["id"])
                request = record.get("requestId")
                response = _text(request) if request is not None else message_id
                event_key = _digest(tool, response, message_id)
                try:
                    kinds = _claude_usage(message["usage"])
                    cache_write_ttl = _claude_cache_ttl(
                        message["usage"], kinds["cache_write"])
                    usage_invalid = False
                except (ValueError, TypeError, KeyError):
                    kinds = _unknown_kinds()
                    cache_write_ttl = {"five_minute": None, "one_hour": None}
                    issues.add("invalid_record")
                    usage_invalid = True
                try:
                    timestamp = _timestamp(record.get("timestamp"))
                    time_known = True
                except (ValueError, TypeError, KeyError, OverflowError):
                    timestamp, time_known = None, False
                model = message.get("model")
                model_invalid = False
                if model is not None:
                    try:
                        model = _safe_alias(model)
                    except (ValueError, TypeError):
                        model = None
                        issues.add("invalid_record")
                        model_invalid = True
                reasons = set()
                bound = None
                folder_project = (_project_for_folder(record.get("cwd"), projects)
                                  if source_root_approved else None)
                if request is None:
                    reasons.add("conflicting_binding")
                elif folder_project is None:
                    reasons.add("project_path_unapproved")
                else:
                    cache_key = (folder_project.get("alias"), folder_project.get("path"))
                    if cache_key not in verified_projects:
                        verified_projects[cache_key] = verify_project(folder_project,
                                                                      excluded_roots)
                    current_remote, remote_reason = verified_projects[cache_key]
                    if remote_reason is None:
                        bound = folder_project
                    else:
                        reasons.add(remote_reason)
                if usage_invalid or model_invalid:
                    reasons.add("invalid_record")
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases, thread=session,
                    session=session, session_digest=_short_session_digest(session),
                    timestamp=timestamp, time_known=time_known,
                    kinds=kinds, model=model,
                    model_provenance=("usage_record" if model is not None else "unknown"),
                    effective_model=model,
                    cache_write_ttl=cache_write_ttl, reasons=reasons,
                    project_alias=bound["alias"] if bound else None,
                    project_state="current_local_verified" if bound else "unknown",
                    ownership="proven" if bound else "unknown",
                    run_key=claude_run_key, run_kind=claude_run_kind, run_scope=claude_scope)
                candidates.append((candidate, tuple(candidate["kinds"].items()),
                                   (session, None, None, None), None, line_ordinal))
                continue

            payload = record.get("payload")
            if kind == "session_meta":
                try:
                    candidate_owner, candidate_fork = _codex_header(payload)
                except (ValueError, TypeError, KeyError, AttributeError):
                    header_eligible = False
                    fork_invalid = fork_invalid or fork_metadata is not None
                    issues.add("unsupported_or_invalid_session_metadata")
                    continue
                candidate_header_key = _codex_header_key(candidate_owner, payload)
                candidate_parent = None
                if candidate_fork is not None and candidate_fork["kind"] == "paginated_subagent":
                    candidate_parent = candidate_fork["parent"]
                    candidate_fork = None
                if owner is None:
                    owner = candidate_owner
                    active_owner = owner
                    fork_metadata = candidate_fork
                    native_parent = candidate_parent
                    source_header_key = candidate_header_key
                elif candidate_owner == owner:
                    if (candidate_fork != fork_metadata or candidate_parent != native_parent
                            or candidate_header_key != source_header_key):
                        owner_conflict = True
                        fork_invalid = fork_invalid or fork_metadata is not None
                        issues.add("conflicting_session_metadata")
                    active_owner = owner
                elif (fork_metadata is not None and fork_marker is None
                      and candidate_owner == (fork_metadata["parent"], fork_metadata["parent"])
                      and candidate_fork is None):
                    if parent_header_key is not None and parent_header_key != candidate_header_key:
                        fork_invalid = True
                        issues.add("conflicting_session_metadata")
                        continue
                    active_owner = candidate_owner
                    parent_header_key = candidate_header_key
                    fork_parent_header = True
                else:
                    owner_conflict = True
                    fork_invalid = fork_invalid or fork_metadata is not None
                    issues.add("conflicting_session_metadata")
                git_info = payload.get("git")
                source_remote = None
                if git_info is not None:
                    try:
                        if not isinstance(git_info, dict):
                            raise ValueError
                        raw_remote = git_info.get("repository_url")
                        if raw_remote is not None:
                            source_remote = _strip_remote(raw_remote)
                    except (ValueError, TypeError):
                        creation_remote_conflict = True
                        issues.add("project_remote_mismatch")
                if source_remote is not None:
                    if creation_remote is None:
                        creation_remote = source_remote
                    elif creation_remote != source_remote:
                        creation_remote_conflict = True
                        issues.add("project_remote_mismatch")
            elif kind == "turn_context":
                context = _codex_context(payload, active_owner if header_eligible else None,
                                        source_alias, workdir_maps)
                turn = context["turn"]
                normalized = (context["root"], context["cwd"], context["model"], context["owner"])
                context_key = (context["owner"], turn)
                previous = contexts.get(context_key)
                if previous is not None and previous[0] != normalized:
                    contexts[context_key] = None
                    issues.add("conflicting_turn_context")
                elif context_key not in contexts:
                    contexts[context_key] = (normalized, context)
            elif (kind == "event_msg" and isinstance(payload, dict)
                  and payload.get("type") in {"task_started", "turn_started"}):
                if fork_metadata is not None:
                    try:
                        marker_turn = _text(payload["turn_id"])
                        parent_pair = (fork_metadata["parent"], fork_metadata["parent"])
                        if (owner != (fork_metadata["child"], fork_metadata["session"])
                                or active_owner not in {owner, parent_pair}
                                or owner_conflict or not header_eligible
                                or fork_marker is not None
                                or not fork_parent_header
                                or not any(item["role"] == "parent_prefix"
                                           for item in checkpoint_sequence)
                                or payload.get("trigger_turn") is False
                                or (parent_pair, marker_turn) in contexts):
                            raise ValueError
                        fork_marker = {"turn": marker_turn, "line": line_ordinal}
                        active_owner = owner
                    except (ValueError, TypeError, KeyError):
                        fork_invalid = True
                        issues.add("unsupported_fork_boundary")
            elif (kind == "event_msg" and isinstance(payload, dict)
                  and payload.get("type") == "collab_agent_spawn_end"
                  and source_root_approved):
                link = _codex_delegation(record, owner, contexts, projects, creation_remote,
                                         source_alias, workdir_maps)
                if link is not None:
                    codex_spawns.add(link)
            elif kind == "token_usage_record":
                direct_record_count += 1
                thread, session, turn, root, response = _codex_identity(payload)
                event_key = _digest(tool, thread, response)
                reasons = set()
                try:
                    timestamp = _timestamp(record.get("timestamp"))
                    time_known = True
                except (ValueError, TypeError, KeyError, OverflowError):
                    timestamp, time_known = None, False
                try:
                    direct = _codex_direct(payload)
                    kinds = direct[-1]
                except (ValueError, TypeError, KeyError):
                    kinds = _unknown_kinds()
                    reasons.add("invalid_record")
                cache_write_ttl = (
                    {"five_minute": 0, "one_hour": 0}
                    if kinds["cache_write"] == 0
                    else {"five_minute": None, "one_hour": None})
                try:
                    # Cumulative snapshots are validated but never charge inputs.
                    turn_snapshot = _codex_usage(payload["turn_token_usage"])
                    thread_snapshot = _codex_usage(payload["thread_token_usage"])
                    snapshots_valid = True
                except (ValueError, TypeError, KeyError):
                    reasons.add("snapshot_conflict")
                    issues.add("snapshot_conflict")
                    turn_snapshot = thread_snapshot = None
                    snapshots_valid = False
                context_entry = contexts.get(((thread, session), turn))
                context = None if context_entry is None else context_entry[1]
                valid_normal = bool(
                    fork_metadata is None and not owner_conflict and header_eligible
                    and owner == (thread, session) and context is not None
                    and context.get("owner") == (thread, session)
                    and context.get("turn") == turn and context.get("root") == root
                    and (native_parent is not None or root == turn))
                parent_pair = (fork_metadata["parent"], fork_metadata["parent"]) \
                    if fork_metadata is not None else None
                child_pair = (fork_metadata["child"], fork_metadata["session"]) \
                    if fork_metadata is not None else None
                copied_parent = bool(fork_metadata is not None and not fork_invalid
                    and fork_parent_header and fork_marker is None
                    and (thread, session) == parent_pair and context is not None
                    and context.get("owner") == parent_pair and root == turn
                    and context.get("root") == turn)
                fork_child = bool(fork_metadata is not None and not fork_invalid
                    and fork_marker is not None and active_owner == owner == child_pair
                    and (thread, session) == child_pair and turn == fork_marker["turn"]
                    and context is not None and context.get("owner") == child_pair
                    and context.get("turn") == turn and context.get("root") == root)
                if fork_metadata is not None and not (copied_parent or fork_child):
                    fork_invalid = True
                    issues.add("unsupported_fork_boundary")
                if fork_metadata is not None and (not snapshots_valid
                                                  or kinds == _unknown_kinds()):
                    fork_invalid = True
                    issues.add("snapshot_conflict" if not snapshots_valid
                               else "invalid_record")
                binding_proven = valid_normal or copied_parent or fork_child
                project = None
                model = context.get("model") if context is not None else None
                if (binding_proven and source_root_approved
                        and context.get("cwd") is not None):
                    project = _codex_project_for(context["cwd"], source_alias,
                                                 projects, workdir_maps)
                    if project is None:
                        reasons.add("project_path_unapproved")
                else:
                    reasons.add("project_path_unapproved")
                ownership = "proven" if binding_proven else "unknown"
                if not binding_proven:
                    reasons.add("conflicting_binding")
                codex_run_key = _run_key_from_raw(thread) if binding_proven else None
                codex_run_kind = ("unknown" if codex_run_key is None else
                                  "subagent" if native_parent is not None else "session")
                candidate = _event_record(
                    tool=tool, event_key=event_key, aliases=aliases, thread=thread,
                    session=session, turn=turn, root=root,
                    timestamp=timestamp, time_known=time_known, kinds=kinds,
                    ownership=ownership, model=model,
                    model_provenance=("selected_context" if model is not None else "unknown"),
                    effective_model=None, cache_write_ttl=cache_write_ttl,
                    session_digest=(_short_session_digest(thread) if binding_proven else None),
                    reasons=reasons,
                    run_key=codex_run_key, run_kind=codex_run_kind,
                    run_scope=_scoped_run_key("codex", "thread", thread) if valid_normal else None)
                candidates.append((candidate, None, None,
                                   (turn, context, project, binding_proven, fork_child,
                                    copied_parent), line_ordinal))
                if kinds != _unknown_kinds() and snapshots_valid and context is not None:
                    checkpoint_sequence.append({
                        "event_key": event_key,
                        "owner_key": _digest(tool, thread),
                        "session_key": _digest(tool, session),
                        "turn_key": _digest(tool, thread, turn),
                        "root_key": _digest(tool, session, root),
                        "counter_family_key": _digest(
                            "codex-counter-family", _digest(tool, session),
                            _digest(tool, session, root)),
                        "ordinal": line_ordinal,
                        "parent_ordinal": None,
                        "kinds": dict(kinds),
                        "turn_snapshot": turn_snapshot,
                        "thread_snapshot": thread_snapshot,
                        "context_key": _digest(context.get("root"), context.get("cwd"),
                                               context.get("model")),
                        "role": ("parent_prefix" if copied_parent else
                                 "child" if fork_child else "direct"),
                    })
            elif kind == "event_msg" and payload.get("type") == "token_count":
                issues.add("legacy_checkpoint_unreconciled")
            elif kind not in {"response_item", "event_msg", "compacted", "world_state"}:
                issues.add("unsupported_record")
        except (ValueError, TypeError, KeyError, AttributeError, UnicodeError,
                OverflowError, RecursionError):
            issues.add("invalid_record")
            if kind == "token_usage_record" and fork_metadata is not None:
                fork_invalid = True
                issues.add("unsupported_fork_boundary")

    if stream is not None and stream.terminal_reason is not None:
        candidates.clear()
        agent_transcripts.clear()
        agent_summaries.clear()
        native_spawns.clear()
        native_parents.clear()
        codex_spawns.clear()
        claude_results.clear()
        agent_unclassified = 0
        issues.add(stream.terminal_reason)
    if len(candidates) > MAX_NORMALIZED_EVENTS:
        candidates.clear()
        agent_transcripts.clear()
        agent_summaries.clear()
        native_spawns.clear()
        native_parents.clear()
        codex_spawns.clear()
        claude_results.clear()
        agent_unclassified = 0
        issues.add("source_budget_exceeded")

    merged = {}
    merge_signatures = {}
    event_last_line = {}
    for event, usage_signature, binding_signature, details, ordinal in candidates:
        if details is not None:
            turn, context, project, binding_proven, fork_child, copied_parent = details
            current = contexts.get((context.get("owner"), turn)) if context is not None else None
            if copied_parent:
                continue
            if (owner_conflict or not header_eligible or context is None or current is None
                    or current[1] != context):
                event["session_key"] = None
                event["session_digest"] = None
                event["turn_key"] = None
                event["root_turn_key"] = None
                event["run_key"] = None
                event["run_scope"] = None
                event["delegation"] = None
                event["run_kind"] = "unknown"
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["ownership"] = "unknown"
                event["model"] = None
                event["model_provenance"] = "unknown"
                event["effective_model"] = None
                event["reasons"] = sorted(set(event["reasons"]) | {"conflicting_binding"})
            elif binding_proven and project is not None:
                project_cache_key = (project.get("alias"), project.get("path"))
                if project_cache_key not in verified_projects:
                    verified_projects[project_cache_key] = verify_project(
                        project, excluded_roots)
                current_remote, remote_reason = verified_projects[project_cache_key]
                if remote_reason is not None:
                    event["reasons"] = sorted(set(event["reasons"]) | {remote_reason})
                elif creation_remote_conflict or (creation_remote is not None
                                                  and creation_remote != current_remote):
                    event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
                else:
                    event["project_alias"] = project.get("alias")
                    event["project_association"] = "current_local_verified"
            if fork_child:
                event["ownership"] = "unknown"
                event["run_key"] = None
                event["run_scope"] = None
                event["delegation"] = None
                event["run_kind"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"])
                                          | {"conflicting_binding"})
            if creation_remote_conflict and project is not None:
                event["project_alias"] = None
                event["project_association"] = "unknown"
                event["reasons"] = sorted(set(event["reasons"]) | {"project_remote_mismatch"})
            usage_signature = (tuple(event["kinds"].items()),
                               tuple(event["cache_write_ttl"].items()))
            binding_signature = (event["thread_key"], event["session_key"],
                                 event["session_digest"],
                                 event["turn_key"], event["root_turn_key"],
                                 event["run_key"], event["run_kind"],
                                 event["project_alias"], event["project_association"],
                                 event["ownership"], event["model"],
                                 event["model_provenance"], event["effective_model"])
        else:
            usage_signature = (tuple(event["kinds"].items()),
                               tuple(event["cache_write_ttl"].items()))
            binding_signature = (event["thread_key"], event["session_key"],
                                 event["session_digest"],
                                 event["turn_key"], event["root_turn_key"],
                                 event["run_key"], event["run_kind"],
                                 event["project_alias"], event["project_association"],
                                 event["ownership"], event["model"],
                                 event["model_provenance"], event["effective_model"])
        key = event["event_key"]
        event_last_line[key] = max(event_last_line.get(key, 0), ordinal)
        if key not in merged:
            merged[key] = event
            merge_signatures[key] = (usage_signature, binding_signature)
            continue
        prior_usage, prior_binding = merge_signatures[key]
        earlier = None
        if tool == "claude":
            first, second = merged[key]["observed_at"], event["observed_at"]
            if first is not None and second is not None and first != second:
                earlier = min(first, second, key=lambda text: datetime.fromisoformat(
                    text.replace("Z", "+00:00")))
        _merge_normalized_event(merged[key], event)
        if earlier is not None:
            merged[key]["observed_at"] = earlier
            merged[key]["time_coverage"] = "known"
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) - {"ambiguous_time"})
        if prior_usage != usage_signature:
            merged[key]["kinds"] = _unknown_kinds()
            merged[key]["cache_write_ttl"] = {
                "five_minute": None, "one_hour": None}
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) | {"conflicting_usage"})
        if prior_binding != binding_signature:
            merged[key]["session_key"] = None
            merged[key]["session_digest"] = None
            merged[key]["turn_key"] = None
            merged[key]["root_turn_key"] = None
            merged[key]["run_key"] = None
            merged[key]["run_scope"] = None
            merged[key]["delegation"] = None
            merged[key]["run_kind"] = "unknown"
            merged[key]["project_alias"] = None
            merged[key]["project_association"] = "unknown"
            merged[key]["ownership"] = "unknown"
            merged[key]["model"] = None
            merged[key]["model_provenance"] = "unknown"
            merged[key]["effective_model"] = None
            merged[key]["reasons"] = sorted(set(merged[key]["reasons"]) | {"conflicting_binding"})
        merge_signatures[key] = (prior_usage, prior_binding)

    normalized = list(merged.values())
    if not normalized and not issues:
        issues.add("no_supported_usage")
    checkpoint_sequence = _dedupe_checkpoint_sequence(checkpoint_sequence) or checkpoint_sequence
    direct_record_count = len(checkpoint_sequence)
    fork_evidence = None
    if fork_metadata is not None:
        parent_prefix = [item for item in checkpoint_sequence
                         if item["role"] == "parent_prefix"]
        child_sequence = [item for item in checkpoint_sequence
                          if item["role"] == "child"]
        fork_evidence = {
            "contract": "codex-copied-legacy/1",
            "source_aliases": aliases,
            "child_key": _digest(tool, fork_metadata["child"]),
            "child_run_key": _run_key_from_raw(fork_metadata["child"]),
            "parent_key": _digest(tool, fork_metadata["parent"]),
            "session_key": _digest(tool, fork_metadata["session"]),
            "parent_header": fork_parent_header,
            "parent_header_key": parent_header_key,
            "invalid": fork_invalid or owner_conflict or not header_eligible,
            "boundary_turn_key": (_digest(tool, fork_metadata["child"],
                                          fork_marker["turn"]) if fork_marker else None),
            "boundary_line": (fork_marker["line"] if fork_marker else None),
            "direct_record_count": direct_record_count,
            "parent_prefix": parent_prefix,
            "child_sequence": child_sequence,
        }
    if tool == "claude":
        for request, results in claude_results.items():
            if len(results) == 1:
                (child, parent, source_id, alias, started), = results
                if claude_requests[request] == {(source_id, alias, started)}:
                    native_spawns.add((child, parent, alias, started))
    if tool == "codex":
        if header_eligible and not owner_conflict and not creation_remote_conflict:
            for proof, turn_key in codex_spawns:
                context = contexts.get(turn_key)
                project = next((item for item in projects if item["alias"] == proof[2]), None)
                if (context is not None and project is not None
                        and (creation_remote is None or creation_remote == project["remote"])
                        and _codex_project_for(context[1].get("cwd"), source_alias,
                                               projects, workdir_maps) is project):
                    native_spawns.add(proof)
        if native_parent is not None and owner is not None and header_eligible and not owner_conflict:
            native_parents[_scoped_run_key("codex", "thread", owner[0])] = _scoped_run_key(
                "codex", "thread", native_parent)
    return {"schema": READER_VERSION, "tool": tool,
            "events": normalized, "event_last_line": event_last_line,
            "checkpoint_sequence": checkpoint_sequence,
            "fork_evidence": fork_evidence,
            "direct_record_count": direct_record_count,
            "source_owner_key": (_digest(tool, owner[0]) if owner else None),
            "source_session_key": (_digest(tool, owner[1]) if owner else None),
            "source_header_key": source_header_key,
            "source_header_valid": bool(owner is not None and header_eligible
                                        and not owner_conflict),
            "native_spawns": sorted(native_spawns),
            "native_parents": native_parents,
            "coverage": "unknown", "identity_coverage": "unknown",
            "ownership_coverage": "unknown", "issues": sorted(issues),
            "agent_runs": {
                "transcripts": [{"session_key": session_key, "agent_key": agent_key}
                                for session_key, agent_key in sorted(agent_transcripts)],
                "summaries": [{"session_key": session_key, "agent_key": agent_key}
                              for session_key, agent_key in sorted(agent_summaries)],
                "unclassified": agent_unclassified}}


_REFRESH_REASONS = frozenset({
    "none", "disabled", "config_missing", "config_home_unavailable",
    "config_invalid", "git_changed", "git_output_limit", "git_parser_failed",
    "git_timeout", "git_unavailable", "git_untrusted", "ledger_busy",
    "ledger_durability_uncertain", "ledger_invalid", "ledger_old_schema",
    "ledger_unavailable", "ledger_write_failed", "ledger_budget_exceeded",
    "project_export_uncertain", "project_layout_unsupported",
    "project_path_unapproved", "project_remote_ambiguous", "project_remote_mismatch",
    "project_remote_unavailable", "project_export_unavailable",
    "job_unavailable",
    "source_budget_exceeded", "source_changed", "source_read_unavailable",
    "catching_up", "source_too_large", "retained_recovery_partial",
    "partial_tail", "conflicting_usage",
    "conflicting_binding", "snapshot_conflict", "unavailable",
})


def _closed_refresh_receipt(result):
    """Return the exact public receipt shape, discarding private counters."""
    if not isinstance(result, dict):
        result = {}
    status = result.get("status")
    reason = result.get("reason")
    if status in {"written", "ok"}:
        if reason is not None and reason != "none":
            status, reason = "unavailable", "unavailable"
        else:
            status, reason = "ok", "none"
    elif status == "partial":
        if reason not in {"catching_up", "source_too_large", "retained_recovery_partial"}:
            status, reason = "unavailable", "unavailable"
    elif status == "disabled":
        if reason not in {"config_missing", "disabled"}:
            reason = "disabled"
    elif status == "unavailable":
        if reason not in _REFRESH_REASONS or reason in {"none", "disabled", "config_missing"}:
            reason = "unavailable"
    else:
        status, reason = "unavailable", "unavailable"
    return {"schema": "cairn-meter-refresh/1", "status": status,
            "reason": reason, "coverage": "unknown"}


def _run_explicit_refresh(*, report=False, recover_recent=False):
    try:
        home = _fixed_user_home()
        if report:
            return _refresh_ledger(home, report_current_directory=os.getcwd(),
                                   recover_recent=recover_recent)
        result = _refresh_ledger(home, recover_recent=recover_recent)
    except Unavailable:
        result = {"status": "unavailable", "reason": "config_home_unavailable"}
    return result if report else _closed_refresh_receipt(result)


def plan_costs(root, refresh):
    """The cost report for the checkout at `root`, as `(report, note, reason)`.

    With `refresh` the Meter reads the logs first. `reason` is None when the report
    is current; otherwise it says in plain words why there is none or why it may be
    out of date. The report is the project aggregate (`cairn-meter-project/4`).
    """
    try:
        home = _fixed_user_home()
        config = load_config(Path(home) / ".cairn" / "meter.json")
        if not config or not config["enabled"]:
            return None, "Meter collection is disabled", "Meter collection is disabled"
        project = _current_report_project(config, root)
        if project is None:
            reason = "checkout is not configured for Meter"
            return None, reason, reason
        if refresh:
            result = _refresh_ledger(home, report_current_directory=root)
            receipt = _closed_refresh_receipt(result)
            aggregate = result.get("current_project_aggregate")
            if aggregate is None:
                reason = f"Meter refresh {receipt['status']} ({receipt['reason']})"
                return None, reason, reason
            report = json.loads(aggregate)
            note = "Overall coverage is unknown."
            if receipt["status"] == "partial":
                note += f" Refresh reported partial coverage ({receipt['reason']})."
        else:
            models, _status = load_project_models(config)
            ledger_path = _meter_area(home) / LEDGER_NAME
            if not ledger_path.exists():
                reason = "the Meter has no usage ledger yet"
                return None, reason, reason
            ledger = _load_ledger(_read_limited(ledger_path, MAX_LEDGER_BYTES, "ledger_invalid"),
                                  _now_utc())
            report = json.loads(_project_export_bytes(ledger, config, project["alias"],
                                                      _models_for(models, project["alias"])))
            note = "Saved Meter ledger. Overall coverage is unknown."
        if "retained_recovery_partial" in report["coverage"]["reasons"]:
            note += " Recent attribution recovery was partial."
        if report["untied"]:
            note += f" {report['untied']['events']} project replies have no plan assignment."
        return report, note, None
    except (Unavailable, ValueError, OSError, KeyError, TypeError):
        reason = "Meter report could not be built"
        return None, reason, reason


def main():
    """Run one command; any failure prints only a closed answer, never a traceback or path.

    Promises:
    - Returns a closed status or refresh receipt on failures without exposing
      paths or tracebacks.
    - A missing or linked `_meter/` folder makes the launcher answer unavailable
      before collection.
    - Never presents normalized global coverage as known.
    """
    try:
        return _main()
    except Exception:
        as_json = "--json" in sys.argv[1:]
        if any(argument in {"refresh", "rebuild"} for argument in sys.argv[1:]):
            receipt = _closed_refresh_receipt({"status": "unavailable", "reason": "unavailable"})
            if as_json:
                print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
            else:
                print(f"meter {receipt['status']}: {receipt['reason']}")
        elif as_json:
            print(json.dumps({"schema": "cairn-meter-foundation/1", "collection": "unavailable",
                              "usage": {tool: "unknown" for tool in TOOLS}}, sort_keys=True))
        else:
            print("meter: unavailable; usage remains unknown for all supported tools")
        return 5


def _main():
    """Config-only status by default; collection requires explicit refresh/rebuild.

    Promises:
    - Status reads configuration only; collection starts only through an
      explicit refresh or rebuild command.
    - Refresh and rebuild honor fixed operating-system consent and return the
      closed receipt schema.
    """
    parser = argparse.ArgumentParser(description="Cairn usage meter")
    parser.add_argument("--json", action="store_true", help="emit the status as JSON")
    commands = parser.add_subparsers(dest="command")
    for command in ("refresh", "rebuild"):
        child = commands.add_parser(command)
        child.add_argument("--json", action="store_true", dest="command_json",
                           help="emit the closed refresh receipt as JSON")
        if command == "refresh":
            child.add_argument("--report", action="store_true",
                               help="refresh and print the usage report")
            child.add_argument("--recover-recent", action="store_true",
                               help="recheck attribution of retained evidence")
    args = parser.parse_args()
    if args.command is not None:
        emit_json = args.json or getattr(args, "command_json", False)
        if args.command == "refresh":
            if args.report:
                args.json = emit_json
                result = _run_explicit_refresh(report=True, recover_recent=args.recover_recent)
                receipt = _closed_refresh_receipt(result)
                should_render = (receipt["status"] == "ok"
                                 or (receipt["reason"] == "retained_recovery_partial"
                                     and result.get("current_project_aggregate") is not None))
                if should_render:
                    aggregate = result.get("current_project_aggregate")
                    args.notes = (
                        ["requested_accounts in the consent file is no longer honoured; "
                         "all usage in the approved sources is counted"]
                        if result.get("requested_accounts_ignored") else [])
                    report = _report.build_report(json.loads(aggregate), args.notes)
                    if emit_json:
                        print(json.dumps(report, sort_keys=True, separators=(",", ":")))
                    else:
                        sys.stdout.write(_report.render_report(report))
                    return 0
                code = 0 if receipt["status"] == "disabled" else 5
                if emit_json:
                    print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
                else:
                    print(f"meter {receipt['status']}: {receipt['reason']}")
                return code
        receipt = _run_explicit_refresh(recover_recent=getattr(args, "recover_recent", False))
        code = 0 if receipt["status"] in {"ok", "disabled"} else 5
        if emit_json:
            print(json.dumps(receipt, sort_keys=True, separators=(",", ":")))
        else:
            print(f"meter {receipt['status']}: {receipt['reason']}")
        return code

    try:
        home = _fixed_user_home()
        config = load_config(home / ".cairn" / "meter.json")
    except Unavailable:
        status, code = "unavailable", 5
    else:
        status = "disabled" if config is None or not config["enabled"] else "unavailable"
        code = 0 if status == "disabled" else 5
    result = {"schema": "cairn-meter-foundation/1", "collection": status,
              "usage": {tool: "unknown" for tool in TOOLS}}
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        print(f"meter: {status}; usage remains unknown for all supported tools")
    return code
