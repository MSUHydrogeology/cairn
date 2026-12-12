# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C++ reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.cpp`` files only when the project's configuration holds the ``cpp`` plugin; a header has no owner and
is a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype, with
``Class::name`` kept whole), ``class``, ``struct``, ``enum``, ``union`` or ``namespace`` with a name, or ``#define``;
a ``template <...>`` line belongs to the item below it, and a guard names a top-level item. Blocks are the braces.
Comments, strings, directives and the header follow the C reader. A ``static`` definition is private.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
- Follow the C reader's include search and link the chosen project header and its known implementation.
- Report an unsettled macro include while keeping resolved links. An angle include without a project match adds no
  uncertainty.
"""

import re

from .. import scan
from ..c import reader as c_reader

ROLE = 'code'
PLUGIN = 'cpp'

_HEADERS = ('.h', '.hpp', '.hh', '.hxx')


def _resolve(reference, path, config):
    return c_reader.include_candidates(reference, path, config, PLUGIN, '.cpp', _HEADERS)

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
    public=c_reader.definition_is_public, links=c_reader.include_links, resolve=_resolve,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True).install(__name__)
