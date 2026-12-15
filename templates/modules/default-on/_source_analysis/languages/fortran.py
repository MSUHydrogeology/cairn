# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Fortran source reader: a table row for ``scan.py``.

It reads ``.f90`` files only when the project's configuration holds the ``fortran`` plugin; the other Fortran
suffixes are not read. Fortran ignores case, so patterns and names are matched in lower case. A definition is a
top-level ``program``, ``module``, ``submodule``, ``subroutine`` or ``function`` (with any prefix such as ``pure`` or
a type). A ``module`` is a container: each procedure in its body, after ``contains`` or in an interface block, is a
member with its own lines, under its bare name, because ``use`` binds it bare. A guard on a procedure also covers
its module's own lines; a guard on a module covers all of it. A procedure's visibility is its module's accessibility
for it. A ``submodule`` and a program's internal procedures stay one definition each. A unit runs from its opening
statement to its ``end`` statement, and units nest (internal procedures, interface bodies). Comments are ``!``; a
line that ends in ``&`` continues. Strings are ``'`` and ``"``; a doubled quote stays inside one and a backslash is an
ordinary character. The header is the first ``!`` comment block, after any ``use``, ``implicit
none``, ``program`` or ``module`` line. A definition's ``Promises:`` block is the ``!``, ``!>`` or ``!!`` comment
directly above it.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
- Module visibility and source-proven use and ancestry links support private reach. Unsettled links are partial.
"""

import re
from dataclasses import replace
from functools import cache

from .. import scan

ROLE = 'code'
PLUGIN = 'fortran'

PROCEDURE_PREFIX = (r'(?:(?:pure|impure|elemental|recursive|non_recursive|module|integer|real|logical|complex|double\s+precision'
           r'|character|type)(?:\s*\([^)]*\))?(?:\s*\*\s*\d+)?\s+)*')
_DATA_TYPE = r'(?:integer\b|real\b|logical\b|complex\b|character\b|double\s+precision|type\s*\([^)]*\)|class\s*\([^)]*\))'
_DECLARATION = re.compile(_DATA_TYPE + r'(.*?)::(.*)')
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.f90', comment='!', escape='', fold=True,
    starts=(
        (r'program\s+(?P<name>\w+)', 'class'),
        (r'(?:sub)?module\s*(?:\([^)]*\)\s*)?(?!procedure\b|subroutine\b|function\b)(?P<name>\w+)\s*$', 'class'),
        (PROCEDURE_PREFIX + r'(?:subroutine|function)\s+(?P<name>\w+)', 'function'),
    ),
    unit_continuation='&',
    unit_end=re.compile(r'end\s*(?:program|module|submodule|subroutine|function)\b', re.IGNORECASE),
    skip=re.compile(r'(?:use|implicit\s+none|program|module)\b', re.IGNORECASE), doc=re.compile(r'![>!]?'),
    containers=(r'module\s+(?!procedure\b|subroutine\b|function\b)\w+\s*$',),
    members=((PROCEDURE_PREFIX + r'(?:subroutine|function)\s+(?P<name>\w+)', 'function'),),
)

# Snapshot links use the module's source identity, not a guessed filename.
_base_parse = scan.table_parser(TABLE)


def _statements(parsed):
    """Join free-form continuation lines without reading any additional source."""
    pending = ''
    for number, line in enumerate(parsed.code, 1):
        if not line:
            continue
        line = line.lower().strip()
        if pending:
            line = line.lstrip('&').lstrip()
        continued = line.endswith('&')
        pending += (' ' if pending else '') + (line[:-1] if continued else line)
        if not continued:
            yield number, pending
            pending = ''
    if pending:
        yield number, pending + ' &'


def _entities(text):
    """Split declaration entities at commas outside parentheses and brackets."""
    depth = 0
    start = 0
    for index, char in enumerate(text):
        depth += char in '(['
        depth -= char in ')]'
        if depth < 0:
            yield ''
            return
        if char == ',' and depth == 0:
            yield text[start:index]
            start = index + 1
    if depth:
        yield ''
    else:
        yield text[start:]


def _module_facts(parsed):
    """Find directly declared module procedures and their accessibility."""
    modules = {}
    current = None
    depth = 0
    default = True
    explicit = {}
    members = {}
    derived = False
    uncertain = uses = False
    imports = []
    for _, line in _statements(parsed):
        start = re.match(r'module\s+(?!procedure\b|subroutine\b|function\b)(\w+)\s*$', line)
        if start and current is None:
            current, depth, default, explicit, members, derived, uncertain, uses = start[1], 0, True, {}, {}, False, False, False
            imports = []
            continue
        if current is None:
            continue
        if derived:
            if re.match(r'end\s*type\b', line):
                derived = False
            continue
        if depth == 0 and re.match(r'end\s*module\b', line):
            visible = {name: explicit.get(name, value if value is not None else default)
                       for name, (value, _) in members.items()}
            unresolved_exports = {name for name, value in explicit.items() if value and name not in members}
            modules[current] = (visible, uncertain or (uses and default), unresolved_exports, imports)
            current = None
            continue
        if depth == 0:
            if ';' in line or line.startswith('#') or line.endswith('&'):
                uncertain = True
            if re.match(r'use\b', line) and not re.match(r'use\s*,\s*intrinsic\b', line):
                uses = True
                imports.append(line)
            if re.match(r'(?:abstract\s+)?interface\s+\w+', line) or re.search(r'\b(?:operator|assignment)\s*\(', line):
                uncertain = True
            if (re.match(r'(?:integer|real|logical|complex|character|double\s+precision)\b', line)
                    and '::' not in line and not re.match(PROCEDURE_PREFIX + r'(?:subroutine|function)\s+\w+', line)):
                uncertain = True
            typ = re.match(r'type\s*(?:,\s*(public|private))?\s*::\s*(\w+)\s*$', line)
            if typ:
                members[typ[2]] = (None, None)
                if typ[1]:
                    explicit[typ[2]] = typ[1] == 'public'
                derived = True
                continue
            access = re.match(r'(public|private)\s*(?:::\s*(.*))?$', line)
            if access:
                visible = access[1] == 'public'
                if access[2] is None:
                    default = visible
                else:
                    for name in access[2].split(','):
                        if re.fullmatch(r'\s*\w+\s*', name):
                            explicit[name.strip()] = visible
                        else:
                            uncertain = True
                continue
            declaration = _DECLARATION.match(line)
            if declaration:
                uncertain |= any(char in declaration[2] for char in ('"', "'"))
                attributes = declaration[1]
                visibility = re.search(r'\b(public|private)\b', attributes)
                for entity in _entities(declaration[2]):
                    found = re.match(r'\s*([a-z_]\w*)', entity)
                    if found:
                        members[found[1]] = (None, None)
                        if visibility:
                            explicit[found[1]] = visibility[1] == 'public'
                    else:
                        uncertain = True
                continue
            procedure = re.match(PROCEDURE_PREFIX + r'(?:subroutine|function)\s+(\w+)', line)
            if procedure:
                members[procedure[1]] = (None, None)
                depth = 1
        elif re.match(r'end\s*(?:subroutine|function)\b', line):
            depth -= 1
        elif re.match(PROCEDURE_PREFIX + r'(?:subroutine|function)\s+\w+', line):
            depth += 1
    return modules


def _parse(raw):
    """Give each module procedure its bare name and its module's accessibility."""
    parsed = _base_parse(raw)
    if parsed is None:
        return None
    modules = _module_facts(parsed)
    definitions = []
    for item in parsed.definitions:
        module, dot, name = item.name.partition('.')
        if dot:
            item = replace(item, name=name, public=modules.get(module, ({},))[0].get(name, False))
        definitions.append(item)
    return replace(parsed, definitions=definitions)


SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=_parse, resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name
summarize = SOURCE_READER.summarize


def snapshot_sources(code, snapshot, config):
    """Request the configured tracked setup source for module identity.

    Promises:
    - Return the configured setup path only when it is a configured root file present in the snapshot; open no files.
    """
    setup = config['plugins'][PLUGIN]['setup']
    return {setup} if setup in config['rootFiles'] and setup in snapshot else set()


_USE = re.compile(r'use\b\s*(?:,\s*(intrinsic|non_intrinsic)\s*)?(?:::)?\s*(\w+)\s*(?:,\s*(.*))?$')
_RENAME = re.compile(r'\s*(\w+)\s*(?:=>\s*(\w+)\s*)?')
_PROCEDURE = re.compile(PROCEDURE_PREFIX + r'(?P<kind>subroutine|function)\s+(?P<name>\w+)\s*(?:\((?P<args>[^()]*)\))?'
                        r'(?:\s*result\s*\(\s*(?P<result>\w+)\s*\))?')
_SCOPE_END = re.compile(r'end\s*(procedure|subroutine|function|block)\b')
_UNCERTAIN_BINDING = re.compile(
    _DATA_TYPE + r'|(?:external|intrinsic|procedure|dimension|parameter|common|equivalence|namelist|'
    r'save|allocatable|pointer|target|optional|intent|value|associate|select\s+type)\b')
