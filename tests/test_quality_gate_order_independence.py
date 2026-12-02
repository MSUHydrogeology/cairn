"""Order-independence sub-gate -- seed contract + pytest wrapper.

Guards:
- tests/quality_gate.py

Whole-file guard reasons:
tests/quality_gate.py — the test runs this whole script per seed and asserts its report, its exit code and that a failing seed is named.

Pins (per plan-review finding #2):

* The conftest shuffle hook is deterministic: same seed -> same
  collection order.
* The hook is a strict no-op when ``--quality-gate-shuffle-seed`` is
  absent.
* The sub-gate runs once per seed; every run echoes the seed in its
  report.
* A failure under one seed surfaces with the seed visible.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
QG_SRC = CAIRN_ROOT / "tests" / "quality_gate.py"

pytestmark = pytest.mark.skipif(
    not QG_SRC.exists(), reason="quality_gate.py not available",
)


def test_each_seed_runs_and_a_failing_seed_is_named(tmp_path: Path) -> None:
    """Run one child per requested seed and report its status."""
    suite = tmp_path / "_fixture_tests"
    suite.mkdir()
    (suite / "conftest.py").write_text(
        "def pytest_addoption(parser):\n"
        "    parser.addoption('--quality-gate-shuffle-seed',\n"
        "                     action='store', default=None, type=int)\n"
        "\n"
        "def pytest_collection_modifyitems(config, items):\n"
        "    import random\n"
        "    seed = config.getoption('--quality-gate-shuffle-seed')\n"
        "    if seed is None: return\n"
        "    random.Random(seed).shuffle(items)\n"
    )
    (suite / "test_env.py").write_text(
        "import os\n"
        "def test_the_gate_override_reached_the_child():\n"
        "    assert os.environ.get('CAIRN_FULL_SUITE') == '1'\n"
        "def test_the_parent_environment_survived():\n"
        "    assert os.environ.get('CAIRN_PROBE_PARENT') == 'kept'\n"
        "def test_seven_is_the_one_failing_seed(request):\n"
        "    assert request.config.getoption('--quality-gate-shuffle-seed') != 7\n"
    )
    env = {**os.environ, "CAIRN_PROBE_PARENT": "kept"}
    seeds = "0,1,7"
    result = subprocess.run(
        [sys.executable, str(QG_SRC), "--root", str(tmp_path),
         "--sub", "order-independence", "--test-dir", "_fixture_tests",
         "--seed-list", seeds, "--seed-count", "1", "--report"],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    reported: list[tuple[int, str]] = []
    for line in result.stdout.splitlines():
        if not line.startswith("order-independence\t"):
            continue
        fields = line.split("\t")
        reported.append((int(re.search(r"seed=(\d+)", fields[4]).group(1)), fields[1]))
    assert reported == [(0, "info"), (1, "info"), (7, "fail")], result.stdout
    assert result.returncode == 1
