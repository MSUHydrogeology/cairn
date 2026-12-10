# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C++ reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.cpp`` files only when the project's configuration holds the ``cpp`` plugin; a ``.h`` file has no owner and
is a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype, with
``Class::name`` kept whole), ``class``, ``struct``, ``enum``, ``union`` or ``namespace`` with a name, or ``#define``;
a ``template <...>`` line belongs to the item below it, and a guard names a top-level item. Blocks are the braces.
Comments, strings, directives and the header follow the C reader.
A ``static`` definition is private; a test's quoted ``#include`` of a header (or of the ``.cpp`` file) links it to the
``.cpp`` file of that name.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'cpp'

_INCLUDE = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)
_HEADERS = ('.h', '.hpp', '.hh', '.hxx')


def _external(line, name, code):
    """C++'s rule: a definition is public unless its declaration is ``static`` (visible in its own file only)."""
    return not re.search(r'\bstatic\b', line.split('(')[0])


def _links(code):
    """Read quoted includes, retaining the reference so the report can distinguish a header from a source."""
    return [(found[1], found[1], None) for found in _INCLUDE.finditer(code)]


def _resolve(reference, path):
    """Name the source files a quoted include may mean: the header's ``.cpp`` file, or the ``.cpp`` file itself."""
    base = scan.join_relative(reference, path)
    if base is None:
        return []
    stem, suffix = base.rsplit('.', 1) if '.' in base else (base, '')
    return [stem + '.cpp'] if '.' + suffix in _HEADERS else [base] if base.endswith('.cpp') else []

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.cpp', comment='//', block=('/*', '*/'), directive='#', directive_continuation='\\',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:class|struct|enum(?:\s+class)?|union|namespace)\s+(?P<name>\w+)\s*(?:[:{].*)?$', 'class'),
        (r'(?:(?:static|inline|extern|constexpr|const|unsigned|signed|struct|enum|volatile)\s+)*(?:[\w:<>,]+[\s*&]+)+'
         r'(?P<name>[\w:~]+)\s*\(', 'function'),
    ),
    leading=re.compile(r'template\s*<'),
    skip=re.compile(r'#'),
    public=_external, links=_links, resolve=_resolve,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True).install(__name__)
