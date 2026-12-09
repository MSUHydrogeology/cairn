# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch R's native tests (``testthat``) in the graph's committed checkout.

This is the R side of the interface ``core/runner.py`` describes; ``languages/native.py`` holds the launch code every
native runner shares. The driver ``test_graph_r_runner.R`` sits beside this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. R has no read sandbox and no network
block: the run protects what it loads, not the host. It starts ``Rscript --vanilla`` with no profile or user library,
and the copy's ``packages.csv`` lists every package the run may load with its version and the SHA-256 of its installed
``Meta/package.rds``. After the run the loaded set must equal that list. That is a version and location check of a
system library that a local administrator can change; it is not a signed pin. The locked crates of Rust and R's
packages are trusted as the MATLAB installation is. Nothing is downloaded during a run.

Promises:
- Find Rscript from the host (``CAIRN_R``, else ``/usr/local/bin/Rscript``), never from project settings.
- Refuse tracked ``.Rprofile``, ``.Renviron`` and ``Makevars`` files, a test folder holding a ``helper*``, ``setup*`` or
  ``teardown*`` file, and a copy with no ``packages.csv``.
- Start the fixed driver with ``--vanilla`` and a user library path that does not exist, so only R's own library is seen.
- Give no pass unless the loaded packages equal ``packages.csv``, each lies in R's own library, and every function the
  setup file defined was read from a tracked file inside the checkout.
- Return evidence only for the requested files, cases and verified runtime, setup, package list and driver.
"""

import csv
import hashlib
import io
import os
from pathlib import Path, PurePosixPath
import tempfile

from .. import native as shared

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # the driver reports once, at the end of the run

_BRIDGE_PATH = '_graph/languages/r/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_graph/languages/r/test_graph_r_runner.R'  # the fixed driver beside it
_PROBE = ['--vanilla', '-e', 'cat(R.version.string, normalizePath(R.home()), normalizePath(.Library), sep = "\\n")']
_FORBIDDEN = ('.rprofile', '*/.rprofile', '.renviron', '*/.renviron', 'makevars', '*/makevars')
_PER_TEST_FOLDER = ('helper', 'setup', 'teardown')  # files testthat runs for a whole folder, which no header guards
_REFUSALS = {'driver': 'the R driver differs from the request'}


def _folder(config):
    """The folder (posix, ``''`` for the root) that holds the plugin's setup file and its ``packages.csv``."""
    parent = PurePosixPath(config['plugins']['r']['setup']).parent
    return '' if str(parent) == '.' else parent.as_posix()


def _packages_name(config):
    folder = _folder(config)
    return f'{folder}/packages.csv' if folder else 'packages.csv'


def read_locked(data):
    """Return the sorted ``(name, version, checksum)`` rows of a ``packages.csv`` (header ``package,version,sha256``)."""
    try:
        rows = list(csv.reader(io.StringIO(data.decode('utf-8'))))
    except (UnicodeDecodeError, csv.Error) as error:
        raise ValueError('packages.csv is not readable') from error
    if not rows or rows[0] != ['package', 'version', 'sha256'] or len(rows) < 2:
        raise ValueError('packages.csv must have the header package,version,sha256 and at least one row')
    if any(len(row) != 3 for row in rows):
        raise ValueError('packages.csv has a malformed row')
    pins = shared.check_pins([tuple(row) for row in rows[1:]])
    if len({name for name, _, _ in pins}) != len(pins):
        raise ValueError('packages.csv lists a package twice')
    return pins


def package_checksum(path):
    """Return the SHA-256 of an installed package's ``Meta/package.rds`` (its metadata), or ``''`` if absent."""
    try:
        return shared.file_sha256(Path(path) / 'Meta' / 'package.rds')
    except ValueError:
        return ''


