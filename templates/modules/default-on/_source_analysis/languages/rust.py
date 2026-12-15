# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Rust source reader: a table row for ``scan.py``.

It reads ``.rs`` files only when the project's configuration holds the ``rust`` plugin. A definition is a top-level
``fn``, ``struct``, ``enum``, ``union``, ``trait``, ``mod``, ``const``, ``static``, ``type``, ``macro_rules!`` or
``impl`` (with or without ``pub``). An ``impl`` block belongs to the type after ``for``, else the type after
``impl``, generics stripped (``impl<T> Trait for Vec<T>`` belongs to ``Vec``), so a guard on a type covers its
``impl`` blocks; an ``impl`` whose type cannot be read refuses the file. An ``impl`` block is a container: each
``fn`` in it is a member named ``Type.method``, and a guard on a method also covers its block's own lines. Methods
of the same name in two ``impl`` blocks share one name. A ``trait`` and an inline ``mod`` are one definition each.
The attribute lines above an item belong to it. Blocks are the braces. Comments are ``//`` and ``/* */`` (which
nest); strings are ``"`` (which may span lines) and the raw forms ``r"..."`` and ``r#"..."#``; a tick is a character
literal when one character or one escape sits between ticks and a lifetime mark otherwise. A file whose strings,
comments or brackets do not balance is refused. The header is the first ``//`` comment block, after any ``#!`` or
``#![...]`` line. A definition's ``Promises:`` block is the comment directly above it: ``//`` or ``///`` lines, or one
``/* */`` block; ``//!`` documents the enclosing item and is not read. Unrestricted ``pub`` items are public;
restricted and unmarked items are not. A method is public when it is unrestricted ``pub`` or belongs to an
``impl Trait for Type`` block.

Promises:
- The reader gives the core the facts ``scan.py`` describes; a refused file is opaque, never an error.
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


def _method_public(line, name, chain, before):
    """Rust's rule for a method of an ``impl`` block: public when unrestricted ``pub`` or in ``impl Trait for Type``."""
    return _public(line, name, '') or bool(re.search(r'\bfor\b(?!\s*<)', chain[-1][1].split('{')[0]))


_PUBLIC = r'(?:pub(?:\s*\([^)]*\))?\s+)?'
_NAME = r'(?P<name>\w+)'
FUNCTION_PATTERN = _PUBLIC + r'(?:(?:default|const|async|unsafe|safe)\s+)*(?:extern\s+(?:"[^"]*"\s+)?)?fn\s+' + _NAME
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.rs', comment='//', block=('/*', '*/'), nested=True, quotes='', multiline='"',
    literal=_character_literal, raw_open=_raw_string, word_prefixes='.:@$', word_suffix=re.compile(r'!(?!=)'),
    definition_name=_impl_name,
    starts=(
        (FUNCTION_PATTERN, 'function'),
        (_PUBLIC + r'(?:unsafe\s+)?(?:auto\s+)?(?:struct|enum|union|trait|mod|type)\s+' + _NAME, 'class'),
        (_PUBLIC + r'(?:const|static)\s+(?:mut\s+)?' + _NAME, 'function'),
        (r'macro_rules!\s*' + _NAME, 'function'),
        (r'(?:unsafe\s+)?impl\b', 'class'),
    ),
    leading=re.compile(r'#\['),
    skip=re.compile(r'#!\['), public=_public, doc=scan.SLASH_DOC,
    containers=(r'(?:unsafe\s+)?impl\b',), members=((FUNCTION_PATTERN, 'function'),), member_public=_method_public,
)

_parse = scan.table_parser(TABLE)
SOURCE_READER = scan.Reader(suffix=TABLE.suffix, parse=_parse, resolve=TABLE.resolve)
handles = SOURCE_READER.handles
module_name = scan.path_module_name
summarize = SOURCE_READER.summarize


def snapshot_inputs(paths, config):
    """Name the Cargo manifest for this plugin's package.

    Promises:
    - Return the package manifest path from the configured setup file, without opening it.
    """
    setup = config['plugins'][PLUGIN]['setup']
    return {posixpath.join(posixpath.dirname(setup), 'Cargo.toml')}


