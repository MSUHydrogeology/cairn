# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Return the Cairn project root for an installed Cairn tool.

A Cairn tool lives in one of three known places: ``dev/tools/`` in an adopter,
``templates/skills/_lib/`` in the Cairn source, or
``templates/modules/team-gated/`` for a module copy run from the source. Each place has one fixed
number of steps up to the root. Nothing is searched. The computed root must
hold ``AGENTS.md``; otherwise ``repo_root`` raises ``FileNotFoundError``
naming the computed root and this file's own path.

Promises:
- Resolve this file's real path first, so a symlinked tool folder finds the
  real place.
- Return the root for a known place whose root holds ``AGENTS.md``.
- Return the folder that holds the tools (``tool_dir``) from the same place
  and with the same checks, however deep the caller sits.
- Return the folder that holds the project's settings files (``settings_dir``,
  ``dev/.cairn/`` under the root) from the same place and with the same checks.
- Raise ``FileNotFoundError`` for an unknown place or a root without
  ``AGENTS.md``.
- Load a private package folder of a tool folder (``load_package``) once, only
  from a real folder inside that tool folder, in a known place, and refuse a
  missing or linked one with ``RuntimeError`` before any of its code runs.
- Use only the standard library and needs no Python newer than 3.11.
"""

import importlib.machinery
import importlib.util
import sys
from pathlib import Path

_THIS_FILE = Path(globals().get("__cairn_startup_file__", __file__)).resolve()

# (folder parts that name the place, steps up from that folder to the root)
_PLACES = (
    (("dev", "tools"), 2),
    (("templates", "skills", "_lib"), 3),
    (("templates", "modules", "team-gated"), 3),
)


def _place_of(here: Path) -> tuple[Path, Path]:
    """Return (tool folder, root) for the known place *here*, after checks."""
    for place, steps_up in _PLACES:
        if here.parts[-len(place):] != place:
            continue
        root = here
        for _ in range(steps_up):
            root = root.parent
        if (root / "AGENTS.md").is_file():
            return here, root
        raise FileNotFoundError(
            f"computed Cairn root {root} has no AGENTS.md "
            f"(tool file: {_THIS_FILE})"
        )
    known = ", ".join("/".join(place) for place, _ in _PLACES)
    raise FileNotFoundError(
        f"tool folder {here} is not a known Cairn place ({known}); "
        f"tool file: {_THIS_FILE}"
    )


def _place() -> tuple[Path, Path]:
    """Return (tool folder, root) for this file's known place, after checks."""
    return _place_of(_THIS_FILE.parent)


def repo_root() -> Path:
    """Return the Cairn project root this tool is installed in."""
    return _place()[1]


def tool_dir() -> Path:
    """Return the folder that holds the installed Cairn tools."""
    return _place()[0]


def settings_dir() -> Path:
    """Return the ``dev/.cairn/`` folder that holds the project's settings files."""
    return _place()[1] / "dev" / ".cairn"


def load_package(tool_dir, package: str, module_name: str, *, attrs=None):
    """Load the private package folder *package* of *tool_dir* once and return it.

    The folder must be a real folder with a real ``__init__.py``, directly inside
    *tool_dir*, which must be a known Cairn place. It is loaded by path under
    *module_name* (never through ``sys.path``); a fully loaded earlier load is
    reused, and a failed load leaves no module behind. The package gets
    ``__cairn_tool_dir__`` and ``__cairn_tool_rel__`` (the place under the root)
    and each name in *attrs*. A refusal raises ``RuntimeError`` and runs no
    code from the folder.
    """
    tool_dir = Path(tool_dir).resolve()
    package_dir = tool_dir / package
    package_init = package_dir / "__init__.py"
    if not package_init.is_file():
        raise RuntimeError(
            f"package {package} not found at {package_dir} -- refusing to run "
            f"(the {package}/ folder must be installed in the tool folder)")
    if (package_dir.is_symlink() or package_init.is_symlink()
            or package_dir.resolve().parent != tool_dir):
        raise RuntimeError(
            f"package {package} at {package_dir} is a link or resolves outside "
            f"{tool_dir} -- refusing to load")
    cached = sys.modules.get(module_name)
    if cached is not None and getattr(cached, "__cairn_loaded__", False):
        return cached
    try:
        folder, root = _place_of(tool_dir)
    except FileNotFoundError as exc:
        raise RuntimeError(f"the tools are not in a known Cairn place: {exc}") from None
    spec = importlib.util.spec_from_file_location(
        module_name, package_init, submodule_search_locations=[str(package_dir)])
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not build an import spec for {package_init}")
    loaded = importlib.util.module_from_spec(spec)
    loaded.__cairn_tool_dir__ = folder
    loaded.__cairn_tool_rel__ = folder.relative_to(root).as_posix()
    for name, value in (attrs or {}).items():
        setattr(loaded, name, value)
    sys.modules[module_name] = loaded
    try:
        spec.loader.exec_module(loaded)
    except BaseException:
        for name in [n for n in sys.modules
                     if n == module_name or n.startswith(module_name + ".")]:
            sys.modules.pop(name, None)
        raise
    loaded.__cairn_loaded__ = True
    return loaded


class _SourceBytesLoader(importlib.machinery.SourceFileLoader):
    """Compile supplied bytes without consulting a bytecode cache."""

    def __init__(self, name, path, source):
        super().__init__(name, str(path))
        self.source = source

    def get_code(self, fullname):
        return self.source_to_code(self.source, self.path)


def load_source(name, path, source, *, register=False, attrs=None):
    """Load a module from supplied source bytes at its caller-provided origin.

    Promises:
    - Execute the supplied source bytes without consulting a bytecode cache.
    - Return the module, registering it before execution only when requested;
      remove a failed registration.
    """
    loader = _SourceBytesLoader(name, path, source)
    spec = importlib.util.spec_from_file_location(name, str(path), loader=loader)
    module = importlib.util.module_from_spec(spec)
    for key, value in (attrs or {}).items():
        setattr(module, key, value)
    if register:
        sys.modules[name] = module
    try:
        loader.exec_module(module)
    except BaseException:
        if register and sys.modules.get(name) is module:
            del sys.modules[name]
        raise
    return module
