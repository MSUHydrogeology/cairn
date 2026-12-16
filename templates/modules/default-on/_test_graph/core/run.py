# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The ``run`` command: choose the stale files, hand approved batches to each language's runner and save the results.

Each language's runner is ``languages/<name>/runner.py``, found by ``runner_for``; this module uses only the
standard library.

  python test_graph.py run [--preview] [--full] [--maintainer-approved N] [--retry] [-n N]
  python test_graph.py run --resume [--files PATH ...]

Promises:
- ``run`` leaves unchanged files alone, except for deliberate retries, full runs,
  canaries and failure spread. A failure spreads through direct users once.
  Cross-platform named runs apply the host roster to tests and canaries.
- Preview and execution use the same preparation. Preview writes no evidence.
  Pass the exact preview count for ordinary whole-graph launches and named
  launches over the routine limit. A later batch that needs approval stops
  if it exceeds the count in the invocation. The count is
  the files the caller asked for; the canary files the graph adds to accept an
  environment are counted apart, under a ceiling of their own equal to the limit.
- When the only difference from the accepted environment is Cairn's own runner
  files, committed at HEAD, the graph runs the canaries first and goes on with
  no flag. Any other difference stops, with every condition in one message.
  Resume validates its saved evidence and any original named file list.
- Python's runner (``languages/python/runner.py``) uses an argument list, the configured settings, a scrubbed
  environment and verified paths under the tests folder. A result is recorded
  only after a usable import report, complete collection and outcomes, and an
  unchanged acquisition. Ordinary runs use a private checkout of the committed
  inputs. Edits in the caller leave results for still-applicable tests intact.
  A deselected, absent or wholly skipped test is not a pass.
  The table's ``pythonpath`` folders go before the root on the child's
  ``PYTHONPATH``; its settings file may name only those folders or the root.
- A managed VM run gives each Python test launch its own verified temporary base
  and refuses a conflicting base before collection.
- The local run log records observed additional compiler inputs and the wrapper's
  compiler order. These observations do not change the run's verdict.
- The plug-in and imported code come from the configured checkout. A package-free
  run checks the controller and every worker, with each reported module confined
  to its own code folder. Missing evidence or another folder's path is refused.
- An invalid repository table exits before Git, store creation or any test.
- A guard-list edit needs a fresh result. A newer applicable failure still
  blocks an older pass, skip or disposition through concurrent publication
  in ordinary and native runs.
- While the tests run, an admitted ordinary run saves each general-batch file
  whose collected tests all passed, once the plug-in's origin, worker,
  environment and option evidence and the unchanged tree are checked, so a
  killed run keeps them. Failures, canaries and the resume recipe wait for
  the end of the run; a later failure of a saved file is recorded over it.
"""

import contextlib
import dataclasses
import io
import json
import os
import random
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from . import config as test_graph_config, environment, formats, keys as test_graph_keys, paths as test_graph_paths, select, status as test_graph_status, store as test_graph_store, trees
from ..languages import runner_for


_GIT_LOCATION_VARIABLES = (
    'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_COMMON_DIR',
)


def _refused_git(args):
    return subprocess.CompletedProcess(list(args), 1, b'', b'')


def _write_git(root, args):
    """Run one Git command that writes (``worktree add`` and ``remove``) with the Git ``git_read`` selects for ``root``.

    The program is the reader's (no ``git`` from a ``PATH`` entry inside the repository); none found gives a nonzero
    code. Git still reads the user's configuration (so LFS filters apply) and may not fetch, use a transport or honor
    replace refs.
    """
    snapshot = trees.git_snapshot(root)
    if snapshot is None:
        return _refused_git(args)
    env = {k: v for k, v in os.environ.items() if k not in _GIT_LOCATION_VARIABLES}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.run([snapshot.resolved, '-C', str(root), *args], capture_output=True, check=False, shell=False, env=env)
_PENDING_NAME = f'pending-{sys.platform}.json'
_PENDING_KEYS = {'id', 'tree', 'environment', 'phase', 'options', 'launched', 'whole', 'triggers', 'spot', 'wanted', 'seq',
                 'generation'}
_PENDING_OPTIONS = {'retry', 'spot', 'seed', 'workers'}
_SHOWN_STANDING = 10
_SHOWN_CHANGED = 5


def _launch_generation(board):
    """Return the saved graph's generation, or an empty string if nothing was recorded."""
    return board['generation'] if board['seq'] else ''


def _generation_refusal(launched, board):
    """Return why a run that launched on a graph with token ``launched`` may not publish to ``board``, or ''.

    The sequence check cannot see a graph that was deleted and rebuilt: its sequence may have climbed past the
    launch value. A different token is a different graph. A run launched on no stored graph (``launched`` is '')
    has nothing to compare.
    """
    if launched and board['generation'] != launched:
        return 'nothing recorded: the graph was replaced after launch; rerun'
    return ''


def _marks_apply(paths, config):
    """Return True when every path is owned by a runner that honors marks (an empty set counts)."""
    return all(environment.owner_marks(backend) for backend in {test_graph_paths.test_plugin(path, config) for path in paths}
               if backend is not None)


def _canary_plan(board, fingerprint, tree, *, config):
    """Return the canary parts of each selected runner whose scoped environment the graph has not accepted."""
    parts = []
    for backend in config.get('runPlugins', ()):
        scoped = test_graph_status.environment_scope(fingerprint, (backend,))
        if test_graph_status.is_admitted(board, scoped):
            continue
        accepted = [test_graph_status.environment_scope(entry, (backend,)) for entry in board['fingerprints']]
        if not accepted:
            parts += [(environment.mark_expr(config), environment.canary_files(tree, backend, config=config))]
            continue
        newest = max(accepted, key=lambda entry: entry['seq'])
        parts += environment.canary_parts(newest, scoped, tree, config=config, backend=backend)
    return parts


def _stamp_environment(board, fingerprint):
    """Accept this environment, or refresh its stamp, at the graph's current ``seq``.

    An accepted environment that is matched again keeps its place and takes the new stamp. Past
    ``_MAX_FINGERPRINTS`` the entry with the lowest stamp (the least recently used) is evicted.
    """
    entries = board['fingerprints']
    for entry in entries:
        if {key: entry.get(key) for key in test_graph_store.ENVIRONMENT_KEYS} == fingerprint:
            entry['seq'] = board['seq']
            break
    else:
        entries.append({**fingerprint, 'seq': board['seq']})
    while len(entries) > test_graph_store.MAX_FINGERPRINTS:
        victim = min(range(len(entries)), key=lambda index: (entries[index]['seq'], index))
        del entries[victim]


def _with_identities_of(config, fingerprint):
    """Return ``config`` holding the identities ``fingerprint`` records for the runners that keep theirs."""
    programs = environment.fingerprint_programs(fingerprint)
    found = {backend: programs.get(environment.runner_identity_key(backend)) for backend in config.get('runPlugins', ())
             if getattr(runner_for(backend), 'keeps_identity', False)}
    return {**config, 'identities': found}


def test_paths(root, tree, wanted=None, *, config):
    """Return the test files that may reach a runner: the listing in ``tree``, filtered.

    The list is built by going through ``tree`` (the current worktree listing)
    and never through the store. A path is kept only if it is a test file, has no
    ``::``, is printable, has no empty, ``.`` or ``..`` part, is in ``wanted``
    (when given), and, checked now, is a regular file under ``root`` whose own
    path and parent folders are neither a symlink nor a junction.

    Promises:
    - Return, sorted, the listed test paths that are regular files under ``root``
      with no link in the path, limited to ``wanted`` when given.
    - Leave out any path with an empty, ``.`` or ``..`` part.
    """
    paths = []
    for path in sorted(tree):
        if not environment.is_listed(path, config=config):
            continue
        parts = path.split('/')
        if any(part in ('', '.', '..') for part in parts) or (wanted is not None and path not in wanted):
            continue
        pathCurrent = Path(root).joinpath(*parts)
        if pathCurrent.is_file() and not test_graph_paths.file_service().path_has_link(pathCurrent, root=Path(root)):
            paths.append(path)
    return paths