_IDENTIFIER = r'[A-Za-z_]\w*'
_STRING = re.compile(r"""(?:br|r|cr)(#*)".*?"\1|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\\n])'""", re.DOTALL)
_CFG = re.compile(r'#\s*\[\s*cfg(?:_attr)?\b')
_PATH = re.compile(r'#\s*\[\s*path\s*=\s*"([^"\n]+)"\s*\]')
_MODULE_OR_ATTRIBUTE = re.compile(
    rf'(?P<attribute>#\s*\[[^\[\]]*\])|{_PUBLIC}\bmod\s+(?P<alias>{_IDENTIFIER})\s*;')


def _bounded_parse(raw):
    return _parse(raw) if isinstance(raw, bytes) and len(raw) <= scan.SIZE_LIMIT_BYTES else None


def _module_paths(parsed, path, available):
    """Return string-masked text and each module declaration's alias, paths and conditional status."""
    text = '\n'.join(line or '' for line in parsed.code)
    masked = _STRING.sub(lambda match: re.sub(r'[^\n]', ' ', match[0]), text)
    declarations = []
    attributes_start, previous_end = None, 0
    for match in _MODULE_OR_ATTRIBUTE.finditer(masked):
        if masked[previous_end:match.start()].strip():
            attributes_start = None
        previous_end = match.end()
        if match['attribute'] is not None:
            if attributes_start is None:
                attributes_start = match.start()
            continue
        first = match.start() if attributes_start is None else attributes_start
        last = match.start()
        attributes_start = None
        alias = match['alias']
        references = _PATH.findall(text[first:last])
        if references:
            paths = tuple(scan.join_relative(reference, path) for reference in references)
        else:
            paths = tuple(target for reference in (alias + '.rs', alias + '/mod.rs')
                          if (target := scan.join_relative(reference, path)) in available)
        declarations.append((alias, paths, bool(_CFG.search(masked[first:last]))))
    return masked, declarations


def snapshot_sources(code, snapshot, config):
    """Name Rust root files to index for cross-file links.

    Promises:
    - Return only configured root files named by module declarations and present in the snapshot. Open no files.
    """
    roots = set(config['rootFiles']) & snapshot.keys()
    found = set()
    for path, raw in code.items():
        if path.endswith('.rs') and (parsed := _bounded_parse(raw)):
            _text, declarations = _module_paths(parsed, path, roots)
            for _alias, paths, _conditional in declarations:
                found.update(roots.intersection(paths))
    return found


def _enum_variants(raw, name):
    """Return source-proven variant names, or None when the enum cannot be read safely."""
    parsed = _bounded_parse(raw)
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


def _member_facts(parsed):
    """Read external visibility, test-local visibility and conditional status by member name."""
    members = {}
    for item in parsed.definitions:
        lines = [parsed.code[n - 1] for n in sorted(item.own) if parsed.code[n - 1]]
        declaration = next((line for line in lines if not line.startswith('#[')), '')
        local = item.public or bool(re.match(r'pub\s*\(\s*(?:crate|super)\s*\)', declaration))
        conditional = any(_CFG.match(line) for line in lines)
        external, nested, uncertain = members.get(item.name, (False, False, False))
        members[item.name] = (external or item.public, nested or local, uncertain or conditional)
    return members


