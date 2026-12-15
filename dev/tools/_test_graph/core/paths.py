# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Shared path checks of the test graph: what kind of file a path is, which reader or plugin owns it, and how to show it.

Every answer comes from the path and the validated ``[tool.test_graph]`` table; nothing here reads a file. It also
loads the file service for checked reads and writes, and Session for environment records and safe display.

Promises:
- Classify a path (code, data, declared prose, test or support file) and name its reader or plugin from the
  path and the validated table alone, reading no file.
- Show every path through the session kernel's one display encoder.
"""

import functools
import hashlib
import os
import runpy
from pathlib import Path

from .. import languages


def repo_root_api():
    """Load ``tool_startup.py`` (its ``repo_root`` and ``tool_dir``) from the folder that holds the tools, or from the
    shared copy in ``templates/skills/_lib`` when this package sits in a source checkout's templates."""
    for folder in Path(__file__).resolve().parents:
        for helper in (folder / 'tool_startup.py', folder / 'skills' / '_lib' / 'tool_startup.py'):
            if helper.is_file():
                return runpy.run_path(str(helper))
    raise FileNotFoundError('tool_startup.py was not found above the test graph package')


def tool_folder():
    """The folder that holds the installed Cairn tools, as ``repo_root.tool_dir()`` names it."""
    return Path(repo_root_api()['tool_dir']())


@functools.cache
def file_service():
    """Promises:
    - Return the installed file service for graph reads and writes without loading Session or Git.
    - Raise RuntimeError if the file service is missing, linked or unusable.
    """
    try:
        return repo_root_api()['load_service']('files')
    except (ImportError, SyntaxError, OSError, RuntimeError, ValueError) as error:
        raise RuntimeError('the file service beside the graph tools is unusable') from error


_KERNEL = None


def session_kernel():
    """Return the session kernel beside the installed graph tools.

    Promises:
    - Load and cache the adjacent ``_session`` package through ``repo_root.load_package``.
    - Raise ``RuntimeError`` if the package is missing or linked, or the tools are outside a known location.
    """
    global _KERNEL
    if _KERNEL is None:
        try:
            api = repo_root_api()
            folder = Path(api['tool_dir']())
            name = '_cairn_graph_session_' + hashlib.sha256(str(folder).encode('utf-8', 'surrogateescape')).hexdigest()[:12]
            _KERNEL = api['load_package'](folder, '_session', name)
        except (RuntimeError, OSError) as error:
            raise RuntimeError('the session kernel (_session/ beside the tools) is missing or linked; refusing to run'
                               f' ({ascii(str(error))})') from None
    return _KERNEL


# ---------------------------------------------------------------------------
# Reading the two sides
# ---------------------------------------------------------------------------

# The folders the selector reads come from the configuration table (``load_config``): ``config['kinds']``
# maps each root prefix (ending in ``/``, compared with ``startswith``) to a kind that says how a ``.py``
# file is read and which data rules apply: ``walked`` (code; files come from a walk), ``code`` (code; files
# come from git's list of tracked files), ``plain`` (tracked Python source and file data) and
# ``listed`` (an id only; rules 1 and 2).
HEX40 = r'[0-9a-f]{40}'
_PROMISE_NAME = r'`{1,2}([A-Za-z_][\w.]*)(?:\([^`]*\))?`{1,2}'
WORKTREE = 'WORKTREE'
RESERVED_NAMES = frozenset(
    ['CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$']
    + [f'{name}{digit}' for name in ('COM', 'LPT') for digit in '0123456789¹²³']
)


def kind(path, config):
    """Return the kind of the root a path is under (see ``config['kinds']``), or None.

    A path under one of the table's ``unread_folders``, or named in its ``unread_files``, has no kind: the
    graph does not read it.

    Promises:
    - Return ``'root_file'`` for a configured root file, else the kind of the first configured root prefix that
      holds the path.
    - Return None for a path under ``unread_folders``, named in ``unread_files`` or outside every root.
    """
    if path in config['rootFiles']:
        return 'root_file'
    if path.startswith(config.get('unread', ())) or path in config.get('unreadFiles', ()):
        return None
    for prefix, kind in config['kinds'].items():
        if path.startswith(prefix):
            return kind
    return None


def prebuilt_suffixes(config):
    """Map configured compiled runners to the prebuilt suffixes their results depend on.

    Promises:
    - Return ``{runner: suffixes}`` for each enabled runner that declares ``prebuilt_suffixes``; runners declaring
      none are left out.
    """
    return {name: suffixes for name in config.get('plugins', {})
            if (suffixes := getattr(languages.runner_for(name), 'prebuilt_suffixes', ()))}


def is_prebuilt(path, suffixes, config):
    """Return whether a path is a prebuilt artifact the graph reads.

    Promises:
    - Return True when the path's suffix, compared without case, is one of ``suffixes`` and the path is not unread
      by the table.
    """
    return (os.path.splitext(path)[1].casefold() in suffixes and not path.startswith(config.get('unread', ()))
            and path not in config.get('unreadFiles', ()))


