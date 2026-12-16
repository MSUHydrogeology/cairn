"""Neutrality scans every nonempty file type in the installer manifest.

Guards:
- dev.release.quality_gate.main
- dev.release.quality_gate.run_gates
- dev.release.quality_gate._run_neutrality
- dev.release.quality_gate._walk_neutrality_files
- dev.release.quality_gate._scan_neutrality_file
- dev.release.quality_gate._NEUTRALITY_FILE_SUFFIXES
- dev.release.quality_gate._VENDOR_DENYLIST
- dev.release.quality_gate._ALL_NEUTRALITY_TOKENS
- dev.release.quality_gate.GateReport
- install/scaffold.py
- dev.release.quality_gate._print_report

Whole-file guard reasons:
install/scaffold.py — program
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from dev.release import quality_gate as qg
from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))

_EACH_FILE_ONCE = "every file written fails once, on line 1"


def _shipped_type_files() -> dict:
    """One vendor-naming file per file type the installer ships.  A new shipped
    type (a shell-script hook, say) must fail here, not pass the gate unread.
    An empty source file has nothing to scan, so it adds no type."""
    manifest = subprocess.run(
        [sys.executable, str(CAIRN_ROOT / "install" / "scaffold.py"),
         "--manifest"], capture_output=True, text=True, check=True,
        cwd=CAIRN_ROOT).stdout
    sources = [line.split("\t")[1] for line in manifest.splitlines()
               if line and not line.startswith("#")]
    assert len(sources) > 50
    suffixes = sorted({Path(src).suffix for src in sources
                       if (CAIRN_ROOT / "templates" / src).stat().st_size > 0})
    return {f"templates/core/x{suffix}": "Written with Claude.\n"
            for suffix in suffixes}


_VERDICTS = [
    pytest.param(
        _shipped_type_files, _EACH_FILE_ONCE, [],
        id="every-file-type-the-installer-ships-is-read"),
]


@pytest.mark.parametrize("files, fails, printed", _VERDICTS)
def test_neutrality_gate_verdicts_through_its_cli(
    tmp_path, capsys, files, fails, printed,
):
    """Names fail, exemptions are scoped and need a reason, and templates
    refuse every exemption.  Judged by the exit status, the failing
    (path, line) pairs and the exemption reasons the report echoes."""
    if callable(files):
        files = files()
    if fails == _EACH_FILE_ONCE:
        fails = [(path, 1) for path in files]
    for rel, text in files.items():
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    code = qg.main(
        ["--sub", "neutrality", "--report", "--root", str(tmp_path)])
    rows = [line.split("\t", 4) for line in capsys.readouterr().out.splitlines()]
    failed = sorted((row[2], int(row[3])) for row in rows if row[1] == "fail")
    echoed = [reason for reason in printed
              if any(reason in row[4] for row in rows if row[1] == "info")]
    assert (code, failed, echoed) == (1 if fails else 0, sorted(fails), printed)
