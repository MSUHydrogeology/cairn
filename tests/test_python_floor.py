"""Floor check: vermin-based Python minimum-version assertion.

Guards:
- install/_scaffold/
- install/_scaffold/__init__.py
- install/_scaffold/_guard.py
- install/_scaffold/cli.py
- install/_scaffold/config.py
- install/_scaffold/install.py
- install/_scaffold/layout_catalog.py
- install/_scaffold/layout_migration.py
- install/_scaffold/lockfile.py
- install/_scaffold/merge.py
- install/_scaffold/security.py
- install/_scaffold/skill_copy_receipts.py
- install/_scaffold/slotmerge.py
- install/_scaffold/upgrade.py

Whole-file guard reasons:
install/_scaffold/ — the folder entry stays for its one Markdown file; the test scans the folder's Python files, each guarded below because a folder entry does not select on a Python edit.
install/_scaffold/__init__.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/_guard.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/cli.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/config.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/install.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/layout_catalog.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/layout_migration.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/lockfile.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/merge.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/security.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/skill_copy_receipts.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/slotmerge.py — vermin reads this source file for the newest syntax it uses.
install/_scaffold/upgrade.py — vermin reads this source file for the newest syntax it uses.
Source: docs/methodology/runtime-contract.md:11 (requires-python >=3.11).

Verifies that the scaffold engine (``bootstrap/_scaffold/``) does not

require a Python version **higher** than the declared supported minimum
(>=3.11).

**What triggers it.** A person or agent runs the node directly with
``python -m pytest tests/test_python_floor.py``. If its Mac release evidence
is missing, run ``python -B dev/tools/test_graph_run.py run --certification
--files tests/test_python_floor.py``. The Mac graph requires a passing
receipt for this node. A missing ``vermin`` leaves a named gap.

The measured syntactic floor via ``vermin 1.8.0`` is 3.7; the declared
supported minimum is 3.11 (3.7–3.9 are all EOL; 3.8 reached end-of-life
2024-10, 3.9 in 2025-10).  This test asserts that the detected minimum does
not *exceed* 3.11 — a regression guard that fires if a future engine change
inadvertently raises the floor above the declared support line.

The check skips gracefully when ``vermin`` is not importable or not
on PATH; vermin is a dev/test-only dependency (install via
``pip install -r tests/requirements-dev.txt``). That graceful skip is
for the ordinary contributor run only -- see *What triggers it* above.

A container-pinned compile check (compiling the engine inside a
container pinned to exactly Python 3.11) is a noted future enhancement
that provides deeper assurance; the vermin-based check is the v1
mechanism and is sufficient as a regression guard.

Run from the cairn repo root:
    python -m pytest tests/test_python_floor.py -v
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
ENGINE_DIR = CAIRN_ROOT / "install" / "_scaffold"

# The declared supported minimum floor — >=3.11: the earliest non-EOL Python
# with meaningful runway (3.8 EOL 2024-10, 3.9 EOL 2025-10, 3.10 EOL ~2026-10).
# The single source of this number is docs/methodology/runtime-contract.md; keep them
# in lockstep. This is the assertion bound: the detected minimum must be <= this.
DECLARED_FLOOR = (3, 11)


# ---------------------------------------------------------------------------
# Skip guard: vermin may not be installed in all environments.
# ---------------------------------------------------------------------------

def _vermin_cmd() -> list[str] | None:
    """Return the vermin invocation command, or None if vermin is unavailable.

    vermin installs as a standalone executable, not as a ``python -m vermin``
    module. Try the ``vermin`` binary on PATH first; if that fails, try the
    ``vermin`` script next to the current interpreter (common in conda/venv).
    """
    # Try PATH-resolved vermin binary. FileNotFoundError/OSError when vermin
    # is absent must yield a graceful skip (None), not a collection error.
    try:
        result = subprocess.run(
            ["vermin", "--version"],
            capture_output=True,
            timeout=10,
        )
        if result.returncode == 0:
            return ["vermin"]
    except (FileNotFoundError, OSError):
        pass

    # Try interpreter-adjacent script (e.g. conda env bin/vermin)
    import shutil
    interpreter_dir = Path(sys.executable).parent
    candidate = shutil.which("vermin", path=str(interpreter_dir))
    if candidate:
        try:
            result2 = subprocess.run(
                [candidate, "--version"],
                capture_output=True,
                timeout=10,
            )
            if result2.returncode == 0:
                return [candidate]
        except (FileNotFoundError, OSError):
            pass

    return None


def _vermin_available() -> bool:
    """Return True if a usable vermin executable is found."""
    return _vermin_cmd() is not None


_SKIP_REASON = (
    "vermin is not installed; install dev dependencies with "
    "'pip install -r tests/requirements-dev.txt' to run this check"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_vermin(target: Path) -> tuple[int, int] | None:
    """Run vermin over *target* and return the detected (major, minor) floor.

    Returns ``None`` if vermin cannot parse a floor (unexpected output).
    The ``--backport dataclasses,typing`` flags account for the engine's
    use of ``dataclasses`` and ``typing`` (available as stdlib since 3.7),
    which vermin may otherwise flag as 3.7+ features.

    Note: vermin is a standalone CLI executable, not a ``python -m`` module.
    """
    base_cmd = _vermin_cmd()
    if base_cmd is None:
        return None
    # --eval-annotations is intentionally OMITTED: every engine module uses
    # `from __future__ import annotations`, so annotations are string-form at
    # runtime and 3.9-form annotation syntax is not a runtime requirement.
    # Adding the flag would wrongly raise the measured floor 3.7 -> 3.9.
    cmd = base_cmd + [
        "--backport", "dataclasses",
        "--backport", "typing",
        str(target),
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=60,
    )
    # vermin outputs lines like:
    #   Minimum required versions: 3.7
    #   Incompatible versions:     2.x
    # Combine stdout + stderr since tips go to stdout and the result line
    # may appear in either stream depending on version.
    output = result.stdout + result.stderr
    for line in output.splitlines():
        if line.startswith("Minimum required versions:"):
            version_str = line.split(":", 1)[1].strip()
            # version_str is "3.7" or "~3.7" (no-min) etc.
            version_str = version_str.lstrip("~").strip()
            try:
                parts = version_str.split(".")
                return (int(parts[0]), int(parts[1]))
            except (IndexError, ValueError):
                return None
    return None


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestPythonFloor:
    @pytest.mark.skipif(not _vermin_available(), reason=_SKIP_REASON)
    def test_engine_floor_does_not_exceed_declared_minimum(self) -> None:
        """The scaffold engine's detected Python floor must not exceed 3.11.

        This is a regression guard: if a future change raises the engine's
        minimum requirement above the declared >=3.11 floor, this test fails
        and the floor declaration in ``docs/methodology/runtime-contract.md`` must
        be updated intentionally.

        Pass condition: detected_floor <= DECLARED_FLOOR (i.e., <=3.11).
        """
        assert ENGINE_DIR.is_dir(), (
            f"Engine directory not found at {ENGINE_DIR}; "
            "run from the cairn repo root"
        )
        detected = _run_vermin(ENGINE_DIR)
        assert detected is not None, (
            "vermin did not produce a parseable 'Minimum required versions' "
            f"line for {ENGINE_DIR}; check vermin output manually"
        )
        detected_major, detected_minor = detected
        declared_major, declared_minor = DECLARED_FLOOR
        assert (detected_major, detected_minor) <= (declared_major, declared_minor), (
            f"Engine floor detected by vermin is {detected_major}.{detected_minor}, "
            f"which EXCEEDS the declared supported minimum "
            f"{declared_major}.{declared_minor}. "
            "Update docs/methodology/runtime-contract.md if the floor increase is "
            "intentional, or lower the engine's minimum Python requirement."
        )
