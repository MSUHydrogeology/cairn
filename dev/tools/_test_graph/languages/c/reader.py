# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.c`` files only when the project's configuration holds the ``c`` plugin; a ``.h`` file has no owner and is
a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype), ``struct``,
``enum`` or ``union`` with a name, or ``#define``; a guard names a top-level item. Blocks are the braces. Comments
are ``//`` and ``/* */``; strings and character literals are one-line. A preprocessor line and its backslash
continuations are code that is not scanned. A file whose strings, comments or brackets do not balance is refused. The
header is the first ``//`` comment block, after any ``#`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'c'

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.c', comment='//', block=('/*', '*/'), directive='#',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:struct|enum|union)\s+(?P<name>\w+)\s*(?:\{.*)?$', 'class'),
        (r'(?:(?:static|inline|extern|const|unsigned|signed|struct|enum|volatile)\s+)*(?:\w+[\s*]+)+(?P<name>\w+)\s*\(',
         'function'),
    ),
    skip=re.compile(r'#'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
