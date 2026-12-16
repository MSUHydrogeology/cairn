#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compare a fresh pytest JUnit report with independently required test files.

This checks file presence and reported outcomes, not node completeness, command
provenance or semantic adequacy. It never runs tests or grants release authority.

In Cairn's own run (no ``--required-files``) one skip is allowed in a required
file: a genuine ``pytest.skip`` of a test whose own source ``native`` mark
names the other platform than the one that produced the report. The marks are
read by ``ast`` from the required test files, never imported. A skip with no
such mark, or on this platform, is refused. A marked skip is never the passing
case a required file needs. Use the native release graph verdicts to check
which platform-only tests ran and passed on their own hosts.
An adopter-owned list stays strict and reads no marks.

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
from collections import defaultdict
from functools import lru_cache
import hashlib
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time
from typing import TYPE_CHECKING, Iterable, Mapping
import xml.etree.ElementTree as ET

if TYPE_CHECKING:
    from dev.tools._test_graph.core.release import NativeMark

_SCRIPT_ROOT = Path(__file__).resolve().parents[2]
MAX_REPORT_BYTES = 32 * 1024 * 1024
MAX_SECURITY_MANIFEST_BYTES = 1024 * 1024
_MARKS_MODULE = "_test_graph.languages.python.marks"


class CheckError(Exception):
    """The report cannot establish the required file-level result.

    ``code`` is a stable identifier printed after the message; callers and tests
    tell refusals apart by it, never by wording.
    """

    def __init__(self, message: str, code: str = "refused") -> None:
        super().__init__(message)
        self.code = code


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


def _security_family(root: Path) -> list[str]:
    reader = _graph_reader("_test_graph.core.formats")
    try:
        with (root / "tests/security_manifest.json").open("rb") as stream:
            family = reader.load_json(stream.read(MAX_SECURITY_MANIFEST_BYTES + 1),
                                      MAX_SECURITY_MANIFEST_BYTES)
    except (OSError, ValueError) as exc:
        raise CheckError("could not read the independent security family") from exc
    if not isinstance(family, dict) or not family:
        raise CheckError("security family must be a nonempty JSON object")
    for name, record in family.items():
        if not name.startswith("tests/") or not PurePosixPath(name).name.startswith("test_"):
            raise CheckError("invalid security family member")
        if (not isinstance(record, dict) or set(record) != {"owner", "reason"}
                or any(not isinstance(value, str) or not value.strip() for value in record.values())):
            raise CheckError("security family members need a nonblank owner and reason")
    return list(family)


