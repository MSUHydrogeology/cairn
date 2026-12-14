# SPDX-License-Identifier: MIT
"""Code Map cache admission, validation, and atomic publication."""
from __future__ import annotations

import sys
import contextlib
import hashlib
import itertools
import json
import os
import re
import stat
from pathlib import Path
from typing import Any

from . import launcher, session, startup
from . import filesystem as platform_fs


def default_cache_directory(root: Path) -> Path | None:
    """Locate the shared Code Map cache for a Git checkout.

    Promises:
    - Return the Code Map cache below the verified Git common directory, or None.
    """
    try:
        if not any((folder / ".git").exists() for folder in (root, *root.parents)):
            return None
        git = session.load_git_read_helper()
        result = git.run_git(root, ("rev-parse", "--path-format=absolute", "--git-common-dir"),
                             timeout=3.0, output_limit=16_384)
        lines = result.stdout.decode("utf-8").splitlines() if result.ok else []
        if len(lines) == 1:
            common = Path(lines[0])
            if common.is_absolute() and (common / "HEAD").is_file() and (common / "objects").is_dir():
                return common / "code-map"
    except (OSError, RuntimeError, ValueError, AttributeError, ImportError, KeyError):
        pass
    return None


def cache_directory(value: str | Path, source: os.stat_result
                     ) -> tuple[Path, os.stat_result] | None:
    """Locate an ordinary cache directory outside the source walk.

    Promises:
    - Admit only an ordinary cache directory outside the scanned files.
    """
    try:
        kernel = session
        path = Path(value).absolute()
        if kernel.path_has_link(path):
            return None
        path = Path(os.path.abspath(path))
        chain = (*reversed(path.parents), path)
        for index, current in enumerate(chain):
            info = current.lstat()
            if not stat.S_ISDIR(info.st_mode) or kernel.linked(info):
                return None
            if os.path.samestat(info, source):
                name = chain[index + 1].name if index + 1 < len(chain) else ""
                if name not in launcher._EXCLUDED_DIRECTORIES:
                    return None
                # Match the name seen by the scan, including on case-insensitive volumes.
                with os.scandir(current) as entries:
                    if not any(entry.name == name for entry in itertools.islice(entries, launcher.MAX_ENTRIES)):
                        return None
        return path, info
    except (OSError, RuntimeError, ValueError, AttributeError):
        return None


@contextlib.contextmanager
def _open_cache_directory(directory: tuple[Path, os.stat_result],
                          filesystem: platform_fs.PosixFilesystem | platform_fs.WindowsFilesystem):
    """Hold the admitted cache folder open during the cache operation."""
    path, admitted = directory
    with contextlib.ExitStack() as opened:
        if isinstance(filesystem, platform_fs.WindowsFilesystem):
            # These handles disallow deletion and rename while path-based I/O runs.
            handles, _ = filesystem.api.admit_root(str(path))
            for handle in handles:
                opened.callback(filesystem.api.close, handle)
            current = path.stat()
            fd = None
        else:
            fd = opened.enter_context(session.open_directory(path))
            current = os.fstat(fd)
        if not os.path.samestat(admitted, current):
            raise OSError("cache directory changed")
        yield fd


def _cache_file(directory: Path, dir_fd: int | None) -> str | Path:
    """Return a cache name, refusing existing links and special files."""
    path = directory / launcher._CACHE_NAME
    session.assert_not_linked(path, Path(path.anchor))
    name = path if dir_fd is None else launcher._CACHE_NAME
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except FileNotFoundError:
        return name
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise OSError("cache file is not an ordinary file with one name")
    return name


def cache_aliases_plan(directory: Path, planned: str | None) -> bool:
    """Keep the fixed cache file separate from the caller's plan input.

    Promises:
    - Detect when the cache destination would replace an explicit plan input.
    """
    if planned is None:
        return False
    plan = Path(planned)
    try:
        return plan.samefile(directory / launcher._CACHE_NAME)
    except FileNotFoundError:
        # The cache might not exist yet, including on a case-insensitive volume.
        try:
            return plan.name.casefold() == launcher._CACHE_NAME and plan.parent.samefile(directory)
        except (FileNotFoundError, NotADirectoryError):
            return False
        except (OSError, ValueError):
            return True
    except NotADirectoryError:
        return False
    except (OSError, ValueError):
        return True