def identity(root, *, config):
    """Read the installed R, its library, the committed package list and the bridge identity for admission."""
    shared.refuse_host()
    root = Path(root).resolve()
    program = shared.toolchain('CAIRN_R', '/usr/local/bin/Rscript', _PROBE, root=root)
    lines = program['output'].splitlines()
    if len(lines) != 3:
        raise ValueError('R did not report its version and folders')
    version, home, library = lines
    library = str(Path(library).resolve())
    tracked = shared.select._list_revision(
        root, shared.select._verify_revision(root, 'HEAD', local=True), exact=True, local=True)
    _, packages = shared.committed_file(root, tracked, _packages_name(config))
    installed = hashlib.sha256()
    for name, listed, _ in read_locked(packages):  # an upgrade of a listed package changes the identity
        installed.update(f'{name}\t{listed}\t{package_checksum(Path(library) / name)}\n'.encode('utf-8'))
    return {
        'path': program['path'], 'version': version, 'home': home, 'library': library,
        'sha256': program['sha256'], 'version_sha256': program['version_sha256'],
        'packages_sha256': hashlib.sha256(packages).hexdigest(), 'installed_sha256': installed.hexdigest(),
        **shared.source_hashes(root, config, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH),
    }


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


def check_loaded(root, tracked, library, packages, origins, locked):
    """Check the packages and function sources the driver reported.

    Every loaded package must lie directly in R's own library (paths compare after links are resolved, and the library
    comes from the toolchain, not from the report) and the set of ``(name, version, checksum)`` must equal the
    committed list. Every function source must be a tracked file inside the private checkout.
    """
    library = Path(library).resolve()
    found = []
    for name, version, path in packages:
        where = Path(path).resolve()
        if where != library / name:
            raise ValueError(f'the R package {name} was loaded from outside R\'s own library')
        found.append((name, version, package_checksum(where)))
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


def validate_report(raw, request, bound, runtime):
    """Return normalized evidence only when the report matches the bound request.

    Promises:
    - Refuse a report of another commit, runtime, file or case, and a cut-short or malformed one.
    - A planned case with no row, and a requested file with no result, are failed, never passed.
    """
    lines, _, _ = split_report(raw)
    report = shared.parse_lines(lines)
    return shared.validate_report(report, request, {'path': runtime['home'], 'version': runtime['version']},
                                  bound, runtime, backend='r', refusals=_REFUSALS)


def _run_native(folder, request_bytes, driver, runtime):
    env = shared.child_env({'TMPDIR': str(folder), 'R_LIBS_USER': str(Path(folder) / 'no-user-library')})
    code, output, report = shared.run_child(
        [runtime['path'], '--vanilla', driver], env, Path(folder),
        {'seconds': 3600, 'output': 16 << 20}, stdin=request_bytes, report=True)
    if code or not report:
        tail = output[:400].decode('utf-8', 'replace').strip()
        raise ValueError('R could not complete the verified request' + (f': {tail}' if tail else ''))
    return report


def run(root, paths, *, config, collect_only=False, **options):
    """Execute exact tracked R test files; return ``(status, verified evidence)``.

    The status is 1 when any case failed and 0 otherwise. Release collection is refused.
    """
    if collect_only:
        shared.refuse_collect()
    shared.refuse_host()
    root = Path(root).resolve()
    paths = tuple(paths)
    runtime = identity(root, config=config)
    shared.check_scope(paths, config, 'r')
    commit, tracked, driver_path, setup_path, setup_bytes, verified = shared.acquisition(
        root, config, 'r', runtime, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH)
    shared.refuse_files(tracked, _FORBIDDEN)
    _, packages = shared.committed_file(root, tracked, _packages_name(config))
    verified.add(_packages_name(config))
    locked = read_locked(packages)
    files = []
    for name in paths:
        path, _ = shared.committed_file(root, tracked, name)
        files.append((name, path))
        verified.add(name)
    refuse_test_folder_files(root, paths)
    request = {'commit': commit, 'collect_only': False, 'root': str(root),
               'files': [{'path': name, 'absolute': str(path)} for name, path in files]}
    bound = {'driver': {'path': shared.tool_file(config, _DRIVER_PATH), 'sha256': runtime['driver_sha256']},
             'setup': {'path': config['plugins']['r']['setup'], 'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    lines = shared.request_lines(commit, root, driver_path, setup_path, [(name, path) for name, path in files],
                                 extra=[('load', name) for name, _, _ in locked])
    with tempfile.TemporaryDirectory(prefix='cairn-r-') as scratch:
        raw = _run_native(Path(scratch).resolve(), lines, str(driver_path), runtime)
        evidence = validate_report(raw, request, bound, runtime)
    _, loaded, origins = split_report(raw)
    check_loaded(root, tracked, runtime['library'], loaded, origins, locked)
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
