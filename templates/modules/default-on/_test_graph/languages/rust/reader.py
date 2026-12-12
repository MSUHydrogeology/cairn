# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Rust reader of the test graph: a table row for ``languages/scan.py``.

It reads ``.rs`` files only when the project's configuration holds the ``rust`` plugin. A definition is a top-level
``fn``, ``struct``, ``enum``, ``union``, ``trait``, ``mod``, ``const``, ``static``, ``type``, ``macro_rules!`` or
``impl`` (with or without ``pub``); a guard names a top-level item, never a method. An ``impl`` block belongs to the
type after ``for``, else the type after ``impl``, generics stripped (``impl<T> Trait for Vec<T>`` belongs to
``Vec``), so a guard on a type reruns on any edit to its ``impl`` blocks; an ``impl`` whose type cannot be read
refuses the file. The attribute lines above an item belong to it. Blocks are the braces. Comments are ``//`` and
``/* */`` (which nest); strings are ``"`` (which may span lines) and the raw forms ``r"..."`` and ``r#"..."#``; a
tick is a character literal when one character or one escape sits between ticks and a lifetime mark otherwise. A
file whose strings, comments or brackets do not balance is refused. The header is the first ``//`` comment block,
after any ``#!`` or ``#![...]`` line.
Unrestricted ``pub`` items are public; restricted and unmarked items are not.

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re
import posixpath
import tomllib

from .. import scan

ROLE = 'code'
PLUGIN = 'rust'


def _public(line, name, code):
    """An unrestricted ``pub`` item is public outside its crate."""
    return bool(re.match(r'pub\s+(?!\()', line))


_RAW_HASH = re.compile(r'(#*)"')


def _raw_string(raw, at, word):
    """Return the closing delimiter and opening suffix length of a raw string."""
    if word not in ('r', 'br', 'cr'):
        return None
    found = _RAW_HASH.match(raw, at)
    return ('"' + found[1], found.end() - at) if found else None


def _character_literal(raw, at, previous, last_word):
    """Return the end of a character literal, leaving a lifetime to the ordinary scanner."""
    if raw[at] != "'":
        return None
    if raw[at + 1:at + 2] == '\\':
        end = raw.find("'", at + 3)
        return end + 1 if end != -1 else None
    return at + 3 if raw[at + 2:at + 3] == "'" else None


_IMPL = re.compile(r'(?:unsafe\s+)?impl\b\s*')
_IMPL_TYPE = re.compile(r'(?:\w+::)*(?P<name>\w+)\s*(?:<.*)?')
_IMPL_PREFIX = re.compile(r"(?:&\s*(?:'\w+\s*)?(?:mut\s+)?|dyn\s+)+")


def _impl_name(code, number):
    """Return the type a Rust ``impl`` block that starts on line ``number`` belongs to.

    The type is the one after ``for``, else the one after ``impl``, without generics: ``impl<T> Trait for Vec<T>``
    belongs to ``Vec``. A header whose type cannot be read refuses the file.
    """
    header = []
    for line in code[number - 1:number + 19]:
        if line is not None:
            header.append(line)
            if '{' in line:
                break
    else:
        raise scan.Refused('an impl with no body')
    text = ' '.join(header).split('{')[0]
    rest = text[_IMPL.match(text).end():] if _IMPL.match(text) else ''
    if rest.startswith('<'):  # the impl's own generics
        depth = 0
        for index, char in enumerate(rest):
            depth += (char == '<') - (char == '>' and rest[index - 1] != '-')
            if depth == 0:
                rest = rest[index + 1:]
                break
        else:
            raise scan.Refused('an impl whose generics do not close')
    rest = re.split(r'\bwhere\b', rest)[0]
    depth, after = 0, None
    for found in re.finditer(r'[<>]|\bfor\b', rest):
        if found[0] == '<':
            depth += 1
        elif found[0] == '>':
            depth -= rest[found.start() - 1:found.start()] != '-'
        elif depth == 0:
            after = found.end()
    target = _IMPL_PREFIX.sub('', (rest[after:] if after else rest).strip().lstrip('!').strip())
    found = _IMPL_TYPE.fullmatch(target)
    if not found:
        raise scan.Refused('an impl whose type cannot be read')
    return found['name']