def code_reader(path, config):
    """Return the reader of a code path, or None.

    A reader that names a plugin (``PLUGIN``) reads a path only when ``config['plugins']`` holds that plugin, so a
    source file of a language the project has not enabled stays data.

    Promises:
    - Return None for a path no code reader handles, and for a reader whose plugin the configuration does not hold.
    - Read no file; the path's name alone decides.
    """
    reader = languages.reader_for(path)
    if reader is None or reader.ROLE != 'code':
        return None
    plugin = getattr(reader, 'PLUGIN', None)
    return reader if plugin is None or plugin in config.get('plugins', {}) else None


def document_reader(path):
    """Return the reader of a path that is a document, or None.

    Promises:
    - Return the registered reader of ``path`` when its role is ``document``; otherwise None.
    """
    reader = languages.reader_for(path)
    return reader if reader is not None and reader.ROLE == 'document' else None


def is_prose(path):
    """Return True for a prose file (regular Markdown).

    Promises:
    - Return True only for a path whose document reader calls it Markdown.
    """
    reader = document_reader(path)
    return reader is not None and reader.is_markdown(path)


def is_code_path(path, config):
    """Return True for source in a walked or tracked code tree.

    Promises:
    - Return True when a code reader handles the path and its root kind is ``walked``, ``code``, ``plain`` or
      ``declared``.
    """
    return code_reader(path, config) is not None and kind(path, config) in ('walked', 'code', 'plain', 'declared')


def is_declared_source(path, config):
    """Identify tracked source whose declaration is compared by the selector.

    Promises:
    - Return True for tracked Markdown or code under a ``declared`` root, whose declarations the selector compares.
    """
    return is_declared_markdown(path, config) or (is_code_path(path, config) and kind(path, config) == 'declared')


def is_declaration_document(path, config):
    """Identify readable document promise owners for coverage inspection.

    Promises:
    - Return True for a data file that a document reader can read, so coverage can inspect its declarations.
    """
    return document_reader(path) is not None and is_data(path, config)


def refused_source(content):
    """Separate read refusals from regular source when both listings have its blob ID.

    Promises:
    - Return True when the listed content starts with a NUL byte, the marker of a file the reader refused; False for
      None or ordinary content.
    """
    return content is not None and content.startswith(b'\0')


def is_declared_markdown(path, config):
    """Return whether this tracked Markdown file owns selector declarations.

    Promises:
    - Return True for Markdown under a ``declared`` root.
    """
    return is_prose(path) and kind(path, config) == 'declared'


def in_support_folder(plugin, relative_path):
    """Classify a slash-separated file path relative to the plugin's tests scope.

    Promises:
    - Return whether a directory component starts with one of the plugin's support prefixes.
    """
    return bool(plugin.support_prefixes) and any(
        folder.startswith(plugin.support_prefixes) for folder in relative_path.split('/')[:-1])


def source_plugin(path, config):
    """Find the enabled reader for a source file's declaration syntax under a configured root, if any.

    Promises:
    - Return the enabled language whose declaration extension ends the path, when the path is under a configured
      root.
    - Return None when no language is enabled, the path is outside every root or no enabled language declares its
      extension.
    """
    settings = config.get('plugins')
    if not settings or kind(path, config) is None:
        return None
    for key in settings:
        plugin = languages.test_files(key)
        if plugin.declaration_extension and path.endswith(plugin.declaration_extension):
            return plugin
    return None


def test_plugin(path, config):
    """Name a file's matching enabled test plugin, if any, under the validated test scope ``testsPrefix``.

    Promises:
    - Return the enabled plugin whose scope holds the path and whose naming rule accepts its name, else None.
    """
    name = path.rsplit('/', 1)[-1]
    if not path.startswith(config['testsPrefix']):
        return None
    for key, entry in config.get('plugins', {}).items():
        prefix = entry['tests'] + '/'
        plugin = languages.test_files(key)
        if (path.startswith(prefix) and plugin.test_name(name)
                and not in_support_folder(plugin, path[len(prefix):])):
            return key
    return None


def is_test_file(path, config):
    """Return True when the path is a test file of the tests root or of a configured plugin's scope.

    Promises:
    - Read no file; the path's name and the configuration decide.
    """
    return test_plugin(path, config) is not None


def is_folder_setup(path, config):
    """Return True for a file that sets up every test in its folder and below.

    Promises:
    - Return True when the path's code reader calls it a folder setup file (``is_folder_setup``).
    """
    reader = code_reader(path, config)
    return reader is not None and reader.is_folder_setup(path, config)


def is_data(path, config):
    """Return True for a file a root holds that is never parsed.

    A non-``.py`` file under a code root, and every file under any other root.

    Promises:
    - Return True for a file under a configured root that is not code: a file no code reader handles under a code
      root, and every file under any other root.
    """
    return kind(path, config) is not None and not is_code_path(path, config)


def display(text):
    """Return a path that is safe to show in a terminal: the session kernel's one display encoder."""
    return session_kernel().encode_display(text)
