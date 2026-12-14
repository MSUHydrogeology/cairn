# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Julia's native tests (the ``Test`` library) in the graph's committed checkout.

This is the Julia row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners
share; ``languages/launch.py`` holds the code every native runner shares. The driver ``test_graph_julia_runner.jl``
sits beside this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. Julia has no read sandbox: the run
protects the packages it loads, not the host. Julia loads only the standard library and the folder that holds the
plugin's setup file; the packages it may load come from a host depot (``CAIRN_JULIA_DEPOT``) that the run never
writes, and the folder's committed ``Manifest.toml`` lists them with tree hashes. Julia does not re-hash a package
tree when it loads it, so the depot's packages are trusted as the MATLAB installation is; Pkg checks tree hashes at
install time. Nothing is downloaded during a run.

Promises:
- Find Julia from the host (``CAIRN_JULIA``, else Homebrew's), never from project settings.
- Refuse a setup folder that holds ``JuliaProject.toml``, ``JuliaManifest.toml``, a versioned manifest or a
  preferences file, a manifest package with no tree hash, and a manifest ``path`` outside the checkout.
- Start the fixed driver without a start-up file or history, with a temporary depot first (compile caches go
  there), offline, and a load path of the standard library and the setup folder only.
- Return evidence only for the requested files, cases and verified runtime, setup, manifest and driver.
"""

import hashlib
import os
from pathlib import Path
import tomllib

from ...core import process
from .. import interpreted
from .. import launch as shared

_BRIDGE_PATH = '_test_graph/languages/julia/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_test_graph/languages/julia/test_graph_julia_runner.jl'  # the fixed driver beside it
_PROBE = ['--startup-file=no', '-e', 'println(VERSION); println(Sys.BINDIR); println(Sys.STDLIB)']
_REFUSED_NAMES = ('JuliaProject.toml', 'JuliaManifest.toml', 'Manifest-v*.toml', 'LocalPreferences.toml',
                  'JuliaLocalPreferences.toml')
_REFUSALS = {'driver': 'the Julia driver differs from the request',
             'origin': 'a Julia package resolved outside the requested path'}


def _toml(root, tracked, name):
    """Read a tracked TOML file whose bytes equal their committed blob; ``(data, bytes)``."""
    _, data = shared.committed_file(root, tracked, name)
    try:
        return tomllib.loads(data.decode('utf-8')), data
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ValueError(f'{name} is not valid TOML') from error


def manifest_entries(manifest):
    """Return ``[(name, entry)]`` for the packages of a parsed ``Manifest.toml`` (format 2 or the older format 1)."""
    table = manifest.get('deps') if 'manifest_format' in manifest else {
        key: value for key, value in manifest.items() if isinstance(value, list)}
    if not isinstance(table, dict):
        raise ValueError('the Julia manifest has no package table')
    return [(name, entry) for name, entries in table.items() if isinstance(entries, list)
            for entry in entries if isinstance(entry, dict)]


def check_manifest(root, folder, manifest, stdlib):
    """Check a parsed manifest and return its pins.

    A package inside the standard library (by name, with no ``repo-url``) needs no tree hash. Any other package needs a ``git-tree-sha1`` and may
    not name a ``path`` outside the checkout; a ``path`` inside it is the checkout's own code.
    """
    found = []
    base = Path(root).joinpath(*([folder] if folder else []))
    for name, entry in manifest_entries(manifest):
        if 'path' in entry:
            where = (base / str(entry['path'])).resolve()
            if not where.is_relative_to(Path(root).resolve()):
                raise ValueError(f'manifest package {name} has a path outside the checkout')
            continue
        if 'git-tree-sha1' not in entry and 'repo-url' not in entry and (Path(stdlib) / name).is_dir():
            continue
        found.append((name, str(entry.get('version', '')) or 'unversioned', entry.get('git-tree-sha1')))
    return shared.check_pins(found)


def _read_setup_folder(root, config, tracked, stdlib):
    """Read and check the setup folder's ``Project.toml`` and ``Manifest.toml``; return their facts."""
    folder = shared.folder(config, 'julia')
    names = [shared.join(folder, name) for name in _REFUSED_NAMES]
    shared.refuse_files(tracked, names)
    project, project_bytes = _toml(root, tracked, shared.join(folder, 'Project.toml'))
    facts = {'project_sha256': hashlib.sha256(project_bytes).hexdigest(), 'manifest_sha256': '', 'packages': [],
             'package': None}
    manifest_name = shared.join(folder, 'Manifest.toml')
    if manifest_name in tracked:
        manifest, manifest_bytes = _toml(root, tracked, manifest_name)
        facts['manifest_sha256'] = hashlib.sha256(manifest_bytes).hexdigest()
        facts['packages'] = check_manifest(root, folder, manifest, stdlib)
    elif project.get('deps'):
        raise ValueError('the Julia setup folder lists packages but has no committed Manifest.toml')
    if isinstance(project.get('name'), str):
        facts['package'] = (project['name'], shared.join(folder, f"src/{project['name']}.jl"))
    return facts


def _depot(root, facts):
    """The host depot path, required only when the manifest needs a package from it."""
    if facts['packages']:
        return str(shared.host_folder('CAIRN_JULIA_DEPOT', root))
    return ''


def _precheck(root):
    if ':' in str(root):
        raise ValueError('the checkout path must hold no ":" (Julia reads it as a path list)')


def _facts(root, config, program):
    """Read the setup folder's package files (the identity's Julia fields)."""
    lines = program['output'].splitlines()
    if len(lines) != 3:
        raise ValueError('Julia did not report its version and folders')
    version, bindir, stdlib = lines
    facts = _read_setup_folder(root, config, shared.head_tracked(root), stdlib)
    return {**interpreted.standard(program), 'version': version, 'bindir': bindir, 'stdlib': stdlib,
            'project_sha256': facts['project_sha256'], 'manifest_sha256': facts['manifest_sha256'],
            'depot': _depot(root, facts)}


def _plan(root, config, tracked, runtime, paths):
    """Return the package files to verify and the request's ``package`` line."""
    facts = _read_setup_folder(root, config, tracked, runtime['stdlib'])
    folder = shared.folder(config, 'julia')
    names = [shared.join(folder, name) for name in ('Project.toml', 'Manifest.toml')
             if shared.join(folder, name) in tracked]
    extra = []
    if facts['package']:
        name, relative = facts['package']
        extra.append(('package', name, str(shared.committed_file(root, tracked, relative)[0])))
        names.append(relative)
    return names, extra


def _child(runtime, folder, root, config, driver):
    depots = f"{folder}{os.pathsep}{runtime['depot']}" if runtime['depot'] else str(folder)
    setup_folder = Path(root).joinpath(*filter(None, [shared.folder(config, 'julia')]))
    env = process.child_env({
        'TMPDIR': str(folder), 'JULIA_DEPOT_PATH': depots, 'JULIA_PKG_OFFLINE': 'true',
        'JULIA_LOAD_PATH': f'@stdlib{os.pathsep}{setup_folder}'},
        root=config.get('environment_root', root), drop=config.get('release_env_drop', ()))
    return [runtime['path'], '--startup-file=no', '--history-file=no', driver], env


ROW = interpreted.Row(
    'julia', 'Julia', 'CAIRN_JULIA', '/opt/homebrew/bin/julia', _PROBE, _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {'path': runtime['bindir'], 'version': runtime['version']}, refusals=_REFUSALS,
    recorded='julia', precheck=_precheck, identity_facts=_facts, plan=_plan, child=_child)

globals().update(interpreted.interface(ROW))
