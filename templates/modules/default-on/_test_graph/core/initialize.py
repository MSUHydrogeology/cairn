# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The ``init`` command and ``init --convert``: write a default ``[tool.test_graph]`` table or move an old one's keys.

Promises:
- ``init`` appends a complete default table to the repository's ``pyproject.toml``
  with one atomic write, keeping the rest of the file's text. It refuses a link or
  non-file, an existing table, or a repository without a ``tests/`` folder or a
  Python package folder, and writes nothing then.
"""

import configparser
import json
import os
import re
import tomllib
from pathlib import Path

from . import config, paths
from .. import languages


_INIT_SKIP = {'dev', 'docs', 'build', 'dist', 'node_modules'}  # and the tests folder, added by ``init_table``


def _plain_folder(path):
    return os.path.isdir(path) and not paths.session_kernel().is_link(path)


def _init_testpaths(root, parsed):
    """Return the one test folder name ``init`` uses: pytest's ``testpaths``, or ``tests`` when it is unset.

    ``testpaths`` is read from ``pytest.ini`` (a ``[pytest]`` string) when that file exists, and only from it, as pytest
    does; else from ``[tool.pytest.ini_options]`` of the parsed ``pyproject.toml`` (a list, or a string). A string with two names counts as two. The setting must name
    exactly one plain top-level folder of the repository holding a Python test file; anything else is a
    ``ValueError`` with fixed text.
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
    found = False
    for _folder, folders, entries in os.walk(root / name):
        folders[:] = [folder for folder in folders if folder != '__pycache__']
        found = found or any(entry.startswith('test') and entry.endswith('.py') for entry in entries)
    if not found:
        raise ValueError(f'no Python test file in {name}/: add a test there and run init again')
    return name


def _read_pyproject_bytes(root):
    """Return the bytes of ``root``'s ``pyproject.toml`` through the session kernel's checked reader.

    A link, a non-file, a change during the read or more than ``config.CONFIG_LIMIT`` bytes is a ``ValueError`` with
    fixed text; a missing file keeps ``FileNotFoundError``.
    """
    kernel = paths.session_kernel()
    try:
        return kernel.read_regular_bytes(root / 'pyproject.toml', config.CONFIG_LIMIT, root=root)
    except FileNotFoundError:
        raise
    except (OSError, kernel.LifecycleError):
        raise ValueError('pyproject.toml is not a plain TOML file of at most 64 KiB') from None