_ASSIGNMENT = re.compile(r'(?:do\s+)?(\w+)\s*(?:\([^=]*\))?\s*=(?!=|>)')


def _use_entries(line):
    """Read one USE statement and keep its supported entries even if some are unsettled."""
    found = _USE.fullmatch(line)
    if found is None:
        return None
    nature, module, tail = found.groups()
    only = re.fullmatch(r'only\s*:\s*(.*)', tail or '')
    items = only[1] if only else tail
    aliases, partial = {}, False
    for entry in _entities(items) if items else ():
        rename = _RENAME.fullmatch(entry)
        if rename is None or (only is None and rename[2] is None):
            partial = True
            continue
        bound, member = rename[1], rename[2] or rename[1]
        names = aliases.setdefault(bound, set())
        names.add(member)
        partial |= len(names) > 1
    return nature, module, only is not None, aliases, partial


def _public_names(members, aliases):
    """Find public names that a USE without ONLY imports without a rename."""
    renamed = {member for members in aliases.values() for member in members}
    return {name for name, public in members.items() if public and name not in renamed}


def _ancestor_names(lines, matches):
    """Find ancestor uses outside proven local bindings, and names with a possible shadow."""
    scopes = [(None, set(), set(), set())]
    stack, uncertain = [(None, 0)], set()
    for line in lines:
        end = _SCOPE_END.match(line)
        if end and end[1] == stack[-1][0]:
            stack.pop()
            continue
        signature = _PROCEDURE.match(line)
        module_procedure = re.fullmatch(r'module\s+procedure\s+\w+', line)
        if signature or module_procedure or re.fullmatch(r'(?:\w+\s*:\s*)?block', line):
            parent = stack[-1][1]
            kind = 'procedure' if module_procedure else 'block'
            locals_here = set()
            if signature:
                kind = signature['kind']
                if not re.search(r'\bmodule\b', line[:signature.start('kind')]):
                    scopes[parent][1].add(signature['name'])
                locals_here.update(re.findall(r'\b\w+\b', signature['args'] or ''))
                if signature['result']:
                    locals_here.add(signature['result'])
            stack.append((kind, len(scopes)))
            scopes.append((parent, locals_here, set(), set()))
        _parent, bindings, imported, used = scopes[stack[-1][1]]
        if use := _use_entries(line):
            nature, module, only, aliases, _ = use
            bindings.update(aliases)
            if not only and nature != 'intrinsic' and module != 'cairn_test':
                candidates = matches(module)
                if len(candidates) == 1:
                    imported.update(_public_names(candidates[0][1], aliases))
            continue
        used.update(re.findall(r'\b\w+\b', line))
        declaration = _DECLARATION.match(line)
        if declaration:
            for entity in _entities(declaration[2]):
                if name := re.match(r'\s*([a-z_]\w*)', entity):
                    bindings.add(name[1])
        elif _UNCERTAIN_BINDING.match(line):
            uncertain.update(re.findall(r'\b\w+\b', line.split('::', 1)[-1]))
        if assignment := _ASSIGNMENT.match(line):
            uncertain.add(assignment[1])
    visible, scoped = set(), []
    for parent, bindings, imported, used in scopes:
        in_scope = bindings | imported
        if parent is not None:
            in_scope.update(scoped[parent])
        scoped.append(in_scope)
        visible.update(used - in_scope)
        uncertain.update(bindings)
    return visible, uncertain


