# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The test graph's one command: name the tests a change affects, run them and record the results.

  python test_graph.py init
  python test_graph.py select [BASE [HEAD]] [--long]
  python test_graph.py coverage [BASE [HEAD]] [--current]
  python test_graph.py lookup OWNER
  python test_graph.py coupling [--strict]
  python test_graph.py replay --commits FILE [--junit FILE]
  python test_graph.py status
  python test_graph.py run [--preview] [--full] [--maintainer-approved N] [--retry] [-n N]
  python test_graph.py certify [--release]
  python test_graph.py roster check|list|cert-files|release-only ...

This file is the entry point only. The code is the ``_test_graph`` package beside it: ``_test_graph/core/cli.py`` parses the
command line and hands each verb to the selector (``select.py``) or the store and runner (``store.py``). Before
``status``, ``run``, ``certify`` and ``roster`` this entry starts the bound interpreter of the worktree when another
one started it; the selector verbs run as started.

Promises:
- Run every verb through the one parser in ``_test_graph/core/cli.py`` and return its exit status.
- Start the worktree's bound interpreter before ``status``, ``run``, ``certify`` and ``roster`` when another interpreter started this tool, and mark the second start so it runs once.
- Run the selector verbs under the interpreter that started them.
"""
import contextlib
import io
import os
import subprocess
import sys
from pathlib import Path

if __package__:  # imported as part of a package, as the tests do
    from ._test_graph.core import cli
else:  # run as a script: this file's folder is the first sys.path entry
    from _test_graph.core import cli

_BOUND_VERBS = ('status', 'run', 'certify', 'roster')


def main(argv=None, out=None, err=None, start=None):
    """Run the command line; return the exit status. ``start`` defaults to this file's folder, the tool folder."""
    return cli.main(argv, out, err, Path(__file__).resolve().parent if start is None else start)


def _bound_interpreter():
    """The interpreter this worktree is bound to (through the session kernel the graph loads), or None."""
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            path, source = cli.select.session_kernel().resolve_interpreter(Path.cwd().resolve())
    except Exception:  # no session kernel or no worktree root: run as started
        return None
    return path if source == 'local-env.json' else None


def _relaunch_under_binding():
    """Run under the bound interpreter when another one started this tool, keeping ``-B``; None otherwise."""
    if len(sys.argv) < 2 or sys.argv[1] not in _BOUND_VERBS:
        return None
    bound = None if os.environ.get('CAIRN_GRAPH_RELAUNCHED') else _bound_interpreter()
    if bound is None or Path(bound).resolve() == Path(sys.executable).resolve():
        return None
    print(f'test graph: running under the bound interpreter {bound} (started with {sys.executable})',
          file=sys.stderr)
    env = dict(os.environ, CAIRN_GRAPH_RELAUNCHED='1')
    flags = ['-B'] if sys.flags.dont_write_bytecode else []  # a release run started with -B keeps its checkout exact
    return subprocess.run([bound, *flags, str(Path(__file__).resolve()), *sys.argv[1:]], env=env,
                          check=False).returncode


if __name__ == '__main__':
    relaunched = _relaunch_under_binding()
    sys.exit(main() if relaunched is None else relaunched)
