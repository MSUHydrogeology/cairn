# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Java reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.java`` files only when the project's configuration holds the ``java`` plugin. A definition is a top-level
``class``, ``interface``, ``enum``, ``record`` or ``@interface`` (with any modifiers); a method belongs to its class,
so a guard on a class reruns on any edit to its methods. Annotation lines above a class belong to it. Blocks are the
braces. Comments are ``//`` and ``/* */``; strings and character literals are one-line. The header is the first ``//``
comment block, after any ``package`` or ``import`` line. A top-level type is public when its declaration has the
``public`` modifier; otherwise it is package-private.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import scan

ROLE = 'code'
PLUGIN = 'java'


def _public(line, name, code):
    """A top-level type with the ``public`` modifier is visible outside its package."""
    return bool(re.match(r'(?:(?:public|private|protected|static|final|abstract|sealed|strictfp)\s+)*public\b', line))


TABLE = scan.Language(
    plugin=PLUGIN, suffix='.java', comment='//', block=('/*', '*/'),
    starts=(
        (r'(?:(?:public|private|protected|static|final|abstract|sealed|strictfp)\s+)*(?:class|interface|enum|record|@interface)'
         r'\s+(?P<name>\w+)', 'class'),
    ),
    leading=re.compile(r'@\w+(?:\(.*\))?$'),
    skip=re.compile(r'(?:package|import)\b'), public=_public,
)

_parse = scan.table_parser(TABLE)
scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse, private_reach=True).install(__name__)


def complete_snapshot(code, modules, inputs, config):
    """Resolve Java type uses from the supplied source snapshot.

    Promises:
    - Return exact member links for supported unambiguous explicit imports and same-package type uses.
    - Mark ambiguous or unsupported uses as unavailable; do not open files or execute project code.
    - Return False for the partial flag.
    """
    sources = {}
    for path, raw in code.items():
        if not path.endswith('.java'):
            continue
        parsed = _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None
        if parsed is None:
            continue
        text = '\n'.join(line for line in parsed.code if line)
        text = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '', text)
        package = re.search(r'\bpackage\s+([\w.]+)\s*;', text)
        sources[path] = (package.group(1) if package else '', text)
    unreadable = any(path.endswith('.java') and path not in sources for path in code)
    types, visibility = {}, {}
    for summary in modules.values():
        path = summary['path']
        if path in sources:
            visibility[path] = summary['public']
            for name in summary['kinds']:
                types.setdefault((sources[path][0], name), []).append(path)
    test_paths = {summary['path'] for summary in modules.values() if 'fileGuards' in summary}
    all_type_names = {name for _, name in types}
    word_type_names = {name for name in all_type_names if re.fullmatch(r'\w+', name)}
    other_type_names = all_type_names - word_type_names
    all_packages = {pkg for pkg, _ in types}
    static_prefixes = {(pkg + '.' if pkg else '') + name + '.' for pkg, name in types}
    result = {}
    for path, (package, text) in sources.items():
        if path not in test_paths:
            continue
        imports = {name.rsplit('.', 1)[-1]: name.rsplit('.', 1)[0] for name in
                   re.findall(r'\bimport\s+(?!static\b)([\w.]+)\s*;', text) if '.' in name}
        body = re.sub(r'\b(?:package|import)\s+[^;]+;', '', text)
        links, unavailable = [], unreadable
        for static, reference in re.findall(r'\bimport\s+(static\s+)?([\w.]+(?:\*)?)\s*;', text):
            if static:
                if not unavailable:
                    pos = 0
                    while (dot := reference.find('.', pos)) != -1:
                        if reference[:dot + 1] in static_prefixes:
                            unavailable = True
                            break
                        pos = dot + 1
            elif reference.endswith('.*'):
                unavailable |= reference[:-2] in all_packages
        for name, target_package in imports.items():
            owners = types.get((target_package, name), [])
            if len(owners) > 1:
                unavailable = True
            elif owners and owners[0] != path and (target_package == package or name in visibility[owners[0]]):
                links.append((name, owners[0], name))
        body_words = set(re.findall(r'\w+', body))
        for name in (word_type_names & body_words) | other_type_names:
            escaped = re.escape(name)
            target_package = imports.get(name, package)
            owners = types.get((target_package, name), [])
            if re.search(r'\b[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*\.' + escaped + r'\b', body):
                unavailable = True
            if not owners or owners == [path]:
                continue
            qualified = re.search(r'(?<![\w.$])' + escaped + r'\s*\.\s*[A-Za-z_$][\w$]*', body)
            rest = re.sub(r'(?<![\w.$])' + escaped + r'\s*\.', '', body)
            shadowed = bool(qualified and re.search(r'\b' + escaped + r'\b', rest))
            if qualified and shadowed:
                unavailable = True
            if not re.search(r'\b(?:new|extends|implements|instanceof|throws)\s+' + escaped + r'\b|(?<![\w.$])' + escaped + r'\s+[A-Za-z_$]\w*\b', body) and not (qualified and not shadowed):
                remaining = re.sub(r'\b(?:boolean|byte|short|int|long|float|double|char)\s+' + escaped + r'\b', '', body)
                if re.search(r'(?<![\w.$])' + escaped + r'\b', remaining):
                    unavailable = True
                continue
            if len(owners) > 1:
                unavailable = True
            elif owners and owners[0] != path and (target_package == package or name in visibility[owners[0]]):
                links.append((name, owners[0], name))
        result[path] = (sorted(set(links)), (), unavailable, False)
    return result