def _complete_owner(owner, owners, eligible):
    """Keep the source-proven links for one hop through a public re-export."""
    path, members, partial, exports, imports = owner
    redirects = {}
    if not exports:
        return path, members, partial, redirects
    possible = {name: set() for name in exports}
    for line in imports:
        use = _use_entries(line)
        if use is None:
            partial = True
            continue
        nature, imported, only, aliases, uncertain = use
        if nature == 'intrinsic' or imported == 'cairn_test':
            continue
        candidates = [item for item in owners.get(imported, ()) if eligible(item[0])]
        partial |= uncertain or len(candidates) != 1
        for source, source_members, unsettled, upstream_exports, _ in candidates:
            partial |= unsettled or bool(upstream_exports)
            implicit = _public_names(source_members, aliases) if not only else set()
            for name in exports:
                names = aliases.get(name, (name,) if name in implicit else ())
                possible[name].update((source, member) for member in names if source_members.get(member))
    members = dict(members)
    for name, choices in possible.items():
        partial |= len(choices) != 1
        if choices:
            members[name] = True
            redirects[name] = choices
    return path, members, partial, redirects


def _procedure_calls(parsed, statements, bindings):
    """A procedure's own USE overrides a host import under the same spelling."""
    scopes = {number: item.name for item in parsed.definitions for number in item.own}
    imports, calls = {}, {}
    for number, line in statements:
        scope = scopes.get(number)
        if scope is None:
            continue
        if number in bindings:
            local = imports.setdefault(scope, {})
            for bound, source, member in bindings[number]:
                local.setdefault(bound, set()).add((source, member))
        elif not _PROCEDURE.match(line):
            text = re.sub(r'"[^"]*"|' + r"'[^']*'", ' ', line)
            text = re.sub(r'%\s*\w+', '', text)
            names = re.findall(r'\bcall\s+(\w+)|\b(\w+)\s*\(', text)
            calls.setdefault(scope, set()).update(first or second for first, second in names)
    result = {}
    for item in parsed.definitions:
        if item.kind != 'function':
            continue
        host, _, name = item.name.rpartition('.')
        local = imports.get(item.name, {})
        for bound in calls.get(item.name, ()):
            targets = local.get(bound, imports.get(host, {}).get(bound, ()))
            if targets:
                result.setdefault(name, set()).update(targets)
    return result


