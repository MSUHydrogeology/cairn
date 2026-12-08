#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare a fresh pytest JUnit report with independently required test files.

This checks file presence and reported outcomes, not node completeness, command
provenance or semantic adequacy. It never runs tests or grants release authority.

In Cairn's own run (no ``--required-files``) one skip is allowed in a required
file: a genuine ``pytest.skip`` whose exact test the project manifest's
native-only list (``NATIVE_ONLY_NODE_IDS``, bound to ``NATIVE_ONLY_POLICY_ID``)
names for the other platform than the one that produced the report. The list is
read as literals, never imported, and every static binding of its two names
must be unique. A listed skip is never the passing case a required file needs.
Use the native release graph verdicts to check which platform-only tests ran
and passed on their own hosts.
An adopter-owned list stays strict and never reads the manifest.

Promises:
- Refuses a test file identity written as a network path.
- Refuses a report whose file and class identities disagree.
- Refuses a release exclusion table that is not valid.
- Reads a platform-only test's ``native`` mark from its own source by ``ast``
  and refuses any other spelling or shape of that mark with its own code.
- Keeps a pytest failure reported even when the membership comparison
  passes.
"""
from __future__ import annotations

import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time
from typing import Iterable, Mapping, NamedTuple
import xml.etree.ElementTree as ET

MAX_REPORT_BYTES = 32 * 1024 * 1024


class CheckError(Exception):
    """The report cannot establish the required file-level result.

    ``code`` is a stable identifier printed after the message; callers and tests
    tell refusals apart by it, never by wording.
    """

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


class NativeSkips(NamedTuple):
    """Native-only test IDs: those whose skip is expected on this host, and those
    that belong on this host and so must never skip here."""

    other_platform: frozenset[str]
    this_platform: frozenset[str]


def _file(root: Path, raw: str) -> str:
    if (not isinstance(raw, str) or not raw or raw.startswith("//") or "\\" in raw
            or any(ord(char) < 32 for char in raw)):
        raise CheckError("invalid test-file identity")
    path = Path(raw)
    if not path.is_absolute():
        if path.drive or path.root:
            raise CheckError("invalid test-file identity")
        parts = PurePosixPath(raw).parts
        if ".." in parts or PurePosixPath(raw).as_posix() != raw:
            raise CheckError("test-file identity is not a canonical relative path")
        path = root / path
    try:
        resolved = path.resolve(strict=True)
        relative = resolved.relative_to(root).as_posix()
    except (OSError, ValueError, RuntimeError) as exc:
        raise CheckError("test file is missing or outside the project") from exc
    if not resolved.is_file() or resolved.suffix != ".py":
        raise CheckError("test identity does not name a Python file")
    return relative


def required_files(root: Path, configured: Path | None) -> set[str]:
    if configured is not None:
        try:
            names = json.loads(configured.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CheckError("required-file configuration is absent or malformed") from exc
        if not isinstance(names, list) or not names:
            raise CheckError("required-file configuration must be a nonempty JSON list")
    else:
        manifest = root / "tests/security_manifest.py"
        try:
            tree = ast.parse(manifest.read_text(encoding="utf-8"))
            definitions = [node.value for node in tree.body
                           if isinstance(node, ast.AnnAssign)
                           and isinstance(node.target, ast.Name)
                           and node.target.id == "SECURITY_FAMILY"]
            if len(definitions) != 1:
                raise ValueError("ambiguous security family")
            family = ast.literal_eval(definitions[0])
        except (OSError, SyntaxError, ValueError, TypeError) as exc:
            raise CheckError("could not read the independent security family") from exc
        if not isinstance(family, dict) or not family:
            raise CheckError("security family must be nonempty")
        if any(not isinstance(name, str) or Path(name).name != name
               or not name.startswith("test_") or not name.endswith(".py")
               for name in family):
            raise CheckError("invalid security family member")
        names = ["tests/" + name for name in family]
        names.append("tests/test_security_marker.py")
    resolved = [_file(root, name) for name in names]
    if len(set(resolved)) != len(resolved):
        raise CheckError("required-file configuration contains duplicate identities")
    return set(resolved)


def _host_tag() -> str:
    """The native-only list's tag for the host that produced the report."""
    return "nt" if os.name == "nt" else "posix"


