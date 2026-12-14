# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C++ reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.cpp`` files only when the project's configuration holds the ``cpp`` plugin; a header has no owner and
is a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype),
``class``, ``struct``, ``enum``, ``union`` or ``namespace``, or ``#define``; a ``template <...>`` line belongs to the
item below it. A ``namespace`` (named, anonymous or ``a::b``), ``class`` or ``struct`` is a container: each function
or type declared in its body is a member named ``Container.member``, and ``::`` becomes ``.``, so an out-of-class
``Class::name`` definition is ``Class.name``. An anonymous namespace adds no part to its members' names. A guard on a
member also covers its containers' own lines; a guard on a container covers all of it. Blocks are the braces.
Comments, strings, directives, the header and a definition's ``Promises:`` block follow the C reader. A member is
private inside an anonymous namespace, when ``static`` at namespace level, or under ``private:`` or ``protected:``
(the default in a ``class``); a top-level ``static`` definition is private.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
- Follow the C reader's include search and link the chosen project header and its known implementation.
- Report an unsettled macro include while keeping resolved links. An angle include without a project match adds no
  uncertainty.
"""

import re

from .. import TestFiles, scan
from ..c import reader as c_reader

ROLE = 'code'
PLUGIN = 'cpp'
TEST_FILES = TestFiles('.cpp', begins='test_')

_HEADERS = ('.h', '.hpp', '.hh', '.hxx')


def _resolve(reference, path, config):
    return c_reader.include_candidates(reference, path, config, PLUGIN, '.cpp', _HEADERS)


def _member_public(line, name, chain, before):
    """C++'s rule for a container member: private inside an anonymous namespace, when ``static`` at namespace level,
    and under ``private:`` or ``protected:``, which a ``class`` body starts with; public otherwise."""
    if any(not part for part, _line, _public in chain):
        return False
    kind = re.match(r'(?:typedef\s+)?(class|struct)\b', chain[-1][1])
    if kind is None:
        return c_reader.definition_is_public(line, name, '')
    access = 'private' if kind[1] == 'class' else 'public'
    for statement in before:
        found = re.match(r'(public|protected|private)\s*:(?!:)', statement)
        if found:
            access = found[1]
    return access == 'public'


_STARTS = (
    (r'#\s*define\s+(?P<name>\w+)', 'function'),
    (r'(?:inline\s+)?namespace\s+(?P<name>\w+(?:::\w+)*)\s*(?:\{.*)?$', 'class'),
    (r'(?:inline\s+)?namespace\s*(?P<name>)(?:\{.*)?$', 'class'),
    (r'(?:typedef\s+)?(?:class|struct|enum(?:\s+class)?|union)\s+(?P<name>\w+)\s*(?:[:{].*)?$', 'class'),
    (r'(?:(?:static|inline|extern|constexpr|const|unsigned|signed|struct|enum|volatile)\s+)*(?:[\w:<>,]+[\s*&]+)+'
     r'(?P<name>[\w:~]+)\s*\(', 'function'),
)
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.cpp', comment='//', block=('/*', '*/'), directive='#', directive_continuation='\\',
    starts=_STARTS,
    leading=re.compile(r'template\s*<'),
    skip=re.compile(r'#'), doc=scan.SLASH_DOC,
    containers=(r'(?:inline\s+)?namespace\b', r'(?:typedef\s+)?(?:class|struct)\s+\w+\s*(?:[:{].*)?$'),
    members=(*_STARTS, (r'(?:(?:explicit|virtual|inline|constexpr)\s+)*(?P<name>~?\w+)\s*\(', 'function')),
    member_public=_member_public,
    public=c_reader.definition_is_public, links=c_reader.include_links, resolve=_resolve,
    skip_forms=c_reader.SKIP_FORMS, case_name=c_reader.CASE_NAME,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True, language=TABLE).install(__name__)