def _module_links(text, alias, path, members, *, local=False, bindings=None):
    """Link named, grouped and qualified uses of one readable module."""
    prefix = rf'\b{re.escape(alias)}::\s*'
    scope = r'(?:(?:crate|self)::\s*)?' if bindings is not None and '::' not in alias else ''
    imports = re.compile(rf'\buse\s+{scope}{prefix}(?:\{{([^}}]*)\}}|({_IDENTIFIER}(?:\s+as\s+{_IDENTIFIER})?))\s*;')
    references, partial = [], False
    for match in imports.finditer(text):
        entries = match[1].rstrip().removesuffix(',').split(',') if match[1] is not None else [match[2]]
        for entry in entries:
            parts = re.split(r'\s+as\s+', entry.strip())
            if (len(parts) <= 2 and parts[0] != 'self'
                    and all(re.fullmatch(_IDENTIFIER, part) for part in parts)):
                references.append((parts[-1], parts[0], match.start()))
            else:
                partial = True
    remaining = imports.sub('', text)
    direct = re.compile(prefix + f'({_IDENTIFIER})')
    for match in direct.finditer(remaining):
        if re.match(r'\s*!', remaining[match.end():]):
            partial = True
        else:
            references.append((alias, match[1], None))
    partial |= bool(re.search(prefix, direct.sub('', remaining)))
    links = []
    for bound, member, offset in references:
        public, test_local, conditional = members.get(member, (False, False, False))
        visible = test_local if local else public
        if visible:
            links.append((bound, path, member))
            if bindings is not None:
                key = bound if offset is not None else alias + '::' + member
                bindings.setdefault(offset, {}).setdefault(key, set()).add((path, member))
        partial |= conditional or not visible
    return links, partial


def _nested_partial(text, links, module_aliases, code, owners):
    """Return whether an associated path is beyond the enum-variant rule."""
    known, bindings, partial = set(), {}, False
    for bound, linked, member in links:
        binding = (bound, member if bound in module_aliases else None)
        bindings.setdefault(binding, set()).add((linked, member))
    for (bound, qualified), candidates in bindings.items():
        prefix = re.escape(bound)
        if qualified is not None:
            prefix += r'::\s*' + re.escape(qualified)
        matches = list(re.finditer(rf'\b{prefix}::\s*({_IDENTIFIER}|\{{)', text))
        if not matches:
            continue
        shadowed = re.search(r'\b(?:type|struct|enum|trait)\s+' + re.escape(bound) + r'\b', text)
        shadowed = shadowed or (qualified is None and re.search(r'\bmod\s+' + re.escape(bound) + r'\b', text))
        variants = None
        if len(candidates) == 1 and not shadowed:
            (linked, member), = candidates
            if owners[linked]['kinds'].get(member) == 'class':
                variants = _enum_variants(code.get(linked), member)
        for match in matches:
            if variants is None or match[1] not in variants or re.match(r'\s*::', text[match.end():]):
                partial = True
            elif qualified is not None:
                known.add((bound, qualified, match[1]))
    for alias in module_aliases:
        prefix = r'\b' + re.escape(alias) + r'::\s*'
        for first, second in re.findall(rf'{prefix}({_IDENTIFIER})\s*::\s*({_IDENTIFIER})', text):
            partial |= (alias, first, second) not in known
    return partial


def _function_calls(parsed, text, bindings):
    """Scope each USE by its source offset, leaving qualified calls and file imports visible throughout."""
    functions = [item for item in parsed.definitions if item.kind == 'function']
    owners = {n: item.name for item in functions for n in item.own}
    imports = {None: bindings.pop(None, {})}
    start, line, depth = 0, 1, 0
    for offset in sorted(bindings):
        # A definition's digest spans trailing lines up to the next item.
        # A use after the closing brace belongs to the file, even on that same line.
        line += text.count('\n', start, offset)
        depth += text.count('{', start, offset) - text.count('}', start, offset)
        start = offset
        local = imports.setdefault(owners.get(line) if depth else None, {})
        for name, choices in bindings[offset].items():
            local.setdefault(name, set()).update(choices)
    lines = text.split('\n')
    calls = {}
    for item in functions:
        body = '\n'.join(lines[n - 1] for n in sorted(item.own)).partition('{')[2]
        for name in re.findall(r'(?<![\w.])(\w+(?:::\s*\w+)*)\s*\(', body):
            name = re.sub(r'\s+', '', name)
            bare = name.removeprefix('crate::').removeprefix('self::')
            targets = imports.get(item.name, {}).get(name, imports[None].get(name, imports[None].get(bare)))
            if targets:
                calls.setdefault(item.name, set()).update(targets)
    return calls


