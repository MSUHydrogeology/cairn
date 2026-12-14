# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read and validate the repository's ``[tool.test_graph]`` table.

``load_config`` reads it once per command: it opens only the ``pyproject.toml`` files from the tool's folder up to
the folder that holds ``.git``, each only if a regular non-link file of at most 64 KiB, and parses them with
``tomllib`` as data, never running them. Every project name the graph uses (folders, markers, the re-export and
dispatch modules) comes from this table.

Promises:
- ``load_config`` returns the validated repository table, its hash and resolved
  names. Values use portable paths and consistent spelling. Package-free tables
  require a code root and empty package settings. The table stays within its
  checkout and the tool refuses a link for a configured root file.
- An optional ``pythonpath`` table key names folders (relative, inside the root,
  no links) that tests import from; a ``src/`` layout uses ``["src"]``.
"""

import hashlib
import json
import os
import re
import tomllib
from pathlib import Path

from . import paths
from .. import languages


CONFIG_LIMIT = 64 * 1024
_CONFIG_STRING = 100
_CONFIG_LIST = 32
_CONFIG_KINDS = {'package': 'walked', 'tests': 'walked', 'code': 'code', 'plain': 'plain',
                 'listed': 'listed', 'declared': 'declared'}
_OPTIONAL_CONFIG_KEYS = {'unread_folders', 'unread_files', 'text_guards', 'pythonpath', 'release_env_drop', 'plugins',
                         'launchers', 'routine_run_file_threshold', 'broad_run_file_threshold'}
_CONFIG_KEYS = {
    'roots': list, 'root_files': list, 'reexport_module': str, 'dispatch_file': str, 'dispatch_prefix': str,
    'skip_marker': str, 'skip_folder': str,
    'broad_folders': list, 'program_folders': list, 'home_files': list,
    'deps_skip_extras': list, 'deps_skip_packages': list, 'programs': list,
}
# Table keys that only steer what the selector reads or which files a canary runs. They cannot change a
# test's result, so the environment fingerprint's settings hash leaves them out.
_CLERICAL_KEYS = frozenset({'unread_folders', 'unread_files', 'broad_folders', 'text_guards', 'root_files', 'home_files',
                            'launchers', 'routine_run_file_threshold', 'broad_run_file_threshold'})
_ENTRY_KEYS = frozenset({'tests', 'setup', 'canaries', 'canary_folders'})  # every language's own entry keys
IDENTIFIER = r'[A-Za-z_][A-Za-z0-9_]{0,99}'
_PROGRAM_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]{0,39}'
FOLDER_PART = r'[A-Za-z0-9_][A-Za-z0-9._-]*'
_HOME_PART = r'\.?[A-Za-z0-9_][A-Za-z0-9._-]*'
_DEPS_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]*'
OPERATORS = ('and', 'or', 'not')


def plugin_inputs(name, entry):
    """Ask a runner which configured files belong in its result keys.

    Promises:
    - Return the configured files a language's runner names through its ``project_inputs`` for ``entry``, as a set.
    - Return an empty set when the entry holds only ``tests``, ``setup`` and ``canaries`` or the runner names no
      inputs.
    """
    if not set(entry) - {'tests', 'setup', 'canaries'}:
        return set()
    method = getattr(languages.runner_for(name), 'project_inputs', None)
    return method(entry) if method else set()


def entry_setting(config, name, key, default=None):
    """Return one setting of an enabled language's entry in ``config['plugins']`` (or ``default``)."""
    return config.get('plugins', {}).get(name, {}).get(key, default)


def _root_settings_files(plugins):
    """Return ``{(language, key): file name}``: the settings files the registered languages' entries name in the root."""
    return {(name, key): entry[key] for name, entry in plugins.items()
            if name in languages.BACKENDS and isinstance(entry, dict)
            for key in getattr(languages.runner_for(name), 'root_file_keys', ()) if key in entry}


def python_input(config):
    """Return the Python entry's relative ``python_interpreter`` path, which the result keys read as an input.

    Promises:
    - Return the configured ``python_interpreter`` when it is a relative path with a ``/``; otherwise None.
    """
    path = entry_setting(config, 'python', 'python_interpreter', '')
    return path if '/' in path and not os.path.isabs(path) else None


