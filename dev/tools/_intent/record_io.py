#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent engine — record-I/O subsystem .

The claim-ledger record schema (claim/release dataclasses), the best-effort
atomic JSONL append, and the read-side helpers (active intents, conflict check,
log iteration). Depends only on the shared-core leaf.

## Substrate

The active intent log is a single JSON-lines file at ``dev/intents.jsonl``
(gitignored; the scaffold seeds the entry). Verified linked worktrees use the
main checkout's existing log; other layouts retain their local log. Each line
is one record; two event
types: ``claim`` (``event``, ``id``, ``ts``, ``agent``, ``files``, ``action``,
optional ``stem``) and ``release`` (``event``, ``id``, ``ts``, optional
``commit``). Active intents = claims without a matching release event (matched by
shared ``id``).

## Atomicity -- best-effort, filesystem-dependent

Concurrent appenders rely on the **implementation shape**, NOT on a POSIX
guarantee:

* ``os.open(path, O_WRONLY | O_APPEND | O_CREAT)`` -- the kernel positions every
  write at current EOF.
* A single ``os.write(fd, bytes)`` call per record, payload < 512 bytes (a
  conservative small-write floor).
* No buffered-writer layer (text-mode ``open(..., 'a')`` would emit multiple
  ``write(2)`` calls and break the atomicity).

This is **best-effort and filesystem-dependent**. POSIX specifies atomic appends
for pipes/FIFOs under ``PIPE_BUF``, *not* for regular files; the small
single-``write`` shape is non-interleaving on the **local** filesystems this
tooling is exercised on (APFS, ext4, xfs, btrfs). It is **not** guaranteed on
**networked or overlay** filesystems -- NFS, SMB/CIFS, Windows network shares,
and container overlay FS can interleave or reorder appends. A team running the
intent log on such a filesystem, or at very high concurrency, should treat the
append as advisory and prefer a local checkout for the ``dev/`` tree.

Promises:
- Write bounded claim, release and stage records and read their active state.
- Report malformed records in strict reads and retain active claims during pruning.
- Refuse to prune when the ledger changes during the prune; write the pruned log by a fresh sibling renamed
  into place, so a link at the log's name is replaced, not written through, and a failed prune leaves no temporary file.
