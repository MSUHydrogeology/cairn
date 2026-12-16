# SPDX-License-Identifier: MIT
"""Check the reference translations through the installed graph (R when Rscript exists, Fortran when gfortran exists, and Julia, Rust and Java when CAIRN_JULIA_DEPOT, CAIRN_CARGO_HOME and CAIRN_GSON are set).

Guards:
- reference-model/reference_cli.py
- reference-model/reference_cli.py::main
- reference-model/reference_cli.py::verify

Whole-file guard reasons:
reference-model/reference_cli.py — program
"""

import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

import pytest

from tests._repo_root import repository_root


@pytest.mark.skipif(sys.platform != "darwin", reason="the native reference verification runs on the Mac")
def test_reference_model_recorded_graph_pass():
    root = repository_root(Path(__file__))
    script = root / "reference-model/reference_cli.py"
    cli = runpy.run_path(str(script))
    spec = cli["load_spec"]("python", root / "reference-model/python")
    python = cli["engine"].provide(spec, "python", cli["modeling_folder"](root), "python")
    languages = ["python", "matlab", "javascript"] + (["julia"] if os.environ.get("CAIRN_JULIA_DEPOT") else [])
    languages += (["r"] if shutil.which("Rscript") or Path("/usr/local/bin/Rscript").exists() else [])
    languages += (["rust"] if os.environ.get("CAIRN_CARGO_HOME") else []) + ["c", "cpp"]
    languages += (["fortran"] if shutil.which("gfortran") or Path("/opt/homebrew/bin/gfortran").exists() else [])
    languages += (["java"] if os.environ.get("CAIRN_GSON") else [])
    result = subprocess.run(
        [python, "-B", script, *languages, "verify"],
        cwd=root, capture_output=True, text=True, timeout=1800,
    )
    assert result.returncode == 0, result.stdout + result.stderr
