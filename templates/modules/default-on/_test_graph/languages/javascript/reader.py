# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The JavaScript reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.js`` files only when the project's configuration holds the ``javascript`` plugin. A definition is a
top-level ``function``, ``class``, ``const``, ``let`` or ``var`` (with or without ``export``); a method belongs to its
class. Blocks are the braces. Comments are ``//`` and ``/* */``; strings are ``'``, ``"`` and the backtick, and a
``/`` starts a pattern only where a value cannot end. A file whose strings, comments or brackets do not balance is
refused. The header is the first ``//`` comment block, after any ``import`` or ``export`` line. A definition is public
when it is exported (``export``, an ``export { }`` list, ``export default name`` or CommonJS ``exports``); a test's
relative ``import ... from`` and ``require`` of a ``.js`` file are its links, a named import with its member.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'javascript'

_EXPORT_LIST = re.compile(r'\bexport\s*\{([^}]*)\}')
_EXPORT_DEFAULT = re.compile(r'\bexport\s+default\s+([A-Za-z_$][\w$]*)\s*;?\s*$', re.MULTILINE)
_COMMONJS_OBJECT = re.compile(r'\bmodule\.exports\s*=\s*\{([^}]*)\}')
_COMMONJS_NAME = re.compile(r'\b(?:module\.)?exports\.([A-Za-z_$][\w$]*)\s*=|\bmodule\.exports\s*=\s*([A-Za-z_$][\w$]*)\s*;?\s*$',
                           re.MULTILINE)
_IDENTIFIER = re.compile(r'[A-Za-z_$][\w$]*')
_IMPORT = re.compile(r"""\bimport\s+(?P<clause>[^;'"]*?)\s*from\s*['"](?P<ref>[^'"]+)['"]""")
_REQUIRE = re.compile(r"""(?:\b(?:const|let|var)\s+(?P<lhs>\{[^}]*\}|[A-Za-z_$][\w$]*)\s*=\s*)?\brequire\(\s*['"](?P<ref>[^'"]+)['"]\s*\)""")


def _exported(line, name, code):
    """JavaScript's rule: a definition is public when it is exported, by ``export``, an export list or CommonJS."""
    if re.match(r'export\b', line):
        return True
    listed = set()
    for found in _EXPORT_LIST.finditer(code):
        listed.update(item.split(' as ')[0].strip() for item in found[1].split(','))
    for found in _COMMONJS_OBJECT.finditer(code):
        listed.update(_IDENTIFIER.findall(found[1]))
    listed.update(found[1] or found[2] for found in _COMMONJS_NAME.finditer(code))
    listed.update(found[1] for found in _EXPORT_DEFAULT.finditer(code))
    return name in listed


def _members(clause):
    """Return ``[(bound name, member or None)]`` for an import clause or a destructuring pattern."""
    found, clause = [], clause.strip()
    named = re.search(r'\{([^}]*)\}', clause)
    if named:
        for item in named[1].split(','):
            parts = re.split(r'\s+as\s+|\s*:\s*', item.strip())
            if parts[0]:
                found.append((parts[-1], parts[0]))
        clause = (clause[:named.start()] + clause[named.end():]).strip(' ,')
    if clause:  # a default name, or `* as ns`, or the whole value of a require
        found.append((clause.split()[-1], None))
    return found


def _links(code):
    """Read the relative imports and requires of a file: ``[(bound name, reference, member or None)]``."""
    found = []
    for pattern, key in ((_IMPORT, 'clause'), (_REQUIRE, 'lhs')):
        for match in pattern.finditer(code):
            if not match['ref'].startswith('.'):
                continue
            members = _members(match[key] or '')
            found.extend((bound, match['ref'], member) for bound, member in members or [('', None)])
    return found


def _resolve(reference, path):
    """Name the files a relative reference may mean: the file with or without its suffix, or a folder's index."""
    base = scan.join_relative(reference, path)
    if base is None:
        return []
    return [base] if base.endswith(('.js', '.mjs', '.cjs')) else [base + '.js', base + '/index.js']

_REGEX_AFTER = frozenset(('return', 'typeof', 'case', 'in', 'of', 'delete', 'void', 'throw', 'yield', 'await'))


def _regex_literal(raw, at, previous, last_word):
    """Return the offset after a regular expression when a slash is in a literal context."""
    if raw[at] != '/' or (previous and previous not in '(,=:[!&|?{};+-*%<>~^' and last_word not in _REGEX_AFTER):
        return None
    end, inside = at + 1, False
    while end < len(raw) and (inside or raw[end] != '/'):
        if raw[end] == '\\':
            end += 1
        elif raw[end] == '[':
            inside = True
        elif raw[end] == ']':
            inside = False
        end += 1
    return end + 1 if end < len(raw) else None


_NAME = r'(?P<name>[A-Za-z_$][\w$]*)'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.js', comment='//', block=('/*', '*/'), quotes='\'"', multiline='`',
    literal=_regex_literal, word_suffix=re.compile(r'!(?!=)'),
    starts=(
        (r'(?:export\s+)?(?:default\s+)?(?:async\s+)?function\b\s*\*?\s*' + _NAME, 'function'),
        (r'(?:export\s+)?(?:default\s+)?class\s+' + _NAME, 'class'),
        (r'(?:export\s+)?(?:const|let|var)\s+' + _NAME, 'function'),
    ),
    skip=re.compile(r'(?:import|export)\b|[\'"]use strict[\'"]'),
    public=_exported, links=_links, resolve=_resolve,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True).install(__name__)