def config_text(value, key, pattern, empty=False):
    """Return ``value`` if it is text of at most 100 characters that fully matches ``pattern``.

    ``empty`` also accepts ``''`` (the feature is off). Anything else raises ``ValueError`` naming ``key``.

    Promises:
    - Return ``value`` unchanged when it is text of at most 100 characters that fully matches ``pattern``.
    - Accept ``''`` only when ``empty`` is set; refuse an operator word where an identifier is asked for.
    - Raise ``ValueError`` naming ``key`` for anything else.
    """
    if not isinstance(value, str) or len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: must be text of at most {_CONFIG_STRING} characters')
    if not value:
        if empty:
            return value
        raise ValueError(f'{key}: must not be empty')
    if not re.fullmatch(pattern, value) or value in OPERATORS and pattern == IDENTIFIER:
        raise ValueError(f'{key}: {paths.display(value)[:60]} does not follow the rule for its kind')
    return value


def config_path(value, key, home=False, empty=False):
    """Return the ``/``-separated parts of a folder or file path the table names.

    Each part is a plain name (a repository part may not start with ``.``; a home part may, but not
    ``.git``), not ending in ``.``, not a reserved device name; the path has no leading or trailing ``/``.

    Promises:
    - Return the path's ``/``-separated parts when every part is a plain name of its kind and the path is at most
      100 characters.
    - Return ``[]`` for ``''`` when ``empty`` is set.
    - Raise ``ValueError`` naming ``key`` for a non-text value, a part ending in ``.``, a reserved device name,
      ``.git`` in a home path or an empty part.
    """
    if empty and value == '':
        return []
    if not isinstance(value, str):
        raise ValueError(f'{key}: must be text')
    parts = value.split('/')
    for part in parts:
        config_text(part, key, _HOME_PART if home else FOLDER_PART)
        if (part.endswith('.') or part.split('.', 1)[0].rstrip(' ').upper() in paths.RESERVED_NAMES
                or home and part.casefold() == '.git'):
            raise ValueError(f'{key}: {paths.display(part)[:60]} is not allowed in a path')
    if len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: a path may hold at most {_CONFIG_STRING} characters')
    return parts


def _config_entries(value, key, keys, limit=_CONFIG_LIST):
    """Return the entries of a list of tables, each holding only ``keys`` (a dict of name to required)."""
    if not isinstance(value, list) or len(value) > limit or not all(isinstance(entry, dict) for entry in value):
        raise ValueError(f'{key}: must be a list of at most {limit} tables')
    for entry in value:
        extra = set(entry) - set(keys)
        if extra:
            raise ValueError(f'{key}: unknown key {paths.display(str(sorted(extra)[0]))[:60]}')
        missing = [name for name, required in keys.items() if required and name not in entry]
        if missing:
            raise ValueError(f'{key}: an entry has no {missing[0]}')
    return value


def moved_key(key):
    """Return the language that accepts a table key which used to sit at the top level, or None.

    Promises:
    - Return the name of the language whose runner now accepts a former top-level table key, or None when no
      language claims it.
    """
    for name in languages.BACKENDS:
        if key in getattr(languages.runner_for(name), 'moved_keys', ()):
            return name
    return None


