# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C source reader: a table row for ``scan.py``.

It reads ``.c`` files only when the project's configuration holds the ``c`` plugin; a ``.h`` file has no owner and is
a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype), ``struct``,
``enum`` or ``union`` with a name, or ``#define``; a guard names a top-level item. Blocks are the braces. Comments
are ``//`` and ``/* */``; strings and character literals are one-line. Preprocessor lines and their backslash
continuations keep their text for include and definition lookup. A file whose strings, comments or brackets do not
balance is refused. The header is the first ``//`` comment block, after any ``#`` line. A ``static`` definition is
private. A definition's ``Promises:`` block is the comment directly above it: ``//`` or ``///`` lines, or one ``/* */``
block with a leading ``*`` removed from its inner lines. Blocks go in the ``.c`` file, since a header is not read.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
- Search the source folder first for quoted includes, then use the default compiler's project include roots.
- Track the chosen header as a whole file and link its known implementation without reaching private names there.
- Report an unsettled macro include while keeping resolved links. A direct source include can reach private names.
"""

import posixpath
import re

from .. import scan

ROLE = 'code'
PLUGIN = 'c'

_DIRECTIVE = re.compile(r'^[^\S\n]*#(?:\\\n|[^\n])*', re.MULTILINE)
_INCLUDE = re.compile(r'^[^\S\n]*#[^\S\n]*include\b[^\S\n]*(.*)$')
# One span can cover adjacent comments. Repeating it retries ways to group them if no header follows.
_HEADER_NAME = re.compile(r'(?:/\*.*?\*/\s*)?(?:"([^"\n]+)"|<([^>\n]+)>)')


def definition_is_public(line, name, code):
    """Classify a scanned C or C++ definition using its declaration line.

    Promises:
    - Return false for a definition declared ``static``, which keeps its name private to its source file.
    """
    return not re.search(r'\bstatic\b', line.split('(')[0])


def include_links(code):
    """Read the include directives in stripped C or C++ source text.

    Promises:
    - Yield scanner links with their source offsets, literal include paths and whether they were quoted.
    - Yield an unsettled link when finding the path would require running the preprocessor.
    """
    for directive in _DIRECTIVE.finditer(code):
        include = _INCLUDE.match(directive[0].replace('\\\n', ''))
        if include is None:
            continue
        found = _HEADER_NAME.match(include[1])
        if found is None:
            yield directive.start(), '', None, None
        else:
            name = found[1] or found[2]
            yield directive.start(), '', (name, found[1] is not None), None


def include_candidates(reference, path, roots, source, headers):
    """Describe the lookup of a literal include from a source path using the configured roots and file suffixes.

    Promises:
    - Return repository candidates in compiler search order with whole-file header and implementation links, and
      indicate which candidates are direct source includes.
    - Treat an unresolved quoted project include as partial. Leave unmatched angle includes and the bundled
      harness header outside that finding.
    - Use only the include spelling and the supplied include roots. Open no files.
    """
    name, quoted = reference
    roots = (posixpath.dirname(path), *roots) if quoted else roots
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
    return include_candidates(reference, path, config.get('includeRoots', ()), '.c', ('.h',))

TABLE = scan.Language(
    plugin=PLUGIN, suffix='.c', comment='//', block=('/*', '*/'), directive='#', directive_continuation='\\',
    starts=(
        (r'#\s*define\s+(?P<name>\w+)', 'function'),
        (r'(?:typedef\s+)?(?:struct|enum|union)\s+(?P<name>\w+)\s*(?:\{.*)?$', 'class'),
        (r'(?:(?:static|inline|extern|const|unsigned|signed|struct|enum|volatile)\s+)*(?:\w+[\s*]+)+(?P<name>\w+)\s*\(',
         'function'),
    ),
    skip=re.compile(r'#'), doc=scan.SLASH_DOC,
    public=definition_is_public, links=include_links, resolve=_resolve,
)

SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name
summarize = SOURCE_READER.summarize