def _binds(node: ast.AST, name: str) -> bool:
    """Whether *node* can bind *name* anywhere in the module (conservative)."""
    if isinstance(node, ast.Name):
        return node.id == name and isinstance(node.ctx, (ast.Store, ast.Del))
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                         ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
        return getattr(node, "name", None) == name
    if isinstance(node, ast.MatchMapping):
        return node.rest == name
    if isinstance(node, (ast.Global, ast.Nonlocal)):
        return name in node.names
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return any(alias.name == "*" or (alias.asname or alias.name.split(".")[0]) == name
                   for alias in node.names)
    return False


def _policy_literal(tree: ast.Module, name: str) -> object:
    statements = [node for node in tree.body
                  if (isinstance(node, ast.AnnAssign) and node.value is not None
                      and isinstance(node.target, ast.Name) and node.target.id == name)
                  or (isinstance(node, ast.Assign) and len(node.targets) == 1
                      and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name)]
    if len(statements) != 1:
        raise CheckError("native-only policy is absent or not one plain module-level "
                         "assignment: " + name, "policy-malformed")
    try:
        return ast.literal_eval(statements[0].value)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError) as exc:
        raise CheckError("native-only policy is not a literal: " + name,
                         "policy-malformed") from exc


def other_platform_skips(root: Path, host: str) -> NativeSkips:
    """Read the project's native-only list as literals and return its test IDs.

    The manifest is parsed, never imported. The list must be bound exactly once,
    well formed, without duplicates, and match its recorded SHA-256 identity
    (computed as ``tests/security_manifest.py`` computes it).
    """
    names = ("NATIVE_ONLY_NODE_IDS", "NATIVE_ONLY_POLICY_ID")
    try:
        tree = ast.parse((root / "tests/security_manifest.py").read_text(encoding="utf-8"))
    except (OSError, SyntaxError, ValueError) as exc:
        raise CheckError("could not read the native-only policy", "policy-malformed") from exc
    for name in names:
        if sum(_binds(node, name) for node in ast.walk(tree)) > 1:
            raise CheckError("native-only policy is bound more than once: " + name,
                             "policy-bindings-competing")
    rows, declared = (_policy_literal(tree, name) for name in names)
    if type(rows) is not tuple or type(declared) is not str:
        raise CheckError("native-only policy has the wrong type", "policy-malformed")
    grouped: dict[str, set[str]] = {"nt": set(), "posix": set()}
    seen: set[str] = set()
    canonical: list[str] = []
    for entry in rows:
        if type(entry) is not tuple or len(entry) != 2:
            raise CheckError("malformed native-only policy entry", "policy-malformed")
        tag, nodeid = entry
        if type(tag) is not str or tag not in grouped:
            raise CheckError("unknown native-only host", "policy-malformed")
        if (type(nodeid) is not str or not nodeid or not nodeid.isascii()
                or "\n" in nodeid or "\r" in nodeid or nodeid in seen):
            raise CheckError("duplicate or malformed native-only node ID", "policy-malformed")
        path, _, case = nodeid.partition("::")
        if (not case or not path.endswith(".py") or "\\" in path
                or PurePosixPath(path).is_absolute() or ".." in PurePosixPath(path).parts
                or PurePosixPath(path).as_posix() != path):
            raise CheckError("native-only node ID has no canonical file and case",
                             "policy-malformed")
        seen.add(nodeid)
        grouped[tag].add(nodeid)
        canonical.append(f"{tag}\t{nodeid}\n")
    identity = "sha256:" + hashlib.sha256("".join(canonical).encode("ascii")).hexdigest()
    if identity != declared:
        raise CheckError("native-only policy identity mismatch", "policy-digest-mismatch")
    other = "posix" if host == "nt" else "nt"
    return NativeSkips(frozenset(grouped[other]), frozenset(grouped[host]))


