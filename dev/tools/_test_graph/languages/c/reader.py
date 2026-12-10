# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.c`` files only when the project's configuration holds the ``c`` plugin; a ``.h`` file has no owner and is
a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype), ``struct``,
``enum`` or ``union`` with a name, or ``#define``; a guard names a top-level item. Blocks are the braces. Comments
are ``//`` and ``/* */``; strings and character literals are one-line. A preprocessor line and its backslash
continuations are code that is not scanned. A file whose strings, comments or brackets do not balance is refused. The
header is the first ``//`` comment block, after any ``#`` line. A ``static`` definition is private; a test's quoted ``#include`` of a header (or of the ``.c``
file) links it to the ``.c`` file of that name.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'c'

_INCLUDE = re.compile(r'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)


def _external(line, name, code):
    """C's rule: a definition is public unless its declaration is ``static`` (visible in its own file only)."""
    return not re.search(r'\bstatic\b', line.split('(')[0])


def _links(code):
    """Read quoted includes, retaining the reference so the report can distinguish a header from a source."""
    return [(found[1], found[1], None) for found in _INCLUDE.finditer(code)]


def _resolve(reference, path):
    """Name the source files a quoted include may mean: the header's ``.c`` file, or the ``.c`` file itself."""
    base = scan.join_relative(reference, path)
    if base is None:
        return []
    return [base[:-2] + '.c'] if base.endswith('.h') else [base] if base.endswith('.c') else []

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.c', comment='//', block=('/*', '*/'), directive='#', directive_continuation='\\',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:struct|enum|union)\s+(?P<name>\w+)\s*(?:\{.*)?$', 'class'),
        (r'(?:(?:static|inline|extern|const|unsigned|signed|struct|enum|volatile)\s+)*(?:\w+[\s*]+)+(?P<name>\w+)\s*\(',
         'function'),
    ),
    skip=re.compile(r'#'),
    public=_external, links=_links, resolve=_resolve,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True).install(__name__)