def _validate_plugins(table, testsPath):
    """Check plugin names, scopes and tracked input names as data.

    Promises:
    - Refuse a table that enables no language, an unregistered name, and an entry without ``tests`` and at least one
      canary file or canary folder (a language with declarations also needs ``setup``).
    - Refuse two scopes that overlap on the same suffix; scopes of different suffixes may share a folder.
    """
    plugins = table.get('plugins')
    if not isinstance(plugins, dict) or not plugins:
        raise ValueError('plugins: the table enables no language; add [tool.test_graph.plugins.<name>] '
                         '(`python dev/tools/test_graph.py init --convert` moves an older table)')
    if len(plugins) > len(languages.BACKENDS):
        raise ValueError('plugins: must be a table of registered plugin settings')
    skip = table['skip_folder']
    scopes = []
    for name, entry in plugins.items():
        plugin = languages.test_files(name)
        if plugin is None:
            raise ValueError('plugins: an unregistered plugin was named')
        label = 'plugins.' + name
        needed = {'tests', 'setup'} if plugin.declaration_extension else {'tests'}
        if not isinstance(entry, dict) or not needed <= set(entry) or not ({'canaries', 'canary_folders'} & set(entry)):
            raise ValueError(f'{label}: supply {", ".join(sorted(needed))}, canaries or canary_folders, '
                             'and optional program names')
        extra = set(entry) - _ENTRY_KEYS
        keys = getattr(languages.runner_for(name), 'program_keys', frozenset()) if extra else frozenset()
        if extra - keys:
            raise ValueError(f'{label}: unknown runner setting')
        runner = languages.runner_for(name)
        validator = getattr(runner, 'validate_settings', None) if extra or getattr(runner, 'requires_settings', False) else None
        if validator:
            validator(entry)
        for key in (() if validator else extra):
            value = entry[key]
            if not isinstance(value, str) or not value or len(value) > _CONFIG_STRING or not value.isprintable():
                raise ValueError(f'{label}.{key}: use a printable program name or path')
            if len(value) >= 2 and value[0] in '/\\' and value[1] in '/\\':
                raise ValueError(f'{label}.{key}: network paths are not allowed')
            if not os.path.isabs(value) and '/' in value:
                if '\\' in value or ':' in value or any(part in ('', '.', '..') for part in value.split('/')):
                    raise ValueError(f'{label}.{key}: use a plain checkout-relative path')
        prefix = '/'.join(config_path(entry['tests'], label + '.tests')) + '/'
        suffix = plugin.suffix.casefold()
        if not prefix.startswith(testsPath + '/') or any(
                suffix == other and (prefix.casefold().startswith(base) or base.startswith(prefix.casefold()))
                for base, other in scopes):
            raise ValueError(f'{label}.tests: use a distinct scope inside the tests root')
        scopes.append((prefix.casefold(), suffix))
        if plugin.declaration_extension:
            setup = '/'.join(config_path(entry['setup'], label + '.setup'))
            reserved = set(table.get('unread_files', ())) | set(_root_settings_files(plugins).values())
            if (not setup.endswith(plugin.declaration_extension) or plugin.test_name(setup.rsplit('/', 1)[-1])
                    or setup in reserved or any(setup.startswith(folder + '/') for folder in table.get('unread_folders', ()))):
                raise ValueError(f'{label}.setup: use a readable plugin source file outside test discovery')
        canaries = entry.get('canaries', [])
        folders = entry.get('canary_folders', [])
        if (not isinstance(canaries, list) or not isinstance(folders, list) or len(canaries) > _CONFIG_LIST
                or len(folders) > _CONFIG_LIST or not canaries and not folders):
            raise ValueError(f'{label}.canaries: name one or more test files or canary folders '
                             f'(at most {_CONFIG_LIST} each)')
        for path in canaries:
            support = (isinstance(path, str) and path.startswith(prefix)
                       and paths.in_support_folder(plugin, path[len(prefix):]))
            if not support:
                config_path(path, label + '.canaries')
            if (support or not path.startswith(prefix) or not plugin.test_name(path.rsplit('/', 1)[-1])
                    or path in table.get('unread_files', ())
                    or any(path.startswith(folder + '/') for folder in table.get('unread_folders', ()))
                    or skip and path.casefold().startswith(f'{testsPath}/{skip}/'.casefold())):
                raise ValueError(f'{label}.canaries: use test files within the plugin scope')
        if len({path.casefold() for path in canaries}) != len(canaries):
            raise ValueError(f'{label}.canaries: test files must be distinct')
        for folder in folders:
            full = (prefix + '/'.join(config_path(folder, label + '.canary_folders'))).casefold()
            if skip and (full == f'{testsPath}/{skip}'.casefold() or full.startswith(f'{testsPath}/{skip}/'.casefold())):
                raise ValueError(f'{label}.canary_folders: a canary folder may not be inside the skip folder')


