# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""The refresh: scan the approved logs, update the ledger, give the closed receipt.

Promises:
- Read only the roots and projects in the consent file.
- Resume from a checked bookmark and count only appended usage.
- Fill a held reply's unknown cache-read count only from an exact match in its own re-read transcript, at most once per field setting; never change a known count or add a reply.
- Answer a failed refresh with a closed receipt that holds no path or traceback.
"""
from __future__ import annotations

import json
from itertools import chain
import os
import stat
import sys
import argparse
from datetime import datetime, timezone, timedelta
from pathlib import Path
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
    TOOLS,
    Unavailable,
    _O_BINARY,
    _O_DIRECTORY,
    _O_NOFOLLOW,
    _O_NONBLOCK,
    _cache_read_marker,
    _digest,
    _fixed_user_home,
    _kernel,
    _now_utc,
    load_config,
)
from .linereader import (
    enumerate_antigravity,
    enumerate_jsonl,
    _iter_approved_lines,
)
from .stages import (
    _capture_all_stages,
    _merge_stage_history,
    _scoped_run_key,
)
from .pricing import (
    _EVENT_KIND_NAMES,
    _models_for,
    load_project_models,
)
from .ledger import (
    _add_vectors,
    _atomic_replace_ledger,
    _check_project_remote,
    _checkpoint_sequence_matches_direct,
    _complete_vector,
    _current_report_project,
    _dedupe_checkpoint_sequence,
    _fill_unknown_cache_reads,
    _fork_sequence_compare,
    _fork_sequence_identity,
    _gather_agent_runs,
    load_ledger,
    _meter_area,
    _new_ledger,
    _parse_fold_day,
    _parse_start,
    recover_retained,
    _beat,
    _release_lock,
    _set_aside_old_ledger,
    _start_stamp,
    _take_lock,
)
from .delegation import attach_delegations
from .summary import project_export_bytes
from .readers import (
    _antigravity_conversation_id,
    _merge_event_batches,
    read_records,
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


def _open_search_folder(name, parent, identity):
    """An open handle on the folder `name` inside the open folder `parent`, or None.

    Never follows a link at `name`. The handle must be a folder and the one the
    listing saw (`identity`: device, inode). Only where the kernel's `DIR_FD_WALK` holds.
    """
    try:
        fd = os.open(name, os.O_RDONLY | _O_DIRECTORY | _O_NOFOLLOW | _O_NONBLOCK, dir_fd=parent)
    except (OSError, ValueError):
        return None
    try:
        opened = os.fstat(fd)
        if stat.S_ISDIR(opened.st_mode) and (opened.st_dev, opened.st_ino) == identity:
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
    held = _kernel().DIR_FD_WALK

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
                    if not _kernel().linked(info):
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
                if held:
                    seen = (info.st_dev, info.st_ino)
                else:
                    try:
                        walked = os.lstat(path)   # a directory entry has no file id on Windows
                    except (OSError, ValueError):
                        incomplete = True
                        continue
                    seen = (walked.st_dev, walked.st_ino)
                hit, read, complete = _search_attribution_file(
                    name if held else path, seen,
                    max_bytes - used, names, overlap,
                    dir_fd=folder if held else None)
                used += read
                for alias in hit:
                    counts[alias] = counts.get(alias, 0) + 1
                incomplete = incomplete or not complete
        for name, path, info in folders:
            if capped:
                return
            if not held:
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

    if held:
        try:        # each folder below the source folder's parent opens from its parent's handle
            with _kernel().open_directory(Path(source_root, "brain", conversation),
                                          root=Path(source_root).parent) as top:
                walk(top, 0)
        except (OSError, ValueError, _kernel().LifecycleError):
            incomplete = True                 # a link, a missing folder, or no access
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


def _read_context_log(source, relative, config, cursor, left):
    """Read one bookmarked log as context without counting usage; return ``(status, batch, used)``."""
    if left < 0:
        return "short", None, 0
    budget = min(MAX_REREAD_BYTES, left)
    if source["tool"] == "codex":
        stream, batch = _read_codex_log(source, relative, config, budget)
    else:
        stream = _iter_approved_lines(source["root"], relative, budget, piece=True,
                                      max_lines=MAX_REREAD_LINES)
        batch = read_records(source["tool"], stream, config=config,
                             source_aliases=[source["alias"]], source_root=source["root"])
    used = stream.bytes_read
    if stream.terminal_reason == "source_read_unavailable":
        return "short", None, used
    if stream.terminal_reason is not None:
        raise Unavailable(stream.terminal_reason)
    if stream.limit_stop:
        status = "short" if _codex_limit_reason(stream, budget) == "catching_up" else "too_large"
        return status, None, used
    if (not stream.open_identity
            or any(cursor[k] != value for k, value in stream.open_identity.items())
            or cursor["offset"] != stream.end_offset or cursor["digest"] != stream.tail_digest
            or (source["tool"] == "codex" and batch["source_owner_key"] != cursor["owner_key"])
            or "source_budget_exceeded" in batch["issues"]
            or batch.get("fork_evidence") is not None):
        return "skip", None, used
    batch["source_alias"] = source["alias"]
    batch["file_key"] = cursor["file_key"]
    batch["cursor"] = dict(cursor)
    batch["context_only"] = True
    return "ok", batch, used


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
            status, parent, read_bytes = _read_context_log(source, relative, config, cursor, left)
            used += read_bytes
            if status == "short":
                short = True          # a parent that cannot be read leaves the child for later
                continue
            read_keys.add(cursor["file_key"])
            if status == "ok":
                contexts.append(parent)
        if short:
            dropped.add(child["file_key"])
    return contexts, dropped, used


def _read_delegation_context(source, config, files, previous, source_batches,
                             existing_contexts, retained, spent):
    """Read missing parent or child-header context when half the delegation arrives."""
    located = {_digest("cursor", source["alias"], relative): (relative, enumerated)
               for relative, enumerated in files}
    source_contexts = [batch for batch in existing_contexts
                       if batch.get("source_alias") == source["alias"]]
    read_keys = (
        {batch["file_key"] for batch in source_batches if not batch.get("incremental")}
        | {batch["file_key"] for batch in source_contexts if "file_key" in batch}
    )
    all_seen = source_batches + source_contexts
    paired = {(batch["source_owner_key"], path)
              for batch in all_seen for _p, _pr, path, *_ in batch.get("spawn_calls", ())}
    seen_spawns = (
        {child for batch in all_seen for child, _p, _pr, _s in batch.get("native_spawns", ())}
        | {row["run_scope"] for row in retained
           if row.get("run_scope") is not None and row.get("delegation") is not None
           and source["alias"] in row["source_aliases"]}
    )
    seen_parents = {
        child for batch in all_seen for child in batch.get("native_parents", {})
    }
    waiting_children = {
        row["run_scope"] for row in retained
        if (source["alias"] in row["source_aliases"]
            and row["ownership"] == "proven"
            and row["run_kind"] == "subagent"
            and row["run_scope"] is not None
            and row["delegation"] is None
            and "delegation_conflict" not in row["reasons"])
    }
    contexts, dropped, used = [], set(), 0

    for child_batch in sorted(
        (batch for batch in source_batches if batch.get("native_parent_owners")),
        key=lambda batch: batch["file_key"],
    ):
        short = False
        for child_scope, parent_owner_key in sorted(child_batch["native_parent_owners"].items()):
            header = child_batch.get("child_header")
            if child_scope in seen_spawns or (header and (parent_owner_key, header[0]) in paired):
                continue
            wanted = sorted(
                (cursor for cursor in previous.values()
                 if cursor["source_alias"] == source["alias"]
                 and cursor["owner_key"] == parent_owner_key
                 and located.get(cursor["file_key"], (None, None))[1] is not None
                 and cursor["file_key"] not in read_keys),
                key=lambda cursor: cursor["file_key"],
            )[:4]
            for cursor in wanted:
                relative, enumerated = located[cursor["file_key"]]
                left = MAX_RUN_READ_BYTES - spent - used
                if enumerated["size"] > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES):
                    continue
                if enumerated["size"] > left:
                    short = True
                    continue
                status, parent, read_bytes = _read_context_log(source, relative, config, cursor, left)
                used += read_bytes
                if status == "short":
                    short = True
                    continue
                read_keys.add(cursor["file_key"])
                if status == "ok":
                    contexts.append(parent)
                    paired.update((parent["source_owner_key"], path)
                                  for _p, _pr, path, *_ in parent.get("spawn_calls", ()))
                    seen_spawns.update(
                        child for child, _p, _pr, _s in parent.get("native_spawns", ()))
                    seen_parents.update(parent.get("native_parents", ()))
        if short:
            dropped.add(child_batch["file_key"])

    for parent_batch in sorted(
        (batch for batch in source_batches if batch.get("native_spawn_owners")),
        key=lambda batch: batch["file_key"],
    ):
        short = False
        for child_scope, child_owner_key in sorted(parent_batch["native_spawn_owners"].items()):
            if child_scope not in waiting_children or child_scope in seen_parents:
                continue
            wanted = sorted(
                (cursor for cursor in previous.values()
                 if cursor["source_alias"] == source["alias"]
                 and cursor["owner_key"] == child_owner_key
                 and cursor["file_key"] in located
                 and cursor["file_key"] not in read_keys
                 and located[cursor["file_key"]][1] is not None
                 and all(cursor[k] == located[cursor["file_key"]][1][k]
                         for k in ("dev", "ino", "size", "mtime_ns", "ctime_ns"))),
                key=lambda cursor: cursor["file_key"],
            )[:4]
            for cursor in wanted:
                relative, enumerated = located[cursor["file_key"]]
                left = MAX_RUN_READ_BYTES - spent - used
                if enumerated["size"] > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES):
                    continue
                need = min(MAX_LINE + 1, MAX_REREAD_BYTES, enumerated["size"])
                if left <= 0 or need > left:
                    short = True
                    continue
                stream = _iter_approved_lines(
                    source["root"], relative, min(MAX_LINE + 1, MAX_REREAD_BYTES, left),
                    piece=True, max_lines=1)
                child = read_records(
                    "codex", stream, config=config,  # vendor-ok: source adapter
                    source_aliases=[source["alias"]], source_root=source["root"])
                used += stream.bytes_read
                if stream.terminal_reason == "source_read_unavailable":
                    short = True
                    continue
                if stream.terminal_reason is not None:
                    raise Unavailable(stream.terminal_reason)
                read_keys.add(cursor["file_key"])
                if (stream.complete_lines == 1 and stream.open_identity
                        and all(cursor[k] == value for k, value in stream.open_identity.items())
                        and child.get("source_owner_key") == cursor["owner_key"]):
                    header_context = {
                        "source_alias": source["alias"],
                        "file_key": cursor["file_key"],
                        "context_only": True,
                        "tool": "codex",  # vendor-ok: source adapter
                        "native_parents": dict(child.get("native_parents", {})),
                        "native_spawns": [],
                        "events": [],
                    }
                    contexts.append(header_context)
                    seen_parents.update(header_context["native_parents"])
        if short:
            dropped.add(parent_batch["file_key"])
    # A task result names a path, not a thread. Reopen only the bookmarked
    # children of that parent. Nested results can arrive before the child:
    # their bookmarks carry the session digest of the launching transcript.
    wanted = {}
    waiting_by_parent = {}
    for row in retained:
        if row["run_scope"] in waiting_children and source["alias"] in row["source_aliases"]:
            waiting_by_parent.setdefault(row["session_key"], set()).add(row["thread_key"])
    for batch in source_batches:
        if batch.get("spawn_calls"):
            for thread in waiting_by_parent.get(batch["source_owner_key"], ()):
                wanted.setdefault(thread, set()).add(batch["file_key"])
        if source["tool"] == "claude":
            for row in batch["events"]:
                if row["run_kind"] == "subagent" and row["run_scope"] not in seen_spawns:
                    wanted.setdefault(row["session_key"], set()).add(batch["file_key"])
    if wanted:
        for cursor in previous.values():
            key, owner = cursor["file_key"], cursor["owner_key"]
            if (cursor["source_alias"] != source["alias"] or owner not in wanted
                    or key in read_keys or key not in located):
                continue
            relative, entry = located[key]
            if not entry or any(cursor[k] != entry[k]
                                for k in ("dev", "ino", "size", "mtime_ns", "ctime_ns")):
                continue
            left = MAX_RUN_READ_BYTES - spent - used
            if entry["size"] > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES):
                continue
            if entry["size"] > left:
                dropped.update(wanted[owner])
                continue
            status, context, cost = _read_context_log(source, relative, config, cursor, left)
            used += cost
            if status == "short":
                dropped.update(wanted[owner])
            elif status == "ok":
                context["events"] = []
                contexts.append(context)
    return contexts, dropped, used


def _cache_read_targets(retained, field, aliases):
    """Return session keys of conversations holding untried targets for ``field``."""
    if field is None or not aliases:
        return set()
    marker = _cache_read_marker(field)
    return {
        row["session_key"]
        for row in retained
        if (row["source_aliases"]
            and set(row["source_aliases"]).issubset(aliases)
            and row["session_key"] is not None
            and row["kinds"]["cache_read"] is None
            and row["kinds"]["fresh_input"] is not None
            and row["kinds"]["output"] is not None
            and marker not in row["reasons"])
    }


def _read_antigravity_piece(source, relative, config, budget, *, resume=None,
                            reread=False, max_lines=None, attribution=None,
                            cache_read_field=None):
    """Read one bounded piece of a transcript and return ``(stream, batch)``."""
    stream = _iter_approved_lines(
        source["root"], relative, budget,
        piece=True, reread=reread, resume=resume, max_lines=max_lines,
        context=("antigravity" if resume is not None and not reread and resume["offset"] else None))  # vendor-ok: source adapter
    batch = read_records(
        source["tool"], stream, config=config,
        source_aliases=[source["alias"]],
        source_root=source["root"],
        attribution=attribution,
        cache_read_field=cache_read_field)
    return stream, batch


def _read_codex_piece(source, relative, config, old, replay, size, left, reasons, *, history=False):
    """Prefer a checked append. Copied history still needs the whole-log proof."""
    used = 0
    resumed = old is not None and not replay
    resume = ({name: old[name] for name in ("dev", "ino", "offset", "digest")}
              if resumed else None)
    if resumed and old["offset"] and old["owner_key"] and not history:
        stream, batch = _read_codex_log(
            source, relative, config, min(MAX_BATCH_BYTES, left), resume=resume, append=True)
        used += stream.bytes_read
        if stream.terminal_reason is not None:
            reasons.add("catching_up")
            return None, None, False, used
        if (stream.resume_failure is None and batch["source_header_valid"]
                and batch["source_owner_key"] == old["owner_key"]
                and batch["fork_evidence"] is None and "source_budget_exceeded" not in batch["issues"]):
            batch["incremental"] = True
            return stream, batch, True, used
    if size > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES) or size > left - used:
        reasons.add("source_too_large" if size > min(MAX_REREAD_BYTES, MAX_RUN_READ_BYTES)
                    else "catching_up")
        return None, None, False, used
    while True:
        budget = min(MAX_REREAD_BYTES, left - used)
        stream, batch = _read_codex_log(source, relative, config, budget, resume=resume)
        used += stream.bytes_read
        if stream.terminal_reason == "source_read_unavailable":
            reasons.add("catching_up")
            return None, None, False, used
        if stream.terminal_reason is not None:
            raise Unavailable(stream.terminal_reason)
        if stream.resume_failure not in {"file_replaced", "cursor_past_end"}:
            break
        reasons.add("resume_failed_" + stream.resume_failure)
        resumed, resume = False, None
    if stream.limit_stop or "source_budget_exceeded" in batch["issues"]:
        reasons.add(_codex_limit_reason(stream, budget) if stream.limit_stop else "source_too_large")
        return None, None, False, used
    if stream.resume_failure is not None:
        reasons.add("resume_failed_" + stream.resume_failure)
        resumed = False
    if resumed:
        batch["first_counted"] = stream.checkpoint_line + 1
    return stream, batch, resumed, used


def _read_increment(source, relative, config, old, replay, left, reasons, attribution, field):
    """Read one ordinary piece and retry a failed bookmark within its allowance."""
    used = 0
    resumed = old is not None and not replay
    resume = ({name: old[name] for name in ("dev", "ino", "offset", "digest")}
              if resumed else None)
    while True:
        budget = min(MAX_BATCH_BYTES, left - used)
        if source["tool"] == "antigravity":  # vendor-ok: source adapter
            stream, batch = _read_antigravity_piece(
                source, relative, config, budget, resume=resume,
                attribution=attribution, cache_read_field=field)
        else:
            stream = _iter_approved_lines(
                source["root"], relative, budget, piece=True, resume=resume,
                context=source["tool"] if resume is not None and resume["offset"] else None)
            batch = read_records(source["tool"], stream, config=config,
                                 source_aliases=[source["alias"]], source_root=source["root"])
        used += stream.bytes_read
        if stream.terminal_reason in {"source_read_unavailable", "source_changed"}:
            reasons.add("catching_up")
            return None, None, False, used
        if stream.terminal_reason is not None:
            if source["tool"] != "antigravity":  # vendor-ok: single-line conversation log
                raise Unavailable(stream.terminal_reason)
            reasons.add("source_too_large")
            return None, None, False, used
        if stream.resume_failure is None:
            return stream, batch, resumed, used
        if source["tool"] == "antigravity" or used >= left:
            reasons.add("catching_up")
            return None, None, False, used
        reasons.add("resume_failed_" + stream.resume_failure)
        resumed, resume = False, None


def _scan_approved_sources(config, prior_cursors, *, starts, now, fold_horizon=None,
                           agent_runs=None, stages=(), recovery=None,
                           retained=(), repair=None):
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
        def _antigravity_attr(conv):
            nonlocal attribution_bytes, total_bytes, attribution_entries
            decided = conversations.get(conv)
            if decided is None:
                if (attribution_bytes + ag_max_bytes > MAX_ATTRIBUTION_RUN_BYTES
                        or total_bytes + ag_max_bytes > MAX_RUN_READ_BYTES
                        or attribution_entries + ag_max_entries
                        > MAX_ATTRIBUTION_RUN_ENTRIES):
                    decided = "wait"
                else:
                    named, unnamed, searched, listed = _conversation_project(
                        source["root"], conv, config["projects"],
                        lead_factor=ag_lead_factor,
                        max_bytes=ag_max_bytes,
                        max_entries=ag_max_entries,
                        declared_projects=declared_projects.get(
                            _scoped_run_key("antigravity", "conversation", conv), ()))
                    attribution_bytes += searched
                    total_bytes += searched
                    attribution_entries += listed
                    decided = (named, unnamed)
                conversations[conv] = decided
            return decided
        if source["tool"] == "antigravity":  # vendor-ok: its own bounded walker
            # Its entries and files charge only the attribution caps, so a large
            # folder here can never fail the refresh for another source.
            files, entries, waiting = enumerate_antigravity(
                source["root"], log_filename=ag_log_filename)
            attribution_entries += entries
            if waiting:
                reasons.add("catching_up")
        else:
            files, entries = enumerate_jsonl(source["root"])
            total_entries += entries
            total_files += len(files)
            if total_entries > MAX_REFRESH_ENTRIES or total_files > MAX_SOURCE_FILES:
                raise Unavailable("source_budget_exceeded")
        # During explicit recovery give retained, unlinked children and
        # their parents first use of the existing allowance. A growing
        # parent may have launched them before the append window.
        history_owners = set()
        if recovery is not None and source["tool"] == "codex":
            for row in retained:
                if (row["run_kind"] == "subagent" and row["delegation"] is None
                        and row["ownership"] == "proven" and source["alias"] in row["source_aliases"]
                        and row["event_key"] in recovery["event_keys"]):
                    history_owners.update((row["session_key"], row["thread_key"]))
            history_owners.discard(None)
            files = sorted(files, key=lambda item: previous.get(
                _digest("cursor", source["alias"], item[0]), {}).get("owner_key") not in history_owners)
        first_batch = len(batches)
        for relative, enumerated in files:
            _beat()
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
            history = (replay and not unchanged and old["owner_key"] in history_owners
                       and old["dev"] == enumerated["dev"] and old["ino"] == enumerated["ino"]
                       and old["size"] <= enumerated["size"] <= min(
                           MAX_REREAD_BYTES, MAX_RUN_READ_BYTES - total_bytes))
            if replay and not unchanged:
                # Use the ordinary updater for an append, replacement or unfinished log.
                reasons.add("retained_recovery_partial")
                replay = False
            conversation = session_key = None
            repair_needed = False
            if source["tool"] == "antigravity":  # vendor-ok: source adapter
                conversation = relative.split("/")[1]
                conv_id = _antigravity_conversation_id(conversation, None)
                session_key = _digest("antigravity", conv_id) if conv_id is not None else None  # vendor-ok: source adapter
                repair_needed = (
                    repair is not None and old is not None
                    and old["offset"] > 0 and old["line"] > 0
                    and session_key is not None and session_key in repair["sessions"]
                )
            if unchanged and not replay and not repair_needed:
                cursors[file_key] = dict(old)
                continue
            if repair_needed:
                if old["offset"] > MAX_REREAD_BYTES or old["line"] > MAX_REREAD_LINES:
                    repair["failed"].add(session_key)
                elif MAX_RUN_READ_BYTES - total_bytes < old["offset"]:
                    reasons.add("catching_up")
                else:
                    if replay:
                        decided = _antigravity_attr(conversation)
                        if decided == "wait":
                            reasons.add("catching_up")
                            repair_attr = None
                        else:
                            repair_attr = {conversation: decided}
                    else:
                        repair_attr = {conversation: (None, "cache_read_repair")}
                    if repair_attr is not None:
                        r_resume = {name: old[name]
                                    for name in ("dev", "ino", "offset", "digest")}
                        r_stream, r_batch = _read_antigravity_piece(
                            source, relative, config, old["offset"],
                            resume=r_resume, reread=True, max_lines=MAX_REREAD_LINES,
                            attribution=repair_attr,
                            cache_read_field=ag_cache_read_field)
                        total_bytes += r_stream.bytes_read
                        if r_stream.terminal_reason in {"source_read_unavailable",
                                                        "source_changed"}:
                            reasons.add("catching_up")
                        elif (r_stream.terminal_reason is not None
                              or r_stream.resume_failure is not None
                              or r_stream.checkpoint_line is None):
                            repair["failed"].add(session_key)
                        else:
                            repair["batches"].setdefault(session_key, []).append(r_batch)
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
                stream, batch, resumed, used = _read_codex_piece(
                    source, relative, config, old, replay, enumerated["size"], remaining, reasons,
                    history=history)
            else:
                attribution = None
                if source["tool"] == "antigravity":  # vendor-ok: one search per conversation
                    decided = _antigravity_attr(conversation)
                    if decided == "wait":
                        reasons.add("catching_up")       # left for the next run
                        if old is not None:
                            cursors[file_key] = dict(old)
                        continue
                    attribution = {conversation: decided}
                stream, batch, resumed, used = _read_increment(
                    source, relative, config, old, replay, remaining, reasons, attribution, ag_cache_read_field)
            total_bytes += used
            if batch is None:
                if old is not None:
                    cursors[file_key] = dict(old)
                continue
            owner = batch.get("source_owner_key")
            if source["tool"] == "claude":
                sessions = batch["launch_sessions"]
                owner = sessions[0] if len(sessions) == 1 else old["owner_key"] if resumed else None
            cursors[file_key] = _piece_cursor(
                source, file_key, stream, old, resumed, owner_key=owner,
                whole_log=source["tool"] == "codex" and not batch.get("incremental"))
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
        if source["tool"] in ("codex", "claude"):
            # An append has a new checked identity. Use its current bookmark
            # when a second read needs context outside the resume window.
            known = {**previous, **cursors}
            dropped = set()
            if source["tool"] == "codex":
                parents, dropped, used = _read_fork_parents(
                    source, config, files, known, batches[first_batch:], total_bytes)
                total_bytes += used
                context_batches.extend(parents)
            extra, del_dropped, del_used = _read_delegation_context(
                source, config, files, known, batches[first_batch:],
                context_batches, retained, total_bytes)
            total_bytes += del_used
            context_batches.extend(extra)
            dropped = dropped | del_dropped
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
    codex_aliases = {source["alias"] for source in config["sources"] if source["tool"] == "codex"}  # vendor-ok: source adapter
    retained_delegations = attach_delegations(
        batches + context_batches, retained, claude_aliases, codex_aliases)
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
    if repair is not None:
        repair["events"] = {
            skey: _merge_event_batches(sbatches)
            for skey, sbatches in repair["batches"].items()
            if skey not in repair["failed"]
        }
    if len(incoming) > MAX_RUN_EVENTS + MAX_NORMALIZED_EVENTS:
        raise Unavailable
    return (incoming, sorted(cursors.values(), key=lambda item: item["file_key"]),
            reasons, verified_forks, fork_conflicts,
            [{"source_alias": alias, "started_at": start_rows[alias]}
             for alias in sorted(start_rows)])


def _refresh_ledger(home, *, report_current_directory=None, recover_recent=False, archive_paths=None):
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
        refused_parts = {}
        models, models_status = load_project_models(config, refused_parts=refused_parts)
        report_project = (_current_report_project(config, report_current_directory)
                          if report_current_directory is not None else None)
        area = _meter_area(home)
        token = _take_lock(area)
        ledger_path = area / LEDGER_NAME
        try:   # a link to a regular file is followed, as the ledger read always did
            old_raw = _kernel().read_regular_bytes(ledger_path, MAX_LEDGER_BYTES, root=area, follow_links=True)
        except FileNotFoundError:
            old_raw = None
        except (OSError, ValueError, _kernel().LifecycleError):
            raise Unavailable("ledger_invalid") from None
        now = _now_utc()
        old_raw = _set_aside_old_ledger(area, ledger_path, old_raw, now)
        prior = load_ledger(old_raw, now)
        (incoming_stages, project_remotes, capture_status,
         stage_skipped_by_alias) = _capture_all_stages(config)
        old_remotes = {row["alias"]: row["remote"] for row in prior["project_remotes"]}
        new_remotes = {row["alias"]: row["remote"] for row in project_remotes}
        changed_remotes = {alias for alias in old_remotes if old_remotes[alias] != new_remotes.get(alias)}
        scan_stages = _merge_stage_history(prior["stages"], incoming_stages, set(new_remotes), changed_remotes)
        recovery = None
        if recover_recent:
            recovery = {"event_keys": {row["event_key"] for row in prior["events"]}}
        ag_field = config["tools"]["antigravity"].get("cache_read_field")  # vendor-ok: source adapter settings
        ag_aliases = {source["alias"] for source in config["sources"]
                      if source["tool"] == "antigravity"}  # vendor-ok: source adapter settings
        target_sessions = _cache_read_targets(prior["events"], ag_field, ag_aliases)
        repair = ({"field": ag_field, "aliases": ag_aliases,
                   "sessions": target_sessions,
                   "batches": {}, "events": {}, "failed": set()}
                  if target_sessions else None)
        runs = {"transcripts": set(), "summaries": set(), "unclassified": 0}
        (incoming_events, cursors, scan_reasons, verified_forks, fork_conflicts,
         starts) = _scan_approved_sources(
            config, prior["cursors"], starts=prior["starts"], now=now,
            fold_horizon=prior["fold_horizon"], agent_runs=runs,
            stages=scan_stages, recovery=recovery, retained=prior["events"],
            repair=repair)
        if repair is not None:
            prior = _fill_unknown_cache_reads(prior, repair)
        if recovery is not None:
            prior, incomplete = recover_retained(prior, recovery, scan_stages, changed_remotes, config)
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
                current_aggregate = project_export_bytes(
                    candidate, config, project["alias"], _models_for(models, project["alias"]), archive_paths)
        partial_reason = next((name for name in ("catching_up", "source_too_large",
                                                 "retained_recovery_partial")
                               if name in candidate["coverage"]["reasons"]
                               and (name != "retained_recovery_partial" or recover_recent)), None)
        output = {"status": "partial" if partial_reason else result,
                  "reason": partial_reason or "none", "events": len(candidate["events"]),
                  "stages": len(candidate["stages"]), "coverage": "unknown"}
        if report_current_directory is not None:
            output["current_project_aggregate"] = current_aggregate
            if report_project is not None:
                part = refused_parts.get(report_project["alias"])
                if part is not None:
                    output["models_config_refused_part"] = part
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
            _release_lock(token)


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


def plan_costs(root, refresh, archive_paths=None):
    """The cost report for the checkout at `root`, as `(report, note, reason)`.

    With `refresh` the Meter reads the logs first. `reason` is None when the report
    is current; otherwise it says in plain words why there is none or why it may be
    out of date. The report is the project aggregate (`cairn-meter-project/4`).

    Promises:
    - Return ``(report, note, reason)`` for the checkout at ``root``; ``reason``
      is None only when the report is current.
    - Return no report, with a plain-words reason, when collection is disabled,
      the checkout is not configured, or a refresh does not produce one.
    - With ``refresh``, read the logs first; never raise for a failed read.
    - For exact archive paths, return every matching plan-step row from
      either a fresh or saved read, or report that costs were unavailable.
    - Explain in the report note that delegated step costs can be estimates.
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
            result = _refresh_ledger(home, report_current_directory=root, archive_paths=archive_paths)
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
            raw = _kernel().read_regular_bytes(
                ledger_path, MAX_LEDGER_BYTES, root=ledger_path.parent, follow_links=True)
            report = json.loads(project_export_bytes(
                raw, config, project["alias"], _models_for(models, project["alias"]), archive_paths,
                saved_at=_now_utc()))
            note = "Saved Meter ledger. Overall coverage is unknown."
        note += " Step costs can include estimates for delegated replies. Test time comes from recorded runs."
        if "retained_recovery_partial" in report["coverage"]["reasons"]:
            note += " Recent attribution recovery was partial."
        if report["untied"]:
            note += f" {report['untied']['events']} project replies have no plan assignment."
        return report, note, None
    except (Unavailable, ValueError, OSError, KeyError, TypeError, _kernel().LifecycleError):
        reason = "Meter report could not be built"
        return None, reason, reason


