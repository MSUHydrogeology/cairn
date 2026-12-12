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


TABLE = scan.Language(
    plugin=PLUGIN, suffix='.jl', comment='#', block=('#=', '=#'), nested=True, quotes='', multiline='"',
    triple='"', literal=_character_literal, word_suffix=re.compile(r'!(?!=)'), word_prefixes='.:@$',
    block_end='end',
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

_parse = scan.table_parser(TABLE)
scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse, private_reach=True).install(__name__)
_base_summarize = summarize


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
    _, body_top = scan.source_lines(body, TABLE)
    for n, part in enumerate(body_lines):
        declaration = re.match(r'(?:export|public)\s+(.+)$', part or '') if body_top[n] else None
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
    lines, top = scan.source_lines(body, TABLE)
    starts = [re.compile(pattern) for pattern, _ in TABLE.starts]
    for line, is_top in zip(lines, top):
        if not line or not is_top:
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
        lines, top = scan.source_lines(scan.decode(raw), TABLE)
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


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Summarize Julia source, keeping module members under their scanner owner.

    Promises:
    - Give module members qualified names and mark declared exports and public names public.
    - Keep the scanner's module ownership and refuse unreadable source.
    """
    summary = _base_summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)
    facts = _module_facts(raw) if summary is not None else None
    if summary is None or facts is None:
        return None
    for module, (definitions, visible, incomplete, body) in facts.items():
        for item in definitions:
            qualified = module + '.' + item.name
            summary['kinds'][qualified] = item.kind
            if item.name in visible:
                summary['public'].add(qualified)
    if isTest:
        parsed = _parse(raw)
        text = _masked('\n'.join(line for line in parsed.code if line))
        summary['chains'] = {tuple(match.group().split('.')) for match in
                             re.finditer(r'\b[A-Za-z_]\w*(?:\.[A-Za-z_]\w*!?)+', text)}
    return summary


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


def _included(path, body, code, tests_prefix, seen):
    """Collect top-level included definitions without reading files outside the snapshot."""
    lines, top = scan.source_lines(body, TABLE)
    all_text = '\n'.join(line or '' for line in lines)
    top_text = '\n'.join((line or '') if top[n] else '' for n, line in enumerate(lines))
    all_targets, unknown = _includes(path, all_text)
    targets, top_unknown = _includes(path, top_text)
    unknown |= top_unknown or all_targets != targets
    definitions, visible, dependencies = [], set(), set()
    for target in targets:
        if target is None or target in seen or target.startswith(tests_prefix) or target not in code:
            unknown = True
            continue
        dependencies.add(target)
        raw = code[target]
        parsed = _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None
        nested = _module_facts(raw) if parsed is not None else None
        if parsed is None or nested is None or nested:
            unknown = True
            continue
        text = '\n'.join(line or '' for line in parsed.code)
        declared, incomplete = _visibility(text, parsed)
        incomplete |= _unsupported_definitions(text)
        children, child_visible, child_deps, child_incomplete = _included(
            target, text, code, tests_prefix, seen | {target})
        definitions.extend([*parsed.definitions, *children])
        visible.update(declared | child_visible)
        dependencies.update(child_deps)
        unknown |= incomplete or child_incomplete
    return definitions, visible, dependencies, unknown


def complete_owners(code, modules, inputs, config):
    """Complete a module's source facts from supported local includes.

    Promises:
    - Return qualified included members and public names without mutating supplied summaries or opening files.
    - Mark missing, dynamic, cyclic and unsupported includes incomplete.
    """
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.jl') or path not in code:
            continue
        facts = _module_facts(code[path])
        if not facts:
            continue
        kinds, public, unavailable = {}, set(), False
        for module, (direct, visible, incomplete, body) in facts.items():
            included, more_visible, _, unknown = _included(path, body, code, config['testsPrefix'], {path})
            all_visible = visible | more_visible
            for item in [*direct, *included]:
                qualified = module + '.' + item.name
                kinds[qualified] = item.kind
                if item.name in all_visible:
                    public.add(qualified)
            unavailable |= incomplete or unknown
        result[path] = (kinds, public, unavailable)
    return result


def complete_snapshot(code, modules, inputs, config):
    """Resolve supported test imports and local includes from supplied source facts.

    Promises:
    - Link unambiguous local modules, supported named imports and literal includes to their source.
    - Mark ambiguous modules, dynamic includes and unresolved local forms unavailable; open no files.
    - Return False for the partial flag.
    """
    manifest = next(iter(snapshot_inputs((), config)))
    blob, manifest_raw = inputs.get(manifest, (None, None))
    try:
        project = tomllib.loads(manifest_raw.decode('utf-8')) if manifest_raw is not None else {}
        project_name = project.get('name')
        if not isinstance(project_name, str) or not re.fullmatch(r'[A-Za-z_]\w*', project_name):
            project_name = None
    except (UnicodeDecodeError, ValueError, RecursionError, MemoryError):
        project_name = None
    summaries_by_path = {item['path']: item for item in modules.values()}
    owners, opaque = {}, False
    for path, raw in code.items():
        if not path.endswith('.jl'):
            continue
        facts = _module_facts(raw)
        if facts is None:
            opaque = True
            continue
        summary = summaries_by_path.get(path, {})
        reader_incomplete = summary.get('readerIncomplete', False)
        for name, (_, _, incomplete, body) in facts.items():
            _, _, dependencies, unknown = _included(path, body, code, config['testsPrefix'], {path})
            owners.setdefault(name, []).append((path, incomplete or unknown or reader_incomplete, dependencies))
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.jl') or 'fileGuards' not in summary:
            continue
        parsed = _parse(code[path]) if isinstance(code.get(path), bytes) and len(code[path]) <= scan.SIZE_LIMIT_BYTES else None
        if parsed is None:
            result[path] = ([], (), True, False)
            continue
        text = '\n'.join(line for line in parsed.code if line)
        masked = _masked(text)
        targets, unavailable = _includes(path, text)
        links, deps = [], set()
        unavailable |= opaque
        for target in targets:
            if target not in code:
                unavailable = True
                continue
            if target in config['rootFiles']:
                deps.add(target)
            links.append(('', target, None))
        included = set(targets)
        for match in re.finditer(r'(?m)^\s*(?:using|import)\s+([^\n;]+)', masked):
            clause = match[1].strip()
            head, separator, members = clause.partition(':')
            requests = [head.strip()] if separator else [part.strip() for part in head.split(',')]
            for request in requests:
                parts = re.split(r'\s+as\s+', request)
                if len(parts) > 2 or not re.fullmatch(r'\.?[A-Za-z_]\w*', parts[0]) or (
                        len(parts) == 2 and not re.fullmatch(r'[A-Za-z_]\w*', parts[1])):
                    unavailable = True
                    continue
                requested, bound = parts[0], parts[-1].lstrip('.')
                module = requested.lstrip('.')
                candidates = owners.get(module, [])
                if len(candidates) != 1:
                    unavailable |= bool(candidates) or requested.startswith('.')
                    continue
                target, incomplete, dependencies = candidates[0]
                if requested.startswith('.'):
                    if target not in included and target != path:
                        unavailable = True
                        continue
                else:
                    deps.add(manifest)
                    expected = posixpath.join(posixpath.dirname(manifest), 'src', module + '.jl')
                    if blob is None or project_name is None or project_name != module or target != expected:
                        unavailable = True
                        continue
                unavailable |= incomplete
                deps.update(dependencies)
                links.append((bound, target, module))
                if separator:
                    for item in members.split(','):
                        names = re.split(r'\s+as\s+', item.strip())
                        if len(names) <= 2 and all(re.fullmatch(r'[A-Za-z_]\w*!?', part) for part in names):
                            links.append((names[-1], target, module + '.' + names[0]))
                        else:
                            unavailable = True
                if re.search(r'\b' + re.escape(bound) + r'\s*\.\s*(?:@|[A-Za-z_]\w*!?\s*\.)', masked):
                    unavailable = True
        return_value = (links, deps, unavailable, False)
        result[path] = return_value
    return result