def complete_snapshot(code, modules, inputs, config, *, callers=None, source_calls=None):
    """Link Fortran sources to eligible module members in the supplied snapshot.

    Promises:
    - Keep eligible module-member and ancestor links when source references remain unsettled.
    - Mark an unreadable test or required source unavailable. Preserve configured root-file dependencies.
    - Use the supplied caller paths and consider all supplied sources eligible when no build is configured.
    - When requested, bind calls to procedure and host imports in their own scopes.
    - Read only the supplied snapshot. Open no files and run no code.
    """
    settings = config.get('plugins', {}).get(PLUGIN, {})
    setup = settings.get('setup')
    code_roots = tuple(entry['path'].rstrip('/') + '/' for entry in config.get('roots', ()) if entry['kind'] == 'code')
    source_roots = tuple(prefix for prefix, kind in config.get('kinds', {}).items() if kind != 'listed')
    root_files = config.get('rootFiles', ())
    default_build = 'build' not in settings
    summaries = {summary['path']: summary for summary in modules.values()}
    paths = {path for path in code if path.endswith('.f90')}
    shared = paths if callers is not None and not settings else {
        path for path in paths if path.startswith(code_roots) or path == setup}
    readable, owners, collisions = {}, {}, {}
    owner_paths = set()
    for path in sorted(paths):
        parsed = _base_parse(code[path]) if path in summaries else None
        if parsed is None:
            continue
        readable[path] = parsed
        names = {item.name for item in parsed.definitions}
        repeated = collisions[path] = set()
        for module, (members, partial, exports, imports) in _module_facts(parsed).items():
            repeated.update(names & members.keys())
            names.update(members)
            owners.setdefault(module, []).append((path, members, partial, exports, imports))
            owner_paths.add(path)
    shared_unavailable = default_build and bool(shared - readable.keys())
    extra_owners = owner_paths - shared
    build_files = set(settings.get('build_files', ())) if not default_build else set()

    @cache
    def completed(module, additional):
        def eligible(path):
            return path in shared or path in additional

        return [_complete_owner(owner, owners, eligible) for owner in owners.get(module, ()) if eligible(owner[0])]

    result = {}
    for path in sorted(paths):
        if callers is not None and path not in callers:
            continue
        if path not in readable:
            result[path] = ([], set(), True, False)
            continue
        summary = summaries[path]
        if callers is None and 'fileGuards' not in summary:
            continue
        parsed = readable[path]
        statements = list(_statements(parsed))
        lines = [line for _, line in statements]
        guards = {guard.partition('::')[0] for guard in summary.get('fileGuards', ())}
        unavailable = shared_unavailable or any(
            (guard in code and guard not in summaries) or (guard in paths and guard not in readable)
            or (guard.endswith('.f90') and guard.startswith(source_roots) and guard not in code
                and guard not in root_files)
            for guard in guards)
        additional = {path}
        if not default_build:
            additional.update(guards | build_files)
        additional = frozenset(additional & extra_owners)

        def matches(module):
            return completed(module, additional)

        links, dependencies, partial = set(), set(), False
        ancestors = [found[1] for line in lines if (found := re.match(r'submodule\s*\(\s*(\w+)(?:\s*:\s*\w+)?\s*\)', line))]
        if ancestors:
            used, shadowed = _ancestor_names(lines, matches)
        for ancestor in ancestors:
            candidates = matches(ancestor)
            partial |= len(candidates) != 1
            for target, members, uncertain, redirects in candidates:
                partial |= uncertain or bool(shadowed & members.keys())
                for name in used & members.keys():
                    links.update((name, source, member)
                                 for source, member in redirects.get(name, ((target, name),)))
        bindings = {}
        for number, line in statements:
            if line.startswith('#') or line.endswith('&') or ';' in line and re.search(r'\buse\b', line):
                partial = True
            use = _use_entries(line)
            if use is None:
                partial |= bool(re.match(r'use\b', line))
                continue
            bindings[number] = set()
            nature, module, only, aliases, uncertain = use
            if nature == 'intrinsic' or module == 'cairn_test':
                continue
            candidates = matches(module)
            partial |= uncertain or len(candidates) != 1
            for target, members, unsettled, redirects in candidates:
                if target in root_files:
                    dependencies.add(target)
                partial |= unsettled
                imports = [(bound, member) for bound, names in aliases.items() for member in names]
                if not only:
                    imports.extend((name, name) for name in _public_names(members, aliases))
                for bound, member in imports:
                    if not members.get(member):
                        partial = True
                    elif bound in parsed.names:
                        bindings[number].update((bound, source, linked) for source, linked in
                                                redirects.get(member, ((target, member),)))
            links.update(bindings[number])
        if source_calls is not None:
            source_calls[path] = _procedure_calls(parsed, statements, bindings)
        partial |= any(member in collisions[source] for _, source, member in links)
        result[path] = (sorted(links), dependencies, unavailable, partial)
    return result


source_bindings = scan.source_bindings(complete_snapshot)
