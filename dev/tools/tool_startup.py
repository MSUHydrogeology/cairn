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
- Build a package only from caller-checked bytes (``load_source_package``); see
  its promises.
- Use only the standard library and needs no Python newer than 3.11.
"""

import ast
import builtins
import hashlib
import importlib.machinery
import importlib.util
import os
import re
import sys
import types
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


_PACKAGE_FILE = re.compile(r"[a-z_][a-z0-9_]*[.]py")
_STARTUP_MAX_BYTES = 1024 * 1024


def _package_files(init_source):
    """Return the ``PACKAGE_FILES`` tuple of *init_source* without running it."""
    try:
        tree = ast.parse(init_source)
    except (SyntaxError, ValueError):
        raise RuntimeError("package __init__.py does not parse") from None
    found = [node.value for node in tree.body
             if isinstance(node, ast.Assign) and len(node.targets) == 1
             and isinstance(node.targets[0], ast.Name)
             and node.targets[0].id == "PACKAGE_FILES"]
    if len(found) != 1:
        raise RuntimeError("package __init__.py names no single PACKAGE_FILES")
    try:
        files = ast.literal_eval(found[0])
    except ValueError:
        raise RuntimeError("package PACKAGE_FILES is not a literal") from None
    if (not isinstance(files, tuple) or not files or files[0] != "__init__.py"
            or len(set(files)) != len(files)
            or any(not isinstance(item, str) or not _PACKAGE_FILE.fullmatch(item)
                   for item in files)):
        raise RuntimeError("package PACKAGE_FILES is malformed")
    return files


def load_source_package(name, folder, sources, *, pins=None, startup_source=None):
    """Build a package from caller-checked source bytes and return it.

    Promises:
    - Take the package's file names from the ``PACKAGE_FILES`` tuple of the
      supplied ``__init__.py`` without running it, and raise ``RuntimeError``
      before any file runs for a mapping whose names are not exactly those
      files, a value that is not bytes, or, when *pins* (file name to SHA-256
      hex) is given, a pin set that is not those files or a file whose digest
      differs from its pin.
    - *sources* maps each file name to its checked bytes, or is a function that
      returns the checked bytes of one named file; each file is then read once,
      ``__init__.py`` first.
    - Give the package a name unique to this load, built from *name*, and never
      read or fill ``sys.modules`` under *name* itself.
    - Set the package's ``__path__`` to ``[]`` and register each file under the
      unique name before it runs. A relative import in the package reaches only
      the supplied files, run from their bytes with no bytecode cache, and never
      the disk.
    - Run ``__init__.py`` first and every other file once. If any file fails,
      remove every file registered by this load and re-raise.
    - Record the supplied bytes on the package as ``__cairn_sources__`` and the
      startup helper's bytes as ``__cairn_startup_source__``: *startup_source*,
      or else this file's bytes, read once here.
    """
    folder = os.fspath(folder)
    if callable(sources):
        read = sources
        init_source = read("__init__.py")
        if not isinstance(init_source, bytes):
            raise RuntimeError("package source is not bytes")
        files = _package_files(init_source)
        supplied = {"__init__.py": init_source}
        for file_name in files[1:]:
            supplied[file_name] = read(file_name)
    else:
        supplied = dict(sources)
        init_source = supplied.get("__init__.py")
        if not isinstance(init_source, bytes):
            raise RuntimeError("package sources have no __init__.py bytes")
        files = _package_files(init_source)
    if set(supplied) != set(files):
        raise RuntimeError("package sources are not exactly the package's files")
    if any(not isinstance(data, bytes) for data in supplied.values()):
        raise RuntimeError("package source is not bytes")
    if pins is not None:
        if set(pins) != set(files):
            raise RuntimeError("package pins are not exactly the package's files")
        for file_name in files:
            if hashlib.sha256(supplied[file_name]).hexdigest() != pins[file_name]:
                raise RuntimeError("package source does not match its pin")
    if startup_source is None:
        with open(_THIS_FILE, "rb") as handle:
            startup_source = handle.read(_STARTUP_MAX_BYTES + 1)
        if len(startup_source) > _STARTUP_MAX_BYTES:
            raise RuntimeError("startup helper is too large")
    elif not isinstance(startup_source, bytes):
        raise RuntimeError("startup source is not bytes")

    unique = f"{name}_{os.urandom(8).hex()}"
    if unique in sys.modules:
        raise RuntimeError("package load name is already taken")
    stems = {file_name[:-3]: file_name for file_name in files[1:]}
    started = {}

    def member_import(target, globals=None, locals=None, fromlist=(), level=0):
        if level == 0:
            return builtins.__import__(target, globals, locals, fromlist, 0)
        if level != 1 or not globals or globals.get("__package__") != unique:
            raise ImportError("relative import outside its package")
        if target:
            return run(target)
        for item in fromlist or ():
            if item in stems:
                run(item)
        return package

    member_builtins = dict(builtins.__dict__, __import__=member_import)

    def build(fullname, file_name, *, is_package):
        path = os.path.join(folder, file_name)
        loader = _SourceBytesLoader(fullname, path, supplied[file_name])
        spec = importlib.util.spec_from_file_location(
            fullname, path, loader=loader,
            submodule_search_locations=[] if is_package else None)
        module = importlib.util.module_from_spec(spec)
        module.__builtins__ = member_builtins
        sys.modules[fullname] = module
        return module, loader

    def run(stem):
        if stem not in stems:
            raise ModuleNotFoundError(f"no package file {stem}.py")
        if stem in started:
            return started[stem]
        module, loader = build(f"{unique}.{stem}", stems[stem], is_package=False)
        started[stem] = module
        setattr(package, stem, module)
        loader.exec_module(module)
        return module

    try:
        package, loader = build(unique, "__init__.py", is_package=True)
        package.__path__ = []
        package.__cairn_sources__ = types.MappingProxyType(dict(supplied))
        package.__cairn_startup_source__ = startup_source
        loader.exec_module(package)
        for stem in stems:
            run(stem)
    except BaseException:
        for key in [key for key in sys.modules
                    if key == unique or key.startswith(unique + ".")]:
            del sys.modules[key]
        raise
    return package
