# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Line readers for the provider logs the Meter is allowed to read.

Promises:
- Read only files under an approved root, never through a link.
- Cut a log into complete lines, and refuse a line over the limit.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
import uuid
from pathlib import Path

from .config import (
    MAX_ANTIGRAVITY_CONVERSATIONS,
    MAX_ATTRIBUTION_RUN_ENTRIES,
    MAX_BATCH_BYTES,
    MAX_BATCH_LINES,
    MAX_LINE,
    MAX_REFRESH_ENTRIES,
    MAX_REREAD_BYTES,
    MAX_REREAD_LINES,
    MAX_SOURCE_FILES,
    MAX_SOURCE_ROOT_DEPTH,
    Unavailable,
    _O_BINARY,
    _O_NOFOLLOW,
    _kernel,
    _text,
)


def enumerate_jsonl(root):
    """Walk one configured root: regular `.jsonl` files, skipping links and redirected folders.

    Promises:
    - Return the sorted regular ``.jsonl`` files under one root, each with its
      device, inode, size and times, and the number of entries looked at.
    - Skip links and redirected folders.
    - Raise ``Unavailable`` for an unreadable root or when the entry, file or
      depth budget is exceeded.
    """
    files, entries = [], 0
    stack = [(str(root), "", 0)]
    try:
        while stack:
            directory, prefix, depth = stack.pop()
            with os.scandir(directory) as scan:
                for entry in scan:
                    entries += 1
                    if entries > MAX_REFRESH_ENTRIES:
                        raise Unavailable("source_budget_exceeded")
                    name = entry.name
                    relative = f"{prefix}/{name}" if prefix else name
                    info = entry.stat(follow_symlinks=False)
                    if _kernel().linked(info):
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        if depth >= MAX_SOURCE_ROOT_DEPTH:
                            raise Unavailable("source_budget_exceeded")
                        stack.append((entry.path, relative, depth + 1))
                    elif stat.S_ISREG(info.st_mode) and name.endswith(".jsonl"):
                        info = os.lstat(entry.path)       # a directory entry has no file id on Windows
                        files.append((relative, {
                            "dev": info.st_dev, "ino": info.st_ino,
                            "size": info.st_size, "mtime_ns": info.st_mtime_ns,
                            "ctime_ns": info.st_ctime_ns,
                        }))
                        if len(files) > MAX_SOURCE_FILES:
                            raise Unavailable("source_budget_exceeded")
    except Unavailable:
        raise
    except (OSError, ValueError, TypeError):
        raise Unavailable from None
    files.sort(key=lambda item: item[0])
    return files, entries


