# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Capture a command and its services before running their initializers."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

from . import _COMMAND_FILES, _FILES, _GIT_READ, _KERNEL, _NETWORK, _SOURCE_LIMIT, _SWEEP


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


def _package(name, sources, context, startup_source, loaded):
    """Bind one package from the command capture, with no disk search path."""
    prefix = f"_security/{name}/"
    folder = sources[prefix + "__init__.py"][0].parent
    members = {key.removeprefix(prefix): data for key, (_, data) in sources.items()
               if key.startswith(prefix) and (name != "network" or key in _NETWORK)}
    package = context["__cairn_startup_api__"]["load_source_package"](
        "_cairn_security_" + name, folder, members, attrs=context,
        child_package="python" if name == "languages" else None,
        startup_source=startup_source)
    loaded.append(package)
    return package


def load_command(command, tool_dir, startup, verified, audit_records, startup_source,
                 **dependencies):
    """Promises:
    - Capture the complete fixed command set before executing a dependency.
      Refuse missing verified sources without a disk fallback.
    - Return the named entry with its bound dependencies. During initialization,
      relative imports can reach only members of that captured package.
    - Load only the common engine for policy parsing and check its contract.
    """
    names = _NETWORK if command == "policy" else _COMMAND_FILES[command]
    sources = _load_command_sources(names, tool_dir, startup, verified, audit_records)
    context = {"__cairn_startup_api__": startup, "__cairn_security_sources__": verified}
    context.update(_load_services(sources, startup, startup_source))
    loaded = []
    try:
        if command in ("policy", "api", "web"):
            engine = _package("network", sources, context, startup_source, loaded)
            if command == "policy":
                engine.verify_engine_complete()
                return engine.policy
            path, data = sources[f"_security/network/{command}.py"]
            return startup["load_source"](
                f"{engine.__name__}.{command}", path, data, register=True, attrs=context)
        if command == "audit":
            dependencies["content"] = _package("content", sources, context, startup_source, loaded)
            dependencies["languages"] = _package("languages", sources, context, startup_source, loaded)
        if command == "sweep":
            dependencies["__cairn_sweep_source__"] = sources[_SWEEP[0]][1]
        return _package(command, sources, {**context, **dependencies}, startup_source, loaded)
    except BaseException:
        # Startup removes the failed load. Remove its completed dependencies too.
        for package in loaded:
            for module in package.__cairn_modules__.values():
                sys.modules.pop(module.__name__, None)
        raise
