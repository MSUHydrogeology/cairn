# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Launch JavaScript's native tests (``node:test``) in the graph's committed checkout.

This is the JavaScript row of ``languages/interpreted.py``, which holds the one launch routine the interpreted runners
share; ``languages/launch.py`` holds the code every native runner shares. The driver
``test_graph_javascript_runner.js`` sits beside this module.

Like pytest and MATLAB, this runs the branch's tracked code with your rights. The flags below stop honest mistakes
(a test reading outside the checkout, starting a program or using the network) and do not hold against malicious code.

Promises:
- Find Node from the host (``CAIRN_NODE``, else Homebrew's), never from project settings, and accept only Node
  major 26, the one the permission flags were measured on.
- Start the fixed driver under ``node --permission`` with read access to the private checkout and one temporary
  folder, write access to that folder only, and no network, child-process, worker or config-file flag.
- Put each requested file in a process of its own; a skipped or todo case is incomplete, and a file with no result
  fails.
- Return evidence only for the requested files, cases and verified runtime, setup, package file and driver.
"""

import hashlib
from pathlib import Path
import re

from ...core import process
from .. import interpreted
from .. import launch as shared

_BRIDGE_PATH = '_test_graph/languages/javascript/runner.py'  # this file, below the tool folder
_DRIVER_PATH = '_test_graph/languages/javascript/test_graph_javascript_runner.js'  # the fixed driver beside it
_VERSION = re.compile(r'v26\.\d+\.\d+\Z')
_FORBIDDEN = ('node.config.json', '*/node.config.json')
_REFUSALS = {'driver': 'the JavaScript driver differs from the request',
             'origin': 'a JavaScript test loaded from outside the requested path'}


def _package_name(config):
    return shared.join(shared.folder(config, 'javascript'), 'package.json')


def _package_hash(root, config):
    """Hash the ``package.json`` beside the plugin's setup file (it sets ``type`` and ``imports``), or ''."""
    name = _package_name(config)
    path = Path(root).joinpath(*name.split('/'))
    if not path.exists() and not path.is_symlink():
        return ''
    return hashlib.sha256(shared.read(shared.plain_file(root, name), shared.INPUT_LIMIT)).hexdigest()


def _facts(root, config, program):
    return {**interpreted.standard(program), 'package_sha256': _package_hash(root, config)}


def _plan(root, config, tracked, runtime, paths):
    if not runtime['package_sha256']:
        return (), ()
    shared.committed_file(root, tracked, _package_name(config))
    return (_package_name(config),), ()


def _child(runtime, folder, root, config, driver):
    allow = [f'--allow-fs-read={root}', f'--allow-fs-read={folder}', f'--allow-fs-write={folder}']
    env = process.child_env({'TMPDIR': str(folder)}, root=config.get('environment_root', root),
                            drop=config.get('release_env_drop', ()))
    return [runtime['path'], '--permission', *allow, driver], env


ROW = interpreted.Row(
    'javascript', 'Node', 'CAIRN_NODE', '/opt/homebrew/bin/node', ['--version'], _BRIDGE_PATH, _DRIVER_PATH,
    lambda runtime: {'path': runtime['path'], 'version': runtime['version']}, refused=_FORBIDDEN,
    recorded='node', version=_VERSION, needs='JavaScript plugin needs Node major 26 (the permission flags were measured on it)',
    refusals=_REFUSALS, identity_facts=_facts, plan=_plan, child=_child)

globals().update(interpreted.interface(ROW))
