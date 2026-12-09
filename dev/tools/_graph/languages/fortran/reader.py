# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Fortran reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.f90`` files only when the project's configuration holds the ``fortran`` plugin; the other Fortran
suffixes are not read. Fortran ignores case, so patterns and names are matched in lower case. A definition is a
top-level ``program``, ``module``, ``submodule``, ``subroutine`` or ``function`` (with any prefix such as ``pure`` or
a type); a procedure inside a module belongs to the module, so a guard on a module reruns on any edit to its
procedures. A unit runs from its opening statement to its ``end`` statement, and units nest (internal procedures,
interface bodies). Comments are ``!``; a line that ends in ``&`` continues. The header is the first ``!`` comment
block, after any ``use``, ``implicit none``, ``program`` or ``module`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'fortran'

_PREFIX = (r'(?:(?:pure|impure|elemental|recursive|non_recursive|module|integer|real|logical|complex|double\s+precision'
           r'|character|type)(?:\s*\([^)]*\))?(?:\s*\*\s*\d+)?\s+)*')
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.f90', comment='!', fold=True,
    starts=(
        (r'program\s+(?P<name>\w+)', 'class'),
        (r'(?:sub)?module\s*(?:\([^)]*\)\s*)?(?!procedure\b|subroutine\b|function\b)(?P<name>\w+)\s*$', 'class'),
        (_PREFIX + r'(?:subroutine|function)\s+(?P<name>\w+)', 'function'),
    ),
    unit_end=re.compile(r'end\s*(?:program|module|submodule|subroutine|function)\b', re.IGNORECASE),
    skip=re.compile(r'(?:use|implicit\s+none|program|module)\b', re.IGNORECASE),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
