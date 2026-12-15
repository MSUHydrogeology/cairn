# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The JavaScript source reader: a table row for ``scan.py``.

It reads ``.js`` files only when the project's configuration holds the ``javascript`` plugin. A definition is a
top-level ``function``, ``class``, ``const``, ``let`` or ``var`` (with or without ``export``). A ``class`` is a
container: each method in its body is a member named ``Class.method``, and a guard on a method also covers its
class's own lines; a guard on a class covers all of it. Blocks are the braces. Comments are ``//`` and ``/* */``;
strings are ``'``, ``"`` and the backtick, and a ``/`` starts a pattern only where a value cannot end. A file whose
strings, comments or brackets do not balance is refused. The header is the first ``//`` comment block, after any
``import`` or ``export`` line that declares nothing. A definition's ``Promises:`` block is the comment directly
above it: ``//`` or ``///`` lines, or one ``/* */`` or ``/** */`` block with a leading ``*`` removed from its inner
lines. A definition is public when it is exported (``export``, an ``export { }`` list, ``export default name`` or
CommonJS ``exports``); a method is public when its class is exported and its name does not start with ``#``. A
relative ``import`` or ``require`` supplies ordered path candidates, with the member when named.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
- Match a call through a named relative import to its exported definition. Keep local require bindings in the
  function that declares them.
- Read calls in an arrow body continued on the next line. An identifier parameter takes precedence over an
  import with the same spelling.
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
_STRING = r"""'(?:\\[\s\S]|[^'\\])*'|"(?:\\[\s\S]|[^"\\])*"|`(?:\\[\s\S]|[^`\\])*`"""
_LINK = re.compile(
    r"""(?<![\w$.])(?:import\b\s*(?:(?P<clause>[^;'"`]*?)\bfrom\s*)?"""
    r"""(?P<import_quote>['"])(?P<import_ref>[^'"\\\r\n]+)(?P=import_quote)|"""
    r"""(?:(?:const|let|var)\s+(?P<lhs>\{[^}]*\}|[A-Za-z_$][\w$]*)\s*=\s*)?"""
    r"""require\s*\(\s*(?:(?P<require_quote>['"])(?P<require_ref>[^'"\\\r\n]+)(?P=require_quote)\s*\)|"""
    r"""(?P<computed>)))|""" + _STRING)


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


def _method_public(line, name, chain, before):
    """JavaScript's rule for a method: public when its class is exported and its name does not start with ``#``."""
    return chain[-1][2] and not name.startswith('#')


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
    """Read relative loader references and recognize computed require targets."""
    found = []
    for match in _LINK.finditer(code):
        if match['computed'] is not None:
            found.append((match.start(), '', None, None))
            continue
        reference = match['import_ref'] or match['require_ref']
        if reference is None or not (reference in ('.', '..') or reference.startswith(('./', '../'))):
            continue
        members = _members(match['clause'] or match['lhs'] or '')
        commonjs = match['require_ref'] is not None
        found.extend((match.start(), bound, (reference, commonjs, bool(bound) or commonjs), member)
                     for bound, member in members or [('', None)])
    return found


def _resolve(reference, path, config):
    """Order relative file candidates according to the loader that supplied the name."""
    name, commonjs, by_names = reference
    base = scan.join_relative(name, path)
    if base is None:
        return (), True, 'partial'
    if not commonjs:
        return ((base, base if base.endswith('.js') else None, by_names),), True, 'unavailable'
    files = tuple(base + suffix for suffix in ('', '.js', '.json', '.node')) if not name.endswith('/') else ()
    # A manifest may redirect the load. Keep its identity and leave the
    # first present directory index eligible while the entry is unsettled.
    manifest = base + '/package.json'
    directories = [manifest, *(base + '/index' + suffix for suffix in ('.js', '.json', '.node'))]
    candidates = tuple((candidate, '' if candidate == manifest else candidate if candidate.endswith('.js') else None,
                        by_names)
                       for candidate in (*files, *directories))
    return candidates, True, 'partial'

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
_FUNCTION_HEAD = re.compile(r'(?:export\s+)?(?:default\s+)?(?:async\s+)?function\b\s*\*?\s*'
                            + _NAME + r'\s*\(')
_METHOD_HEAD = re.compile(r'(?:static\s+)?(?:async\s+)?(?:[gs]et\s+)?\*?\s*#?' + _NAME + r'\s*\(')
_ARROW_HEAD = re.compile(r'(?:export\s+)?(?:const|let|var)\s+' + _NAME
                         + r'\s*=\s*(?:async\s+)?(?:(?P<single>[A-Za-z_$][\w$]*)\s*=>|\()')
_ARGUMENT_TOKEN = re.compile(_STRING + r'|[()[\]{},]|[A-Za-z_$][\w$]*')


def _call_continues(lines, next_line):
    """Keep a same-depth line after an unfinished arrow, assignment or function header."""
    return (lines[-1].endswith(('=>', '=')) or
            (next_line.startswith('{') and lines[-1].endswith(')') and
             bool(_FUNCTION_HEAD.match(lines[0]) or _METHOD_HEAD.match(lines[0]))))


def _call_shadows(text):
    """Collect identifier parameters from a function, method or arrow header."""
    arrow = _ARROW_HEAD.match(text)
    head = arrow or _FUNCTION_HEAD.match(text) or _METHOD_HEAD.match(text)
    if head is None:
        return set()
    if arrow and arrow['single']:
        return {arrow['single']}
    names, depth, at_start = set(), 1, True
    for token in _ARGUMENT_TOKEN.finditer(text, head.end()):
        word = token[0]
        if word in ('(', '[', '{'):
            if depth == 1:
                at_start = False
            depth += 1
        elif word in (')', ']', '}'):
            depth -= 1
            if depth == 0:
                return names if not arrow or text[token.end():].lstrip().startswith('=>') else set()
        elif depth == 1 and word == ',':
            at_start = True
        elif depth == 1 and at_start and _IDENTIFIER.fullmatch(word):
            names.add(word)
            at_start = False
    return set()


TABLE = scan.Language(
    plugin=PLUGIN, suffix='.js', comment='//', block=('/*', '*/'), quotes='\'"', multiline='`',
    literal=_regex_literal, word_suffix=re.compile(r'!(?!=)'),
    starts=(
        (r'(?:export\s+)?(?:default\s+)?(?:async\s+)?function\b\s*\*?\s*' + _NAME, 'function'),
        (r'(?:export\s+)?(?:default\s+)?class\s+' + _NAME, 'class'),
        (r'(?:export\s+)?(?:const|let|var)\s+' + _NAME, 'function'),
    ),
    skip=re.compile(r'(?:import|export)\b(?!\s+(?:default\s+)?(?:async\s+)?(?:function|class|const|let|var)\b)'
                    r'|[\'"]use strict[\'"]'), doc=scan.SLASH_DOC,
    containers=(r'(?:export\s+)?(?:default\s+)?class\s+[A-Za-z_$]',),
    members=((r'(?:static\s+)?(?:async\s+)?(?:[gs]et\s+)?\*?\s*(?P<name>#?[A-Za-z_$][\w$]*)\s*\(', 'function'),),
    member_public=_method_public,
    public=_exported, links=_links, resolve=_resolve, call_continues=_call_continues, call_shadows=_call_shadows,
)

SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name
summarize = SOURCE_READER.summarize