def validate_table(table):
    """Raise ``ValueError`` naming the key unless ``table`` follows every rule of the configuration table.

    The rules are the plan's Validation paragraph; this checks values only (no file is looked at).

    Promises:
    - Return None for a table that follows every rule of ``[tool.test_graph]``, reading no file.
    - Raise ``ValueError`` naming the first key that breaks a rule; a key that moved to a language entry names that
      entry and ``init --convert``.
    """
    if not isinstance(table, dict):
        raise ValueError('[tool.test_graph] must be a table')
    for key in table:
        if key not in _CONFIG_KEYS and key not in _OPTIONAL_CONFIG_KEYS:
            if (home := moved_key(key)) is not None:
                raise ValueError(f'{paths.display(str(key))[:60]}: this key now belongs in [tool.test_graph.plugins.{home}]; '
                                 'run `python dev/tools/test_graph.py init --convert`')
            raise ValueError(f'unknown key {paths.display(str(key))[:60]}')
    for key, kind in _CONFIG_KEYS.items():
        if key not in table:
            raise ValueError(f'{key}: the key is absent')
        if not isinstance(table[key], kind) or isinstance(table[key], bool):
            raise ValueError(f'{key}: must be {"text" if kind is str else "a list"}')
    key = 'launchers'
    launchers = table.get(key, [])
    if not isinstance(launchers, list) or len(launchers) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} names')
    for value in launchers:
        config_text(value, key, r'[A-Za-z0-9][A-Za-z0-9-]*')
    if len(set(launchers)) != len(launchers):
        raise ValueError(f'{key}: names must be unique')
    key = 'unread_folders'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in unread:
        config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: folders must be unique')
    key = 'unread_files'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} files')
    for value in unread:
        config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: files must be unique')
    key = 'pythonpath'
    extra = table.get(key, [])
    if not isinstance(extra, list) or len(extra) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in extra:
        config_path(value, key)
    if len(set(extra)) != len(extra):
        raise ValueError(f'{key}: folders must be unique')
    if not isinstance(table.get('text_guards', True), bool):
        raise ValueError('text_guards: must be true or false')
    for key in ('root_files', 'broad_folders', 'program_folders', 'home_files', 'deps_skip_extras',
                'deps_skip_packages'):
        if len(table[key]) > _CONFIG_LIST:
            raise ValueError(f'{key}: at most {_CONFIG_LIST} entries')
    roots = _config_entries(table['roots'], 'roots', {'path': True, 'kind': True, 'name': False}, 16)
    if not roots:
        raise ValueError('roots: at least one root is needed')
    seen = []
    for entry in roots:
        parts = config_path(entry['path'], 'roots')
        if not isinstance(entry['kind'], str) or entry['kind'] not in _CONFIG_KINDS:
            raise ValueError(f'roots: the kind must be one of {", ".join(_CONFIG_KINDS)}')
        if (entry['kind'] == 'package') != ('name' in entry):
            raise ValueError('roots: only the package root has a name, and it must')
        if 'name' in entry:
            config_text(entry['name'], 'roots', IDENTIFIER)
            if len(parts) != 1:
                raise ValueError('roots: the package path must be one folder name')
        seen.append('/'.join(parts).casefold() + '/')
    kinds = [entry['kind'] for entry in roots]
    if kinds.count('package') > 1 or kinds.count('tests') != 1 or not ({'package', 'code'} & set(kinds)):
        raise ValueError('roots: one tests root, at most one package root, and at least one package or code root')
    for index, prefix in enumerate(seen):
        if any(prefix.startswith(other) or other.startswith(prefix) for other in seen[:index]):
            raise ValueError('roots: no root may be inside, or equal to, another')
    config_text(table['reexport_module'], 'reexport_module', IDENTIFIER, empty=True)
    if 'package' not in kinds:
        for key in ('reexport_module', 'dispatch_file'):
            if table[key]:
                raise ValueError(f'{key}: must be empty without a package root')
    if table['dispatch_file'] and not config_path(table['dispatch_file'], 'dispatch_file')[-1].endswith('.py'):
        raise ValueError('dispatch_file: must end in .py')
    config_text(table['dispatch_prefix'], 'dispatch_prefix', IDENTIFIER, empty=True)
    if bool(table['dispatch_file']) != bool(table['dispatch_prefix']):
        raise ValueError('dispatch_prefix: empty exactly when dispatch_file is empty')
    config_text(table['skip_marker'], 'skip_marker', IDENTIFIER, empty=True)
    for key in ('routine_run_file_threshold', 'broad_run_file_threshold'):
        if key in table and (type(table[key]) is not int or not 0 < table[key] <= 10000):
            raise ValueError(f'{key}: must be a whole number from 1 to 10000')
    drop = table.get('release_env_drop', [])
    if not isinstance(drop, list) or len(drop) > _CONFIG_LIST:
        raise ValueError(f'release_env_drop: use a list of at most {_CONFIG_LIST} variable names')
    for key in drop:
        config_text(key, 'release_env_drop', r'[A-Za-z_][A-Za-z0-9_]*')
    if len({key.upper() for key in drop}) != len(drop):
        raise ValueError('release_env_drop: use distinct variable names')
    taken = {entry['path'].split('/')[0].casefold() for entry in roots}
    plugins = table.get('plugins')
    for (_, key), value in _root_settings_files(plugins if isinstance(plugins, dict) else {}).items():
        if len(config_path(value, key)) != 1:
            raise ValueError(f'{key}: must be a file name in the root')
        taken.add(value.casefold())
    for name in table['root_files']:
        if len(config_path(name, 'root_files')) != 1 or name.casefold() in taken:
            raise ValueError('root_files: use distinct file names in the root that do not match other roots or a '
                             "language's settings file")
        taken.add(name.casefold())
    testsPath = next(entry['path'] for entry in roots if entry['kind'] == 'tests')
    _validate_plugins(table, testsPath)
    for folder in table['broad_folders']:
        config_path(folder, 'broad_folders')
    for folder in table['program_folders']:
        config_path(folder, 'program_folders', home=True)
    fileNames = [config_path(name, 'home_files', home=True)[-1].casefold() for name in table['home_files']]
    if len(set(fileNames)) != len(fileNames):
        raise ValueError('home_files: the file names must differ')
    for name in table['deps_skip_extras']:
        config_text(name, 'deps_skip_extras', _DEPS_NAME)
    for name in table['deps_skip_packages']:
        config_text(name, 'deps_skip_packages', _DEPS_NAME + r'\*?')
    programs = _config_entries(table['programs'], 'programs', {'name': True, 'marker': False})
    names = [config_text(entry['name'], 'programs', _PROGRAM_NAME).casefold() for entry in programs]
    if len(set(names)) != len(names) or any(
            name.split('.', 1)[0].rstrip(' ').upper() in paths.RESERVED_NAMES for name in names):
        raise ValueError('programs: names must differ ignoring case and not be a device name')
    markers = [config_text(entry['marker'], 'programs', IDENTIFIER) for entry in programs if 'marker' in entry]
    guard = entry_setting(table, 'python', 'guard_marker', '')
    if len(set(markers)) != len(markers) or set(markers) & {table['skip_marker'], guard}:
        raise ValueError('programs: markers must differ from each other and from the skip and guard markers')
    if table['skip_marker'] and table['skip_marker'] == guard:
        raise ValueError('guard_marker: must differ from skip_marker')