def init_table(start, *, plugin=None, setup=None, native_canaries=(), tests_root=None, source_roots=None):
    """Append a complete default ``[tool.test_graph]`` table to the repository's ``pyproject.toml``.

    The repository is the first folder holding ``.git`` from ``start`` upward. Return the root and the
    names chosen; raise ``ValueError`` with fixed text, writing nothing, on any refusal.
    """
    root = Path(start).resolve()
    while not os.path.lexists(root / '.git'):
        if root.parent == root:
            raise ValueError('no repository (.git) holds the tool')
        root = root.parent
    target = root / 'pyproject.toml'
    parsed = config.read_pyproject(root)  # refuses a link, a non-file and an unreadable file
    tool = (parsed or {}).get('tool')
    if isinstance(tool, dict) and ('test_graph' in tool or 'test_board' in tool):
        raise ValueError('pyproject.toml already has a [tool.test_graph] table')
    raw = b''
    if parsed is not None:
        raw = _read_pyproject_bytes(root)
    if plugin is None:
        folderTests = _init_testpaths(root, parsed)
        activePython = True
    else:
        folderTests = tests_root or 'tests'
        config.exact_entry(root, config.config_path(folderTests, 'tests'), 'tests')
        config.exact_entry(root, config.config_path(setup, 'setup'), 'setup', isFile=True)
        for path in native_canaries:
            config.exact_entry(root, config.config_path(path, 'canary'), 'canary', isFile=True)
        pytestNames = languages.test_files('python').test_name
        activePython = any(pytestNames(name) for _, _, files in os.walk(root / folderTests) for name in files)
    skip = _INIT_SKIP | {folderTests}
    roots = [(folderTests, 'tests')]
    pythonpath = []
    source = root / 'src'

    def packages(folder):
        return sorted(name for name in os.listdir(folder)
                      if name not in skip and re.fullmatch(config.IDENTIFIER, name) and name not in config.OPERATORS
                      and _plain_folder(folder / name) and (folder / name / '__init__.py').is_file())
    imports = []
    if activePython:
        if _plain_folder(source) and packages(source):
            roots.append(('src', 'code'))
            pythonpath.append('src')
            imports = packages(source)
        else:
            imports = packages(root)
            roots += [(name, 'code') for name in imports]
        if len(roots) == 1 and plugin is None:
            raise ValueError('no Python package folder (src/<name>/__init__.py or <name>/__init__.py)')
    if plugin:
        for name in source_roots or ('src',):
            config.exact_entry(root, config.config_path(name, 'source-root'), 'source-root')
            if (name, 'code') not in roots:
                roots.append((name, 'code'))
    # The canary runs when the environment changes, so it must hold tests: the first test
    # subfolder that has some, else a new one with a test that imports the project.
    canaries = sorted(name for name in os.listdir(root / folderTests)
                      if activePython and re.fullmatch(config.FOLDER_PART, name) and name != '__pycache__'
                      and _plain_folder(root / folderTests / name)
                      and any(entry.startswith('test') and entry.endswith('.py')
                              for entry in os.listdir(root / folderTests / name)))
    created = None
    if activePython and not canaries:
        created = root / folderTests / 'canary'
        canaries = ['canary']
        if os.path.lexists(created):
            raise ValueError(f'{folderTests}/canary exists but holds no tests: add a quick test there and run init again')
    pytestConfig = 'pytest.ini' if (root / 'pytest.ini').is_file() else 'pyproject.toml'
    quoted = lambda items: '[' + ', '.join(json.dumps(item) for item in items) + ']'
    lines = ['[tool.test_graph]',
             '# Written by `python dev/tools/test_graph.py init`; see dev/rules/testing.md.',
             'roots = [',
             *(f'    {{path = {json.dumps(path)}, kind = {json.dumps(kind)}}},' for path, kind in roots),
             ']']
    if pythonpath:
        lines.append(f'pythonpath = {quoted(pythonpath)}')
    lines += ['# A path that only appears in a test\'s text is not a guard; only `Guards:` lines count.',
              'text_guards = false',
              'unread_folders = ["dev/plans", "dev/proposals", "dev/strategy", "dev/reflections"]',
              *(f'{key} = []' for key in ('root_files', 'broad_folders', 'program_folders', 'home_files',
                                          'deps_skip_extras', 'deps_skip_packages', 'programs')),
              *(f'{key} = ""' for key in ('reexport_module', 'dispatch_file', 'dispatch_prefix', 'skip_marker',
                                          'skip_folder'))]
    if activePython:
        lines += ['', '[tool.test_graph.plugins.python]', f'tests = {json.dumps(folderTests)}',
                  f'pytest_config = {json.dumps(pytestConfig)}', f'canary_folders = {quoted(canaries[:1])}']
    if plugin:
        lines += ['', f'[tool.test_graph.plugins.{plugin}]', f'tests = {json.dumps(folderTests)}',
                  f'setup = {json.dumps(setup)}', f'canaries = {quoted(native_canaries)}']
    text = '\n'.join(lines) + '\n'
    config.validate_table(tomllib.loads(text)['tool']['test_graph'])
    separator = b'' if not raw else b'\n' if raw.endswith(b'\n') else b'\n\n'
    data = raw + separator + text.encode('utf-8')
    if len(data) > config.CONFIG_LIMIT:
        raise ValueError('pyproject.toml would exceed 64 KiB with the table')
    if parsed is not None and config.read_pyproject(root) != parsed:
        raise ValueError('pyproject.toml changed while init read it')
    made = False

    def write_canary():
        # The canary folder is written before the commit point (the replace); a failure
        # before it removes the folder, so a rerun never meets a half-made canary.
        nonlocal made
        if created is None:
            return
        created.mkdir()
        made = True
        (created / 'test_canary.py').write_text(
            '"""The test environment starts and the project imports.\n\n'
            'Written by `test_graph.py init`: the graph runs tests/canary when the environment\n'
            'changes. Put a few quick tests here instead if you like.\n"""\n'
            'import importlib\n\n\n'
            'def test_the_project_imports():\n'
            f'    for name in {imports!r}:\n'
            '        importlib.import_module(name)\n', encoding='utf-8')

    try:
        paths.session_kernel().write_replacing(target, data, mode=None if os.path.lexists(target) else 0o600,
                                   before_replace=write_canary)
    except BaseException:
        if made:
            (created / 'test_canary.py').unlink(missing_ok=True)
            created.rmdir()
        raise
    return root, [path for path, _kind in roots], pythonpath, canaries[0] if canaries else None, created is not None