def _tracked_tests(root, config):
    """Read regular, unconflicted test paths from the index without opening them."""
    git = trees.git_reader()
    listed = git.run_git(str(root), ('ls-files', '-z', '-s', '--', config['testsPrefix']),
                         timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not listed.ok:
        raise ValueError('the tracked test listing is unavailable')
    paths = set()
    for entry in listed.stdout.split(b'\0'):
        header, separator, path = entry.partition(b'\t')
        mode = header.partition(b' ')[0]
        stage = header.rpartition(b' ')[2]
        if separator and mode in (b'100644', b'100755') and stage == b'0':
            paths.add(os.fsdecode(path))
    return paths


def roster_module(root):
    """Return Cairn's roster module, or None when ``pyproject.toml`` has no ``test_graph_roster`` key.

    Any other value of the key that is not a table is refused. The module is imported only when the table is
    there, so a project without a roster never loads it.

    Promises:
    - Return the roster module when ``pyproject.toml`` has a ``test_graph_roster`` table, importing it only then;
      return None when the key is absent.
    - Raise ``ValueError`` when the key holds something other than a table.
    """
    parsed = test_graph_config.read_pyproject(root)
    tool = parsed.get('tool') if parsed is not None else None
    if not isinstance(tool, dict) or 'test_graph_roster' not in tool:
        return None
    if not isinstance(tool['test_graph_roster'], dict):
        raise ValueError('the test roster in pyproject.toml is not a table')
    from . import roster as test_graph_roster
    return test_graph_roster


def platform_files(root):
    """Read Cairn's existing test-file roster for this host.

    Promises:
    - Return the roster's test files for this host (mac, linux or windows).
    - Raise ``ValueError`` on another platform, when the project has no roster, or when the roster gives no files.
    """
    host = {'darwin': 'mac', 'linux': 'linux', 'win32': 'windows'}.get(sys.platform)
    if host is None:
        raise ValueError('cross-platform graph checks require macOS, Linux or Windows')
    roster = roster_module(root)
    if roster is None:
        raise ValueError('this check requires Cairn’s test roster')
    files = roster.files_for_host(root, host)
    if not files:
        raise ValueError('the cross-platform test roster could not be read')
    return files


def host_roster(root):
    """This host's roster files, or None when there is no roster or the host is not mac, linux or windows.

    Plain ``run`` and ``status`` leave out every test file not flagged for this host.

    Promises:
    - Return this host's roster files, or None when the project has no roster or the platform is not macOS, Linux or
      Windows.
    """
    if roster_module(root) is None or sys.platform not in ('darwin', 'linux', 'win32'):
        return None
    return platform_files(root)


def release_only_files(root):
    """Return the roster's release-only test files.

    Promises:
    - Return the roster's release-only paths, or an empty set when the project has no roster.
    """
    roster = roster_module(root)
    return frozenset() if roster is None else roster.release_only_paths(root)


def launch_plugin(backend, root, paths, workers=None, mark=None, *, config, fingerprint=None, guard_globs=None, **options):
    """Launch a registered framework with its own execution and evidence transport.

    Promises:
    - Return ``(status, raw)`` from the runner of ``backend`` for ``paths``.
    - For a runner that reports its runtime, pass the approved identity from ``fingerprint`` and raise
      ``ValueError`` when the reported runtime does not match it.
    - Pass the graph's resolved guard matches to a runner that requests them.
    """
    runner = runner_for(backend)
    if getattr(runner, 'uses_guard_globs', False):
        options['guard_globs'] = guard_globs
    if runner.reports_runtime and fingerprint is not None:  # a runner that reports live checks its runtime against this first
        options['approved'] = environment.fingerprint_programs(fingerprint).get(environment.runner_identity_key(backend))
    status, raw = runner.run(root, paths, config=config, workers=workers, mark=mark, **options)
    if runner.reports_runtime:
        note_launch()
        if (fingerprint is not None and environment.fingerprint_programs(fingerprint).get(environment.runner_identity_key(backend))
                != environment.core_binding(raw['runtime'])):
            raise ValueError('the runner runtime did not match the approved launch environment')
        if 'build' in raw or raw.get('additional_inputs'):
            _note_compiled_run(backend, raw)
    return status, raw


def fold_plugin(backend, root, paths, status, raw, workers=None, mark=None, *, config, **options):
    """Build the same per-file merge rows from each plugin's verified report.

    Promises:
    - Return the runner's own per-file merge rows for a verified report, as its ``fold`` gives them.
    """
    return runner_for(backend).fold(root, paths, status, raw, config=config, workers=workers, mark=mark, **options)


def _unverified_inputs(paths, keys, config):
    """Find explicit reader refusals on any backend and other unverified native inputs."""
    unverified = set()
    for path in paths:
        key = keys.get(path, {})
        if 'plugin:reader:' + path in key:
            unverified.add(path)
        elif (backend := test_graph_paths.test_plugin(path, config)) is not None and runner_for(backend).reports_runtime:
            if not key or test_graph_keys.key_mismatch(key, key):
                unverified.add(path)
    return unverified


def _print_invalid_guards(paths, files, err):
    for path in sorted(paths):
        info = files.get(path, {})
        if info.get('invalid_guard'):
            print(f"{test_graph_paths.display(path)}: {info['reason']}", file=err)


def run_command(root, out, err, *, config, named, candidate):
    """Run named release files in the release launch and record their ordinary results; return the exit status.

    ``run --release`` calls this for the host's stale release-only files. The worktree is read once before
    any start; a read after each start must give the same ids or nothing is recorded. In an environment the
    graph has not accepted, the canary parts run first (``_canary_plan``), as in an ordinary run; a part that
    does not pass records its results, accepts nothing and exits 4. A failed file starts no neighbor. Status 0:
    every started file passed or skipped; 1: one failed; 4: nothing was recorded.

    Promises:
    - Recheck the candidate checkout and release environment around each launch and before recording.
    - Restrict the run to required release files within the candidate batch limit.
    - Record ordinary results only, through the graph writer; refuse to record when the checkout,
      the release environment or the graph changed.
    """
    pathStore = test_graph_store.find_store(root)
    if pathStore is None:
        print('nothing recorded: no usable store for this repository', file=err)
        return 4
    try:
        test_graph_store.translate_stored_graph(pathStore, config=config, err=err)
        board = test_graph_store.read_board(pathStore, config=config, refuse_newer=True)
    except test_graph_store.StoredBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return 4
    tree, ids = trees.read_worktree(root, config, err)  # every root, once: this is the tree recorded
    try:
        tracked = _tracked_tests(root, config)
    except (OSError, ValueError):
        print('nothing recorded: the tracked test listing is unavailable', file=err)
        return 4
    chosenFiles = set(test_paths(root, tree, tracked & set(named), config=config))
    if not named or len(chosenFiles) != len(named):
        print('nothing recorded: the release run requires unique tracked, regular test files under the tests root',
              file=err)
        return 4
    if not chosenFiles <= candidate.files or len(chosenFiles) > candidate.batch_limit:
        print('nothing recorded: choose a bounded batch of required release files', file=err)
        return 4
    config = release_config(candidate, config, chosenFiles)
    fingerprint = release_fingerprint(root, config)
    origin = candidate.origin(fingerprint)
    accepted = test_graph_status.is_admitted(board, fingerprint)
    name = test_graph_paths.display(Path(root).name)[:200]
    candidate.verify()
    selections = {}
    report = test_graph_status.board_report(board, tree, ids, config=config, cache=selections)  # one report drives the run and its misses
    _print_invalid_guards(chosenFiles, report['files'], err)
    keys = report['keys']
    if unverified := _unverified_inputs(chosenFiles, keys, config):
        print(f'nothing recorded: unverified inputs for {test_graph_paths.display(min(unverified))}', file=err)
        return 4
    commit = trees.verify_revision(root, 'HEAD') or ''
    results, cutoffs = {}, {}
    general = environment.mark_expr(config)

    def unchanged():
        candidate.verify()
        return candidate.origin(release_fingerprint(root, config)) == origin

    def start(paths, markExpr):
        """One start and its fold: ``(status, folded results or None, why)``. Nothing is recorded here."""
        try:
            eligible = test_paths(root, tree, _tracked_tests(root, config) & set(paths), config=config)
        except (OSError, ValueError):
            return 4, None, 'the tracked test listing is unavailable at launch'
        if eligible != paths:
            return 4, None, 'test tracking or path eligibility changed before launch'
        candidate.verify()
        latest = test_graph_store.read_board(pathStore, config=config, refuse_newer=True)
        cutoffs.update(dict.fromkeys(paths, latest['seq']))
        code, folded = 0, {}
        for backend, files in environment.plugin_batches(paths, config).items():
            try:
                status, found = launch_plugin(backend, root, files, None, markExpr, config=config,
                                               fingerprint=fingerprint, release=True, guard_globs=report['guard_globs'])
            except (OSError, ValueError, RuntimeError) as error:
                return 4, None, str(error)
            batch, why = fold_plugin(backend, root, files, status, found, None, markExpr, config=config, release=True)
            if batch is None:
                return status, None, why
            code = max(status, code)
            folded.update(batch)
            after = trees.read_worktree(root, config, io.StringIO())[1]
            changed = sorted(path for path in {*ids, *after} if ids.get(path) != after.get(path))
            if changed:
                shown = ', '.join(test_graph_paths.display(path) for path in changed[:_SHOWN_CHANGED])
                more = f' and {len(changed) - _SHOWN_CHANGED} more' if len(changed) > _SHOWN_CHANGED else ''
                return code, None, f'the worktree changed during the run: {shown}{more}'
            candidate.verify()
        return code, folded, ''

    def record(stamp):
        """Write the code blobs, then the graph with this run's results; True if the graph was written."""
        if not unchanged():
            print('nothing recorded: the release environment changed during execution', file=err)
            return False
        pathMade = test_graph_store.find_store(root, create=True)
        if pathMade is None:
            print('nothing recorded: no usable store for this repository', file=err)
            return False
        left = sorted(path for path in ids if not test_graph_store.valid_path(path, config=config))
        if left:  # a path the store refuses reads as added next time, so the tests that name it are always selected
            shown = ', '.join(test_graph_paths.display(path)[:100] for path in left[:_SHOWN_CHANGED])
            more = f' and {len(left) - _SHOWN_CHANGED} more' if len(left) > _SHOWN_CHANGED else ''
            print(f'not stored (the store refuses the name): {shown}{more}', file=err)
        misses = test_graph_status.find_misses(report, tree, ids, results, name, config=config)

        def change(fresh):
            why = _generation_refusal(_launch_generation(board), fresh)
            if why:
                print(why, file=err)
                return False
            if not unchanged():
                raise ValueError('the release environment changed before storing results')
            current = test_graph_status.board_report(fresh, tree, ids, config=config, cache=selections)['files']
            for path, result in list(results.items()):
                if result['outcome'] not in ('pass', 'skip'):
                    continue
                reason = _positive_block_reason(current[path], cutoffs[path], fresh['seq'])
                if reason:
                    del results[path]
                    print(f'{reason}: {test_graph_paths.display(path)}', file=err)
            misses[:] = [miss for miss in misses if miss['path'] in results]
            test_graph_status.print_misses(misses, out)
            test_graph_store.merge_run(fresh, keys, commit, results, name, misses)
            if stamp:
                _stamp_environment(fresh, fingerprint)
        return test_graph_store.write_board(pathMade, change, err, config=config)

    canaryPassed = False
    if not accepted:
        canaryFiles = candidate.files if candidate.host in ('linux', 'windows') else None
        queue = _canary_plan(board, fingerprint, tree, config=config)
        index = 0
        while index < len(queue):
            markExpr, wantedPart = queue[index]
            index += 1
            marked = markExpr != general
            marksApply = _marks_apply(wantedPart, config)
            wantedPart = wantedPart & tracked
            if canaryFiles is not None:
                wantedPart = wantedPart & canaryFiles
            paths = test_paths(root, tree, wantedPart, config=config)
            if not paths and canaryFiles is not None and not marked and marksApply:
                # A Mac-only canary cannot run here. Check one requested file from this host.
                choices = {path for path in chosenFiles if _marks_apply((path,), config)}
                if choices:
                    paths = test_paths(root, tree, {min(choices)}, config=config)
            if not paths and not (marked and canaryFiles is not None):
                print('environment not accepted: no tracked, regular test file for a required canary', file=err)
                return 4
            if paths:
                code, folded, why = start(paths, markExpr)
            else:
                code, folded, why = 5, None, 'no test file for this canary part'
            if code == 5 and marked:
                if not any(expr == general and _marks_apply(part, config) for expr, part in queue):
                    queue.append((general, environment.marking_canary_files(tree, config=config)))
                continue
            if folded is None:
                print(f'nothing recorded: {why}', file=err)
                return 4
            # A marked part ran only the tests carrying its marker: only a failure of it is a result.
            kept = {path: result for path, result in folded.items() if result['outcome'] == 'fail'} if marked else folded
            results.update(kept)
            failedPaths = [path for path, result in kept.items() if result['outcome'] == 'fail']
            if code == 0 and not failedPaths and any(result['outcome'] == 'pass' for result in folded.values()):
                continue
            part = 'G' if markExpr == general else markExpr
            if not record(False):
                return 4
            print(f'environment not accepted: canary part {part} did not pass; its results are recorded',
                  file=err)
            return 4
        canaryPassed = True
    batch = test_paths(root, tree, chosenFiles, config=config)
    if len(batch) < len(chosenFiles):
        print(f'not started: {len(chosenFiles) - len(batch)} file(s) failed the path checks', file=err)
        return 4
    code, folded, why = start(batch, general)
    if folded is None:
        print(f'nothing recorded: {why}', file=err)
        return 4
    results.update(folded)
    if not record(accepted or canaryPassed):
        return 4
    if not unchanged():
        print('nothing recorded: the release environment changed before completion', file=err)
        return 4
    outcomes = [result['outcome'] for result in results.values()]
    failedFiles = sorted(path for path, result in results.items() if result['outcome'] == 'fail')
    print(f"ran {len(results)} test file(s): {outcomes.count('pass')} passed, "
          f"{outcomes.count('skip')} skipped, {len(failedFiles)} failed", file=out)
    for path in failedFiles:
        print(f'  failed: {test_graph_paths.display(path)}', file=out)
    if canaryPassed:
        print('environment accepted', file=out)
    return 1 if failedFiles else 0


def _ordinary_roster(tree, config, named):
    roster = {path for path in tree if environment.is_listed(path, config=config)}
    release_only = config.get('ordinaryReleaseOnly', frozenset())
    platform = config.get('ordinaryPlatform')
    if platform is not None:
        roster = roster & platform
    allowed = set() if config.get('ordinaryStrict') else set(named or ())
    return roster - (release_only - allowed) - config.get('ordinaryLeftOut', frozenset())


def _ordinary_paths(root, tree, config, named):
    roster = _ordinary_roster(tree, config, named)
    wanted = {path for path in roster & _tracked_tests(root, config) if test_graph_store.valid_path(path, config=config)}
    return set(test_paths(root, tree, wanted, config=config))


def _named_paths(root, tree, names, *, config):
    """Check the original tracked file list before applying host exclusions."""
    if (not names or len(names) != len(set(names)) or len(names) > test_graph_store.MAX_PATHS
            or any(not test_graph_store.valid_path(path, config=config) for path in names)):
        raise ValueError('--files requires unique repository-relative test files')
    if set(names) != set(test_paths(root, tree, _tracked_tests(root, config) & set(names), config=config)):
        raise ValueError('--files requires tracked, regular test files under the tests root')
    return tuple(sorted(names))


def _valid_pending(pending, seq, *, config, generation, namedAllowed=True):
    """Return True for a resume recipe made on the graph with this ``generation`` token (a recipe without one, or with another, is not)."""
    keys = (_PENDING_KEYS, _PENDING_KEYS | {'named'}) if namedAllowed else (_PENDING_KEYS,)
    if not (isinstance(pending, dict) and set(pending) in keys
            and all(isinstance(pending[key], str) and test_graph_store.SNAPSHOT_NAME.fullmatch(pending[key])
                    for key in ('id', 'tree', 'environment'))
            and pending['phase'] in ('selection', 'spread') and pending.get('generation') == generation
            and test_graph_store.is_count(pending['seq']) and 0 < pending['seq'] <= seq):
        return False
    options = pending['options']
    if not (isinstance(options, dict) and set(options) == _PENDING_OPTIONS and isinstance(options['retry'], bool)
            and (options['workers'] is None or test_graph_store.is_count(options['workers']) and 1 <= options['workers'] <= 64)
            and (options['spot'] is None and options['seed'] is None or
                 test_graph_store.is_count(options['spot']) and 1 <= options['spot'] <= test_graph_store.MAX_SPOT
                 and test_graph_store.is_count(options['seed']) and options['seed'] < test_graph_store.MAX_SEED)):
        return False
    for key in ('launched', 'whole', 'spot', 'wanted'):
        paths = pending[key]
        if not (isinstance(paths, dict) and len(paths) <= test_graph_store.MAX_PATHS
                and all(test_graph_store.valid_path(path, ('',), config=config) and isinstance(blobId, str)
                        and test_graph_store.BLOB_ID.fullmatch(blobId) for path, blobId in paths.items())):
            return False
    if 'named' in pending:
        named = pending['named']
        if (not isinstance(named, list) or not 0 < len(named) <= test_graph_store.MAX_PATHS
                or not all(test_graph_store.valid_path(path, ('',), config=config) and ':' not in path for path in named)
                or named != sorted(set(named)) or options['spot'] is not None
                or any(not pending[key].keys() <= set(named) for key in ('launched', 'whole', 'wanted'))):
            return False
    if (not pending['whole'].items() <= pending['launched'].items()
            or len(pending['spot']) > (options['spot'] or 0)):
        return False
    triggers = pending['triggers']
    outcomes = ('fail',) if pending['phase'] == 'spread' else ('pass', 'skip')
    if not isinstance(triggers, dict) or not triggers or len(triggers) > test_graph_store.MAX_PATHS:
        return False
    for path, trigger in triggers.items():
        if not (isinstance(trigger, dict) and set(trigger) == {'blob', 'outcome', 'seq'}
                and isinstance(trigger['blob'], str) and pending['launched'].get(path) == trigger['blob']
                and trigger['outcome'] in outcomes and test_graph_store.is_count(trigger['seq'])
                and 0 < trigger['seq'] <= pending['seq']):
            return False
    return pending['id'] == environment.binding({key: value for key, value in pending.items() if key != 'id'})


def _read_recipe(store, board, config):
    """Admit a compatible recipe as data, tied to a validated graph sequence."""
    recipe = test_graph_store.read_json(store / _PENDING_NAME, test_graph_store.BOARD_LIMIT) if test_graph_store.store_is_plain(store) else None
    try:
        if _valid_pending(recipe, board['seq'], config=config, generation=board['generation']):
            return recipe
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _write_recipe(store, recipe):
    """Replace a recipe while the graph writer lock is held."""
    target = store / _PENDING_NAME
    if not test_graph_store.store_is_plain(store) or not test_graph_store.is_plain(target, store):
        raise OSError('the resume recipe path is not plain')
    if recipe is None:
        target.unlink(missing_ok=True)
        return
    data = json.dumps(recipe, sort_keys=True, allow_nan=False).encode('utf-8')
    if len(data) > test_graph_store.BOARD_LIMIT:
        raise OSError('the resume recipe exceeds the store limit')
    def check():
        if not test_graph_store.store_is_plain(store) or not test_graph_store.is_plain(target, store):
            raise OSError('the resume recipe path changed')

    test_graph_paths.file_service().write_replacing(target, data, mode=0o600, before_replace=check)


@dataclasses.dataclass
class RunBatch:
    label: str
    mark: str
    paths: list
    wanted: dict


@dataclasses.dataclass
class RunPreparation:
    store: Path
    board: dict
    tree: dict
    ids: dict
    fingerprint: dict
    report: dict
    applicable: set
    admitted: bool
    options: dict
    spotPaths: set
    wanted: dict
    canaries: list
    initial: list
    pending: dict | None
    named: tuple | None = None
    saved: dict | None = None
    selections: dict = dataclasses.field(default_factory=dict)  # board_report's selector answers for this tree
    config: dict = dataclasses.field(default_factory=dict)  # with ordinaryLeftOut; every later call uses it
    notice: str = ''  # why the run stops until --new-environment, or ''
    added: set = dataclasses.field(default_factory=set)  # canary files the graph added; counted apart from the caller's


def _refresh_selection(files, options, spotPaths=None):
    """Pick regular refresh paths and give each path its reason."""
    wanted = {
        path: (info['reason'] if info['state'] == 'stale' else f"retry: {info['state']}")
        for path, info in files.items()
        if info['state'] == 'stale' or options['retry'] and info['state'] in ('failed', 'skipped')
    }
    if spotPaths is None:
        spotPaths = set()
        if options['spot'] is not None:
            greens = sorted(path for path, info in files.items() if info['state'] == 'green')
            spotPaths.update(random.Random(options['seed']).sample(greens, min(options['spot'], len(greens))))
    wanted.update(dict.fromkeys(spotPaths, 'spot check'))
    return wanted, spotPaths


def _recipe_matches(pending, ids, applicable, files, fingerprint):
    if pending['tree'] != environment.binding(ids) or pending['environment'] != environment.binding(fingerprint):
        return False
    if 'named' in pending:
        applicable = applicable.intersection(pending['named'])
    if any(path not in applicable or ids.get(path) != blobId
           for key in ('launched', 'whole', 'spot', 'wanted') for path, blobId in pending[key].items()):
        return False
    for path, evidence in pending['triggers'].items():
        info = files[path]
        state = {'pass': 'green', 'fail': 'failed', 'skip': 'skipped'}[evidence['outcome']]
        if info['state'] != state or info['record']['seq'] != evidence['seq']:
            return False
    return True


def _spread_batch(tree, failed, whole, applicable, general, config):
    wanted = dict.fromkeys(select.failure_spread(tree, failed, config), 'failure spread')
    paths = sorted((set(wanted) - whole) & applicable)
    return RunBatch('failure spread', general, paths, wanted)


def _selection_batch(wanted, whole, applicable, general, label='refresh'):
    wanted = {path: reason for path, reason in wanted.items() if path not in whole}
    return RunBatch(label, general, sorted(set(wanted) & applicable), wanted)


def _canary_batch(label, mark, paths, applicable, roster, named, config):
    """Return the batch of canary ``paths`` this host can run, whether or not the caller named them.

    Only the stand-in for a canary this host leaves out (one requested file) comes from the caller's ``named`` list.
    """
    if paths and not _marks_apply(paths, config):
        return RunBatch(label, mark, sorted(paths & roster & applicable), dict.fromkeys(paths, label))
    paths = paths & roster
    if not paths and mark == environment.mark_expr(config) and (
            config.get('ordinaryPlatform') is not None or config.get('ordinaryLeftOut')):
        scoped = applicable if named is None else applicable.intersection(named)
        scoped = {path for path in scoped if _marks_apply((path,), config)}
        if scoped:
            paths = {min(scoped)}
    return RunBatch(label, mark, sorted(paths & applicable), dict.fromkeys(paths, label))


_ENVIRONMENT_LABELS = {'deps': 'declared dependencies', 'python': 'Python version',
                       'programs': 'programs on PATH',
                       'config': 'graph settings or installed packages'}


def _program_change_labels(accepted, current):
    old = environment.fingerprint_programs(accepted)
    new = environment.fingerprint_programs(current)
    missing = object()
    names = sorted(name for name in old.keys() | new.keys()
                   if old.get(name, missing) != new.get(name, missing))
    labels = []
    for name in names:
        if name.startswith('@runner:'):
            runner = test_graph_paths.display(name.removeprefix('@runner:'))
            labels.append(f'the {runner} runner (its installed program, settings or packages)')
        elif name.startswith('@files:'):
            runner = test_graph_paths.display(name.removeprefix('@files:'))
            labels.append(f"Cairn's {runner} runner files")
        else:
            labels.append(_ENVIRONMENT_LABELS['programs'])
    return list(dict.fromkeys(labels)) or [_ENVIRONMENT_LABELS['programs']]


def _environment_change_notice(board, fingerprint):
    """Say what differs from the newest accepted environment and how to go on."""
    newest = max(board['fingerprints'], key=lambda entry: entry['seq'])
    changed = []
    for key in test_graph_store.ENVIRONMENT_KEYS:
        if newest.get(key) != fingerprint.get(key):
            if key == 'programs':
                changed.extend(_program_change_labels(newest, fingerprint))
                continue
            label = _ENVIRONMENT_LABELS[key]
            if key == 'python':
                label += f" ({fingerprint.get('python')} here, {newest.get('python')} accepted)"
            changed.append(label)
    running = f'{sys.executable} ({sys.version.split()[0]})'
    return ('stopped: this environment differs from the one the graph last accepted: '
            + '; '.join(changed or ['an older record'])
            + f'.\n  running: {test_graph_paths.display(running)}'
            + '\n  Nothing was run. If the change is intended, run again with --new-environment.')


def _runner_files_committed(root, config, commit):
    """Return True when the graph's runner files under the tool folder have the bytes of ``commit``.

    Promises:
    - Return True only when Git reports no difference from ``commit`` under the graph's folder in the tool folder.
    - Return False when that cannot be checked.
    """
    folder = '/'.join(part for part in (config['toolFolder'], '_test_graph') if part)
    try:
        commit = commit or trees.verify_revision(root, 'HEAD')
        git = trees.git_reader()
        diffed = git.run_git(
            str(root), ('diff', '--ignore-cr-at-eol', '--no-renames', '--name-only', '-z', commit, '--', folder),
            executable=trees.git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    except (OSError, RuntimeError, ValueError):
        return False
    return bool(diffed.ok and not diffed.stdout.strip(b'\0'))


def _stop_message(plan, launches, limit):
    """Return every reason the run stops, at once: the environment change, the canaries, the count and any approval."""
    added = launches & plan.added
    lines = [plan.notice]
    if added:
        lines.append(f'  With --new-environment the graph first runs {len(added)} canary (environment-check) file(s) '
                     f'it adds itself, counted apart from your {len(launches - added)}; none is a file to list.')
    reason = _scope_refusal(plan, launches, limit, None)
    if reason:
        lines.append(f'  Approval: {reason}')
    return '\n'.join(lines)


def _launch_refusal(root, config, workers):
    """Return the first reason a selected runner refuses this launch, or ''."""
    for backend in config.get('runPlugins', ()):
        hook = getattr(runner_for(backend), 'launch_refusal', None)
        why = hook(root, config=config, workers=workers) if hook is not None else ''
        if why:
            return why
    return ''


def _prepare_run(root, full, options, resume, out, err, config, *, named=None, preview=False, commit=None):
    """Use one read-only plan for previews and launches, for the requested files."""
    pathStore = test_graph_store.find_store(root)
    if pathStore is None:
        print('nothing recorded: no usable store for this repository', file=err)
        return None, 4
    pluginInputs = trees.read_worktree(root, config, err, commit=commit)
    config = test_graph_status.with_skip_mark_leftout(pluginInputs[0], config)
    eligible = _ordinary_paths(root, pluginInputs[0], config, named)
    config = environment.scope_plugins(config, eligible if named is None else eligible.intersection(named))
    why = '' if preview else _launch_refusal(root, config, options['workers'])  # before the store is converted
    if why:
        print(f'nothing recorded: {why}', file=err)
        return None, 4
    try:
        if not preview:
            test_graph_store.translate_stored_graph(pathStore, config=config, err=err)
        board = test_graph_store.read_board(pathStore, config=config, refuse_newer=True)
    except test_graph_store.StoredBoardError as error:
        print(f'nothing recorded: {error}', file=err)
        return None, 4
    if named is None:
        status = environment.environment_gate(board, full, err)
        if status is not None:
            return None, status
    if preview:
        config = environment.with_rechecked_identities(root, config, board)  # a preview starts no program and writes nothing
        why = _launch_refusal(root, config, options['workers'])
        if why:
            print(f'nothing recorded: {why}', file=err)
            return None, 4
    try:
        fingerprint = environment.environment_fingerprint(root, config=config)
        config = _with_identities_of(config, fingerprint)
    except (ValueError, OSError, RuntimeError) as error:
        print(f'environment not accepted: {test_graph_paths.display(str(error))}', file=err)
        return None, 4
    admitted = test_graph_status.is_admitted(board, fingerprint)
    notice = ''
    if (not admitted and not full and board['fingerprints'] and not config.get('ordinaryNewEnvironment')
            and not (preview and None in config.get('identities', {}).values())
            # A committed edit to only Cairn's runner files is accepted here, behind the canaries, with no flag.
            and not (test_graph_status.is_admitted(board, fingerprint, ignore_runner_files=True)
                     and _runner_files_committed(root, config, commit))):
        notice = _environment_change_notice(board, fingerprint)
        if resume:
            print(notice, file=err)
            return None, 3
    tree, ids = pluginInputs
    # A preview follows the working tree. A real run must not omit a committed
    # test just because a local edit points it at a different host.
    excluded = config['ordinaryLeftOut']
    if named is not None:
        excluded = excluded.intersection(named)
    if commit and excluded:
        entries = trees.list_revision(root, commit)
        changed = {path: entries[path][0] for path in excluded
                   if path in entries and entries[path][0] != ids.get(path)}
        if changed:
            blobs = trees.read_local_blobs(root, changed.values())
            saved = {path: blobs[oid] for path, oid in changed.items() if blobs.get(oid) is not None}
            prior = test_graph_status.with_skip_mark_leftout(saved, config)['ordinaryLeftOut']
            for path in sorted(changed.keys() - prior):
                print(f'nothing recorded: commit the host change in {test_graph_paths.display(path)} first', file=err)
                return None, 4
    eligible = _ordinary_paths(root, tree, config, named)
    applicable = eligible
    selections = {}
    report = test_graph_status.board_report(board, tree, ids, config=config, cache=selections)
    files = report['files']
    roster = _ordinary_roster(tree, config, named)
    if named is not None:
        try:
            named = _named_paths(root, tree, named, config=config)
        except (ValueError, OSError) as error:
            print(f'nothing recorded: {test_graph_paths.display(str(error))}', file=err)
            return None, 4
        applicable = applicable.intersection(named)
        deselected = set(named) - applicable
        masked = deselected & config.get('ordinaryLeftOut', frozenset())
        if deselected - masked:
            print(f'{len(deselected - masked)} test file(s) deselected by the host roster', file=out)
        if masked:
            print(f"{len(masked)} test file(s) deselected by this platform's skip mark", file=out)
    _print_invalid_guards(applicable, files, err)
    saved = _read_recipe(pathStore, board, config)
    pending = saved if resume else None
    if resume:
        savedNames = (pending or {}).get('named')
        if ((savedNames is not None and named is None)
                or named is not None and savedNames != list(named)):
            print('named resume requires the original list and its saved recipe; start a fresh run --files', file=err)
            return None, 4
        if pending is not None:
            options = dict(pending['options'])
            if options['workers'] is not None:
                why = _launch_refusal(root, config, options['workers'])
                if why:
                    print(f'nothing recorded: {why}', file=err)
                    return None, 4
        if not (pending and admitted and _recipe_matches(pending, ids, applicable, files, fingerprint)):
            if named is not None:
                print('named resume inputs changed; start a fresh run --files', file=err)
                return None, 4
            print('pending run has changed; planning a fresh refresh' if pending else
                  'no pending run; planning a fresh refresh', file=out)
            pending = None
    if options['spot'] is not None and options['seed'] is None:
        options = dict(options, seed=random.SystemRandom().randrange(test_graph_store.MAX_SEED))

    general = environment.mark_expr(config)
    canaries = []
    if full:
        wanted, spotPaths = dict.fromkeys(applicable, 'full run'), set()
        initial = [_selection_batch(wanted, set(), applicable, general, 'full')]
    elif pending:
        whole = set(pending['whole'])
        # A later comparable result may already cover a path owed by this recipe.
        whole.update(path for path in applicable if files[path]['record'] is not None
                     and files[path]['record']['seq'] > pending['seq'])
        if pending['phase'] == 'spread':
            wanted, spotPaths = {}, set()
            initial = [_spread_batch(tree, pending['triggers'], whole, applicable, general, config)]
        else:
            wanted, spotPaths = _refresh_selection({path: files[path] for path in applicable}, options, set(pending['spot']))
            wanted.update({path: 'standing skip after marked canary' for path, evidence in pending['triggers'].items()
                           if evidence['outcome'] == 'skip'})
            wanted = {path: reason for path, reason in wanted.items() if path in pending['wanted']}
            initial = [_selection_batch(wanted, whole, applicable, general, 'resumed refresh')]
    else:
        considered = {path: files[path] for path in applicable}
        wanted, spotPaths = _refresh_selection(considered, options)
        if not admitted and (named is None or applicable):
            for mark, paths in _canary_plan(board, fingerprint, tree, config=config):
                label = 'general canary' if mark == general else f'marked canary ({mark})'
                canaries.append(_canary_batch(label, mark, paths, eligible, roster, named, config))  # the graph adds them
        whole = {path for batch in canaries if batch.mark == general for path in batch.paths}
        initial = [*canaries, _selection_batch(wanted, whole, applicable, general)]
    added = {path for batch in canaries for path in batch.paths} - set(named or ())
    return RunPreparation(pathStore, board, tree, ids, fingerprint, report, eligible,
                          admitted, options, spotPaths, wanted, canaries, initial, pending, named, saved,
                          selections, config, notice, added), 0


def _prior_launches(plan):
    return set(plan.pending['launched']) if plan.pending else set()


def _whole_graph(plan, launches):
    return bool(plan.applicable) and plan.applicable <= launches


def _approval_count(plan, launches, limit):
    """Return the flag's file count, including added canaries only when they alone exceed the limit."""
    added = launches & plan.added
    return len(launches) if len(added) > limit else len(launches - added)


def _needs_approval(plan, launches, limit):
    return _approval_count(plan, launches, limit) > limit


def _scope_approval_step(plan, launches, limit):
    approval = f'--maintainer-approved {_approval_count(plan, launches, limit)}'
    if plan.named:
        return f'use {approval} with the same --files list'
    if _whole_graph(plan, launches):
        return f'use {approval}'
    return (f'add --files <the paths listed below> {approval} to the same command. '
            'Remove --spot, --seed or --resume if present')


def _scope_refusal(plan, launches, limit, approved, *, exact=True):
    """Return why ``launches`` may not start, or ''.

    ``approved`` is the ``--maintainer-approved`` count, or None. At the start (``exact``) a stated count
    must equal the run's count; a later batch (spread, fallback) may not take a run that needs approval
    past it.
    """
    count = _approval_count(plan, launches, limit)
    whole_graph = _whole_graph(plan, launches)
    guidance = f'Check the files and count with --preview, then {_scope_approval_step(plan, launches, limit)}.'
    if whole_graph:
        guidance = f'Run the whole graph only when the Maintainer calls for it. {guidance}'
    if count > limit:
        guidance = ('Get direct Maintainer approval to exceed the routine limit for this work on this host. '
                    'Reuse existing approval if it covers the files and host. ' + guidance)
    if approved is not None and exact and approved != count:
        return f'--maintainer-approved {approved} does not match this run of {count} test files. {guidance}'
    if approved is not None and not exact and count > approved and _needs_approval(plan, launches, limit):
        return f'this run would grow to {count} test files, past --maintainer-approved {approved}. {guidance}'
    if count > limit and not (approved is not None and (plan.named or whole_graph)):
        return f'{count} test files exceed the routine limit of {limit}{_added_note(plan, launches)}. {guidance}'
    return ''


def _added_note(plan, launches):
    added = launches & plan.added
    return f' ({len(added)} of them are environment-check files the graph adds, counted apart)' if added else ''


def _print_scope_refusal(plan, launches, limit, approved, out, *, exact=True):
    reason = _scope_refusal(plan, launches, limit, approved, exact=exact)
    if reason:
        print(f'refused before launch: {reason}', file=out)
        print(f'  host: {sys.platform}', file=out)
        for path in sorted(launches):
            print(f'  {test_graph_paths.display(path)}{"  (canary added by the graph)" if path in plan.added else ""}',
                  file=out)
    return bool(reason)


def _print_preview(plan, approved, out, config, limit):
    files = plan.report['files']
    initial = {path for batch in plan.initial for path in batch.paths}
    counted = initial | _prior_launches(plan)
    print(f'preview: {len(initial)} initial test file(s) of {len(plan.applicable)} applicable', file=out)
    added = initial & plan.added
    if added:
        print(f'  {len(added)} of them are canary (environment-check) files the graph adds; '
              f'they are counted apart from the {len(initial - added)} you asked for', file=out)
    if plan.pending:
        print(f"resume: {plan.pending['phase']}; {len(counted)} file(s) including earlier launches", file=out)
    if _needs_approval(plan, counted, limit):
        count = _approval_count(plan, counted, limit)
        if plan.named or _whole_graph(plan, counted):
            print(f'initial launches require --maintainer-approved {count}: '
                  f'{count} test files on {sys.platform}', file=out)
        else:
            print(f'preview count for initial launches is {count} test files on {sys.platform}. '
                  f'To launch them, {_scope_approval_step(plan, counted, limit)}.', file=out)
    _print_scope_refusal(plan, counted, limit, approved, out)
    for batch in plan.initial:
        print(f'  {batch.label}: {len(batch.paths)} file(s)', file=out)
        for path in batch.paths:
            entry = plan.board['files'].get(path, {})
            latest = max((record for records in entry.values() for record in records),
                         key=lambda record: record['seq'], default=None)
            duration = f"; prior {latest['seconds']:.3g}s" if latest is not None else ''
            print(f'    {test_graph_paths.display(path)}  {batch.wanted[path]}{duration}', file=out)
        refused = len(set(batch.wanted) - set(batch.paths))
        if refused:
            if batch in plan.canaries:
                _print_missing_canary(batch, out)
            else:
                print(f'    {refused} file(s) failed the path checks', file=out)
    if any(batch.label.startswith('marked canary') for batch in plan.canaries):
        print('conditional: general canary fallback after verified empty marked collection; '
              'standing skips may join the refresh after admission', file=out)
        if not any(
                batch.mark == environment.mark_expr(config) and _marks_apply(batch.wanted, config)
                for batch in plan.canaries):
            fallback = _canary_batch('conditional general canary', environment.mark_expr(plan.config),
                                     environment.marking_canary_files(plan.tree, config=plan.config), plan.applicable,
                                     _ordinary_roster(plan.tree, plan.config, plan.named), plan.named, plan.config)
            _print_missing_canary(fallback, out)
    if not (plan.initial[0].label == 'full' or plan.pending and plan.pending['phase'] == 'spread'):
        detail = ' within the named list; other direct users are suggestions' if plan.named is not None else ''
        print(f'conditional: a failure may spread to direct users once{detail}', file=out)
    for path, info in files.items():
        if info['state'] in ('failed', 'skipped'):
            print(f"  standing {info['state']}: {test_graph_paths.display(path)}", file=out)


def _print_missing_canary(batch, out):
    for path in sorted(batch.wanted.keys() - set(batch.paths)):
        print(f'  {batch.label} requires {test_graph_paths.display(path)}', file=out)


def _checkout_mismatch_message(root, head, changed, why):
    """Describe why ``_ordinary_checkout`` refused when tracked bytes differ from the commit."""
    shown = ', '.join(test_graph_paths.display(path) for path in changed[:_SHOWN_CHANGED])
    more = f' and {len(changed) - _SHOWN_CHANGED} more' if len(changed) > _SHOWN_CHANGED else ''
    try:
        committed = trees.list_revision(root, head)
        if any(path not in committed for path in changed):
            return f'commit the test inputs before running the graph ({why})'
        git = trees.git_reader()
        diffed = git.run_git(
            str(root), ('diff', '--ignore-cr-at-eol', '--no-renames', '--name-only', '-z', head),
            executable=trees.git_snapshot(root), timeout=60.0, output_limit=git.HISTORY_MAX_BYTES,
        )
    except (OSError, RuntimeError, ValueError):
        return f'commit the test inputs before running the graph ({why})'
    if not diffed.ok:
        return f'commit the test inputs before running the graph ({why})'
    listed = {os.fsdecode(part) for part in diffed.stdout.split(b'\0') if part}
    if not (set(changed) & listed):
        return (
            f'Git reports these files committed, but their bytes differ from the commit '
            f'(for example through a filter or a line-ending setting the graph does not apply): '
            f'{shown}{more}'
        )
    return f'commit the test inputs before running the graph ({why})'


def _run_binding_refusal(root, ids, fingerprint, config, *, named=None, launched=(), commit=None, changedOut=None):
    """Check the same selection tree and environment before folding or publishing."""
    tree, after = trees.read_worktree(root, config, io.StringIO(), commit=commit)
    changed = sorted(path for path in ids.keys() | after.keys() if ids.get(path) != after.get(path))
    if changed:
        if changedOut is not None:
            changedOut.extend(changed)
        shown = ', '.join(test_graph_paths.display(path) for path in changed[:_SHOWN_CHANGED])
        more = f' and {len(changed) - _SHOWN_CHANGED} more' if len(changed) > _SHOWN_CHANGED else ''
        return f'the worktree changed during the run: {shown}{more}'
    if named is not None:
        try:
            _named_paths(root, tree, named, config=config)
        except (ValueError, OSError):
            return 'the tracked test list changed during the named run'
    if not set(launched) <= _tracked_tests(root, config):
        return 'a launched test is no longer tracked'
    try:
        if test_graph_config.load_config(root / config['toolFolder'])['hash'] != config['hash']:
            return 'the graph table changed during the run'
        current = environment.environment_fingerprint(root, config=config)
    except (ValueError, OSError, RuntimeError):
        return 'the test environment could not be verified after launch'
    if current != fingerprint:
        return 'the test environment changed during the run'
    return ''


@contextlib.contextmanager
def _ordinary_checkout(root, head, plan, config, err):
    """Keep one private worktree for the invocation and remove only that worktree."""
    with tempfile.TemporaryDirectory(prefix='test-graph-checkout-') as folder:  # under the process's TMPDIR
        folder = Path(folder).resolve()
        folderStat = folder.lstat()
        checkout = folder / 'checkout'
        git = ['-c', f'core.hooksPath={os.devnull}', '-c', 'core.fsmonitor=false',
               '-c', 'submodule.recurse=false']
        added = _write_git(root, [*git, 'worktree', 'add', '--detach', '--quiet',
                                          str(checkout), head])
        if added.returncode:
            raise ValueError('could not create a private checkout of the starting commit')
        checkoutStat = checkout.lstat()
        try:
            if (trees.verify_revision(checkout, 'HEAD') != head
                    or test_graph_store.find_store(checkout) != plan.store):
                raise ValueError('the private checkout could not be bound to the starting commit and graph')
            changed = []
            why = _run_binding_refusal(checkout, plan.ids, plan.fingerprint, config,
                                       named=plan.named, commit=head, changedOut=changed)
            if why:
                if changed:
                    raise ValueError(_checkout_mismatch_message(root, head, changed, why))
                raise ValueError(f'commit the test inputs before running the graph ({why})')
            yield checkout
        finally:
            try:
                owned = (test_graph_store.is_plain(folder, folder.parent) and test_graph_store.is_plain(checkout, folder)
                         and os.path.samestat(folderStat, folder.lstat())
                         and os.path.samestat(checkoutStat, checkout.lstat()))
            except OSError:
                owned = False
            if not owned or _write_git(root, [*git, 'worktree', 'remove', '--force',
                                                     str(checkout)]).returncode:
                print('could not remove this run’s private worktree registration', file=err)


def _trigger_evidence(triggers, ids, seq):
    return {path: {'blob': ids[path], 'outcome': outcome, 'seq': seq if record is None else record['seq']}
            for path, (outcome, record) in triggers.items()}


def _recipe_still_applies(board, recipe, plan, resultPaths, config):
    """Check another recipe after saving actual results, using its binding where available."""
    fingerprints = ({key: value for key, value in entry.items() if key != 'seq'} for entry in board['fingerprints'])
    fingerprint = next((entry for entry in fingerprints if environment.binding(entry) == recipe['environment']), None)
    if fingerprint is None:
        return False
    if recipe['tree'] == environment.binding(plan.ids) and fingerprint.get('config') == plan.fingerprint['config']:
        files = test_graph_status.board_report(board, plan.tree, plan.ids, config=config, cache=plan.selections)['files']
        return _recipe_matches(recipe, plan.ids, plan.applicable, files, fingerprint)
    # An overlapping result may supersede a trigger in a different worktree. A new
    # preparation can assess that result against the other tree before any launch.
    return not resultPaths & recipe['triggers'].keys() and all(
        any(record['seq'] == evidence['seq']
            for record in board['files'].get(path, {}).get(evidence['outcome'], ()))
        for path, evidence in recipe['triggers'].items())


def _verdict_identity(info):
    record = info['record']
    return info['state'], record['seq'] if record is not None else None, info['skipped']


def _positive_block_reason(info, cutoff, seq):
    """Reject a late pass or skip when newer failure evidence applies.

    ``seq`` is the sequence of the graph being published to. A launch cutoff above it means the
    graph started over after launch, so its failures carry smaller numbers than the cutoff.
    """
    if cutoff > seq:
        return 'nothing recorded: the graph sequence went back after launch'
    failure = info['record']['seq'] if info['state'] == 'failed' else 0
    if failure > cutoff:
        return 'kept newer applicable failure'
    return ''


def _save_run(root, plan, results, pending, launched, whole, out, err, config, *, cutoffs,
              acquisition, commit, partial=False):
    """Commit ordinary outcomes without changing a concurrent verdict.

    ``partial`` is a per-file save made while the tests run: ``results`` holds passes only, no miss is
    logged, a pass blocked by newer evidence or an unverified promise is left out silently (the end of
    the run reports it), and the resume recipe is neither checked against the plan nor changed.
    """
    if test_graph_store.find_store(root) != plan.store:
        print('nothing recorded: the caller’s graph store changed', file=err)
        return False, False
    store = test_graph_store.find_store(root, create=True)
    if store != plan.store:
        return False, False
    name = test_graph_paths.display(Path(root).name)[:200]
    cache = plan.selections
    keys = plan.report['keys']
    misses = [] if partial else test_graph_status.find_misses(plan.report, plan.tree, plan.ids, results, name, config=config)
    next_recipe = None
    update_recipe = False
    installed = False

    unverified = _unverified_inputs(results, keys, config)
    if any(test_graph_paths.is_declared_source(path, config) and test_graph_paths.refused_source(raw)
           for path, raw in plan.tree.items()):
        unverified.update(select.select_tests(plan.tree, plan.tree, config)['unverified'])

    def change(board):
        nonlocal next_recipe, update_recipe
        why = _generation_refusal(_launch_generation(plan.board), board)
        if why:
            print(why, file=err)
            return False
        why = _run_binding_refusal(acquisition, plan.ids, plan.fingerprint, config,
                                   named=plan.named, launched=launched, commit=commit)
        if why:
            print(f'nothing recorded: {why}', file=err)
            return False
        if (trees.verify_revision(acquisition, 'HEAD') != commit
                or test_graph_store.find_store(acquisition) != plan.store):
            print('nothing recorded: the starting checkout was replaced', file=err)
            return False
        callerTree, callerIds = trees.read_worktree(root, config, io.StringIO(), commit=commit)
        if (test_graph_config.load_config(root / config['toolFolder'])['hash'] != config['hash']
                or environment.environment_fingerprint(root, config=config) != plan.fingerprint):
            print('nothing recorded: the caller’s graph settings or environment changed', file=err)
            return False
        callerChanged = callerIds != plan.ids
        rejected = launched - _tracked_tests(root, config)
        if callerChanged:
            comparison = select.select_tests(plan.tree, callerTree, config)
            rejected.update(comparison['selected'])
            rejected.update(comparison['unverified'])
            callerPaths = _ordinary_paths(root, callerTree, test_graph_status.with_skip_mark_leftout(callerTree, config), plan.named)
            rejected.update(launched - callerPaths)
            callerKeys = test_graph_keys.result_keys(callerTree, callerIds, config)
            rejected.update(path for path in launched if keys.get(path) != callerKeys.get(path))
        published_keys, stamps = {}, {}
        for path, result in results.items():
            if path not in keys or path in rejected:
                continue
            backend = test_graph_status.observation_backend(path, config)
            stamp_text = result.get('observation')
            if not test_graph_status.observation_matches(backend, stamp_text, root, config, stamps):
                print(f'nothing recorded: installed inputs changed or were not verified: {test_graph_paths.display(path)}', file=err)
                return False
            elif backend is not None:
                published_keys[path] = {**keys[path], test_graph_status.OBSERVATION_KEY: stamp_text}
            else:
                published_keys[path] = keys[path]
        if any(rejected.intersection(batch.paths) for batch in plan.canaries):
            print('nothing recorded: the caller changed an environment admission input', file=err)
            return False
        incumbent = _read_recipe(store, board, config)
        current = test_graph_status.board_report(board, plan.tree, plan.ids, config=config, cache=cache)['files']
        unchanged_recipe = incumbent == plan.saved
        if not partial and plan.pending and not (unchanged_recipe and incumbent
                                and _recipe_matches(incumbent, plan.ids, plan.applicable,
                                                    current, plan.fingerprint)):
            print('nothing recorded: resume inputs changed before publication', file=err)
            return False
        for path, result in list(results.items()):
            if path in rejected:
                del results[path]
                if not partial:
                    print(f'result withheld for changed or unreadable inputs: {test_graph_paths.display(path)}', file=err)
                continue
            info = current[path]
            if result['outcome'] not in ('pass', 'skip'):
                continue
            reason = _positive_block_reason(info, cutoffs.get(path, -1), board['seq'])
            if reason or partial and path in unverified:
                del results[path]
                if not partial:
                    print(f'{reason}: {test_graph_paths.display(path)}', file=err)
            elif result['outcome'] == 'pass' and path in unverified:
                if not plan.admitted:
                    print('nothing recorded: unverified declarations affect environment admission', file=err)
                    return False
                del results[path]
                print(f'pass withheld for an unverified promise: {test_graph_paths.display(path)}', file=err)
        misses[:] = [miss for miss in misses if miss['path'] in results]
        target = test_graph_status.board_report(board, callerTree, callerIds, config=config)['files'] if callerChanged else current
        protected = {path: _verdict_identity(info) for path, info in target.items() if path not in results}
        test_graph_store.merge_run(board, published_keys, commit, results, name, misses)
        if partial and not results:
            return False
        after = test_graph_status.board_report(board, plan.tree, plan.ids, config=config, cache=cache)['files']
        targetAfter = test_graph_status.board_report(board, callerTree, callerIds, config=config)['files'] if callerChanged else after
        if any(_verdict_identity(targetAfter[path]) != old for path, old in protected.items()):
            print('nothing recorded: this run would change evidence it must preserve', file=err)
            return False
        _stamp_environment(board, plan.fingerprint)
        if partial:
            return True
        if pending and unchanged_recipe and not callerChanged:
            phase, triggers = pending
            if triggers:
                bound = {
                    'phase': phase, 'tree': environment.binding(plan.ids), 'environment': environment.binding(plan.fingerprint),
                    'options': plan.options, 'seq': board['seq'], 'generation': board['generation'],
                    'launched': {path: plan.ids[path] for path in launched if plan.named is None or path in plan.named},
                    'whole': {path: plan.ids[path] for path in whole if plan.named is None or path in plan.named},
                    'spot': {path: plan.ids[path] for path in plan.spotPaths & plan.applicable},
                    'wanted': {path: plan.ids[path] for path in (plan.wanted.keys() | triggers.keys())
                               & plan.applicable if plan.named is None or path in plan.named},
                    'triggers': _trigger_evidence(triggers, plan.ids, board['seq']),
                }
                if plan.named is not None:
                    bound['named'] = list(plan.named)
                recipe = dict(bound, id=environment.binding(bound))
                if (_valid_pending(recipe, board['seq'], config=config, generation=board['generation'])
                        and _recipe_matches(recipe, plan.ids, plan.applicable, after, plan.fingerprint)):
                    next_recipe, update_recipe = recipe, True
        if incumbent and not update_recipe and (plan.pending or not _recipe_still_applies(
                board, incumbent, plan, results.keys(), config)):
            update_recipe = True
        return True

    def prepare():
        if update_recipe:
            # Interruption after the graph write must not leave the old recipe usable.
            _write_recipe(store, None)

    def published():
        nonlocal installed
        if next_recipe is not None:
            try:
                _write_recipe(store, next_recipe)
            except OSError:
                print('results saved; the continuation could not be updated', file=err)
            else:
                installed = True

    if not test_graph_store.write_board(store, change, err, config=config,
                       prepare=prepare, published=published):
        return False, False
    test_graph_status.print_misses(misses, out)
    return True, installed


_RUN_GROUPS = ('selected as stale', 'full run', 'canary', 'failure spread', 'retry', 'spot check')


def _run_group(batch, path):
    """Return why ``path`` ran in ``batch``: one of ``_RUN_GROUPS``."""
    if 'canary' in batch.label:
        return 'canary'
    if batch.label in ('failure spread', 'full'):
        return 'failure spread' if batch.label == 'failure spread' else 'full run'
    reason = batch.wanted.get(path, '')
    if reason.startswith('retry:') or reason == 'standing skip after marked canary':
        return 'retry'
    return 'spot check' if reason == 'spot check' else 'selected as stale'


def _print_run_results(plan, results, accepted, out, groups=None):
    RUN_TOTALS.pop('files', None)  # keep 'launched': clearing it here dropped every real run's log line
    RUN_TOTALS.pop('seconds', None)
    RUN_TOTALS.pop('names', None)
    RUN_TOTALS.pop('names_omitted', None)
    summed = sum(result.get('seconds') or 0.0 for result in results.values())
    RUN_TOTALS.update(files=len(results), seconds=float(summed))
    names = sorted(results)
    if len(names) <= _RUN_NAME_LIMIT and len(json.dumps(names)) <= _RUN_NAME_BYTES:
        RUN_TOTALS['names'] = names
    else:
        RUN_TOTALS['names_omitted'] = True
    outcomes = [result['outcome'] for result in results.values()]
    failed = sorted(path for path, result in results.items() if result['outcome'] == 'fail')
    print(f"ran {len(results)} test file(s): {outcomes.count('pass')} passed, "
          f"{outcomes.count('skip')} skipped, {len(failed)} failed", file=out)
    for group in _RUN_GROUPS if groups is not None else ():
        paths = [path for path in results if groups.get(path) == group]
        if paths:
            other = sum(results[path]['outcome'] != 'pass' for path in paths)
            print(f"  {group}: {len(paths)} file(s), {f'{other} not green' if other else 'all green'}", file=out)
    if groups is not None:
        states = {path: plan.report['files'].get(path, {}).get('state') for path in plan.applicable - results.keys()}
        outside = sorted(path for path, state in states.items() if state == 'stale')
        print(f"reused: {sum(state == 'green' for state in states.values())} green file(s) not rerun", file=out)
        if outside:
            shown = ', '.join(test_graph_paths.display(path) for path in outside[:_SHOWN_STANDING])
            more = f' and {len(outside) - _SHOWN_STANDING} more' if len(outside) > _SHOWN_STANDING else ''
            print(f'{len(outside)} stale file(s) outside this run (the release check covers them): '
                  f'{shown}{more}', file=out)
    for path in failed:
        print(f'  failed: {test_graph_paths.display(path)}', file=out)
    for state in ('failed', 'skipped'):
        standing = sorted(path for path, info in plan.report['files'].items()
                          if info['state'] == state and path not in results)
        if standing:
            shown = ', '.join(test_graph_paths.display(path) for path in standing[:_SHOWN_STANDING])
            more = f' and {len(standing) - _SHOWN_STANDING} more' if len(standing) > _SHOWN_STANDING else ''
            desc = 'file(s) still failed' if state == 'failed' else 'skipped file(s)'
            print(f'{len(standing)} {desc} at this content, not rerun (use --retry): {shown}{more}', file=out)
    if accepted:
        print('environment accepted', file=out)
    test_graph_status.print_unguarded(plan.report['unguarded'], out)
    return 1 if failed else 0


def run_ordinary(root, full, workers, out, err, retry=False, spot=None, seed=None, *,
                config, preview=False, approved=None, resume=False, named=None):
    """Preview the initial launches, or run them and publish admitted evidence.

    Promises:
    - Return 2 for ``--files`` with ``--full`` or ``--spot``; with ``preview``, print the planned launches and
      return 0 without running anything.
    - Add the canary files an environment change needs without the caller listing them, and count them apart from
      the caller's files.
    - Return 3, running nothing, for an environment that differs in more than committed runner files and was not
      confirmed with ``--new-environment``; the message names the environment change, the canaries it will add and
      the count and approval at once.
    - Return 4, recording nothing, when a required canary file is missing on this host, the run is outside its
      approved scope, the tests are not committed, a local edit would exclude a committed test from this host,
      or the private checkout fails.
    - When a stopped run saves a named continuation, the resume hint counts only files in the original named list.
    - Otherwise run the plan in a private checkout of HEAD and return the run's status after publishing the evidence
      it admits.
    """
    if named is not None and (full or spot is not None):
        print('usage: --files excludes --full and --spot', file=err)
        return 2
    head = None if preview else trees.verify_revision(root, 'HEAD')
    options = {'retry': retry, 'spot': spot, 'seed': seed, 'workers': workers}
    plan, refusal = _prepare_run(root, full, options, resume, out, err, config,
                                 named=named, preview=preview, commit=head)
    if plan is None:
        return refusal
    limit = config.get('routine_run_file_threshold', 10)
    initial = _prior_launches(plan) | {path for batch in plan.initial for path in batch.paths}
    if plan.options['spot'] is not None:
        print(f"spot check: {len(plan.spotPaths)} green file(s), seed {plan.options['seed']}", file=out)
    if preview:
        _print_preview(plan, approved, out, config, limit)
        if plan.notice:
            print(_stop_message(plan, initial, limit), file=err)
            return 3
        return 0
    if plan.notice:
        print(_stop_message(plan, initial, limit), file=err)
        return 3
    incompleteCanaries = [batch for batch in plan.canaries if set(batch.paths) != batch.wanted.keys()]
    if incompleteCanaries:
        for batch in incompleteCanaries:
            _print_missing_canary(batch, err)
        print('environment not accepted; a required canary file is not available to this host', file=err)
        return 4
    if _print_scope_refusal(plan, initial, limit, approved, err):
        return 4
    if not initial:
        return _print_run_results(plan, {}, False, out, {})
    try:
        if head is None:
            raise ValueError('commit the test inputs before running the graph')
        # The private checkout supplies the code. The caller still supplies its host settings.
        plan.config = dict(plan.config, environment_root=root)
        with _ordinary_checkout(root, head, plan, plan.config, err) as acquisition:
            return _execute_ordinary(root, acquisition, head, plan, full, limit, approved, out, err)
    except (ValueError, OSError) as error:
        print(f'nothing recorded: {test_graph_paths.display(str(error))}', file=err)
        return 4


def _execute_ordinary(caller, root, head, plan, full, limit, approved, out, err):
    config = dict(plan.config, root=root)
    launched = _prior_launches(plan)
    whole = set(plan.pending['whole']) if plan.pending else set()
    results, skipAdditions, fallbackPasses = {}, {}, {}
    general = environment.mark_expr(config)
    workers = plan.options['workers']
    scope = plan.applicable if plan.named is None else plan.applicable.intersection(plan.named)
    cutoffs = {}
    groups = {}  # each run file's reason group, for the summary
    liveSaved, liveStopped = set(), []  # files saved green as they finished; why per-file saving stopped
    triggers = set(plan.pending['triggers']) if plan.pending else set()
    refusedBatches = []

    def live_saver(runner, batch, live_paths):
        """Save green progress for files in a launch whose runner reports each file as it finishes."""
        paths = frozenset(live_paths)
        reader, admitted = formats.ProgressReader(), []
        evidence_of = getattr(runner, 'progress_evidence', None)  # optional: a runner that needs more than the header
        admit = getattr(runner, 'admit_evidence', None)
        check = getattr(runner, 'progress_check', None)

        def stop(why):
            liveStopped.append(why)
            print(f'per-file saving stopped: {why}; the end of the run still records its results', file=err)

        def save_finished(folder):
            if liveStopped:
                return
            try:
                reader.read(folder)
                if reader.broken:
                    stop(reader.broken)
                    return
                if not admitted:
                    if reader.header is None:
                        return
                    if evidence_of is None:
                        evidence = reader.header
                    else:
                        try:
                            evidence = evidence_of(folder, reader.header, workers=workers,
                                                   package_mode=bool(config['packagePrefix']))
                        except ValueError as error:
                            stop(str(error))
                            return
                        if evidence is None:
                            return
                    why = admit(root, evidence, workers, batch.mark, config=config,
                                ) if admit is not None else ''
                    if why:
                        stop(why)
                        return
                    admitted.append(evidence)
                greens = {}
                for line in reader.take():
                    found = formats.progress_file_line(line, paths)
                    if found is None or found[0] in liveSaved | triggers:
                        continue
                    path, collected, outcomes, seconds = found
                    result = test_graph_status.classify_file(collected, outcomes)
                    if result['outcome'] != 'pass':
                        continue
                    result['seconds'] = float(sum(seconds.values()))
                    if 'observation' in line and hasattr(runner, 'observation_stamp'):
                        result['observation'] = line['observation']
                    if check is not None:
                        result = check(line, result, admitted[0], workers)
                    if result is not None:
                        greens[path] = result
                if not greens:
                    return
                refusals = io.StringIO()
                saved, _installed = _save_run(caller, plan, greens, None, launched, whole, io.StringIO(), refusals,
                                              plan.config, cutoffs=cutoffs, acquisition=root, commit=head, partial=True)
                if saved:
                    liveSaved.update(greens)
                elif refusals.getvalue().strip():
                    stop(refusals.getvalue().strip().splitlines()[0].removeprefix('nothing recorded: '))
            except Exception as error:  # a per-file save never stops the tests; the end of the run decides
                stop(f'unexpected {type(error).__name__}')

        return save_finished

    def blocked(batch):
        return _print_scope_refusal(plan, launched | set(batch.paths), limit, approved, err, exact=False)

    def start(batch):
        if not batch.paths:
            print(f'nothing recorded: no eligible file for {batch.label}', file=err)
            return None, None
        if (not set(batch.paths) <= scope | plan.added
                or not set(batch.paths) <= _tracked_tests(root, config)
                or batch.paths != test_paths(root, plan.tree, set(batch.paths), config=config)):
            print(f'nothing recorded: path checks changed before {batch.label}', file=err)
            return None, None
        if plan.named is not None:
            try:
                _named_paths(root, plan.tree, plan.named, config=config)
            except (ValueError, OSError):
                print(f'nothing recorded: the tracked test list changed before {batch.label}', file=err)
                return None, None
        latest = test_graph_store.read_board(plan.store, config=config, refuse_newer=True)
        cutoffs.update(dict.fromkeys(batch.paths, latest['seq']))
        launched.update(batch.paths)
        live = plan.admitted and batch.mark == general and not plan.canaries and not liveStopped
        code, folded, refusals = 0, {}, []
        for backend, files in environment.plugin_batches(batch.paths, config).items():
            notRecorded = []
            try:
                status, found = launch_plugin(backend, root, files, workers, batch.mark, config=config,
                                               fingerprint=plan.fingerprint, approved_scope=len(files) > limit,
                                               progress=(live_saver(runner_for(backend), batch, files)
                                         if live and runner_for(backend).live_progress else None), guard_globs=plan.report['guard_globs'])
                results, why = fold_plugin(backend, root, files, status, found, workers, batch.mark,
                                            config=config, unrecorded=notRecorded)
            except (OSError, RuntimeError, ValueError) as error:
                status, results, why = 4, None, str(error)
            for path, reason in notRecorded:
                print(f'not recorded: {test_graph_paths.display(path)}: {reason}', file=err)
            code = max(code, status)
            if results is None:
                refusals.append(why)
            else:
                folded.update(results)
        if refusals:
            refusedBatches.extend(refusals)
            for reason in refusals:
                print(f'nothing recorded: {test_graph_paths.display(reason)}', file=err)
        rejected = bool(refusals and not folded)
        why = '' if rejected else _run_binding_refusal(root, plan.ids, plan.fingerprint, config,
                                                        named=plan.named, launched=batch.paths, commit=head)
        if why:
            print(f'nothing recorded: {why}', file=err)
        if rejected or why:
            if liveSaved:
                print(f'kept: {len(liveSaved)} test file(s) saved green as they finished, before this', file=err)
            return code, None
        if batch.mark == general:
            whole.update(batch.paths)
        groups.update({path: _run_group(batch, path) for path in folded})
        return code, folded

    def save(pending=None):
        if plan.named is not None and not (results or pending or plan.pending):
            return True, False
        moves = {path: info['record'] for path, info in plan.report['files'].items()
                 if path in scope and info['record'] is not None and not info.get('unverified')
                 and path not in results} if not full else {}
        shouldSave = results or moves or pending or plan.pending or plan.canaries
        if not shouldSave:
            return True, False
        return _save_run(caller, plan, results, pending, launched, whole, out, err, plan.config,
                         cutoffs=cutoffs, acquisition=root, commit=head)

    def spread(failed):
        batch = _spread_batch(plan.tree, failed, whole, scope, general, config)
        if plan.named is not None:
            for path in sorted((batch.wanted.keys() & plan.applicable) - scope):
                print(f'suggested follow-up outside --files: {test_graph_paths.display(path)}', file=out)
        return batch

    def incomplete(batch, pending=None):
        print(f'incomplete: {batch.label} is outside the launch scope', file=err)
        if pending is None:
            if results:
                _print_run_results(plan, results, False, out, groups)
            print('environment not accepted. Preview a named run and check its files and host against the '
                  'Maintainer\'s approval.', file=err)
        else:
            saved, installed = save(pending)
            if saved:
                _print_run_results(plan, results, bool(plan.canaries), out, groups)
            launches = launched | set(batch.paths)
            if installed and plan.named is not None:
                # A named recipe saves only launches from the original list.
                count = len(launches.intersection(plan.named))
                print(f'resume with --resume --maintainer-approved {count} and the original --files list, '
                      'if the files and host are within your approval. Use --resume --preview with that list '
                      'to check the files and get the current count before resuming.', file=err)
            elif installed and _whole_graph(plan, launches):
                print(f'resume with --resume --maintainer-approved {len(launches)} if the Maintainer called for the '
                      'whole graph on this host. Confirm the count with --resume --preview before resuming.', file=err)
            elif installed:
                print('preview a named run for the outstanding files and check that the files and host are within '
                      'the Maintainer\'s approval.', file=err)
        return 4

    queue = list(plan.canaries)
    for batch in queue:
        if blocked(batch):
            return incomplete(batch)
        code, folded = start(batch)
        if folded is None:
            return 4
        marked = batch.mark != general
        if code == 5 and marked:
            if set(batch.paths) != set(batch.wanted):
                print('environment not accepted: marked canary paths were refused', file=err)
                return 4
            if not any(part.mark == general and _marks_apply(part.wanted, config) for part in queue):
                label = 'general canary fallback'
                paths = environment.marking_canary_files(plan.tree, config=config)
                batch = _canary_batch(label, general, paths, plan.applicable,
                                      _ordinary_roster(plan.tree, plan.config, plan.named), plan.named, plan.config)
                if set(batch.paths) != batch.wanted.keys():
                    _print_missing_canary(batch, err)
                    print('environment not accepted: a required canary file is not available to this host', file=err)
                    return 4
                plan.added.update(set(batch.paths) - set(plan.named or ()))
                queue.append(batch)
            continue
        kept = {path: outcome for path, outcome in folded.items() if not marked or outcome['outcome'] == 'fail'}
        results.update(kept)
        failed = [path for path, outcome in kept.items() if outcome['outcome'] == 'fail']
        if code == 0 and not failed and any(outcome['outcome'] == 'pass' for outcome in folded.values()):
            if marked:
                skipAdditions.update({path: plan.report['files'][path]['record'] for path in batch.paths
                                      if path in scope and plan.report['files'][path]['state'] == 'skipped'})
            if batch.label == 'general canary fallback':
                fallbackPasses.update({path: ('pass', None) for path, outcome in kept.items()
                                       if path in scope and outcome['outcome'] == 'pass'})
            continue
        batchSpread = spread(failed)
        if batchSpread.paths:
            if blocked(batchSpread):
                return incomplete(batchSpread)
            _code, foldedSpread = start(batchSpread)
            if foldedSpread is None:
                return 4
            results.update(foldedSpread)
        test_graph_status.print_misses(test_graph_status.find_misses(plan.report, plan.tree, plan.ids, results,
                                test_graph_paths.display(Path(root).name)[:200], config=config), out)
        _print_run_results(plan, results, False, out, groups)
        print(f'environment not accepted: {batch.label} did not pass; nothing recorded', file=err)
        return 4

    if plan.pending:
        batch = plan.initial[0]
    else:
        wanted = {**plan.wanted, **dict.fromkeys(skipAdditions, 'standing skip after marked canary')}
        batch = _selection_batch(wanted, whole, scope, general, 'full' if full else 'refresh')
    if batch.label != 'failure spread':
        refused = len(set(batch.wanted) - set(batch.paths))
        if refused:
            print(f'not started: {refused} file(s) failed the path checks', file=err)
    if batch.paths:
        if blocked(batch):
            triggers = {**fallbackPasses, **{path: ('skip', record) for path, record in skipAdditions.items()
                                             if path not in whole}}
            return incomplete(batch, ('selection', triggers))
        _code, folded = start(batch)
        if folded is None:
            return 4
        results.update(folded)
        failed = [path for path, outcome in folded.items() if outcome['outcome'] == 'fail']
        if failed and not (full or plan.pending and plan.pending['phase'] == 'spread'):
            follow = spread(failed)
            if blocked(follow):
                return incomplete(follow, ('spread', dict.fromkeys(failed, ('fail', None))))
            if follow.paths:
                _code, spreadResults = start(follow)
                if spreadResults is None:
                    return 4
                results.update(spreadResults)
    saved, _installed = save()
    if not saved:
        if liveSaved:
            print(f'kept: {len(liveSaved)} test file(s) saved green as they finished', file=err)
        return 4
    for path in sorted(path for path in liveSaved if results.get(path, {}).get('outcome') not in (None, 'pass')):
        print(f'failed after it was saved green (teardown): {test_graph_paths.display(path)}; the failure is recorded',
              file=err)
    status = _print_run_results(plan, results, bool(plan.canaries) or full and bool(results), out, groups)
    return 4 if refusedBatches else status


def release_config(candidate, config, paths):
    """Scope ``config`` to the runners of ``paths`` and give it the identities the candidate rechecked.

    Promises:
    - Return a copy of ``config`` scoped to the runners of ``paths`` and holding the identities the candidate
      rechecked (``{}`` when none).
    """
    return {**environment.scope_plugins(config, paths), 'identities': candidate.identities or {}}


def release_fingerprint(root, config):
    """Return the environment fingerprint a release check compares.

    Promises:
    - Return ``environment_fingerprint(root, config=config)`` for the release-scoped ``config``.
    """
    return environment.environment_fingerprint(root, config=config)


RUN_TOTALS = {}  # the last printed run's counts, summed file time, and launch state; read by _log_run


def note_launch():
    """Mark that tests started, for the run log (a run that starts nothing writes no line).

    Promises:
    - Record that a test launch began, so the run's log line is written even if the run later fails or times out.
    """
    RUN_TOTALS['launched'] = True
_COMPILED_LOG_LIMIT = 12 * 1024  # bounded compiler observations on a run line
_RUN_NAME_LIMIT = 1000  # a run over this many files keeps its count but not its names; archive.py TEST_NAME_BOUND
_RUN_NAME_BYTES = 64 * 1024  # nor does a name list over this size; remote check reads a 128 KiB tail of the log


def _note_compiled_run(backend, raw):
    """Keep bounded local observations for one verified build batch, omitting raw arguments and dependency text."""
    left = RUN_TOTALS.get('compiled_left', _COMPILED_LOG_LIMIT)
    batch = {'backend': backend, 'commit': raw['compile_commit'], 'files': [], 'compilers': [],
             'additional_inputs': [], 'omitted': 0}
    left -= len(json.dumps(batch)) + 16  # list separator and room for the omission count
    if left < 0:
        RUN_TOTALS['compiled_omitted'] = RUN_TOTALS.get('compiled_omitted', 0) + 1
        return

    def keep(key, value):
        nonlocal left
        weight = len(json.dumps(value)) + 2
        if weight <= left:
            batch[key].append(value)
            left -= weight
        else:
            batch['omitted'] += 1

    for path in raw.get('additional_inputs', ()):
        keep('additional_inputs', path)
    for path in raw['files']:
        keep('files', path)
    for record in raw.get('build', ()):
        keep('compilers', {key: record[key] for key in ('role', 'program', 'version')})
    RUN_TOTALS.setdefault('compiled', []).append(batch)
    RUN_TOTALS['compiled_left'] = left


def _run_identity():
    """The run identity that ``intent.py stage`` records here, or None when none resolves or the intent engine is absent."""
    try:
        from _intent import identity
        return identity.stage_fingerprint()
    except (ImportError, ValueError, OSError, RuntimeError):
        return None


def log_run(root, started, ended, exit_status):
    """Append one JSON line for a graph run to the store's local runs log, never committed.

    The line holds the start and end (seconds since the epoch), the exit status, the run identity or
    null, the test-file count and summed file seconds, or null when the run reported none, and the sorted
    names of the test files (left out, with `names_omitted`, for a very large run). The archive reads it for
    the plan's Test time and Test files run. A compiled run can add bounded compiler observations. Only a run
    that launched tests is logged, and logging never creates the store folder. A store that cannot be
    written records nothing, and the run's result is never changed.

    Promises:
    - Append one JSON line to the store's runs log for a run that launched tests: start, end, exit status, run
      identity, file count, summed seconds and sorted file names (omitted for a very large run).
    - Create no store folder, record nothing when the store cannot be written, and never change the run's result.
    """
    try:
        if not RUN_TOTALS.get('launched'):
            return
        pathStore = test_graph_store.find_store(root)
        if pathStore is None or not pathStore.is_dir():
            return
        record = {'start': started, 'end': ended, 'status': exit_status, 'run': _run_identity(),
                  'files': RUN_TOTALS.get('files'), 'seconds': RUN_TOTALS.get('seconds')}
        if 'names' in RUN_TOTALS:
            record['names'] = RUN_TOTALS['names']
        elif RUN_TOTALS.get('names_omitted'):
            record['names_omitted'] = True
        if 'compiled' in RUN_TOTALS:
            record['compiled'] = RUN_TOTALS['compiled']
            if omitted := RUN_TOTALS.get('compiled_omitted'):
                record['compiled_batches_omitted'] = omitted
        path = pathStore / 'runs.jsonl'
        if not test_graph_store.is_plain(path, pathStore):
            return
        flags = (os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, 'O_NOFOLLOW', 0)
                 | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0))
        fd = os.open(path, flags, 0o600)
        try:
            held = os.fstat(fd)
            if not (stat.S_ISREG(held.st_mode) and held.st_nlink == 1
                    and os.path.samestat(held, os.lstat(path)) and test_graph_store.store_is_plain(pathStore)):
                return
            if 'compiled' in record and os.name == 'posix' and held.st_mode & 0o077:
                os.fchmod(fd, 0o600)
            os.write(fd, (json.dumps(record, sort_keys=True) + '\n').encode('ascii'))
        finally:
            os.close(fd)
    except (OSError, ValueError, RuntimeError):
        return
