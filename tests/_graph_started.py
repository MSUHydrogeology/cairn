"""Make a scratch pytest run look graph-started, for tests that run Cairn's own conftest.

Cairn's `tests/conftest.py` refuses a pytest run the test graph did not start,
which it recognises by the `--graph-results` option the graph's pytest plugin
registers. A test that copies that conftest into a scratch tree and runs pytest
there needs the option registered; this writes a stub plugin that registers it
and nothing else.

`tests/test_broad_run_guard.py`, `tests/test_native_marks_collection.py` and
`tests/release/test_security_check.py` import it.

Promises:
- Return the pytest arguments that load a stub registering `--graph-results`, run from the given folder.
"""
from __future__ import annotations

from pathlib import Path

_STUB = (
    "def pytest_addoption(parser):\n"
    "    parser.addoption('--graph-results', action='store', default=None,"
    " dest='graph_results')\n"
)


def graph_started_args(root: Path) -> list[str]:
    """Write the stub into ``root`` and return the arguments for a run started there."""
    (root / "graph_started_stub.py").write_text(_STUB, encoding="utf-8")
    return ["-p", "graph_started_stub", "--graph-results", str(root / "graph-results.json")]