def enumerate_conversations(root, *, log_filename="transcript.jsonl"):  # vendor-ok: walk the one folder shape the tool writes
    """List one antigravity root's logs by fixed names: `brain/<uuid>/.system_generated/logs/<log_filename>`.

    Every path is built from those fixed names and listed conversation ids,
    never from record text; links are skipped at every level and a linked root
    is refused. Returns `(files, entries, waiting)`: the files as
    `enumerate_jsonl` lists them (linked logs carry no file metadata), the entries listed, and whether a cap or an
    error inside one conversation left something for the next refresh. A
    missing `brain/`, `logs/`, or target log gives no files. Only a root that
    is missing, linked or not a folder raises Unavailable.

    Promises:
    - Return ``(files, entries, waiting)`` for one root, listing only the log at
      its fixed ``brain/<uuid>/.system_generated/logs/<log_filename>`` path.
    - Build paths from fixed names and listed conversation ids only, and skip
      links at every level.
    - Raise ``Unavailable`` only for a root that is missing, linked or not a
      folder; a missing ``brain/``, ``logs/`` or log gives no files.
    """
    try:
        info = os.lstat(root)
    except (OSError, ValueError, TypeError):
        raise Unavailable from None
    if _kernel().linked(info) or not stat.S_ISDIR(info.st_mode):
        raise Unavailable
    files, entries, waiting = [], 0, False
    brain = os.path.join(root, "brain")
    try:
        info = os.lstat(brain)
    except FileNotFoundError:
        return files, entries, False
    except (OSError, ValueError):
        return files, entries, True
    if _kernel().linked(info) or not stat.S_ISDIR(info.st_mode):
        return files, entries, False
    conversations = []
    try:
        with os.scandir(brain) as scan:
            for entry in scan:
                entries += 1
                if entries > MAX_ATTRIBUTION_RUN_ENTRIES:
                    return files, entries, True
                try:
                    name = _codex_uuid(entry.name)
                except ValueError:
                    continue                  # not a conversation folder
                try:
                    info = entry.stat(follow_symlinks=False)
                except OSError:
                    waiting = True
                    continue
                if not _kernel().linked(info) and stat.S_ISDIR(info.st_mode):
                    conversations.append(name)
    except (OSError, ValueError):
        return files, entries, True
    conversations.sort()
    if len(conversations) > MAX_ANTIGRAVITY_CONVERSATIONS:
        del conversations[MAX_ANTIGRAVITY_CONVERSATIONS:]
        waiting = True
    for conversation in conversations:
        system = os.path.join(brain, conversation, ".system_generated")
        logs = os.path.join(system, "logs")
        found = []
        try:
            if any(_kernel().linked(info) or not stat.S_ISDIR(info.st_mode)
                   for info in (os.lstat(system), os.lstat(logs))):
                continue
            entries += 1
            if entries > MAX_ATTRIBUTION_RUN_ENTRIES:
                found = None          # this conversation, and the rest, wait
            else:
                relative = f"brain/{conversation}/.system_generated/logs/{log_filename}"
                info = os.lstat(os.path.join(logs, log_filename))
                if _kernel().linked(info):
                    found.append((relative, None))
                elif stat.S_ISREG(info.st_mode):
                    found.append((relative, {
                        "dev": info.st_dev, "ino": info.st_ino,
                        "size": info.st_size, "mtime_ns": info.st_mtime_ns,
                        "ctime_ns": info.st_ctime_ns,
                    }))
        except FileNotFoundError:
            continue                          # no logs folder or target log: nothing here
        except (OSError, ValueError):
            waiting = True                    # this conversation waits for the next refresh
            continue
        if found is None:
            waiting = True
            break
        files.extend(found)
    files.sort(key=lambda item: item[0])
    return files, entries, waiting


class _LineCutter:
    """Cut byte blocks into complete lines; no line or pending tail passes MAX_LINE."""

    def __init__(self):
        self.pending = b""

    def feed(self, block):
        """Return the complete lines in `block` and a refusal reason or None."""
        data = self.pending + block
        lines, start, reason = [], 0, None
        while True:
            index = data.find(b"\n", start)
            if index < 0:
                break
            if index + 1 - start > MAX_LINE:
                reason = "source_budget_exceeded"
                break
            lines.append(data[start:index + 1])
            start = index + 1
        self.pending = data[start:]
        if reason is None and len(self.pending) > MAX_LINE:
            reason = "source_budget_exceeded"
        return lines, reason


def _resume_window_verdict(window, offset, digest):
    """Check the bytes before a saved offset: None when they match, else the reason.

    `window` is the (at most MAX_LINE + 1) bytes that end at `offset`. It must
    end in a newline, and the line it ends must hash to `digest`.
    """
    if offset == 0:
        return None
    if not window.endswith(b"\n"):
        return "not_line_boundary"
    earlier = window.rfind(b"\n", 0, len(window) - 1)
    if earlier >= 0:
        line = window[earlier + 1:]
    elif offset > len(window):
        return "digest_mismatch"
    else:
        line = window
    if hashlib.sha256(line).hexdigest() != digest:
        return "digest_mismatch"
    return None


