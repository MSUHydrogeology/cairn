# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The R source reader: a table row for ``scan.py``.

It reads ``.R`` files only when the project's configuration holds the ``r`` plugin. A definition is a top-level
``name <- function``, ``name = function`` or ``name <- \\(x)`` (a backtick name counts); a guard names a top-level
function, and top-level statements after it belong to it. Blocks are the braces. Comments are ``#``; strings are
``"`` and ``'`` (which may span lines), raw strings ``r"(...)"`` and backtick names. A file whose strings, comments
or brackets do not balance is refused. The header is the first ``#`` comment block, after a shebang. A name that
starts with a dot is private. Literal ``source`` paths link test and source files, and call names can contain dots. A
function's ``Promises:`` block is the ``#`` or roxygen ``#'`` comment directly above it.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
- Match calls to functions brought into scope by a literal ``source`` path, within the importing function if local.
- Keep a function's body with its declaration when the body starts on a later line, with or without braces.
"""

import posixpath
import re

from .. import scan

ROLE = 'code'
PLUGIN = 'r'

_LITERAL = (
    r"""[rR](?P<raw_quote>["'])(?P<dashes>-*)(?:\([\s\S]*?\)|\{[\s\S]*?\}|\[[\s\S]*?\])(?P=dashes)(?P=raw_quote)|"""
    r"""'(?:\\[\s\S]|[^'\\])*'|"(?:\\[\s\S]|[^"\\])*"|`(?:\\[\s\S]|[^`\\])*`""")
_SOURCE = re.compile(
    r"""(?<![\w.:$@])(?:base\s*::\s*)?(?:sys\.)?source\s*\(\s*(?:file\s*=\s*)?"""
    r"""(?:(?P<quote>["'])(?P<path>[^"'\\\r\n]+)(?P=quote)(?=\s*[,)])|(?P<computed>))|""" + _LITERAL)
_FUNCTION_HEAD = re.compile(r'(?P<name>[A-Za-z.][\w.]*|`[^`]+`)\s*(?:<-|=)\s*(?:function\b|\\\()')
_PAREN_TOKEN = re.compile(_LITERAL + r'|[()]')


def _visible(line, name, code):
    """R's rule: a name that starts with a dot is hidden; every other top-level name is public."""
    return not name.startswith('.')


def _links(code):
    """Read literal and computed paths in positional or named source calls."""
    return [(match.start(), '', match['path'], None) for match in _SOURCE.finditer(code)
            if match['computed'] is not None or (match['path'] is not None and '://' not in match['path'])]


def _resolve(reference, path, config):
    """Keep both test-relative and checkout-relative paths when the working directory is unknown."""
    found = [scan.join_relative(reference, path), posixpath.normpath(reference)]
    candidates = tuple((name, name if name.endswith('.R') else None, name.endswith('.R')) for name in dict.fromkeys(found)
                       if name is not None and not name.startswith(('..', '/')))
    return candidates, False, 'partial'

_RAW_PAREN = re.compile(r'(["\'])(-*)([(\[{])')
_RAW_CLOSE = {'(': ')', '[': ']', '{': '}'}
_DOTTED_NAME = re.compile(r'(?<![\w.])\.[A-Za-z_]\w*')


def _raw_string(raw, at, word):
    """Return the closing delimiter and opening suffix length of an R raw string."""
    if word not in ('r', 'R'):
        return None
    found = _RAW_PAREN.match(raw, at)
    return (_RAW_CLOSE[found[3]] + found[2] + found[1], found.end() - at) if found else None


def _call_continues(lines, _next_line):
    """Say whether the function signature still needs its body."""
    text = '\n'.join(lines)
    head = _FUNCTION_HEAD.match(text)
    params = text[head.end():].lstrip()
    if not head[0].endswith('('):
        if not params:
            return True
        params = params[1:]
    depth = 1
    for token in _PAREN_TOKEN.finditer(params):
        if token[0] == '(':
            depth += 1
        elif token[0] == ')':
            depth -= 1
            if depth == 0:
                return not params[token.end():].strip()
    return False


TABLE = scan.Language(
    plugin=PLUGIN, suffix='.R', comment='#', quotes='', multiline='"\'`', raw_open=_raw_string, word_prefixes='.:@$',
    starts=((_FUNCTION_HEAD.pattern, 'function'),),
    public=_visible, links=_links, resolve=_resolve, call_continues=_call_continues,
    extra_names=_DOTTED_NAME, doc=re.compile(r"#'?"),
)

SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name
summarize = SOURCE_READER.summarize
