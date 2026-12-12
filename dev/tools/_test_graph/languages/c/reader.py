# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.c`` files only when the project's configuration holds the ``c`` plugin; a ``.h`` file has no owner and is
a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype), ``struct``,
``enum`` or ``union`` with a name, or ``#define``; a guard names a top-level item. Blocks are the braces. Comments
are ``//`` and ``/* */``; strings and character literals are one-line. Preprocessor lines and their backslash
continuations keep their text for include and definition lookup. A file whose strings, comments or brackets do not
balance is refused. The header is the first ``//`` comment block, after any ``#`` line. A ``static`` definition is
private.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
- Search the source folder first for quoted includes, then use the default compiler's project include roots.
- Track the chosen header as a whole file and link its known implementation without reaching private names there.
- Report an unsettled macro include while keeping resolved links. A direct source include can reach private names.
"""

import posixpath
import re

from .. import build, native, scan

ROLE = 'code'
PLUGIN = 'c'

_INCLUDE = re.compile(r'^[^\S\n]*#[^\S\n]*include\b[^\S\n]*(.*)$', re.MULTILINE)
_HEADER_NAME = re.compile(r'(?:/\*.*?\*/\s*)*(?:"([^"\n]+)"|<([^>\n]+)>)')


def _external(line, name, code):
    """C's rule: a definition is public unless its declaration is ``static`` (visible in its own file only)."""
    return not re.search(r'\bstatic\b', line.split('(')[0])


def _links(code):
    """Read literal include spellings and mark include tokens that rely on the preprocessor."""
    for directive in _INCLUDE.finditer(code.replace('\\\n', '')):
        found = _HEADER_NAME.match(directive[1])
        if found is None:
            yield '', None, None
        else:
            name = found[1] or found[2]
            yield name, (name, found[1] is not None), None


def _include_candidates(reference, path, config, plugin, source, headers):
    """Name the preprocessor's search paths and the corresponding source files the graph can link."""
    name, quoted = reference
    roots = [native.folder(config, plugin), *(entry['path'] for entry in config['roots']),
             native.tool_file(config, build.HARNESS)]
    if quoted:
        roots.insert(0, posixpath.dirname(path))
    paths = dict.fromkeys(posixpath.normpath(posixpath.join(root, name)) for root in roots)
    candidates = []
    for candidate in paths:
        if candidate in ('.', '..') or candidate.startswith(('../', '/')):
            continue
        stem, suffix = posixpath.splitext(candidate)
        if suffix == source:
            candidates.append((candidate, candidate, True))
        elif suffix in headers:
            candidates.append((candidate, stem + source, False))
        else:
            candidates.append((candidate, None, False))
    missing = 'partial' if candidates and quoted and name != 'cairn_test.h' else 'ignore'
    return candidates, True, missing


def _resolve(reference, path, config):
    return _include_candidates(reference, path, config, PLUGIN, '.c', ('.h',))

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.c', comment='//', block=('/*', '*/'), directive='#', directive_continuation='\\',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:struct|enum|union)\s+(?P<name>\w+)\s*(?:\{.*)?$', 'class'),
        (r'(?:(?:static|inline|extern|const|unsigned|signed|struct|enum|volatile)\s+)*(?:\w+[\s*]+)+(?P<name>\w+)\s*\(',
         'function'),
    ),
    skip=re.compile(r'#'),
    public=_external, links=_links, resolve=_resolve,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True).install(__name__)
