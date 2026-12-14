# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The ``status`` command and the standard-library rules for the status of graph results.

The project adapters own candidate verification, selection and release
admission. This module owns the read-only projection of saved results into
green, skipped, failed and stale files, and the verdict over a required set. ``status_command`` and
``render_board`` hold everything only ``status`` uses; they reach the store's helpers when called.
"""

from __future__ import annotations


def green(board: dict, path: str, unchanged) -> dict:
    """Classify one file's records using ``unchanged(record, kind)`` as input proof.

    ``unchanged(record, kind)`` must return true only when the selector proves that the
    record's inputs still apply to the current candidate. The newest live
    pass/skip and failure sequence determine the state, matching graph rules.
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
    """Print the report as plain text by folder; every stored or read string goes through ``_safe``.

    Per folder: the counts of green, stale, failed and skipped files, then each file
    that is not plainly green (with its reason, the recording worktree and
    seconds for a failure, the skip count, or the unguarded flag); then the
    unguarded list.
    """
    from . import select, store
    folders = {}
    for path in report['files']:
        folders.setdefault(path.rsplit('/', 1)[0], []).append(path)
    for folder in sorted(folders):
        states = [report['files'][path]['state'] for path in folders[folder]]
        print(
            f"{select.display(folder)}/  green {states.count('green')}  "
            f"stale {states.count('stale')}  failed {states.count('failed')}  "
            f"skipped {states.count('skipped')}", file=out)
        for path in folders[folder]:
            info = report['files'][path]
            name = select.display(path.rsplit('/', 1)[-1])
            if info['state'] == 'failed':
                print(
                    f"  {name}: failed (recorded by {select.display(info['worktree'])}, "
                    f"{select.display(format(info['seconds'], '.1f'))} s)", file=out)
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
    store._print_unguarded(report['unguarded'], out)


def status_command(root, board, pathStore, out, err, *, config):
    """Print each test file's state and whether the tree is all green; return 0, 1, 2 or 3. Runs and writes nothing.

    Prints the report of every file's state, the counts of green, skipped, failed, stale and no-record
    files, the environment line, then every file that is not green with its state and, if accepted, the
    reason. Status 0 only if every listed test file is green, or skipped or failed and named for this
    platform in ``graph_accepted.txt``, and this environment is one the graph accepted. Status 1: any
    stale or no-record file, any skipped or failed file not accepted, or an unaccepted environment.
    Status 2: a malformed accepted file or an unexpected failure. Status 3: an empty graph. An accepted
    entry for a file that is green or not in the tree is a warning only. The accepted file never makes a
    file green, and ``run`` never reads it. Every string from the tree or the accepted file is printed
    through ``_safe``.

    Promises:
    - Report the number of partial tests included on this host without changing the verdict.
    """
    from . import select, store
    try:
        accepted = store.read_accepted(root, config=config, err=err)
    except ValueError as error:
        print(f'status: {select.display(str(error))}', file=err)
        return 2
    if not board['seq']:
        reason = store._board_file_reason(pathStore, config=config)
        reason = f'; {reason}' if reason else ''
        print('the graph is empty: nothing has been recorded for this repository and its pytest settings'
              f'{reason}', file=out)
        return 3
    tree, ids = select.read_worktree(root, config)
    config = store._with_skip_mark_leftout(tree, config)
    markOut = sorted(config.get('ordinaryLeftOut', frozenset()))
    report = store._on_host(store.board_report(board, tree, ids, config=config), config)
    render_board(report, out, codeLabel='package' if config['packagePrefix'] else 'code-root')
    if config.get('ordinaryLeftOut'):
        print(f"{len(config['ordinaryLeftOut'])} test file(s) left out by this platform's skip mark", file=out)
    misses = board.get(store._MISS_KEY, [])
    if misses:
        print(f'misses: {len(misses)} stored, newest first (files that were green and failed):', file=out)
        store._print_misses(misses[::-1][:_SHOWN_MISSES], out)
        if len(misses) > _SHOWN_MISSES:
            print(f'  ({len(misses) - _SHOWN_MISSES} older not shown)', file=out)
    files = report['files']
    try:
        config = store._scope_plugins(config, files)
        if store._uses_pytest(config) and config.get('python_interpreter'):
            stamp, measured = store._read_project_python(root, config, board)
            if stamp and stamp.get('roots') is None:
                print('the project Python installation cannot be checked without execution', file=out)
            config = {**config, 'project_python_stamp': stamp if measured is not None else None}
            environment = measured is not None and store._is_admitted(
                board, store._ordinary_fingerprint(root, config=config, measured=measured))
        else:
            environment = store._is_admitted(board, store._ordinary_fingerprint(root, config=config))
    except (OSError, RuntimeError, ValueError):
        environment = False
    rows, counts = [], dict.fromkeys(('green', 'skipped', 'failed', 'stale', 'no record'), 0)
    projection = project(
        board, files,
        lambda path, _board: '' if (
            files[path]['state'] == 'green' or
            files[path]['state'] in ('skipped', 'failed') and accepted.get(path) is not None)
        else files[path]['reason'] or files[path]['state'],
        admitted=True)
    for path, info in sorted(files.items()):
        state = 'no record' if info['state'] == 'stale' and path not in board['files'] else info['state']
        counts[state] += 1
        if state == 'green':
            continue
        reason = accepted.get(path) if state in ('skipped', 'failed') else None
        detail = f' ({info["reason"]})' if state == 'stale' else ''
        shown = f'accepted: {select.display(reason)}' if reason is not None else 'NOT accepted'
        rows.append(f'  {select.display(path)}  {state}{detail}  {shown}')
    print(f'status: {len(files)} test file(s): ' + ', '.join(f'{name} {count}' for name, count in counts.items()),
          file=out)
    print(f"partial tests: {sum(info['reader_partial'] for info in files.values())}", file=out)
    skipped = config['skip_folder'] and config['testsPrefix'] + config['skip_folder'] + '/'
    listed = sum(store._is_listed(path, config=config) for path in tree)
    left = sum(bool(skipped) and select.is_test_file(path, config) and path.startswith(skipped) for path in tree)
    print(f"graph table {config['hash'][:12]}: {len(config['roots'])} roots; {listed} test files listed; "
          f"{left} left out by skip_folder; {len(store._general_files(tree, config=config))} canary files", file=out)
    print('environment: ' + ('accepted by the graph' if environment else
                             'NOT accepted by the graph (run `run` to accept it before the release check)'), file=out)
    for path in markOut:
        print(f"left out by this platform's skip mark: {select.display(path)}", file=out)
    if rows:
        print('not green:', file=out)
        print('\n'.join(rows), file=out)
    leftOut = config.get('ordinaryPlatform')
    for path in sorted(accepted):
        if leftOut is not None and path in tree and path not in leftOut:
            continue
        if path not in files or files[path]['state'] == 'green':
            reason = ('not in the tree or left out by its platform skip mark' if path not in files
                      else 'it is green')
            print(f'warning: stale acceptance: {select.display(path)} ({reason})', file=out)
    blocking = len(projection['gaps'])
    problems = blocking + (not environment)
    verdict = 'all green: every test file is green or accepted for this platform'
    if problems:
        verdict = f'not all green: {blocking} file(s) not green or accepted' + (
            '' if environment else ', environment not accepted')
    if markOut:
        verdict += f"; {len(markOut)} test file(s) left out by this platform's skip mark"
    print(verdict, file=out)
    return 1 if problems else 0