_PUBLIC = r'(?:pub(?:\s*\([^)]*\))?\s+)?'
_NAME = r'(?P<name>\w+)'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.rs', comment='//', block=('/*', '*/'), nested=True, quotes='', multiline='"',
    literal=_character_literal, raw_open=_raw_string, word_prefixes='.:@$', word_suffix=re.compile(r'!(?!=)'),
    definition_name=_impl_name,
    starts=(
        (_PUBLIC + r'(?:(?:default|const|async|unsafe|safe)\s+)*(?:extern\s+(?:"[^"]*"\s+)?)?fn\s+' + _NAME,
         'function'),
        (_PUBLIC + r'(?:unsafe\s+)?(?:auto\s+)?(?:struct|enum|union|trait|mod|type)\s+' + _NAME, 'class'),
        (_PUBLIC + r'(?:const|static)\s+(?:mut\s+)?' + _NAME, 'function'),
        (r'macro_rules!\s*' + _NAME, 'function'),
        (r'(?:unsafe\s+)?impl\b', 'class'),
    ),
    leading=re.compile(r'#\['),
    skip=re.compile(r'#!\['), public=_public,
)

_parse = scan.table_parser(TABLE)
scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse, private_reach=True).install(__name__)


def snapshot_inputs(paths, config):
    """Name the Cargo manifest for this plugin's package.

    Promises:
    - Return the package manifest path from the configured setup file, without opening it.
    """
    setup = config['plugins'][PLUGIN]['setup']
    return {posixpath.join(posixpath.dirname(setup), 'Cargo.toml')}


def _snapshot_source_paths(code, config):
    """Find configured root files named by literal test module paths."""
    pattern = r'#\s*\[\s*path\s*=\s*"([^"\n]+)"\s*\]\s*(?:pub\s+)?mod\s+[A-Za-z_]\w*\s*;'
    found = set()
    for path, raw in code.items():
        if not path.startswith(config['testsPrefix']) or not path.endswith('.rs'):
            continue
        parsed = _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None
        if parsed is None:
            continue
        text = '\n'.join(line for line in parsed.code if line)
        for reference in re.findall(pattern, text):
            linked = scan.join_relative(reference, path)
            if linked in config['rootFiles']:
                found.add(linked)
    return found


def snapshot_sources(code, snapshot, config):
    """Name Rust root files to index for cross-file links.

    Promises:
    - Return only configured root-file paths named by literal test module paths and present in the snapshot; open no files.
    """
    return _snapshot_source_paths(code, config) & snapshot.keys()


def _enum_variants(raw, name):
    """Return source-proven variant names, or None when the enum cannot be read safely."""
    parsed = _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None
    if parsed is None:
        return None
    for item in parsed.definitions:
        if item.name != name or item.kind != 'class':
            continue
        source = '\n'.join(parsed.code[n - 1] for n in sorted(item.own) if parsed.code[n - 1])
        header = re.search(r'\benum\s+' + re.escape(name) + r'(?:\s*<[^<>{}]*>)?\s*\{', source)
        if header is None:
            continue
        if re.search(r'#\s*\[\s*cfg(?:_attr)?\b', source):
            return None
        body = re.sub(r'(?:br|r)(#*)".*?"\1|"(?:\\.|[^"\\])*"', '""', source[header.end():], flags=re.DOTALL)
        stack, start, items = [], 0, []
        matching = {')': '(', ']': '[', '}': '{'}
        for at, char in enumerate(body):
            if char in '<>':
                return None  # a generic or expression needs more than this bounded source rule
            if char in '([{':
                stack.append(char)
            elif char == '}' and not stack:
                items.append(body[start:at])
                break
            elif char in ')]}':
                if not stack or stack.pop() != matching[char]:
                    return None
            elif char == ',' and not stack:
                items.append(body[start:at])
                start = at + 1
        else:
            return None
        variants = set()
        for text in items:
            text = re.sub(r'^\s*(?:#\[[^\[\]]*\]\s*)*', '', text).strip()
            if not text:
                continue
            found = re.fullmatch(r'([A-Za-z_]\w*)\s*(?:\(.*\)|\{.*\}|=\s*.+)?', text, re.DOTALL)
            if found is None or found[1] in variants:
                return None
            variants.add(found[1])
        return variants
    return None


