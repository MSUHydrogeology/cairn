# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The ``status`` command and the standard-library rules for the status of graph results.

  python test_graph.py status

The project adapters own candidate verification, selection and release
admission. This module owns the read-only projection of saved results into
green, skipped, failed and stale files (``board_report``), the verdict over a required set, and the ``status`` command.

Promises:
- ``status`` writes no test results or store folder (updating only ``facts.json`` when ``.git/test-graph/`` already
  exists). Green means a passing record whose source key and any installed input
  binding still apply, with no later applicable failure. The report shows
  skipped, failed, unguarded and stale results and the active table summary.
"""

from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from .. import languages
from ..languages import runner_for
from . import environment as test_graph_environment, facts, keys as test_graph_keys, paths, select, store as test_graph_store, trees


def green(board: dict, path: str, unchanged) -> dict:
    """Promises:
    - For the given path, return the newest record whose inputs ``unchanged(record, kind)`` confirms
      still apply and its green, skipped or failed state. At equal sequence prefer pass, then skip, then failure.
    - Return stale with no record when none applies.
    """
    entry = board.get('files', {}).get(path, {})
    states = {'pass': 'green', 'skip': 'skipped', 'fail': 'failed'}
    records = ((record, kind) for kind in states for record in entry.get(kind, ()))
    # Stable ordering keeps a pass or skip ahead of a failure at the same sequence.
    # Older input records need no comparison once a newer applicable result wins.
    for record, kind in sorted(records, key=lambda item: -item[0]['seq']):
        if unchanged(record, kind):
            return {'state': states[kind], 'record': record}
    return {'state': 'stale', 'record': None}


def project(board: dict, required, explain, *, admitted: bool) -> dict:
    """Project a read-only verdict for ``required`` files.

    ``explain(path, board)`` returns an empty string only when the file's
    saved result still applies to the current tree and passes the caller's
    rules. Adapters must perform their independent candidate and roster
    admission before setting ``admitted``.

    Promises:
    - Report a gap for a required file whose saved result does not meet the caller's rules. Pass only when there are no gaps.
    """
    rows, gaps = [], {}
    for path in sorted(set(required)):
        if not admitted:
            gaps[path] = 'the candidate was not admitted'
            continue
        reason = explain(path, board)
        if reason:
            gaps[path] = reason
        else:
            rows.append(path)
    return {'rows': rows, 'gaps': gaps, 'verdict': not gaps}


_SHOWN_MISSES = 5


def render_board(report, out, codeLabel='package'):
    """Promises:
    - Write the report to ``out`` as plain text with counts of green, stale, failed and skipped files by folder.
    - Show stale reasons, failure worktrees and times, skips and unguarded changes, including skips
      and warnings on green files. Use ``codeLabel`` for change warnings and list unguarded changes last.
    """
    folders = {}
    for path in report['files']:
        folders.setdefault(path.rsplit('/', 1)[0], []).append(path)
    for folder in sorted(folders):
        states = [report['files'][path]['state'] for path in folders[folder]]
        print(
            f"{paths.display(folder)}/  green {states.count('green')}  "
            f"stale {states.count('stale')}  failed {states.count('failed')}  "
            f"skipped {states.count('skipped')}", file=out)
        for path in folders[folder]:
            info = report['files'][path]
            name = paths.display(path.rsplit('/', 1)[-1])
            if info['state'] == 'failed':
                print(
                    f"  {name}: failed (recorded by {paths.display(info['worktree'])}, "
                    f"{paths.display(format(info['seconds'], '.1f'))} s)", file=out)
            elif info['state'] == 'stale':
                print(f"  {name}: stale ({info['reason']})", file=out)
            elif info['state'] == 'skipped':
                print(f"  {name}: " + (f"skipped (all {info['skipped']} tests skipped)" if info['skipped']
                                    else 'skipped (the file skipped itself at import)')
                      + (f', with unguarded {codeLabel} changes since then' if info['flag'] else ''), file=out)
            elif info['flag']:
                print(f'  {name}: green, but unguarded {codeLabel} changes since its pass', file=out)
            elif info['skipped']:
                print(f"  {name}: green, {info['skipped']} skipped", file=out)
    print_unguarded(report['unguarded'], out)


def status_command(root, board, pathStore, out, err, *, config):
    """Print each test file's state and whether the tree is all green; return 0, 1, 2 or 3. Runs and writes nothing.

    Prints the report of every file's state, the counts of green, skipped, failed, stale and no-record
    files, the environment line, then every file that is not green with its state. Status 0 requires every
    applicable file green and an accepted environment. Status 1 reports a gap or unaccepted environment;
    status 2 refuses invalid input; status 3 reports an empty graph.

    Promises:
    - Require a green result for every applicable file and an accepted environment. Refuse conflicting host declarations.
    - Report the number of partial tests included on this host without changing the verdict.
    """
    tree, ids = trees.read_worktree(root, config)
    try:
        config = with_skip_mark_leftout(tree, config)
    except ValueError as error:
        print(f'status: {paths.display(str(error))}', file=err)
        return 2
    if not board['seq']:
        reason = _board_file_reason(pathStore, config=config)
        reason = f'; {reason}' if reason else ''
        print('the graph is empty: nothing has been recorded for this repository and its test settings'
              f'{reason}', file=out)
        return 3
    markOut = sorted(config.get('ordinaryLeftOut', frozenset()))
    report = _on_host(board_report(board, tree, ids, config=config), config)
    render_board(report, out, codeLabel='package' if config['packagePrefix'] else 'code-root')
    if config.get('ordinaryLeftOut'):
        print(f"{len(config['ordinaryLeftOut'])} test file(s) left out by this platform's skip mark", file=out)
    misses = board.get(test_graph_store.MISS_KEY, [])
    if misses:
        print(f'misses: {len(misses)} stored, newest first (files that were green and failed):', file=out)
        print_misses(misses[::-1][:_SHOWN_MISSES], out)
        if len(misses) > _SHOWN_MISSES:
            print(f'  ({len(misses) - _SHOWN_MISSES} older not shown)', file=out)
    files = report['files']
    try:
        config = test_graph_environment.scope_plugins(config, files)
        config = test_graph_environment.with_rechecked_identities(root, config, board)
        environment = is_admitted(board, test_graph_environment.environment_fingerprint(root, config=config))
    except (OSError, RuntimeError, ValueError):
        environment = False
    rows, counts = [], dict.fromkeys(('green', 'skipped', 'failed', 'stale', 'no record'), 0)
    projection = project(
        board, files,
        lambda path, _board: '' if files[path]['state'] == 'green'
        else files[path]['reason'] or files[path]['state'],
        admitted=True)
    for path, info in sorted(files.items()):
        state = 'no record' if info['state'] == 'stale' and path not in board['files'] else info['state']
        counts[state] += 1
        if state == 'green':
            continue
        detail = f' ({info["reason"]})' if state == 'stale' else ''
        rows.append(f'  {paths.display(path)}  {state}{detail}')
    print(f'status: {len(files)} test file(s): ' + ', '.join(f'{name} {count}' for name, count in counts.items()),
          file=out)
    print(f"partial tests: {sum(info['reader_partial'] for info in files.values())}", file=out)
    skipped = config['skip_folder'] and config['testsPrefix'] + config['skip_folder'] + '/'
    listed = sum(test_graph_environment.is_listed(path, config=config) for path in tree)
    left = sum(bool(skipped) and paths.is_test_file(path, config) and path.startswith(skipped) for path in tree)
    print(f"graph table {config['hash'][:12]}: {len(config['roots'])} roots; {listed} test files listed; "
          f"{left} left out by skip_folder; {len(test_graph_environment.marking_canary_files(tree, config=config))} canary files", file=out)
    print('environment: ' + ('accepted by the graph' if environment else
                             'NOT accepted by the graph (run `run` to accept it before the release check)'), file=out)
    for path in markOut:
        print(f"left out by this platform's skip mark: {paths.display(path)}", file=out)
    if rows:
        print('not green:', file=out)
        print('\n'.join(rows), file=out)
    blocking = len(projection['gaps'])
    problems = blocking + (not environment)
    verdict = 'all green: every applicable test file is green'
    if problems:
        verdict = f'not all green: {blocking} file(s) not green' + (
            '' if environment else ', environment not accepted')
    if markOut:
        verdict += f"; {len(markOut)} test file(s) left out by this platform's skip mark"
    print(verdict, file=out)
    return 1 if problems else 0


def _board_file_reason(pathStore, *, config):
    """Explain a graph read without quoting arbitrary stored text."""
    board, reason = test_graph_store.read_store_file(Path(pathStore) / test_graph_store.GRAPH_NAME)
    if reason:
        return reason
    try:
        reason = test_graph_store.board_refusal(test_graph_store.expand_board(board), config=config)
    except ValueError as error:
        return str(error)
    except (AttributeError, KeyError, TypeError, RecursionError, MemoryError, OSError):
        return 'the graph file could not be checked'
    return f'the graph file fails a shape rule: {reason}' if reason else ''


def classify_file(collected, outcomes):
    """Return the result of one test file's run, as ``merge_run`` takes it (without seconds).

    A run is a pass only if every collected node id has a final outcome, none
    failed or errored, and at least one is a plain pass. ``xfailed`` and
    ``xpassed`` count as skips, like ``skipped``; a node id with no outcome, or
    any other outcome, is a failure. A file whose collected tests all skipped is ``skip``
    (not a pass, not a failure). A file with no collected test is a failure.

    Parameters
    ----------
    collected : list of str
        The node ids collected for the file.
    outcomes : dict
        ``{node id: final outcome}``, one of ``passed``, ``failed``, ``error``,
        ``skipped``, ``xfailed`` or ``xpassed`` (a failure in any phase is
        ``failed`` or ``error``).

    Returns
    -------
    dict
        ``{'outcome': 'pass', 'fail' or 'skip', 'skipped': count}``.
    """
    if not collected:
        return {'outcome': 'fail', 'skipped': 0}
    skipped = 0
    for nodeId in collected:
        final = outcomes.get(nodeId)
        if final in ('skipped', 'xfailed', 'xpassed'):
            skipped += 1
        elif final != 'passed':
            return {'outcome': 'fail', 'skipped': skipped}
    return {'outcome': 'pass' if len(collected) > skipped else 'skip', 'skipped': skipped}


def _file_marks(path, raw, config):
    """Return a test file's marks from its reader's ``file_marks`` hook, or None when its reader has none.

    Propagate an invalid declaration to the caller.
    """
    hook = getattr(languages.reader_for(path), 'file_marks', None)
    if hook is None:
        return None
    return hook(path, raw, config=config)


def with_skip_mark_leftout(tree, config):
    """Return ``config`` with ``ordinaryLeftOut``: the listed test files this host's skip marks leave out.

    Explicit declarations also apply when a roster decides membership; inferred skips apply without a roster.
    Computed from the ``tree`` bytes the caller has just read. Release paths never call it.

    Promises:
    - Return a copy of ``config`` with ``ordinaryLeftOut``: the listed test files in ``tree`` that this host's skip
      marks leave out.
    - Intersect explicit declarations with the roster, if present.
    """
    roster = config.get('ordinaryPlatform')
    leftOut = set()
    for path, raw in tree.items():
        if not test_graph_environment.is_listed(path, config=config):
            continue
        found = _file_marks(path, raw, config)
        if found and found['left_out'] and (roster is None or path in found['marks']):
            leftOut.add(path)
    leftOut = frozenset(leftOut)
    return dict(config, ordinaryLeftOut=leftOut)


def _newest_commit(board):
    """Return the commit of the record with the highest ``seq`` that knows its commit, or '' if none does."""
    records = [record for entry in board['files'].values() for rows in entry.values() for record in rows
               if record['commit']]
    return max(records, key=lambda record: record['seq'])['commit'] if records else ''


OBSERVATION_KEY = 'graph:observation'
_OBSERVATION = re.compile(r'v1:([0-9a-f]{64}):[0-9a-f]{64}')


def observation_backend(path, config):
    """Return the file's backend when it binds a result to installed inputs.

    Promises:
    - Return the runner that owns the test file when that runner binds results to an installed-input stamp;
      otherwise None.
    """
    if backend := paths.test_plugin(path, config):
        if getattr(runner_for(backend), 'observation_stamp', None) is not None:
            return backend
    return None


def observation_matches(backend, binding, root, config, stamps):
    """Check the binding against an installed-input stamp measured for this operation.

    Promises:
    - Return True when ``binding`` matches the backend's installed-input stamp measured once for this operation
      (cached in ``stamps``), or when there is no backend and no binding.
    - Return False for a malformed binding or a stamp the runner cannot measure.
    """
    if backend is None:
        return binding is None
    if not isinstance(binding, str) or (match := _OBSERVATION.fullmatch(binding)) is None:
        return False
    if backend not in stamps:
        try:
            stamps[backend] = runner_for(backend).observation_stamp(root, config=config)
        except (OSError, RuntimeError, ValueError):
            stamps[backend] = None
    return match[1] == stamps[backend]


def board_report(board, tree, ids, *, config, cache=None):
    """Return each test file's state in the working tree, and the unguarded list.

    The files are the ones in ``tree`` (never keys of the store). A record is "live" when its result key
    has the source key ``keys.result_keys`` makes from today's tree, and any installed-input binding still applies.
    A file is green
    when its best live record, the live pass or skip with the highest ``seq``, is a pass and
    no live fail record has a higher ``seq``; a pass for other content stays valid when a pass
    or failure for different content is recorded. It is ``skipped`` when that best record is a
    skip (every collected test skipped: not green, not failed, and not rerun at this content). It
    is failed when a live fail record has a higher ``seq`` than every live pass or skip.
    Otherwise it is stale (no pass yet, or every pass is for a key that differs). A green
    file with skips keeps its count. A green or skipped file with the guard marker shows a flag if unguarded
    package changes lie between the commit its record ran at and the tree (display only).

    The keys of today's tree are made once. The selector runs once per commit a flag or the unguarded list needs.

    Promises:
    - Return each listed file's current state and whether its reader's answer is partial.

    Parameters
    ----------
    board : dict
        A graph from ``read_board``.
    tree, ids : dict
        From ``trees.read_worktree``.

    Returns
    -------
    dict
        ``files``: ``{path: {'state', 'reason', 'skipped', 'seconds', 'worktree', 'flag',
        'record', 'reader_partial'}}`` with ``state`` one of ``green``, ``skipped``, ``stale``, ``failed``, and
        ``record`` the live record that makes the file so (a pass, a skip or a failure; else None);
        ``unguarded``: the ``(path, name)`` pairs the changes since the newest recorded commit leave unguarded;
        ``keys``: ``{test path: key}`` of today's tree; ``since``: callable giving the selector's answer for
        the changes since a commit, or None when that commit cannot be read.
        ``guard_globs``: the admitted matches by pattern for today's tree.

    ``cache`` (a dict, optional) keeps these answers across calls with the same ``tree`` and ``ids``.
    """
    cache = {} if cache is None else cache

    def today():
        if 'keys' not in cache:
            partial_tests = set()
            guard_globs = {}
            cache['keys'] = test_graph_keys.result_keys(tree, ids, config, partial_tests=partial_tests,
                                                       guard_globs=guard_globs)
            cache['guardGlobs'] = guard_globs
            cache['readerPartial'] = frozenset(partial_tests)
        return cache['keys']

    def since(commit):
        if ('since', commit) not in cache:
            old = select.read_revision(config['root'], commit, config) if commit else None
            cache['since', commit] = None if old is None else select.select_tests(old[0], tree, config)
        return cache['since', commit]

    keys = today()
    partial_tests = cache.get('readerPartial', ())
    files, stamps = {}, {}
    for path in sorted(path for path in tree if test_graph_environment.is_listed(path, config=config)):
        entry = board['files'].get(path, {})
        current = keys.get(path)
        goods = [(record, kind) for kind in ('pass', 'skip') for record in entry.get(kind, [])]
        backend = observation_backend(path, config)

        def differences(record):
            if current is None:
                return [f'test:{path}']
            held = record['key']
            binding = held.get(OBSERVATION_KEY)
            if binding is not None:
                held = {name: value for name, value in held.items() if name != OBSERVATION_KEY}
            changed = test_graph_keys.key_mismatch(held, current)
            if not changed and not observation_matches(backend, binding, config.get('root'), config, stamps):
                return [OBSERVATION_KEY]
            return changed

        state = green(board, path, lambda record, _kind: not differences(record))
        best = ((state['record'], state['state'] == 'green' and 'pass' or 'skip')
                if state['record'] is not None and state['state'] in ('green', 'skipped') else None)
        failed = state['record'] if state['state'] == 'failed' else None
        info = {
            'state': 'green', 'reason': '', 'skipped': 0, 'seconds': 0.0, 'worktree': '', 'flag': False,
            'record': None, 'reader_partial': path in partial_tests}
        if failed is not None:
            info.update(
                state='failed', reason='failed', seconds=failed['seconds'], worktree=failed['worktree'],
                record=failed)
        elif not goods:
            info.update(state='stale', reason='no pass yet')
        elif best is None:
            newest = max(goods, key=lambda item: item[0]['seq'])[0]
            differs = differences(newest)
            own = f'test:{path}' in differs or f'guards:{path}' in differs
            unresolved = [name[len('guard:'):] for name in differs
                          if name.startswith('guard:') and current is not None and current.get(name) == 'unresolved']
            info.update(state='stale', reason='installed inputs changed or were not recorded'
                        if OBSERVATION_KEY in differs else 'own file edited' if own else (
                'guard names no single definition: ' + ', '.join(unresolved) + ' (see `test_graph.py lookup`)'
                if unresolved else 'guarded definition changed'))
        else:
            record, kind = best
            moved = since(record['commit']) if (_file_marks(path, tree[path], config) or {}).get('guarded') else None
            info.update(
                state='green' if kind == 'pass' else 'skipped',
                skipped=record['skipped'], seconds=record['seconds'], worktree=record['worktree'],
                record=record,
                flag=moved is not None and any(
                    (unguarded[0].startswith(config['packagePrefix']) if config['packagePrefix']
                     else paths.kind(unguarded[0], config) == 'code')
                    for unguarded in moved['unguarded']))
        if issues := sorted(name.removeprefix('invalid:') for name in current or () if name.startswith('invalid:')):
            info.update(invalid_guard=True, reason=', '.join(test_graph_keys.guard_diagnostic(token) for token in issues))
        files[path] = info
    newest = since(_newest_commit(board))
    return {'files': files, 'unguarded': newest['unguarded'] if newest is not None else [],
            'keys': keys, 'since': since, 'guard_globs': cache.get('guardGlobs', {})}


def print_unguarded(unguarded, out):
    """Print the unguarded list (changed definitions no test guards); every string goes through ``_safe``.

    Promises:
    - Print nothing for an empty list; otherwise a heading and one line per changed definition no test guards, each
      string made safe to show.
    """
    if unguarded:
        print('unguarded changes (no test guards them):', file=out)
        for path, name in unguarded:
            print(f'  {paths.display(path)} {paths.display(name)}'.rstrip(), file=out)


def find_misses(report, tree, ids, results, worktreeName, *, config):
    """Return a record for each file that ``report`` showed green and ``results`` now shows failed.

    ``report`` is the ``board_report`` made before the run started anything, so the files are the ones
    the graph really called green. For each, ``select_tests(the commit its live pass ran at, tree)`` gives
    the changed definitions since that pass (the file was not selected, so one of them is the missing
    link); a definition no test guards is flagged. A pass whose commit is unknown or unreadable lists none.
    Every string is made printable and capped here, so the record passes ``_valid_board``; a list over 50
    keeps the first 50 and counts the rest in ``more``. The result is display data: nothing in it is ever
    opened or handed to a runner.

    Returns
    -------
    list of dict
        ``path``, ``commit``, ``worktree``, ``changed`` (``[path, name, unguarded]``
        items) and ``more``; ``merge_run`` adds ``seq``.
    """
    found = []
    for path in sorted(results):
        info = report['files'].get(path)
        if results[path]['outcome'] != 'fail' or info is None or info['state'] != 'green':
            continue
        commit = info['record']['commit']
        moved = report['since'](commit) or {'changed': [], 'unguarded': []}
        rows = {(path, qualName.removesuffix(facts.PROMISE_SUFFIX)): False
                for path, qualName, _status in moved['changed']}
        for pair in moved['unguarded']:
            rows[tuple(pair)] = True
        shown = [[paths.display(item[0])[:400], paths.display(item[1])[:200], flag]
                 for item, flag in rows.items()]
        found.append({
            'path': path, 'commit': commit, 'worktree': worktreeName,
            'changed': shown[:test_graph_store.MAX_MISS_DEFS], 'more': max(0, len(shown) - test_graph_store.MAX_MISS_DEFS)})
    return found


def print_misses(misses, out):
    """Print one block per miss; every string goes through ``_safe``. A miss from ``run`` has no ``seq`` yet.

    Promises:
    - Print one block per miss: the file, its run (when saved) and worktree, then each change since its pass,
      marking with ``*`` a change no test guards, and a count of changes not listed; every string made safe to show.
    """
    for miss in misses:
        where = (f"run {miss['seq']}, " if 'seq' in miss else '') + f"worktree {paths.display(miss['worktree'])}"
        print(f"miss: {paths.display(miss['path'])} was green, failed ({where})", file=out)
        count = len(miss['changed']) + miss['more']
        print(f"  changed since its pass ({count}); * marks a change no test guards:", file=out)
        for path, name, unguarded in miss['changed']:
            print(f"    {'*' if unguarded else ' '} {paths.display(path)} {paths.display(name)}".rstrip(),
                  file=out)
        if miss['more']:
            print(f"    ... and {miss['more']} more", file=out)


def environment_scope(fingerprint, backends):
    """Leave out the runner identities of runners outside ``backends``.

    Promises:
    - Return the fingerprint with its runner identities and runner-file digests kept only for runners in ``backends``;
      other programs stay.
    - Return the fingerprint unchanged when it holds no runner identity.
    """
    value = fingerprint.get('programs', '')
    if '@runner:' not in value:
        return fingerprint
    programs = test_graph_environment.fingerprint_programs(fingerprint)
    kept = {key: identity for key, identity in programs.items()
            if not key.startswith(_RUNNER_PREFIXES) or key.split(':', 1)[1] in backends}
    return {**fingerprint, 'programs': json.dumps(kept, sort_keys=True, separators=(',', ':'))}


_RUNNER_PREFIXES = ('@runner:', '@files:')


def without_runner_files(fingerprint):
    """Return ``fingerprint`` without the digests of Cairn's runner files.

    Promises:
    - Return the fingerprint with every ``@files:`` entry of ``programs`` removed; the rest is unchanged.
    """
    programs = test_graph_environment.fingerprint_programs(fingerprint)
    if not any(key.startswith('@files:') for key in programs):
        return fingerprint
    kept = {key: identity for key, identity in programs.items() if not key.startswith('@files:')}
    return {**fingerprint, 'programs': json.dumps(kept, sort_keys=True, separators=(',', ':'))}


def _on_host(report, config):
    """Drop the files the host roster does not flag for this host, and any file its skip mark leaves out, from a
    graph report (no roster and no left-out file: unchanged)."""
    hostFiles = config.get('ordinaryPlatform')
    leftOut = config.get('ordinaryLeftOut', frozenset())
    if hostFiles is None and not leftOut:
        return report
    return dict(report, files={path: info for path, info in report['files'].items()
                               if (hostFiles is None or path in hostFiles) and path not in leftOut})


def is_admitted(board, fingerprint, *, ignore_runner_files=False):
    """Use the existing acceptance stamps for only the runners the fingerprint names.

    Promises:
    - Admit the environment only when, for each runner identity in the fingerprint, an accepted environment
      matches it, its runner-file digest and the shared parts (``deps``, ``python``, ``config``, the table's programs)
      exactly; with no runner identity, when an accepted environment matches the shared parts.
    - With ``ignore_runner_files``, leave the runner-file digests out of the comparison.
    """
    if board.get('format', test_graph_store.FORMAT) < 8:
        return False
    if ignore_runner_files:
        fingerprint = without_runner_files(fingerprint)
    backends = {key.removeprefix('@runner:') for key in test_graph_environment.fingerprint_programs(fingerprint) if key.startswith('@runner:')}
    entries = [{key: value for key, value in entry.items() if key != 'seq'} for entry in board['fingerprints']]
    if ignore_runner_files:
        entries = [without_runner_files(entry) for entry in entries]
    if not backends:
        return any(environment_scope(entry, ()) == environment_scope(fingerprint, ()) for entry in entries)
    return all(any(environment_scope(entry, (backend,)) == environment_scope(fingerprint, (backend,))
                   for entry in entries) for backend in backends)
