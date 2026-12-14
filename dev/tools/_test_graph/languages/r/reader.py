# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The R reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.R`` files only when the project's configuration holds the ``r`` plugin. A definition is a top-level
``name <- function``, ``name = function`` or ``name <- \\(x)`` (a backtick name counts); a guard names a top-level
function, and top-level statements after it belong to it. Blocks are the braces. Comments are ``#``; strings are
``"`` and ``'`` (which may span lines), raw strings ``r"(...)"`` and backtick names. A file whose strings, comments
or brackets do not balance is refused. The header is the first ``#`` comment block, after a shebang. A name that
starts with a dot is private. A test's literal ``source`` paths are its links, and its names include dotted ones. A
function's ``Promises:`` block is the ``#`` or roxygen ``#'`` comment directly above it.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import posixpath
import re

from .. import TestFiles, scan

ROLE = 'code'
PLUGIN = 'r'
TEST_FILES = TestFiles('.R', begins='test-')

_SOURCE = re.compile(
    r"""(?<![\w.:$@])(?:base\s*::\s*)?(?:sys\.)?source\s*\(\s*(?:file\s*=\s*)?"""
    r"""(?:(?P<quote>["'])(?P<path>[^"'\\\r\n]+)(?P=quote)(?=\s*[,)])|(?P<computed>))|"""
    r"""[rR](?P<raw_quote>["'])(?P<dashes>-*)(?:\([\s\S]*?\)|\{[\s\S]*?\}|\[[\s\S]*?\])(?P=dashes)(?P=raw_quote)|"""
    r"""'(?:\\[\s\S]|[^'\\])*'|"(?:\\[\s\S]|[^"\\])*"|`(?:\\[\s\S]|[^`\\])*`""")


def _visible(line, name, code):
    """R's rule: a name that starts with a dot is hidden; every other top-level name is public."""
    return not name.startswith('.')


def _links(code):
    """Read literal and computed paths in positional or named source calls."""
    return [('', match['path'], None) for match in _SOURCE.finditer(code)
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


TABLE = scan.Language(
    plugin=PLUGIN, suffix='.R', comment='#', quotes='', multiline='"\'`', raw_open=_raw_string, word_prefixes='.:@$',
    starts=(
        (r'(?P<name>[A-Za-z.][\w.]*|`[^`]+`)\s*(?:<-|=)\s*(?:function\b|\\\()', 'function'),
    ),
    public=_visible, links=_links, resolve=_resolve, extra_names=_DOTTED_NAME, doc=re.compile(r"#'?"),
    skip_forms=re.compile(r'\bskip(?:_\w+)?\s*\('),
    case_name=scan.case_pattern(r'(?:testthat\s*::\s*)?test_that\s*\(\s*(?P<q>["\'])(?P<name>[^"\'\\]*)(?P=q)'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True, language=TABLE).install(__name__)
