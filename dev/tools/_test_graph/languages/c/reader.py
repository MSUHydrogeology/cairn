# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The C reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.c`` files only when the project's configuration holds the ``c`` plugin; a ``.h`` file has no owner and is
a plain file guarded by its blob id. A definition is a top-level function (a definition or a prototype), ``struct``,
``enum`` or ``union`` with a name, or ``#define``; a guard names a top-level item. Blocks are the braces. Comments
are ``//`` and ``/* */``; strings and character literals are one-line. Preprocessor lines and their backslash
continuations keep their text for include and definition lookup. A file whose strings, comments or brackets do not
balance is refused. The header is the first ``//`` comment block, after any ``#`` line. A ``static`` definition is
private. A definition's ``Promises:`` block is the comment directly above it: ``//`` or ``///`` lines, or one ``/* */``
block with a leading ``*`` removed from its inner lines. Blocks go in the ``.c`` file, since a header is not read.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
- Search the source folder first for quoted includes, then use the default compiler's project include roots.
- Track the chosen header as a whole file and link its known implementation without reaching private names there.
- Report an unsettled macro include while keeping resolved links. A direct source include can reach private names.
"""

import posixpath
import re

from .. import TestFiles, build, launch, scan

ROLE = 'code'
PLUGIN = 'c'
TEST_FILES = TestFiles('.c', begins='test_')

_INCLUDE = re.compile(r'^[^\S\n]*#[^\S\n]*include\b[^\S\n]*(.*)$', re.MULTILINE)
_HEADER_NAME = re.compile(r'(?:/\*.*?\*/\s*)*(?:"([^"\n]+)"|<([^>\n]+)>)')


def definition_is_public(line, name, code):
    """Classify a scanned C or C++ definition using its declaration line.

    Promises:
    - Return false for a definition declared ``static``, which keeps its name private to its source file.
    """
    return not re.search(r'\bstatic\b', line.split('(')[0])


def include_links(code):
    """Read the include directives in stripped C or C++ source text.

    Promises:
    - Yield scanner links with the literal include path and whether it was quoted. Yield an unsettled link when
      finding the path would require running the preprocessor.
    """
    for directive in _INCLUDE.finditer(code.replace('\\\n', '')):
        found = _HEADER_NAME.match(directive[1])
        if found is None:
            yield '', None, None
        else:
            name = found[1] or found[2]
            yield name, (name, found[1] is not None), None


def include_candidates(reference, path, config, plugin, source, headers):
    """Describe the lookup of a literal include from a source path using the configured roots and file suffixes.

    Promises:
    - Return repository candidates in compiler search order with whole-file header and implementation links, and
      indicate which candidates are direct source includes.
    - Treat an unresolved quoted project include as partial. Leave unmatched angle includes and the bundled
      harness header outside that finding.
    - Use only the include spelling and the supplied configuration. Open no files.
    """
    name, quoted = reference
    roots = [posixpath.dirname(path)] if quoted else []
    if 'setup' in config.get('plugins', {}).get(plugin, {}):
        roots.append(launch.folder(config, plugin))
    roots.extend(entry['path'] for entry in config.get('roots', ()))
    if 'toolFolder' in config:
        roots.append(launch.tool_file(config, build.HARNESS))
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
    return include_candidates(reference, path, config, PLUGIN, '.c', ('.h',))

# The harness's skip and case macros (``languages/harness/cairn_test.h``), which C and C++ tests share.
SKIP_FORMS = re.compile(r'\bCAIRN_SKIP\s*\(')
CASE_NAME = scan.case_pattern(r'CAIRN_CASE\s*\(\s*(?P<name>\w+)\s*\)')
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
    skip_forms=SKIP_FORMS, case_name=CASE_NAME,
)

scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=scan.table_parser(TABLE), resolve=TABLE.resolve,
            private_reach=True, language=TABLE).install(__name__)
