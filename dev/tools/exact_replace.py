#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Bounded exact text replacement for repository files (stdlib only).

Promises:
- Apply a requested literal replacement only to the exact, safely opened
  repository target after validating input shape and occurrence counts.
- Refuse unsafe paths, oversized or changing inputs, stale helper bindings,
  and incomplete replacement conditions without a partial target write.
- Bind the Git reader using the fingerprint in the already verified report
  before reading edit inputs.
- Matching, bounded reads, and atomic replacement support the command;
  _apply owns the batch contract and main owns command output and status.
- Read and replace files through the session kernel (``_session/``): a linked or
  missing kernel folder refuses by name and nothing is written.
"""
from __future__ import annotations

import argparse
from array import array
import hashlib
import importlib.util
import json
import os
import queue
import re
import runpy
import sys
import threading
import time
from pathlib import Path

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT_HELPER = os.path.join(_HERE, "tool_startup.py")
if not os.path.isfile(_ROOT_HELPER):  # a team-gated source copy: the shared helper in templates/skills/_lib
    _ROOT_HELPER = os.path.join(
        next(p for p in Path(_HERE).parents if p.name == "templates"), "skills", "_lib", "tool_startup.py")
_ROOT_API = runpy.run_path(_ROOT_HELPER)
_ROOT = str(_ROOT_API["repo_root"]())
_REPORT_PATH = os.path.join(_HERE, "prose_diff.py")
_HELPER_CAP = 256 * 1024
_FILE_CAP = 8 * 1024 * 1024
_JSON_CAP = 16 * 1024 * 1024
_AGG_CAP = 64 * 1024 * 1024
_PAIR_CAP = 256
_WORK_CAP = 128 * 1024 * 1024
_DEADLINE_SECONDS = 120.0
_START = time.monotonic()
_KERNEL = None


class Refused(Exception):
    pass


def _kernel():
    """The session kernel (``_session/``): beside this tool, or the shared copy beside ``tool_startup.py``."""
    global _KERNEL
    if _KERNEL is None:
        folder = Path(_HERE) if os.path.exists(os.path.join(_HERE, "_session")) else Path(_ROOT_HELPER).parent
        _KERNEL = _ROOT_API["load_package"](folder, "_session", "_cairn_exact_replace_session")
    return _KERNEL


def _deadline():
    if time.monotonic() - _START > _DEADLINE_SECONDS:
        raise Refused("invocation deadline exceeded")


def _read_all(handle, cap):
    """Read a checked handle to its end in chunks; refuse if it is over *cap* or not the size it said."""
    size = os.fstat(handle.fileno()).st_size
    if size > cap:
        raise Refused("input is not a bounded regular file")
    chunks, total = [], 0
    while total <= cap:
        _deadline()
        part = handle.read(min(65536, cap + 1 - total))
        if not part: break
        chunks.append(part); total += len(part)
    if total > cap or total != size:
        raise Refused("input changed or exceeded its byte limit")
    return b"".join(chunks)


def _stream_source(path, cap):
    """Read a possibly blocking source on an abandonable bounded daemon."""
    channel = queue.Queue(maxsize=2)
    stop = threading.Event()
    def send(item):
        while not stop.is_set():
            try: channel.put(item, timeout=max(0.001, min(0.1, _DEADLINE_SECONDS - (time.monotonic() - _START))))
            except queue.Full: continue
            return
    def pump(read):
        total = 0
        while total <= cap and not stop.is_set():
            part = read(min(65536, cap + 1 - total))
            if not part: break
            total += len(part); send(("data", part))
        return total
    def worker():
        fd = None
        try:
            if path == "-":
                fd = os.dup(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.setmode(fd, os.O_BINARY)
                total = pump(lambda count: os.read(fd, count))
            else:
                with _kernel().open_regular(path) as handle:
                    total = pump(handle.read)
            send(("end", total))
        except BaseException as exc:
            send(("error", exc if isinstance(exc, Refused) else Refused("source read failed")))
        finally:
            if fd is not None:
                try: os.close(fd)
                except OSError: pass
    threading.Thread(target=worker, daemon=True, name="cairn-bounded-input").start()
    chunks, size = [], 0
    try:
        while True:
            _deadline()
            try: item = channel.get(timeout=max(0.001, min(0.1, _DEADLINE_SECONDS - (time.monotonic() - _START))))
            except queue.Empty: continue
            if item[0] == "data":
                size += len(item[1])
                if size > cap: raise Refused("source byte limit exceeded")
                chunks.append(item[1])
            elif item[0] == "error": raise item[1]
            else:
                if item[1] != size: raise Refused("source read count changed")
                return b"".join(chunks)
    except BaseException:
        stop.set()
        raise


def _read_source(path, cap):
    return _stream_source(path, cap)


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise Refused("trusted module is unavailable")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:
        raise Refused("trusted module failed to load") from None
    return module


def _git_binding():
    try:
        return _kernel().load_git_read_helper()
    except Exception:
        raise Refused("trusted module failed to load") from None


def _report_binding():
    return _load_module(_REPORT_PATH, "_cairn_verified_prose_diff")


def _parse_batch(raw):
    if len(raw) > _JSON_CAP: raise Refused("JSON batch exceeds 16 MiB")
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result: raise Refused("duplicate JSON object key")
            result[key] = value
        return result
    try: pairs = json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=unique_object)
    except (UnicodeError, ValueError, RecursionError, MemoryError): raise Refused("invalid JSON batch") from None
    if not isinstance(pairs, list) or not pairs or len(pairs) > _PAIR_CAP:
        raise Refused("batch must contain 1 to 256 pairs")
    result = []
    for item in pairs:
        if not isinstance(item, dict) or set(item) != {"old", "new"} or type(item["old"]) is not str or type(item["new"]) is not str or not item["old"]:
            raise Refused("each batch item needs exactly nonempty old and string new")
        old = item["old"].encode("utf-8", "strict")
        new = item["new"].encode("utf-8", "strict")
        if len(old) > _FILE_CAP or len(new) > _FILE_CAP: raise Refused("decoded pair exceeds 8 MiB")
        result.append((old, new))
    return result


def _kmp_positions(haystack, needle):
    prefix = array("I", [0]) * len(needle)
    q = 0
    steps = 0
    for i in range(1, len(needle)):
        while q and needle[q] != needle[i]:
            q = prefix[q - 1]; steps += 1
            if steps % 65536 == 0: _deadline()
        steps += 1
        if steps % 65536 == 0: _deadline()
        if needle[q] == needle[i]: q += 1
        prefix[i] = q
    found, count, q = [], 0, 0
    for i, byte in enumerate(haystack):
        while q and needle[q] != byte:
            q = prefix[q - 1]; steps += 1
            if steps % 65536 == 0: _deadline()
        steps += 1
        if steps % 65536 == 0: _deadline()
        if needle[q] == byte: q += 1
        if q == len(needle):
            count += 1
            if len(found) < 2048: found.append(i - len(needle) + 1)
            q = prefix[q - 1]
    return count, found


def _line_numbers(raw, positions):
    kept = positions[:2048]
    result = []
    start = 0
    newlines = []
    for pos, byte in enumerate(raw):
        if byte == 10: newlines.append(pos)
        if pos % 65536 == 0: _deadline()
    import bisect
    for p in kept: result.append(bisect.bisect_left(newlines, p) + 1)
    return result


def _target_path(raw):
    try: target = raw.decode("utf-8", "strict")
    except UnicodeError: raise Refused("target path is not UTF-8") from None
    if not target or target.startswith(("/", "\\")) or ":" in target or "\\" in target or "\x00" in target:
        raise Refused("target must be repository-root-relative")
    parts = target.split("/")
    if any(p in {"", ".", ".."} or p.casefold() == ".git" or re.fullmatch(r"(?i)GIT~[0-9]+", p) for p in parts):
        raise Refused("target path contains a refused component")
    return target


def _target_read(path):
    root_real = os.path.realpath(_ROOT)
    target_real = os.path.realpath(path)
    try:
        if os.path.commonpath((os.path.normcase(root_real), os.path.normcase(target_real))) != os.path.normcase(root_real):
            raise Refused("target resolves outside the repository root")
    except ValueError:
        raise Refused("target resolves outside the repository root") from None
    with _kernel().open_regular(path, root=_ROOT, one_link=True) as handle:
        data = _read_all(handle, _FILE_CAP)
    try: data.decode("utf-8", "strict")
    except UnicodeError: raise Refused("target is not valid UTF-8") from None
    return data


def atomic_replace(path, old, new):
    """Replace the target through the kernel's sibling-and-rename write; a swap after the final check is residual.

    Just before the rename the target is opened again by the same checked walk below
    the repository root, and its bytes must still be those first read; a mismatch
    raises, so the old file stays and no temporary file is left.

    Promises:
    - Replace the target through the kernel's sibling-and-rename write only if its
      bytes, read again by the same checked walk just before the rename, still
      match those first read.
    - Raise ``Refused`` on a mismatch, leaving the old file and no temporary file.
    """
    kernel = _kernel()
    digest = hashlib.sha256(old).hexdigest()
    def unchanged():
        _deadline()
        with kernel.open_regular(path, root=_ROOT, one_link=True) as handle:
            if hashlib.sha256(_read_all(handle, _FILE_CAP)).hexdigest() != digest:
                raise Refused("target changed before replacement")
        _deadline()
    kernel.write_replacing(Path(path), new, sync=True, before_replace=unchanged)


def _emit(payload):
    data = payload.encode("utf-8", "backslashreplace")[:_FILE_CAP]
    def writer():
        try:
            fd = 1
            view = memoryview(data)
            while view:
                n = os.write(fd, view[:65536])
                if n <= 0: return
                view = view[n:]
        except OSError: return
    thread = threading.Thread(target=writer, daemon=True, name="cairn-bounded-output")
    thread.start()
    thread.join(timeout=0.2)


def _apply(args):
    _deadline()
    # Bind the trusted entry points before reading any user-supplied source.
    _kernel()
    report = _report_binding()
    git_helper = _git_binding()
    target = _target_path(os.fsencode(args.target))
    full = os.path.join(_ROOT, *target.split("/"))
    old_target = _target_read(full)
    if args.batch:
        if args.old_file is not None or args.new_file is not None: raise Refused("choose --batch or old/new sources")
        raw = _read_source(args.batch, _JSON_CAP)
        pairs = _parse_batch(raw)
        raw_total = len(old_target) + len(raw)
    else:
        if args.old_file is None or args.new_file is None: raise Refused("both --old-file and --new-file are required")
        if args.old_file == "-" and args.new_file == "-": raise Refused("stdin may supply only one source")
        old_raw = _read_source(args.old_file, _FILE_CAP); new_raw = _read_source(args.new_file, _FILE_CAP)
        try: old_raw.decode("utf-8", "strict"); new_raw.decode("utf-8", "strict")
        except UnicodeError: raise Refused("replacement sources must be valid UTF-8") from None
        if not old_raw: raise Refused("old text must not be empty")
        pairs = [(old_raw, new_raw)]
        raw_total = len(old_target) + len(old_raw) + len(new_raw)
    decoded_total = (sum(len(a) + len(b) for a, b in pairs) if args.batch else 0)
    if raw_total + decoded_total > _AGG_CAP: raise Refused("aggregate input limit exceeded")
    result = old_target
    work_total = 0
    for old, new in pairs:
        if not old: raise Refused("old text must not be empty")
        work = 2 * (len(old) + len(result))
        work_total += work
        if work_total > _WORK_CAP: raise Refused("matching work limit exceeded")
        count, positions = _kmp_positions(result, old)
        if count != 1:
            lines = _line_numbers(result, positions)
            raise LookupError(f"match count {count}; lines {lines}; omitted {max(0, count-len(lines))}")
        position = positions[0]
        result_size = len(result) - len(old) + len(new)
        if result_size > _FILE_CAP: raise Refused("replacement result exceeds 8 MiB")
        result = result[:position] + new + result[position + len(old):]
    _deadline()
    atomic_replace(full, old_target, result)
    # Call only code from the verified report buffer; a post-write report
    # failure is distinct because the target has already been updated.
    if time.monotonic() - _START > _DEADLINE_SECONDS:
        _emit("Applied, but reporting exceeded the invocation deadline.\n")
        return 3
    try:
        report_text = report.report_text_change(
            git_helper, _ROOT, target, old_target.decode("utf-8"), result.decode("utf-8"))
        if time.monotonic() - _START > _DEADLINE_SECONDS:
            raise Refused("reporting exceeded the invocation deadline")
    except BaseException as exc:
        _emit("Applied, but the change report failed: " + str(exc) + "\n")
        return 3
    _emit("Applied exactly one replacement sequence.\n" + report_text + "\n")
    return 0


def main(argv=None):
    """Promises:
    - Return 0 after applying the requested literal replacement to the target.
    - Return 1 with ``No write:`` when the old text is not found or its count is
      wrong, and 2 with ``Refused without write:`` for an unsafe path, oversized
      or changing input, or other refused condition; the target is unchanged.
    - Return 3 only for an unexpected failure whose write state is uncertain.
    """
    global _START
    _START = time.monotonic()
    parser = argparse.ArgumentParser(prog="exact_replace.py")
    parser.add_argument("target")
    parser.add_argument("--old-file")
    parser.add_argument("--new-file")
    parser.add_argument("--batch")
    args = parser.parse_args(argv)
    try: return _apply(args)
    except LookupError as exc:
        _emit("No write: " + str(exc) + "\n"); return 1
    except (Refused, OSError, RuntimeError, ValueError, UnicodeError, MemoryError, RecursionError) as exc:
        _emit("Refused without write: " + str(exc) + "\n"); return 2
    except BaseException:
        _emit("Applied or report state uncertain; inspect target before retrying.\n"); return 3


if __name__ == "__main__":
    raise SystemExit(main())