#: The mark a platform-only test carries in its own source:
#: ``@pytest.mark.native("posix" | "nt")``, optionally with ``variants=`` set to
#: the bracket contents of the parametrized cases it covers.
NATIVE_HOSTS = ("nt", "posix")


class NativeMark(NamedTuple):
    """A source ``native`` mark: its host, and the named variants (bracket
    contents, without the brackets) or ``None`` when it covers every variant."""

    host: str
    variants: frozenset[str] | None


def _refuse_mark(code: str, relative: str, what: str) -> CheckError:
    return CheckError(f"native mark in {relative} is refused: {what}", code)


def _accepted_mark(call: ast.Call, relative: str) -> NativeMark:
    """Read one decorator that is ``pytest.mark.native(...)``; refuse any other form."""
    func = call.func
    if not (isinstance(func, ast.Attribute) and func.attr == "native"
            and isinstance(func.value, ast.Attribute) and func.value.attr == "mark"
            and isinstance(func.value.value, ast.Name) and func.value.value.id == "pytest"):
        raise _refuse_mark("native-mark-spelling", relative, "not pytest.mark.native")
    if (len(call.args) != 1 or not isinstance(call.args[0], ast.Constant)
            or type(call.args[0].value) is not str):
        raise _refuse_mark("native-mark-argument", relative, "host must be one string literal")
    host = call.args[0].value
    if host not in NATIVE_HOSTS:
        raise _refuse_mark("native-mark-host", relative, "unknown host " + repr(host))
    variants: frozenset[str] | None = None
    for keyword in call.keywords:
        if keyword.arg != "variants" or variants is not None:
            raise _refuse_mark("native-mark-argument", relative, "only variants= is accepted")
        value = keyword.value
        if not isinstance(value, ast.Tuple) or not value.elts:
            raise _refuse_mark("native-mark-variants", relative, "variants must be a nonempty tuple")
        names: list[str] = []
        for element in value.elts:
            if (not isinstance(element, ast.Constant) or type(element.value) is not str
                    or not element.value):
                raise _refuse_mark("native-mark-variants", relative,
                                   "each variant must be a nonempty string literal")
            names.append(element.value)
        if len(set(names)) != len(names):
            raise _refuse_mark("native-mark-variants", relative, "duplicate variant")
        variants = frozenset(names)
    return NativeMark(host, variants)


def _mark_of(node: ast.AST, relative: str, accepted: set[int]) -> NativeMark | None:
    """The native mark on a def's decorator list, if any; at most one."""
    found: list[NativeMark] = []
    for decorator in getattr(node, "decorator_list", []):
        if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) \
                and decorator.func.attr == "native":
            accepted.add(id(decorator.func))
            found.append(_accepted_mark(decorator, relative))
    if len(found) > 1:
        raise _refuse_mark("native-mark-duplicate", relative,
                           getattr(node, "name", "?") + " carries two native marks")
    return found[0] if found else None


