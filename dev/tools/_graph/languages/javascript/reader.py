# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The JavaScript reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.js`` files only when the project's configuration holds the ``javascript`` plugin. A definition is a
top-level ``function``, ``class``, ``const``, ``let`` or ``var`` (with or without ``export``); a method belongs to its
class. Blocks are the braces. Comments are ``//`` and ``/* */``; strings are ``'``, ``"`` and the backtick, and a
``/`` starts a pattern only where a value cannot end. A file whose strings, comments or brackets do not balance is
refused. The header is the first ``//`` comment block, after any ``import`` or ``export`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'javascript'

_NAME = r'(?P<name>[A-Za-z_$][\w$]*)'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.js', comment='//', block=('/*', '*/'), quotes='\'"', multiline='`', regex=True,
    starts=(
        (r'(?:export\s+)?(?:default\s+)?(?:async\s+)?function\b\s*\*?\s*' + _NAME, 'function'),
        (r'(?:export\s+)?(?:default\s+)?class\s+' + _NAME, 'class'),
        (r'(?:export\s+)?(?:const|let|var)\s+' + _NAME, 'function'),
    ),
    skip=re.compile(r'(?:import|export)\b|[\'"]use strict[\'"]'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
