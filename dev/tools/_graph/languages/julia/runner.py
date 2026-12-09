# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch Julia's native tests (the ``Test`` library) in the graph's committed checkout.

This is the Julia side of the interface ``core/runner.py`` describes; ``languages/native.py`` holds the launch code
every native runner shares. The driver ``test_graph_julia_runner.jl`` sits beside this module.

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
from pathlib import Path, PurePosixPath
import tempfile
import tomllib

from .. import native as shared

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # the driver reports once, at the end of the run

_BRIDGE_PATH = '_graph/languages/julia/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_graph/languages/julia/test_graph_julia_runner.jl'  # the fixed driver beside it
_PROBE = ['--startup-file=no', '-e', 'println(VERSION); println(Sys.BINDIR); println(Sys.STDLIB)']
_REFUSED_NAMES = ('JuliaProject.toml', 'JuliaManifest.toml', 'Manifest-v*.toml', 'LocalPreferences.toml',
                  'JuliaLocalPreferences.toml')
_REFUSALS = {'driver': 'the Julia driver differs from the request',
             'origin': 'a Julia package resolved outside the requested path'}


def _folder(config):
    """The folder (posix, ``''`` for the root) that holds the plugin's setup file and its ``Project.toml``."""
    parent = PurePosixPath(config['plugins']['julia']['setup']).parent
    return '' if str(parent) == '.' else parent.as_posix()


def _join(folder, name):
    return f'{folder}/{name}' if folder else name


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
    folder = _folder(config)
    names = [_join(folder, name) for name in _REFUSED_NAMES]
    shared.refuse_files(tracked, names)
    project, project_bytes = _toml(root, tracked, _join(folder, 'Project.toml'))
    facts = {'project_sha256': hashlib.sha256(project_bytes).hexdigest(), 'manifest_sha256': '', 'packages': [],
             'package': None}
    manifest_name = _join(folder, 'Manifest.toml')
    if manifest_name in tracked:
        manifest, manifest_bytes = _toml(root, tracked, manifest_name)
        facts['manifest_sha256'] = hashlib.sha256(manifest_bytes).hexdigest()
        facts['packages'] = check_manifest(root, folder, manifest, stdlib)
    elif project.get('deps'):
        raise ValueError('the Julia setup folder lists packages but has no committed Manifest.toml')
    if isinstance(project.get('name'), str):
        facts['package'] = (project['name'], _join(folder, f"src/{project['name']}.jl"))
    return facts


def _depot(root, facts):
    """The host depot path, required only when the manifest needs a package from it."""
    if facts['packages']:
        return str(shared.host_folder('CAIRN_JULIA_DEPOT', root))
    return ''


def identity(root, *, config):
    """Read the installed Julia, the setup folder's package files and the bridge identity for admission."""
    shared.refuse_host()
    root = Path(root).resolve()
    program = shared.toolchain('CAIRN_JULIA', '/opt/homebrew/bin/julia', _PROBE, root=root)
    lines = program['output'].splitlines()
    if len(lines) != 3:
        raise ValueError('Julia did not report its version and folders')
    version, bindir, stdlib = lines
    select_tracked = shared.select._list_revision(
        root, shared.select._verify_revision(root, 'HEAD', local=True), exact=True, local=True)
    facts = _read_setup_folder(root, config, select_tracked, stdlib)
    return {
        'path': program['path'], 'version': version, 'bindir': bindir, 'stdlib': stdlib,
        'sha256': program['sha256'], 'version_sha256': program['version_sha256'],
        'project_sha256': facts['project_sha256'], 'manifest_sha256': facts['manifest_sha256'],
        'depot': _depot(root, facts),
        **shared.source_hashes(root, config, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH),
    }


def validate_report(raw, request, bound, runtime):
    """Return normalized evidence only when the report matches the bound request.

    Promises:
    - Refuse a report of another commit, runtime, file or case, and a cut-short or malformed one.
    - A planned case with no row, and a requested file with no result, are failed, never passed.
    """
    report = shared.parse_lines(raw)
    return shared.validate_report(report, request, {'path': runtime['bindir'], 'version': runtime['version']},
                                  bound, runtime, backend='julia', refusals=_REFUSALS)


def _run_native(folder, request_bytes, driver, root, runtime, config):
    depots = f"{folder}:{runtime['depot']}" if runtime['depot'] else str(folder)
    setup_folder = Path(root).joinpath(*([_folder(config)] if _folder(config) else []))
    env = shared.child_env({
        'TMPDIR': str(folder), 'JULIA_DEPOT_PATH': depots, 'JULIA_PKG_OFFLINE': 'true',
        'JULIA_LOAD_PATH': f'@stdlib:{setup_folder}'})
    code, output, report = shared.run_child(
        [runtime['path'], '--startup-file=no', '--history-file=no', driver], env, Path(folder),
        {'seconds': 3600, 'output': 16 << 20}, stdin=request_bytes, report=True)
    if code or not report:
        tail = output[:400].decode('utf-8', 'replace').strip()
        raise ValueError('Julia could not complete the verified request' + (f': {tail}' if tail else ''))
    return report


def run(root, paths, *, config, collect_only=False, **options):
    """Execute exact tracked Julia test files; return ``(status, verified evidence)``.

    The status is 1 when any case failed and 0 otherwise. Release collection is refused.
    """
    if collect_only:
        shared.refuse_collect()
    shared.refuse_host()
    root = Path(root).resolve()
    if ':' in str(root):
        raise ValueError('the checkout path must hold no ":" (Julia reads it as a path list)')
    paths = tuple(paths)
    runtime = identity(root, config=config)
    shared.check_scope(paths, config, 'julia')
    commit, tracked, driver_path, setup_path, setup_bytes, verified = shared.acquisition(
        root, config, 'julia', runtime, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH)
    facts = _read_setup_folder(root, config, tracked, runtime['stdlib'])
    folder = _folder(config)
    verified.update(_join(folder, name) for name in ('Project.toml', 'Manifest.toml')
                    if _join(folder, name) in tracked)
    extra = []
    if facts['package']:
        name, relative = facts['package']
        package_path, _ = shared.committed_file(root, tracked, relative)
        verified.add(relative)
        extra.append(('package', name, str(package_path)))
    files = []
    for name in paths:
        path, _ = shared.committed_file(root, tracked, name)
        files.append((name, path))
        verified.add(name)
    request = {'commit': commit, 'collect_only': False, 'root': str(root),
               'files': [{'path': name, 'absolute': str(path)} for name, path in files]}
    bound = {'driver': {'path': shared.tool_file(config, _DRIVER_PATH), 'sha256': runtime['driver_sha256']},
             'setup': {'path': config['plugins']['julia']['setup'], 'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    lines = shared.request_lines(commit, root, driver_path, setup_path, [(name, path) for name, path in files],
                                 extra=extra)
    with tempfile.TemporaryDirectory(prefix='cairn-julia-') as scratch:
        raw = _run_native(Path(scratch).resolve(), lines, str(driver_path), root, runtime, config)
        evidence = validate_report(raw, request, bound, runtime)
    shared.check_after(root, commit, tracked, verified, lambda: identity(root, config=config), runtime)
    return shared.failed(evidence), evidence


def fold(root, paths, status, raw, *, config, **options):
    """Return the per-file rows of a verified report: one case's pass is one test's pass."""
    return shared.fold(raw)


def collect(release, candidate, raw, paths, *, config):
    """Refuse: release collection is MATLAB-only."""
    shared.refuse_collect()


def receipts(release, candidate, raw, paths, expected, origin, *, config):
    """Refuse: release collection is MATLAB-only."""
    shared.refuse_collect()
