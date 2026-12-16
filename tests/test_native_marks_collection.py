"""Collection in a fixture tree: pytest's applied native marks and the reader must agree.

The fixture tree holds conftest.py, the checker, and the installed graph
reader. Each case runs a real pytest in that tree.

Guards:
- dev/release/check_release_test_members.py::native_marks
- dev/release/check_release_test_members.py::native_host
- dev/release/check_release_test_members.py::_graph_reader
- dev/tools/_test_graph/languages/python/marks.py::read_native_marks
- tests/conftest.py
- dev/tools/_test_graph/core/release.py::native_host

Whole-file guard reasons:
tests/conftest.py — computed-load
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

from tests._graph_started import graph_started_args
from tests._graph_fixture import install_graph_readers
from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
OTHER = "posix" if os.name == "nt" else "nt"


def _tree(tmp_path: Path, source: str) -> Path:
    (tmp_path / "tests").mkdir()
    (tmp_path / "dev/release").mkdir(parents=True)
    shutil.copyfile(ROOT / "tests/conftest.py", tmp_path / "tests/conftest.py")
    shutil.copyfile(ROOT / "dev/release/check_release_test_members.py",
                    tmp_path / "dev/release/check_release_test_members.py")
    install_graph_readers(ROOT, tmp_path)
    (tmp_path / "tests/test_native_fixture.py").write_text(source, encoding="utf-8")
    return tmp_path


def _run(root: Path) -> subprocess.CompletedProcess:
    # The fixture tree is its own run; drop a launcher's approval for the outer run.
    env = {key: value for key, value in os.environ.items()
           if key not in ("CAIRN_APPROVED_TEST_FILES", "CAIRN_GRAPH_LAUNCH_REQUEST")}
    env.update({"CAIRN_FULL_SUITE": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    return subprocess.run(
        [sys.executable, "-B", "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider",
         *graph_started_args(root)],
        cwd=str(root), env=env, capture_output=True, text=True, check=False, timeout=300)


def test_a_mark_pytest_applies_but_the_reader_cannot_read_is_refused(tmp_path):
    # The mark is applied through getattr, which the reader does not read, so pytest
    # applies a native mark the reader has no entry for.
    root = _tree(tmp_path, (
        "import pytest\n"
        f"@getattr(pytest.mark, 'native')({OTHER!r})\n"
        "def test_hidden():\n"
        "    from pathlib import Path\n    Path('body-ran').touch()\n"))
    proc = _run(root)
    assert proc.returncode == 4, proc.stdout + proc.stderr
    assert "test_hidden" in proc.stderr
    assert not (root / "body-ran").exists()


def test_a_reader_entry_pytest_does_not_apply_is_refused(tmp_path):
    # The def carries the mark; a later assignment rebinds the name, so pytest collects an unmarked test.
    root = _tree(tmp_path, (
        "import pytest\nfrom pathlib import Path\n"
        f"@pytest.mark.native({OTHER!r})\n"
        "def test_rebound():\n    assert True\n"
        "test_rebound = lambda: Path('body-ran').touch()\n"))
    proc = _run(root)
    assert proc.returncode == 4, proc.stdout + proc.stderr
    assert "test_rebound" in proc.stderr
    assert not (root / "body-ran").exists()


def test_an_unnamed_variant_of_a_variant_marked_test_runs_normally(tmp_path):
    # Only the named case 'a' is platform-only; the unnamed case 'b' collects and runs on this host.
    root = _tree(tmp_path, (
        "import pytest\nfrom pathlib import Path\n"
        "@pytest.mark.parametrize('case', ['a', 'b'])\n"
        f"@pytest.mark.native({OTHER!r}, variants=('a',))\n"
        "def test_cases(case):\n    Path(f'ran-{case}').touch()\n"))
    proc = _run(root)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (root / "ran-b").is_file()
    assert not (root / "ran-a").exists()
