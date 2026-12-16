# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bind the fixed executable source set for one security command."""

from __future__ import annotations

import hashlib
import itertools
import sys
import types
from pathlib import Path

_PREFIX = "dev/tools/"
_BOOTSTRAP = ("security.py", "_security/core/__init__.py", "tool_startup.py")
_SOURCE_LIMIT = 1024 * 1024
_CONTENT = "_security/content/__init__.py"
_SWEEP = "_security/sweep/__init__.py"
_PROCESS = ("_bounded/inspection.py", *("_bounded/process/" + name for name in (
    "__init__.py", "supervision.py", "jobs.py", "posix.py", "windows.py")))
_FILES = tuple("_bounded/files/" + name for name in (
    "__init__.py", "windows.py", "checked.py", "regular.py"))
_NETWORK = (
    "_security/network/__init__.py",
    "_security/network/report.py",
    "_security/network/net.py",
    "_security/network/policy.py",
)
# The Git reader's package files, as its PACKAGE_FILES names them; the loader
# refuses a set that differs.
_GIT_READ = tuple("_git_read/" + name for name in (
    "__init__.py", "state.py", "paths.py", "worker.py", "reads.py", "hook_index.py"))
_KERNEL = (*_PROCESS, *_FILES, *_GIT_READ)
_COMMAND_FILES = {
    "content": (*_KERNEL, _CONTENT),
    "sweep": (*_KERNEL, _SWEEP),
    "audit": (
        *_KERNEL, _CONTENT, "_security/languages/__init__.py",
        "_security/languages/python/__init__.py", "_security/audit/__init__.py",
    ),
    "verify": (*_PROCESS, "_security/verify/__init__.py"),
    "api": (*_NETWORK, "_security/network/api.py"),
    "web": (*_NETWORK, "_security/network/web.py"),
}
_LOADS = itertools.count()


def command_source_paths(command):
    """Promises:
    - Return the fixed installed executable paths for the named command,
      including the launcher, core and startup helper.
    - Raise KeyError for an unknown command.
    """
    return tuple(_PREFIX + name for name in (*_BOOTSTRAP, *_COMMAND_FILES[command]))


def _load_command_sources(names, tool_dir, startup, verified, audit_records):
    """Capture every source before executing a command or its dependencies."""
    kernel = Path(startup["tool_dir"]())
    root = Path(startup["repo_root"]())
    paths = {name: (kernel if name in _KERNEL else tool_dir) / name for name in names}
    if verified is not None:
        return {name: (path, verified[path.relative_to(root).as_posix()])
                for name, path in paths.items()}
    sources = {}
    for name, path in paths.items():
        data = startup["read_source"](path, _SOURCE_LIMIT, root=root)
        if audit_records is not None:
            digest = "sha256:" + hashlib.sha256(data).hexdigest()
            if audit_records.get(path.relative_to(root).as_posix()) != digest:
                raise ValueError("changed audit command source")
        sources[name] = path, data
    return sources


def _load_services(sources, startup, startup_source):
    """Use only the command's already captured kernel bytes."""
    if "_bounded/inspection.py" not in sources:
        return {}
    folder = startup["tool_dir"]()
    captured = {name: data for name, (_, data) in sources.items() if name in _KERNEL}
    services = startup["captured_services"](folder, captured, files=_FILES[0] in sources)
    context = {"__cairn_process__": services["process"]}
    if "files" in services:
        context["__cairn_files__"] = services["files"]
        context["__cairn_git_read__"] = startup["load_git_reader"](
            folder, startup_source=startup_source, services=services,
            sources={name.removeprefix("_git_read/"): captured[name] for name in _GIT_READ})
    return context


def _load_modules(sources, startup, verified, startup_source=None):
    """Load only captured members in a namespace without an import search path."""
    namespace = f"_cairn_security_command_{next(_LOADS)}"
    context = {
        "__cairn_startup_api__": startup,
        "__cairn_security_sources__": verified,
    }
    context.update(_load_services(sources, startup, startup_source))
    modules = {namespace: types.ModuleType(namespace)}
    modules[namespace].__path__ = []
    # Child modules use relative imports through this namespace.
    modules[namespace + ".core"] = types.ModuleType(namespace + ".core")
    modules[namespace + ".core"].__path__ = []
    modules[namespace + ".core"].load_network_policy = load_network_policy
    modules[namespace + ".core"].command_source_paths = command_source_paths
    modules[namespace].core = modules[namespace + ".core"]
    sys.modules.update(modules)
    last = None
    try:
        for name, (path, data) in sources.items():
            if name in _KERNEL:
                continue
            parts = name.removesuffix(".py").split("/")[1:]
            if parts[-1] == "__init__":
                parts.pop()
            fullname = ".".join((namespace, *parts))
            attrs = context
            if name == _SWEEP:
                attrs = {**context, "__cairn_startup_source__": startup_source,
                         "__cairn_sweep_source__": data}
            last = startup["load_source"](fullname, path, data, register=True, attrs=attrs)
            if hasattr(last, "__path__"):
                last.__path__ = []
            parent, _, leaf = fullname.rpartition(".")
            setattr(sys.modules[parent], leaf, last)
        return last
    except BaseException:
        for name in tuple(sys.modules):
            if name == namespace or name.startswith(namespace + "."):
                del sys.modules[name]
        raise


def load_network_policy(root, startup, sources):
    """Promises:
    - Load the installed policy parser only from supplied verified engine bytes.
    - Refuse a missing engine member without reading executable paths.
    """
    if sources is None:
        raise ValueError("verified network sources are required")
    captured = _load_command_sources(_NETWORK, Path(root) / "dev/tools", startup, sources, None)
    policy = _load_modules(captured, startup, sources)
    sys.modules[policy.__package__].verify_engine_complete()
    return policy


def dispatch(command, args, tool_dir, verified, audit_records, startup_source):
    """Promises:
    - Capture and load only the selected command's fixed executable sources.
    - In a verified dispatch use only the supplied bytes. Refuse a missing
      member before running any command source.
    - Return the selected command's result from the unchanged argument tail.
    """
    startup = __cairn_startup_api__
    captured = _load_command_sources(
        _COMMAND_FILES[command], tool_dir, startup, verified, audit_records)
    module = _load_modules(captured, startup, verified, startup_source)
    return module.main(args)
