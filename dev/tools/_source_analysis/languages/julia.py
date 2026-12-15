# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Julia source reader: a table row for ``scan.py``.

It reads ``.jl`` files only when the project's configuration holds the ``julia`` plugin. A definition is a top-level
``function``, ``macro``, ``struct``, ``abstract type``, ``module``, ``const`` or short-form ``f(x) = ...``. A
``module`` is a container: each definition in its body is a member named ``Module.member`` (modules nest), and a
guard on a member also covers its modules' own lines; a guard on a module covers all of it. A block opens with
``function``, ``if``, ``for``, ``begin`` and the like and closes with ``end``; an ``end`` inside brackets is an index.
Comments are ``#`` and ``#= =#`` (which nest); strings are ``"``, ``\"\"\"`` and the character literal ``'``, which is
an adjoint after a value. A file whose strings, comments or blocks do not balance is refused. The header is the first
``#`` comment block, after any ``module``, ``using`` or ``import`` line. A definition's ``Promises:`` block is its
``\"\"\"`` docstring, which belongs to the definition below it and stays in its code digest, or else the ``#``
comment directly above it. A module member is public when the module exports it or declares it ``public``.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
"""

import posixpath
import re
import tomllib

from .. import scan

ROLE = 'code'
PLUGIN = 'julia'

_VALUE_END = re.compile(r'[\w$)\]}"\'`]')


def _character_literal(raw, at, previous, last_word):
    """Recognize an apostrophe as a character delimiter where it cannot be an adjoint."""
    if raw[at] != "'" or _VALUE_END.match(previous or ' '):
        return None
    end = raw.find("'", at + 1 + (raw[at + 1:at + 2] == '\\'))
    return end + 1 if end != -1 else None


_STARTS = (
    (r'(?:function|macro)\s+(?P<name>[^\s(]+)', 'function'),
    (r'(?:mutable\s+)?struct\s+(?P<name>\w+)', 'class'),
    (r'(?:abstract|primitive)\s+type\s+(?P<name>\w+)', 'class'),
    (r'(?:base)?module\s+(?P<name>\w+)', 'class'),
    (r'const\s+(?P<name>\w+)', 'function'),
    (r'(?P<name>[A-Za-z_]\w*!?)(?:\{[^}]*\})?\(.*\)\s*(?:where\s+.*)?=(?!=)', 'function'),
)
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.jl', comment='#', block=('#=', '=#'), nested=True, quotes='', multiline='"',
    triple='"', literal=_character_literal, word_suffix=re.compile(r'!(?!=)'), word_prefixes='.:@$',
    block_end='end',
    openers=frozenset(('function', 'macro', 'module', 'baremodule', 'struct', 'if', 'for', 'while', 'let', 'begin',
                       'try', 'quote', 'do', 'abstract', 'primitive')),
    starts=_STARTS,
    skip=re.compile(r'(?:module|baremodule|using|import)\b'),
    leading=re.compile(r'"""'), doc=re.compile(r'#(?!=)'),
    containers=(r'(?:bare)?module\s+\w+',), members=_STARTS,
)

_parse = scan.table_parser(TABLE)
SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=_parse, resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name


def _masked(text):
    """Hide string contents without moving any source positions."""
    return re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"',
                  lambda match: ''.join('\n' if c == '\n' else ' ' for c in match[0]), text)


def _includes(path, text):
    """Return literal include paths and whether a dynamic include was encountered."""
    masked = _masked(text)
    literal = re.compile(r'\binclude\s*\(\s*"([^"\\$]*)"\s*\)')
    joined = re.compile(r'\binclude\s*\(\s*joinpath\s*\(\s*@__DIR__\s*((?:,\s*"[^"\\$]*"\s*)+)\)\s*\)')
    found, spans = [], []
    for pattern in (literal, joined):
        for match in pattern.finditer(text):
            if masked[match.start():match.start() + 7] != 'include':
                continue
            parts = [match[1]] if pattern is literal else re.findall(r'"([^"\\$]*)"', match[1])
            reference = posixpath.join(*parts)
            target = None if reference.startswith('/') else scan.join_relative(reference, path)
            found.append(target)
            spans.append((match.start(), match.end()))
    unknown = any(not any(start <= match.start() < end for start, end in spans)
                  for match in re.finditer(r'\binclude\s*\(', masked))
    return found, unknown


