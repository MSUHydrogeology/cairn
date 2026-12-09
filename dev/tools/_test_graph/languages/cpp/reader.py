# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C++ reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.cpp`` files only when the project's configuration holds the ``cpp`` plugin; a ``.h`` file has no owner and
is a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype, with
``Class::name`` kept whole), ``class``, ``struct``, ``enum``, ``union`` or ``namespace`` with a name, or ``#define``;
a ``template <...>`` line belongs to the item below it, and a guard names a top-level item. Blocks are the braces.
Comments, strings, directives and the header follow the C reader.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'cpp'

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.cpp', comment='//', block=('/*', '*/'), directive='#',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:class|struct|enum(?:\s+class)?|union|namespace)\s+(?P<name>\w+)\s*(?:[:{].*)?$', 'class'),
        (r'(?:(?:static|inline|extern|constexpr|const|unsigned|signed|struct|enum|volatile)\s+)*(?:[\w:<>,]+[\s*&]+)+'
         r'(?P<name>[\w:~]+)\s*\(', 'function'),
    ),
    leading=re.compile(r'template\s*<'),
    skip=re.compile(r'#'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
