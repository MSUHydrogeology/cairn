# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Rust reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.rs`` files only when the project's configuration holds the ``rust`` plugin. A definition is a top-level
``fn``, ``struct``, ``enum``, ``union``, ``trait``, ``mod``, ``const``, ``static``, ``type``, ``macro_rules!`` or
``impl`` (with or without ``pub``); a guard names a top-level item, never a method. An ``impl`` block belongs to the
type after ``for``, else the type after ``impl``, generics stripped (``impl<T> Trait for Vec<T>`` belongs to
``Vec``), so a guard on a type reruns on any edit to its ``impl`` blocks; an ``impl`` whose type cannot be read
refuses the file. The attribute lines above an item belong to it. Blocks are the braces. Comments are ``//`` and
``/* */`` (which nest); strings are ``"`` (which may span lines) and the raw forms ``r"..."`` and ``r#"..."#``; a
tick is a character literal when one character or one escape sits between ticks and a lifetime mark otherwise. A
file whose strings, comments or brackets do not balance is refused. The header is the first ``//`` comment block,
after any ``#!`` or ``#![...]`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'rust'

_PUBLIC = r'(?:pub(?:\s*\([^)]*\))?\s+)?'
_NAME = r'(?P<name>\w+)'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.rs', comment='//', block=('/*', '*/'), nested=True, quotes='', multiline='"',
    tick="'", lifetime=True, raw='hash',
    starts=(
        (_PUBLIC + r'(?:(?:default|const|async|unsafe|safe)\s+)*(?:extern\s+(?:"[^"]*"\s+)?)?fn\s+' + _NAME,
         'function'),
        (_PUBLIC + r'(?:unsafe\s+)?(?:auto\s+)?(?:struct|enum|union|trait|mod|type)\s+' + _NAME, 'class'),
        (_PUBLIC + r'(?:const|static)\s+(?:mut\s+)?' + _NAME, 'function'),
        (r'macro_rules!\s*' + _NAME, 'function'),
        (r'(?:unsafe\s+)?impl\b', 'impl'),
    ),
    leading=re.compile(r'#\['),
    skip=re.compile(r'#!\['),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