def _file_marks(relative: str, tree: ast.Module) -> dict[str, NativeMark]:
    """Marks on the top-level ``test_*`` functions and on the methods of
    top-level classes of one file, keyed ``file::name`` or ``file::Class::name``."""
    accepted: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and any(
                alias.name == "native" or alias.asname == "native" for alias in node.names):
            raise _refuse_mark("native-mark-spelling", relative, "native imported by name")
    marks: dict[str, NativeMark] = {}
    top_names: dict[str, int] = defaultdict(int)
    subclassed: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for base in node.bases:
                if isinstance(base, ast.Name):
                    subclassed.add(base.id)
    for node in tree.body:
        name = getattr(node, "name", None)
        if name is not None:
            top_names[name] += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            mark = _mark_of(node, relative, accepted)
            if mark is not None:
                if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a def test_* takes the mark")
                marks[f"{relative}::{node.name}"] = mark
        elif isinstance(node, ast.ClassDef):
            methods = [item for item in node.body if isinstance(item, ast.FunctionDef)]
            class_marks: dict[str, NativeMark] = {}
            for item in methods:
                mark = _mark_of(item, relative, accepted)
                if mark is None:
                    continue
                if not item.name.startswith("test_"):
                    raise _refuse_mark("native-mark-target", relative,
                                       "only a method test_* takes the mark")
                class_marks[item.name] = mark
            if class_marks:
                if node.name in subclassed or node.keywords or any(
                        not (isinstance(base, ast.Name) and base.id == "object")
                        for base in node.bases):
                    raise _refuse_mark("native-class-base", relative,
                                       node.name + " holds a native mark but is subclassed or has a base")
                for item_name, mark in class_marks.items():
                    marks[f"{relative}::{node.name}::{item_name}"] = mark
            method_names: dict[str, int] = defaultdict(int)
            for item in methods:
                method_names[item.name] += 1
            for item_name, count in method_names.items():
                if count > 1 and f"{relative}::{node.name}::{item_name}" in marks:
                    raise _refuse_mark("native-shadowed", relative,
                                       item_name + " is defined twice in " + node.name)
    for name, count in top_names.items():
        if count > 1 and f"{relative}::{name}" in marks:
            raise _refuse_mark("native-shadowed", relative, name + " is defined twice")
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr == "native" and id(node) not in accepted:
            raise _refuse_mark("native-mark-spelling", relative,
                               "a native mark outside a top-level test decorator")
    return marks


def native_marks(root: Path, paths: Iterable[str]) -> dict[str, NativeMark]:
    """Read the ``native`` marks of the named test files (project-relative paths).

    The files are parsed, never imported. Any form other than the accepted one
    is refused with its own code, so a mark that is not read cannot pass for one
    that is.
    """
    marks: dict[str, NativeMark] = {}
    for relative in sorted(set(paths)):
        try:
            tree = ast.parse((root / relative).read_text(encoding="utf-8"), filename=relative)
        except (OSError, UnicodeError, SyntaxError, ValueError) as exc:
            raise CheckError("native marks: test file cannot be read: " + relative,
                             "marks-malformed") from exc
        for key, mark in _file_marks(relative, tree).items():
            if key in marks:
                raise CheckError("native mark key repeated: " + key, "native-shadowed")
            marks[key] = mark
    return marks


def native_host(marks: Mapping[str, NativeMark], node_id: str) -> str | None:
    """The host a collected node is platform-only for, or ``None``.

    The bracket ID starts at the first ``[`` of the whole node ID, before any
    ``::`` split, so a parameter ID that contains ``::`` stays whole. A variant
    mark covers only the bracket IDs it names, as whole strings.
    """
    head, bracket, rest = node_id.partition("[")
    mark = marks.get(head)
    if mark is None:
        return None
    if mark.variants is None:
        return mark.host
    if bracket and rest.endswith("]") and rest[:-1] in mark.variants:
        return mark.host
    return None


def unmatched(marks: Mapping[str, NativeMark], node_ids: Iterable[str],
              paths: Iterable[str]) -> list[str]:
    """Marked functions and named variants in *paths* that no collected node matches.

    ``native_host`` classifies only nodes that exist, so an absence needs this
    check. It serves both certification collection and the receipt check.
    """
    present = set(node_ids)
    heads = {node.partition("[")[0] for node in present}
    scope = set(paths)
    missing: list[str] = []
    for key in sorted(marks):
        mark = marks[key]
        if key.split("::", 1)[0] not in scope:
            continue
        if mark.variants is None:
            if key not in heads:
                missing.append(key)
            continue
        for variant in sorted(mark.variants):
            node = key + "[" + variant + "]"
            if node not in present:
                missing.append(node)
    return missing


