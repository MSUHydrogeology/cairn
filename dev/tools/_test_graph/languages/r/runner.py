# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch R's native tests (``testthat``) in the graph's committed checkout.

This is the R row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners share;
``languages/native.py`` holds the code every native runner shares. The driver ``test_graph_r_runner.R`` sits beside
this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. R has no read sandbox and no network
block: the run protects what it loads, not the host. It starts ``Rscript --vanilla`` with no profile or user library,
and the copy's ``packages.csv`` lists every package the run may load with its version and the SHA-256 of its installed
``Meta/package.rds``. After the run the loaded set must equal that list. That is a version and location check of a
system library that a local administrator can change (and, for the host folder below, that its owner or any program the
owner runs can change); it is not a signed pin. The locked crates of Rust and R's
packages are trusted as the MATLAB installation is. Nothing is downloaded during a run.

One host-set folder, ``CAIRN_R_LIBRARY``, may sit beside R's own library, for packages the host installs itself. Code
under test runs with that owner's rights and can change an installed package's code unseen; ``packages.csv`` names the place each package must load from (the optional fourth column ``place``: ``library``
or ``host``). A host package's ``sha256`` is its source tarball's, checked where the host built the folder, so the run
checks only its name, version and place.

Promises:
- Find Rscript from the host (``CAIRN_R``, else ``/usr/local/bin/Rscript``), never from project settings.
- Refuse tracked ``.Rprofile``, ``.Renviron`` and ``Makevars`` files, a test folder holding a ``helper*``, ``setup*`` or
  ``teardown*`` file, and a copy with no ``packages.csv``.
- Start the fixed driver with ``--vanilla`` and a user library path that does not exist, so only R's own library is seen;
  with ``CAIRN_R_LIBRARY`` set (an absolute, existing folder outside the checkout with no ``:`` in it), that folder is the
  one user library.
