# SPDX-License-Identifier: MIT
"""Combine Code Map traversal, saved facts, and analysis."""
from __future__ import annotations

import sys
import contextlib
import functools
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any

from . import analysis, facts, launcher, session
from . import filesystem as platform_fs


_WINDOWS_WORKER_JOB: int | None = None


def _file_record(relative: str, info: os.stat_result | int) -> dict[str, Any]:
    size = info.st_size if isinstance(info, os.stat_result) else info
    suffix = os.path.splitext(relative)[1].lower()
    language = "Python" if suffix == ".py" else (suffix[1:] or "unknown")
    return {
        "path": relative,
        "component": relative.split("/", 1)[0] if "/" in relative else ".",
        "language": language,
        "analysis": "pending" if language == "Python" else "unsupported",
        "bytes": size,
        "public": [],
    }


@functools.lru_cache(maxsize=1)
def _display_encoder():
    import importlib
    return importlib.import_module(session.__name__ + ".encoder").encode_display


def _escape_field(value: str) -> str:
    return _display_encoder()(value[:200])


def _walk(root_fd: int, root_name: str, args: dict[str, Any],
          filesystem: platform_fs.PosixFilesystem | platform_fs.WindowsFilesystem | None = None,
          *, discovery=None,
          ) -> dict[str, Any]:
    filesystem = filesystem or platform_fs.PosixFilesystem()
    result = launcher.empty_result(root_name, "discover" if discovery else "recommend" if args.get("recommend") else "planned" if args.get("planned") else "outline" if args.get("outline") else "release" if args["release"] else
                           "changed" if args["changed"] else "map",
                           cache_requested=not discovery and bool(args.get("cache_dir")))
    diagnostics = result["diagnostics"]
    records: list[dict[str, Any]] = []
    symbol_rows: list[dict[str, Any]] = []
    outline_mode = not discovery and bool(args.get("outline") or args.get("planned") or args.get("recommend"))
    fact_kind = "python-outline" if outline_mode else "python"
    source_batch: list[tuple[str, bytes, str]] = []
    sources: dict[str, dict[str, Any]] = {}
    parsed_sources: dict[str, dict[str, Any]] = {}
    discovery_facts: dict[str, dict[str, Any]] = {}
    dirs_seen: set[str] = set()
    total_bytes = 0
    total_nodes = 0
    total_definitions = 0
    parser_time = 0.0
    entries = 0
    parsing_open = True
    cache_source = cache_dir = None
    if not discovery and (requested_cache := args.get("cache_dir")):
        with contextlib.suppress(OSError):
            cache_source = os.stat(root_name) if isinstance(filesystem, platform_fs.WindowsFilesystem) else os.fstat(root_fd)
            if args.get("create_cache_dir") and facts.cache_directory(Path(requested_cache).parent, cache_source):
                Path(requested_cache).mkdir(exist_ok=True)
            cache_dir = facts.cache_directory(requested_cache, cache_source)
    if cache_dir is not None and facts.cache_aliases_plan(cache_dir[0], args.get("planned")):
        cache_dir = None
    file_facts = facts.read_file_facts(cache_dir, cache_source, filesystem) if cache_dir is not None else None
    saved_count = len(file_facts) if file_facts is not None else 0
    parser_seconds = launcher.PARSER_SECONDS + (launcher.CACHE_EXTRA_SECONDS if cache_dir is not None else 0)
    result["budgets"]["parser_seconds_limit"] = parser_seconds
    deadline = time.monotonic() + parser_seconds
    wanted = set(args["changed"])
    found_wanted: set[str] = set()

    def visit(folder_fd: int, prefix: str) -> None:
        nonlocal entries, total_bytes, total_nodes, total_definitions
        nonlocal parser_time, parsing_open
        if entries >= launcher.MAX_ENTRIES:
            diagnostics.append(launcher.diagnostic(
                "entry-limit", prefix, f"entry limit {launcher.MAX_ENTRIES} reached",
                "Narrow the filesystem root; the limit is fixed for this scan."))
            parsing_open = False
            return
        try:
            names = filesystem.enumerate(folder_fd, launcher.MAX_ENTRIES - entries)
        except platform_fs.WindowsLimit as exc:
            diagnostics.append(launcher.diagnostic(
                "entry-limit", prefix, str(exc),
                "Narrow the filesystem root; the limit is fixed for this scan."))
            parsing_open = False
            return
        except platform_fs.WindowsUnavailable as exc:
            diagnostics.append(launcher.diagnostic(
                "directory-read", prefix, str(exc),
                "Retry after the directory stops changing or use a supported NTFS volume."))
            return
        except OSError as exc:
            diagnostics.append(launcher.diagnostic(
                "directory-read", prefix, str(exc),
                "Grant read access or scan a stable, readable directory."))
            return
        if prefix and any((item if isinstance(item, str) else item["name"])
                          in (".git", "pyvenv.cfg") for item in names):
            # A folder that is its own tree is skipped; the scan root is exempt.
            result["omissions"].append({
                "path": prefix,
                "reason": "separate tree (nested repository, worktree or virtual "
                          "environment); name it as --root to scan it",
            })
            return
        for item in names:
            name = item if isinstance(item, str) else item["name"]
            if entries >= launcher.MAX_ENTRIES:
                diagnostics.append(launcher.diagnostic(
                    "entry-limit", prefix, f"entry limit {launcher.MAX_ENTRIES} reached",
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                return
            relative = f"{prefix}/{name}" if prefix else name
            entries += 1
            try:
                before = filesystem.describe(folder_fd, item)
            except platform_fs.WindowsUnavailable as exc:
                diagnostics.append(launcher.diagnostic(
                    "entry-stat", relative, str(exc),
                    "Retry after the directory stops changing."))
                continue
            except OSError as exc:
                diagnostics.append(launcher.diagnostic(
                    "entry-stat", relative, str(exc),
                    "Retry after the directory stops changing."))
                continue
            if before["reparse"]:
                diagnostics.append(launcher.diagnostic(
                    "linked-entry", relative, "entry is a symbolic link or reparse point",
                    "Replace links/reparse points with contained real files or directories."))
                continue
            if before.get("device", False) or not before.get("directory", False) and not before.get("regular", True):
                diagnostics.append(launcher.diagnostic(
                    "special-file", relative, "entry is not a regular file or directory",
                    "Replace it with a regular file or remove it from the scan root."))
                continue
            if before["directory"]:
                if name in result["scope"]["excluded_directory_names"]:
                    result["omissions"].append({
                        "path": relative,
                        "reason": "metadata directory excluded from default scope",
                    })
                    continue
                dirs_seen.add(relative.split("/", 1)[0])
                try:
                    child_fd = filesystem.open_directory(folder_fd, before)
                except platform_fs.WindowsUnavailable as exc:
                    diagnostics.append(launcher.diagnostic(
                        "directory-changed-or-linked", relative, str(exc),
                        "Replace links/reparse points with contained real directories."))
                    continue
                except OSError as exc:
                    diagnostics.append(launcher.diagnostic(
                        "directory-changed-or-linked", relative, str(exc),
                        "Replace links/reparse points with contained real directories."))
                    continue
                try:
                    if not filesystem.verify_directory(before, child_fd):
                        diagnostics.append(launcher.diagnostic(
                            "directory-race", relative,
                            "directory changed between inspection and open",
                            "Retry against a stable tree."))
                        continue
                    visit(child_fd, relative)
                finally:
                    filesystem.close(child_fd)
                continue
            if not before.get("regular", True):
                diagnostics.append(launcher.diagnostic(
                    "special-file", relative, "entry is not a regular file or directory",
                    "Replace it with a regular file or remove it from the scan root."))
                continue
            record = _file_record(relative, before["size"])
            records.append(record)
            if relative in wanted:
                found_wanted.add(relative)
            suffix = os.path.splitext(relative)[1]
            reader_suffixes = {".py", ".m", ".js", ".jl", ".rs", ".R", ".c", ".cpp", ".f90", ".java"}
            if record["language"] != "Python" and not (outline_mode and suffix in reader_suffixes):
                continue
            if not parsing_open:
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    "analysis-stopped", relative,
                    "Python analysis stopped after an earlier limit",
                    "Narrow the scan and address the earlier diagnostic."))
                continue
            if before["size"] > launcher.MAX_SOURCE:
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    "source-limit", relative,
                    f"source is {before['size']} bytes; limit is {launcher.MAX_SOURCE}",
                    "Split the source or inspect a narrower set of files."))
                continue
            if total_bytes + before["size"] > launcher.MAX_TOTAL_READ:
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    "total-read-limit", relative,
                    f"reading this file would exceed {launcher.MAX_TOTAL_READ} bytes",
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                continue
            remaining_time = deadline - time.monotonic()
            if remaining_time <= 0:
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    "parser-total-time-limit", relative,
                    f"parser time limit {parser_seconds:g} seconds reached",
                    "Narrow the filesystem root or reduce the Python source set."))
                parsing_open = False
                continue
            read_count = [0]
            try:
                data = filesystem.read_file(
                    folder_fd, before, launcher.MAX_TOTAL_READ - total_bytes, read_count)
            except (OverflowError, platform_fs.WindowsLimit) as exc:
                record["analysis"] = "incomplete"
                code = "source-limit" if "per-file" in str(exc) else "total-read-limit"
                diagnostics.append(launcher.diagnostic(
                    code, relative, str(exc),
                    "Narrow the filesystem root; the limit is fixed for this scan."))
                parsing_open = False
                continue
            except (OSError, platform_fs.WindowsUnavailable) as exc:
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    "file-read-or-race", relative, str(exc),
                    "Retry against a stable tree containing only regular files."))
                continue
            finally:
                total_bytes += read_count[0]
            digest = hashlib.sha256(data).hexdigest() if outline_mode or file_facts is not None else ""
            if outline_mode:
                source_batch.append((relative, data, digest))
                sources[relative] = {"digest": digest,
                                     "bytes": data, "symbols": [], "links": []}
            if record["language"] != "Python":
                continue
            timeout = min(launcher.PER_FILE_SECONDS, remaining_time)
            source = sources.get(relative)
            memory = parsed_sources.get(digest) if source else None
            cached = memory if memory is not None and data == memory["bytes"] else None
            key = None
            if file_facts is not None:
                key = facts.file_fact_key(fact_kind, digest, launcher._PYTHON_FACTS_VERSION)
                if cached is None:
                    cached = file_facts.get(key)
            if (cached is not None and cached["nodes"] <= launcher.MAX_AST_NODES - total_nodes
                    and cached["definitions"] <= launcher.MAX_SYMBOLS - total_definitions):
                parsed, elapsed = cached, 0.0
            else:
                try:
                    parsed, elapsed = analysis.parse_file(
                        data, launcher.MAX_AST_NODES - total_nodes,
                        launcher.MAX_SYMBOLS - total_definitions, timeout, outline_mode,
                        discovery is not None)
                except subprocess.TimeoutExpired:
                    elapsed = timeout
                    parsed = {"ok": False, "error": "parser-file-time-limit"}
                if key is not None and facts.valid_file_fact(fact_kind, parsed):
                    file_facts.setdefault(key, parsed)
            parser_time += elapsed
            result["budgets"]["parser_seconds"] = round(parser_time, 3)
            result["budgets"]["bytes_read"] = total_bytes
            if not parsed.get("ok"):
                code = parsed.get("error", "parser-worker-failed")
                if code == "ast-node-limit":
                    total_nodes += int(parsed.get("nodes", 0))
                if code == "symbol-limit":
                    total_definitions += int(parsed.get("definitions", 0))
                    total_nodes += int(parsed.get("nodes", 0))
                record["analysis"] = "incomplete"
                diagnostics.append(launcher.diagnostic(
                    code, relative, parsed.get("message", code),
                    "Correct the source or narrow the scan; do not treat missing analysis as clean."))
                if code in ("parser-file-time-limit", "ast-node-limit",
                            "symbol-limit"):
                    parsing_open = code != "parser-file-time-limit"
                    if code in ("ast-node-limit", "symbol-limit"):
                        parsing_open = False
                continue
            nodes = int(parsed["nodes"])
            if source is not None:
                source.update(ok=True, symbols=parsed["symbols"], links=parsed.get("links", []),
                              nodes=nodes, definitions=parsed["definitions"])
                if memory is None:
                    parsed_sources[source["digest"]] = source
            total_nodes += nodes
            total_definitions += int(parsed["definitions"])
            result["budgets"]["ast_nodes"] = total_nodes
            record["analysis"] = "parsed"
            if discovery:
                discovery_facts[relative] = parsed
                continue
            for symbol in parsed["symbols"]:
                if symbol["kind"] == "function":
                    symbol_rows.append({**symbol, "path": relative})
            record["public"] = [
                {key: symbol[key] for key in
                 ("name", "qualified_name", "kind", "line", "summary")}
                for symbol in parsed["symbols"]
                if symbol["public"]
            ]
    visit(root_fd, "")
    result["budgets"].update({
        "entries_seen": entries,
        "bytes_read": total_bytes,
        "ast_nodes": total_nodes,
        "symbols": total_definitions,
        "parser_seconds": round(parser_time, 3),
    })
    result["components"] = sorted(dirs_seen)
    result["files"] = records
    if outline_mode:
        remaining = max(0.0, deadline - time.monotonic())
        started = time.monotonic()
        readers = analysis.reader_lines(source_batch, remaining, launcher.MAX_SYMBOLS - total_definitions, file_facts)
        result["budgets"]["parser_seconds"] = round(parser_time + time.monotonic() - started, 3)
        result["budgets"]["symbols"] += sum(len(row.get("kinds", {})) for row in readers["files"])
    if cache_dir is not None and len(file_facts) > saved_count:
        facts.write_file_facts(cache_dir, cache_source, filesystem, file_facts, args.get("planned"))
    if outline_mode:
        result.update(analysis.outline_entries(sources, readers, diagnostics))
        if args.get("recommend"):
            result["recommendations"] = analysis.recommendations(
                symbol_rows, result["outline"], result["shared_but_private"],
                {path: source["digest"] for path, source in sources.items()},
                args["command_started"] + result["budgets"]["command_seconds_limit"] - 5, diagnostics)
            result["budgets"]["comparisons"] = result["recommendations"]["comparisons"]
        if args.get("planned"):
            planned, error = analysis.planned_lines(args["planned"])
            if error:
                diagnostics.append(launcher.diagnostic("plan-read", args["planned"], error,
                                               "Use a readable regular plan file without linked path parts."))
            elif not planned:
                diagnostics.append(launcher.diagnostic("planned-symbols-missing", args["planned"],
                                               "No planned symbols table was found.",
                                               "Add a Planned symbols table with Symbol and Job columns."))
            result["planned"] = [{**row, "leads": analysis.word_lead(row["symbol"] + " " + row["job"], result["outline"])}
                                 for row in planned]
    result["diagnostics"].extend(
        launcher.diagnostic("changed-path-missing", path,
                    "requested changed path was not found as a contained regular file",
                    "Pass a root-relative regular file path present in the scanned tree; "
                    "a file under an omitted separate tree (see omissions) is scanned only "
                    "when that tree is named as --root.")
        for path in sorted(wanted - found_wanted)
    )
    if args["release"] or wanted:
        focal = [row for row in symbol_rows
                 if args["release"] or row["path"] in wanted]
        result["neighbors"], result["sampling"] = analysis.neighbors(
            symbol_rows, focal, args["release"])
        result["budgets"]["comparisons"] = result["sampling"]["compared"]
    result["status"] = "incomplete" if any(d["code"] != "planned-symbols-missing" for d in result["diagnostics"]) else "complete"
    if discovery:
        discovery.discover(result, discovery_facts)
    def escape(value):
        if isinstance(value, str):
            return _escape_field(value)
        if isinstance(value, list):
            return [escape(item) for item in value]
        if isinstance(value, dict):
            return {key: escape(item) for key, item in value.items()}
        return value
    result = escape(result)
    return result