def complete_snapshot(code, modules, inputs, config, *, callers=None, source_calls=None):
    """Resolve Rust library and test-local imports from the supplied snapshot.

    Promises:
    - Link every eligible known owner of a named, grouped or qualified use, including source-proven enum variants.
    - Keep known links when an unsettled reference makes the answer partial.
    - Bind the manifest for every Rust test, including an unreadable test. Retain required input dependency paths.
    - Mark unreadable required inputs unavailable. Open no files and run no code.
    - Resolve file-local module links for explicitly supplied caller paths without requiring a test setup.
    - When requested, bind calls by function, including imports from siblings declared in the library root.
      Keep imports inside a function local and imports between functions visible across the file.
      Require the configured Cargo manifest.
    """
    setup = config.get('plugins', {}).get(PLUGIN, {}).get('setup')
    manifest = posixpath.join(posixpath.dirname(setup), 'Cargo.toml') if setup else 'Cargo.toml'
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
    except (TypeError, KeyError, AttributeError, ValueError, UnicodeDecodeError):
        name = target = None
    owners = {summary['path']: summary for summary in modules.values()}
    library_source = _bounded_parse(code.get(target)) if target in owners else None
    library_members = _member_facts(library_source) if library_source is not None else None
    library_unavailable = blob is None or library_members is None
    owner_members = {target: library_members}
    root_files = set(config.get('rootFiles', ()))
    library_modules = _module_paths(library_source, target, code)[1] if source_calls is not None and library_source else ()
    children = {path for _, candidates, _ in library_modules for path in candidates}
    result = {}
    for path, source in code.items():
        selected = path.startswith(config['testsPrefix']) if callers is None else path in callers
        if not selected or not path.endswith('.rs'):
            continue
        summary = owners.get(path)
        if callers is None and summary is not None and 'fileGuards' not in summary:
            continue
        manifest_required = callers is None or blob is not None or (source_calls is not None and setup is not None)
        dependencies = {manifest} if manifest_required else set()
        if library_members is None and target is not None:
            dependencies.add(target)
        parsed = _bounded_parse(source) if summary is not None else None
        if parsed is None:
            result[path] = ([], dependencies, True, False)
            continue
        text, declarations = _module_paths(parsed, path, code)
        if path in children:
            for alias, candidates, conditional in library_modules:
                for scope in ('crate::', 'super::'):
                    if scope + alias + '::' in text:
                        declarations.append((scope + alias, candidates, conditional))
        links, partial, module_aliases = [], bool(_CFG.search(text)), set()
        bindings = {} if source_calls is not None else None
        unavailable = manifest_required and library_unavailable
        if not library_unavailable:
            links, uncertain = _module_links(text, name, target, library_members, bindings=bindings)
            partial |= uncertain
            module_aliases.add(name)
        for alias, candidates, conditional in declarations:
            partial |= alias in module_aliases or len(candidates) > 1
            module_aliases.add(alias)
            if not candidates:
                partial |= conditional
                unavailable |= not conditional
            for linked in candidates:
                if linked in root_files and not conditional:
                    dependencies.add(linked)
                if linked not in owner_members:
                    other = _bounded_parse(code.get(linked)) if linked in owners else None
                    owner_members[linked] = _member_facts(other) if other is not None else None
                members = owner_members[linked]
                if members is None:
                    partial |= conditional
                    if not conditional:
                        unavailable = True
                        if linked is not None:
                            dependencies.add(linked)
                    continue
                found, uncertain = _module_links(text, alias, linked, members, local=True, bindings=bindings)
                links.extend(found)
                partial |= uncertain
                if found and linked in root_files:
                    dependencies.add(linked)
        links = sorted(set(links))
        partial |= _nested_partial(text, links, module_aliases, code, owners)
        if source_calls is not None:
            source_calls[path] = _function_calls(parsed, text, bindings)
        result[path] = (links, dependencies, unavailable, partial)
    return result


source_bindings = scan.source_bindings(complete_snapshot)
