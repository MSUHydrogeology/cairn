# SPDX-License-Identifier: MIT
"""Check both direct reference translations through the installed graph.

Guards:
- tests/verify_reference_graph.py
- dev/tools/_graph/languages/matlab/runner.py
- dev/tools/_graph/languages/matlab/reader.py
- dev/tools/_graph/languages/matlab/test_graph_matlab_runner.m

Whole-file guard reasons:
tests/verify_reference_graph.py — the public verifier builds independent
  projects and drives the installed graph commands for both languages.
dev/tools/_graph/languages/matlab/runner.py — the MATLAB graph run checks runtime binding
  and records the selected native file results.
dev/tools/_graph/languages/matlab/reader.py — the reference model's MATLAB files are read, and their
  tests selected, through this reader.
dev/tools/_graph/languages/matlab/test_graph_matlab_runner.m — the installed driver collects and runs
  the selected MATLAB test files through MATLAB's test API.
"""

from pathlib import Path
import subprocess
import sys

import pytest

from tests._repo_root import repository_root


@pytest.mark.skipif(sys.platform != "darwin", reason="the native reference verification runs on the Mac")
def test_reference_model_recorded_graph_pass():
    root = repository_root(Path(__file__))
    result = subprocess.run(
        [sys.executable, "-B", "tests/verify_reference_graph.py", "python", "matlab"],
        cwd=root, capture_output=True, text=True, timeout=300,
    )
    assert result.returncode == 0, result.stdout + result.stderr
