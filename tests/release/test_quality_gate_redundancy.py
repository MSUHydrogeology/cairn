"""A live callback invoked by name and checked by the redundancy gate.

Guards:
- tests/quality_gate.py
- tests/quality_gate_unused_def_whitelist.py

Whole-file guard reasons:
tests/quality_gate.py — the fixture runs the command with `--sub redundancy --report` and checks the report.
tests/quality_gate_unused_def_whitelist.py — the report must omit the listed callback while reporting an unrelated unused definition.
"""
from __future__ import annotations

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


def _public_report(root: Path, *options: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable, str(QG_SRC), "--root", str(root),
            "--sub", "redundancy", "--report", *options,
        ],
        cwd=CAIRN_ROOT, capture_output=True, text=True, check=False,
    )


def _report_rows(result: subprocess.CompletedProcess[str]) -> list[str]:
    return [line for line in result.stdout.splitlines() if line]


class TestR6UnusedDef:
    def test_cli_whitelists_unreferenced_argparse_callback(self, tmp_path):
        release = tmp_path / "dev/release"
        release.mkdir(parents=True)
        callback = release / "claim_cli.py"
        callback.write_text(
            "import sys\n"
            "\n"
            "def _cmd_claim(args):\n"
            "    print('claimed:' + args[0])\n"
            "\n"
            "def unrelated_unused():\n"
            "    return None\n"
            "\n"
            "def main():\n"
            "    name, *args = sys.argv[1:]\n"
            "    return globals()[name](args)\n"
            "\n"
            "if __name__ == '__main__':\n"
            "    main()\n"
        )
        invoked = subprocess.run(
            [sys.executable, str(callback), "_cmd_claim", "fixture"],
            cwd=tmp_path, capture_output=True, text=True, check=False,
        )
        assert invoked.returncode == 0
        assert invoked.stdout.strip() == "claimed:fixture"

        report = _public_report(tmp_path)
        rows = _report_rows(report)
        assert report.returncode == 1, report.stdout
        assert not any("_cmd_claim" in row for row in rows), report.stdout
        assert any(
            "R6 def `unrelated_unused`" in row for row in rows
        ), report.stdout
