# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Fortran reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.f90`` files only when the project's configuration holds the ``fortran`` plugin; the other Fortran
suffixes are not read. Fortran ignores case, so patterns and names are matched in lower case. A definition is a
top-level ``program``, ``module``, ``submodule``, ``subroutine`` or ``function`` (with any prefix such as ``pure`` or
a type); a procedure inside a module belongs to the module, so a guard on a module reruns on any edit to its
procedures. Module member names and accessibility also support test reach reporting. A unit runs from its opening statement to its ``end`` statement, and units nest (internal procedures,
interface bodies). Comments are ``!``; a line that ends in ``&`` continues. The header is the first ``!`` comment
block, after any ``use``, ``implicit none``, ``program`` or ``module`` line.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
- Module visibility and source-proven use and ancestry links support private reach; unproved forms are unavailable.
"""

import re
from dataclasses import replace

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
    unit_continuation='&',
    unit_end=re.compile(r'end\s*(?:program|module|submodule|subroutine|function)\b', re.IGNORECASE),
    skip=re.compile(r'(?:use|implicit\s+none|program|module)\b', re.IGNORECASE),
)

# Snapshot links use the module's source identity, not a guessed filename.
_base_parse = scan.table_parser(TABLE)


def _statements(parsed):
    """Join free-form continuation lines without reading any additional source."""
    pending = ''
    for line in parsed.code:
        if not line:
            continue
        line = line.lower().strip()
        if pending:
            line = line.lstrip('&').lstrip()
        continued = line.endswith('&')
        pending += (' ' if pending else '') + (line[:-1] if continued else line)
        if not continued:
            yield pending
            pending = ''
    if pending:
        yield pending + ' &'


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
    for line in _statements(parsed):
        start = re.match(r'module\s+(?!procedure\b|subroutine\b|function\b)(\w+)\s*$', line)
        if start and current is None:
            current, depth, default, explicit, members, derived, uncertain, uses = start[1], 0, True, {}, {}, False, False, False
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
            modules[current] = (visible, uncertain or (uses and default), unresolved_exports)
            current = None
            continue
        if depth == 0:
            if ';' in line or line.startswith('#') or line.endswith('&'):
                uncertain = True
            if re.match(r'use\b', line) and not re.match(r'use\s*,\s*intrinsic\b', line):
                uses = True
            if re.match(r'(?:abstract\s+)?interface\s+\w+', line) or re.search(r'\b(?:operator|assignment)\s*\(', line):
                uncertain = True
            if (re.match(r'(?:integer|real|logical|complex|character|double\s+precision)\b', line)
                    and '::' not in line and not re.match(_PREFIX + r'(?:subroutine|function)\s+\w+', line)):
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
            declaration = re.match(r'(?:integer\b|real\b|logical\b|complex\b|character\b|double\s+precision\b|type\s*\([^)]*\)|class\s*\([^)]*\))(.*?)::(.*)', line)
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
            procedure = re.match(_PREFIX + r'(?:subroutine|function)\s+(\w+)', line)
            if procedure:
                members[procedure[1]] = (None, None)
                depth = 1
        elif re.match(r'end\s*(?:subroutine|function)\b', line):
            depth -= 1
        elif re.match(_PREFIX + r'(?:subroutine|function)\s+\w+', line):
            depth += 1
    return modules


def _parse(raw):
    parsed = _base_parse(raw)
    if parsed is None:
        return None
    parsed = replace(parsed, definitions=list(parsed.definitions))
    existing = {item.name for item in parsed.definitions}
    for members, _, _ in _module_facts(parsed).values():
        for name, public in members.items():
            if name not in existing:
                parsed.definitions.append(scan.Definition(name, 'function', public, frozenset(), frozenset(), None, frozenset()))
                existing.add(name)
    return parsed


scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse, private_reach=True).install(__name__)


def snapshot_sources(code, snapshot, config):
    """Request the configured tracked setup source for module identity.

    Promises:
    - Return the configured setup path only when it is a configured root file present in the snapshot; open no files.
    """
    setup = config['plugins'][PLUGIN]['setup']
    return {setup} if setup in config['rootFiles'] and setup in snapshot else set()


def complete_snapshot(code, modules, inputs, config):
    """Link Fortran tests to source-proven module members.

    Promises:
    - Resolve known module uses and submodule ancestry against the supplied source without opening files.
    - Mark project-module forms that cannot be resolved safely as unavailable.
    - Return False for the partial flag.
    """
    owners = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.f90') or path not in code:
            continue
        parsed = _base_parse(code[path])
        if parsed:
            facts = _module_facts(parsed)
            for name, (members, uncertain, exports) in facts.items():
                owners.setdefault(name, []).append((path, members, len(facts) == 1 and not uncertain, exports, parsed))
    redirects = {}
    for module, matches in owners.items():
        if len(matches) != 1:
            continue
        target, members, safe, exports, parsed = matches[0]
        if not exports:
            continue
        possible = {name: [] for name in exports}
        for line in _statements(parsed):
            if line == 'contains':
                break
            use = re.fullmatch(r'use\s*(?:::)?\s*(\w+)\s*(?:,\s*(.*))?', line)
            if not use:
                continue
            candidates = owners.get(use[1], [])
            if len(candidates) != 1:
                safe = False
                continue
            source, source_members, source_safe, source_exports, _ = candidates[0]
            if not source_safe or source_exports:
                safe = False
                continue
            tail = use[2]
            aliases = {}
            only = False
            if tail:
                matched = re.fullmatch(r'only\s*:\s*(.*)', tail)
                only = matched is not None
                entries = (matched[1] if only else tail).split(',')
                for entry in entries:
                    item = re.fullmatch(r'\s*(\w+)\s*(?:=>\s*(\w+)\s*)?', entry)
                    if item is None or not only and item[2] is None:
                        safe = False
                        continue
                    aliases[item[1]] = item[2] or item[1]
            for name in exports:
                remote = aliases.get(name, None if only or name in aliases.values() else name)
                if remote and source_members.get(remote):
                    possible[name].append((source, remote))
        for name, choices in possible.items():
            if len(choices) != 1:
                safe = False
            else:
                members[name] = True
                redirects[(target, name)] = choices[0]
        owners[module] = [(target, members, safe, set(), parsed)]
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.f90') or 'fileGuards' not in summary or path not in code:
            continue
        parsed = _base_parse(code[path])
        if parsed is None:
            result[path] = ([], set(), True, False)
            continue
        lines = list(_statements(parsed))
        links, dependencies, unavailable = [], set(), False
        text = '\n'.join(lines)
        used_names = set(re.findall(r'\b\w+\b', '\n'.join(line for line in lines if not re.match(r'use\b', line))))
        for ancestor in re.findall(r'\bsubmodule\s*\(\s*(\w+)(?:\s*:\s*\w+)?\s*\)', text):
            matches = owners.get(ancestor, [])
            if len(matches) != 1:
                unavailable = True
                continue
            target, members, unambiguous, _, _ = matches[0]
            unavailable |= not unambiguous
            # Declarations, dummy arguments and assignment targets may bind a
            # same-spelled local instead of the ancestor member. The reader has
            # no scope tree, so do not claim a count when those overlap.
            for line in lines:
                if re.match(r'use\b', line):
                    continue
                declaration = (line.split('::', 1)[1] if '::' in line else
                               line if re.match(r'(?:integer|real|logical|complex|character|double\s+precision|type|class|'
                                                r'external|intrinsic|procedure|dimension|parameter|common|equivalence|'
                                                r'namelist|save|allocatable|pointer|target|optional|intent|value|'
                                                r'associate|select\s+type)\b', line)
                               else '')
                procedure = line if re.match(_PREFIX + r'(?:subroutine|function)\s+\w+', line) else ''
                assignment = re.match(r'\s*(?:do\s+)?(\w+)\s*(?:\([^=]*\))?\s*=(?!=|>)', line)
                uncertain_names = set(re.findall(r'\b\w+\b', declaration + ' ' + procedure))
                if assignment:
                    uncertain_names.add(assignment[1])
                if uncertain_names & members.keys():
                    unavailable = True
            for name in members:
                if name in used_names:
                    source, member = redirects.get((target, name), (target, name))
                    links.append((name, source, member))
        for line in lines:
            if line.startswith('#') or line.endswith('&') or ';' in line and re.search(r'\buse\b', line):
                unavailable = True
            match = re.match(r'use\s*(?:,\s*(intrinsic|non_intrinsic)\s*)?(?:::)?\s*(\w+)\s*(?:,\s*(.*))?$', line)
            if not match:
                if re.match(r'use\b', line):
                    unavailable = True
                continue
            nature, module, tail = match.groups()
            matches = owners.get(module, [])
            if nature == 'intrinsic' or module == 'cairn_test' and not matches:
                continue  # the compiled plugin always supplies the Cairn test harness module
            if len(matches) != 1:
                unavailable = True
                continue
            target, members, unambiguous, _, _ = matches[0]
            if target in config['rootFiles']:
                dependencies.add(target)
            unavailable |= not unambiguous
            if not tail:
                links.extend((name, *redirects.get((target, name), (target, name)))
                             for name, public in members.items() if public and name in parsed.names)
                continue
            only = re.fullmatch(r'only\s*:\s*(.*)', tail)
            if only is None:
                renamed = set()
                for entry in tail.split(','):
                    rename = re.fullmatch(r'\s*(\w+)\s*=>\s*(\w+)\s*', entry)
                    if rename is None or not members.get(rename[2]):
                        unavailable = True
                        continue
                    renamed.add(rename[2])
                    if rename[1] in parsed.names:
                        source, member = redirects.get((target, rename[2]), (target, rename[2]))
                        links.append((rename[1], source, member))
                links.extend((name, *redirects.get((target, name), (target, name))) for name, public in members.items()
                             if public and name not in renamed and name in parsed.names)
                continue
            for item in only[1].split(','):
                item = re.fullmatch(r'\s*(\w+)\s*(?:=>\s*(\w+)\s*)?', item)
                if item is None:
                    unavailable = True
                    continue
                bound, member = item[1], item[2] or item[1]
                if member not in members or not members[member]:
                    unavailable = True
                elif bound in parsed.names:
                    source, member = redirects.get((target, member), (target, member))
                    links.append((bound, source, member))
        result[path] = (links, dependencies, unavailable, False)
    return result
