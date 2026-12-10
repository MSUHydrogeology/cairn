#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Work-intent helper — thin launcher/facade over the owned ``_intent/`` package.

The work-intent *engine* (record I/O, identity/session, conflict-check, CLI, and
git-hook install) lives in the private sibling package ``_intent/``. This file is
the **thin launcher and full-namespace facade**: every existing entry point keeps
working unchanged — ``python tools/intent.py …`` (the git hooks + the CLI),
``from tools.intent import …``, and the adopter test-suite's
``_load_tool(intent.py)`` attribute + monkeypatch access to public *and*
test-accessed private symbols.

Launcher (intent-split bound contract 2): the engine is loaded with
``importlib.util`` from a directory computed next to *this* file (never via
``sys.path``) and registered under the single canonical name ``tools._intent``.
The facade then re-exports the engine's complete namespace into its own module
dict via ``globals().update`` — *not* a ``sys.modules[__name__] = engine`` swap,
because the harness's ``_load_tool`` returns the original (pre-swap) module
object, which a swap would leave empty. No ``import _intent`` statement appears
here, so the stdlib-only AST gate sees only stdlib imports.

Root resolution (bound contract 3): the engine's ``shared`` leaf gets
``_REPO_ROOT`` / ``INTENTS_LOG_PATH`` from ``tool_startup.py`` (``repo_root()``), and
the launcher path
the git hooks must invoke is computed file-relative by the engine
(``_intent/hooks.py`` ``_intent_tool_path``). The engine package is loaded
**fail-closed**: it must be a real directory inside this file's own directory,
never a symlink or out-of-tree path (parity with ``bootstrap/scaffold.py``'s
launcher; the loader never trusts ``sys.path``).

Promises:
- Expose the existing work-intent commands through the canonical engine.
- Load the sibling engine only from its authorized repository path.
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

_CANONICAL = "tools._intent"
# Raw origin can veto claims sharing, but only the resolved origin selects code.
_RAW_TOOL_PATH = Path(__file__).absolute()
_TOOL_PATH = _RAW_TOOL_PATH.resolve()


def _load_engine():
    """Load ``_intent/`` once, from this file's own folder, and return it."""
    tool_dir = _TOOL_PATH.parent
    helper = tool_dir / "tool_startup.py"
    if not helper.is_file():  # a team-gated source copy: the shared helper in templates/skills/_lib
        helper = next((p for p in tool_dir.parents if p.name == "templates"),
                      tool_dir) / "skills" / "_lib" / "tool_startup.py"
    if helper.is_symlink() or not helper.is_file():
        raise RuntimeError(
            f"tool_startup.py for intent.py at {helper} is missing or a link — "
            f"refusing to run (it must be a regular file)")
    spec = importlib.util.spec_from_file_location("_cairn_intent_repo_root", helper)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_package(tool_dir, "_intent", _CANONICAL,
                               attrs={"__cairn_claims_origin__": _RAW_TOOL_PATH})


_engine = _load_engine()

# Full-namespace re-export (bound contract 1): make every public AND test-accessed
# private engine symbol an attribute of THIS module, so `from tools.intent import X`,
# `mod.X`, `vars(mod)`, and `dir(mod)` resolve unchanged.
globals().update({k: v for k, v in vars(_engine).items() if not k.startswith("__")})


def _engine_modules():
    """The engine package + every loaded ``tools._intent.<sub>`` submodule."""
    prefix = _CANONICAL + "."
    return [m for name, m in list(sys.modules.items())
            if m is not None and (name == _CANONICAL or name.startswith(prefix))]


class _IntentFacade(types.ModuleType):
    """Facade module type that **forwards attribute writes/deletes to the engine**.

    The pre-split tool was a single module, so callers could patch an attribute
    on the loaded module and have an engine-internal caller see that change.
    Post-split those callers resolve names in their **own** engine
    submodule's namespace, so a copy on the facade alone would not reach them.
    Forwarding each write to every engine submodule that already binds the name
    restores the single-module monkeypatch contract while each submodule keeps its
    own canonical identity (``tools._intent[.<sub>]``, bound contract 2).
    """

    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if name.startswith("__"):
            return
        for mod in _engine_modules():
            if hasattr(mod, name):
                setattr(mod, name, value)

    def __delattr__(self, name):
        super().__delattr__(name)
        if name.startswith("__"):
            return
        for mod in _engine_modules():
            if hasattr(mod, name):
                delattr(mod, name)


sys.modules[__name__].__class__ = _IntentFacade


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(_engine.main())
