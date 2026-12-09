# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch JavaScript's native tests (``node:test``) in the graph's committed checkout.

This is the JavaScript side of the interface ``core/runner.py`` describes; ``languages/native.py`` holds the launch
code every native runner shares. The driver ``test_graph_javascript_runner.js`` sits beside this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. The flags below stop honest mistakes
(a test reading outside the checkout, starting a program or using the network) and do not hold against malicious code.

Promises:
- Find Node from the host (``CAIRN_NODE``, else Homebrew's), never from project settings, and accept only Node
  major 26, the one the permission flags were measured on.
- Start the fixed driver under ``node --permission`` with read access to the private checkout and one temporary
  folder, write access to that folder only, and no network, child-process, worker or config-file flag.
- Put every requested file in one process; a skipped or todo case is incomplete, and a file with no result fails.
- Return evidence only for the requested files, cases and verified runtime, setup, package file and driver.
"""

import hashlib
from pathlib import Path, PurePosixPath
import re
import tempfile

from .. import native as shared

native = True  # the files carry their backend name and the measured runtime in the evidence
live_progress = False  # the driver reports once, at the end of the run

_BRIDGE_PATH = '_graph/languages/javascript/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_graph/languages/javascript/test_graph_javascript_runner.js'  # the fixed driver beside it
_VERSION = re.compile(r'v26\.\d+\.\d+\Z')
_FORBIDDEN = ('node.config.json', '*/node.config.json')
_REFUSALS = {'driver': 'the JavaScript driver differs from the request',
             'origin': 'a JavaScript test loaded from outside the requested path'}


def _package_hash(root, config):
    """Hash the ``package.json`` beside the plugin's setup file (it sets ``type`` and ``imports``), or ''."""
    folder = PurePosixPath(config['plugins']['javascript']['setup']).parent
    path = Path(root).joinpath(*folder.parts, 'package.json')
    if not path.exists() and not path.is_symlink():
        return ''
    return hashlib.sha256(shared.read(shared.plain_file(root, (folder / 'package.json').as_posix()),
                                      shared.INPUT_LIMIT)).hexdigest()


def identity(root, *, config):
    """Read the installed Node and the bridge identity for environment admission."""
    shared.refuse_host()
    root = Path(root).resolve()
    program = shared.toolchain('CAIRN_NODE', '/opt/homebrew/bin/node', ['--version'], root=root)
    if not _VERSION.fullmatch(program['version']):
        raise ValueError('JavaScript plugin needs Node major 26 (the permission flags were measured on it)')
    return {
        'path': program['path'], 'version': program['version'], 'sha256': program['sha256'],
        'version_sha256': program['version_sha256'], 'package_sha256': _package_hash(root, config),
        **shared.source_hashes(root, config, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH),
    }


def validate_report(raw, request, bound, runtime):
    """Return normalized evidence only when the report matches the bound request.

    Promises:
    - Refuse a report of another commit, runtime, file or case, and a cut-short or malformed one.
    - A planned case with no row, and a requested file with no result, are failed, never passed. The driver plans
      only the cases that report, so a case that never reports is absent from the file's rows; a hang or abort ends the
      run with no closing line and records nothing, and a file with no events at all counts failed.
    """
    report = shared.parse_lines(raw)
    return shared.validate_report(report, request, {'path': runtime['path'], 'version': runtime['version']},
                                  bound, runtime, backend='javascript', refusals=_REFUSALS)


def _run_native(folder, request_bytes, driver, root, runtime):
    allow = [f'--allow-fs-read={root}', f'--allow-fs-read={folder}', f'--allow-fs-write={folder}']
    env = shared.child_env({'TMPDIR': str(folder)})
    code, output, report = shared.run_child(
        [runtime['path'], '--permission', *allow, driver], env, Path(folder),
        {'seconds': 3600, 'output': 16 << 20}, stdin=request_bytes, report=True)
    if code or not report:
        tail = output[:400].decode('utf-8', 'replace').strip()
        raise ValueError('Node could not complete the verified request' + (f': {tail}' if tail else ''))
    return report


def run(root, paths, *, config, collect_only=False, **options):
    """Execute exact tracked JavaScript test files; return ``(status, verified evidence)``.

    The status is 1 when any case failed and 0 otherwise. Release collection is refused.
    """
    if collect_only:
        shared.refuse_collect()
    shared.refuse_host()
    root = Path(root).resolve()
    paths = tuple(paths)
    runtime = identity(root, config=config)
    shared.check_scope(paths, config, 'javascript')
    commit, tracked, driver_path, setup_path, setup_bytes, verified = shared.acquisition(
        root, config, 'javascript', runtime, bridge=_BRIDGE_PATH, driver=_DRIVER_PATH)
    shared.refuse_files(tracked, _FORBIDDEN)
    files = []
    for name in paths:
        path, _ = shared.committed_file(root, tracked, name)
        files.append((name, path))
        verified.add(name)
    package = (PurePosixPath(config['plugins']['javascript']['setup']).parent / 'package.json').as_posix()
    if runtime['package_sha256']:
        shared.committed_file(root, tracked, package)
        verified.add(package)
    request = {'commit': commit, 'collect_only': False, 'root': str(root),
               'files': [{'path': name, 'absolute': str(path)} for name, path in files]}
    bound = {'driver': {'path': shared.tool_file(config, _DRIVER_PATH), 'sha256': runtime['driver_sha256']},
             'setup': {'path': config['plugins']['javascript']['setup'],
                       'sha256': hashlib.sha256(setup_bytes).hexdigest()}}
    lines = shared.request_lines(commit, root, driver_path, setup_path, [(name, path) for name, path in files])
    with tempfile.TemporaryDirectory(prefix='cairn-javascript-') as folder:
        raw = _run_native(Path(folder).resolve(), lines, str(driver_path), root, runtime)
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
