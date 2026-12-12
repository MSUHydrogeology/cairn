"""Cross-facade loader poison-cleanup regressions (Codex cross-phase finding #4).

Each thin launcher facade (`intent.py`, `lifecycle_metrics.py`) registers its
canonical package in `sys.modules` *before* `exec_module()` (a package `__init__` may import its own submodules by
canonical name). A mid-exec failure must therefore remove the parent **and**
every canonical child it registered, so a later retry rebuilds a clean module
graph instead of reusing a stale submodule. And a fully-loaded canonical package
must be reused idempotently (one object), not re-executed.

These exercise the real facade (loaded from its template location); it loads
unconditionally (the facade is an always-present source artifact).

Guards:
- templates/skills/_lib/tool_startup.py
- templates/modules/team-gated/_intent/shared.py
- templates/modules/team-gated/_intent/record_io.py
- templates/modules/team-gated/_intent/identity.py
- templates/modules/team-gated/_intent/conflict.py
- templates/modules/team-gated/_intent/hooks.py
- templates/modules/team-gated/intent.py
- templates/modules/team-gated/_intent/__init__.py
- templates/modules/team-gated/_intent/cli.py

Whole-file guard reasons:
templates/skills/_lib/tool_startup.py — the facade and its shared engine load this helper to resolve and import the canonical package.
templates/modules/team-gated/intent.py — the facade's `_load_engine` is the loader the test breaks and restores.
templates/modules/team-gated/_intent/__init__.py — the package whose load the test cleans up and whose `__cairn_loaded__` flag it asserts.
templates/modules/team-gated/_intent/cli.py — the final successful package load imports this module before setting its loaded flag.
templates/modules/team-gated/_intent/shared.py — the successful retry imports this engine module before the package sets its loaded flag.
templates/modules/team-gated/_intent/record_io.py — the successful retry imports this engine module before the package sets its loaded flag.
templates/modules/team-gated/_intent/identity.py — the successful retry imports this engine module before the package sets its loaded flag.
templates/modules/team-gated/_intent/conflict.py — the successful retry imports this engine module before the package sets its loaded flag.
templates/modules/team-gated/_intent/hooks.py — the successful retry imports this engine module before the package sets its loaded flag.
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))

FACADES = [
    ("templates/modules/team-gated/intent.py", "tools._intent"),
]


def _load_facade(rel: str):
    path = CAIRN_ROOT / rel
    spec = importlib.util.spec_from_file_location(
        "cairn_facadeprobe_" + Path(rel).stem, path
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)  # runs `_engine = _load_engine()` at module top
    return mod


def _drop_canonical(canonical: str) -> None:
    for n in [n for n in sys.modules
              if n == canonical or n.startswith(canonical + ".")]:
        sys.modules.pop(n, None)


# Declared exception (internal hook): Hook: importlib.util.spec_from_file_location patched to fail mid-exec, and private _load_engine called; no public route to a mid-load failure.
@pytest.mark.parametrize("rel,canonical", FACADES)
def test_facade_cleans_poison_on_failed_exec_then_retries_clean(rel, canonical):
    """A mid-exec failure leaves NO canonical parent or child in sys.modules, so a
    retry cannot construct a mixed module graph from a stale submodule."""
    f = _load_facade(rel)
    _drop_canonical(canonical)  # force a real re-exec (not the cached short-circuit)

    real_spec_from = importlib.util.spec_from_file_location

    def boom_spec(name, location, **kw):
        spec = real_spec_from(name, location, **kw)
        if Path(location).name != "__init__.py":  # the helper file the loader reads first
            return spec

        def boom(module):
            # Simulate a child registered mid-__init__, then a failure.
            child = canonical + ".shared"
            sys.modules[child] = types.ModuleType(child)
            raise RuntimeError("boom-mid-exec")

        spec.loader.exec_module = boom  # type: ignore[method-assign]
        return spec

    # Patch only for the single _load_engine() call, then restore immediately.
    f.importlib.util.spec_from_file_location = boom_spec
    try:
        with pytest.raises(RuntimeError):
            f._load_engine()
        assert canonical not in sys.modules, "failed load left the parent poisoned"
        assert not any(n.startswith(canonical + ".") for n in sys.modules), \
            "failed load left a canonical child poisoned (mixed-graph risk)"
    finally:
        f.importlib.util.spec_from_file_location = real_spec_from
        # Restore the real, fully-loaded engine for any downstream consumer.
        f._load_engine()
    # Retry from clean: a fresh full load, the real engine, no stale child.
    assert canonical in sys.modules
    assert getattr(sys.modules[canonical], "__cairn_loaded__", False) is True