def scan_worker(*, discovery=None) -> int:
    """Promises:
    - Walk the root named in the JSON argument without writing to scanned source
      paths, and emit one JSON document.
    - Report incomplete analysis when the source walk cannot finish within its
      limits, and return 0 only for a complete scan.
    - In discovery mode, report unavailable reference evidence without
      consulting a cache or optional language readers.
    - Return a nonzero status, with a diagnostic in the result and no walk, when
      secure traversal is unavailable or the root cannot be opened.
    """
    args = json.loads(sys.argv[2])
    root_name = os.path.abspath(args["root"])
    result = launcher.empty_result(root_name, "discover" if discovery else "filesystem",
                                   cache_requested=not discovery and bool(args.get("cache_dir")))
    try:
        kernel = session
    except RuntimeError as exc:  # the session kernel folder is missing or linked
        result["diagnostics"].append(launcher.diagnostic(
            "secure-traversal-unavailable", root_name, str(exc),
            "Run from a Cairn tools folder that holds a real _session/ folder."))
        return launcher.write_result(result, 1)
    if os.name == "nt":
        global _WINDOWS_WORKER_JOB
        try:
            api = platform_fs.WindowsAPI()
            _WINDOWS_WORKER_JOB = api.install_worker_job()
        except platform_fs.WindowsUnavailable as exc:
            result["diagnostics"].append(launcher.diagnostic(
                "secure-traversal-unavailable", root_name, str(exc),
                "Use 64-bit Python on a local NTFS volume with the required system APIs."))
            return launcher.write_result(result, 1)
        try:
            root_handles, _filesystem = api.admit_root(root_name)
        except platform_fs.WindowsUnavailable as exc:
            result["diagnostics"].append(launcher.diagnostic(
                "root-open", root_name, str(exc),
                "Use an existing local NTFS directory reached through a plain drive path."))
            return launcher.write_result(result, 2)
        try:
            result = _walk(root_handles[-1], root_name, args,
                           platform_fs.WindowsFilesystem(api), discovery=discovery)
        finally:
            for handle in reversed(root_handles):
                api.close(handle)
        return launcher.write_result(result, 1 if result["status"] == "incomplete" else 0)
    if not kernel.DIR_FD_WALK:
        result["diagnostics"].append(launcher.diagnostic(
            "secure-traversal-unavailable", root_name,
            "this platform lacks descriptor-relative no-follow directory traversal",
            "Run on a platform with openat-style O_NOFOLLOW traversal; no weaker fallback is used."))
        return launcher.write_result(result, 1)
    opened = contextlib.ExitStack()
    try:
        root_fd = opened.enter_context(kernel.open_directory(root_name))
    except OSError as exc:
        result["diagnostics"].append(launcher.diagnostic(
            "root-open", root_name, str(exc),
            "Use an existing directory whose path contains no links or reparse points."))
        return launcher.write_result(result, 2)
    with opened:
        result = _walk(root_fd, root_name, args, discovery=discovery)
    return launcher.write_result(result, 1 if result["status"] == "incomplete" else 0)
