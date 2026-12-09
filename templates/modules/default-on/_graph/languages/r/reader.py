# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The R reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.R`` files only when the project's configuration holds the ``r`` plugin. A definition is a top-level
``name <- function``, ``name = function`` or ``name <- \\(x)`` (a backtick name counts); a guard names a top-level
function, and top-level statements after it belong to it. Blocks are the braces. Comments are ``#``; strings are
``"`` and ``'`` (which may span lines), raw strings ``r"(...)"`` and backtick names. A file whose strings, comments
or brackets do not balance is refused. The header is the first ``#`` comment block, after a shebang.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

from .. import scan

ROLE = 'code'
PLUGIN = 'r'

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.R', comment='#', quotes='', multiline='"\'`', raw='paren',
    starts=(
        (r'(?P<name>[A-Za-z.][\w.]*|`[^`]+`)\s*(?:<-|=)\s*(?:function\b|\\\()', 'function'),
    ),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
