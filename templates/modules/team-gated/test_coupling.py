#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Advisory report of Python tests coupled to project internals.

The report is a prompt for promise-shaped tests, not a deletion list. Refusal
tests and hostile-state tests that inject state through an internal hook stay.
Only path-resolved project modules are inspected; this tool never imports code.

Promises:
- Report each Python test file's private reach and declaration presence.
  Count a nonempty Guards list or a legacy Promises list.
- Resolve project imports against the test file's own folders and the package
  and code roots that `[tool.test_graph]` declares in `pyproject.toml`.
- Scan test files only: a `test_*.py` tool under `dev/tools/` is not a test.
- Skip a subfolder whose listing holds a `.git` entry or a `pyvenv.cfg`: a nested
  repository, worktree or virtual environment is a separate tree. The root is exempt.
- Exclude fixture and test-helper imports from the private-reach count.
  Report read, parse and unsafe-path failures with escaped names.
- Advisory mode reports findings and exits zero. Strict mode exits one
  when the report finds private reach, missing declarations or scan failures.

The path and AST helpers support scan's report contract. main owns the
command, rendering and exit status.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import sys
import tomllib
from pathlib import Path
import runpy
_ROOT_HELPER = Path(__file__).resolve().parent / "repo_root.py"
if not _ROOT_HELPER.is_file():  # a template copy: the shared helper in templates/skills/_lib
    _ROOT_HELPER = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "repo_root.py"
_REPO_ROOT = Path(runpy.run_path(str(_ROOT_HELPER))["repo_root"]())


def _default_root() -> Path:
    return _REPO_ROOT


