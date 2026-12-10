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

Promises:
- The reader gives the core the facts ``languages/scan.py`` describes; a refused file is opaque, never an error.
"""

import re
import posixpath
import tomllib

from .. import scan

ROLE = 'code'
PLUGIN = 'rust'

_PUBLIC = r'(?:pub(?:\s*\([^)]*\))?\s+)?'
_NAME = r'(?P<name>\w+)'
TABLE = scan.Language(
    plugin=PLUGIN, suffix='.rs', comment='//', block=('/*', '*/'), nested=True, quotes='', multiline='"',
    tick="'", lifetime=True, raw='hash',
    starts=(
        (_PUBLIC + r'(?:(?:default|const|async|unsafe|safe)\s+)*(?:extern\s+(?:"[^"]*"\s+)?)?fn\s+' + _NAME,
         'function'),
        (_PUBLIC + r'(?:unsafe\s+)?(?:auto\s+)?(?:struct|enum|union|trait|mod|type)\s+' + _NAME, 'class'),
        (_PUBLIC + r'(?:const|static)\s+(?:mut\s+)?' + _NAME, 'function'),
        (r'macro_rules!\s*' + _NAME, 'function'),
        (r'(?:unsafe\s+)?impl\b', 'impl'),
    ),
    leading=re.compile(r'#\['),
    skip=re.compile(r'#!\['),
)

_parse = scan.table_parser(TABLE)
scan.Reader(plugin=PLUGIN, suffix=TABLE.suffix, parse=_parse).install(__name__)


def snapshot_inputs(paths, config):
    """Name the Cargo manifest for this plugin's package.

    Promises:
    - Return the package manifest path from the configured setup file, without opening it.
    """
    setup = config['plugins'][PLUGIN]['setup']
    return {posixpath.join(posixpath.dirname(setup), 'Cargo.toml')}


def complete_snapshot(code, modules, inputs, config):
    """Resolve simple library imports using only the supplied snapshot.

    Promises:
    - Link supported named or grouped imports to the manifest's local library file and member.
    - Register the manifest as a test dependency even when its input is absent or invalid.
    - Mark unavailable input or a missing library as unavailable; open no files and execute no code.
    """
    manifest = next(iter(snapshot_inputs((), config)))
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
    result = {}
    for summary in modules.values():
        path = summary['path']
        if not path.endswith('.rs') or 'fileGuards' not in summary:
            continue
        links = []
        parsed = _parse(code[path]) if isinstance(code.get(path), bytes) and len(code[path]) <= scan.SIZE_LIMIT_BYTES else None
        unavailable = blob is None or raw is None or name is None or target is None or parsed is None
        if not unavailable:
            text = '\n'.join(line for line in parsed.code if line)
            pattern = (r'\buse\s+' + re.escape(name) + r'::\s*(?:\{([^}]*)\}|'
                       r'([A-Za-z_]\w*(?:\s+as\s+[A-Za-z_]\w*)?))\s*;')
            for match in re.finditer(pattern, text):
                for item in (match[1].split(',') if match[1] is not None else [match[2]]):
                    parts = re.split(r'\s+as\s+', item.strip())
                    if (len(parts) <= 2 and parts[0] != 'self'
                            and all(re.fullmatch(r'[A-Za-z_]\w*', part) for part in parts)):
                        links.append((parts[-1], target, parts[0]))
                    else:
                        unavailable = True
            if re.search(r'\b' + re.escape(name) + r'::', re.sub(pattern, '', text)):
                unavailable = True
        result[path] = (links, (manifest,), unavailable)
    return result