def _recheck_cache_directory(directory: tuple[Path, os.stat_result], source: os.stat_result) -> None:
    """Refuse to use an open cache directory if its path or admission changed."""
    path, admitted = directory
    checked = cache_directory(path, source)
    if checked is None or not os.path.samestat(checked[1], admitted):
        raise OSError("cache directory changed")


def file_fact_key(kind: str, digest: str, producer: Any, settings: Any = None,
                   path: str | None = None) -> str:
    """Key a fact by source contents, its producer and the analysis inputs.

    Promises:
    - Key reusable facts by producer, content, interpreter and applicable settings.
    """
    identity = [launcher._CACHE_FORMAT, kind, digest, producer, sys.implementation.name,
                sys.version, settings, path]
    return f"{kind}:{hashlib.sha256(launcher.json_bytes(identity)).hexdigest()}"


def valid_reader_row(row: Any) -> bool:
    """Check a successful reader response before it can supply outline facts.

    Promises:
    - Accept only bounded, correctly shaped rows from the optional readers.
    """
    return (isinstance(row, dict)
            and row.keys() == {"path", "kinds", "public", "declarations", "definition_lines"}
            and isinstance(row["path"], str)
            and isinstance(row["kinds"], dict) and len(row["kinds"]) <= launcher.MAX_SYMBOLS
            and all(isinstance(k, str) and isinstance(v, str) for k, v in row["kinds"].items())
            and isinstance(row["public"], list) and len(row["public"]) <= len(row["kinds"])
            and all(isinstance(name, str) and name in row["kinds"] for name in row["public"])
            and isinstance(row["declarations"], dict)
            and all(isinstance(k, str) and isinstance(v, list)
                    and all(isinstance(line, str) for line in v)
                    for k, v in row["declarations"].items())
            and isinstance(row["definition_lines"], dict)
            and all(name in row["kinds"] and type(line) is int and line > 0
                    for name, line in row["definition_lines"].items()))


def valid_caller_evidence(value: Any) -> bool:
    """Promises:
    - Accept only bounded caller, export and gap rows with their declared fields.
    """
    if not isinstance(value, dict) or value.keys() != {"callers", "exports", "gaps"}:
        return False
    limits = {"callers": launcher.MAX_SYMBOLS, "exports": launcher.MAX_SYMBOLS,
              "gaps": launcher.MAX_ENTRIES + 1}
    if any(not isinstance(value[key], list) or len(value[key]) > limit for key, limit in limits.items()):
        return False
    caller_fields = {"path", "name", "caller_path", "caller_name", "kind"}
    return (
        all(isinstance(row, dict) and row.keys() == caller_fields | {"caller_line"}
            and all(isinstance(row[key], str) for key in caller_fields)
            and row["kind"] in {"resolved", "possible", "inferred"}
            and (row["caller_line"] is None or type(row["caller_line"]) is int and row["caller_line"] > 0)
            for row in value["callers"])
        and all(isinstance(row, dict) and row.keys() == {"module", "name", "path", "target"}
                and all(isinstance(field, str) for field in row.values()) for row in value["exports"])
        and all(isinstance(row, dict) and row.keys() == {"path", "kind", "targets"}
                and isinstance(row["path"], str) and isinstance(row["kind"], str)
                and isinstance(row["targets"], list) and all(isinstance(target, str) for target in row["targets"])
                for row in value["gaps"])
    )


def _valid_python_symbol(symbol: Any, nodes: int, outline: bool) -> bool:
    """Check the fields the parser returns for one definition."""
    fields = {"name", "qualified_name", "kind", "public", "line", "summary", "shape", "names"}
    if outline:
        fields.update(("first_line", "promise"))
    if not isinstance(symbol, dict) or symbol.keys() != fields:
        return False
    strings = ("name", "qualified_name", "summary", "first_line", "promise") if outline else (
        "name", "qualified_name", "summary")
    return (all(isinstance(symbol[field], str) for field in strings)
            and symbol["kind"] in ("class", "function") and type(symbol["public"]) is bool
            and type(symbol["line"]) is int and symbol["line"] > 0
            and len(symbol["summary"]) <= 240
            and isinstance(symbol["shape"], dict) and bool(symbol["shape"])
            and all(isinstance(k, str) and type(v) is int and 0 < v <= nodes
                    for k, v in symbol["shape"].items())
            and sum(symbol["shape"].values()) <= nodes
            and isinstance(symbol["names"], list) and all(isinstance(name, str) for name in symbol["names"]))


