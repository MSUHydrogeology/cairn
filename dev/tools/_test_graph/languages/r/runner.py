# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch R's native tests (``testthat``) in the graph's committed checkout.

This is the R row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners share;
``languages/launch.py`` holds the code every native runner shares. The driver ``test_graph_r_runner.R`` sits beside
this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. R has no read sandbox and no network
block. ``Rscript --vanilla`` starts without user profiles. The copy's ``packages.csv`` names the packages to load first.
After each file runs, the driver reports the namespaces still loaded. The graph binds their names, versions, library
labels and installed ``Meta/package.rds`` digests to that file's result. Nothing is downloaded during a run.

One project-named folder may sit beside R's own library. ``packages.csv`` names the place each listed package must
load from (the optional fourth column ``place``, ``library`` or ``host``). A host package's listed SHA-256 records
its source tarball. The graph measures installed metadata, which can stay the same when someone edits package code.

Promises:
- Find Rscript from the host (``CAIRN_R``, else the environment record, else ``/usr/local/bin/Rscript`` on the Mac), never from project settings.
- Refuse a copy with no ``packages.csv``.
- Start the fixed driver with ``--vanilla`` and a user library path that does not exist, so only R's own library is seen;
  when ``[tool.test_graph.plugins.r]`` names a ``library`` (an absolute, existing folder outside the checkout, home
  and ``R_LIBS_USER``, with no ``:`` in it), that folder is the one user library.
- Bind the actual post-run package set and installed package inventory to each result. Accept differences from
  ``packages.csv`` when the reported package locations are valid. Listed packages must load from their declared place.
  Other packages may load from either allowed library. Every function the setup file defined must come from a tracked
  file inside the checkout.
- Refuse a ``host`` package when the setting is unset. A copy in R's own library that the host folder's copy shadows is
  not refused: what loaded is checked, not what else is installed.
- Return evidence only for the requested files, cases and verified runtime, setup, package list and driver.
"""

import hashlib
import json
import os
from pathlib import Path
import re

from ...core import process
from .. import interpreted
from .. import launch as shared

_BRIDGE_PATH = '_test_graph/languages/r/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_test_graph/languages/r/test_graph_r_runner.R'  # the fixed driver beside it
_PROBE = ['--vanilla', '-e', 'cat(R.version.string, normalizePath(R.home()), normalizePath(.Library), sep = "\\n")']
_REFUSALS = {'driver': 'the R driver differs from the request'}
_LIBRARY_SETTING = 'plugins.r.library'
_PACKAGE_NAME = re.compile(r'[A-Za-z][A-Za-z0-9.]{0,99}')
_PACKAGE_VERSION = re.compile(r'[0-9]+(?:[.-][0-9]+)*')
program_keys = frozenset({'library'})


def _packages_name(config):
    return shared.join(shared.folder(config, 'r'), 'packages.csv')


def package_checksum(path):
    """Return the SHA-256 of an installed package's ``Meta/package.rds`` (its metadata), or ``''`` if absent.

    Promises:
    - Return the SHA-256 of an installed package's ``Meta/package.rds``, or
      ``''`` when it is absent, linked or unreadable; never raise.
    """
    try:
        return process.file_sha256(Path(path) / 'Meta' / 'package.rds')
    except (OSError, RuntimeError):      # RuntimeError: the kernel's refusal
        return ''


def split_report(raw):
    """Split the driver's report into ``(shared lines, [(name, version, path)], [(function, file)])``."""
    if not isinstance(raw, bytes):
        raise ValueError('invalid native report')
    try:
        text = raw.decode('utf-8')
    except UnicodeDecodeError as error:
        raise ValueError('invalid native report') from error
    kept, packages, origins = [], [], []
    for line in text.split('\n')[:-1] if text.endswith('\n') else text.split('\n'):
        fields = line.split('\t')
        if fields[0] == 'package' and len(fields) == 4:
            packages.append(tuple(fields[1:]))
        elif fields[0] == 'origin' and len(fields) == 3:
            origins.append(tuple(fields[1:]))
        else:
            kept.append(line)
    return '\n'.join(kept) + '\n', packages, origins


