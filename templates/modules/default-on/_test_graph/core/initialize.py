# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The ``init`` command and ``init --convert``: write a default ``[tool.test_graph]`` table or move an old one's keys.

Promises:
- ``init`` appends a complete default table to the repository's ``pyproject.toml``
  with one atomic write, keeping the rest of the file's text, and writes each canary test a language asks for
  before that write, removing it if the write fails. It refuses a link or non-file, an existing table, or a
  repository where no language finds its tests (in that language's own words when it alone offers defaults), and
  writes nothing then.
"""

import json
import os
import re
import tomllib
from pathlib import Path

from . import config, paths
from .. import languages


def _answers(root, parsed, plugin, folderTests):
    """Ask each runner that offers ``init_defaults``, in registry order; return ``[(language, answer)]``.

    Without ``plugin``, the one runner that offers the hook refuses in its own words when it finds no tests; with
    several, none is required and none answering is refused here. With ``plugin``, each answers for ``folderTests``.
    """
    offering = [name for name in languages.BACKENDS if hasattr(languages.runner_for(name), 'init_defaults')]
    required = plugin is None and len(offering) == 1
    answers = []
    for name in offering:
        answer = languages.runner_for(name).init_defaults(root, parsed, tests=folderTests, required=required)
        if answer is not None:
            answers.append((name, answer))
    if not answers and plugin is None:
        raise ValueError('no language found its tests here: name one with --plugin')
    if len({answer['tests'] for _name, answer in answers} | ({folderTests} if folderTests else set())) > 1:
        raise ValueError('the languages found different tests folders: init supports one tests folder')
    return answers


def init_table(start, *, plugin=None, setup=None, native_canaries=(), tests_root=None, source_roots=None):
    """Append a complete default ``[tool.test_graph]`` table to the repository's ``pyproject.toml``.

    Promises:
    - Append the runner defaults and requested native entries in the nearest
      repository. Reject invalid inputs before writing the table.

    The repository is the first folder holding ``.git`` from ``start`` upward. Each runner that offers
    ``init_defaults`` names its tests folder, roots, ``pythonpath``, entry and any canary test to write; ``plugin``
    adds a native language's entry. Return ``(root, roots, pythonpath, entries, written)``: the root folders, the
    ``pythonpath`` folders, ``{language: entry}`` and the canary files written. Raise ``ValueError`` with fixed text,
    writing nothing, on any refusal.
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
        raw = config.read_pyproject_bytes(root)
        if raw is None:
            raise ValueError(config.PYPROJECT_PROBLEM)
    folderTests = None
    if plugin is not None:
        folderTests = tests_root or 'tests'
        config.exact_entry(root, config.config_path(folderTests, 'tests'), 'tests')
        config.exact_entry(root, config.config_path(setup, 'setup'), 'setup', isFile=True)
        for path in native_canaries:
            config.exact_entry(root, config.config_path(path, 'canary'), 'canary', isFile=True)
    answers = _answers(root, parsed, plugin, folderTests)
    folderTests = folderTests or answers[0][1]['tests']
    roots, pythonpath = [(folderTests, 'tests')], []
    for _name, answer in answers:
        roots += [item for item in answer['roots'] if item not in roots]
        pythonpath += [folder for folder in answer['pythonpath'] if folder not in pythonpath]
    if plugin:
        for name in source_roots or ('src',):
            config.exact_entry(root, config.config_path(name, 'source-root'), 'source-root')
            if (name, 'code') not in roots:
                roots.append((name, 'code'))
    entries = {name: answer['entry'] for name, answer in answers}
    if plugin:
        entries[plugin] = {'tests': folderTests, 'setup': setup, 'canaries': list(native_canaries)}
    canaries = [answer['canary'] for _name, answer in answers if answer['canary'] is not None]
    for relative, _text in canaries:
        if os.path.lexists(root / relative):
            raise ValueError(f'{relative} exists: init writes a canary test only where none is')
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
    for name, entry in entries.items():
        lines += _entry_lines(name, entry)
    text = '\n'.join(lines) + '\n'
    config.validate_table(tomllib.loads(text)['tool']['test_graph'])
    separator = b'' if not raw else b'\n' if raw.endswith(b'\n') else b'\n\n'
    data = raw + separator + text.encode('utf-8')
    if len(data) > config.CONFIG_LIMIT:
        raise ValueError('pyproject.toml would exceed 64 KiB with the table')
    if parsed is not None and config.read_pyproject(root) != parsed:
        raise ValueError('pyproject.toml changed while init read it')
    made = []

    def write_canaries():
        # Each canary is written before the commit point (the replace); a failure before it removes what was
        # made, so a rerun never meets a half-made canary.
        for relative, content in canaries:
            path = root / relative
            if not os.path.lexists(path.parent):
                path.parent.mkdir()
                made.append(path.parent)
            with open(path, 'x', encoding='utf-8') as handle:
                made.append(path)
                handle.write(content)

    try:
        paths.file_service().write_replacing(target, data, mode=None if os.path.lexists(target) else 0o600,
                                   before_replace=write_canaries)
    except BaseException:
        for path in reversed(made):
            if path.is_dir():
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
        raise
    return root, [path for path, _kind in roots], pythonpath, entries, [relative for relative, _text in canaries]


def _entry_lines(name, entry):
    """Return the ``[tool.test_graph.plugins.<name>]`` section that holds ``entry``, as TOML lines after a blank one."""
    return ['', f'[tool.test_graph.plugins.{name}]', *(f'{key} = {json.dumps(value)}' for key, value in entry.items())]


def convert_table(start):
    """Rewrite an older ``[tool.test_graph]`` table in place so each language has its own entry.

    The keys that used to sit at the top level move into the entry of the language whose runner lists them in
    ``moved_keys``: its ``program_keys`` as they are, ``canary`` as ``canaries`` and ``canary_folders`` as it is. A
    language with no test files in the tests root (by its own test-file rule) gets no entry, and its keys are removed.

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
    raw = config.read_pyproject_bytes(root)
    if raw is None:
        raise ValueError(config.PYPROJECT_PROBLEM)
    original = raw.decode('utf-8')
    tests = next((entry['path'] for entry in table.get('roots', ()) if entry.get('kind') == 'tests'), 'tests')
    entries = {}
    for name in dict.fromkeys(config.moved_key(key) for key in moved):
        names = languages.test_files(name).test_name
        hasTests = False
        for _folder, folders, files in os.walk(root / tests):
            folders[:] = [folder for folder in folders if folder != '__pycache__']
            hasTests = hasTests or any(names(fileName) for fileName in files)
        if not hasTests:
            continue
        keys = getattr(languages.runner_for(name), 'program_keys', frozenset())
        entry = entries[name] = {'tests': tests}
        for key, value in moved.items():
            if key in keys and config.moved_key(key) == name and value not in ('', []):
                entry[key] = value
        if config.moved_key('canary') == name and isinstance(moved.get('canary'), str):
            entry['canaries'] = [moved['canary']]
        if config.moved_key('canary_folders') == name and moved.get('canary_folders'):
            entry['canary_folders'] = moved['canary_folders']
    intended = {key: value for key, value in table.items() if key not in moved}
    if entries:
        intended['plugins'] = {**table.get('plugins', {}), **entries}
    section = ''.join('\n'.join(_entry_lines(name, entry)) + '\n' for name, entry in entries.items())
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
        paths.file_service().write_replacing(target, text.encode('utf-8'), mode=None)
    except (ValueError, StopIteration, tomllib.TOMLDecodeError, KeyError):
        return root, False, section
    return root, True, section