def valid_file_fact(kind: str, row: Any) -> bool:
    """Check that a saved success has the shape and bounds of a worker result.

    Promises:
    - Accept only the supported fact kinds and their validated contents.
    """
    if kind == "reader":
        return valid_reader_row(row)
    if (kind not in ("python", "python-outline") or not isinstance(row, dict)
            or row.keys() != {"ok", "nodes", "links", "definitions", "symbols"} or row["ok"] is not True):
        return False
    nodes = row["nodes"]
    outline = kind == "python-outline"
    return (type(nodes) is int and 0 < nodes <= launcher.MAX_AST_NODES
            and type(row["definitions"]) is int and 0 <= row["definitions"] <= min(launcher.MAX_SYMBOLS, nodes)
            and isinstance(row["symbols"], list) and len(row["symbols"]) == row["definitions"]
            and all(_valid_python_symbol(symbol, nodes, outline) for symbol in row["symbols"])
            and isinstance(row["links"], list) and (outline or not row["links"])
            and all(isinstance(link, list) and len(link) == 2
                    and all(isinstance(field, str) for field in link) for link in row["links"]))


def read_file_facts(directory: tuple[Path, os.stat_result], source: os.stat_result,
                     filesystem: platform_fs.PosixFilesystem | platform_fs.WindowsFilesystem
                     ) -> dict[str, dict[str, Any]]:
    """Read bounded, checksummed file facts, skipping unusable cache data.

    Promises:
    - Load only bounded, checked cache facts, using an empty cache on cache failure.
    """
    path, _ = directory
    kernel = session
    try:
        with _open_cache_directory(directory, filesystem) as fd:
            name = _cache_file(path, fd)
            raw = kernel.read_regular_bytes(name, launcher._CACHE_MAX_BYTES, dir_fd=fd, one_link=True)
            _recheck_cache_directory(directory, source)
            _cache_file(path, fd)
        data = json.loads(raw)
        if (not isinstance(data, dict) or data.keys() != {"format", "entries", "checksum"}
                or type(data["format"]) is not int or data["format"] != launcher._CACHE_FORMAT
                or not isinstance(data["entries"], list) or len(data["entries"]) > launcher._CACHE_MAX_ENTRIES
                or data["checksum"] != hashlib.sha256(launcher.json_bytes(data["entries"])).hexdigest()):
            return {}
        facts: dict[str, dict[str, Any]] = {}
        for entry in data["entries"]:
            if not isinstance(entry, list) or len(entry) != 2 or not isinstance(entry[0], str):
                continue
            key, row = entry
            kind, _, digest = key.partition(":")
            if re.fullmatch(r"[0-9a-f]{64}", digest) and valid_file_fact(kind, row):
                facts[key] = row
        return facts
    except (OSError, RuntimeError, ValueError, AttributeError, platform_fs.WindowsUnavailable):
        return {}


def write_file_facts(directory: tuple[Path, os.stat_result], source: os.stat_result,
                      filesystem: platform_fs.PosixFilesystem | platform_fs.WindowsFilesystem,
                      facts: dict[str, dict[str, Any]], planned: str | None) -> None:
    """Trim successful facts to the cache cap and publish with one replacement.

    Promises:
    - Publish bounded cache facts atomically without replacing the plan input.
    """
    entries = []
    envelope: dict[str, Any] = {"format": launcher._CACHE_FORMAT, "entries": entries, "checksum": "0" * 64}
    remaining = launcher._CACHE_MAX_BYTES - len(launcher.json_bytes(envelope))
    for key in reversed(facts):
        entry = [key, facts[key]]
        size = len(launcher.json_bytes(entry))  # Includes a byte for the separator.
        if size <= remaining:
            entries.append(entry)
            remaining -= size
            if len(entries) == launcher._CACHE_MAX_ENTRIES:
                break
    if not entries:
        return
    entries.reverse()
    envelope["checksum"] = hashlib.sha256(launcher.json_bytes(entries)).hexdigest()
    payload = launcher.json_bytes(envelope)
    path, _ = directory
    kernel = session
    try:
        with _open_cache_directory(directory, filesystem) as fd:
            def recheck():
                _recheck_cache_directory(directory, source)
                name = _cache_file(path, fd)
                if cache_aliases_plan(path, planned):
                    raise OSError("cache file aliases plan input")
                return name

            kernel.write_replacing(recheck(), payload, dir_fd=fd,
                                   before_replace=recheck)
    except (OSError, RuntimeError, ValueError, AttributeError, platform_fs.WindowsUnavailable):
        pass