def _run_saved_day():
    """Render the latest day from the saved ledger without refreshing logs."""
    try:
        home = _fixed_user_home()
        config = load_config(Path(home) / ".cairn" / "meter.json")
        if config is None or not config["enabled"]:
            return "meter day: disabled\n", 0
        project = _current_report_project(config, os.getcwd())
        if project is None:
            return "meter day: project_path_unapproved\n", 5
        ledger_path = _meter_area(home) / LEDGER_NAME
        if not ledger_path.exists():
            return "meter day: ledger_missing\n", 5
        raw = _kernel().read_regular_bytes(
            ledger_path, MAX_LEDGER_BYTES, root=ledger_path.parent, follow_links=True)
        refused_parts = {}
        models, _status = load_project_models(config, refused_parts=refused_parts)
        notes = []
        if "models_config_refused" in refused_parts:
            notes.append(
                f"The price file dev/.cairn/meter-models.json was refused at "
                f"{refused_parts['models_config_refused']}. "
                "See dev/measurement/README.md for the required form.")
        aggregate = project_export_bytes(
            raw, config, project["alias"], _models_for(models, project["alias"]), saved_at=_now_utc())
        report = _report.build_report(json.loads(aggregate), notes)
        return _report.render_day(report), 0
    except Unavailable as exc:
        return f"meter day: {exc.reason or 'unavailable'}\n", 5
    except (ValueError, OSError, KeyError, TypeError, _kernel().LifecycleError):
        return "meter day: unavailable\n", 5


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
        elif "day" in sys.argv[1:]:
            print("meter day: unavailable")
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
    commands.add_parser("day")
    args = parser.parse_args()
    if args.command == "day":
        text, code = _run_saved_day()
        sys.stdout.write(text)
        return code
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
                    part = result.get("models_config_refused_part")
                    if part is not None:
                        args.notes.append(
                            f"The price file dev/.cairn/meter-models.json was refused at {part}. "
                            "See dev/measurement/README.md for the required form.")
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

    enabled_notice = False
    try:
        home = _fixed_user_home()
        config = load_config(home / ".cairn" / "meter.json")
    except Unavailable:
        status, code = "unavailable", 5
    else:
        if config is None or not config["enabled"]:
            status, code = "disabled", 0
        else:
            status, code, enabled_notice = "unavailable", 5, True
    result = {"schema": "cairn-meter-foundation/1", "collection": status,
              "usage": {tool: "unknown" for tool in TOOLS}}
    if args.json:
        print(json.dumps(result, sort_keys=True))
    elif enabled_notice:
        print("meter: enabled; this command reads only the settings and collects nothing, so usage is unknown here. "
              "Run `meter.py refresh --report` to collect and show it.")
    else:
        print(f"meter: {status}; usage remains unknown for all supported tools")
    return code
