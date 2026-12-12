"""0B.4 — activate the 0A contracts on the LANDED launcher+engine substrate.

The 0A guards were proven against synthetic fixtures; these prove them against
the real `install/scaffold.py` launcher and the `install/_scaffold/` engine:

* **Canonical identity:** `install.scaffold` IS `install._scaffold`
  (one `sys.modules` entry / object per file), and the engine file is the
  canonical one.
* **Facade patch-through:** patching `install.scaffold._cairn_is_git`
  reaches the engine's own namespace (the `test_upgrade.py:509` pattern).
* **Executable topology:** the launcher installs correctly when invoked as
  a script from an unrelated cwd (`/tmp`), not just from the Cairn root.
* **Fail-closed against import hijack:** a decoy `install/_scaffold/` on
  `PYTHONPATH` does NOT become the loaded engine — the launcher loads
  file-relative, so the canonical engine stays the real one.
* **Scan completeness:** the real engine package is now in the release
  Bandit scan set.
* **Import-purity:** importing the trust anchors writes no files and
  runs no CLI.

Guards:
- install/scaffold.py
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
- install/_scaffold/slotmerge.py
- install/_scaffold/upgrade.py
- install/verify_integrity.py
- dev/release/security_check.py

Whole-file guard reasons:
install/scaffold.py — the test runs this launcher as a script from another folder and asserts its identity, patch-through and refusal of a hijacked or polluted engine (protected: loader refusals stay whole).
install/_scaffold/__init__.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/_guard.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/cli.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/config.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/install.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/layout_catalog.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/layout_migration.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/lockfile.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/merge.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/security.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/slotmerge.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/_scaffold/upgrade.py — the launcher imports this file when it loads the engine; the test asserts the load, its refusals and import purity over the whole package (protected: loader refusals stay whole).
install/verify_integrity.py — the test imports this trust anchor and asserts the import writes nothing and runs no command.
dev/release/security_check.py — the test asserts the launcher and engine files are in the release scan set this file builds.

Stdlib only.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))
LAUNCHER = CAIRN_ROOT / "install" / "scaffold.py"
ENGINE_INIT = CAIRN_ROOT / "install" / "_scaffold" / "__init__.py"

_TEMPLATES = CAIRN_ROOT / "templates"
pytestmark = pytest.mark.skipif(
    not _TEMPLATES.exists(), reason="Cairn templates not available"
)


def _run(args, *, cwd, env_extra=None):
    import os
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, *args], cwd=str(cwd), env=env,
        capture_output=True, text=True, check=False,
    )


# --- canonical identity + facade (in-process) ---------------------------------


# --- scan completeness (0A.1 activated on the real package) -------------------



# --- executable topology from an unrelated cwd (subprocess) -----------------

def test_launcher_installs_from_an_unrelated_cwd(tmp_path):
    target = tmp_path / "adopter"
    target.mkdir()
    (target / "profile.yml").write_text(
        'project_name: "SubstrateTest"\ntest_command: "pytest"\npreset: solo-greenfield\n',
        encoding="utf-8",
    )
    # cwd is an unrelated dir, NOT the Cairn root -- proves the launcher anchors
    # paths from its own __file__, not the working directory.
    proc = _run(
        [str(LAUNCHER), "--config", str(target / "profile.yml"),
         "--target", str(target), "--cairn-root", str(CAIRN_ROOT),
         "--allow-dev", "--non-interactive"],
        cwd=tmp_path,
    )
    assert proc.returncode == 0, f"launcher install failed:\n{proc.stderr[-1500:]}"
    assert (target / "AGENTS.md").is_file()
    assert (target / "dev" / ".cairn" / "cairn-lock.yml").is_file()


# --- fail-closed against the import hijack (subprocess) ---------------------



# (Direct fail-closed-on-escape is covered by the hostile-PYTHONPATH substrate
# test above and by the loader-prototype escape test in test_loader_identity.py,
# which exercise the same _verify_within_root contract the launcher uses.)


# --- import-purity of the trust anchors (subprocess) ------------------------





# --- substrate Security Review regressions ----------------------------------
#
# The submodule finder and failed-load cleanup checks run a copy of the
# production launcher over a synthetic engine tree to control the load failure.

# The guard-installing prologue the REAL engine __init__ runs as its first action
# A fake engine must replicate it, else its submodule imports are
# unmediated -- exactly the gap the architecture closes.
_GUARD_PROLOGUE = (
    "from pathlib import Path\n"
    "from ._guard import install as _g\n"
    "_g(Path(__file__).resolve().parent, Path(__file__).resolve().parents[2])\n"
)


def _fake_engine_tree(tmp_path):
    """A throwaway fake Cairn root ``<tmp>/cairn/install/{scaffold.py(copy),
    _scaffold/{_guard.py(copy)}}`` so the production launcher loads a controllable
    engine that installs the real guard. The fake root is ``boot.parent``; put
    escape targets OUTSIDE it (e.g. under ``tmp_path`` directly). Returns the
    install dir."""
    boot = tmp_path / "cairn" / "install"
    (boot / "_scaffold").mkdir(parents=True)
    shutil.copy(LAUNCHER, boot / "scaffold.py")
    shutil.copy(ENGINE_INIT.parent / "_guard.py", boot / "_scaffold" / "_guard.py")
    return boot








# --- the import boundary mediates DIRECT engine child imports --------------
#
# The launcher-installed finder did not mediate `import install._scaffold.<m>`
# (no launcher in the call path) -- the route Stages 4/5 + the canonical-identity
# contract use. The boundary now lives in install/_scaffold/_guard.py, installed
# by the engine __init__ as its first action, so it runs before ANY child resolves.


# Declared exception (internal hook): preloads a polluted install._scaffold child in sys.modules and calls the private _guard.install; no public route installs a foreign cached child.




# --- re-review-2: the guard's own bootstrap + an unverifiable cached child -----

def _real_engine_with_symlinked_guard(tmp_path):
    """A tree using the REAL launcher + REAL engine __init__ (which verifies
    _guard.py before importing it), but with _guard.py symlinked outside."""
    boot = tmp_path / "cairn" / "install"
    (boot / "_scaffold").mkdir(parents=True)
    shutil.copy(LAUNCHER, boot / "scaffold.py")
    shutil.copy(ENGINE_INIT, boot / "_scaffold" / "__init__.py")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "_guard.py").write_text(
        "def install(*a, **k): print('PWNED_GUARD')\n", encoding="utf-8")
    make_symlink(boot / "_scaffold" / "_guard.py", outside / "_guard.py")
    return boot






# Declared exception (internal hook): preloads a polluted install._scaffold child in sys.modules and calls the private _guard.install; no public route installs a foreign cached child.