def _entry_text(name, entry):
    """Return the ``[tool.test_graph.plugins.<name>]`` section that holds ``entry``, as TOML text."""
    lines = ['', f'[tool.test_graph.plugins.{name}]']
    lines += [f'{key} = {json.dumps(value)}' for key, value in entry.items()]
    return '\n'.join(lines) + '\n'


def convert_table(start):
    """Rewrite an older ``[tool.test_graph]`` table in place so each language has its own entry.

    The keys that used to sit at the top level for Python (see each runner's ``moved_keys``) move into
    ``[tool.test_graph.plugins.python]``, with ``canary`` becoming ``canaries``. Without Python test files the keys
    are removed and no entry is added.

    Promises:
    - Return ``(root, written, text)``; ``text`` is the section to add when ``written`` is False.
    - Write only if the re-parsed table equals the intended one and passes the table's own checks; otherwise write
      nothing, so a multi-line key or any shape this does not understand is left to the person to move.
    - Raise ``ValueError`` with fixed text, writing nothing, for a repository with no table or nothing to convert.
    """
    root = Path(start).resolve()
    while not os.path.lexists(root / '.git'):
        if root.parent == root:
            raise ValueError('no repository (.git) holds the tool')
        root = root.parent
    parsed = config.read_pyproject(root)
    table = (((parsed or {}).get('tool') or {}).get('test_graph'))
    if not isinstance(table, dict):
        raise ValueError('pyproject.toml has no [tool.test_graph] table to convert')
    moved = {key: value for key, value in table.items() if config.moved_key(key) is not None}
    if not moved:
        raise ValueError('the table has no key to move')
    target = root / 'pyproject.toml'
    original = _read_pyproject_bytes(root).decode('utf-8')
    tests = next((entry['path'] for entry in table.get('roots', ()) if entry.get('kind') == 'tests'), 'tests')
    names = languages.test_files('python').test_name
    hasPython = False
    for _folder, folders, files in os.walk(root / tests):
        folders[:] = [folder for folder in folders if folder != '__pycache__']
        hasPython = hasPython or any(names(name) for name in files)
    entry = None
    if hasPython:
        entry = {'tests': tests}
        for key in ('pytest_config', 'python_interpreter', 'watched_distributions', 'skip_plugin', 'guard_marker',
                    'host_marker'):
            if key in moved and moved[key] not in ('', []):
                entry[key] = moved[key]
        if isinstance(moved.get('canary'), str):
            entry['canaries'] = [moved['canary']]
        if moved.get('canary_folders'):
            entry['canary_folders'] = moved['canary_folders']
    intended = {key: value for key, value in table.items() if key not in moved}
    if entry is not None:
        intended['plugins'] = {**table.get('plugins', {}), 'python': entry}
    section = _entry_text('python', entry) if entry is not None else ''
    lines = original.splitlines(keepends=True)
    try:
        header = next(index for index, line in enumerate(lines) if line.strip() == '[tool.test_graph]')
        end = next((index for index in range(header + 1, len(lines)) if lines[index].startswith('[')), len(lines))
        drop = []
        for key in moved:
            found = [index for index in range(header + 1, end) if re.match(rf'{re.escape(key)}\s*=', lines[index])]
            if len(found) != 1 or tomllib.loads(lines[found[0]]) != {key: moved[key]}:
                raise ValueError('a moved key spans several lines')
            drop.append(found[0])
        kept = [line for index, line in enumerate(lines) if index not in drop]
        text = ''.join(kept)
        if section:
            text += ('' if text.endswith('\n') else '\n') + section
        again = tomllib.loads(text)['tool']['test_graph']
        if again != intended:
            raise ValueError('the rewritten table does not read back as intended')
        config.validate_table(again)
        if len(text.encode('utf-8')) > config.CONFIG_LIMIT:
            raise ValueError('pyproject.toml would exceed 64 KiB')
        if config.read_pyproject(root) != parsed:
            raise ValueError('pyproject.toml changed while it was read')
        paths.session_kernel().write_replacing(target, text.encode('utf-8'), mode=None)
    except (ValueError, StopIteration, tomllib.TOMLDecodeError, KeyError):
        return root, False, section
    return root, True, section
