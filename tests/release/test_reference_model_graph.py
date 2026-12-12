# SPDX-License-Identifier: MIT
"""Check the reference translations through the installed graph (R when Rscript exists, Julia when CAIRN_JULIA_DEPOT and Rust when CAIRN_CARGO_HOME is set).

Guards:
- tests/verify_reference_graph.py
- dev/tools/_test_graph/languages/matlab/runner.py
- dev/tools/_test_graph/languages/matlab/reader.py
- dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m
- dev/tools/_test_graph/languages/javascript/runner.py
- dev/tools/_test_graph/languages/julia/runner.py
- dev/tools/_test_graph/languages/r/runner.py
- dev/tools/_test_graph/languages/rust/runner.py

Whole-file guard reasons:
tests/verify_reference_graph.py — the public verifier builds independent
  projects and drives the installed graph commands for both languages.
dev/tools/_test_graph/languages/matlab/runner.py — the MATLAB graph run checks runtime binding
  and records the selected native file results.
dev/tools/_test_graph/languages/matlab/reader.py — the reference model's MATLAB files are read, and their
  tests selected, through this reader.
dev/tools/_test_graph/languages/matlab/test_graph_matlab_runner.m — the installed driver collects and runs
  the selected MATLAB test files through MATLAB's test API.
dev/tools/_test_graph/languages/javascript/runner.py — the Node graph run binds the runtime and records file results.
dev/tools/_test_graph/languages/julia/runner.py — the Julia graph run binds the runtime and manifest and records results.
dev/tools/_test_graph/languages/r/runner.py — the R graph run binds the runtime and the package list and records results.
dev/tools/_test_graph/languages/rust/runner.py — the cargo graph run binds the toolchain, manifest and lock and records results.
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