def _visibility(body, parsed):
    """Return top-level visibility declarations and whether their names are unsupported."""
    visible, incomplete = set(), False
    body_lines = parsed.code
    _, depth = scan.source_lines(body, TABLE)
    for n, part in enumerate(body_lines):
        declaration = re.match(r'(?:export|public)\s+(.+)$', part or '') if depth[n] == 0 else None
        if not declaration:
            continue
        text, at = declaration[1], n
        while text.rstrip().endswith(',') and at + 1 < len(body_lines):
            at += 1
            text += ' ' + (body_lines[at] or '')
        names = [item.strip() for item in text.split(',')]
        if not all(re.fullmatch(r'[A-Za-z_]\w*!?', item) for item in names):
            incomplete = True
        else:
            visible.update(names)
    return visible, incomplete


def _unsupported_definitions(body):
    """Detect top-level forms that could add definitions beyond the scanner's facts."""
    lines, depth = scan.source_lines(body, TABLE)
    starts = [re.compile(pattern) for pattern, _ in TABLE.starts]
    for line, level in zip(lines, depth):
        if not line or level != 0:
            continue
        if re.match(r'(?:if|for|while|let|try)\b|@|eval\s*\(', line):
            return True
        candidate = re.match(r'(?:function|macro|struct|mutable\s+struct|abstract\s+type|primitive\s+type)\b', line)
        short = re.match(r'[A-Za-z_]\w*!?(?:\.[A-Za-z_]\w*!?)?\s*\([^\n]*\).*=', line)
        if short and line.startswith(('Base.', 'Core.')):
            continue
        if (candidate or short) and not any(pattern.match(line) for pattern in starts):
            return True
    return False


def _module_facts(raw):
    """Read top-level module members without changing the scanner's ownership units."""
    if not isinstance(raw, bytes) or len(raw) > scan.SIZE_LIMIT_BYTES:
        return None
    try:
        lines, depth = scan.source_lines(scan.decode(raw), TABLE)
        top = [level == 0 for level in depth]
        facts = {}
        for start, line in enumerate(lines):
            match = re.match(r'(?:bare)?module\s+([A-Za-z_]\w*)\s*$', line or '') if top[start] else None
            if top[start] and re.match(r'(?:bare)?module\b', line or '') and not match:
                return None
            if not match:
                continue
            end = next((n for n in range(start + 1, len(lines)) if lines[n] == 'end'
                        and (n + 1 == len(lines) or top[n + 1])), None)
            if end is None:
                return None
            body = '\n'.join(line or '' for line in lines[start + 1:end])
            parsed = _parse(body.encode('utf-8'))
            if parsed is None:
                return None
            visible, incomplete = _visibility(body, parsed)
            incomplete |= _unsupported_definitions(body)
            facts[match[1]] = (parsed.definitions, visible, incomplete, body)
        return facts
    except (ValueError, UnicodeDecodeError, RecursionError, MemoryError):
        return None


def add_module_members(summary, raw):
    """Add names and visibility for Julia's module members to a summary.

    Promises:
    - Give members qualified names and keep their scanner owner and public names.
    - Refuse opaque source and preserve any definition spans the summary already holds.
    """
    facts = _module_facts(raw) if summary is not None else None
    if facts is None:
        return None
    for module, (definitions, visible, incomplete, body) in facts.items():
        for item in definitions:
            qualified = module + '.' + item.name
            summary['kinds'][qualified] = item.kind
            if 'definitionSpans' in summary:
                summary['refs'].setdefault(qualified, set()).update(item.uses)
            if item.name in visible:
                summary['public'].add(qualified)
    return summary


def source_chains(raw):
    """Read qualified names from parsed Julia source.

    Promises:
    - Return each dotted name as a tuple of its parts, with string contents ignored.
    """
    parsed = _parse(raw)
    text = _masked('\n'.join(line for line in parsed.code if line))
    return {tuple(match.group().split('.')) for match in re.finditer(r'\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*!?)+', text)}


def function_calls(raw):
    """Read call spellings for literal includes.

    Promises:
    - Return calls by enclosing definition in readable Julia source. Preserve dotted names and a final !.
    - Exclude comments, strings and the declaration itself. Return an empty map for unreadable input.
    """
    parsed = SOURCE_READER.parse(raw)
    calls = {}
    if parsed is not None:
        for item in parsed.definitions:
            text = _masked('\n'.join(parsed.code[n - 1] or '' for n in sorted(item.own)))
            names = re.findall(r'(?<![\w.])([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*!?)\s*\(', text)
            own = item.name.rsplit('.', 1)[-1]
            calls.setdefault(item.name, set()).update(name for name in names if name != own)
    return calls


def summarize(path, raw, config=None, *, declarations=False):
    """Summarize Julia source and its module members.

    Promises:
    - Keep qualified members, visibility and literal include targets. Flag computed or unsettled includes.
    - Return None when the source cannot be read.
    """
    facts = add_module_members(SOURCE_READER.summarize(path, raw, config, declarations=declarations), raw)
    if facts is not None:
        facts['chains'] = source_chains(raw)
        targets, partial = _includes(path, '\n'.join(line or '' for line in _parse(raw).code))
        facts['pathReferences'] = [('', ((target, target, True),), None, True, 'unavailable')
                                   for target in targets if target is not None]
        if partial or None in targets:
            facts['readerPartial'] = True
    return facts


