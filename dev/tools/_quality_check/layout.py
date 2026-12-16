# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Check checkout paths, installer mappings, and local tool ownership."""
from __future__ import annotations

import ast
import json
import os
import stat
import tempfile
from sys import modules
from pathlib import Path

from . import PACKAGE_FILES
from .source import confirmed_path, installer, read_bytes, load_prose


def _entry_is_link(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(
        getattr(info, "st_file_attributes", 0) & reparse
        and getattr(info, "st_reparse_tag", 0) in (0xA000000C, 0xA0000003)
    )


def _has_windows_reparse_tag(info: os.stat_result) -> bool:
    reparse = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(info, "st_file_attributes", 0) & reparse)


def _entry_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    inode = getattr(info, "st_ino", 0)
    if not inode:
        raise RuntimeError("directory identity is unavailable")
    return (info.st_dev, inode, info.st_mode,
            getattr(info, "st_file_attributes", 0),
            getattr(info, "st_reparse_tag", 0))


def _checked_identity(
    info: os.stat_result, relative: str,
) -> tuple[int, int, int, int, int]:
    try:
        return _entry_identity(info)
    except RuntimeError:
        raise RuntimeError(f"directory identity unavailable: {relative!r}") from None


def _checkout_entry_errors(root: Path) -> list[str]:
    """Reject links in the checkout without resolving or opening their targets.

    POSIX traversal binds every descent to an opened no-follow directory
    descriptor. Windows rechecks path identity around each enumeration; that
    narrows races but cannot defeat arbitrary concurrent directory swaps.
    """
    errors: list[str] = []
    if os.name == "nt":
        def fail_windows(reason: str, relative: str) -> None:
            raise RuntimeError(f"{reason}: {relative!r}") from None

        def stat_windows(path: Path, relative: str) -> os.stat_result:
            try:
                return os.stat(path, follow_symlinks=False)
            except OSError:
                fail_windows("cannot inspect entry", relative)

        def verify_windows_directory(
            path: Path, relative: str,
            expected: tuple[int, int, int, int, int],
        ) -> None:
            current = stat_windows(path, relative)
            if (_entry_is_link(current) or not stat.S_ISDIR(current.st_mode)
                    or _has_windows_reparse_tag(current)
                    or _checked_identity(current, relative) != expected):
                fail_windows("directory identity changed", relative)

        def walk_windows(
            directory: Path, relative: str,
            expected: tuple[int, int, int, int, int],
        ) -> None:
            verify_windows_directory(directory, relative, expected)
            try:
                entries = os.scandir(directory)
            except OSError:
                fail_windows("cannot open directory", relative)
            try:
                # Do not consume an entry until the opened enumeration is
                # checked against the identity observed by the parent.
                verify_windows_directory(directory, relative, expected)
                try:
                    for entry in entries:
                        child_rel = f"{relative}/{entry.name}" if relative else entry.name
                        child_path = directory / entry.name
                        info = stat_windows(child_path, child_rel)
                        if child_rel == ".git":
                            if (_entry_is_link(info)
                                    or _has_windows_reparse_tag(info)
                                    or not (stat.S_ISDIR(info.st_mode)
                                            or stat.S_ISREG(info.st_mode))):
                                errors.append(
                                    f"invalid root Git metadata entry: {child_rel!r}"
                                )
                            continue
                        if _entry_is_link(info):
                            errors.append(f"linked entry: {child_rel!r}")
                        elif _has_windows_reparse_tag(info):
                            if stat.S_ISDIR(info.st_mode):
                                fail_windows(
                                    "unrecognized directory reparse tag; inspection incomplete",
                                    child_rel,
                                )
                            # A non-directory reparse leaf is not opened.
                        elif stat.S_ISDIR(info.st_mode):
                            walk_windows(child_path, child_rel,
                                         _checked_identity(info, child_rel))
                        # Ordinary and special non-directory leaves are never opened.
                except OSError:
                    fail_windows("directory enumeration incomplete", relative)
                verify_windows_directory(directory, relative, expected)
            finally:
                try:
                    entries.close()
                except OSError:
                    fail_windows("cannot close directory enumeration", relative)

        try:
            root_info = os.stat(root, follow_symlinks=False)
        except OSError:
            fail_windows("cannot inspect checkout root", ".")
        if (_entry_is_link(root_info) or _has_windows_reparse_tag(root_info)
                or not stat.S_ISDIR(root_info.st_mode)):
            fail_windows("unverified checkout root", ".")
        walk_windows(root, "", _checked_identity(root_info, "."))
        return errors

    required = (os.open in getattr(os, "supports_dir_fd", set())
                and os.stat in getattr(os, "supports_dir_fd", set())
                and os.stat in getattr(os, "supports_follow_symlinks", set())
                and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"))
    if not required:
        raise RuntimeError(
            "POSIX no-follow directory traversal is unavailable: '.'"
        )
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        root_fd = os.open(root, flags)
    except OSError:
        raise RuntimeError("cannot inspect checkout root: '.'") from None
    try:
        try:
            root_info = os.fstat(root_fd)
            path_info = os.stat(root, follow_symlinks=False)
        except OSError:
            raise RuntimeError("cannot verify checkout root: '.'") from None
        if (not stat.S_ISDIR(root_info.st_mode) or _entry_is_link(path_info)
                or _checked_identity(root_info, ".")
                != _checked_identity(path_info, ".")):
            raise RuntimeError("checkout root identity could not be verified")

        def walk_posix(directory_fd: int, relative: str) -> None:
            try:
                names = os.listdir(directory_fd)
            except OSError:
                raise RuntimeError(
                    f"directory enumeration incomplete: {relative or '.'!r}"
                ) from None
            for name in names:
                child_rel = f"{relative}/{name}" if relative else name
                try:
                    info = os.stat(name, dir_fd=directory_fd,
                                   follow_symlinks=False)
                except OSError:
                    raise RuntimeError(
                        f"cannot inspect entry: {child_rel!r}"
                    ) from None
                if child_rel == ".git":
                    if _entry_is_link(info) or not (
                            stat.S_ISDIR(info.st_mode)
                            or stat.S_ISREG(info.st_mode)):
                        errors.append(f"invalid root Git metadata entry: {child_rel!r}")
                    continue
                if _entry_is_link(info):
                    errors.append(f"linked entry: {child_rel!r}")
                elif stat.S_ISDIR(info.st_mode):
                    try:
                        child_fd = os.open(name, flags, dir_fd=directory_fd)
                    except OSError:
                        raise RuntimeError(
                            f"cannot open directory: {child_rel!r}"
                        ) from None
                    try:
                        try:
                            opened = os.fstat(child_fd)
                        except OSError:
                            raise RuntimeError(
                                f"cannot verify directory: {child_rel!r}"
                            ) from None
                        if (_entry_is_link(opened)
                                or _checked_identity(opened, child_rel)
                                != _checked_identity(info, child_rel)):
                            raise RuntimeError(
                                f"directory identity changed: {child_rel!r}"
                            )
                        walk_posix(child_fd, child_rel)
                    finally:
                        os.close(child_fd)
                # Non-directory leaves other than links are not opened.

        walk_posix(root_fd, "")
    finally:
        os.close(root_fd)
    return errors


def _tracked_link_errors(root: Path) -> list[str]:
    """Read guarded index stages and reject tracked symbolic-link entries."""
    entries = load_prose("links").boundary_index(root)
    return [f"tracked symlink: {path!r} (stage {os.fsdecode(stage)})"
            for path, stages in sorted(entries.items())
            for mode, stage in stages if mode == b"120000"]


# Parent-counting shapes in tools, tests and their template copies. Only the
# allowlist in dev/.cairn/root-count-allow.json may keep one.
ROOT_COUNT_ALLOW = Path("dev/.cairn/root-count-allow.json")
ROOT_COUNT_SCOPE = (
    "dev/tools", "templates/modules", "templates/skills/_lib",
    "tests", "install", "dev/release",
)


def _callee(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""


_TOOL_FOLDER_NAMES = frozenset({"tools", "scripts", "team-gated", "_lib"})


def _is_folder_name_test(node: ast.Compare) -> bool:
    """True for ``x.name == "tools"`` or ``basename(x) == "tools"`` shapes."""
    if not all(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
        return False
    sides = [node.left, *node.comparators]
    named = any((isinstance(side, ast.Attribute) and side.attr == "name")
                or (isinstance(side, ast.Call) and _callee(side) == "basename")
                for side in sides)
    folder = any(isinstance(side, ast.Constant) and side.value in _TOOL_FOLDER_NAMES
                 for side in sides)
    return named and folder


def root_count_shapes(source: str) -> list[tuple[int, str]]:
    """Return (line, shape) for each parent-counting shape in *source*, by AST.

    Promises:
    - Count ``x.parents[N]`` with a literal index, ``x.parent.parent``, and a
      nested ``dirname(dirname(...))`` call.
    - Count a folder-name test such as ``here.name == "tools"`` or
      ``basename(here) == "scripts"`` against a Cairn tool folder name.
    - Ignore a single ``.parent`` and an iteration over ``.parents``.
    """
    hits: list[tuple[int, str]] = []
    for node in ast.walk(ast.parse(source)):
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
                and node.value.attr == "parents" and isinstance(node.slice, ast.Constant)
                and isinstance(node.slice.value, int)):
            hits.append((node.lineno, "parents[N]"))
        elif (isinstance(node, ast.Attribute) and node.attr == "parent"
                and isinstance(node.value, ast.Attribute) and node.value.attr == "parent"):
            hits.append((node.lineno, ".parent.parent"))
        elif (isinstance(node, ast.Call) and _callee(node) == "dirname" and node.args
                and isinstance(node.args[0], ast.Call) and _callee(node.args[0]) == "dirname"):
            hits.append((node.lineno, "dirname(dirname("))
        elif isinstance(node, ast.Compare) and _is_folder_name_test(node):
            hits.append((node.lineno, "folder-name test"))
    return hits


def _root_count_allow(root: Path) -> set[str]:
    try:
        data = read_bytes(root / ROOT_COUNT_ALLOW, root)
    except FileNotFoundError:
        return set()
    entries = json.loads(data.decode("utf-8"))["allow"]
    paths = set()
    for entry in entries:
        path, reason = entry["path"], entry["reason"]
        if path in paths or not reason.strip():
            raise ValueError(f"invalid root-count exception: {path!r}")
        paths.add(path)
    return paths


def root_count_errors(root: Path) -> list[str]:
    """Promises:

    - Report literal `parents[N]`, chained `.parent.parent` and nested
      `dirname` calls in installed tools and templates, tests, the installer,
      and live release tools.
    - Apply each reviewed exception only to its listed repository path.
    """
    allowed = _root_count_allow(root)
    errors: list[str] = []
    used = set()
    for scope in ROOT_COUNT_SCOPE:
        base = root / scope
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel = path.relative_to(root).as_posix()
            if rel.startswith("dev/release/evidence/"):
                continue
            shapes = root_count_shapes(read_bytes(path, root).decode("utf-8"))
            if rel in allowed and shapes:
                used.add(rel)
                continue
            for line, shape in shapes:
                errors.append(f"parent counting at {rel}:{line} ({shape}); "
                              "use the existing root resolver or pass a known root")
    errors.extend(f"unused root-count exception: {path}" for path in sorted(allowed - used))
    return errors


_LOCAL_TOOLS = frozenset({
    "dev/tools/quality_check.py",
    *(f"dev/tools/_quality_check/{name}" for name in PACKAGE_FILES),
})


def check_layout(root: Path) -> list[str]:
    """Check the installed-source and tracked self-hosted layout.

    Promises:
    - Report missing or unused template sources and tracked tools that are
      missing, have no owner, or have two owners. Reject unused local ownership.
    - Refuse redirected roots, tracked and local links, and incomplete inspections.
    """
    # Inspect root Git metadata and local entries before any Git index read or
    # template/data access. The root-only .git metadata entry is never followed.
    errors = _checkout_entry_errors(root)
    if errors:
        return errors
    links = load_prose("links")
    checkout = links.git_reader.run_git(str(root), ("rev-parse", "--show-toplevel"))
    if (checkout.state != "completed" or checkout.returncode != 0
            or Path(os.fsdecode(checkout.stdout.rstrip(b"\r\n"))) != root):
        return ["cannot verify the supplied root as a Git checkout"]
    errors = _tracked_link_errors(root)
    if errors:
        return errors
    errors = root_count_errors(root)
    if errors:
        return errors
    scaffold = installer()
    manifest = scaffold.install_manifest()
    source_root = root / "templates"
    catalog = modules["install._scaffold.layout_catalog"]
    sources = {source for source, _destination, _verbatim in manifest}
    sources.update(row[0] for row in scaffold._OPTIONAL_TEMPLATES)
    sources.update(f"onboarding/{name}.md" for name in scaffold._ONBOARDING_PRESETS)
    sources.update(new.removeprefix("templates/")
                   for _old, new, _destination in catalog.ONBOARDING_GUIDES)

    # The forge writer itself reads every admitted reference leaf in dry-run;
    # derive the inputs from its actual results, not a permissive folder rule.
    with tempfile.TemporaryDirectory(prefix="cairn-layout-") as directory:
        target = Path(directory)
        for forge, forge_dir in scaffold._FORGE_REFERENCE_DIRS.items():
            reference = source_root / "modules/team-gated/issue-capture/reference" / forge_dir
            if any(source_root not in path.resolve().parents
                   for path in reference.rglob("*") if path.is_file()):
                raise ValueError(f"forge reference escapes templates: {forge}")
            for destination, _unfilled, _slots, _status in scaffold.install_issue_capture_reference(
                    source_root, target, forge, dry_run=True):
                sources.add("modules/team-gated/issue-capture/reference/"
                            + destination.relative_to(target).as_posix())
    for source in sorted(sources):
        path = confirmed_path(source_root / source, source_root)
        if source_root not in path.parents or not path.is_file():
            errors.append(f"invalid template source: {source}")
    tracked = set(links.tracked.tracked_index_paths(root))
    for path in sorted(tracked):
        if path.startswith("templates/") and path.removeprefix("templates/") not in sources:
            errors.append(f"unused template: {path}")
    owned = {destination for _source, destination, _verbatim in manifest
             if destination.startswith("dev/tools/")}
    for path in sorted(_LOCAL_TOOLS):
        if path not in tracked:
            errors.append(f"unused local tool ownership: {path}")
        if path in owned:
            errors.append(f"local tool also has an installer owner: {path}")
    for path in sorted(tracked):
        if path.startswith("dev/tools/"):
            if path not in owned and path not in _LOCAL_TOOLS:
                errors.append(f"unowned installed tool: {path}")
            elif not (root / path).is_file():
                errors.append(f"missing tracked tool: {path}")
        if path.startswith(("scripts/", "tools/")):
            errors.append(f"root tool remains: {path}")
    return errors
