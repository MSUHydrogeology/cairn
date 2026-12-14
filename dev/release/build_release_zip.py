#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Build the installable Cairn ZIP from the exact annotated release tag.

Promises:
- Uses the one regular keep list from the tag, with support for both layouts.
- Refuses a tag with missing or ambiguous keep-list paths before writing an archive.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, TimeoutError
import hashlib
import io
import json
import ntpath
import os
from pathlib import Path, PureWindowsPath
import posixpath
import re
import stat
import struct
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit
import zipfile

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from dev.release.check_release_publication import CheckError, _git_child_env, _resolve_git

_KEEP_PATHS = ("release/keep.json", "dev/release/keep.json")
_ZIP_LIMIT = 64 << 20
_FILE_LIMIT = 4096
_HEX = re.compile(r"[0-9a-f]{40}\Z")
_TAG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}\Z")
_OMITTED_ROOTS = {".git", ".gitattributes", ".github", ".gitignore", ".gitmodules",
                  ".agents", "bootstrap", "dev", "tests", "release"}
_LOCAL_HEADER = struct.Struct("<4s5H3I2H")
_ZIP_END = struct.Struct("<4s4H2IH")


def _reserved(name: str) -> bool:
    if reserved := getattr(ntpath, "isreserved", None):
        return reserved(name)
    return PureWindowsPath(name).is_reserved()


