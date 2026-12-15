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
import stat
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

    Promises:
    - Load a direct child of a known tool directory, reusing a completed load.
      Reject a redirected package and remove a failed load.
    - Supply the service loader and source reader before running the initializer.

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
    loaded.__cairn_load_service__ = load_service
    loaded.__cairn_read_source__ = read_source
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


def _package_files(init_source, child_package):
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
            or any(not isinstance(item, str) for item in files)
            or len(set(files)) != len(files)):
        raise RuntimeError("package PACKAGE_FILES is malformed")
    prefix = ""
    if child_package is not None:
        if (not isinstance(child_package, str) or child_package == "__init__"
                or not _PACKAGE_FILE.fullmatch(child_package + ".py")):
            raise RuntimeError("package child name is malformed")
        prefix = child_package + "/"
        initializer = prefix + "__init__.py"
        if initializer not in files:
            raise RuntimeError("package PACKAGE_FILES must name the child initializer")
        package_file = child_package + ".py"
        root_names = {item for item in files if not item.startswith(prefix)}
        aliases = {item.removeprefix(prefix) for item in files
                   if item.startswith(prefix) and item != initializer}
        if package_file in root_names or not aliases.isdisjoint(root_names | {package_file}):
            raise RuntimeError("package PACKAGE_FILES has competing module names")
    if any(not _PACKAGE_FILE.fullmatch(item.removeprefix(prefix)) for item in files):
        raise RuntimeError("package PACKAGE_FILES is malformed")
    return files


def load_source_package(name, folder, sources, *, pins=None, startup_source=None,
                        child_package=None, attrs=None):
    """Build a package from caller-checked source bytes and return it.

    Promises:
    - Supply caller-provided dependencies from *attrs* to the initializer
      before it runs. They do not replace the package's source records.
    - Take the package's file names from the ``PACKAGE_FILES`` tuple of the
      supplied ``__init__.py`` without running it, and raise ``RuntimeError``
      before any file runs for a mapping whose names are not exactly those
      files, a value that is not bytes, or, when *pins* (file name to SHA-256
      hex) is given, a pin set that is not those files or a file whose digest
      differs from its pin.
    - *sources* maps each file name to its checked bytes, or is a function that
      returns the checked bytes of one named file; each file is then read once,
      ``__init__.py`` first.
    - Allow only direct Python files at the root and, if *child_package* is
      given, directly under that name. Require its initializer and refuse
      malformed paths or competing root names, including child module aliases,
      before reading members.
    - Give the package a name unique to this load, built from *name*, and never
      read or fill ``sys.modules`` under *name* itself.
    - Set each package's ``__path__`` to ``[]`` and register each file under the
      unique name before it runs. A relative import in the package reaches only
      the supplied files, run from their bytes with no bytecode cache, and never
      the disk.
    - Run ``__init__.py`` first and every other file once. If any file fails,
      remove every file registered by this load and re-raise.
    - Record the supplied bytes and loaded modules by relative filename as
      ``__cairn_sources__`` and ``__cairn_modules__``. Record *startup_source*
      (the caller's checked bytes of this startup helper, or None) as
      ``__cairn_startup_source__``; it reads no file of its own.
    """
    folder = os.fspath(folder)
    if callable(sources):
        read = sources
        init_source = read("__init__.py")
        if not isinstance(init_source, bytes):
            raise RuntimeError("package source is not bytes")
        files = _package_files(init_source, child_package)
        supplied = {"__init__.py": init_source}
        for file_name in files[1:]:
            supplied[file_name] = read(file_name)
    else:
        supplied = dict(sources)
        init_source = supplied.get("__init__.py")
        if not isinstance(init_source, bytes):
            raise RuntimeError("package sources have no __init__.py bytes")
        files = _package_files(init_source, child_package)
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
    if startup_source is not None and not isinstance(startup_source, bytes):
        raise RuntimeError("startup source is not bytes")

    unique = f"{name}_{os.urandom(8).hex()}"
    if unique in sys.modules:
        raise RuntimeError("package load name is already taken")
    members = {"": "__init__.py"}
    for file_name in files[1:]:
        stem = file_name.removesuffix(".py").replace("/", ".")
        members[stem.removesuffix(".__init__")] = file_name
    started = {}

    def member_import(target, globals=None, locals=None, fromlist=(), level=0):
        if level == 0:
            return builtins.__import__(target, globals, locals, fromlist, 0)
        caller = globals.get("__package__") if globals else None
        if caller == unique and level == 1:
            scope = ""
        elif (child_package is not None and caller == f"{unique}.{child_package}"
              and level in (1, 2)):
            scope = child_package if level == 1 else ""
        else:
            raise ImportError("relative import outside its package")
        stem = ".".join(part for part in (scope, target) if part)
        module = run(stem)
        prefix = stem + "." if stem else ""
        for item in fromlist or ():
            if prefix + item in members:
                run(prefix + item)
        return module

    member_builtins = dict(builtins.__dict__, __import__=member_import)

    def build(fullname, file_name, *, is_package):
        path = os.path.join(folder, *file_name.split("/"))
        loader = _SourceBytesLoader(fullname, path, supplied[file_name])
        spec = importlib.util.spec_from_file_location(
            fullname, path, loader=loader,
            submodule_search_locations=[] if is_package else None)
        if is_package:
            # spec_from_file_location adds the source directory to an empty list.
            spec.submodule_search_locations.clear()
        module = importlib.util.module_from_spec(spec)
        module.__builtins__ = member_builtins
        sys.modules[fullname] = module
        return module, loader

    def run(stem):
        if stem not in members:
            raise ModuleNotFoundError(f"no package file {stem}.py")
        parent_name, _, attr = stem.rpartition(".")
        parent = run(parent_name) if stem else None
        # The parent initializer may already have imported this member.
        if stem in started:
            return started[stem]
        fullname = f"{unique}.{stem}" if stem else unique
        module, loader = build(fullname, members[stem], is_package=stem in ("", child_package))
        started[stem] = module
        if parent is None:
            for key, value in (attrs or {}).items():
                setattr(module, key, value)
            module.__cairn_sources__ = types.MappingProxyType(dict(supplied))
            module.__cairn_startup_source__ = startup_source
        else:
            setattr(parent, attr, module)
        loader.exec_module(module)
        return module

    try:
        package = run("")
        for stem in members:
            run(stem)
        package.__cairn_modules__ = types.MappingProxyType(
            {file_name: started[stem] for stem, file_name in members.items()})
    except BaseException:
        for key in [key for key in sys.modules
                    if key == unique or key.startswith(unique + ".")]:
            del sys.modules[key]
        raise
    return package


