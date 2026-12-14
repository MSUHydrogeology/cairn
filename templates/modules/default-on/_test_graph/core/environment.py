# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The test environment: its fingerprint, the runners' identities, and the canary files that check a new one.

Promises:
- A table or environment change can require a canary without losing passes.
- A project Python's admitted version and watched installation can be checked
  without starting the interpreter when the installation roots can be verified.
"""

import hashlib
import json
import os
import re
import sys
import tomllib
from pathlib import Path

from . import paths as test_graph_paths, store
from ..languages import RUNNER_FILE_KEYS, runner_for


def is_listed(path, *, config):
    """Return True for a path of the worktree listing that a graph command may name.

    A test file, printable, with no ``::`` and not under the table's skip folder (those tests are
    outside the graph: never listed, run or shown). The one predicate for ``status``, the canary parts and the paths handed to a runner.

    Promises:
    - Return True only for a printable test file path with no ``::`` that is outside the table's skip folder.
    """
    skipped = config['skip_folder'] and config['testsPrefix'] + config['skip_folder'] + '/'
    return (test_graph_paths.is_test_file(path, config) and '::' not in path and path.isprintable()
            and not (skipped and path.startswith(skipped)))


_ENV_LINE = re.compile(r'\s*-\s*([A-Za-z0-9_.\-]+)')
_PARSE_LIMIT = 1024 * 1024


def _tooling_line(line, config):
    """Return True for an environment.yml line that names a package of ``deps_skip_packages``.

    An entry ending in ``*`` is a prefix; names compare in lower case with ``_`` read as ``-``.
    """
    match = _ENV_LINE.match(line)
    if not match:
        return False
    name = match.group(1).lower().replace('_', '-')
    for entry in config['deps_skip_packages']:
        entry = entry.lower().replace('_', '-')
        if name.startswith(entry[:-1]) if entry.endswith('*') else name == entry:
            return True
    return False


def _deps_part(root, config):
    """Return the dependency part of the fingerprint: pyproject and environment.yml, or a fixed value.

    environment.yml is hashed line by line without blank lines, comment-only lines and tooling packages, so a
    reworded comment does not change it."""
    kernel = test_graph_paths.session_kernel()
    try:
        raw = kernel.read_regular_bytes(Path(root) / 'pyproject.toml', _PARSE_LIMIT, root=Path(root), follow_links=True)
        section = tomllib.loads(raw.decode('utf-8')).get('project')
        if not isinstance(section, dict):
            section = {}
        extras = section.get('optional-dependencies', {})
        pyproject = {
            'dependencies': section.get('dependencies', []),
            'extras': {k: v for k, v in extras.items() if k not in config['deps_skip_extras']}
            if isinstance(extras, dict) else 'unparseable',
        }
    except FileNotFoundError:
        pyproject = 'absent'
    except (OSError, kernel.LifecycleError, UnicodeError, ValueError, RecursionError, AttributeError):
        pyproject = 'unparseable'
    try:
        raw = kernel.read_regular_bytes(Path(root) / 'environment.yml', _PARSE_LIMIT, root=Path(root), follow_links=True)
        conda = [line for line in raw.decode('utf-8').splitlines()
                 if line.strip() and not line.strip().startswith('#') and not _tooling_line(line, config)]
    except FileNotFoundError:
        conda = 'absent'
    except (OSError, kernel.LifecycleError, UnicodeError):
        conda = 'unparseable'
    text = json.dumps([pyproject, conda], sort_keys=True, default=str)
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def environment_fingerprint(root, *, config):
    """Return the environment fingerprint of the worktree at ``root``: ``deps``, ``python``, ``programs``.

    ``deps`` hashes the ``[project]`` dependencies and every extra but those of ``deps_skip_extras`` from
    pyproject.toml (``tomllib``, 1 MiB cap), and the environment.yml lines that are not blank, not comment-only (first non-space character ``#``) and do not
    name a package of ``deps_skip_packages``; a file that cannot be parsed gives a fixed value.
    ``python`` is major.minor. ``programs`` (JSON text) holds one digest per table program over
    every existing candidate in the root (Windows only), each absolute PATH entry and each of the table's
    ``program_folders`` under the home folder, each with its PATHEXT extensions on Windows, plus one per
    ``home_files`` entry (keyed by its file name).
    ``config`` is ``config.settings_hash`` of the validated table: an edit of a key that can change a
    test's result runs the canary; the clerical keys (what the selector reads, which files a canary runs) do not.
    Each runner in ``runPlugins`` adds its own identity to ``programs`` as ``@runner:<name>``: a hash, or for a runner
    that keeps its identity (``keeps_identity``) the hash and its stamp whole. The digest of Cairn's runner files is
    its own entry, ``@files:<name>``, and is left out of ``@runner:<name>``. Python's identity covers its settings
    file, the tools' installed test-framework version and the project Python with its watched distributions, so an edit to any of
    them changes the fingerprint and so runs the canary, instead of emptying the graph.

    Promises:
    - Return the ``deps``, ``python``, ``programs`` and ``config`` parts of the environment fingerprint; a runner
      that measures a program (as an interpreted language does) may start it, and nothing else is run.
    - Change the fingerprint when a package the project depends on, the Python
      major.minor, a table program, a result-affecting table key or a selected runner's identity changes,
      so the canary runs again.
    - Keep a runner's own files in a separate ``@files:<name>`` entry, so a change of only those files changes only that
      entry.
    - Give a fixed value for an unparseable ``pyproject.toml`` or
      ``environment.yml``, never an exception.
    """
    pathext = os.environ.get('PATHEXT', '') if os.name == 'nt' else ''
    extensions = [''] + [ext for ext in pathext.split(';') if ext]
    folders = [('root', Path(root))] if os.name == 'nt' else []
    folders += [(entry, Path(entry)) for entry in os.environ.get('PATH', '').split(os.pathsep)
                if entry and os.path.isabs(entry)]
    folders += [('~/' + folder, Path.home().joinpath(*folder.split('/'))) for folder in config['program_folders']]
    programs = {}
    for name in (program['name'] for program in config['programs']):
        digest = hashlib.sha256()
        for label, folder in folders:
            for ext in extensions:
                try:
                    value = hashlib.sha256(test_graph_paths.session_kernel().read_regular_bytes(
                        folder / (name + ext), None, root=folder, follow_links=True)).hexdigest()
                except FileNotFoundError:
                    continue
                except (OSError, test_graph_paths.session_kernel().LifecycleError):
                    value = 'unreadable'
                digest.update(json.dumps([label, name + ext, value]).encode('utf-8'))
        programs[name] = digest.hexdigest()
    for entry in config['home_files']:
        pathHome = Path.home().joinpath(*entry.split('/'))
        try:
            programs[entry.rsplit('/', 1)[-1]] = hashlib.sha256(test_graph_paths.session_kernel().read_regular_bytes(
                pathHome, None, root=pathHome.parent, follow_links=True)).hexdigest()
        except FileNotFoundError:
            programs[entry.rsplit('/', 1)[-1]] = 'absent'
        except (OSError, test_graph_paths.session_kernel().LifecycleError):
            programs[entry.rsplit('/', 1)[-1]] = 'unreadable'
    kept = False
    for backend in config.get('runPlugins', ()):
        runner = runner_for(backend)
        measured = runner.identity(root, config=config)
        if measured is None:
            continue
        programs[runner_files_key(backend)] = binding({key: value for key, value in measured.items()
                                                       if key in RUNNER_FILE_KEYS})
        if getattr(runner, 'keeps_identity', False):
            stamp = measured.get('stamp')
            programs[runner_identity_key(backend)] = {
                'sha256': core_binding({key: value for key, value in measured.items() if key != 'stamp'}), 'stamp': stamp}
            kept = kept or stamp is not None
        else:
            programs[runner_identity_key(backend)] = core_binding(measured)
    text = json.dumps(programs, sort_keys=True, separators=(',', ':'))
    if kept and len(text) > 4096:
        raise ValueError('a kept runner identity exceeds the environment record limit')
    return {
        'deps': _deps_part(root, config),
        'python': f'{sys.version_info.major}.{sys.version_info.minor}',
        'programs': text,
        'config': config['settingsHash'],
    }


def mark_expr(config, marker=None):
    """Return the ``-m`` text of a graph start: the general one, or the one for a program ``marker``.

    The general text is ``not <skip_marker>``, or ``''`` when the skip marker is off; a program part is
    ``<marker> and not <skip_marker>``, or ``<marker>`` when it is off. Built only from the validated table.
    """
    skip = config['skip_marker']
    if marker is None:
        return f'not {skip}' if skip else ''
    return f'{marker} and not {skip}' if skip else marker


def owner_marks(backend):
    """Return True when the backend's runner honors a ``mark`` expression, so its canaries may split by program marker.

    Promises:
    - Return True when the backend's runner applies ``mark`` expressions (``applies_marks``), else False.
    """
    return bool(getattr(runner_for(backend), 'applies_marks', False))


def canary_files(tree, backend, *, config):
    """Return the listed test files of ``backend`` that its entry names as canaries, by file or by folder.

    Promises:
    - Return the listed test files of ``backend`` that its entry names as canaries, by file (``canaries``) or by
      folder (``canary_folders``).
    """
    entry = config['plugins'][backend]
    folders = tuple(entry['tests'].rstrip('/') + '/' + folder + '/' for folder in entry.get('canary_folders', ()))
    files = set(entry.get('canaries', ()))
    return {path for path in tree if is_listed(path, config=config)
            and test_graph_paths.test_plugin(path, config) == backend and (path in files or path.startswith(folders))}


def canary_parts(accepted, current, tree, *, config, backend):
    """Return the canary parts of ``backend`` for ``current`` against the newest accepted fingerprint.

    Each part is ``(markExpr, wanted)``: the ``-m`` text and the set of test paths in ``tree``. A runner that does
    not honor marks always gets one part, the general text over its canary files. For one that does, that general
    part (G) comes when ``deps``, ``python`` or ``config`` changed, when the runner's own identity changed, when a
    changed program has no marker or no test file names its marker, when a home file changed, and when the stored
    ``programs`` cannot be read. A changed program with a marker gets ``'<marker> and not <skip_marker>'`` over the
    test files whose source names the marker. A marked
    part that collects nothing at run time (status 5) is replaced by part G in ``run_command``.
    """
    partG = [(mark_expr(config), canary_files(tree, backend, config=config))]
    if not owner_marks(backend):
        return partG
    if (accepted['deps'] != current['deps'] or accepted['python'] != current['python']
            or accepted.get('config') != current.get('config')):  # a missing field never matches
        return partG
    try:
        old, new = json.loads(accepted['programs']), json.loads(current['programs'])
    except ValueError:
        return partG
    if not (isinstance(old, dict) and isinstance(new, dict)):
        return partG
    parts = []
    general = any(old.get(key(backend)) != new.get(key(backend)) for key in (runner_identity_key, runner_files_key)) or any(
        old.get(key) != new.get(key) for key in (entry.rsplit('/', 1)[-1] for entry in config['home_files']))
    testFiles = {path for path in tree
                 if is_listed(path, config=config) and test_graph_paths.test_plugin(path, config) == backend}
    for name, marker in ((program['name'], program.get('marker')) for program in config['programs']):
        if old.get(name) == new.get(name):
            continue
        named = {
            path for path in testFiles if marker is not None and marker.encode('ascii') in tree[path]}
        if named:
            parts.append((mark_expr(config, marker), named))
        else:
            general = True
    return parts + partG if general else parts or partG


def marking_canary_files(tree, *, config):
    """Return the canary files of every enabled runner that honors marks: the general canary's files.

    Promises:
    - Return the canary files of every enabled runner that applies marks, as one set.
    """
    return {path for backend in config['plugins'] if owner_marks(backend)
            for path in canary_files(tree, backend, config=config)}


def runner_identity_key(backend):
    """Return the fingerprint's programs key for a runner's identity.

    Promises:
    - Return ``@runner:<backend>``, a key outside the configured program and home-file names.
    """
    return '@runner:' + backend  # outside the configured program and home-file namespaces


def runner_files_key(backend):
    """Return the fingerprint's programs key for the digest of a runner's own files.

    Promises:
    - Return ``@files:<backend>``, a key outside the configured program, home-file and runner-identity names.
    """
    return '@files:' + backend


def core_binding(measured):
    """Return the binding of a runner's measured identity without the digests of Cairn's runner files.

    Promises:
    - Return the same value for two identities that differ only in runner-file digests.
    """
    return binding({key: value for key, value in measured.items() if key not in RUNNER_FILE_KEYS})


def fingerprint_programs(fingerprint):
    """Return the programs table stored in an environment fingerprint.

    Promises:
    - Return the decoded ``programs`` JSON object of ``fingerprint``.
    - Return ``{}`` when the entry is missing, is not valid JSON or is not an object.
    """
    try:
        programs = json.loads(fingerprint.get('programs', ''))
    except (TypeError, ValueError):
        return {}
    return programs if isinstance(programs, dict) else {}


def with_rechecked_identities(root, config, board):
    """Return ``config`` with ``identities``: for each selected runner that keeps its identity, the newest saved one it
    still stands behind (or None), found without starting a program.

    Promises:
    - Ask each such runner's ``recheck_identity`` for the saved identities, newest first, and keep the first it accepts.
    - Start no program: a runner that cannot recheck its record passively gets None, and its next identity reads as unmeasured.
    """
    found = {}
    for backend in config.get('runPlugins', ()):
        runner = runner_for(backend)
        if not getattr(runner, 'keeps_identity', False):
            continue
        found[backend] = None
        records = [fingerprint_programs(accepted).get(runner_identity_key(backend))
                   for accepted in sorted(board['fingerprints'], key=lambda row: row['seq'], reverse=True)]
        for record in [*records, None]:  # the last try has no record: a runner with nothing to replay measures itself
            if (record is None or isinstance(record, dict)) and (
                    again := runner.recheck_identity(root, record, config=config)) is not None:
                found[backend] = {'sha256': core_binding({key: value for key, value in again.items() if key != 'stamp'}),
                                  'stamp': again.get('stamp')}
                break
    return {**config, 'identities': found}


def release_identities(root, config, files):
    """Return the saved identity of each runner that keeps one and owns a release file, rechecked without a program.

    Promises:
    - Read saved graph evidence and passively recheck each such identity.
    - Refuse without launching a child if a runner has no identity that still applies.
    """
    config = scope_plugins(config, files)
    pathStore = store.find_store(root)
    board = store.read_board(pathStore, config=config) if pathStore is not None else store.empty_board()
    found = with_rechecked_identities(root, config, board)['identities']
    for backend, record in found.items():
        if record is None:
            raise ValueError(f'the graph has no verifiable {backend} identity that still applies. '
                             'Run the graph on its tests first.')
    return found


def environment_gate(board, full, err, *, explicit=False):
    """Return 3 for a plain run on an empty graph (refused, nothing started), else None.

    ``--full`` and an explicit file selection can start an empty graph. The environment itself is
    handled in ``run_command``: an unaccepted environment gets its canary before a plain run, and
    ``--full`` accepts it when its results are recorded.
    """
    if not (full or explicit or board['seq']):
        print('refused: the graph is empty; start it with `run --files PATH ...`', file=err)
        return 3
    return None


def plugin_batches(paths, config):
    """Group an already checked selection by its registered test owner.

    Promises:
    - Return ``{runner: [paths]}``, keeping each runner's paths in the given order.
    - Raise ``ValueError`` when a path has no runner plugin.
    """
    batches = {}
    for path in paths:
        backend = test_graph_paths.test_plugin(path, config)
        if backend is None:
            raise ValueError('a selected file has no runner plugin')
        batches.setdefault(backend, []).append(path)
    return batches


def scope_plugins(config, paths):
    """Return ``config`` with ``runPlugins``: the sorted runners that own ``paths``.

    Promises:
    - Return a copy of ``config`` with ``runPlugins`` set to the sorted runners that own ``paths``.
    - Raise ``ValueError`` as ``plugin_batches`` does for a path with no runner.
    """
    return {**config, 'runPlugins': tuple(sorted(plugin_batches(paths, config)))}


def binding(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode('utf-8')).hexdigest()
