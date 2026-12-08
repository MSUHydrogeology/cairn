"""TEMPORARY, removed in commit C: the source native marks name exactly the manifest rows.

It collects the marked files with pytest and asserts that the reader's marks,
matched against every collected node ID, give the same host for exactly the
328 rows the manifest still lists. Commit C removes both this file and the list.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
CHECKER = ROOT / "dev/release/check_release_test_members.py"
MANIFEST = ROOT / "tests/security_manifest.py"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows() -> tuple[tuple[str, str], ...]:
    manifest = _load(MANIFEST, "cairn_native_marks_equality_manifest")
    return manifest.NATIVE_ONLY_NODE_IDS


def test_marks_name_exactly_the_manifest_rows():
    rows = _rows()
    files = sorted({node.partition("::")[0] for _, node in rows})
    checker = _load(CHECKER, "cairn_native_marks_equality_checker")
    marks = checker.native_marks(ROOT, files)
    collected = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", *files],
        cwd=ROOT, capture_output=True, text=True, timeout=600, check=False,
    )
    assert collected.returncode == 0, collected.stdout[-2000:] + collected.stderr[-2000:]
    nodes = [line.strip() for line in collected.stdout.splitlines() if "::" in line]
    assert nodes, "no collected nodes"
    marked = {node: checker.native_host(marks, node) for node in nodes}
    marked = {node: host for node, host in marked.items() if host is not None}
    assert marked == {node: host for host, node in rows}
    assert checker.unmatched(marks, nodes, files) == []