def _source_identity(path, root):
    """Identify each real directory and the regular leaf below a trusted root."""
    try:
        parts = path.relative_to(root).parts
    except ValueError as exc:
        raise OSError("source outside its root") from exc
    if not parts or ".." in parts:
        raise OSError("invalid source location")
    chain = []
    here = root
    for index, part in enumerate(parts):
        here /= part
        info = here.lstat()
        expected = stat.S_ISREG if index == len(parts) - 1 else stat.S_ISDIR
        if (not expected(info.st_mode) or not info.st_ino
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise OSError("missing or redirected source")
        chain.append((info.st_dev, info.st_ino))
    return chain, info


def read_source(path, limit, *, root=None):
    """Read a small file before the full filesystem service is available.

    Promises:
    - Return bytes of a regular file at or below the byte limit. Check
      components below the trusted root or from the drive when omitted.
    - Raise OSError on a redirect, escape, changed identity or contents
      detected during the read, or excess bytes.
    """
    path = Path(path).absolute()
    base = Path(root).absolute() if root is not None else Path(path.anchor)
    chain, before = _source_identity(path, base)
    if before.st_size > limit:
        raise OSError("source over size limit")
    flags = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
             | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(os.open(path, flags), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(before, opened):
            raise OSError("source changed before open")
        data = stream.read(limit + 1)
        final = os.fstat(stream.fileno())
    current, after = _source_identity(path, base)
    # Windows path and handle reports can use different clocks for ctime.
    if (chain != current or before.st_size != len(data)
            or before.st_ctime_ns != after.st_ctime_ns
            or opened.st_ctime_ns != final.st_ctime_ns
            or any(not os.path.samestat(before, item) or before.st_size != item.st_size
                   or before.st_mtime_ns != item.st_mtime_ns
                   or (os.name != "nt" and before.st_ctime_ns != item.st_ctime_ns)
                   or (os.name == "nt" and getattr(before, "st_birthtime_ns", None)
                       != getattr(item, "st_birthtime_ns", None))
                   for item in (opened, final, after))):
        raise OSError("source changed during read")
    return data


def load_service(name, *, folder=None, sources=None, pins=None, inspection=None):
    """Start one installed service or an exact, self-contained source capture.

    Promises:
    - Load only files, inspection or process. Give process the supplied
      inspection service or load it beside process for a disk load.
    - With supplied bytes, require all dependencies in memory. Reject bad
      member sets, missing dependencies and mismatched pins before use.
    - On disk load only regular bounded sources at a known tool location.
    """
    if name not in ("files", "process", "inspection"):
        raise RuntimeError("unknown tool service")
    base = Path(folder) if folder is not None else tool_dir()
    directory = base / "_bounded"
    if sources is None:
        _place_of(base)
        if base.resolve(strict=True) != base:
            raise OSError("redirected tool location")
    elif not isinstance(sources, (dict, types.MappingProxyType)):
        raise RuntimeError("expected captured service sources")
    module_name = "_cairn_bounded_" + name
    if name == "inspection":
        path = directory / "inspection.py"
        if sources is None:
            sources = {path.name: read_source(path, 256 << 10, root=base)}
        if set(sources) != {path.name} or not isinstance(sources[path.name], bytes):
            raise RuntimeError("invalid inspection source")
        data = sources[path.name]
        if pins is not None and dict(pins) != {path.name: hashlib.sha256(data).hexdigest()}:
            raise RuntimeError("inspection source does not match its pin")
        return load_source(module_name, path, data,
                           attrs={"__cairn_sources__": types.MappingProxyType(dict(sources))})
    attrs = {}
    if name == "process":
        if inspection is None:
            if sources is not None:
                raise RuntimeError("captured process needs inspection")
            inspection = load_service("inspection", folder=base)
        attrs["__cairn_inspection__"] = inspection
    package = directory / name
    if sources is None:
        sources = lambda member: read_source(package / member, 256 << 10, root=base)
    return load_source_package(module_name, package, sources, pins=pins, attrs=attrs)


def load_git_reader(folder, *, startup_source, sources=None, pins=None, services=None):
    """Bind the Git reader to this installation or the caller's exact capture.

    Promises:
    - Retain the startup bytes for the worker. Inject files and process
      before running the Git package.
    - Never complete a captured package or its dependencies from disk.
      Refuse a missing service, malformed source set or mismatched pin.
    """
    base = Path(folder)
    package = base / "_git_read"
    if sources is None:
        _place_of(base)
        if base.resolve(strict=True) != base:
            raise OSError("redirected tool location")
        sources = lambda member: read_source(package / member, 256 << 10, root=base)
        if services is None:
            services = {key: load_service(key, folder=base) for key in ("files", "process")}
    elif not isinstance(sources, (dict, types.MappingProxyType)):
        raise RuntimeError("expected captured Git sources")
    if services is None or set(services) != {"files", "process"} or not startup_source:
        raise RuntimeError("incomplete Git dependencies")
    return load_source_package("_cairn_git_read", package, sources, pins=pins,
                               startup_source=startup_source,
                               attrs={"__cairn_files__": services["files"],
                                      "__cairn_process__": services["process"]})


def captured_services(folder, sources, *, files=True):
    """Bind the requested services to a launcher's prior source capture.

    Promises:
    - Return process with its inspection dependency and, when requested,
      files. Require exact member sets for each requested service. Ignore
      unrelated launcher sources and never consult the installation on disk.
    """
    inspection = load_service("inspection", folder=folder, sources={
        "inspection.py": sources["_bounded/inspection.py"]})
    result = {}
    for name in ("process", "files") if files else ("process",):
        prefix = "_bounded/" + name + "/"
        members = {key[len(prefix):]: data for key, data in sources.items()
                   if key.startswith(prefix)}
        result[name] = load_service(name, folder=folder, sources=members,
                                    inspection=inspection)
    return result