def exact_entry(pathBase, parts, key, isFile=False):
    """Check that each part is the exact name (case too) of an entry of its parent; return the path.

    Every part must be a real folder (no link or junction); the last must be a regular, non-link
    file when ``isFile``. Raises ``ValueError`` naming ``key``.

    Promises:
    - Return the joined path when each part names an entry of its parent exactly, case included.
    - Raise ``ValueError`` naming ``key`` for a missing part, a link or junction, a part that is not a folder, or a
      last part that is not a regular file when ``isFile`` is set.
    """
    pathCurrent = Path(pathBase)
    for index, part in enumerate(parts):
        wantFile = isFile and index == len(parts) - 1
        try:
            with os.scandir(pathCurrent) as entries:
                found = next((entry for entry in entries if entry.name == part), None)
        except OSError:
            found = None
        if found is None:
            raise ValueError(f'{key}: {paths.display(part)} is not there (spelling and case count)')
        if found.is_symlink() or found.is_junction() or not (
                found.is_file(follow_symlinks=False) if wantFile else found.is_dir(follow_symlinks=False)):
            raise ValueError(f'{key}: {paths.display(part)} is a link or not a {"file" if wantFile else "folder"}')
        pathCurrent = pathCurrent / part
    return pathCurrent


PYPROJECT_PROBLEM = 'pyproject.toml is not a plain TOML file of at most 64 KiB'