def check_places(host, places):
    """Refuse a ``host`` package when there is no host folder."""
    for name, place in places.items():
        if place == 'host' and host is None:
            raise ValueError(f'packages.csv puts {name} in the host folder, but {_LIBRARY_SETTING} is unset')


def _home(name, places, library, host):
    """Return the folder the package named ``name`` must load from."""
    return (Path(host) if places.get(name) == 'host' else library) / name


def check_loaded(root, tracked, library, packages, origins, locked, places=None, host=None):
    """Check the reported sources and return a digest of the packages the driver saw.

    Promises:
    - Accept package details that differ from the lock list. Refuse packages outside the allowed libraries or a
      listed package outside its declared place. Refuse malformed or duplicate package reports.
    - Require tracked setup function sources in the checkout. Hash the sorted package names, versions, library labels
      and installed metadata digests without including paths in the observation.
    """
    libraries = {'library': Path(library).resolve()}
    if host is not None:
        libraries['host'] = Path(host).resolve()
    declared = {name: 'library' for name, _, _ in locked} | (places or {})
    if not packages:
        raise ValueError('the R report has no loaded packages')
    found = []
    seen = set()
    for name, version, path in packages:
        if (not _PACKAGE_NAME.fullmatch(name) or name in seen or len(version) > 64
                or not _PACKAGE_VERSION.fullmatch(version)):
            raise ValueError('invalid R package observation')
        seen.add(name)
        if not path.startswith('/') or path.startswith(('//', '/\\')) or not path.isprintable():
            raise ValueError('the R package location could not be verified')
        try:
            where = Path(path).resolve(strict=True)
        except (OSError, RuntimeError) as error:
            raise ValueError('the R package location could not be verified') from error
        allowed = (declared[name],) if name in declared else libraries
        place = next((label for label in allowed if label in libraries and where == libraries[label] / name), None)
        if place is None or not where.is_dir():
            raise ValueError(f'the R package {name} was loaded from outside its place')
        found.append((name, version, place, package_checksum(where)))
    root = Path(root).resolve()
    for function, where in origins:
        if not where.startswith('/'):
            raise ValueError(f'the R function {function} was not read from a file')
        resolved = Path(where).resolve()
        shared.check_origins(root, [(str(resolved), str(resolved))])
        if resolved.relative_to(root).as_posix() not in tracked:
            raise ValueError(f'the R function {function} was read from a file that is not tracked')
    return hashlib.sha256(json.dumps(sorted(found)).encode('utf-8')).hexdigest()


def _library_path(value):
    """Check the spelling before looking at the named folder."""
    if not isinstance(value, str) or not value or len(value) > 4096 or not value.isprintable():
        raise ValueError(f'{_LIBRARY_SETTING}: use a printable absolute folder path')
    if len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
        raise ValueError(f'{_LIBRARY_SETTING} must not name a network share')
    folder = Path(value)
    if not folder.is_absolute() or ':' in value:
        raise ValueError(f'{_LIBRARY_SETTING} must name an absolute folder with no ":"')
    return folder


def validate_settings(entry):
    """Check the optional R plugin setting without opening its folder.

    Promises:
    - Accept a printable absolute ``library`` path without ``:`` and refuse a network-share spelling.
    """
    if 'library' in entry:
        _library_path(entry['library'])


def library_folder(root, value):
    """Resolve the named R library without admitting the checkout or user libraries.

    Promises:
    - Return the existing local folder outside the checkout, home and ``R_LIBS_USER``.
    - Refuse inadmissible names before opening the named folder.
    """
    given = _library_path(value)
    excluded = [Path(root), Path.home()]
    excluded.extend(Path(part) for part in os.environ.get('R_LIBS_USER', '').split(os.pathsep) if part)
    try:
        folder = given.resolve(strict=True)
        if not folder.is_dir() or ':' in str(folder) or ':' in str(Path(root).resolve()):
            raise ValueError(f'{_LIBRARY_SETTING} must name an existing folder and the paths must hold no ":"')
        if any(path.exists() and shared.same_folder(folder, path) for path in excluded):
            raise ValueError(f'{_LIBRARY_SETTING} must be outside the checkout and user libraries')
    except (OSError, RuntimeError) as error:
        raise ValueError(f'{_LIBRARY_SETTING} is unavailable') from error
    return folder


