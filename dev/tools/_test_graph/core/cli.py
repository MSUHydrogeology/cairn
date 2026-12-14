# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Name tests whose declared promises or test inputs changed, run the ones that are not green and record the results.

  python test_graph.py init
  python test_graph.py select [BASE [HEAD]]
  python test_graph.py coverage [BASE [HEAD]] [--current]
  python test_graph.py lookup OWNER
  python test_graph.py coupling [--strict]
  python test_graph.py replay --commits FILE
  python test_graph.py status
  python test_graph.py run [--preview] [--full] [--maintainer-approved N] [--retry] [-n N]
  python test_graph.py run --resume [--files PATH ...]
  python test_graph.py run --release-spot-check [--seed N]
  python test_graph.py run --release
  python test_graph.py roster check|list|release-files|release-only ...

This module parses one command line and hands each verb to the module that owns it: ``init`` to ``initialize.py``,
``select`` and ``replay`` to ``select.py``, ``coverage`` and ``lookup`` to ``coverage.py``, ``coupling`` to
``coupling.py``, ``status`` to ``status.py``, ``run`` to ``run.py`` (``run --release`` and its spot check to
``release.py``) and ``roster`` to ``roster.py``. Each verb keeps the exit codes it had as a separate command.

Promises:
- Parse one command line and hand each verb to the module that owns it.
- Give each verb the exit codes it had as a separate command.
- Stop with one named line and status 2 when the session kernel (``_session/`` in the tool folder) is missing or linked.
"""
import argparse
import os
import sys
import time
from pathlib import Path

from . import config as test_graph_config, coupling, coverage as test_graph_coverage, initialize, launcher, paths, release, run, select, status, store, trees
from .. import languages

_SELECTOR_VERBS = ('init', 'select', 'coverage', 'lookup', 'replay', 'coupling')


def _build_parser():
    """Build the one parser: the selector verbs first, then the store and runner verbs."""
    parser = argparse.ArgumentParser(prog='test_graph', description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='verb', required=True)
    init = sub.add_parser('init', help="append a default [tool.test_graph] table to the repository's pyproject.toml")
    init.add_argument('--plugin', choices=[name for name in languages.BACKENDS
                                          if languages.test_files(name).declaration_extension])
    init.add_argument('--convert', action='store_true',
                      help="move an older table's top-level language keys into each language's "
                           '[tool.test_graph.plugins.<name>] entry, then convert an older saved graph as the next run '
                           'would')
    init.add_argument('--setup', help='tracked setup file for the native plugin')
    init.add_argument('--canary', action='append', help='native canary test file; repeat to name more')
    init.add_argument('--tests-root', help='tests root when initializing a native plugin')
    init.add_argument('--source-root', action='append', help='source or case root; repeat to name more')
    selectParser = sub.add_parser('select', help='name the development test files that guard a change')
    selectParser.add_argument('base', nargs='?', default='HEAD')
    selectParser.add_argument('head', nargs='?', default=paths.WORKTREE)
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
    sub.add_parser('status', help='show which test files are green, stale or failed, and whether the tree is all '
                                  'green or accepted (exit 0, or 1 not all green, 2 malformed accepted file, '
                                  '3 empty graph); runs no test')
    parserRoster = sub.add_parser('roster', help='list or check Cairn’s test roster: '
                                  'check, list [TIER] [--json], release-files [--host H], release-only [--host H]')
    parserRoster.add_argument('rest', nargs=argparse.REMAINDER, help='the roster module’s own arguments')
    parserRun = sub.add_parser('run', help='run the test files that are not green and record the results')
    selection = parserRun.add_mutually_exclusive_group()
    selection.add_argument('--full', action='store_true', help='run every ordinary test file')
    selection.add_argument('--files', nargs='+', metavar='PATH',
                           help='run only these tracked tests (root-relative paths with /) and required canaries')
    selection.add_argument('--release', action='store_true',
                           help="run only this host's stale release-only files on the exact committed checkout "
                                'with the release Python, then report whether every release file is green')
    selection.add_argument('--release-spot-check', action='store_true',
                           help='rerun one shuffled 10 percent sample of this host’s green release files; '
                                'writes nothing')
    parserRun.add_argument('--retry', action='store_true', help='also rerun the files that failed or skipped at this content')
    parserRun.add_argument('--preview', action='store_true', help='show the launch preparation without running or writing')
    parserRun.add_argument('--resume', action='store_true', help='validate and resume previously saved ordinary work')
    parserRun.add_argument('--maintainer-approved', type=int, default=None, metavar='N',
                           help='the number of test files in the Maintainer\'s approval of this host and exact list '
                                '(over the routine limit, the whole graph, or --full)')
    parserRun.add_argument('-n', dest='workers', type=int, default=None, help='parallel workers, for a runner that offers them, 1 to 64')
    parserRun.add_argument('--spot', type=int, default=None, help='also rerun N green files chosen at random, 1 to 50')
    parserRun.add_argument('--seed', type=int, default=None, help='repeat a spot check using its recorded seed')
    parserRun.add_argument('--cross-platform', action='store_true',
                           help='filter the requested files and canaries to this host’s test roster')
    parserRun.add_argument('--launcher', metavar='NAME', default=None,
                           help='run the whole graph through the named launcher (listed in [tool.test_graph] '
                                'launchers, named by the host setting CAIRN_LAUNCHER_<NAME>); nothing is saved here')
    parserRun.add_argument('--new-environment', action='store_true',
                           help='run although the environment differs from the accepted one; the graph adds the canary files and runs them first')
    return parser


def _saved_seconds(root, config):
    """Return ``{test file: seconds}`` from each file's newest saved pass, or None when no graph is saved here.

    A file with no saved pass is left out. Raise ``ValueError`` for a store or graph that cannot be read.
    """
    pathStore = store.find_store(root)
    if pathStore is None:
        raise ValueError('no usable store for this repository')
    pathGraph = pathStore / store.GRAPH_NAME
    if not os.path.lexists(pathGraph):
        return None
    board, reason = store.read_store_file(pathGraph)
    if reason:
        raise ValueError(reason)
    try:
        board = store.expand_board(board)
        reason = store.board_refusal(board, config=config)
    except (AttributeError, KeyError, TypeError, RecursionError, MemoryError):
        reason = 'the graph file cannot be read'
    if reason:
        raise ValueError(reason)
    return {path: max(records['pass'], key=lambda record: record['seq'])['seconds']
            for path, records in board['files'].items() if records.get('pass')}


def _selector_command(args, out, err, start):
    """Run a selector verb (``init``, ``select``, ``coverage``, ``lookup``, ``replay``)."""
    if args.verb == 'init':
        try:
            startPath = paths.tool_folder() if start is None else start
            if args.convert:
                root, written, text = initialize.convert_table(startPath)
                if written:
                    print(f"converted [tool.test_graph] in {root / 'pyproject.toml'}", file=out)
                    store.convert_saved_graph(root, config=test_graph_config.load_config(startPath), err=err)
                    return 0
                none = '\n(no test files of their language: just delete them, and enable a language)'
                print(f"nothing written: add this to {root / 'pyproject.toml'} and delete the moved keys from "
                      f"[tool.test_graph]:{text or none}", file=err)
                return 2
            if args.plugin:
                if not args.setup or not args.canary:
                    raise ValueError('--plugin needs --setup and at least one --canary')
                root, roots, pythonpath, entries, written = initialize.init_table(
                    startPath, plugin=args.plugin, setup=args.setup, native_canaries=args.canary,
                    tests_root=args.tests_root, source_roots=args.source_root)
            else:
                if any((args.setup, args.canary, args.tests_root, args.source_root)):
                    raise ValueError('native init settings need --plugin')
                root, roots, pythonpath, entries, written = initialize.init_table(startPath)
        except (OSError, ValueError) as error:
            print(f'refused: {error}', file=err)
            return 2
        canaries = ''.join(
            (f"; {name} canaries {', '.join(entry['canaries'])}" if entry.get('canaries') else '')
            + (f"; {name} canary folder {', '.join(entry['tests'] + '/' + folder for folder in entry['canary_folders'])}"
               if entry.get('canary_folders') else '')
            for name, entry in entries.items())
        print(f"wrote [tool.test_graph] to {root / 'pyproject.toml'}: roots {', '.join(roots)}"
              + (f"; pythonpath {', '.join(pythonpath)}" if pythonpath else '') + canaries
              + ''.join(f'; wrote {path} (commit it)' for path in written), file=out)
        return 0
    try:
        config = test_graph_config.load_config(paths.tool_folder() if start is None else start)
    except ValueError as error:
        print(f'refused: {error}', file=err)
        return 2
    root = config['root']
    with store.persisted_facts(root, writable=args.verb not in ('coupling', 'coverage', 'lookup')):
        if args.verb == 'coupling':
            try:
                return coupling.report(root, config, out, strict=args.strict)
            except (OSError, RuntimeError, ValueError, MemoryError) as error:
                print(f'git failed: {type(error).__name__}', file=err)
                return 2
        if args.verb == 'replay':
            try:
                seconds = _saved_seconds(root, config)
            except ValueError as error:
                print(f'replay failed: {paths.display(str(error))}', file=err)
                return 2
            if seconds is None:
                print('no saved graph: no seconds', file=err)
            return select.replay(root, args.commits, seconds or {}, out, err, config)
        if args.verb == 'coverage' and args.current and args.base is not None:
            print('refused: --current does not take a revision range', file=err)
            return 2
        declarations = args.verb in ('coverage', 'lookup')
        current = args.verb == 'lookup' or args.verb == 'coverage' and args.current
        sides = [paths.WORKTREE] if current else [
            'HEAD' if args.base is None else args.base,
            paths.WORKTREE if args.head is None else args.head,
        ]
        if any(side != paths.WORKTREE and (not side or side.startswith('-')) for side in sides):
            print('refused: a revision may not start with "-"', file=err)
            return 2
        shas = []
        for side in sides:
            sha = None if side == paths.WORKTREE else trees.verify_revision(root, side)
            if side != paths.WORKTREE and sha is None:
                print(f'refused: {paths.display(side)} is not a commit here', file=err)
                return 2
            shas.append(sha)
        try:
            listings = [
                (trees.list_worktree(root, config, err, declarations=True) if declarations else trees.list_worktree(root, config, err))
                if sha is None else trees.list_revision(root, sha)
                for sha in shas
            ]
            oldListings = {} if current else listings[0]
            oldTree, newTree = trees.build_trees(root, oldListings, listings[-1], None in shas, config)
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        try:
            if declarations:
                return test_graph_coverage.report(
                    config, shas, oldListings, listings[-1], oldTree, newTree, out, err,
                    current=current, owner=args.owner if args.verb == 'lookup' else None,
                )
            result = select.select_tests(oldTree, newTree, config, None in shas)
            release_only = run.release_only_files(root)
            result['selected'] = [path for path in result['selected'] if path not in release_only]
            return select.print_selection(result, out, err, config)
        except Exception as error:  # a crash must never look like "nothing to run"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2


def _through_launcher(args, root, config, out, err):
    """Hand the whole ``run`` command and the commit it was run at to the launcher; save nothing here."""
    if args.cross_platform:
        print('usage: --launcher excludes --cross-platform; the release check reads only this host\'s own graph',
              file=err)
        return 2
    try:
        commit = trees.verify_revision(root, 'HEAD')
        if commit is None:
            raise ValueError('commit the test inputs before running the graph through a launcher')
        return launcher.run(args.launcher, root, config, commit, launcher.forwarded(args), out, err)
    except (OSError, RuntimeError, ValueError) as error:
        print(f'refused: {paths.display(str(error))}', file=err)
        return 2


def _store_command(args, out, err, start):
    """Run a store or runner verb (``status``, ``run``, ``roster``)."""
    release_spot = getattr(args, 'release_spot_check', False)
    release_run = getattr(args, 'release', False)
    if release_run and (args.retry or args.preview or args.resume or args.maintainer_approved is not None
                        or args.workers is not None or args.spot is not None or args.seed is not None
                        or args.cross_platform or args.launcher is not None or args.new_environment):
        print('usage: --release takes no other run option', file=err)
        return 2
    if release_spot and (args.retry or args.preview or args.resume or args.maintainer_approved is not None
                         or args.workers is not None or args.spot is not None
                         or args.cross_platform
                         or args.launcher is not None):
        print('usage: --release-spot-check may only be combined with --seed', file=err)
        return 2
    candidate = None
    pathStart = paths.tool_folder() if start is None else Path(start).resolve()
    try:
        if release_spot or release_run:
            directory = pathStart.parent if pathStart.is_file() else pathStart
            top = trees.git_reader().run_git(str(directory), ('rev-parse', '--show-toplevel'))
            if not top.ok or not top.stdout:
                raise ValueError('the release checkout does not identify a Git root')
            candidate = release.open_candidate(Path(os.fsdecode(top.stdout.rstrip(b'\r\n'))))
        config = test_graph_config.load_config(pathStart)
        if candidate is not None and config['root'].resolve() != candidate.root:
            raise ValueError('the graph settings belong to a different checkout')
    except (ValueError, OSError, RuntimeError) as error:
        print(f'refused: {paths.display(str(error))}', file=err)
        return 2
    root = config['root']
    if args.verb == 'roster':
        try:
            roster = run.roster_module(root)
            if roster is None:
                raise ValueError('this check requires Cairn’s test roster')
            return roster.main(args.rest, config=root / 'pyproject.toml', test_dir=root / 'tests', root=root,
                               out=out, err=err)
        except SystemExit as stop:
            return stop.code if isinstance(stop.code, int) else 2
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'refused: {paths.display(str(error))}', file=err)
            return 2
    with store.persisted_facts(root, writable=not (release_spot or getattr(args, 'preview', False))):
        if args.verb == 'run' and not release_spot and not release_run:
            if args.resume and (args.full or args.retry or args.spot is not None or args.workers is not None):
                print('usage: --resume uses the saved run options', file=err)
                return 2
            if args.workers is not None and not 1 <= args.workers <= 64:
                print('usage: -n must be from 1 to 64', file=err)
                return 2
            if args.maintainer_approved is not None and not 1 <= args.maintainer_approved <= store.MAX_PATHS:
                print(f'usage: --maintainer-approved takes the approved number of test files, 1 to {store.MAX_PATHS}',
                      file=err)
                return 2
            if args.spot is not None and not (1 <= args.spot <= store.MAX_SPOT and not args.full):
                print(f'usage: --spot must be from 1 to {store.MAX_SPOT}, and not with --full',
                      file=err)
                return 2
            if args.files is not None and args.spot is not None:
                print('usage: --files excludes --spot', file=err)
                return 2
            if args.cross_platform and args.files is None:
                print('usage: --cross-platform requires --files', file=err)
                return 2
            if args.seed is not None and not (args.spot is not None and 0 <= args.seed < store.MAX_SEED):
                print(f'usage: --seed goes with --spot and is from 0 to {store.MAX_SEED - 1}', file=err)
                return 2
            if args.launcher is not None:
                return _through_launcher(args, root, config, out, err)
            run.RUN_TOTALS.clear()
            started, exit_status = time.time(), 2
            try:
                ordinary = dict(config, ordinaryNewEnvironment=args.new_environment,
                                ordinaryPlatform=run.platform_files(root) if args.cross_platform else run.host_roster(root),
                                ordinaryReleaseOnly=run.release_only_files(root), ordinaryStrict=args.cross_platform)
                exit_status = run.run_ordinary(root, args.full, args.workers, out, err, args.retry, args.spot, args.seed,
                                            config=ordinary, named=args.files, preview=args.preview,
                                            approved=args.maintainer_approved, resume=args.resume)
                return exit_status
            except (OSError, RuntimeError, ValueError, MemoryError) as error:
                reason = paths.display(str(error)) if isinstance(error, ValueError) else type(error).__name__
                print(f'run failed: {reason}', file=err)
                return 2
            finally:
                if not args.preview:
                    run.log_run(root, started, time.time(), exit_status)
        try:
            pathStore = store.find_store(root)
            if pathStore is None:
                print('refused: no usable store for this repository', file=err)
                return 3
            board = store.read_board(pathStore, config=config)
            if not release_spot and candidate is None:
                config = dict(config, ordinaryPlatform=run.host_roster(root))
            if release_spot:
                if args.seed is not None and not 0 <= args.seed < store.MAX_SEED:
                    print(f'usage: --seed is from 0 to {store.MAX_SEED - 1}', file=err)
                    return 2
                return release.run_release_spot_check(candidate, board, pathStore, args.seed, out, err, config=config)
            if release_run:
                return release.run_release(candidate, out, err, config=config)
            return status.status_command(root, board, pathStore, out, err, config=config)
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'status failed: {type(error).__name__}', file=err)
            return 2


def main(argv=None, out=None, err=None, start=None):
    """Run the command line; return the exit status.

    Every command first reads the ``[tool.test_graph]`` table (``config.load_config``, from ``start``, default
    the folder that holds the tools); a missing or bad table is status 2, before the store is looked at. The
    repository it reads is the one that holds the table.

    ``select`` prints the selected test paths to ``out``; the unguarded list,
    the fallbacks and the not-analyzed paths go to ``err``. A revision that
    starts with ``-`` or does not verify is refused with status 2.

    ``status`` prints each test file's state and says from the records whether the tree is all green or
    accepted, without running a test (see ``status.status_command``). It writes no test results or
    store folder (updating only ``facts.json`` when ``.git/test-graph/`` already exists).
    Status 0: every listed test file is green, or skipped or failed and accepted for this platform, and the
    environment is accepted; 1: a stale or no-record file, an unaccepted skipped or failed file, or an
    unaccepted environment; 2: a malformed accepted file, usage or an unexpected failure; 3: an empty graph,
    or the store was refused (not a repository, not its top folder, a link).

    ``roster ...`` passes its arguments to the test roster module (``check``, ``list``, ``release-files``,
    ``release-only``) and refuses when ``pyproject.toml`` has no ``[tool.test_graph_roster]`` table.

    ``run --release`` first runs this host's stale release-only files on the exact committed checkout
    with the release Python, then gives the release verdict; it runs no other file (see
    ``release.run_release``). ``run --release-spot-check``
    reruns a seeded, shuffled tenth of this host's green release files and writes nothing. ``run [--full] [--retry] [--spot N [--seed S]] [-n N]`` selects, runs and
    records (see ``run_command``). ``--files PATH ...`` bounds the run to named files and eligible canaries.
    Status 0: every
    file this command started passed or skipped, or it started none; 1: a file it started failed; 2: usage or an unexpected failure; 4: nothing was
    recorded (store refused, write failed, the run was discarded, an environment not accepted).
    Status 3: a plain run on an empty graph, refused (the store folder is not made for it).

    Promises:
    - ``select`` prints the affected development test paths, excluding the roster's release-only files.
    - ``coupling`` reports each test's private reach and missing guard list, language by language, and starts no test.
    - ``coverage`` reports candidate tests for implementation changes and
      diagnoses gaps in explicit guards. An incomplete comparison exits 2.
    - ``lookup`` explains each candidate test's explicit guard, resolved import
      or direct caller relationship. An ambiguous owner lists its candidates.
    - Both commands read source without starting a test or writing evidence.
    - The handoff report identifies shared setup edits for a decision about
      which named tests to run.
    """
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    try:
        # Recheck before parsing. The parser reads adapter constants even for --help.
        paths.session_kernel().source_package(paths.repo_root_api())
        parser = _build_parser()
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 2
    except RuntimeError as refusal:
        print(f'test graph: {refusal}', file=err)
        return 2
    with languages.reuse_source_analysis():
        if args.verb in _SELECTOR_VERBS:
            return _selector_command(args, out, err, start)
        return _store_command(args, out, err, start)
