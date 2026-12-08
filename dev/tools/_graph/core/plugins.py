# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bundled test file ownership and declarations for the promise graph.

Promises:
- Resolve test ownership from built-in plugin rules and configured scopes.
- Read file-level MATLAB declarations without executing project code.
"""

from dataclasses import dataclass
import re
from typing import Callable


@dataclass(frozen=True)
class FileDeclarations:
    promises: tuple[str, ...]
    guards: tuple[str, ...]
    calls: tuple[str, ...]


@dataclass(frozen=True)
class Plugin:
    test_name: Callable[[str], bool]
    declaration_extension: str = ''
    declarations: Callable[[bytes], FileDeclarations] | None = None
    runner_module: str = ''


def _pytest_test(name):
    return name.endswith('.py') and (name.startswith('test_') or name.endswith('_test.py'))


def _matlab_test(name):
    stem = name.removesuffix('.m').casefold()
    return name.endswith('.m') and (stem.startswith('test') or stem.endswith('test'))


_MATLAB_DECLARATION = re.compile(r'^(Promises|Guards|Calls):\s*(.*)$', re.IGNORECASE)
_MATLAB_COMMENT_HEADING = re.compile(r'^[A-Za-z][\w -]*:\s*(.*)$')
_MATLAB_ENTRY = re.compile(r'^(function|classdef)\b')
_FILE_PATH_PART = re.compile(r'[A-Za-z0-9_+@.-]+')
_SOURCE_LIMIT = 2 * 1024 * 1024


def _header_comments(lines):
    """Read opening comments, including the help block after an entry declaration."""
    before_entry = True
    continuation = False
    for raw in lines:
        line = raw.strip()
        if continuation:
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        elif not line:
            continue
        elif line.startswith('%'):
            yield line[1:].strip()
        elif before_entry and _MATLAB_ENTRY.match(line):
            before_entry = False
            continuation = line.split('%', 1)[0].rstrip().endswith('...')
        else:
            return


def _file_path(value):
    parts = value.split('/')
    return bool(value) and len(value) <= 240 and all(
        _FILE_PATH_PART.fullmatch(part) and not part.startswith('.') and not part.endswith('.')
        for part in parts
    )


def matlab_declarations(raw):
    """Read Promises, Guards and Calls from a file's opening comment block."""
    if not isinstance(raw, bytes) or len(raw) > _SOURCE_LIMIT or b'\0' in raw:
        raise ValueError('unreadable MATLAB declaration')
    sections = {}
    active = None
    for line in _header_comments(raw.decode('utf-8-sig').splitlines()):
        declaration = _MATLAB_DECLARATION.fullmatch(line)
        if declaration:
            active = declaration[1].lower()
            if active in sections or declaration[2]:
                raise ValueError('invalid MATLAB declaration header')
            sections[active] = []
        elif _MATLAB_COMMENT_HEADING.fullmatch(line):
            active = None
        elif active and line:
            if active == 'promises':
                sections[active].append(line)
            elif line.startswith('- ') and _file_path(line[2:].strip()):
                sections[active].append(line[2:].strip())
            else:
                raise ValueError('MATLAB guards and calls must name exact repository files')
    if any(not lines for lines in sections.values()):
        raise ValueError('empty MATLAB declaration')
    return FileDeclarations(tuple(sections.get('promises', ())),
                            tuple(dict.fromkeys(sections.get('guards', ()))),
                            tuple(dict.fromkeys(sections.get('calls', ()))))


PLUGINS = {
    'pytest': Plugin(_pytest_test),
    'matlab': Plugin(_matlab_test, '.m', matlab_declarations, 'test_graph_matlab'),
}


def test_plugin(path, tests_prefix, settings):
    """Name a file's matching configured test plugin, if any."""
    name = path.rsplit('/', 1)[-1]
    if not path.startswith(tests_prefix):
        return None
    if PLUGINS['pytest'].test_name(name):
        return 'pytest'
    for key, entry in settings.items():
        if path.startswith(entry['tests'] + '/') and PLUGINS[key].test_name(name):
            return key
    return None


def source_plugin(path, settings):
    """Find the enabled reader for a source file's declaration syntax."""
    for key in settings:
        plugin = PLUGINS[key]
        if plugin.declaration_extension and path.endswith(plugin.declaration_extension):
            return plugin
    return None
