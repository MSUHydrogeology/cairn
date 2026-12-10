# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Name tests whose declared promises or test inputs changed, run the ones that are not green and record the results.

  python test_graph.py init
  python test_graph.py select [BASE [HEAD]] [--long]
  python test_graph.py coverage [BASE [HEAD]] [--current]
  python test_graph.py lookup OWNER
  python test_graph.py coupling [--strict]
  python test_graph.py replay --commits FILE [--junit FILE]
  python test_graph.py status
  python test_graph.py run [--preview] [--full] [--maintainer-approved N] [--retry] [-n N]
  python test_graph.py run --resume [--files PATH ...]
  python test_graph.py run --release-spot-check [--seed N]
  python test_graph.py certify [--release]
  python test_graph.py roster check|list|cert-files|release-only ...

This module parses one command line and hands each verb to the code that owns it: the selector in ``select.py``
(``init``, ``select``, ``coverage``, ``lookup``, ``replay``) and the store and runner in ``store.py`` (``status``,
``run``, ``certify``, ``roster``). Each verb keeps the exit codes it had as a separate command.

Promises:
- Parse one command line and hand each verb to the code that owns it: the selector verbs to ``select.py`` and the store and runner verbs to ``store.py``.
- Give each verb the exit codes it had as a separate command.
- Stop with one named line and status 2 when the session kernel (``_session/`` in the tool folder) is missing or linked.
"""
import argparse
import os
import sys
import time
from contextlib import nullcontext
from pathlib import Path

from . import coupling, launcher, plugins as test_graph_plugins, select
from .. import languages
from . import store

_SELECTOR_VERBS = ('init', 'select', 'coverage', 'lookup', 'replay', 'coupling')


def _build_parser():
    """Build the one parser: the selector verbs first, then the store and runner verbs."""
    parser = argparse.ArgumentParser(prog='test_graph', description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='verb', required=True)
    init = sub.add_parser('init', help="append a default [tool.test_graph] table to the repository's pyproject.toml")
    init.add_argument('--plugin', choices=[name for name, spec in test_graph_plugins.PLUGINS.items()
                                          if spec.declaration_extension])
    init.add_argument('--setup', help='tracked setup file for the native plugin')
    init.add_argument('--canary', action='append', help='native canary test file; repeat to name more')
    init.add_argument('--tests-root', help='tests root when initializing a native plugin')
    init.add_argument('--source-root', action='append', help='source or case root; repeat to name more')
    selectParser = sub.add_parser('select', help='name the test files that guard a change')
    selectParser.add_argument('base', nargs='?', default='HEAD')
    selectParser.add_argument('head', nargs='?', default=select._WORKTREE)
    selectParser.add_argument('--long', action='store_true', help='also list the paths behind each trusted-list line')
    coverage = sub.add_parser('coverage', help='name tests and check explicit promise coverage')
    coverage.add_argument('base', nargs='?')
    coverage.add_argument('head', nargs='?')
    coverage.add_argument('--current', action='store_true', help='report current gaps without comparing a base')
    couple = sub.add_parser('coupling', help="report each test's private reach and missing guard list; starts no test")
    couple.add_argument('--strict', action='store_true',
                        help='exit 1 on private reach, a missing guard list or a scan failure')
    lookup = sub.add_parser('lookup', help='find tests for a source owner')
    lookup.add_argument('owner')
    replay = sub.add_parser('replay', help='measure select over a list of commits')
    replay.add_argument('--commits', required=True, help='file with one revision per line')
    replay.add_argument('--junit', help='junit XML report, for the seconds of each selection')
    sub.add_parser('status', help='show which test files are green, stale or failed')
    parserCertify = sub.add_parser('certify', help='say from the records whether this tree is releasable; runs no test')
    parserCertify.add_argument('--release', action='store_true', help='check exact release certification receipts')
    parserRoster = sub.add_parser('roster', help='list or check Cairn’s test roster: '
                                  'check, list [TIER] [--json], cert-files [--host H], release-only [--host H]')
    parserRoster.add_argument('rest', nargs=argparse.REMAINDER, help='the roster module’s own arguments')
    parserRun = sub.add_parser('run', help='run the test files that are not green and record the results')
    selection = parserRun.add_mutually_exclusive_group()
    selection.add_argument('--full', action='store_true', help='run every ordinary test file or build the first release roster')
    selection.add_argument('--files', nargs='+', metavar='PATH',
                           help='run only these tracked tests (root-relative paths with /) and required canaries')
    selection.add_argument('--release-spot-check', action='store_true',
                           help='shuffle one 10 percent sample of this host’s green release files')
    parserRun.add_argument('--retry', action='store_true', help='also rerun the files that failed or skipped at this content')
    parserRun.add_argument('--preview', action='store_true', help='show the launch preparation without running or writing')
    parserRun.add_argument('--resume', action='store_true', help='validate and resume previously saved ordinary work')
    parserRun.add_argument('--maintainer-approved', type=int, default=None, metavar='N',
                           help='the number of test files in the Maintainer\'s approval of this host and exact list '
                                '(over the routine limit, the whole graph, or --full)')
    parserRun.add_argument('-n', dest='workers', type=int, default=None, help='xdist workers, 1 to 64')
    parserRun.add_argument('--spot', type=int, default=None, help='also rerun N green files chosen at random, 1 to 50')
    parserRun.add_argument('--seed', type=int, default=None, help='repeat a spot check using its recorded seed')
    parserRun.add_argument('--certification', action='store_true', help='record release certification evidence')
    parserRun.add_argument('--collect-roster', action='store_true', help='collect the exact release roster')
    parserRun.add_argument('--cross-platform', action='store_true',
                           help='filter the requested files and canaries to this host’s test roster')
    parserRun.add_argument('--launcher', metavar='NAME', default=None,
                           help='run the whole graph through the named launcher (listed in [tool.test_graph] '
                                'launchers, named by the host setting CAIRN_LAUNCHER_<NAME>); nothing is saved here')
    parserRun.add_argument('--new-environment', action='store_true',
                           help='run although the environment differs from the accepted one; the canary runs first')
    return parser


def _selector_command(args, out, err, start):
    """Run a selector verb (``init``, ``select``, ``coverage``, ``lookup``, ``replay``)."""
    if args.verb == 'init':
        try:
            startPath = select.tool_folder() if start is None else start
            if args.plugin:
                if not args.setup or not args.canary:
                    raise ValueError('--plugin needs --setup and at least one --canary')
                root, roots, pythonpath, canary, created = select.init_table(
                    startPath, plugin=args.plugin, setup=args.setup, native_canaries=args.canary,
                    tests_root=args.tests_root, source_roots=args.source_root)
            else:
                if any((args.setup, args.canary, args.tests_root, args.source_root)):
                    raise ValueError('native init settings need --plugin')
                root, roots, pythonpath, canary, created = select.init_table(startPath)
        except (OSError, ValueError) as error:
            print(f'refused: {error}', file=err)
            return 2
        print(f"wrote [tool.test_graph] to {root / 'pyproject.toml'}: roots {', '.join(roots)}"
              + (f"; pythonpath {', '.join(pythonpath)}" if pythonpath else '')
              + (f'; canary folder {roots[0]}/{canary}' if canary else '')
              + (' (created with one import test; commit it)' if created else '')
              + (f"; {args.plugin} canaries {', '.join(args.canary)}" if args.plugin else ''),
              file=out)
        return 0
    try:
        config = select.load_config(select.tool_folder() if start is None else start)
    except ValueError as error:
        print(f'refused: {error}', file=err)
        return 2
    root = config['root']
    if args.verb == 'coupling':
        try:
            return coupling.report(root, config, out, strict=args.strict)
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {type(error).__name__}', file=err)
            return 2
    if args.verb == 'replay':
        return select._replay(root, args.commits, args.junit, out, err, config)
    if args.verb == 'coverage' and args.current and args.base is not None:
        print('refused: --current does not take a revision range', file=err)
        return 2
    declarations = args.verb in ('coverage', 'lookup')
    current = args.verb == 'lookup' or args.verb == 'coverage' and args.current
    sides = [select._WORKTREE] if current else [
        'HEAD' if args.base is None else args.base,
        select._WORKTREE if args.head is None else args.head,
    ]
    if any(side != select._WORKTREE and (not side or side.startswith('-')) for side in sides):
        print('refused: a revision may not start with "-"', file=err)
        return 2
    shas = []
    for side in sides:
        sha = None if side == select._WORKTREE else select._verify_revision(root, side)
        if side != select._WORKTREE and sha is None:
            print(f'refused: {select._safe(side)} is not a commit here', file=err)
            return 2
        shas.append(sha)
    scope = languages.reuse_source_analysis() if args.verb == 'select' and shas[0] != shas[1] else nullcontext()
    with scope:
        try:
            listings = [
                (select.list_worktree(root, config, err, declarations=True) if declarations else select.list_worktree(root, config, err))
                if sha is None else select._list_revision(root, sha)
                for sha in shas
            ]
            oldListings = {} if current else listings[0]
            oldTree, newTree = select.build_trees(root, oldListings, listings[-1], None in shas, config)
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        try:
            if declarations:
                return select._coverage_module().report(
                    config, shas, oldListings, listings[-1], oldTree, newTree, out, err,
                    current=current, owner=args.owner if args.verb == 'lookup' else None,
                )
            return select._print_selection(select.select_tests(oldTree, newTree, config, None in shas), out, err, config,
                                    long=args.long)
        except Exception as error:  # a crash must never look like "nothing to run"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2


def _through_launcher(args, root, config, out, err):
    """Hand the whole ``run`` command and the commit it was run at to the launcher; save nothing here."""
    if args.certification or args.collect_roster or args.cross_platform:
        print('usage: --launcher excludes --certification, --collect-roster and --cross-platform; '
              'certification reads only this host\'s own graph', file=err)
        return 2
    try:
        commit = select._verify_revision(root, 'HEAD')
        if commit is None:
            raise ValueError('commit the test inputs before running the graph through a launcher')
        return launcher.run(args.launcher, root, config, commit, launcher.forwarded(args), out, err)
    except (OSError, RuntimeError, ValueError) as error:
        print(f'refused: {select._safe(str(error))}', file=err)
        return 2


def _store_command(args, out, err, start):
    """Run a store or runner verb (``status``, ``run``, ``certify``, ``roster``)."""
    release_spot = getattr(args, 'release_spot_check', False)
    if release_spot and (args.retry or args.preview or args.resume or args.maintainer_approved is not None
                         or args.workers is not None or args.spot is not None
                         or args.certification or args.collect_roster or args.cross_platform
                         or args.launcher is not None):
        print('usage: --release-spot-check may only be combined with --seed', file=err)
        return 2
    candidate = None
    pathStart = select.tool_folder() if start is None else Path(start).resolve()
    try:
        if release_spot or getattr(args, 'release', False) or getattr(args, 'certification', False):
            directory = pathStart.parent if pathStart.is_file() else pathStart
            top = select._git_read().run_git(str(directory), ('rev-parse', '--show-toplevel'))
            if not top.ok or not top.stdout:
                raise ValueError('the certification checkout does not identify a Git root')
            candidate = store._release_support().open_candidate(Path(os.fsdecode(top.stdout.rstrip(b'\r\n'))))
        config = select.load_config(pathStart)
        if candidate is not None and config['root'].resolve() != candidate.root:
            raise ValueError('the graph settings belong to a different checkout')
        if args.verb == 'run':
            # a tool folder that is no module path is refused before the store is touched
            languages.runner_for('pytest').plugin_module(config)
    except (ValueError, OSError, RuntimeError) as error:
        print(f'refused: {select._safe(str(error))}', file=err)
        return 2
    root = config['root']
    if args.verb == 'roster':
        try:
            roster = store._roster(root)
            if roster is None:
                raise ValueError('this check requires Cairn’s test roster')
            return roster.main(args.rest, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
                               out=out, err=err)
        except SystemExit as stop:
            return stop.code if isinstance(stop.code, int) else 2
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'refused: {select._safe(str(error))}', file=err)
            return 2
    if args.verb == 'run' and not release_spot:
        if args.certification and (args.preview or args.resume or args.maintainer_approved is not None):
            print('usage: ordinary preview, resume and approval options cannot be used for certification', file=err)
            return 2
        if args.resume and (args.full or args.retry or args.spot is not None or args.workers is not None):
            print('usage: --resume uses the saved run options', file=err)
            return 2
        if args.workers is not None and not 1 <= args.workers <= 64:
            print('usage: -n must be from 1 to 64', file=err)
            return 2
        if args.maintainer_approved is not None and not 1 <= args.maintainer_approved <= store._MAX_PATHS:
            print(f'usage: --maintainer-approved takes the approved number of test files, 1 to {store._MAX_PATHS}',
                  file=err)
            return 2
        if args.spot is not None and not (1 <= args.spot <= store._MAX_SPOT and not args.full):
            print(f'usage: --spot must be from 1 to {store._MAX_SPOT}, and not with --full',
                  file=err)
            return 2
        if args.files is not None and args.spot is not None:
            print('usage: --files excludes --spot', file=err)
            return 2
        if args.collect_roster and not args.certification:
            print('usage: --collect-roster requires --certification', file=err)
            return 2
        if args.cross_platform and (args.files is None or args.certification):
            print('usage: --cross-platform requires --files; certification uses the host roster automatically', file=err)
            return 2
        if args.certification and ((args.files is None and not args.full) or args.spot is not None
                                   or args.workers is not None or (args.full and args.collect_roster)):
            print('usage: --certification requires --files or --full and excludes --spot and -n; '
                  '--collect-roster requires --files', file=err)
            return 2
        if args.seed is not None and not (args.spot is not None and 0 <= args.seed < store._MAX_SEED):
            print(f'usage: --seed goes with --spot and is from 0 to {store._MAX_SEED - 1}', file=err)
            return 2
        if args.launcher is not None:
            return _through_launcher(args, root, config, out, err)
        store._RUN_TOTALS.clear()
        started, exit_status = time.time(), 2
        try:
            if candidate is not None:
                exit_status = store.run_command(root, args.full, args.workers, out, err, args.retry, args.spot, args.seed,
                                          config=config, named=args.files, candidate=candidate,
                                          collect_roster=args.collect_roster)
            else:
                ordinary = dict(config, ordinaryNewEnvironment=args.new_environment,
                                ordinaryPlatform=store._platform_files(root) if args.cross_platform else store._host_roster(root),
                                ordinaryReleaseOnly=store._release_only_files(root), ordinaryStrict=args.cross_platform)
                exit_status = store._run_ordinary(root, args.full, args.workers, out, err, args.retry, args.spot, args.seed,
                                            config=ordinary, named=args.files, preview=args.preview,
                                            approved=args.maintainer_approved, resume=args.resume)
            return exit_status
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            reason = select._safe(str(error)) if isinstance(error, ValueError) else type(error).__name__
            print(f'run failed: {reason}', file=err)
            return 2
        finally:
            if not args.preview:
                store._log_run(root, started, time.time(), exit_status)
    try:
        pathStore = store.find_store(root)
        if pathStore is None:
            print('refused: no usable store for this repository', file=err)
            return 3
        board = store.read_board(pathStore, store.pytest_hash(root, config=config), config=config)
        if not release_spot and candidate is None:
            config = dict(config, ordinaryPlatform=store._host_roster(root))
        if release_spot:
            if args.seed is not None and not 0 <= args.seed < store._MAX_SEED:
                print(f'usage: --seed is from 0 to {store._MAX_SEED - 1}', file=err)
                return 2
            return store._run_release_spot_check(candidate, board, pathStore, args.seed, out, err, config=config)
        if args.verb == 'certify':
            if candidate is not None:
                return store._release_verdict(candidate, board, pathStore, out, err, config)
            return store.certify_command(root, board, pathStore, out, err, config=config)
        if not board['seq']:
            reason = store._board_file_reason(pathStore, config=config)
            reason = f'; {reason}' if reason else ''
            print('the graph is empty: nothing has been recorded for this repository and its pytest settings'
                  f'{reason}', file=out)
            return 0
        with languages.reuse_source_analysis():
            tree, ids = select.read_worktree(root, config)
            config = store._with_skip_mark_leftout(tree, config)
            store.render_board(store._on_host(store.board_report(board, tree, ids, config=config), config), out,
                         codeLabel='package' if config['packagePrefix'] else 'code-root')
        if config.get('ordinaryLeftOut'):
            print(f"{len(config['ordinaryLeftOut'])} test file(s) left out by this platform's skip mark", file=out)
        misses = board.get(store._MISS_KEY, [])
        if misses:
            print(f'misses: {len(misses)} stored, newest first (files that were green and failed):', file=out)
            store._print_misses(misses[::-1][:store._SHOWN_MISSES], out)
            if len(misses) > store._SHOWN_MISSES:
                print(f'  ({len(misses) - store._SHOWN_MISSES} older not shown)', file=out)
    except (OSError, RuntimeError, ValueError, MemoryError) as error:
        print(f'status failed: {type(error).__name__}', file=err)
        return 2
    return 0


def main(argv=None, out=None, err=None, start=None):
    """Run the command line; return the exit status.

    Every command first reads the ``[tool.test_graph]`` table (``select.load_config``, from ``start``, default
    the folder that holds the tools); a missing or bad table is status 2, before the store is looked at. The
    repository it reads is the one that holds the table.

    ``select`` prints the selected test paths to ``out``; the unguarded list,
    the fallbacks and the not-analyzed paths go to ``err``. A revision that
    starts with ``-`` or does not verify is refused with status 2.

    ``status`` prints each test file's state and writes nothing, not even the
    store folder. Status 0: printed (an empty graph says so); 2: usage or an
    unexpected failure; 3: the store was refused (not a repository, not its top folder, a link).

    ``roster ...`` passes its arguments to the test roster module (``check``, ``list``, ``cert-files``,
    ``release-only``) and refuses when ``pyproject.toml`` has no ``[tool.test_graph_roster]`` table.

    ``certify`` says whether the tree is releasable from the records, without running a test (see
    ``certify_command``). ``run [--full] [--retry] [--spot N [--seed S]] [-n N]`` selects, runs and
    records (see ``run_command``). ``--files PATH ...`` bounds the run to named files and eligible canaries.
    Status 0: every
    file this command started passed or skipped, or it started none; 1: a file it started failed; 2: usage or an unexpected failure; 4: nothing was
    recorded (store refused, write failed, the run was discarded, an environment not accepted).
    Status 3: a plain run on an empty graph, refused (the store folder is not made for it).

    Promises:
    - ``coupling`` reports each test's private reach and missing guard list, language by language, and starts no test.
    - ``coverage`` reports candidate tests for implementation changes and
      diagnoses gaps in explicit guards. An incomplete comparison exits 2.
    - ``lookup`` explains each candidate test's explicit guard, resolved import
      or direct caller relationship. An ambiguous owner lists its candidates.
    - Both commands read source without starting pytest or writing evidence.
    - The handoff report identifies shared setup edits for a decision about
      which named tests to run.
    """
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 2
    try:
        select.session_kernel()
    except RuntimeError as refusal:
        print(f'test graph: {refusal}', file=err)
        return 2
    if args.verb in _SELECTOR_VERBS:
        return _selector_command(args, out, err, start)
    return _store_command(args, out, err, start)