"""
from __future__ import annotations

import dataclasses
import datetime
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Sequence

from .shared import (
    INTENTS_LOG_PATH, _SHARED_INTENTS_LOG_PATH, _kernel, claim_covers, claim_entry, claim_name,
)


class _LedgerChanged(Exception):
    """The log grew or shrank while a prune was being written."""


#: Conservative per-record size cap.  Records at or below this size stay
#: inside the small-write window local filesystems respect for
#: non-interleaved concurrent appends; larger records are rejected with
#: a precise diagnostic.
RECORD_SIZE_CAP = 512

#: Upper bound on individual stage plan/step name length before JSON wrapping.
STAGE_NAME_MAX_CHARS = 2048
ARCHIVE_STAGE_END = "cairn-internal/archive-stage-end"

#: Sentinel names reserved for unattributed/overflow meter buckets.
STAGE_RESERVED_NAMES = frozenset({
    "untied",
    "before run tracking",
    "before_run_tracking",
    "other",
})

_HEX64_RE = re.compile(r"[0-9a-f]{64}")



def _linked(path: Path) -> bool:
    """Whether a link lies on the path; a missing or linked session kernel refuses like a linked path."""
    try:
        return _kernel().path_has_link(path)
    except RuntimeError as exc:           # LifecycleError: kernel unusable, or the path cannot be checked
        raise OSError(f"cannot check the path for links: {exc}") from exc

def validate_stage_name(value: object, *, field: str = "name") -> str:
    """Validate and return a safe POSIX-relative plan or step name.

    Rejects non-strings, empty names, leading/trailing whitespace, names longer
    than :data:`STAGE_NAME_MAX_CHARS`, C0/DEL/C1 control characters, backslashes,
    drive colons, leading slashes, ``.``/``..``/empty segments, non-normalized
    paths, and reserved reporting sentinels.
    """
    if not isinstance(value, str):
        raise ValueError(f"stage {field} must be a string")
    if not value or value != value.strip():
        raise ValueError(f"stage {field} must be non-empty without surrounding whitespace")
    if len(value) > STAGE_NAME_MAX_CHARS:
        raise ValueError(
            f"stage {field} exceeds {STAGE_NAME_MAX_CHARS} characters"
        )
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in value):
        raise ValueError(f"stage {field} contains control characters")
    if value.startswith("/") or "\\" in value or ":" in value:
        raise ValueError(f"stage {field} must be a safe POSIX-relative path")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts) or "/".join(parts) != value:
        raise ValueError(f"stage {field} contains disallowed path segments")
    if value in STAGE_RESERVED_NAMES:
        raise ValueError(f"stage {field} cannot use reserved sentinel name {value!r}")
    return value


@dataclasses.dataclass(frozen=True)
class ClaimRecord:
    """A ``claim`` event in the intent log."""

    id: str
    ts: str
    agent: str
    files: List[str]
    action: str
    stem: Optional[str] = None
    #: Exact lifecycle document (proposal, plan or strategy) whose archive
    #: commit releases this claim; ``None`` for an ordinary claim.
    hold: Optional[str] = None
    event: str = "claim"

    def to_dict(self) -> Dict[str, object]:
        d: Dict[str, object] = {
            "event": self.event,
            "id": self.id,
            "ts": self.ts,
            "agent": self.agent,
            "files": list(self.files),
            "action": self.action,
        }
        if self.stem is not None:
            d["stem"] = self.stem
        if self.hold is not None:
            d["hold"] = self.hold
        return d


@dataclasses.dataclass(frozen=True)
class ReleaseRecord:
    """A ``release`` event in the intent log."""

    id: str
    ts: str
    commit: Optional[str] = None
    event: str = "release"

    def to_dict(self) -> Dict[str, object]:
        d: Dict[str, object] = {
            "event": self.event,
            "id": self.id,
            "ts": self.ts,
        }
        if self.commit is not None:
            d["commit"] = self.commit
        return d


@dataclasses.dataclass(frozen=True)
class StageRecord:
    """A ``stage`` event declaring active plan/step for one run."""

    ts: str
    run: str
    plan: str
    step: str
    event: str = "stage"

    def to_dict(self) -> Dict[str, object]:
        return {
            "event": self.event,
            "ts": self.ts,
            "run": self.run,
            "plan": self.plan,
            "step": self.step,
        }


def _record_bytes(record_dict: Dict[str, object]) -> bytes:
    """Serialize a record dict to a single JSON line + ``\\n``, UTF-8.

    Raises ``ValueError`` when the encoded record meets or exceeds
    :data:`RECORD_SIZE_CAP`, with a diagnostic naming the cap, the
    actual size, and a remediation.
    """
    line = json.dumps(record_dict, separators=(",", ":"), ensure_ascii=False)
    payload = (line + "\n").encode("utf-8")
    if len(payload) >= RECORD_SIZE_CAP:
        if record_dict.get("event") == "stage":
            raise ValueError(
                f"stage record is {len(payload)} bytes; cap is "
                f"{RECORD_SIZE_CAP} bytes. Use shorter --plan / --step names."
            )
        files = record_dict.get("files") or []
        files_bytes = len(json.dumps(files).encode("utf-8"))
        action = record_dict.get("action") or ""
        action_bytes = len(json.dumps(action).encode("utf-8"))
        dominant = "paths" if files_bytes >= action_bytes else "action"
        raise ValueError(
            f"intent record is {len(payload)} bytes; cap is "
            f"{RECORD_SIZE_CAP} bytes. Dominant contributor: "
            f"{dominant} ({files_bytes} bytes paths / "
            f"{action_bytes} bytes action). Consider a shorter --action "
            f"and/or passing --stem <topic> to substitute a short topic "
            f"key for verbose action text."
        )
    return payload


class _ShortAppend(OSError):
    """The ledger may contain an incomplete final record."""


def append_record(
    record_dict: Dict[str, object],
    *,
    log_path: Optional[Path] = None,
) -> None:
    """Append one record to the active intent log (best-effort atomic).

    Uses ``os.open(O_WRONLY | O_APPEND | O_CREAT)`` + a single
    ``os.write`` of a < cap payload, no buffered-writer layer.  Raises
    ``ValueError`` for over-cap records; raises ``IOError`` on the
    should-never-happen partial-write case so the failure surfaces
    loudly.

    Promises:
    - Append one record to the intent log with a single write, creating the log
      but not the shared claims folder.
    - Raise ``ValueError`` for a record over the size cap, ``OSError`` for a
      missing or linked shared claims folder, and ``IOError`` on a partial write.
    """
    target = log_path if log_path is not None else INTENTS_LOG_PATH
    # The CLI also passes the cached default explicitly. Never recreate its
    # shared parent after import, or follow a replacement link there.
    if target == _SHARED_INTENTS_LOG_PATH:
        if _linked(target.parent) or not target.parent.is_dir():
            raise OSError("shared claims directory is missing or linked; refusing append")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
    payload = _record_bytes(record_dict)
    fd = os.open(str(target),
                 os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_BINARY", 0),
                 0o644)
    try:
        written = os.write(fd, payload)
        if written != len(payload):
            raise _ShortAppend(
                f"partial write to {target}: wrote {written} of "
                f"{len(payload)} bytes; stop appending and repair the "
                f"malformed claims ledger before retrying"
            )
    finally:
        os.close(fd)


def generate_id(agent: str, ts: datetime.datetime) -> str:
    """Build a claim id: ``<agent>-<YYYYMMDD>T<HHMMSS>-<microsecond>``.

    The microsecond suffix guarantees per-call uniqueness within one
    agent's same-second issuances.
    """
    safe_agent = agent.replace("/", "-").replace(" ", "-").lower()
    return (
        f"{safe_agent}-{ts.strftime('%Y%m%dT%H%M%S')}-"
        f"{ts.microsecond:06d}"
    )


def write_claim(
    *,
    agent: str,
    files: Sequence[str],
    action: str,
    stem: Optional[str] = None,
    hold: Optional[str] = None,
    ts: Optional[datetime.datetime] = None,
    log_path: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> ClaimRecord:
    """Append a claim record; return the :class:`ClaimRecord`."""
    if ts is None:
        ts = datetime.datetime.now().astimezone()
    normalized_files = [claim_entry(p, repo_root=repo_root) for p in files]
    claim_id = generate_id(agent, ts)
    record = ClaimRecord(
        id=claim_id,
        ts=ts.isoformat(),
        agent=agent,
        files=normalized_files,
        action=action,
        stem=stem,
        hold=hold,
    )
    try:
        _record_bytes(record.to_dict())
    except ValueError:
        if len(normalized_files) < 2:
            raise
        spans = []
        span_files: List[str] = []
        for path in normalized_files:
            span = dataclasses.replace(record, id=f"{claim_id}::{len(spans) + 1}",
                                       files=[*span_files, path])
            try:
                _record_bytes(span.to_dict())
            except ValueError:
                if not span_files:
                    raise
                spans.append(dataclasses.replace(span, files=span_files))
                span_files = [path]
                _record_bytes(dataclasses.replace(span, id=f"{claim_id}::{len(spans) + 1}",
                                                  files=span_files).to_dict())
            else:
                span_files = span.files
        spans.append(dataclasses.replace(record, id=f"{claim_id}::{len(spans) + 1}",
                                        files=span_files))
        try:
            for span in spans:
                append_record(span.to_dict(), log_path=log_path)
        except _ShortAppend as exc:
            raise _ShortAppend(f"cannot finish claim {claim_id}: {exc}; "
                               "then release that ID") from exc
        except OSError as exc:
            raise ValueError(f"cannot finish claim {claim_id}; release that ID "
                             f"to recover any recorded spans: {exc}") from exc
    else:
        append_record(record.to_dict(), log_path=log_path)
    return record


def write_release(
    *,
    claim_id: str,
    ts: Optional[datetime.datetime] = None,
    commit: Optional[str] = None,
    log_path: Optional[Path] = None,
) -> ReleaseRecord:
    """Append a release record; return the :class:`ReleaseRecord`."""
    if ts is None:
        ts = datetime.datetime.now().astimezone()
    record = ReleaseRecord(id=claim_id, ts=ts.isoformat(), commit=commit)
    append_record(record.to_dict(), log_path=log_path)
    return record


def write_stage(
    *,
    run: str,
    plan: str,
    step: str,
    ts: Optional[datetime.datetime] = None,
    log_path: Optional[Path] = None,
) -> StageRecord:
    """Append a ``stage`` event for a hashed run id; return :class:`StageRecord`."""
    if not isinstance(run, str) or not _HEX64_RE.fullmatch(run):
        raise ValueError("stage run must be a 64-character lowercase hex digest")
    safe_plan = validate_stage_name(plan, field="plan")
    safe_step = validate_stage_name(step, field="step")
    if ts is None:
        stamp_dt = datetime.datetime.now(datetime.timezone.utc)
    elif ts.tzinfo is None:
        stamp_dt = ts.replace(tzinfo=datetime.timezone.utc)
    else:
        stamp_dt = ts.astimezone(datetime.timezone.utc)
    record = StageRecord(
        ts=stamp_dt.isoformat().replace("+00:00", "Z"),
        run=run,
        plan=safe_plan,
        step=safe_step,
    )
    append_record(record.to_dict(), log_path=log_path)
    return record


def _strict_record(value: object, line_no: int) -> Dict[str, object]:
    """Validate one claims-ledger record for the advisory NEXT reader."""
    if not isinstance(value, dict):
        raise ValueError(f"claims line {line_no} is not an object")
    event = value.get("event")
    if event == "stage":
        if set(value) != {"event", "ts", "run", "plan", "step"}:
            raise ValueError(f"claims line {line_no} has invalid stage fields")
        ts_val = value["ts"]
        if not isinstance(ts_val, str) or not ts_val.strip():
            raise ValueError(f"claims line {line_no} has an invalid ts")
        try:
            datetime.datetime.fromisoformat(ts_val.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError(f"claims line {line_no} has an invalid timestamp") from exc
        if not isinstance(value["run"], str) or not _HEX64_RE.fullmatch(value["run"]):
            raise ValueError(f"claims line {line_no} has an invalid run")
        validate_stage_name(value["plan"], field="plan")
        validate_stage_name(value["step"], field="step")
        return value
    required = {"claim": ("id", "ts", "agent", "files", "action"),
                "release": ("id", "ts")}
    if not isinstance(event, str) or event not in required:
        raise ValueError(f"claims line {line_no} has an unknown event")
    for field in required[event]:
        if field not in value:
            raise ValueError(f"claims line {line_no} is missing {field}")
    for field in ("id", "ts"):
        item = value[field]
        if not isinstance(item, str) or not item.strip():
            raise ValueError(f"claims line {line_no} has an invalid {field}")
    try:
        datetime.datetime.fromisoformat(str(value["ts"]).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"claims line {line_no} has an invalid timestamp") from exc
    if event == "claim":
        for field in ("agent", "action"):
            item = value[field]
            if not isinstance(item, str) or not item.strip():
                raise ValueError(f"claims line {line_no} has an invalid {field}")
        files = value["files"]
        if (not isinstance(files, list) or not files
                or any(not isinstance(path, str) or not path.strip()
                       for path in files)):
            raise ValueError(f"claims line {line_no} has invalid files")
        if "stem" in value and value["stem"] is not None and not isinstance(
                value["stem"], str):
            raise ValueError(f"claims line {line_no} has an invalid stem")
        if "hold" in value and value["hold"] is not None and not isinstance(
                value["hold"], str):
            raise ValueError(f"claims line {line_no} has an invalid hold")
    elif "commit" in value and value["commit"] is not None and not isinstance(
            value["commit"], str):
        raise ValueError(f"claims line {line_no} has an invalid commit")
    return value


def read_log(log_path: Optional[Path] = None, *, strict: bool = False
             ) -> List[Dict[str, object]]:
    """Read every record; best-effort callers skip malformed lines.

    ``strict=True`` is reserved for NEXT: it refuses missing/linked inputs,
    duplicate JSON keys, malformed records and unknown event types.

    Promises:
    - Return the log's records in order; a missing log gives an empty list and
      best-effort mode skips a malformed line.
    - With ``strict``, raise ``OSError`` for a missing, linked, non-regular or
      changed log, and refuse duplicate keys, malformed records and unknown event
      types.
    """
    target = log_path if log_path is not None else INTENTS_LOG_PATH
    if strict:
        if _linked(target):
            raise OSError("claims ledger path is missing or linked")
        try:
            before = os.lstat(target)
        except OSError as exc:
            raise OSError("claims ledger is missing or unreadable") from exc
        if not stat.S_ISREG(before.st_mode):
            raise OSError("claims ledger is not a regular file")
        flags = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
                 | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
        fd = os.open(target, flags)
        try:
            opened = os.fstat(fd)
            if _linked(target):
                raise OSError("claims ledger path changed or is linked")
            after = os.lstat(target)
            identity = (before.st_dev, before.st_ino)
            if (not stat.S_ISREG(opened.st_mode) or not stat.S_ISREG(after.st_mode)
                    or (opened.st_dev, opened.st_ino) != identity
                    or (after.st_dev, after.st_ino) != identity):
                raise OSError("claims ledger changed during open")
            fh = os.fdopen(fd, "rb")
            fd = -1
        finally:
            if fd != -1:
                os.close(fd)
    elif not target.exists():
        return []
    else:
        fh = target.open("rb")
    records: List[Dict[str, object]] = []
    with fh:
        for line_no, raw_line in enumerate(fh, start=1):
            try:
                line = raw_line.decode("utf-8") if isinstance(raw_line, (bytes, bytearray)) else raw_line
                stripped = line.strip()
                if not stripped:
                    continue
                if strict:
                    def no_duplicate_keys(pairs):
                        record = {}
                        for key, value in pairs:
                            if key in record:
                                raise ValueError("duplicate JSON key")
                            record[key] = value
                        return record
                    value = json.loads(stripped, object_pairs_hook=no_duplicate_keys)
                    records.append(_strict_record(value, line_no))
                else:
                    value = json.loads(stripped)
                    if not isinstance(value, dict):
                        raise ValueError("intent log line is not an object")
                    records.append(value)
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                if strict:
                    raise ValueError(f"claims line {line_no} is malformed") from exc
                sys.stderr.write(
                    f"intent: skipping malformed line {line_no} in "
                    f"{target}: {exc}\n"
                )
                continue
    return records


#: A claim stops counting as active this many days after it was made, whether or
#: not it was released. Nobody works on one file for more than a week, so an older
#: claim is a leftover, not live work; a wrongly cleared claim costs one collision
#: that is almost always easy to mitigate. Change the period here only: every
#: reader (list, the overlap warning, the unclaimed check, the commit hook and
#: prune) goes through this module. This sits here, not in ``conflict``, because
#: ``conflict`` imports this module.
CLAIM_EXPIRY_DAYS = 7


def _parse_record_ts(text: object) -> Optional[datetime.datetime]:
    """Parse a record timestamp as an aware datetime; ``None`` when unreadable."""
    if not isinstance(text, str) or not text:
        return None
    try:
        when = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    return when.replace(tzinfo=datetime.timezone.utc) if when.tzinfo is None \
        else when


def claim_has_expired(claim: Dict[str, object],
                      now: Optional[datetime.datetime] = None) -> bool:
    """True when *claim* was made more than :data:`CLAIM_EXPIRY_DAYS` ago.

    An unreadable timestamp is not treated as expired: keeping a claim is the
    safe mistake here, the same choice the prune path makes.
    """
    when = _parse_record_ts(claim.get("ts"))
    if when is None:
        return False
    reference = now if now is not None else datetime.datetime.now(
        datetime.timezone.utc)
    return reference - when > datetime.timedelta(days=CLAIM_EXPIRY_DAYS)


def active_intents(log_path: Optional[Path] = None) -> List[Dict[str, object]]:
    """Return the claim records that lack a matching release and have not expired."""
    claims, released = _claim_state(read_log(log_path=log_path))
    now = datetime.datetime.now(datetime.timezone.utc)
    return [claim for cid, claim in claims.items()
            if cid not in released and not claim_has_expired(claim, now)]


def _claim_state(records: Sequence[Dict[str, object]]):
    released_ids = set()
    claims_by_id: Dict[str, Dict[str, object]] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        event = record.get("event")
        if event == "stage":
            continue
        rid = record.get("id")
        if not isinstance(rid, str):
            continue
        if event == "release":
            released_ids.add(rid)
        elif event == "claim":
            claims_by_id[rid] = record
    return claims_by_id, released_ids


def _claim_span_base(record: Dict[str, object]) -> Optional[str]:
    """Recognize generated span IDs without treating legacy IDs as groups."""
    base, _, suffix = str(record.get("id", "")).rpartition("::")
    agent, timestamp = record.get("agent"), record.get("ts")
    if (not re.fullmatch(r"[1-9][0-9]*", suffix)
            or not isinstance(agent, str) or not isinstance(timestamp, str)):
        return None
    try:
        stored_base = generate_id(agent, datetime.datetime.fromisoformat(timestamp))
    except ValueError:
        return None
    return base if base == stored_base else None


def _release_group(claim_id: str, claims: Dict[str, Dict[str, object]]):
    exact = claims.get(claim_id)
    base = _claim_span_base(exact) if exact is not None else claim_id
    if base is not None and base not in claims:
        siblings = [row for row in claims.values() if _claim_span_base(row) == base]
        if len({row["agent"] for row in siblings}) == 1:
            return siblings
    return [exact] if exact is not None else []


#: Default age, in days, past which a RELEASED claim/release pair is garbage on
#: the coordination surface.  Sited to mirror ``lifecycle``'s
#: ``_REFLECTION_GRACE_DAYS``; the two windows are independent on purpose (a
#: reflection is a document, a claim is a lock).
DEFAULT_PRUNE_GRACE_DAYS = 30

#: How recent an *unreleased* claim must be to count as a **live session** and
#: refuse a prune.  Mirrors ``conflict.DEFAULT_CLAIM_TTL_HOURS`` -- the value
#: that module already uses to decide a claim is fresh enough to block a commit.
#: Duplicated as a literal rather than imported because ``conflict`` imports
#: *this* module; the layering runs one way.
#:
#: **Why this is not "any unreleased claim".**  A never-released claim IS active
#: by :func:`active_intents`, so refusing on any active claim would make
#: :func:`prune_released_pairs` refuse forever in exactly the repositories that
#: need it -- and would make its ``stale_unreleased`` report unreachable.  The
#: distinction that matters is *live appender* (refuse; a rewrite could lose its
#: claim) versus *dead lock* (report it, keep it, prune around it).
LIVE_CLAIM_HOURS = 4.0


def prune_released_pairs(
    *,
    older_than_days: int = DEFAULT_PRUNE_GRACE_DAYS,
    log_path: Optional[Path] = None,
    now: Optional[datetime.datetime] = None,
    dry_run: bool = False,
    live_within_hours: float = LIVE_CLAIM_HOURS,
) -> Dict[str, object]:
    """Drop ``claim``+``release`` **pairs** whose release is older than N days.

    The intent log is a *coordination surface*, not an archive: it is gitignored,
    shared by verified worktrees of one clone, and answers "who holds which paths right
    now".  A released pair from a month ago answers nothing, and
    :func:`active_intents` replays the whole file on the pre-commit path, so
    growth is a cost on the most frequent operation in the project.

    **Three invariants, each load-bearing and each tested:**

    1. **Pairwise, never a lone release.**  :func:`active_intents` derives the
       active set as *claims minus released ids*.  Removing a release while its
       claim survives would **resurrect that claim as active** and block its
       paths forever, with no release left to match it.  A pair is therefore
       eligible only when **both** records are present, and both leave together.
       The observable consequence: this function can never *increase* the active
       set, and can never change it at all.
    2. **An unreleased claim is never deleted, unless it has expired.**  A
       month-old claim with no release means a session died holding a lock.  That
       is a bug signal and it is what blocks other agents; deleting it would make
       the surface tidier and the coordination worse.  Such claims are
       **reported** in ``stale_unreleased`` for the caller to surface, and left in
       place.  The one exception is a claim past :data:`CLAIM_EXPIRY_DAYS`: it has
       already ended (see :func:`active_intents`), so the grace window treats it as
       released and drops its claim line.
    3. **A line that cannot be parsed is never dropped.**  :func:`read_log`
       skips malformed lines with a warning; rebuilding the file from its output
       would silently delete them.  This function walks **raw lines** and
       preserves anything it cannot parse, byte for byte.

    **The concurrency residual, stated accurately.**  Rewriting is in tension
    with this module's lock-free append path (see the Atomicity note above).  A
    record appended between the snapshot and the replace does not survive it.
    Three things narrow that, and none of them closes it:

    * the caller is the **full handoff**, which by operating rule is the
      session-day's **last** act, run after other sessions have ended -- so the
      window is *quiet*, not merely narrow.  That rule is a precondition of this
      function, stated where the handoff owner reads it (``session-end``'s
      ``SKILL.md``, step 1);
    * a claim held within *live_within_hours* refuses the prune outright;
    * the ledger's size is re-checked immediately before the replace, so a
      detected concurrent append **skips** the prune rather than dropping it.

    What a missed window costs is **one advisory record**, degrading a collision
    *warning*.  This file is not a mutual-exclusion lock and never was -- the
    Atomicity note above says appends are best-effort and advisory.  An earlier
    draft of this docstring called a lost claim "a lost lock"; that overstated
    it, and the overstatement is what made a scratch-file cleanup look like a
    concurrency-critical change.

    **The consequence is bounded, and the bound is structural.**  A claim past
    ``conflict.DEFAULT_CLAIM_TTL_HOURS`` is *stale*: it still warns but never
    **blocks** a commit, so an abandoned session cannot wedge anyone.  This
    function refuses on any unreleased claim *newer* than that same horizon.
    The two numbers are deliberately equal, so a release lost to the window can
    only belong to a claim already past the blocking horizon.  The worst case is
    therefore a warning row that does not clear -- not a blocked commit -- on a
    gitignored advisory file with no provenance role, correctable by
    appending one release line.  What is at risk is *wasted effort*, which is
    also the entire hazard this surface exists to reduce.

    Note the refusal is scoped to a **recent** unreleased claim, not to any
    active one: every unreleased claim is active by :func:`active_intents`, so
    refusing on all of them would refuse forever.

    Returns a report dict; writes nothing when *dry_run*.

    Promises:
    - Return a report dict; with ``dry_run`` write nothing.
    - Drop a claim and its release only together and only when the release is
      older than ``older_than_days``; never drop a lone release or an unreleased
      claim that has not expired, and keep any line it cannot parse byte for byte.
    - Refuse (``refused`` is set, nothing written) while any unreleased claim is
      newer than ``live_within_hours`` or its ts cannot be parsed, and skip the
      write if the log grew during the prune.
    """
    target = log_path if log_path is not None else INTENTS_LOG_PATH
    report: Dict[str, object] = {
        "path": str(target), "pruned_pairs": 0, "pruned_stages": 0,
        "pruned_lines": 0, "kept_lines": 0, "unparseable_kept": 0,
        "stale_unreleased": [], "refused": None, "dry_run": bool(dry_run),
    }
    if not target.exists():
        return report

    raw_bytes = target.read_bytes()
    raw_lines = raw_bytes.splitlines(keepends=True)

    # Parse what we can; remember which raw index each parsed dict came from.
    parsed: List[tuple] = []          # (index, record dict)
    unparseable: set = set()
    for idx, raw_line in enumerate(raw_lines):
        if not raw_line.strip():
            continue
        try:
            obj = json.loads(raw_line.decode("utf-8").strip())
        except (UnicodeDecodeError, json.JSONDecodeError):
            unparseable.add(idx)
            continue
        if not isinstance(obj, dict):
            unparseable.add(idx)
            continue
        parsed.append((idx, obj))

    releases: Dict[str, str] = {}     # id -> release ts
    claims: Dict[str, Dict[str, object]] = {}
    for _idx, rec in parsed:
        if rec.get("event") == "stage":
            continue
        rid = rec.get("id")
        if not isinstance(rid, str):
            continue
        if rec.get("event") == "release":
            ts = rec.get("ts")
            releases[rid] = ts if isinstance(ts, str) else ""
        elif rec.get("event") == "claim":
            claims[rid] = rec

    reference = now if now is not None else datetime.datetime.now(
        datetime.timezone.utc)
    cutoff = reference - datetime.timedelta(days=older_than_days)
    live_edge = reference - datetime.timedelta(hours=live_within_hours)

    def _parse_ts(ts_text: object) -> Optional[datetime.datetime]:
        if not isinstance(ts_text, str) or not ts_text:
            return None
        try:
            when = datetime.datetime.fromisoformat(ts_text.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            return None
        return when.replace(tzinfo=datetime.timezone.utc) if when.tzinfo is None \
            else when

    # Refuse only for a claim recent enough to be a LIVE session,
    # because a rewrite can lose a record such a session is appending.  An old
    # unreleased claim is a dead lock, not an appender -- it is reported below.
    live_ids = []
    for rid, claim in claims.items():
        if rid in releases:
            continue
        when = _parse_ts(claim.get("ts"))
        if when is None or when >= live_edge:
            live_ids.append(rid)      # unparseable ts counts as live: fail-safe
    if live_ids:
        report["refused"] = (
            f"{len(live_ids)} claim(s) held within the last "
            f"{live_within_hours}h -- a live session may be appending; run this "
            f"only at a quiet serialization point"
        )
        report["kept_lines"] = len(raw_lines)
        return report

    def _older(ts_text: object) -> bool:
        """True when *ts_text* parses and predates the cutoff.  An unparseable
        or absent timestamp is treated as NOT old -- fail-safe, since the cost
        of keeping a record is bytes and the cost of dropping one is a lock."""
        when = _parse_ts(ts_text)
        return when is not None and when < cutoff

    prunable = {rid for rid, ts in releases.items()
                if rid in claims and _older(ts)}

    # An unreleased claim past CLAIM_EXPIRY_DAYS has ended: active_intents no
    # longer counts it. Prune treats it as released at the moment it expired, so
    # its claim line drops once that moment is past the grace window. Only the
    # claim line goes; an expired claim is not active, so removing it cannot
    # change the active set.
    ended = {}
    for rid, claim in claims.items():
        if rid in releases or not claim_has_expired(claim, reference):
            continue
        when = _parse_ts(claim.get("ts"))
        if when is not None:
            ended[rid] = when + datetime.timedelta(days=CLAIM_EXPIRY_DAYS)
    prunable |= {rid for rid, when in ended.items() if when < cutoff}

    # Invariant 2: report, never delete, except an expired claim (above).
    for rid, claim in claims.items():
        if rid in releases or rid in ended:
            continue
        if _older(claim.get("ts")):
            report["stale_unreleased"].append({
                "id": rid, "agent": claim.get("agent"),
                "ts": claim.get("ts"), "files": claim.get("files"),
            })

    stage_drops = {idx for idx, rec in parsed
                   if rec.get("event") == "stage" and _older(rec.get("ts"))}
    drop_indices = {idx for idx, rec in parsed
                    if isinstance(rec.get("id"), str)
                    and rec["id"] in prunable
                    and rec.get("event") in ("claim", "release")} | stage_drops
    # Invariant 3: never drop what we could not parse.
    drop_indices -= unparseable

    report["pruned_pairs"] = len(prunable)
    report["pruned_stages"] = len(stage_drops - unparseable)
    report["pruned_lines"] = len(drop_indices)
    report["kept_lines"] = len(raw_lines) - len(drop_indices)
    report["unparseable_kept"] = len(unparseable)

    if dry_run or not drop_indices:
        return report

    kept = [ln for idx, ln in enumerate(raw_lines) if idx not in drop_indices]
    payload = b"".join(kept)

    # Concurrency residual, narrowed rather than solved.  Ordinary
    # claim/release appends are lock-free by design -- see this module's
    # Atomicity note -- so a record appended between the snapshot above and the
    # replace below would not survive it.  Re-checking the size immediately
    # before the replace turns "silently dropped" into "prune skipped, try
    # again next handoff", which is the right trade for an **advisory**
    # coordination hint in a gitignored file.  It does not eliminate the window,
    # and this comment does not pretend it does: a write landing between this
    # check and the rename is still lost.  What is lost is one advisory
    # record, degrading a collision *warning* -- not a mutual-exclusion lock,
    # which this file has never been.
    def unchanged() -> None:
        if target.stat().st_size != len(raw_bytes):
            raise _LedgerChanged

    try:
        # A fresh sibling, created exclusively and renamed over the log: a link at
        # the log's name is replaced, never written through, and a failed prune
        # leaves no temporary file.
        _kernel().write_replacing(target, payload, before_replace=unchanged)
    except _LedgerChanged:
        report["refused"] = (
            "the ledger changed while pruning -- skipped, so no concurrent "
            "append is dropped; it will be retried next time"
        )
        report["pruned_pairs"] = 0
        report["pruned_stages"] = 0
        report["pruned_lines"] = 0
        report["kept_lines"] = len(raw_lines)
    return report


def conflict_check(
    files: Sequence[str],
    *,
    log_path: Optional[Path] = None,
    repo_root: Optional[Path] = None,
) -> List[Dict[str, object]]:
    """Return active intents whose file set intersects ``files``."""
    query = {claim_name(p, repo_root=repo_root) for p in files}
    query.discard("")
    if not query:
        return []
    hits: List[Dict[str, object]] = []
    for claim in active_intents(log_path=log_path):
        claim_files = claim.get("files") or []
        if not isinstance(claim_files, list):
            continue
        stored = [str(f) for f in claim_files]
        if any(claim_covers(e, q) or claim_covers(q, e)
               for e in stored for q in query):
            hits.append(claim)
    return hits


def iter_log(log_path: Optional[Path] = None) -> Iterator[Dict[str, object]]:
    """Yield dict records one at a time; same forgiveness as :func:`read_log`."""
    target = log_path if log_path is not None else INTENTS_LOG_PATH
    if not target.exists():
        return
    with target.open("rb") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                value = json.loads(stripped.decode("utf-8"))
                if not isinstance(value, dict):
                    raise ValueError("intent log line is not an object")
                yield value
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                sys.stderr.write(
                    f"intent: skipping malformed line {line_no} in "
                    f"{target}: {exc}\n"
                )
                continue
