# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Java reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.java`` files only when the project's configuration holds the ``java`` plugin. A definition is a top-level
``class``, ``interface``, ``enum``, ``record`` or ``@interface`` (with any modifiers). A type is a container, to any
depth: each method, constructor and nested type in its body is a member named ``Type.member``, and a guard on a
member also covers its types' own lines; a guard on a type covers all of it. Annotation lines above a definition
belong to it. Blocks are the braces. Comments are ``//`` and ``/* */``; strings and character literals are one-line.
The header is the first ``//`` comment block, after any ``package`` or ``import`` line. A definition's ``Promises:``
block is the comment directly above it: ``//`` or ``///`` lines, or one ``/* */`` or ``/** */`` block with a leading
``*`` removed from its inner lines. A top-level type is public when its declaration has the ``public`` modifier;
otherwise it is package-private. A member is public when it and every enclosing type are ``public``, or when it
belongs to a public interface.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re

from .. import TestFiles, scan

ROLE = 'code'
PLUGIN = 'java'
TEST_FILES = TestFiles('.java', ends='test')


def _public(line, name, code):
    """A top-level type with the ``public`` modifier is visible outside its package."""
    return bool(re.match(r'(?:(?:public|private|protected|static|final|abstract|sealed|strictfp)\s+)*public\b', line))


def _member_public(line, name, chain, before):
    """Java's rule for a member of a type: public when it and every enclosing type are ``public``, or when it belongs
    to a public interface."""
    if not all(public for _name, _line, public in chain):
        return False
    return _public(line, name, '') or bool(re.search(r'\binterface\s+\w', chain[-1][1]))


_TYPE = (r'(?:(?:public|private|protected|static|final|abstract|sealed|strictfp)\s+)*'
         r'(?:class|interface|enum|record|@interface)\s+(?P<name>\w+)')
_ANNOTATIONS = r'(?:@[\w.]+(?:\([^)]*\))?\s+)*'
_MODIFIERS = (_ANNOTATIONS
              + r'(?:(?:public|protected|private|static|final|abstract|synchronized|native|default|strictfp)\s+)*')
_GENERIC = r'(?:<[^()=]*>\s*)?'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.java', comment='//', block=('/*', '*/'),
    starts=((_TYPE, 'class'),),
    leading=re.compile(r'@\w+(?:\(.*\))?$'),
    skip=re.compile(r'(?:package|import)\b'), public=_public, doc=scan.SLASH_DOC,
    containers=(_TYPE,),
    members=(
        (_TYPE, 'class'),
        (_MODIFIERS + _GENERIC + r'[\w$.]+(?:\s*<[^()=]*>)?(?:\s*\[\s*\])*\s+(?P<name>[\w$]+)\s*\(', 'function'),
        (_ANNOTATIONS + r'(?:public|protected|private)\s+' + _GENERIC + r'(?P<name>[\w$]+)\s*\(', 'function'),
        (r'(?P<name>[A-Z][\w$]*)\s*\([^()]*\)\s*(?:throws\s+[\w$.,\s]+)?\{', 'function'),
    ),
    member_public=_member_public,
    skip_forms=re.compile(r'@(?:Disabled|Enabled)\w*|\b(?:Assumptions\s*\.\s*)?(?:assume(?:True|False|That)|abort)\s*\('),
    case_name=scan.case_pattern(_MODIFIERS + r'void\s+(?P<name>[\w$]+)\s*\('), case_depth=1,  # a method of the class
)

_parse = scan.table_parser(TABLE)
scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse, private_reach=True, language=TABLE).install(__name__)


_IDENTIFIER = r'(?:[^\W\d]|\$)[\w$]*'
_DOTTED_NAME = rf'{_IDENTIFIER}(?:\s*\.\s*{_IDENTIFIER})+'
_TYPE_POSITION = r'\b(?:new|extends|implements|instanceof|throws)\s+'
_PACKAGE = re.compile(rf'\bpackage\s+({_IDENTIFIER}(?:\s*\.\s*{_IDENTIFIER})*)\s*;')
_IMPORT = re.compile(rf'\bimport\s+(static\s+)?({_IDENTIFIER}(?:\s*\.\s*{_IDENTIFIER})*\s*\.\s*(?:{_IDENTIFIER}|\*))\s*;')
_QUALIFIED_TYPE = re.compile(
    rf'{_TYPE_POSITION}({_DOTTED_NAME})|(?<![\w.$])({_DOTTED_NAME})\s+{_IDENTIFIER}\s*(?=[=(;,\[):])')


def _visible_type_owners(types, target_package, name, package, path):
    """Return other files' eligible owners of the named top-level type."""
    return [owner for owner, public in types.get((target_package, name), ())
            if owner != path and (target_package == package or (target_package and public))]


def _qualified_type_links(reference, types, package, path, *, bound=None):
    """Link an exact qualified type, or its known outer type when a nested member remains unsettled."""
    parts = reference.split('.')
    for end in range(len(parts), 0, -1):
        name = parts[end - 1]
        owners = _visible_type_owners(types, '.'.join(parts[:end - 1]), name, package, path)
        if owners:
            return [(bound or name, owner, name) for owner in owners], end < len(parts) or len(owners) > 1
    return [], False