def _inside(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def _safe_file(path: Path, root: Path) -> bool:
    """Check lexical containment and every component without following links."""
    if not _inside(path, root):
        return False
    current = root
    for part in path.relative_to(root).parts:
        current = current / part
        try:
            if current.is_symlink():
                return False
        except OSError:
            return False
    return path.is_file()


def _is_test_path(path: Path, root: Path) -> bool:
    return any(part in {"tests", "test"} for part in path.relative_to(root).parts[:-1])


def _declared_roots(root: Path, failures: list[str]) -> list[tuple[Path, str]]:
    """Return ``(folder, import name)`` for each package or code root the project declares.

    The import name is empty for a code root. A missing or linked table yields
    no roots; an unreadable one is reported as a scan failure.
    """
    path = root / "pyproject.toml"
    if not _safe_file(path, root):
        return []
    try:
        table = tomllib.loads(path.read_text(encoding="utf-8"))["tool"]["test_graph"]
    except KeyError:
        return []
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        failures.append("config:pyproject.toml")
        return []
    found: list[tuple[Path, str]] = []
    for entry in table.get("roots", []) if isinstance(table, dict) else []:
        if not isinstance(entry, dict) or entry.get("kind") not in ("package", "code"):
            continue
        folder, name = entry.get("path"), entry.get("name", "")
        if isinstance(folder, str) and folder and isinstance(name, str):
            found.append((root.joinpath(*folder.split("/")), name))
    return found


def _module_file(
    name: str, root: Path, test_file: Path | None = None,
    failures: list[str] | None = None,
    declared: list[tuple[Path, str]] | None = None,
) -> Path | None:
    if not name or any(not part.isidentifier() for part in name.split(".")):
        return None
    search_roots = [root]
    if test_file is not None:
        search_roots = []
        current = test_file.parent
        while _inside(current, root):
            search_roots.append(current)
            if current == root:
                break
            current = current.parent
    parts = name.split(".")
    bases = [search_root.joinpath(*parts) for search_root in search_roots]
    for folder, package in declared or []:
        bases.append(folder.joinpath(*parts))
        if package and parts[0] == package:
            bases.append(folder.joinpath(*parts[1:]))
    for base in bases:
        for candidate in (base.with_suffix(".py"), base / "__init__.py"):
            if not _inside(candidate, root):
                continue
            current = root
            for part in candidate.relative_to(root).parts:
                current = current / part
                if current.is_symlink():
                    if failures is not None:
                        failures.append(f"link:{current.relative_to(root).as_posix()}")
                    return None
            if candidate.is_file():
                # A local test module or fixture shadows the project import but
                # is not itself a project module. Do not fall through to a
                # same-named module elsewhere in the tree.
                if _is_test_path(candidate, root):
                    return None
                return candidate
    return None


def _test_files(root: Path) -> tuple[list[Path], list[str]]:
    found: list[Path] = []
    failures: list[str] = []
    skip = {".git", ".hg", ".svn", "__pycache__", ".venv", "venv", "site-packages"}
    for current, dirs, files in os.walk(root, topdown=True, followlinks=False):
        here = Path(current)
        kept = []
        for name in sorted(dirs):
            path = here / name
            if name in skip or path == root / "dev" / "tools":
                continue  # dev/tools holds tools, some named test_*.py; none is a test
            if path.is_symlink():
                failures.append(f"link:{path.relative_to(root).as_posix()}")
                continue
            if os.path.lexists(path / ".git") or os.path.lexists(path / "pyvenv.cfg"):
                continue  # a separate tree: nested repository, worktree or virtual environment
            kept.append(name)
        dirs[:] = kept
        for name in sorted(files):
            if not (name.startswith("test_") or name.endswith("_test.py")):
                continue
            path = here / name
            if path.is_symlink():
                failures.append(f"link:{path.relative_to(root).as_posix()}")
            elif name.endswith(".py"):
                found.append(path)
    return found, failures


def _relative_module(test_file: Path, root: Path, level: int, module: str | None) -> str | None:
    if level == 0:
        return module
    rel = test_file.relative_to(root)
    package = list(rel.parent.parts)
    # Relative imports are meaningful only in package directories.
    while package and not _safe_file(root.joinpath(*package, "__init__.py"), root):
        package.pop()
    if level > len(package):
        return None
    prefix = package[:len(package) - level + 1]
    if module:
        prefix.extend(module.split("."))
    return ".".join(prefix) or None


def _private(name: str) -> bool:
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


class _Reach(ast.NodeVisitor):
    def __init__(self, test_file: Path, root: Path, failures: list[str],
                 declared: list[tuple[Path, str]] | None = None):
        self.test_file = test_file
        self.declared = declared
        self.root = root
        self.failures = failures
        self.aliases: dict[str, Path] = {}
        self.count = 0

    def visit_Import(self, node: ast.Import) -> None:
        for item in node.names:
            module_path = _module_file(
                item.name, self.root, self.test_file, self.failures, self.declared)
            if module_path is not None:
                bound = item.asname or item.name.split(".")[0]
                if item.asname:
                    self.aliases[bound] = module_path
                else:
                    root_name = item.name.split(".")[0]
                    root_path = _module_file(
                        root_name, self.root, self.test_file, self.failures, self.declared)
                    if root_path is not None:
                        self.aliases[bound] = root_path

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        name = _relative_module(self.test_file, self.root, node.level, node.module)
        if not name:
            return
        module_path = _module_file(
            name, self.root, self.test_file, self.failures, self.declared)
        for item in node.names:
            if item.name == "*":
                continue
            submodule = f"{name}.{item.name}"
            submodule_path = _module_file(
                submodule, self.root, self.test_file, self.failures, self.declared)
            if _private(item.name) and (module_path is not None
                                         or submodule_path is not None):
                self.count += 1
            if submodule_path is not None:
                self.aliases[item.asname or item.name] = submodule_path

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if _private(node.attr) and isinstance(node.value, ast.Name):
            module = self.aliases.get(node.value.id)
            if module and _safe_file(module, self.root):
                self.count += 1
        self.generic_visit(node)


def scan(root: Path) -> tuple[list[dict[str, object]], list[str]]:
    """Read Python tests under root and return ranked report rows and failures.

    Promises:
    - Return a private-reach count and missing_promises flag for each parsed
      test module. Report a failed scan separately and continue.
    - Resolve project imports as paths without importing project code.
    """
    root = root.absolute()
    rows: list[dict[str, object]] = []
    test_files, failures = _test_files(root)
    declared = _declared_roots(root, failures)
    for path in test_files:
        relative = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            failures.append(f"decode:{relative}:{type(exc).__name__}")
            continue
        try:
            tree = ast.parse(source, filename=relative)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            failures.append(f"parse:{relative}:{type(exc).__name__}")
            continue
        doc = ast.get_docstring(tree) or ""
        lines = doc.splitlines()
        guard_header = next(
            (index for index, line in enumerate(lines) if line.strip() == "Guards:"),
            None,
        )
        has_promises = any(
            lines[index].strip() == "Promises:"
            and any(line.strip().startswith("- ") for line in lines[index + 1:])
            for index in range(len(lines))
        )
        if guard_header is not None:
            first_entry = next(
                (line.strip() for line in lines[guard_header + 1:] if line.strip()), "",
            )
            has_promises = has_promises or first_entry.startswith("- ")
        reach = _Reach(path, root, failures, declared)
        try:
            reach.visit(tree)
        except (RecursionError, MemoryError) as exc:
            failures.append(f"parse:{relative}:{type(exc).__name__}")
            continue
        rows.append({"path": relative, "private_reach": reach.count,
                     "missing_promises": not has_promises})
    rows.sort(key=lambda row: (-int(row["private_reach"]), not bool(row["missing_promises"]), str(row["path"])))
    failures.sort()
    return rows, failures


def main(argv: list[str] | None = None) -> int:
    """Print the advisory report and return the requested mode's exit status.

    Promises:
    - Print ASCII-safe JSON report rows with stable keys. Strict mode signals
      findings through its exit status.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=_default_root(),
                        help="project root (defaults to the installed project)")
    parser.add_argument("--strict", action="store_true",
                        help="exit nonzero when private reach, missing promises, or scan failures are reported")
    args = parser.parse_args(argv)
    root = args.root.absolute()
    if not root.is_dir():
        parser.error("--root must name a directory")
    rows, failures = scan(root)
    print("Python only: tests in other languages are outside this report.")
    print("Refusal tests and hostile-state tests using internal hooks stay; private reach is not a deletion list.")
    print("Files, worst first:")
    for row in rows:
        print(json.dumps(row, ensure_ascii=True, sort_keys=True))
    if failures:
        print("Scan failures:")
        for failure in failures:
            print(json.dumps(failure, ensure_ascii=True))
    if args.strict and (failures or any(row["private_reach"] or row["missing_promises"] for row in rows)):
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