def _native_node(filename: str, classname: str, name: str) -> str:
    """The pytest node ID for a report identity: file, any classes, then the case
    name with its parameter label kept as pytest wrote it."""
    module = ".".join(PurePosixPath(filename).with_suffix("").parts)
    classes = classname[len(module):].split(".")[1:]
    return "::".join([filename, *classes, name])


def _report(path: Path, started_ns: int) -> ET.Element:
    now = time.time_ns()
    if started_ns <= 0 or started_ns > now:
        raise CheckError("invalid run start time")
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode):
            raise CheckError("report must be a regular, non-symlink file")
        if before.st_mtime_ns < started_ns or before.st_mtime_ns > now:
            raise CheckError("report is stale or has a future modification time")
        if before.st_size > MAX_REPORT_BYTES:
            raise CheckError("report exceeds the size limit")
        with path.open("rb") as handle:
            data = handle.read(MAX_REPORT_BYTES + 1)
        after = path.lstat()
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size,
                                  value.st_mtime_ns, value.st_ctime_ns)
        if identity(before) != identity(after) or len(data) > MAX_REPORT_BYTES:
            raise CheckError("report changed during comparison")
        source = data.decode("utf-8-sig")
        if "\x00" in source or "<!DOCTYPE" in source.upper() or "<!ENTITY" in source.upper():
            raise CheckError("report contains unsupported XML declarations")
        document = ET.fromstring(source)  # nosec B314: bounded UTF-8, no DTD/entities
    except (OSError, UnicodeError, ET.ParseError, ValueError) as exc:
        raise CheckError("report is absent or malformed") from exc
    if document.tag == "testsuites":
        suites = list(document)
        if len(suites) != 1 or suites[0].tag != "testsuite":
            raise CheckError("report must describe exactly one pytest suite")
        document = suites[0]
    if document.tag != "testsuite":
        raise CheckError("report is not a pytest test suite")
    return document


def _report_file(raw: object, windows: bool | None = None) -> object:
    """pytest writes the `file=` field with the host's separator, a backslash
    on Windows. Read it as forward slashes there and nowhere else; the
    comparison with the file the classname names, and every later check in
    `_file`, are unchanged."""
    if windows is None:
        windows = os.name == "nt"
    return raw.replace("\\", "/") if windows and isinstance(raw, str) else raw


