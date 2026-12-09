# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Julia reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.jl`` files only when the project's configuration holds the ``julia`` plugin. A definition is a top-level
``function``, ``macro``, ``struct``, ``abstract type``, ``module``, ``const`` or short-form ``f(x) = ...``; a
``module`` is one definition, so a guard on one of its functions is a guard on the module. A block opens with
``function``, ``if``, ``for``, ``begin`` and the like and closes with ``end``; an ``end`` inside brackets is an index.
Comments are ``#`` and ``#= =#`` (which nest); strings are ``"``, ``\"\"\"`` and the character literal ``'``, which is
an adjoint after a value. A file whose strings, comments or blocks do not balance is refused. The header is the first
``#`` comment block, after any ``module``, ``using`` or ``import`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'julia'

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.jl', comment='#', block=('#=', '=#'), nested=True, quotes='', multiline='"',
    triple='"', tick="'",
    openers=frozenset(('function', 'macro', 'module', 'baremodule', 'struct', 'if', 'for', 'while', 'let', 'begin',
                       'try', 'quote', 'do', 'abstract', 'primitive')),
    starts=(
        (r'(?:function|macro)\s+(?P<name>[^\s(]+)', 'function'),
        (r'(?:mutable\s+)?struct\s+(?P<name>\w+)', 'class'),
        (r'(?:abstract|primitive)\s+type\s+(?P<name>\w+)', 'class'),
        (r'(?:base)?module\s+(?P<name>\w+)', 'class'),
        (r'const\s+(?P<name>\w+)', 'function'),
        (r'(?P<name>[A-Za-z_]\w*!?)(?:\{[^}]*\})?\(.*\)\s*(?:where\s+.*)?=(?!=)', 'function'),
    ),
    skip=re.compile(r'(?:module|baremodule|using|import)\b'),
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE)).install(__name__)
