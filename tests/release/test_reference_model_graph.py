# SPDX-License-Identifier: MIT
"""Check the reference translations through the installed graph (R when Rscript exists, Julia when CAIRN_JULIA_DEPOT and Rust when CAIRN_CARGO_HOME is set).

Guards:
- tests/verify_reference_graph.py

Whole-file guard reasons:
tests/verify_reference_graph.py — program

  projects and drives the installed graph commands for both languages.
  and records the selected native file results.
  tests selected, through this reader.
  the selected MATLAB test files through MATLAB's test API.
"""

import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tests._repo_root import repository_root


@pytest.mark.skipif(sys.platform != "darwin", reason="the native reference verification runs on the Mac")
def test_reference_model_recorded_graph_pass():
    from tests.verify_reference_graph import cli

    root = repository_root(Path(__file__))
    spec = cli.load_spec("python", root / "reference-model/python")
    python = cli.engine.provide(spec, "python", cli.modeling_folder(root), "python")
    languages = ["python", "matlab", "javascript"] + (["julia"] if os.environ.get("CAIRN_JULIA_DEPOT") else [])
    languages += (["r"] if shutil.which("Rscript") or Path("/usr/local/bin/Rscript").exists() else [])
    languages += (["rust"] if os.environ.get("CAIRN_CARGO_HOME") else [])
    result = subprocess.run(
        [python, "-B", "tests/verify_reference_graph.py", *languages],
        cwd=root, capture_output=True, text=True, timeout=1800,
    )
    assert result.returncode == 0, result.stdout + result.stderr