def required_files(root: Path, configured: Path | None) -> set[str]:
    """Promises:
    - Without an explicit list, reads a strict JSON security family with an
      owner and reason for each member, and adds the security marker.
    - The security family and marker use exact test paths, with one identity per file.
    - An explicit list is read independently of Cairn's security family.
    """
    if configured is None:
        names = [*_security_family(root), "tests/test_security_marker.py"]
    else:
        try:
            names = json.loads(configured.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise CheckError("required-file configuration is absent or malformed") from exc
        if not isinstance(names, list) or not names:
            raise CheckError("required-file configuration must be a nonempty JSON list")
    resolved = [_file(root, name) for name in names]
    if len(set(resolved)) != len(resolved):
        raise CheckError("required-file configuration contains duplicate identities")
    if configured is None:
        if names != resolved:
            raise CheckError("security family and marker must name their exact test paths")
        try:
            entries = [(root / name).stat() for name in resolved]
        except OSError as exc:
            raise CheckError("a security family member or the marker could not be read") from exc
        if len({(entry.st_dev, entry.st_ino) for entry in entries}) != len(entries):
            raise CheckError("security family and marker must name distinct test files")
    return set(resolved)


def _host_tag() -> str:
    """The source `native` mark's tag for the host that produced the report."""
    return "nt" if os.name == "nt" else "posix"


@lru_cache(maxsize=2)
def _graph_reader(module: str):
    tools = _SCRIPT_ROOT / "dev/tools"
    label, code = ("mark", "marks-unavailable") if module == _MARKS_MODULE else (
        "JSON", "manifest-unavailable")
    old_path = sys.path[:]
    try:
        sys.path.insert(0, str(tools))
        reader = importlib.import_module(module)
    except ImportError as error:
        raise CheckError(f"the installed graph {label} reader is unavailable", code) from error
    finally:
        sys.path[:] = old_path
    expected = tools.joinpath(*module.split(".")).with_suffix(".py")
    location = getattr(reader, "__file__", None)
    if location is None or Path(location).resolve() != expected:
        raise CheckError(f"the installed graph {label} reader has a foreign origin", code)
    return reader


def native_marks(root: Path, paths: Iterable[str]) -> dict[str, NativeMark]:
    """Read the named files with the installed graph's native mark reader.

    Promises:
    - Read the named sources as data without importing test files.
    - Preserve the graph reader's refusal codes as CheckError.
    """
    sources = {}
    for relative in sorted(set(paths)):
        try:
            sources[relative] = (root / relative).read_bytes()
        except OSError as error:
            raise CheckError("native marks: test file cannot be read: " + relative,
                             "marks-malformed") from error
    if not sources:
        return {}
    reader = _graph_reader(_MARKS_MODULE)
    try:
        return reader.read_native_marks(sources, "native")
    except reader.NativeMarkError as error:
        raise CheckError(str(error), error.code) from error


def native_host(marks: Mapping[str, NativeMark], node_id: str) -> str | None:
    """Return the host of an exactly marked node.

    Promises:
    - Keep named parameter variants distinct.
    """
    return _graph_reader(_MARKS_MODULE).native_host(marks, node_id) if marks else None


def unmatched(marks: Mapping[str, NativeMark], node_ids: Iterable[str],
              paths: Iterable[str]) -> list[str]:
    """Find marked cases that the named files did not collect.

    Promises:
    - Return missing functions or exact marked variants in the given files.
    """
    return _graph_reader(_MARKS_MODULE).unmatched(marks, node_ids, paths) if marks else []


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
            marks: Mapping[str, NativeMark] | None = None) -> tuple[int, int]:
    """Return (reported cases, listed other-platform skips accepted).

    ``marks`` is given only for Cairn's own run: the ``native`` marks of the
    required files. Without it any skipped or failed case in a required file is
    refused.

    Promises:
    - Counts only a fresh, valid report with unambiguous test identities and
      passing outcomes for every required file.
    - Accepts a skip only when it is a genuine ``pytest.skip`` of a test whose
      source ``native`` mark names this host's opposite platform.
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
        node = _native_node(filename, classname, name) if marks is not None else ""
        if marks is not None:
            if node in nodes:
                raise CheckError("two report cases translate to one native test: " + node,
                                 "identity-ambiguous")
            nodes.add(node)
        counts["tests"] += 1
        if outcomes:
            counts[{"failure": "failures", "error": "errors", "skipped": "skipped"}[outcomes[0]]] += 1
            if filename in required:
                listed += _refuse_unless_listed(outcomes[0], case, filename, marks, node)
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
                          marks: Mapping[str, NativeMark] | None, node: str) -> int:
    """Refuse a non-passing case in a required file, except a skip that the test's
    own ``native`` mark places on the other host (returns 1)."""
    if outcome != "skipped":
        raise CheckError("a required file has a failed case: " + filename, "required-case-failed")
    if marks is None:
        raise CheckError("a required file has a skipped case: " + filename, "required-case-skipped")
    host = _host_tag()
    marked = native_host(marks, node)
    if marked == host:
        raise CheckError("a test that belongs on this platform was skipped: " + node,
                         "skip-same-platform")
    if marked is None:
        raise CheckError("a required file has a skip no native mark names: " + node,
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
    - Uses the skips the source `native` marks declare only for its own required-file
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
        root = args.root.resolve(strict=True) if args.root is not None else _SCRIPT_ROOT
        required = required_files(root, args.required_files)
        marks = (native_marks(root, sorted(required))
                 if args.required_files is None else None)
        count, listed = compare(root, args.report, args.started_ns, required, marks)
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