def read_pyproject_bytes(folder):
    """Return the bytes of one folder's ``pyproject.toml`` through the session kernel's checked reader.

    Promises:
    - Return the file's bytes when it is a regular, non-link file of at most ``CONFIG_LIMIT`` bytes that does not
      change during the read; return None when the folder has no such file.
    - Raise ``ValueError`` with ``PYPROJECT_PROBLEM`` and no file content for a link, a non-file, a file that changes
      during the read or one over the limit.
    """
    folder = Path(folder)
    kernel = paths.session_kernel()
    try:
        return kernel.read_regular_bytes(folder / 'pyproject.toml', CONFIG_LIMIT, root=folder)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except (OSError, kernel.LifecycleError):
        raise ValueError(PYPROJECT_PROBLEM) from None


def read_pyproject(folder):
    """Return the parsed ``pyproject.toml`` of one folder as a dict, or None when the folder has no such file.

    The file must be a regular, non-link file of at most 64 KiB, in strict UTF-8 and TOML, parsed as data with
    ``tomllib``; anything else is a ``ValueError`` with fixed text and no file content.
    """
    raw = read_pyproject_bytes(folder)
    if raw is None:
        return None
    try:
        return tomllib.loads(raw.decode('utf-8'))
    except (ValueError, RecursionError, MemoryError):  # ValueError: bad UTF-8 or TOML, or an integer over Python's digit limit
        raise ValueError(PYPROJECT_PROBLEM) from None


def settings_hash(table):
    """Return the hash of the settings that can change a test's result: the environment fingerprint's part.

    The table minus ``_CLERICAL_KEYS`` and, in each language's entry, the keys its runner calls clerical (what it
    binds into its own identity or only uses to find canary files), as sorted JSON. A key not named there counts.
    """
    kept = {key: value for key, value in table.items() if key not in _CLERICAL_KEYS}
    plugins = kept.get('plugins')
    if isinstance(plugins, dict):
        kept['plugins'] = {
            name: {key: value for key, value in entry.items()
                   if key not in getattr(languages.runner_for(name), 'clerical_keys', ())}
            for name, entry in plugins.items()}
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode('utf-8')).hexdigest()