- Give no pass unless the loaded packages equal ``packages.csv``, each lies in the place ``packages.csv`` names for it
  (R's own library unless it says ``host``), and every function the setup file defined was read from a tracked file
  inside the checkout.
- Refuse a ``host`` package when the setting is unset. A copy in R's own library that the host folder's copy shadows is
  not refused: what loaded is checked, not what else is installed.
- Return evidence only for the requested files, cases and verified runtime, setup, package list and driver.
"""

import csv
import hashlib
import io
import os
from pathlib import Path

from .. import interpreted
from .. import native as shared

_BRIDGE_PATH = '_test_graph/languages/r/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_test_graph/languages/r/test_graph_r_runner.R'  # the fixed driver beside it
_PROBE = ['--vanilla', '-e', 'cat(R.version.string, normalizePath(R.home()), normalizePath(.Library), sep = "\\n")']
_FORBIDDEN = ('.rprofile', '*/.rprofile', '.renviron', '*/.renviron', 'makevars', '*/makevars')
_PER_TEST_FOLDER = ('helper', 'setup', 'teardown')  # files testthat runs for a whole folder, which no header guards
_REFUSALS = {'driver': 'the R driver differs from the request'}
HOST_LIBRARY = 'CAIRN_R_LIBRARY'  # the one host folder of installed packages beside R's own library
_PLACES = ('library', 'host')


def _packages_name(config):
    return shared.join(shared.folder(config, 'r'), 'packages.csv')


def _rows(data):
    """Return the ``(name, version, sha256, place)`` rows of a ``packages.csv``.

    The header is ``package,version,sha256`` (every package in R's own library) or ``package,version,sha256,place``.
    """
    try:
        rows = list(csv.reader(io.StringIO(data.decode('utf-8'))))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError('packages.csv is not readable') from error
    plain, placed = ['package', 'version', 'sha256'], ['package', 'version', 'sha256', 'place']
    if not rows or rows[0] not in (plain, placed) or len(rows) < 2:
        raise ValueError('packages.csv must have the header package,version,sha256[,place] and at least one row')
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError('packages.csv has a malformed row')
    found = [(*row[:3], row[3] if len(row) == 4 else 'library') for row in rows[1:]]
    if any(place not in _PLACES for *_, place in found):
        raise ValueError('packages.csv names a place other than library or host')
    return found


def read_locked(data):
    """Return the sorted ``(name, version, checksum)`` rows of a ``packages.csv``."""
    pins = shared.check_pins([row[:3] for row in _rows(data)])
    if len({name for name, _, _ in pins}) != len(pins):
        raise ValueError('packages.csv lists a package twice')
    return pins


def read_places(data):
    """Return ``{name: place}`` for a ``packages.csv``: ``library`` (R's own) or ``host`` (the host folder)."""
    read_locked(data)
    return {name: place for name, _, _, place in _rows(data)}


def package_checksum(path):
    """Return the SHA-256 of an installed package's ``Meta/package.rds`` (its metadata), or ``''`` if absent.

    Promises:
    - Return the SHA-256 of an installed package's ``Meta/package.rds``, or
      ``''`` when it is absent, linked or unreadable; never raise.
    """
    try:
        return shared.file_sha256(Path(path) / 'Meta' / 'package.rds')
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
            raise ValueError(f'packages.csv puts {name} in the host folder, but {HOST_LIBRARY} is unset')


def _home(name, places, library, host):
    """Return the folder the package named ``name`` must load from."""
    return (Path(host) if places.get(name) == 'host' else library) / name


def check_loaded(root, tracked, library, packages, origins, locked, places=None, host=None):
    """Check the packages and function sources the driver reported.

    Every loaded package must lie directly in the place ``places`` names for it (R's own library by default; paths
    compare after links are resolved, and both folders come from the toolchain and the host setting, not from the
    report) and the set of ``(name, version, checksum)`` must equal the committed list. A host package's checksum is
    its tarball's, taken from the list, so only its name, version and place are checked. Every function source must be
    a tracked file inside the private checkout.
    """
    library, places = Path(library).resolve(), places or {}
    host = None if host is None else Path(host).resolve()
    pinned = {name: checksum for name, _, checksum in locked}
    found = []
    for name, version, path in packages:
        if places.get(name) == 'host' and host is None:
            raise ValueError(f'the R package {name} was loaded with no host folder set')
        where = Path(path).resolve()
        if where != _home(name, places, library, host):
            raise ValueError(f'the R package {name} was loaded from outside its place')
        found.append((name, version, pinned.get(name, '') if places.get(name) == 'host' else package_checksum(where)))
    if shared.check_pins(found) != locked:
        extra = sorted({name for name, _, _ in found} ^ {name for name, _, _ in locked})
        raise ValueError('the loaded R packages differ from packages.csv' + (f' ({", ".join(extra)})' if extra else ''))
    root = Path(root).resolve()
    for function, where in origins:
        if not where.startswith('/'):
            raise ValueError(f'the R function {function} was not read from a file')
        resolved = Path(where).resolve()
        shared.check_origins(root, [(str(resolved), str(resolved))])
        if resolved.relative_to(root).as_posix() not in tracked:
            raise ValueError(f'the R function {function} was read from a file that is not tracked')


def refuse_test_folder_files(root, paths):
    """Refuse a folder of a requested test file that holds a file ``testthat`` would run for the whole folder.

    The disk is asked, so a name in another case is found too.
    """
    for folder in sorted({(Path(root) / name).parent for name in paths}):
        for entry in os.listdir(folder):
            lowered = entry.casefold()
            if lowered.endswith('.r') and lowered.startswith(_PER_TEST_FOLDER):
                raise ValueError(f'the test folder holds {entry}, which testthat runs for every file')


def _facts(root, config, program):
    """Read the installed R's library and the committed package list (the identity's R fields)."""
    lines = program['output'].splitlines()
    if len(lines) != 3:
        raise ValueError('R did not report its version and folders')
    version, home, library = lines
    library = str(Path(library).resolve())
    _, packages = shared.committed_file(root, shared.head_tracked(root), _packages_name(config))
    places = read_places(packages)
    host = str(shared.host_folder(HOST_LIBRARY, root)) if HOST_LIBRARY in os.environ else None
    check_places(host, places)
    installed = hashlib.sha256()
    for name, listed, _ in read_locked(packages):  # an upgrade of a listed package changes the identity
        where = _home(name, places, Path(library), host)  # read from the place it will load from
        installed.update(f'{name}\t{listed}\t{package_checksum(where)}\n'.encode('utf-8'))
    return {**interpreted.standard(program), 'version': version, 'home': home, 'library': library,
            **({'host_library': host} if host is not None else {}),
            'packages_sha256': hashlib.sha256(packages).hexdigest(), 'installed_sha256': installed.hexdigest()}


def _locked(root, config, tracked):
    return read_locked(shared.committed_file(root, tracked, _packages_name(config))[1])


def _plan(root, config, tracked, runtime, paths):
    """Return the package list to verify and a ``load`` line for each package on it."""
    locked = _locked(root, config, tracked)
    refuse_test_folder_files(root, paths)
    return (_packages_name(config),), [('load', name) for name, _, _ in locked]


def _after(root, config, tracked, runtime, removed):
    """Check the packages and function sources the filter took out of the report."""
    packages = shared.committed_file(root, tracked, _packages_name(config))[1]
    check_loaded(root, tracked, runtime['library'], *removed, read_locked(packages), read_places(packages),
                 runtime.get('host_library'))


def _child(runtime, folder, root, config, driver):
    user = runtime.get('host_library') or str(Path(folder) / 'no-user-library')  # the host folder, else one that is absent
    env = shared.child_env({'TMPDIR': str(folder), 'R_LIBS_USER': user})
    return [runtime['path'], '--vanilla', driver], env


def _filter(raw):
    text, packages, origins = split_report(raw)
    return text, (packages, origins)


ROW = interpreted.Row(
    'r', 'R', 'CAIRN_R', '/usr/local/bin/Rscript', _PROBE, _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {'path': runtime['home'], 'version': runtime['version']}, refused=_FORBIDDEN,
    refusals=_REFUSALS, identity_facts=_facts, plan=_plan, child=_child, filter=_filter, after=_after)

globals().update(interpreted.interface(ROW))
