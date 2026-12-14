# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Python's ``init`` defaults: the tests folder pytest's ``testpaths`` names, the package folders, and a canary.

The core's ``init`` (``core/initialize.py``) asks for these through the runner's ``init_defaults``, combines them with
the other languages' answers, and writes the table and any canary file itself. Nothing here writes a file.
"""

import configparser
import os
import re

from ...core import config, paths
from ... import languages

_INIT_SKIP = {'dev', 'docs', 'build', 'dist', 'node_modules'}  # and the tests folder, added by ``init_defaults``


def _plain_folder(path):
    return os.path.isdir(path) and not paths.session_kernel().is_link(path)


def _has_python_tests(folder):
    """Return True when a ``test*.py`` file is in ``folder`` or a subfolder (``__pycache__`` aside)."""
    for _folder, folders, entries in os.walk(folder):
        folders[:] = [name for name in folders if name != '__pycache__']
        if any(entry.startswith('test') and entry.endswith('.py') for entry in entries):
            return True
    return False


def _init_testpaths(root, parsed):
    """Return the one test folder name ``init`` uses: pytest's ``testpaths``, or ``tests`` when it is unset.

    ``testpaths`` is read from ``pytest.ini`` (a ``[pytest]`` string) when that file exists, and only from it, as pytest
    does; else from ``[tool.pytest.ini_options]`` of the parsed ``pyproject.toml`` (a list, or a string). A string with
    two names counts as two. The setting must name exactly one plain top-level folder of the repository holding a
    Python test file; anything else is a ``ValueError`` with fixed text.
    """
    value = None
    pathIni = root / 'pytest.ini'
    if pathIni.is_file():
        parser = configparser.ConfigParser(interpolation=None, strict=True)
        kernel = paths.session_kernel()
        try:
            parser.read_string(kernel.read_regular_bytes(pathIni, config.CONFIG_LIMIT, root=root).decode('utf-8'))
        except (OSError, ValueError, configparser.Error, kernel.LifecycleError):
            raise ValueError('pytest.ini is not a plain settings file of at most 64 KiB') from None
        if parser.has_option('pytest', 'testpaths'):
            value = parser.get('pytest', 'testpaths')
    if value is None and not pathIni.is_file():
        table = ((parsed or {}).get('tool') or {}).get('pytest')
        options = table.get('ini_options') if isinstance(table, dict) else None
        value = options.get('testpaths') if isinstance(options, dict) else None
    if value is None:
        names = ['tests']
    elif isinstance(value, str):
        names = value.split()
    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
        names = [part for item in value for part in item.split()]
    else:
        raise ValueError('testpaths is not a string or a list of strings')
    if len(names) != 1:
        raise ValueError('testpaths must name exactly one folder: init supports one top-level tests folder')
    name = names[0].rstrip('/')
    if not (re.fullmatch(config.FOLDER_PART, name) and name not in ('.', '..')) or not _plain_folder(root / name):
        if value is None:
            raise ValueError('no tests/ folder: put the Python tests in tests/ and run init again')
        raise ValueError('testpaths must name one plain top-level folder of the repository '
                         '(not a nested path, a glob, a file or a folder outside it)')
    if name in _INIT_SKIP:
        raise ValueError('testpaths names a folder init never uses as the tests folder')
    if not _has_python_tests(root / name):
        raise ValueError(f'no Python test file in {name}/: add a test there and run init again')
    return name


def init_defaults(root, parsed, *, tests, required):
    """Return Python's ``init`` answer for the repository at ``root``, or None when it has no Python tests there.

    Promises:
    - Return ``{'tests', 'roots', 'pythonpath', 'entry', 'canary'}``: the tests folder (``tests`` when given, else the
      one folder pytest's ``testpaths`` names, default ``tests``), the tests root and each package folder as
      ``(path, kind)`` pairs, ``['src']`` for a ``src/`` layout, the ``[tool.test_graph.plugins.python]`` keys, and the
      ``(relative path, text)`` of a canary test to write when no folder under the tests folder holds tests.
    - Return None when the folder holds no Python test file; with ``required``, refuse with fixed text instead, and
      also refuse a repository with no package folder.
    - Refuse an existing ``canary`` folder that holds no tests. Write nothing.
    """
    try:
        if tests is None:
            folderTests = _init_testpaths(root, parsed)
        elif any(languages.test_files('python').test_name(name) for _, _, files in os.walk(root / tests)
                 for name in files):
            folderTests = tests
        else:
            raise ValueError(f'no Python test file in {tests}/: add a test there and run init again')
    except ValueError:
        if required:
            raise
        return None
    skip = _INIT_SKIP | {folderTests}

    def packages(folder):
        return sorted(name for name in os.listdir(folder)
                      if name not in skip and re.fullmatch(config.IDENTIFIER, name) and name not in config.OPERATORS
                      and _plain_folder(folder / name) and (folder / name / '__init__.py').is_file())
    roots, pythonpath = [(folderTests, 'tests')], []
    source = root / 'src'
    if _plain_folder(source) and packages(source):
        roots.append(('src', 'code'))
        pythonpath.append('src')
        imports = packages(source)
    else:
        imports = packages(root)
        roots += [(name, 'code') for name in imports]
    if len(roots) == 1 and required:
        raise ValueError('no Python package folder (src/<name>/__init__.py or <name>/__init__.py)')
    # The canary runs when the environment changes, so it must hold tests: the first test
    # subfolder that has some, else a new one with a test that imports the project.
    canaries = sorted(name for name in os.listdir(root / folderTests)
                      if re.fullmatch(config.FOLDER_PART, name) and name != '__pycache__'
                      and _plain_folder(root / folderTests / name)
                      and any(entry.startswith('test') and entry.endswith('.py')
                              for entry in os.listdir(root / folderTests / name)))
    canary = None
    if not canaries:
        if os.path.lexists(root / folderTests / 'canary'):
            raise ValueError(f'{folderTests}/canary exists but holds no tests: '
                             'add a quick test there and run init again')
        canaries = ['canary']
        canary = (f'{folderTests}/canary/test_canary.py',
                  '"""The test environment starts and the project imports.\n\n'
                  'Written by `test_graph.py init`: the graph runs tests/canary when the environment\n'
                  'changes. Put a few quick tests here instead if you like.\n"""\n'
                  'import importlib\n\n\n'
                  'def test_the_project_imports():\n'
                  f'    for name in {imports!r}:\n'
                  '        importlib.import_module(name)\n')
    settings = 'pytest.ini' if (root / 'pytest.ini').is_file() else 'pyproject.toml'
    entry = {'tests': folderTests, 'pytest_config': settings, 'canary_folders': canaries[:1]}
    return {'tests': folderTests, 'roots': roots, 'pythonpath': pythonpath, 'entry': entry, 'canary': canary}