def load_config(start):
    """Return the validated ``[tool.test_graph]`` table of the repository the tool is in, as a plain dict.

    The walk goes from ``start`` (the tool's folder) upward and stops at the first folder that holds a
    ``.git`` entry (folder or file); it never looks above it. That folder is the root, and its
    ``pyproject.toml`` must hold the table. A table found in any folder without a ``.git`` entry, or
    none in the one with it, is refused. The old ``tool.test_board`` key is refused as well.
    The result holds the table's own keys with their validated
    values, plus ``root`` (a ``Path``), ``toolFolder`` (the tool's folder, ``/``-separated, relative to the
    root: ``start``), ``packagePrefix``, ``packageName``, ``testsPrefix`` and ``kinds``
    (prefix ending in ``/`` to ``walked``, ``code``, ``plain`` or ``listed``), ``hash`` (SHA-256 of the
    table alone, as sorted JSON, so it is the same in every worktree) and ``settingsHash`` (``settings_hash``).

    Every failure is a ``ValueError`` naming the key and the rule, or one with fixed text for a file that
    cannot be read; no file content is quoted. Nothing is imported or run.
    """
    folder = Path(start).resolve()
    while True:
        # The folder's pyproject.toml, read by ``read_pyproject`` (None when the folder has none).
        table = None
        parsed = read_pyproject(folder)
        if parsed is not None:
            tool = parsed.get('tool')
            if isinstance(tool, dict):
                if 'test_board' in tool:
                    if 'test_graph' in tool:
                        raise ValueError('pyproject.toml contains both tool.test_board and tool.test_graph')
                    raise ValueError('rename [tool.test_board] to [tool.test_graph] in pyproject.toml')
                table = tool.get('test_graph')
        if os.path.lexists(folder / '.git'):
            break
        if table is not None:
            raise ValueError('a [tool.test_graph] table is in a folder that is not the repository top')
        if folder.parent == folder:
            raise ValueError('no repository (.git) holds the tool')
        folder = folder.parent
    if table is None:
        raise ValueError('pyproject.toml in the repository top has no [tool.test_graph] table')
    validate_table(table)
    toolParts = list(Path(start).resolve().relative_to(folder).parts)  # the walk began at start, so folder holds it
    plugins = table.get('plugins', {})
    rootFiles = frozenset(table['root_files']) | {entry['setup'] for entry in plugins.values() if 'setup' in entry} | {
        path for name, entry in plugins.items() for path in plugin_inputs(name, entry)}
    if pythonInput := python_input(table):
        rootFiles |= {pythonInput}
    config = dict(table, packagePrefix='', packageName='', rootFiles=rootFiles)
    config['root'] = folder
    config['toolFolder'] = '/'.join(toolParts)
    config['kinds'] = {}
    config['text_guards'] = table.get('text_guards', True)
    config['unread'] = tuple(path + '/' for path in table.get('unread_folders', []))
    config['unreadFiles'] = frozenset(table.get('unread_files', []))
    toolCase = [part.casefold() for part in toolParts]
    for entry in table['roots']:
        prefix = entry['path'] + '/'
        config['kinds'][prefix] = _CONFIG_KINDS[entry['kind']]
        if entry['kind'] == 'package':
            config['packagePrefix'], config['packageName'] = prefix, entry['name']
        elif entry['kind'] == 'tests':
            config['testsPrefix'] = prefix
        else:
            continue
        if toolCase[:prefix.count('/')] == [part.casefold() for part in prefix.split('/')[:-1]]:
            raise ValueError('roots: the tool folder may not be at or under the tests or package root')
    config['hash'] = hashlib.sha256(json.dumps(table, sort_keys=True).encode('utf-8')).hexdigest()
    config['settingsHash'] = settings_hash(table)
    for entry in table['roots']:
        exact_entry(folder, entry['path'].split('/'), 'roots')
    for name, entry in plugins.items():
        label = 'plugins.' + name
        exact_entry(folder, entry['tests'].split('/'), label + '.tests')
        if 'setup' in entry:
            exact_entry(folder, entry['setup'].split('/'), label + '.setup', isFile=True)
        for path in entry.get('canaries', ()):
            exact_entry(folder, path.split('/'), label + '.canaries', isFile=True)
        for name in entry.get('canary_folders', ()):
            exact_entry(folder.joinpath(*entry['tests'].split('/')), name.split('/'), label + '.canary_folders')
    for (name, key), value in _root_settings_files(plugins).items():
        exact_entry(folder, [value], f'plugins.{name}.{key}', isFile=True)
    if config['packagePrefix']:
        exact_entry(folder, [*config['packagePrefix'].split('/')[:-1], '__init__.py'], 'roots', isFile=True)
    config['codeRootNames'] = {
        name: name for entry in table['roots'] if entry['kind'] == 'code'
        for name in [entry['path']] if re.fullmatch(IDENTIFIER, name) and name not in OPERATORS
    } if not config['packagePrefix'] else {}
    config['pythonpath'] = tuple(table.get('pythonpath', []))
    for entry in config['pythonpath']:
        pathEntry = exact_entry(folder, entry.split('/'), 'pythonpath')
        if entry in config['codeRootNames']:
            # Tests import the packages inside it by their own names, not by the folder's.
            del config['codeRootNames'][entry]
            for child in sorted(os.listdir(pathEntry)):
                if (re.fullmatch(IDENTIFIER, child) and child not in OPERATORS
                        and (pathEntry / child / '__init__.py').is_file()
                        and not (pathEntry / child).is_symlink()):
                    config['codeRootNames'][child] = f'{entry}/{child}'
    for name in table['root_files']:
        exact_entry(folder, [name], 'root_files', isFile=True)
    pathPackage = folder.joinpath(*config['packagePrefix'].split('/')[:-1])
    if table['dispatch_file']:
        exact_entry(pathPackage, table['dispatch_file'].split('/'), 'dispatch_file', isFile=True)
    if table['reexport_module']:
        try:
            exact_entry(pathPackage, [table['reexport_module'] + '.py'], 'reexport_module', isFile=True)
        except ValueError:
            exact_entry(pathPackage, [table['reexport_module'], '__init__.py'], 'reexport_module', isFile=True)
    pathTests = folder.joinpath(*config['testsPrefix'].split('/')[:-1])
    if table['skip_folder']:
        exact_entry(pathTests, table['skip_folder'].split('/'), 'skip_folder')
    for name in table['broad_folders']:
        exact_entry(pathTests, name.split('/'), 'broad_folders')
    return config