def complete_snapshot(code, modules, inputs, config):
    """Resolve simple library imports using only the supplied snapshot.

    Promises:
    - Link supported named, grouped and qualified uses, including source-proven enum variants, to their owner.
    - Register the manifest as a test dependency even when its input is absent or invalid.
    - Mark unavailable input or a missing library as unavailable; open no files and execute no code.
    - Return False for the partial flag.
    """
    manifest = posixpath.join(posixpath.dirname(config['plugins'][PLUGIN]['setup']), 'Cargo.toml')
    blob, raw = inputs.get(manifest, (None, None))
    name = target = None
    try:
        data = tomllib.loads(raw.decode('utf-8')) if raw is not None else None
        package = data['package']
        library = data.get('lib', {})
        name = library.get('name', package['name'].replace('-', '_'))
        path = library.get('path', 'src/lib.rs')
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name):
            raise ValueError('invalid library name')
        if not isinstance(path, str) or path.startswith('/') or any(part in ('', '.', '..') for part in path.split('/')):
            raise ValueError('invalid library path')
        target = posixpath.join(posixpath.dirname(manifest), path)
        if target not in code:
            target = None
    except (TypeError, KeyError, AttributeError, ValueError, UnicodeDecodeError):
        name = target = None
    owners = {summary['path']: summary for summary in modules.values()}
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.rs') or 'fileGuards' not in summary:
            continue
        links, dependencies = [], {manifest}
        parsed = _parse(code[path]) if isinstance(code.get(path), bytes) and len(code[path]) <= scan.SIZE_LIMIT_BYTES else None
        unavailable = blob is None or raw is None or name is None or target is None or parsed is None
        if not unavailable:
            text = '\n'.join(line for line in parsed.code if line)
            paths = r'#\s*\[\s*path\s*=\s*"([^"\n]+)"\s*\]\s*(?:pub\s+)?mod\s+([A-Za-z_]\w*)\s*;'
            path_modules = re.findall(paths, text)
            text = re.sub(paths, '', text)
            module_paths = [(scan.join_relative(reference, path), alias) for reference, alias in path_modules]
            for alias in re.findall(r'\bmod\s+([A-Za-z_]\w*)\s*;', text):
                candidates = [candidate for reference in (alias + '.rs', alias + '/mod.rs')
                              if (candidate := scan.join_relative(reference, path)) in code]
                if len(candidates) == 1:
                    module_paths.append((candidates[0], alias))
                else:
                    unavailable = True
            if re.search(r'#\s*\[\s*cfg(?:_attr)?\b', text):
                unavailable = True
            text = re.sub(r'(?:br|r)(#*)".*?"\1|"(?:\\.|[^"\\])*"', '""', text, flags=re.DOTALL)
            pattern = (r'\buse\s+' + re.escape(name) + r'::\s*(?:\{([^}]*)\}|'
                       r'([A-Za-z_]\w*(?:\s+as\s+[A-Za-z_]\w*)?))\s*;')
            for match in re.finditer(pattern, text):
                for item in (match[1].split(',') if match[1] is not None else [match[2]]):
                    parts = re.split(r'\s+as\s+', item.strip())
                    if (len(parts) <= 2 and parts[0] != 'self'
                            and all(re.fullmatch(r'[A-Za-z_]\w*', part) for part in parts)):
                        if parts[0] in owners.get(target, {}).get('public', set()):
                            links.append((parts[-1], target, parts[0]))
                        else:
                            unavailable = True
                    else:
                        unavailable = True
            text = re.sub(pattern, '', text)
            for member in re.findall(r'\b' + re.escape(name) + r'::\s*([A-Za-z_]\w*)', text):
                if member in owners.get(target, {}).get('public', set()):
                    links.append((name, target, member))
                elif member in owners.get(target, {}).get('kinds', {}):
                    unavailable = True
            for linked, alias in module_paths:
                if linked in config['rootFiles']:
                    dependencies.add(linked)
                owner = owners.get(linked)
                other = _parse(code[linked]) if linked in code and isinstance(code[linked], bytes) and len(code[linked]) <= scan.SIZE_LIMIT_BYTES else None
                if owner is None or other is None:
                    unavailable = True
                    continue
                groups = r'\buse\s+' + re.escape(alias) + r'::\s*\{([^}]*)\}\s*;'
                referenced = [(alias, member) for member in re.findall(
                    r'\b' + re.escape(alias) + r'::\s*([A-Za-z_]\w*)', re.sub(groups, '', text))]
                for group in re.findall(groups, text):
                    for item in group.split(','):
                        parts = re.split(r'\s+as\s+', item.strip())
                        if (len(parts) <= 2 and parts[0] != 'self'
                                and all(re.fullmatch(r'[A-Za-z_]\w*', part) for part in parts)):
                            referenced.append((parts[-1], parts[0]))
                        else:
                            unavailable = True
                for bound, member in referenced:
                    if re.search(r'\b' + re.escape(alias) + r'::\s*' + re.escape(member) + r'\s*!', text):
                        unavailable = True
                        continue
                    definitions = [item for item in other.definitions if item.name == member]
                    if not definitions:
                        continue
                    lines = [other.code[n - 1] for n in sorted(definitions[0].own) if other.code[n - 1]]
                    if any(re.match(r'#\s*\[\s*cfg(?:_attr)?\b', line) for line in lines):
                        unavailable = True
                        continue
                    declaration = next((line for line in lines if not line.startswith('#[')), '')
                    visible = (re.match(r'pub\s+(?!\()', declaration) or
                               re.match(r'pub\s*\(\s*(?:crate|super)\s*\)', declaration))
                    if visible:
                        links.append((bound, linked, member))
                    else:
                        unavailable = True
                if re.search(r'\b' + re.escape(alias) + r'::\s*\{', re.sub(groups, '', text)):
                    unavailable = True
            if re.search(r'\b' + re.escape(name) + r'::', re.sub(r'\b' + re.escape(name) + r'::\s*[A-Za-z_]\w*', '', text)):
                unavailable = True
            module_aliases = {name, *(alias for _, alias in module_paths)}
            known_nested = set()
            for bound, linked, member in links:
                if owners.get(linked, {}).get('kinds', {}).get(member) != 'class':
                    continue
                if bound in module_aliases:
                    prefix = re.escape(bound) + r'::\s*' + re.escape(member)
                else:
                    prefix = re.escape(bound)
                matches = list(re.finditer(r'\b' + prefix + r'::\s*([A-Za-z_]\w*)', text))
                if not matches:
                    continue
                candidates = {(p, n) for b, p, n in links if b == bound and (bound not in module_aliases or n == member)}
                shadowed = re.search(r'\b(?:type|struct|enum|trait)\s+' + re.escape(bound) + r'\b', text)
                shadowed = shadowed or (bound not in module_aliases and re.search(
                    r'\bmod\s+' + re.escape(bound) + r'\b', text))
                shadowed = shadowed or (bound == name and any(alias == name for _, alias in module_paths))
                variants = _enum_variants(code.get(linked), member) if len(candidates) == 1 and not shadowed else None
                for match in matches:
                    if variants is None or match[1] not in variants or re.match(r'\s*::', text[match.end():]):
                        unavailable = True
                    elif bound in module_aliases:
                        known_nested.add((bound, member, match[1]))
            for alias in module_aliases:
                for first, second in re.findall(r'\b' + re.escape(alias) + r'::\s*([A-Za-z_]\w*)\s*::\s*([A-Za-z_]\w*)', text):
                    if (alias, first, second) not in known_nested:
                        unavailable = True
        result[path] = (links, dependencies, unavailable, False)
    return result