def complete_snapshot(code, modules, inputs, config):
    """Resolve Java type uses from the supplied source snapshot.

    Promises:
    - Link every eligible top-level owner of a source-proven Java reference, respecting import precedence.
    - Keep known links when unresolved references make the answer partial.
    - Mark unreadable tests and required source inputs unavailable. Read only the supplied snapshot.
    """
    summaries = {summary['path']: summary for summary in modules.values()}
    java_paths = {path for path in code if path.endswith('.java')}
    sources, types = {}, {}
    for path in sorted(java_paths):
        summary = summaries.get(path)
        parsed = _parse(code[path]) if summary is not None else None
        if parsed is None:
            continue
        text = '\n'.join(line for line in parsed.code if line)
        text = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', ' ', text)
        declared = _PACKAGE.search(text)
        package = re.sub(r'\s+', '', declared[1]) if declared else ''
        sources[path] = (package, text)
        for name in summary['topDefs']:
            types.setdefault((package, name), []).append((path, name in summary['public']))
    unreadable = java_paths - sources.keys()
    entry = config.get('plugins', {}).get(PLUGIN, {})
    code_roots = tuple(root['path'].rstrip('/') + '/' for root in config['roots'] if root['kind'] == 'code')
    shared_unavailable = 'build' not in entry and any(path.startswith(code_roots) for path in unreadable)
    source_roots = tuple(prefix for prefix, kind in config['kinds'].items() if kind != 'listed')
    root_files = config['rootFiles']
    type_names = {name for _, name in types}
    packages = {package for package, _ in types}
    result = {}
    for path in sorted(java_paths):
        if path in unreadable:
            result[path] = ([], (), True, False)
            continue
        summary = summaries[path]
        if 'fileGuards' not in summary:
            continue
        package, text = sources[path]
        links, partial = [], False
        explicit, on_demand = {}, set()
        for static, reference in _IMPORT.findall(text):
            reference = re.sub(r'\s+', '', reference)
            qualifier, _, name = reference.rpartition('.')
            if static:
                found, _nested = _qualified_type_links(qualifier, types, package, path)
                links.extend(found)
                partial |= bool(found)
            elif name == '*':
                on_demand.add(qualifier)
                if qualifier not in packages:
                    found, _nested = _qualified_type_links(qualifier, types, package, path)
                    links.extend(found)
                    partial |= bool(found)
            else:
                partial |= explicit.setdefault(name, reference) != reference
                found, uncertain = _qualified_type_links(reference, types, package, path, bound=name)
                links.extend(found)
                partial |= uncertain

        def simple_type_links(name):
            """Resolve a simple type name, returning None if it may instead name a package."""
            if name in summary['kinds']:
                return []
            if name in explicit:
                found, _uncertain = _qualified_type_links(explicit[name], types, package, path, bound=name)
                return found
            owners = _visible_type_owners(types, package, name, package, path)
            if not owners:
                owners = [owner for target in on_demand for owner in
                          _visible_type_owners(types, target, name, package, path)]
            return [(name, owner, name) for owner in owners] if owners else None

        body = re.sub(r'\b(?:package|import)\s+[^;]+;', '', text)
        for match in _QUALIFIED_TYPE.finditer(body):
            reference = re.sub(r'\s+', '', match[1] or match[2])
            outer = reference.partition('.')[0]
            found = simple_type_links(outer)
            if found is None:
                found, uncertain = _qualified_type_links(reference, types, package, path)
            else:
                uncertain = bool(found)
            links.extend(found)
            partial |= uncertain
        body = _QUALIFIED_TYPE.sub(' ', body)
        for name in type_names & set(re.findall(r'\w+', body)):
            escaped, bare = re.escape(name), r'(?<![\w.$])' + re.escape(name)
            partial |= bool(re.search(r'\.\s*' + escaped + r'\b', body))
            if name in explicit:
                continue
            found = simple_type_links(name)
            if not found:
                continue
            qualified = re.search(bare + rf'\s*\.\s*{_IDENTIFIER}', body)
            rest = re.sub(bare + r'\s*\.', '', body)
            shadowed = bool(qualified and re.search(r'\b' + escaped + r'\b', rest))
            partial |= shadowed
            type_use = re.search(_TYPE_POSITION + escaped + r'\b|' + bare + rf'\s+{_IDENTIFIER}\b', body)
            if type_use or (qualified and not shadowed):
                links.extend(found)
                partial |= len(found) > 1
            else:
                remaining = re.sub(r'\b(?:boolean|byte|short|int|long|float|double|char)\s+' + escaped + r'\b', '', body)
                partial |= bool(re.search(bare + r'\b', remaining))
        guards = {guard.partition('::')[0] for guard in summary['fileGuards']}
        unavailable = shared_unavailable or any(
            guard in unreadable or (guard in code and guard not in summaries)
            or (guard.endswith('.java') and guard.startswith(source_roots) and guard not in code
                and guard not in root_files)
            for guard in guards)
        result[path] = (sorted(set(links)), (), unavailable, partial)
    return result
