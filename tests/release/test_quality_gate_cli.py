"""A failing child pytest through the quality-gate machine report.

Guards:
- tests/quality_gate.py

Whole-file guard reasons:
tests/quality_gate.py -- the public command runs the order-independence check and prints the child failure in the machine report.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
QG_SRC = CAIRN_ROOT / "tests" / "quality_gate.py"

pytestmark = pytest.mark.skipif(
    not QG_SRC.exists(), reason="quality_gate.py not available",
)


def _load_qg(name: str = "_quality_gate_under_test") -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, QG_SRC)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def qg() -> ModuleType:
    return _load_qg()


class TestReportFlattenNewlines:
    """Regression: machine-mode `--report` promises
    one-finding-per-line TAB-separated output, but a multi-line finding
    message (e.g. order-independence echoes pytest stderr) used to
    break that contract by emitting raw newlines.  Now newlines are
    `\\n`-escaped in machine mode; the regression test drives a
    failing order-independence fixture through `main(... --report)`
    and asserts every output line begins with a sub-gate token.
    """

    def _write_failing_fixture_suite(self, target: Path) -> None:
        (target / "_fixture_tests").mkdir()
        (target / "_fixture_tests" / "conftest.py").write_text(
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
        (target / "_fixture_tests" / "test_fail.py").write_text(
            "def test_a(): assert False, 'multi\\nline\\nfailure'\n"
        )

    def test_report_flattens_multiline_failure_message(
        self, qg, tmp_path, capsys,
    ):
        self._write_failing_fixture_suite(tmp_path)
        rc = qg.main([
            "--root", str(tmp_path), "--sub", "order-independence",
            "--seed", "0", "--test-dir", "_fixture_tests", "--report",
        ])
        assert rc == 1  # failure propagates
        out = capsys.readouterr().out
        sub_gate_tokens = {"order-independence", "neutrality", "redundancy"}
        # Every emitted line must begin with a sub-gate token; no
        # mid-message newlines may leak through to break parsing.
        for line in out.strip().split("\n"):
            assert line == "" or line.split("\t", 1)[0] in sub_gate_tokens, (
                f"machine-mode --report emitted a non-finding line "
                f"(likely a leaked newline in a message): {line!r}"
            )
