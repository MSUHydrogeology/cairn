# SPDX-License-Identifier: MIT
"""Check both direct reference translations through the installed graph.

Guards:
- reference-model/verify_graph.py

Whole-file guard reasons:
reference-model/verify_graph.py — the public verifier builds independent
  projects and drives the installed graph commands for both languages.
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
        [sys.executable, "-B", "reference-model/verify_graph.py", "python", "matlab"],
        cwd=root, capture_output=True, text=True, timeout=300,
    )
    assert result.returncode == 0, result.stdout + result.stderr