def _git(root: Path, args: list[str], limit: int) -> bytes:
    env = _git_child_env(root.parent)
    env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0")
    command = [str(_resolve_git()), "-c", f"core.hooksPath={os.devnull}", "-c", "core.fsmonitor=false",
               "--no-replace-objects", "--literal-pathspecs", *args]
    try:
        with subprocess.Popen(command, cwd=root, env=env, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as child:
            assert child.stdout is not None
            with ThreadPoolExecutor(max_workers=1) as reader:
                try:
                    data = reader.submit(child.stdout.read, limit + 1).result(timeout=30)
                    if len(data) > limit:
                        raise CheckError(f"Git {args[0]} exceeded the read limit")
                    if child.wait(timeout=2):
                        raise CheckError(f"Git {args[0]} could not read the selected release")
                    return data
                finally:
                    if child.poll() is None:
                        child.kill()
    except (OSError, TimeoutError, subprocess.SubprocessError) as exc:
        raise CheckError(f"Git {args[0]} could not finish the bounded read") from exc


def _check_path(path: str) -> tuple[str, ...]:
    names = tuple(unicodedata.normalize("NFKC", part).casefold() for part in path.split("/"))
    if any(not part.isprintable() for part in path.split("/")) or any(
            part in ("", ".", "..", ".git") or part.endswith((" ", "."))
            or any(char in part for char in '\\/:*?"<>|') or _reserved(part)
            for part in names):
        raise CheckError(f"unsafe release path {path!r}")
    return names


def _release_inputs(root: Path, tag: str, expected: str) -> tuple[list[str], dict[str, tuple[str, int]]]:
    if not _TAG.fullmatch(tag) or not _HEX.fullmatch(expected):
        raise CheckError("a single-component release tag and full gate commit are required")
    top = os.fsdecode(_git(root, ["rev-parse", "--show-toplevel"], 4096).strip())
    if not Path(top).is_absolute() or Path(top).resolve() != root:
        raise CheckError("run from the exact release worktree root")
    tagged = _git(root, ["show-ref", "--verify", "--hash", f"refs/tags/{tag}"], 128).strip().decode("ascii")
    if (not _HEX.fullmatch(tagged) or _git(root, ["cat-file", "-t", tagged], 128).strip() != b"tag"
            or _git(root, ["rev-parse", "--verify", f"{tagged}^{{commit}}"], 128).strip() != expected.encode("ascii")):
        raise CheckError("local annotated tag does not identify the expected gate commit")

    # Exact lookup includes a directory at either path. The recursive member
    # listing below sees only its contents.
    keep = _git(root, ["ls-tree", "-l", "-z", "--full-tree", expected, "--", *_KEEP_PATHS], 4096)
    if not keep.endswith(b"\0") or keep.count(b"\0") != 1:
        raise CheckError("the committed release tree must contain exactly one keep list")
    try:
        metadata, raw_keep_path = keep[:-1].split(b"\t", 1)
        mode, kind, keep_oid, size = metadata.decode("ascii").split()
        keep_path = raw_keep_path.decode("utf-8")
    except ValueError as exc:
        raise CheckError("could not read the committed keep-list entry") from exc
    if (keep_path not in _KEEP_PATHS or mode not in {"100644", "100755"} or kind != "blob"
            or not _HEX.fullmatch(keep_oid) or not size.isdecimal() or int(size) > 65536):
        raise CheckError("the committed keep list is not a bounded regular file")

    tree = {}
    listing = _git(root, ["ls-tree", "-r", "-l", "-z", "--full-tree", expected], 8 << 20)
    if not listing.endswith(b"\0"):
        raise CheckError("committed release tree is incomplete")
    try:
        for row in listing[:-1].split(b"\0"):
            metadata, raw_name = row.split(b"\t", 1)
            mode, kind, oid, size = metadata.decode("ascii").split()
            path = raw_name.decode("utf-8")
            if path in tree:
                raise CheckError(f"duplicate committed path {path!r}")
            tree[path] = (mode, kind, oid, size)
        selectors = json.loads(_git(root, ["cat-file", "blob", keep_oid], 65536))
    except (ValueError, KeyError, UnicodeError) as exc:
        raise CheckError("could not read the committed release tree and keep list") from exc
    if not isinstance(selectors, list) or not 1 <= len(selectors) <= 100 or not all(
            isinstance(item, str) and 0 < len(item) <= 240 for item in selectors):
        raise CheckError("keep list must contain a short list of exact paths or directory prefixes")
    if len(set(selectors)) != len(selectors):
        raise CheckError("keep list contains duplicate selectors")

    selected = set()
    for selector in selectors:
        name = selector.removesuffix("/")
        if _check_path(name)[0] in _OMITTED_ROOTS:
            raise CheckError(f"keep list includes a development path {selector!r}")
        matched = (set(path for path in tree if path.startswith(selector)) if selector.endswith("/")
                   else {name} & tree.keys())
        if not matched:
            raise CheckError(f"keep selector matched nothing: {selector!r}")
        selected.update(matched)
    if len(selected) > _FILE_LIMIT:
        raise CheckError("release has too many selected files")
    entries = {}
    aliases = {}
    total = 0
    for path in sorted(selected):
        key = _check_path(path)
        parts = path.split("/")
        for depth in range(1, len(parts) + 1):
            prefix = "/".join(parts[:depth])
            if aliases.setdefault(key[:depth], prefix) != prefix:
                raise CheckError(f"release path has a case or Unicode collision: {path!r}")
        mode, kind, oid, size = tree[path]
        if (mode not in {"100644", "100755"} or kind != "blob"
                or not _HEX.fullmatch(oid) or not size.isascii() or not size.isdecimal()):
            raise CheckError(f"release member is not a regular blob: {path!r}")
        length = int(size)
        total += length
        if total > _ZIP_LIMIT:
            raise CheckError("selected files exceed the uncompressed release budget")
        entries[path] = (oid, length)
    return selectors, entries


def _check_references(path: str, raw: bytes, kept: set[str]) -> None:
    from dev.tools.link_check import _LINK_RE, _REFDEF_RE

    for line in raw.decode("utf-8").splitlines():
        if re.search(r"`cairn[\\/]dev(?:[\\/]|`)", line, re.IGNORECASE):
            raise CheckError(f"{path!r} refers to Cairn's omitted development workspace")
        targets = [match[1] for match in _LINK_RE.finditer(line)]
        if reference := _REFDEF_RE.match(line):
            targets.append(reference[1])
        for target in targets:
            url = urlsplit(target)
            if not url.path or url.scheme or url.netloc:
                continue
            name = unquote(url.path).replace("\\", "/")
            resolved = posixpath.normpath(name.lstrip("/") if name.startswith("/") else
                                           posixpath.join(posixpath.dirname(path), name))
            development = resolved == "dev" or resolved.startswith("dev/")
            if path == "AGENTS.md" and development:
                continue
            if development or (not path.startswith("templates/") and resolved not in kept):
                raise CheckError(f"{path!r} links to an omitted release path: {target!r}")


def _verify_local_records(data: bytes, archive: zipfile.ZipFile) -> None:
    """Require a single contiguous ZIP whose local and indexed members agree."""
    members = archive.infolist()
    footer = len(data) - _ZIP_END.size - len(archive.comment)
    if footer < 0:
        raise CheckError("ZIP footer is incomplete")
    signature, disk, index_disk, disk_count, total_count, size, start, comment_size = _ZIP_END.unpack_from(data, footer)
    if (signature != b"PK\x05\x06" or disk != 0 or index_disk != 0 or disk_count != len(members)
            or total_count != len(members) or start != archive.start_dir or start + size != footer
            or comment_size != len(archive.comment)):
        raise CheckError("ZIP does not have an exact single-disk index")

    offset = 0
    for member in sorted(members, key=lambda item: item.header_offset):
        if member.header_offset != offset or offset + _LOCAL_HEADER.size > start:
            raise CheckError("ZIP contains a missing, overlapping or unindexed local record")
        (signature, _, flags, method, _, _, crc, compressed, uncompressed,
         name_length, extra_length) = _LOCAL_HEADER.unpack_from(data, offset)
        name_start = offset + _LOCAL_HEADER.size
        name_end = name_start + name_length
        offset = name_end + extra_length + compressed
        name = data[name_start:name_end].decode("utf-8" if flags & 0x800 else "cp437")
        if (signature != b"PK\x03\x04" or offset > start or flags & ~0x800
                or method not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or (name, flags, method, crc, compressed, uncompressed) !=
                (member.orig_filename, member.flag_bits, member.compress_type, member.CRC,
                 member.compress_size, member.file_size)
                or (member.is_dir() and compressed)):
            raise CheckError(f"ZIP local record disagrees with its index: {member.filename!r}")
    if offset != start:
        raise CheckError("ZIP contains bytes outside its indexed local records")


def _verify_zip(data: bytes, tag: str, entries: dict[str, tuple[str, int]]) -> None:
    if len(data) > _ZIP_LIMIT:
        raise CheckError("ZIP exceeds the release byte limit")
    prefix = f"cairn-{tag}/"
    directories = {parent.as_posix() for name in entries for parent in Path(name).parents}
    allowed_directories = {prefix} | {f"{prefix}{name}/" for name in directories if name != "."}
    kept = entries.keys() | directories
    seen = set()
    files = set()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if len(archive.infolist()) > len(entries) + len(allowed_directories):
                raise CheckError("ZIP has more records than the release permits")
            _verify_local_records(data, archive)
            for member in archive.infolist():
                name = member.filename
                if (name in seen or name != member.orig_filename or not name.startswith(prefix)
                        or member.flag_bits & 1):
                    raise CheckError(f"unexpected or duplicate ZIP member {name!r}")
                seen.add(name)
                mode = stat.S_IFMT(member.external_attr >> 16)
                path = name[len(prefix):]
                if member.is_dir():
                    if name not in allowed_directories or mode not in (0, stat.S_IFDIR) or member.file_size:
                        raise CheckError(f"unexpected ZIP directory {name!r}")
                    continue
                if path not in entries or mode not in (0, stat.S_IFREG):
                    raise CheckError(f"unexpected or nonregular ZIP member {name!r}")
                oid, length = entries[path]
                if member.file_size != length:
                    raise CheckError(f"ZIP member size differs: {name!r}")
                raw = archive.read(member)
                blob_id = hashlib.sha1(f"blob {length}\0".encode("ascii"), usedforsecurity=False)
                blob_id.update(raw)
                if len(raw) != length or blob_id.hexdigest() != oid:
                    raise CheckError(f"ZIP member does not match the tagged bytes: {name!r}")
                if path.lower().endswith(".md"):
                    _check_references(path, raw, kept)
                files.add(path)
    except (OSError, RuntimeError, ValueError, zipfile.BadZipFile) as exc:
        raise CheckError(f"ZIP could not be verified: {exc}") from exc
    if files != entries.keys():
        raise CheckError("ZIP is missing a selected release member")


def verified_digest(root: Path, tag: str, expected: str, archive: Path) -> str:
    """Promises:
    - Return the SHA-256 of the same bounded ZIP snapshot checked against the tag.
    - Refuse wrong identity, unsafe or missing members, or unreadable input.
    """
    import runpy

    tools = Path(__file__).resolve().parents[2] / "dev" / "tools"
    startup = runpy.run_path(str(tools / "tool_startup.py"))
    git_read = startup["load_package"](
        tools, "_session", "_cairn_release_zip_session").load_git_read_helper()

    _, entries = _release_inputs(root, tag, expected)
    try:
        data, _, _ = git_read.checked_bytes(str(archive.absolute()), _ZIP_LIMIT)
    except (OSError, git_read.GitReadError) as exc:
        raise CheckError("could not read the exact regular ZIP file") from exc
    _verify_zip(data, tag, entries)
    return hashlib.sha256(data).hexdigest()


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Build a new ZIP from the independently named tagged commit and kept tree.
    - Refuse mismatched inputs or an occupied output before publishing the ZIP.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--expected-commit", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        root = Path.cwd().resolve()
        selectors, entries = _release_inputs(root, args.tag, args.expected_commit.lower())
        data = _git(root, ["archive", "--format=zip", f"--prefix=cairn-{args.tag}/",
                           args.expected_commit.lower(), "--", *selectors], _ZIP_LIMIT)
        _verify_zip(data, args.tag, entries)
        with args.output.open("xb") as output:
            output.write(data)
    except (CheckError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"OK: verified {len(entries)} files; SHA-256 {hashlib.sha256(data).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