def _facts(root, config, program):
    """Read the installed R's library and the committed package list (the identity's R fields)."""
    lines = program['output'].splitlines()
    if len(lines) != 3:
        raise ValueError('R did not report its version and folders')
    version, home, library = lines
    library = str(Path(library).resolve())
    _, packages = shared.committed_file(root, shared.head_tracked(root), _packages_name(config))
    places = shared.read_places(packages)
    entry = config['plugins']['r']
    host = str(library_folder(root, entry['library'])) if 'library' in entry else None
    check_places(host, places)
    installed = hashlib.sha256()
    for name, listed, _ in shared.read_locked(packages):  # an upgrade of a listed package changes the identity
        where = _home(name, places, Path(library), host)  # read from the place it will load from
        installed.update(f'{name}\t{listed}\t{package_checksum(where)}\n'.encode('utf-8'))
    return {**interpreted.standard(program), 'version': version, 'home': home, 'library': library,
            **({'host_library': host} if host is not None else {}),
            'packages_sha256': hashlib.sha256(packages).hexdigest(), 'installed_sha256': installed.hexdigest()}


def _locked(root, config, tracked):
    return shared.read_locked(shared.committed_file(root, tracked, _packages_name(config))[1])


def _plan(root, config, tracked, runtime, paths):
    """Return the package list to verify and a ``load`` line for each package on it."""
    locked = _locked(root, config, tracked)
    return (_packages_name(config),), [('load', name) for name, _, _ in locked]


def _after(root, config, tracked, runtime, removed):
    """Check the packages and sources and return the loaded package digest."""
    packages = shared.committed_file(root, tracked, _packages_name(config))[1]
    return check_loaded(root, tracked, runtime['library'], *removed, shared.read_locked(packages),
                        shared.read_places(packages), runtime.get('host_library'))


def _observation_stamp(runtime):
    """Hash the locked list, library locations and package metadata available before tests start."""
    libraries = [runtime['library']]
    if 'host_library' in runtime:
        libraries.append(runtime['host_library'])
    digest = hashlib.sha256(runtime['packages_sha256'].encode('ascii'))
    try:
        for folder in libraries:
            digest.update(json.dumps(folder).encode('utf-8'))
            for path in sorted(Path(folder).iterdir()):
                if not _PACKAGE_NAME.fullmatch(path.name):
                    continue
                if path.is_symlink():
                    digest.update(json.dumps([path.name, 'link', os.readlink(path)]).encode('utf-8'))
                elif path.is_dir():
                    digest.update(json.dumps([path.name, package_checksum(path)]).encode('utf-8'))
    except OSError as error:
        raise ValueError('the installed R packages could not be checked') from error
    return digest.hexdigest()


def _child(runtime, folder, root, config, driver):
    user = runtime.get('host_library') or str(Path(folder) / 'no-user-library')  # the host folder, else one that is absent
    env = process.child_env({'TMPDIR': str(folder), 'R_LIBS_USER': user}, root=config.get('environment_root', root),
                            drop=config.get('release_env_drop', ()))
    return [runtime['path'], '--vanilla', driver], env


def _filter(raw):
    text, packages, origins = split_report(raw)
    return text, (packages, origins)


ROW = interpreted.Row(
    'r', 'R', 'CAIRN_R', '/usr/local/bin/Rscript', _PROBE, _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {'path': runtime['home'], 'version': runtime['version']},
    recorded='r', refusals=_REFUSALS, identity_facts=_facts, plan=_plan, child=_child,
    filter=_filter, after=_after, observation_stamp=_observation_stamp)

globals().update(interpreted.interface(ROW))