def snapshot_sources(code, snapshot, config):
    """Name configured root files reached by literal Julia includes.

    Promises:
    - Return only supplied configured root-file include targets; open no files.
    """
    found, seen = set(), set()
    pending = [(path, raw) for path, raw in code.items() if path.endswith('.jl')]
    while pending:
        path, raw = pending.pop()
        if path in seen:
            continue
        seen.add(path)
        parsed = _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None
        if parsed is not None:
            targets, _ = _includes(path, '\n'.join(line for line in parsed.code if line))
            for target in targets:
                if target in config['rootFiles'] and target in snapshot:
                    found.add(target)
                    pending.append((target, snapshot[target]))
    return found


def snapshot_inputs(paths, config):
    """Name the active Julia project's package metadata.

    Promises:
    - Return the project metadata path from the configured setup file; open no files.
    """
    return {posixpath.join(posixpath.dirname(config['plugins'][PLUGIN]['setup']), 'Project.toml')}


def _included(path, body, code, tests_prefix, seen, *, importer=False):
    """Walk top-level includes, collecting member facts only inside a module."""
    lines, depth = scan.source_lines(body, TABLE)
    top_text = '\n'.join((line or '') if depth[n] == 0 else '' for n, line in enumerate(lines))
    targets, partial = _includes(path, top_text)
    if not importer:
        all_targets, unknown = _includes(path, '\n'.join(line or '' for line in lines))
        partial |= unknown or all_targets != targets
    definitions, visible, dependencies = [], set(), set()
    unavailable = False
    for target in targets:
        if target is None:
            unavailable = True
            continue
        if target in seen:
            partial = True
            continue
        raw = code.get(target)
        parsed = _parse(raw)
        nested = _module_facts(raw) if parsed is not None and not importer else {}
        if parsed is None or nested is None:
            unavailable = True
            dependencies.add(target)
            continue
        if not importer and target.startswith(tests_prefix):
            partial = True
            continue
        dependencies.add(target)
        if nested:
            partial = True
            continue
        text = '\n'.join(line or '' for line in parsed.code)
        children, child_visible, child_deps, child_unavailable, child_partial = _included(
            target, text, code, tests_prefix, seen | {target}, importer=importer)
        if not importer:
            declared, incomplete = _visibility(text, parsed)
            partial |= incomplete or _unsupported_definitions(text)
            definitions.extend([*parsed.definitions, *children])
            visible.update(declared | child_visible)
        dependencies.update(child_deps)
        unavailable |= child_unavailable
        partial |= child_partial
    return definitions, visible, dependencies, unavailable, partial


def complete_owners(code, modules, inputs, config):
    """Complete a module's source facts from supported local includes.

    Promises:
    - Return qualified included members and public names without mutating supplied summaries or opening files.
    - Mark owner facts incomplete for an unreadable input or an unsettled source reference.
    """
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.jl') or path not in code:
            continue
        facts = _module_facts(code[path])
        if not facts:
            continue
        kinds, public, incomplete_owner = {}, set(), False
        for module, (direct, visible, incomplete, body) in facts.items():
            included, more_visible, _, unavailable, partial = _included(path, body, code, config['testsPrefix'], {path})
            all_visible = visible | more_visible
            for item in [*direct, *included]:
                qualified = module + '.' + item.name
                kinds[qualified] = item.kind
                if item.name in all_visible:
                    public.add(qualified)
            incomplete_owner |= incomplete or unavailable or partial
        result[path] = (kinds, public, incomplete_owner)
    return result


_MODULE_REQUEST = re.compile(r'(?P<relative>\.?)(?P<name>[A-Za-z_]\w*)(?P<suffix>(?:\.[A-Za-z_]\w*)*)')
_IMPORT_NAME = re.compile(r'[A-Za-z_]\w*!?')