class ApprovedLineStream:
    """Single-file bounded reader; `terminal_reason` is final after exhaustion.

    With the defaults the stream reads a whole file and ends at once on a torn
    tail. `piece=True` reads at most the size seen at open, stops at `budget`
    bytes or `max_lines` lines on a whole line (`limit_stop`), and ignores a torn
    tail. `tail=True` (with `piece`) yields no line: it finds the last complete
    line (`tail_offset`, `tail_digest`) reading back from the size at open.
    `resume` (a dict of dev, ino, offset and digest, with `piece`) first checks
    the file and the line before `offset`, then reads on from `offset`; a failed
    check ends the stream with `resume_failure` set and no line. With `reread`
    too every line is yielded from byte 0 and the check is made on
    the way through: `checkpoint_line` is the number of lines through `offset`.

    Promises:
    - Yield the lines of one file under ``root`` as bytes, with each folder and
          the file checked as plain and not linked; stop with the reason
      ``source_budget_exceeded`` rather than read past ``budget``.
    - Set ``terminal_reason`` once the stream ends; a request, a changed file or
      a failed ``resume`` check yields no line and a reason rather than raising.
    - End a default read at once on a torn tail; ``piece`` reads only the size
      seen at open and stops on a whole line.
    """

    def __init__(self, root, relative, budget, *, piece=False, max_lines=None,
                 tail=False, resume=None, reread=False, context=None):
        self.root = root
        self.relative = relative
        self.budget = budget
        self.piece = piece
        self.max_lines = max_lines
        self.tail = tail
        self.resume = resume
        self.reread = reread
        self.context = context
        self.resume_header = None
        self.resume_window = b""
        self.resume_failure = None
        self.checkpoint_line = None
        self.terminal_reason = "source_read_unavailable"
        self._started = False
        self.bytes_read = 0
        self.complete_lines = 0
        self.end_offset = 0
        self.limit_stop = False
        self.tail_offset = None
        self.tail_digest = None
        self.open_identity = None

    def _request_error(self):
        """Return the refusal reason for an out-of-range request, else None."""
        from ..providers import TOOLS
        if type(self.piece) is not bool or type(self.tail) is not bool:
            return "source_read_unavailable"
        if type(self.budget) is not int or self.budget < 0:
            return "source_budget_exceeded"
        if not self.piece:
            if (self.tail or self.max_lines is not None or self.resume is not None
                    or self.reread):
                return "source_read_unavailable"
            return "source_budget_exceeded" if self.budget > MAX_BATCH_BYTES else None
        if self.tail and self.budget > 2 * MAX_LINE + 2:
            return "source_budget_exceeded"
        if self.budget > MAX_REREAD_BYTES:
            return "source_budget_exceeded"
        if self.max_lines is not None and (
                type(self.max_lines) is not int
                or not 0 < self.max_lines <= MAX_REREAD_LINES):
            return "source_budget_exceeded"
        if type(self.reread) is not bool or (self.reread and self.resume is None):
            return "source_read_unavailable"
        if self.context is not None and (self.context not in TOOLS or self.resume is None
                                         or self.reread or not self.piece or self.tail):
            return "source_read_unavailable"
        if self.resume is not None:
            resume = self.resume
            if (self.tail or not isinstance(resume, dict)
                    or set(resume) != {"dev", "ino", "offset", "digest"}
                    or any(type(resume[name]) is not int or resume[name] < 0
                           for name in ("dev", "ino", "offset"))
                    or (resume["digest"] is None) != (resume["offset"] == 0)
                    or (resume["digest"] is not None and (
                        not isinstance(resume["digest"], str)
                        or not re.fullmatch(r"[0-9a-f]{64}", resume["digest"])))):
                return "source_read_unavailable"
        return None

    def _scan_tail(self, file_fd, size):
        """Read back from `size` to the last newline and hash the line ending there.

        Returns (offset after that newline, SHA-256 of the line, refusal reason).
        No newline gives offset 0 and no digest. A torn tail or a line over
        MAX_LINE is refused, and so is a read that would pass the budget.
        """
        total = 0
        position = size
        scanned = 0
        newline = -1
        block = b""
        base = size
        while position > 0 and scanned < MAX_LINE + 1:
            want = min(64 * 1024, position, MAX_LINE + 1 - scanned)
            position -= want
            os.lseek(file_fd, position, os.SEEK_SET)
            block = os.read(file_fd, want)
            if len(block) != want:
                raise OSError("short read")
            total += want
            scanned += want
            found = block.rfind(b"\n")
            if found >= 0:
                newline = position + found
                base = position
                block = block[:found + 1]
                break
        self.bytes_read = total
        if newline < 0:
            if scanned > MAX_LINE:
                return None, None, "source_budget_exceeded"
            return 0, None, None
        line = block
        while True:
            earlier = line.rfind(b"\n", 0, len(line) - 1)
            if earlier >= 0:
                line = line[earlier + 1:]
                break
            if base == 0:
                break
            want = min(64 * 1024, base, MAX_LINE + 1 - len(line))
            if want <= 0:
                return None, None, "source_budget_exceeded"
            base -= want
            os.lseek(file_fd, base, os.SEEK_SET)
            more = os.read(file_fd, want)
            if len(more) != want:
                raise OSError("short read")
            total += want
            self.bytes_read = total
            if total > self.budget:
                return None, None, "source_budget_exceeded"
            earlier = more.rfind(b"\n")
            if earlier >= 0:
                line = more[earlier + 1:] + line
                break
            line = more + line
        if len(line) > MAX_LINE:
            return None, None, "source_budget_exceeded"
        return newline + 1, hashlib.sha256(line).hexdigest(), None

    def _remember_context(self, descriptor, window, offset, remaining):
        """Keep metadata within the same checked file and the existing read budget."""
        from ..providers import provider_for
        self.resume_window = window if offset == len(window) else window.partition(b"\n")[2]
        if provider_for(self.context).LAUNCH == "nested" or offset == 0:
            return 0
        os.lseek(descriptor, 0, os.SEEK_SET)
        cap = min(offset, remaining, MAX_LINE + 1)
        prefix = bytearray()
        while len(prefix) < cap:
            part = os.read(descriptor, min(64 * 1024, cap - len(prefix)))
            if not part:
                break
            prefix.extend(part)
            end = prefix.find(b"\n")
            if end >= 0:
                self.resume_header = bytes(prefix[:end + 1])
                break
        return len(prefix)

    def __iter__(self):
        from ..providers import provider_for
        if self._started:
            self.terminal_reason = "source_read_unavailable"
            return
        self._started = True
        file_fd = -1
        reason = "source_read_unavailable"
        try:
            request_error = self._request_error()
            if request_error is None and (
                    not isinstance(self.relative, str) or not self.relative
                    or Path(self.relative).is_absolute()
                    or any(part in {".", ".."} for part in Path(self.relative).parts)):
                request_error = "source_budget_exceeded"
            if request_error is not None:
                reason = request_error
                return
            full = os.path.join(self.root, *Path(self.relative).parts)
            # Each folder below the root, and the file, must be plain and not linked.
            checked = _kernel().ordinary_path_components(full, self.root, leaf="regular")
            # On Mac and Linux each folder opens from its parent's handle, so a folder
            # swapped for a link after the check is refused, not followed.
            with _kernel().open_directory(os.path.dirname(full), root=self.root) as folder:
                file_fd = os.open(full if folder is None else os.path.basename(full),
                                  os.O_RDONLY | _O_BINARY | _O_NOFOLLOW, dir_fd=folder)
            opened = os.fstat(file_fd)
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(checked, opened):
                return
            # The identity is read by name, as the folder walk reads it: on Windows a
            # handle and a name can report different change times for one file.
            named = os.lstat(full)
            if self.context and (_kernel().linked(named) or not stat.S_ISREG(named.st_mode)
                                 or not os.path.samestat(named, opened)
                                 or named.st_size != opened.st_size):
                reason = "source_changed"
                return
            self.open_identity = {
                "dev": named.st_dev, "ino": named.st_ino,
                "size": opened.st_size, "mtime_ns": named.st_mtime_ns,
                "ctime_ns": named.st_ctime_ns,
            }
            cutter = _LineCutter()
            last_line = None
            if self.tail:
                offset, digest, failure = self._scan_tail(file_fd, opened.st_size)
                if failure is not None:
                    reason = failure
                    return
                self.end_offset = self.tail_offset = offset
                self.tail_digest = digest
            else:
                total = line_count = position = 0
                limit_lines = (MAX_BATCH_LINES if self.max_lines is None
                               else self.max_lines)
                stopped = False
                resume = self.resume
                if resume is not None:
                    if not self.reread:
                        self.end_offset = resume["offset"]
                    if (opened.st_dev, opened.st_ino) != (resume["dev"], resume["ino"]):
                        self.resume_failure = "file_replaced"
                    elif opened.st_size < resume["offset"]:
                        self.resume_failure = "cursor_past_end"
                    elif self.reread:
                        if resume["offset"] == 0:
                            self.checkpoint_line = 0
                    elif resume["offset"] > 0:
                        window_size = min(MAX_LINE + 1, resume["offset"])
                        if window_size > self.budget:
                            self.limit_stop = True
                            stopped = True
                        else:
                            os.lseek(file_fd, resume["offset"] - window_size,
                                     os.SEEK_SET)
                            window = os.read(file_fd, window_size)
                            if len(window) != window_size:
                                raise OSError("short read")
                            total = window_size
                            self.bytes_read = total
                            self.resume_failure = _resume_window_verdict(
                                window, resume["offset"], resume["digest"])
                            if self.context and self.resume_failure is None:
                                total += self._remember_context(file_fd, window, resume["offset"],
                                                                self.budget - total)
                                self.bytes_read = total
                                if provider_for(self.context).LAUNCH != "nested" and self.resume_header is None:
                                    self.resume_failure = "context_unavailable"
                    if (self.resume_failure is None and not stopped
                            and not self.reread):
                        os.lseek(file_fd, resume["offset"], os.SEEK_SET)
                        position = resume["offset"]
                    if self.resume_failure is not None:
                        stopped = True
                while not stopped:
                    if self.piece:
                        room = min(64 * 1024, opened.st_size - position,
                                   self.budget - total)
                        if room <= 0:
                            self.limit_stop = position < opened.st_size
                            break
                    else:
                        room = min(64 * 1024, self.budget - total + 1)
                    block = os.read(file_fd, room)
                    if not block:
                        break
                    total += len(block)
                    position += len(block)
                    self.bytes_read = total
                    if not self.piece and total > self.budget:
                        reason = "source_budget_exceeded"
                        return
                    lines, failure = cutter.feed(block)
                    for line in lines:
                        line_count += 1
                        self.complete_lines = line_count
                        if not self.piece and line_count > MAX_BATCH_LINES:
                            reason = "source_budget_exceeded"
                            return
                        self.end_offset += len(line)
                        last_line = line
                        if (self.reread and self.checkpoint_line is None
                                and self.end_offset == resume["offset"]):
                            self.checkpoint_line = line_count
                            if hashlib.sha256(line).hexdigest() != resume["digest"]:
                                self.resume_failure = "digest_mismatch"
                        yield line
                        if self.piece and line_count >= limit_lines:
                            self.limit_stop = self.end_offset < opened.st_size
                            stopped = True
                            break
                    if not stopped and failure is not None:
                        reason = failure
                        return
                if (self.reread and self.resume_failure is None
                        and self.checkpoint_line is None and not self.limit_stop):
                    self.resume_failure = "not_line_boundary"
                self.tail_offset = self.end_offset
                if last_line is not None:
                    self.tail_digest = hashlib.sha256(last_line).hexdigest()
            if self.context:
                final = os.fstat(file_fd)
                named_after = os.lstat(full)
                if (_kernel().linked(named_after)
                        or not os.path.samestat(opened, final) or not os.path.samestat(opened, named_after)
                        or (final.st_size, final.st_mtime_ns, final.st_ctime_ns)
                        != (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns)
                        or (named_after.st_size, named_after.st_mtime_ns, named_after.st_ctime_ns)
                        != (named.st_size, named.st_mtime_ns, named.st_ctime_ns)):
                    reason = "source_changed"
                    return
            if self.piece:
                reason = None
                return
            if cutter.pending:
                reason = "partial_tail"
                return
            reason = None
        except (OSError, ValueError, TypeError, Unavailable, _kernel().LifecycleError):
            reason = "source_read_unavailable"
        finally:
            if file_fd >= 0:
                os.close(file_fd)
            self.terminal_reason = reason


def iter_approved_lines(root, relative, budget=MAX_BATCH_BYTES, *,
                         piece=False, max_lines=None, tail=False, resume=None,
                         reread=False, context=None):
    """Promises:
    - Stream complete lines from one explicitly approved source path under the supplied budget.
    """
    return ApprovedLineStream(root, relative, budget, piece=piece,
                               max_lines=max_lines, tail=tail, resume=resume,
                               reread=reread, context=context)


def _codex_uuid(value):
    """Require the producer's canonical UUID spelling for ownership IDs."""
    value = _text(value)
    if str(uuid.UUID(value)) != value:
        raise ValueError
    return value