def compare(root: Path, report: Path, started_ns: int, required: set[str],
            native: NativeSkips | None = None) -> tuple[int, int]:
    """Return (reported cases, listed other-platform skips accepted).

    ``native`` is given only for Cairn's own run; without it any skipped or failed
    case in a required file is refused.

    Promises:
    - Counts only a fresh, valid report with unambiguous test identities and
      passing outcomes for every required file.
    - Accepts a skip only when it is a genuine ``pytest.skip`` named for this
      host's opposite platform by Cairn's literal native-only manifest.
    """
    suite = _report(report, started_ns)
    modules: dict[str, set[str]] = defaultdict(set)
    for path in root.rglob("*.py"):
        relative = path.relative_to(root)
        modules[".".join(relative.with_suffix("").parts)].add(relative.as_posix())
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    seen: set[tuple[str, str]] = set()
    successes: set[str] = set()
    nodes: set[str] = set()
    listed = 0
    for case in suite:
        if case.tag in {"properties", "system-out", "system-err"}:
            continue
        if case.tag != "testcase":
            raise CheckError("report contains an unsupported suite member")
        classname, name = case.get("classname", ""), case.get("name", "")
        if not classname or not name or (classname, name) in seen:
            raise CheckError("report contains an ambiguous or duplicate test identity")
        seen.add((classname, name))
        candidates = set().union(*(paths for module, paths in modules.items()
                                   if classname == module or classname.startswith(module + ".")))
        if len(candidates) != 1:
            raise CheckError("test classname does not resolve to exactly one source file")
        filename = _file(root, candidates.pop())
        if "file" in case.attrib and _file(root, _report_file(case.attrib["file"])) != filename:
            raise CheckError("test file and classname identities disagree")
        outcomes = [child.tag for child in case
                    if child.tag in {"failure", "error", "skipped"}]
        if len(outcomes) > 1 or any(child.tag not in {
                "failure", "error", "skipped", "properties", "system-out", "system-err"
        } for child in case):
            raise CheckError("test case has ambiguous outcomes")
        node = _native_node(filename, classname, name) if native is not None else ""
        if native is not None:
            if node in nodes:
                raise CheckError("two report cases translate to one native test: " + node,
                                 "identity-ambiguous")
            nodes.add(node)
        counts["tests"] += 1
        if outcomes:
            counts[{"failure": "failures", "error": "errors", "skipped": "skipped"}[outcomes[0]]] += 1
            if filename in required:
                listed += _refuse_unless_listed(outcomes[0], case, filename, native, node)
        else:
            successes.add(filename)
    for key, actual in counts.items():
        declared = suite.get(key, "")
        if not re.fullmatch(r"[0-9]+", declared) or int(declared) != actual:
            raise CheckError("suite counts are absent or disagree with reported cases")
    missing = required - successes
    if missing:
        raise CheckError("required files without successful executed cases: "
                         + ", ".join(sorted(missing)), "required-file-no-pass")
    return counts["tests"], listed


def _refuse_unless_listed(outcome: str, case: ET.Element, filename: str,
                          native: NativeSkips | None, node: str) -> int:
    """Refuse a non-passing case in a required file, except a listed skip (returns 1)."""
    if outcome != "skipped":
        raise CheckError("a required file has a failed case: " + filename, "required-case-failed")
    if native is None:
        raise CheckError("a required file has a skipped case: " + filename, "required-case-skipped")
    if node in native.this_platform:
        raise CheckError("a test that belongs on this platform was skipped: " + node,
                         "skip-same-platform")
    if node not in native.other_platform:
        raise CheckError("a required file has a skip the native list does not name: " + node,
                         "skip-unlisted")
    skipped = case.find("skipped")
    if skipped is None or skipped.get("type") != "pytest.skip":
        raise CheckError("a listed test was not skipped by pytest.skip: " + node,
                         "skip-not-genuine")
    return 1


def main(argv: list[str] | None = None) -> int:
    """Promises:
    - Checks the supplied JUnit report against required test files without
      running pytest or claiming node completeness, provenance, or adequacy.
    - Uses Cairn's exact native-only skip policy only for its own required-file
      set; adopter-owned sets stay strict.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--started-ns", type=int, required=True,
                        help="time.time_ns() recorded before the pytest run")
    parser.add_argument("--root", type=Path,
                        help="root to check (defaults to the checkout containing this script)")
    parser.add_argument("--required-files", type=Path,
                        help="adopter-owned JSON list instead of Cairn's security family")
    args = parser.parse_args(argv)
    try:
        root = args.root.resolve(strict=True) if args.root is not None else Path(__file__).resolve().parents[2]
        required = required_files(root, args.required_files)
        native = (other_platform_skips(root, _host_tag())
                  if args.required_files is None else None)
        count, listed = compare(root, args.report, args.started_ns, required, native)
    except (CheckError, OSError, RuntimeError) as exc:
        print(f"release membership: FAIL: {exc} [{getattr(exc, 'code', 'refused')}]",
              file=sys.stderr)
        return 1
    extra = f" (listed other-platform skips accepted: {listed})" if listed else ""
    print(f"release membership: PASS: {len(required)} required files; {count} reported cases{extra}. "
          "File-level outcomes only; no node, provenance or adequacy proof.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