def complete_snapshot(code, modules, inputs, config, *, callers=None):
    """Resolve Julia imports and includes from the supplied snapshot.

    Promises:
    - Keep module and include links for every eligible owner and preserve supported named links.
    - Return partial for unsettled references and unavailable for unreadable required source or metadata.
    - Track the dependency paths for those inputs without opening files or running Julia.
    - Resolve links from explicitly supplied caller paths even without a configured test setup.
    """
    setup = config.get('plugins', {}).get(PLUGIN, {}).get('setup')
    manifest = posixpath.join(posixpath.dirname(setup), 'Project.toml') if setup else 'Project.toml'
    blob, manifest_raw = inputs.get(manifest, (None, None))
    try:
        project = tomllib.loads(manifest_raw.decode('utf-8')) if manifest_raw is not None else {}
        project_name = project.get('name')
        if not isinstance(project_name, str) or not re.fullmatch(r'[A-Za-z_]\w*', project_name):
            project_name = None
    except (UnicodeDecodeError, ValueError, RecursionError, MemoryError):
        project_name = None
    summaries = {item['path']: item for item in modules.values()}
    tests_prefix = config.get('testsPrefix') or '\0'
    roots = config.get('rootFiles', ())
    owners, readable = {}, set()
    paths = {path for path in code if path.endswith('.jl')}
    for path in sorted(paths):
        facts = _module_facts(code[path]) if path in summaries else None
        if facts is None:
            continue
        readable.add(path)
        for name, (_, _, incomplete, body) in facts.items():
            _, _, dependencies, unavailable, partial = _included(path, body, code, tests_prefix, {path})
            owners.setdefault(name, []).append((path, dependencies, unavailable, incomplete or partial))
    importer_sources = {path: code[path] for path in readable}
    result = {}
    for path in sorted(paths):
        if callers is not None and path not in callers:
            continue
        if path not in readable:
            result[path] = ([], (), True, False)
            continue
        summary = summaries[path]
        if callers is None and 'fileGuards' not in summary:
            continue
        parsed = _parse(code[path])
        text = '\n'.join(line for line in parsed.code if line)
        masked = _masked(text)
        targets, partial = _includes(path, text)
        _, _, reached, unavailable, chain_partial = _included(
            path, text, importer_sources, tests_prefix, {path}, importer=True)
        partial |= chain_partial
        links, deps, included = [], set(), {path}
        guards = {guard.partition('::')[0] for guard in summary.get('fileGuards', ())}
        unavailable |= any(guard in code and guard not in summaries for guard in guards)
        for target in set(targets) | reached:
            if target == path:
                partial = True
            elif target is None:
                unavailable = True
            elif target not in readable:
                deps.add(target)
                unavailable = True
            else:
                included.add(target)
                if target in roots:
                    deps.add(target)
                links.append(('', target, None))
        for match in re.finditer(r'(?m)^\s*(?:using|import)\s+([^\n;]+)', masked):
            head, separator, members = match[1].strip().partition(':')
            requests = [head.strip()] if separator else [part.strip() for part in head.split(',')]
            for request in requests:
                parts = re.split(r'\s+as\s+', request)
                requested = _MODULE_REQUEST.fullmatch(parts[0])
                if requested is None or len(parts) > 2 or (
                        len(parts) == 2 and not re.fullmatch(r'[A-Za-z_]\w*', parts[1])):
                    partial = True
                    continue
                module = requested['name']
                suffix = requested['suffix']
                qualified = module + suffix
                bound = parts[1] if len(parts) == 2 else qualified.rsplit('.', 1)[-1]
                all_candidates = owners.get(module, ())
                if requested['relative']:
                    candidates = [owner for owner in all_candidates if owner[0] in included]
                    partial |= len(candidates) != 1
                else:
                    expected = posixpath.join(posixpath.dirname(manifest), 'src', module + '.jl')
                    if expected not in code and project_name != module:
                        partial |= bool(all_candidates)
                        continue
                    deps.add(manifest)
                    if blob is None or project_name is None:
                        unavailable = True
                        continue
                    if project_name != module:
                        partial = True
                        continue
                    if expected not in readable:
                        deps.add(expected)
                        unavailable = True
                        continue
                    candidates = [owner for owner in all_candidates if owner[0] == expected]
                    partial |= not candidates
                for target, dependencies, owner_unavailable, owner_partial in candidates:
                    unavailable |= owner_unavailable
                    partial |= owner_partial
                    deps.update(dependencies)
                    kinds = summaries[target]['kinds']
                    links.append((bound, target, module))
                    if suffix:
                        if qualified in kinds:
                            links.append((bound, target, qualified))
                        partial |= qualified not in kinds or not separator
                    if separator:
                        for item in members.split(','):
                            names = re.split(r'\s+as\s+', item.strip())
                            member = qualified + '.' + names[0]
                            if (len(names) <= 2 and all(_IMPORT_NAME.fullmatch(name) for name in names)
                                    and member in kinds):
                                links.append((names[-1], target, member))
                            else:
                                partial = True
                    partial |= any(qualified + '.' + '.'.join(chain[1:]) not in kinds
                                   for chain in summary['chains'] if len(chain) > 2 and chain[0] == bound)
                    partial |= bool(re.search(r'\b' + re.escape(bound) + r'\s*\.\s*@', masked))
        result[path] = (sorted(set(links)), deps, unavailable, partial)
    return result
