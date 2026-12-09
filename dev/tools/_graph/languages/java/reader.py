# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Java reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.java`` files only when the project's configuration holds the ``java`` plugin. A definition is a top-level
``class``, ``interface``, ``enum``, ``record`` or ``@interface`` (with any modifiers); a method belongs to its class,
so a guard on a class reruns on any edit to its methods. Annotation lines above a class belong to it. Blocks are the
braces. Comments are ``//`` and ``/* */``; strings and character literals are one-line. The header is the first ``//``
comment block, after any ``package`` or ``import`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'java'

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.java', comment='//', block=('/*', '*/'),
    starts=(
        (r'(?:(?:public|private|protected|static|final|abstract|sealed|strictfp)\s+)*(?:class|interface|enum|record|@interface)'
         r'\s+(?P<name>\w+)', 'class'),
    ),
    leading=re.compile(r'@\w+(?:\(.*\))?$'),
    skip=re.compile(r'(?:package|import)\b'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
