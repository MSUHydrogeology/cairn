#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run Cairn's release-specific preflight before calling the shipped graph.

Promises:
- Use the same Python 3.13 interpreter, with bytecode disabled, in the graph child.
- Require an exact Cairn checkout, its release readers and its reviewed policy.
- Apply the independent verification before launching the graph.
- Return the graph verdict's nonzero exit status to the person running the cut.
"""
from __future__ import annotations

import argparse
import importlib
from pathlib import Path
import subprocess
import sys


# The policy includes both retained Windows exceptions, the security tier and
# the independently reviewed Mac must-pass list.
_REVIEWED_POLICY_SHA256 = 'f4685af73e6f916bc510060b03e76f7c6dfe2e87f502433827695d6f27734cda'
_WRAPPER = 'dev/release/graph_release.py'
_GRAPH = 'dev/tools/test_graph.py'
_CORE = 'dev/tools/_test_graph/core'
_REQUIRED_READERS = {
    _WRAPPER,
    _GRAPH,
    f'{_CORE}/certify.py',
    f'{_CORE}/release.py',
    f'{_CORE}/roster.py',
    f'{_CORE}/select.py',
    'dev/release/check_release_test_members.py',
    'dev/release/security_check.py',
    'install/_scaffold/install.py',
    'tests/security_manifest.py',
}
_REGULAR_MODES = {'100644', '100755'}

# Calling the public main avoids the executable's ordinary interpreter relaunch.
_GRAPH_CHILD = '''
from pathlib import Path
import sys
from dev.tools import test_graph

if Path(test_graph.__file__).resolve() != Path.cwd() / 'dev/tools/test_graph.py':
    raise SystemExit('Cairn graph command has a foreign origin')
raise SystemExit(test_graph.main(sys.argv[1:]))
'''


def _at(root: Path, module_name: str, relative: str):
    module = importlib.import_module(module_name)
    source = getattr(module, '__file__', None)
    if source is None or Path(source).resolve(strict=True) != root / relative:
        raise ValueError(f'the required release reader has a foreign origin: {relative}')
    return module


def _require_readers(entries) -> None:
    if missing := sorted(_REQUIRED_READERS.difference(entries)):
        raise ValueError('the committed release readers are incomplete (' + ', '.join(missing) + ')')
    for path, (mode, _oid) in entries.items():
        release_source = path == 'dev/__init__.py' or path.rpartition('/')[0] == 'dev/release'
        if (path.endswith('.py') and (release_source or path.startswith(('install/', 'tests/', 'dev/tools/')))
                and mode not in _REGULAR_MODES):
            raise ValueError(f'the committed release readers include a nonregular source: {path}')


def _verify(root: Path) -> None:
    path_before = sys.path[:]
    try:
        sys.path.insert(0, str(root / 'dev/tools'))
        release = _at(root, '_test_graph.core.release', f'{_CORE}/release.py')
        select = _at(root, '_test_graph.core.select', f'{_CORE}/select.py')
        if release.select is not select:
            raise ValueError('the release reader uses a different test graph')
        tree = release.verify_candidate_checkout(root)
        _require_readers(tree.entries)

        sys.path.insert(0, str(root))
        independent = _at(root, 'dev.release.security_check', 'dev/release/security_check.py')
        _at(root, 'install._scaffold.install', 'install/_scaffold/install.py')
        independent._require_checkout_root()
        independent._verify_committed_checkout(root, tree.head)

        roster = _at(root, '_test_graph.core.roster', f'{_CORE}/roster.py')
        if roster.select is not select:
            raise ValueError('the roster reader uses a different test graph')
        policy = roster.release_policy(root / 'pyproject.toml')
        membership = _at(root, 'dev.release.check_release_test_members',
                         'dev/release/check_release_test_members.py')
        try:
            if set(policy['must_pass']['mac']) != membership.required_files(root, None):
                raise ValueError('the Mac must-pass roster differs from the independent security family')
        except membership.CheckError as error:
            raise ValueError(str(error)) from error
        if policy['digest'] != _REVIEWED_POLICY_SHA256:
            raise ValueError('the release roster policy differs from the reviewed digest')
    finally:
        sys.path[:] = path_before


def main(argv=None) -> int:
    """Return the preflight refusal or the status of Cairn's release graph command.

    Promises:
    - Accept release certification and a seeded or random release spot check.
    - Check interpreter flags, readers, committed bytes and policy before starting the child.
    - Pass a failing graph verdict to the caller.
    """
    parser = argparse.ArgumentParser(description=__doc__.split('\n', 1)[0])
    commands = parser.add_subparsers(dest='verb', required=True)
    commands.add_parser('certify')
    spot = commands.add_parser('spot-check')
    spot.add_argument('--seed', type=int)
    args = parser.parse_args(argv)

    try:
        if sys.version_info[:2] != (3, 13):
            raise ValueError('Cairn release checks require Python 3.13')
        if not sys.dont_write_bytecode:
            raise ValueError('start the release check with python -B')
        root = Path.cwd().resolve(strict=True)
        if Path(__file__).resolve(strict=True) != root / _WRAPPER:
            raise ValueError('run the Cairn release check from the candidate checkout root')
        _verify(root)
        if args.verb == 'certify':
            graph_argv = ['certify', '--release']
        else:
            graph_argv = ['run', '--release-spot-check']
            if args.seed is not None:
                graph_argv.extend(['--seed', str(args.seed)])
        return subprocess.run([sys.executable, '-B', '-c', _GRAPH_CHILD, *graph_argv],
                              cwd=root, check=False).returncode
    except (OSError, RuntimeError, ImportError, ValueError) as error:
        print(f'Cairn release check refused: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
