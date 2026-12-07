# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Name tests whose declared promises or test inputs changed.

  python test_graph.py init
  python test_graph.py select [BASE [HEAD]]
  python test_graph.py replay --commits FILE [--junit FILE]

BASE and HEAD are git revisions or ``WORKTREE``; the defaults are ``HEAD`` and
``WORKTREE``. ``select`` prints one test path per line; what no test guards,
the broad cases and the paths it did not analyze go to stderr. ``replay``
runs ``select`` on each commit in FILE (one revision per line) against its
parent, and prints the test files each commit added or edited: selected when
the commit's package change selects them (their own edit does not count), else
missed, marked new or edited. ``--junit`` adds the seconds the selected files took.

This module only parses source with ``ast``. It never imports or runs the
code it reads, runs git only as an argument list (``rev-parse``, ``ls-tree``,
``cat-file --batch``, ``ls-files``), writes no file, and uses only the standard library. Every project name it uses
(folders, markers, the re-export and dispatch modules) comes from the ``[tool.test_graph]`` table that
``load_config`` reads once per command: it opens only the ``pyproject.toml`` files from the tool's folder up to
the folder that holds ``.git``, each only if a regular non-link file of at most 64 KiB, and parses them with
``tomllib`` as data, never running them.

Promises:
- ``select`` reports the guarded test paths for a revision or working-tree change,
  with unguarded, fallback and unanalyzed paths separately. An invalid revision,
  missing or invalid table, or unexpected error exits 2 with no selected paths.
- Declared roots select tests only when Python or Markdown promises change
  or their declarations cannot be verified. Guards identify the promise owner.
- ``replay`` compares each revision with its first parent, counting only changes
  to source roots. It reports which added or edited tests that change reaches.
- The selector never runs the source, Git helpers configured by the repository,
  or a shell. Environment variables cannot redirect it to another repository.
- A revision supplies its own tracked files. In the working tree, tracked roots
  and root files use the committed list and compare complete file content. Linked
  roots or parents are not followed, a missing tracked file reads as deleted, and
  unsafe or unreadable paths are omitted or represented without opening them.
- ``select_tests`` follows exact imports, re-exports, explicit guards, callers
  and fixtures. A changed test body selects its own file.
- A parsed test guard-list edit selects that test alone; formatting that leaves
  the parsed declaration unchanged does not select it. A new test selects itself.
- A changed or lost source promise reaches its guards and direct callers.
  Implementation-only edits keep saved passes current. An unreadable
  declaration withholds credit from tests whose promises cannot be compared.
- Data changes select exact file guards and explicit listed-folder guards as well
  as the existing name and import routes. Root files match complete names and are
  always data. Broad notebook selection follows declared promises and folder data.
- A folder guard (a Guards entry ending in ``/``) selects its test for an edit to
  any file under the folder, in code roots and data alike; ``coverage`` gives the
  same token the same edges.
- Edits to existing regular Markdown select only declared file or ancestor-directory
  guards. Added, deleted, unreadable and nonregular paths retain the data rules.
- ``load_config`` returns the validated repository table, its hash and resolved
  names. Values use portable paths and consistent spelling. Package-free tables
  require a code root and empty package settings. The table stays within its
  checkout and the tool refuses a link for a configured root file.
- ``result_keys`` gives each test file the hashes of what it guards and uses, built from the
  selector's own guard rules; no hash depends on ``ast.dump``.
- ``read_revision`` reads one commit's tree as ``select`` does, or returns None.
- ``init`` appends a complete default table to the repository's ``pyproject.toml``
  with one atomic write, keeping the rest of the file's text. It refuses a link or
  non-file, an existing table, or a repository without a ``tests/`` folder or a
  Python package folder, and writes nothing then.
- An optional ``pythonpath`` table key names folders (relative, inside the root,
  no links) that tests import from; a ``src/`` layout uses ``["src"]``.
"""

import argparse
import ast
import configparser
import copy
import hashlib
import io
import json
import os
import re
import statistics
import stat
import subprocess
import sys
import tempfile
import tokenize
import tomllib
import warnings
import xml.etree.ElementTree
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from functools import cache, wraps
from pathlib import Path

if __package__:
    from . import test_graph_plugins
else:
    import test_graph_plugins

_SIZE_LIMIT_BYTES = 2 * 1024 * 1024
_MODULE_PROMISE_UNIT = '@__promises__'
_DEFINITION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_BLOCK_TYPES = (ast.stmt, ast.excepthandler, ast.match_case)
_OPAQUE_ERRORS = (
    SyntaxError,
    ValueError,
    UnicodeDecodeError,
    RecursionError,
    MemoryError,
)
_SOURCE_ANALYSIS = ContextVar('graph_source_analysis', default=None)


@contextmanager
def _reuse_source_analysis():
    """Share source facts across the nested analyses of a single command."""
    if _SOURCE_ANALYSIS.get() is not None:
        yield
        return
    token = _SOURCE_ANALYSIS.set({})
    try:
        yield
    finally:
        _SOURCE_ANALYSIS.reset(token)


def _source_fact(function):
    """Memoize a read-only source fact only inside an active analysis."""
    @wraps(function)
    def read(*args, **kwargs):
        analysis = _SOURCE_ANALYSIS.get()
        if analysis is None:
            return function(*args, **kwargs)
        cached = analysis.get(function)
        if cached is None:
            cached = analysis[function] = cache(function)
        return cached(*args, **kwargs)
    return read


@_source_fact
def _parsed_source(source):
    """Parse the exact bytes with the default module parser and keep its syntax refusal."""
    try:
        return ast.parse(source)
    except SyntaxError:
        return None


def _source_tree(source):
    """Return a shared read-only syntax tree or signal an opaque input."""
    tree = _parsed_source(source)
    if tree is None:
        raise SyntaxError('unparseable Python source')
    return tree


def _test_file_limit(root, name, *, default=None):
    """Read the shared pytest threshold as a literal without importing conftest."""
    try:
        source = (root / 'tests' / 'conftest.py').read_bytes()
    except FileNotFoundError:
        source = b''
    try:
        nodes = [node for node in ast.parse(source).body if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == name
                         for target in node.targets)]
        value = ast.literal_eval(nodes[0].value) if len(nodes) == 1 else None
    except (ValueError, SyntaxError) as error:
        raise ValueError('the configured test file limit could not be read') from error
    if not nodes and default is not None:
        return default
    if type(value) is not int or value < 1:
        raise ValueError('the configured test file limit could not be read')
    return value


def _normalize_newlines(rawBytes):
    """Return the source with CRLF and bare CR line endings turned into LF.

    Parameters
    ----------
    rawBytes : bytes
        The file as stored.

    Returns
    -------
    bytes
        The same source with LF line endings.
    """
    return rawBytes.replace(b'\r\n', b'\n').replace(b'\r', b'\n')


_CODING_LINE = re.compile(r'[ \t\f]*#.*?coding[:=][ \t]*[-\w.]+')
_TOKEN_ERRORS = (*_OPAQUE_ERRORS, tokenize.TokenError, LookupError)


@_source_fact
def _comment_free_lines(source):
    """Return a source file's lines with comments and blank lines removed, or None if it cannot be tokenized or parsed.

    ``source`` is newline-normalized bytes. The result has one entry per line of ``source.split(b'\\n')``: the
    decoded line with its comment cut (and trailing blanks removed from a line that had one), or None for a line
    that is blank after the cut and not inside a multi-line string. Comments are the ``tokenize`` comment tokens,
    cut from the decoded text (token columns count characters, not bytes); a comment inside an f-string's braces is
    kept. A line any string token spans, whatever its type (``STRING``, or on Python 3.12 and later
    ``FSTRING_START`` to ``FSTRING_END``), is kept whole. A shebang and a ``coding:`` comment in the first two
    lines stay. A file that is not UTF-8 gives None: the callers then use the file's Git blob id.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            _source_tree(source)
            encoding = tokenize.detect_encoding(io.BytesIO(source).readline)[0]
            if encoding not in ('utf-8', 'utf-8-sig'):
                raise ValueError('not UTF-8')
            lines = source.decode(encoding).split('\n')
            opened, held, cuts = [], set(), {}
            starting, ending = getattr(tokenize, 'FSTRING_START', None), getattr(tokenize, 'FSTRING_END', None)
            for token in tokenize.generate_tokens(io.StringIO('\n'.join(lines)).readline):
                if token.type == tokenize.COMMENT and not opened:
                    row, column = token.start
                    line = lines[row - 1]
                    if not (row == 1 and line.startswith('#!') or row <= 2 and _CODING_LINE.match(line)):
                        cuts[row] = column
                elif token.type == tokenize.STRING:
                    held.update(range(token.start[0], token.end[0] + 1))
                elif starting is not None and token.type == starting:
                    opened.append(token.start[0])
                elif ending is not None and token.type == ending:
                    held.update(range(opened.pop(), token.end[0] + 1))
            result = []
            for number, line in enumerate(lines, 1):
                if number in cuts:
                    line = line[:cuts[number]].rstrip()
                result.append(None if not line.strip() and number not in held else line)
    except _TOKEN_ERRORS:
        result = None
    return result


def _comment_free_text(source):
    """Return the text of ``_comment_free_lines`` joined by newlines, or None."""
    lines = _comment_free_lines(source)
    return None if lines is None else '\n'.join(line for line in lines if line is not None)


def _stable_hash(path, raw, blob):
    """Return the key value for a whole file: the hash of a Python file's source without comments and blank
    lines (``code:`` and 64 hex characters), else its Git blob id ``blob``.

    A file that is not ``.py``, was not read, or cannot be tokenized or parsed keeps its blob id, so an edit
    to a comment or a blank line changes the key of no Python file that parses.
    """
    if not (path.endswith('.py') and isinstance(raw, bytes) and len(raw) <= _SIZE_LIMIT_BYTES):
        return blob
    text = _comment_free_text(_normalize_newlines(raw))
    return blob if text is None else 'code:' + hashlib.sha256(text.encode('utf-8')).hexdigest()


def _doc_section(node, name):
    """Read a literal docstring section, or return None if its heading is absent."""
    lines = (ast.get_docstring(node) or '').splitlines()
    for start, line in enumerate(lines):
        if line.strip() == name + ':':
            break
    else:
        return None
    indent = len(line) - len(line.lstrip())
    for end in range(start + 1, len(lines)):
        text = lines[end].strip()
        if not text or not text[0].isalpha() or len(lines[end].lstrip()) + indent != len(lines[end]):
            continue
        if re.fullmatch(r'[\w][\w /-]*:', text):
            return lines[start + 1:end]
        if end + 1 < len(lines) and re.fullmatch(r' ' * indent + r'(?:-{3,}|={3,})\s*', lines[end + 1]):
            return lines[start + 1:end]
    return lines[start + 1:]


def _without_docstrings(node):
    """Copy the statement branches that change when leading docstrings are removed."""
    changes = {}
    for field, children in ast.iter_fields(node):
        if not isinstance(children, list) or not children or not isinstance(children[0], _BLOCK_TYPES):
            continue  # expressions never enclose function or class statements
        body = children
        if (field == 'body' and isinstance(node, (ast.Module, *_DEFINITION_TYPES))
                and ast.get_docstring(node, clean=False) is not None):
            body = children[1:]
        revised = [_without_docstrings(child) for child in body]
        if body is not children or any(new is not old for new, old in zip(revised, children)):
            changes[field] = revised
    if not changes:
        return node
    revised = copy.copy(node)
    vars(revised).update(changes)
    return revised


def _collect_definitions(nodes, prefix, found):
    """Append ``(qualified name, node)`` for each definition, in source order.

    Parameters
    ----------
    nodes : list of ast.AST
        Statements, or blocks that hold statements.
    prefix : str
        Qualified name of the enclosing definition, with a trailing dot.
    found : list
        Receives the pairs; it is also returned.

    Returns
    -------
    list
        The same list as ``found``.
    """
    for node in nodes:
        if isinstance(node, _DEFINITION_TYPES):
            qualName = prefix + node.name
            found.append((qualName, node))
            _collect_definitions(node.body, qualName + '.', found)
        else:
            children = [
                child for child in ast.iter_child_nodes(node)
                if isinstance(child, _BLOCK_TYPES)
            ]
            _collect_definitions(children, prefix, found)
    return found


def _definition_text(node):
    """Return the ``ast.dump`` text that stands for one definition.

    A class stands for its header and attributes only: its methods and
    nested classes are definitions of their own.

    Parameters
    ----------
    node : ast.FunctionDef, ast.AsyncFunctionDef or ast.ClassDef
        The definition.

    Returns
    -------
    str
        The dump text.
    """
    if isinstance(node, ast.ClassDef):
        header = copy.copy(node)
        header.body = [
            stmt for stmt in node.body
            if not isinstance(stmt, _DEFINITION_TYPES)
        ]
        node = header
    return ast.dump(node)


def _shallow_dump(node):
    """Return the ``ast.dump`` text of a statement without the blocks it holds."""
    shell = copy.copy(node)
    for field, value in ast.iter_fields(node):
        if isinstance(value, list) and value and all(isinstance(item, _BLOCK_TYPES) for item in value):
            setattr(shell, field, [])
    return ast.dump(shell)


def _label(node):
    """Return a short readable label for a table key or entry."""
    if isinstance(node, ast.Constant):
        return repr(node.value)[:60]
    if isinstance(node, (ast.Name, ast.Attribute)):
        return ast.unparse(node)[:60]
    return _code_key(ast.dump(node))[-8:]


def _code_key(text):
    """Return the unit key of a statement that binds no name."""
    digest = hashlib.sha1(text.encode('utf-8', 'surrogatepass'), usedforsecurity=False)
    return '@code:' + digest.hexdigest()[:12]


def _assigned(node):
    """Return the names a module-level assignment statement binds."""
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return [
        sub.id for target in targets for sub in ast.walk(target)
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store)
    ]


def _promise_texts(tree, definitions):
    """Return normalized promise text by declaration, including module promises."""
    sections = [(_MODULE_PROMISE_UNIT, tree)]
    sections.extend((name + _PROMISE_SUFFIX, node) for name, node in definitions)
    texts = {}
    for key, node in sections:
        block = _doc_section(node, 'Promises')
        if block is not None:
            texts.setdefault(key, []).append(' '.join(' '.join(block).split()))
    return texts


def _module_units(tree, docText):
    """Return ``{key: [text]}`` for the module code outside definitions.

    A unit is one bound name (``@NAME``), one entry of a module-level table
    (``@NAME[label]``), the module docstring when the file reads ``__doc__``
    (``@__doc__``), or one other statement (``@code:<digest>``, whose text is
    its own hash, so a changed statement is one deletion and one addition).
    """
    units = {}

    def add(key, text):
        units.setdefault(key, []).append(text)

    if docText is not None:
        add('@__doc__', docText)
    for node in _walk_statements(tree.body):
        if isinstance(node, _DEFINITION_TYPES):
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            where = f'{getattr(node, "level", 0)}:{getattr(node, "module", None)}:'
            for alias in node.names:
                bound = alias.asname or (alias.name if isinstance(node, ast.ImportFrom) else alias.name.split('.')[0])
                add('@' + bound, where + ast.dump(alias))
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            names = _assigned(node)
            value = getattr(node, 'value', None)
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if names:
                for name in names:
                    if name == 'pytest_plugins':
                        add('@' + name, ast.dump(node))
                    elif len(names) == 1 and isinstance(value, ast.Dict):
                        add('@' + name, 'Dict')
                        for key, item in zip(value.keys, value.values):
                            label = _label(key) if key is not None else '**' + _label(item)
                            add(f'@{name}[{label}]', ast.dump(item))
                    elif len(names) == 1 and isinstance(value, (ast.List, ast.Tuple, ast.Set)):
                        add('@' + name, type(value).__name__)
                        for item in value.elts:
                            add(f'@{name}[{_label(item)}]', '')
                    else:
                        add('@' + name, ast.dump(node))
            elif all(isinstance(t, ast.Subscript) and isinstance(t.value, ast.Name) for t in targets):
                for target in targets:
                    add(f'@{target.value.id}[{_label(target.slice)}]', ast.dump(value))
            else:
                text = _shallow_dump(node)
                add(_code_key(text), text)
        elif isinstance(node, ast.Pass) or (
            isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        ):
            continue
        else:
            text = _shallow_dump(node)
            add(_code_key(text), text)
    return units


@_source_fact
def _module_definitions(rawBytes, *, promises):
    """Return whether a file is opaque, and a digest for each definition in it.

    A file is opaque if it is over the size limit, or if reading, parsing or
    dumping it raises one of the errors in ``_OPAQUE_ERRORS``. An opaque file
    has no digests; the caller reports it, and nothing raises.

    Parameters
    ----------
    rawBytes : bytes or None
        The file as stored, or None if the file is absent on this side.

    Returns
    -------
    tuple of (bool, dict)
        ``(opaque, {qualified name: digest})``. Repeated names (a property
        setter, an overload, a conditional definition) share one digest that
        covers all their bodies in order.
    """
    if rawBytes is None:
        return False, {}
    if len(rawBytes) > _SIZE_LIMIT_BYTES:
        return True, {}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = _source_tree(_normalize_newlines(rawBytes))
            docText = ast.get_docstring(tree, clean=False) if b'__doc__' in rawBytes else None
            texts = _promise_texts(tree, _collect_definitions(tree.body, '', [])) if promises else {}
            tree = _without_docstrings(tree)
            ast.dump(tree)
            for qualName, node in _collect_definitions(tree.body, '', []):
                texts.setdefault(qualName, []).append(_definition_text(node))
            for key, parts in _module_units(tree, docText).items():
                texts.setdefault(key, []).extend(parts)
    except _OPAQUE_ERRORS:
        return True, {}
    digests = {
        qualName: hashlib.sha256('\n'.join(parts).encode('utf-8', 'surrogatepass')).hexdigest()
        for qualName, parts in texts.items()
    }
    return False, digests


@_source_fact
def _block_digests(rawBytes):
    """Return ``{unit key: SHA-256}`` for each promise block of a source file, read from its text alone.

    The unit keys are the selector's (``@__promises__`` for the module block,
    ``<qualified name>#promises`` for a definition) and each digest is the
    selector's: the SHA-256 of the unit's promise texts joined by a newline.
    No ``ast.dump`` text goes into a digest. A file that is absent, over the
    size limit or cannot be parsed has none.
    """
    if rawBytes is None or len(rawBytes) > _SIZE_LIMIT_BYTES:
        return {}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = _source_tree(_normalize_newlines(rawBytes))
            texts = _promise_texts(tree, _collect_definitions(tree.body, '', []))
    except _OPAQUE_ERRORS:
        return {}
    return {
        unit: hashlib.sha256('\n'.join(parts).encode('utf-8', 'surrogatepass')).hexdigest()
        for unit, parts in texts.items()
    }


def _changed_definitions(oldTree, newTree, config):
    """Report which definitions differ between two trees.

    Parameters
    ----------
    oldTree : dict
        ``{module path: bytes}`` for the older version.
    newTree : dict
        ``{module path: bytes}`` for the newer version.

    Returns
    -------
    dict
        ``{'definitions': [(path, qualified name, status)], 'opaque': [path]}``.
        Status is ``'added'``, ``'deleted'`` or ``'changed'``; a rename shows as
        a deletion and an addition. ``'opaque'`` lists each changed module that
        is opaque on either side.
    """
    definitions = []
    opaque = []
    for path in sorted(set(oldTree) | set(newTree)):
        oldBytes = oldTree.get(path)
        newBytes = newTree.get(path)
        if oldBytes == newBytes:
            continue
        promises = not _is_test_file(path, config)
        oldOpaque, oldDigests = _module_definitions(oldBytes, promises=promises)
        newOpaque, newDigests = _module_definitions(newBytes, promises=promises)
        if oldOpaque or newOpaque:
            opaque.append(path)
        for qualName in sorted(set(oldDigests) | set(newDigests)):
            if qualName not in newDigests:
                definitions.append((path, qualName, 'deleted'))
            elif qualName not in oldDigests:
                definitions.append((path, qualName, 'added'))
            elif oldDigests[qualName] != newDigests[qualName]:
                definitions.append((path, qualName, 'changed'))
    return {'definitions': definitions, 'opaque': opaque}


# ---------------------------------------------------------------------------
# Reading the two sides
# ---------------------------------------------------------------------------

# The folders the selector reads come from the configuration table (``load_config``): ``config['kinds']``
# maps each root prefix (ending in ``/``, compared with ``startswith``) to a kind that says how a ``.py``
# file is read and which data rules apply: ``walked`` (code; files come from a walk), ``code`` (code; files
# come from git's list of tracked files), ``plain`` (tracked Python source and file data) and
# ``listed`` (an id only; rules 1 and 2).
_HEX40 = r'[0-9a-f]{40}'
_PROMISE_NAME = r'`{1,2}([A-Za-z_][\w.]*)(?:\([^`]*\))?`{1,2}'
_GUARD_NAME = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'
_PROMISE_SUFFIX = '#promises'
_WORKTREE = 'WORKTREE'
_LISTING_CALLS = ('glob', 'rglob', 'iterdir', 'listdir', 'walk', 'scandir')
_UNREADABLE_ID = hashlib.sha1(b'unreadable', usedforsecurity=False).hexdigest()
_MARKDOWN_FILE = b'md-file:'
_MARKDOWN_OTHER = b'md-other:'
_TRACKED_MARKDOWN = b'\0regular Markdown '
_RESERVED_NAMES = frozenset(
    ['CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$']
    + [f'{name}{digit}' for name in ('COM', 'LPT') for digit in '0123456789¹²³']
)


def _kind(path, config):
    """Return the kind of the root a path is under (see ``config['kinds']``), or None.

    A path under one of the table's ``unread_folders``, or named in its ``unread_files``, has no kind: the
    graph does not read it.
    """
    if path in config['rootFiles']:
        return 'root_file'
    if path.startswith(config.get('unread', ())) or path in config.get('unreadFiles', ()):
        return None
    for prefix, kind in config['kinds'].items():
        if path.startswith(prefix):
            return kind
    return None


def _is_code_path(path, config):
    """Return True for Python source in a walked or tracked code tree."""
    return path.endswith('.py') and _kind(path, config) in ('walked', 'code', 'plain', 'declared')


def _is_declared_source(path, config):
    """Identify tracked source whose declaration is compared by the selector."""
    return _is_declared_markdown(path, config) or (_is_code_path(path, config) and _kind(path, config) == 'declared')


def _is_declaration_document(path, config):
    """Identify readable document promise owners for coverage inspection."""
    return path.lower().endswith(('.md', '.ipynb')) and _is_data(path, config)


def _read_document(raw, *, notebook):
    """Read a promise comment and distinguish an absent declaration from a refusal."""
    if raw is None or len(raw) > _SIZE_LIMIT_BYTES or b'\0' in raw:
        raise ValueError('unreadable document')
    source = raw.decode('utf-8')
    if notebook:
        document = json.loads(source)
        cells = document.get('cells') if isinstance(document, dict) else None
        if not isinstance(cells, list) or any(not isinstance(cell, dict) for cell in cells):
            raise ValueError('invalid notebook cells')
        cell = next((cell for cell in cells if cell.get('cell_type') == 'markdown'), None)
        if cell is None:
            return None
        source = cell.get('source')
        if isinstance(source, list) and all(isinstance(line, str) for line in source):
            source = ''.join(source)
        if not isinstance(source, str) or '\0' in source:
            raise ValueError('invalid notebook source')
    starts = list(re.finditer(r'<!--\s*promises\s*:', source, re.IGNORECASE))
    if not starts:
        return None
    block, stop, _ = source[starts[0].end():].partition('-->')
    if not stop or len(starts) != 1 or not block.strip():
        raise ValueError('invalid promise block')
    return (' '.join(block.split()),)


def _declared_input(path, raw, blobId):
    """Turn unverifiable input into a marker while retaining its recorded digest."""
    if len(raw) <= _SIZE_LIMIT_BYTES and b'\0' not in raw:
        try:
            if path.endswith('.py'):
                raw.decode('utf-8')
                tree = _source_tree(_normalize_newlines(raw))
                definitions = _collect_definitions(tree.body, '', [])
                if not all(all(parts) for parts in _promise_texts(tree, definitions).values()):
                    raise ValueError('empty Python promise declaration')
            else:
                _read_document(raw, notebook=path.endswith('.ipynb'))
            return raw
        except _OPAQUE_ERRORS:
            pass
    return b'\0unverified ' + blobId.encode('ascii')


def _refused_source(content):
    """Separate read refusals from regular source when both listings have its blob ID."""
    return content is not None and content.startswith(b'\0')


def _is_declared_markdown(path, config):
    """Return whether this tracked Markdown file owns selector declarations."""
    return path.lower().endswith('.md') and _kind(path, config) == 'declared'


def _source_plugin(path, config):
    settings = config.get('plugins')
    if settings and _kind(path, config) is not None:
        return test_graph_plugins.source_plugin(path, settings)
    return None


def _has_source_bytes(path, config):
    """Return whether comparison needs bytes alongside the unchanged snapshot ID."""
    return _is_code_path(path, config) or _is_declared_markdown(path, config) or _source_plugin(path, config) is not None


def _source_blob_id(path, value, config):
    """Resolve plain and typed IDs without treating an unreadable Markdown file as source."""
    if _has_source_bytes(path, config) and not value.startswith('md-other:'):
        return value.removeprefix('md-file:')
    return None


def test_plugin(path, config):
    """Name the plugin that owns a test path under the validated test scope."""
    return test_graph_plugins.test_plugin(path, config['testsPrefix'], config.get('plugins', {}))


def _is_test_file(path, config):
    return test_plugin(path, config) is not None


def _is_conftest(path, config):
    """Return True for a ``conftest.py`` under the tests root."""
    return path.startswith(config['testsPrefix']) and path.rsplit('/', 1)[-1] == 'conftest.py'


def _is_data(path, config):
    """Return True for a file a root holds that is never parsed.

    A non-``.py`` file under a code root, and every file under any other root.
    """
    return _kind(path, config) is not None and not _is_code_path(path, config)


_GIT_LOCATION_VARIABLES = (
    'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_COMMON_DIR',
)


def _run_git(root, args, stdin=None, *, local=False):
    """Run one git command as an argument list, with no shell.

    The variables that tell git where a repository is are removed, so that
    ``-C root`` alone decides which repository is read. With ``local`` true,
    git also may not fetch missing objects, use a transport or honor replace
    refs.
    """
    env = {k: v for k, v in os.environ.items() if k not in _GIT_LOCATION_VARIABLES}
    if local:
        env.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', GIT_NO_REPLACE_OBJECTS='1')
    return subprocess.run(
        ['git', '-C', str(root), *args],
        input=stdin, capture_output=True, check=False, shell=False, env=env,
    )


def _verify_revision(root, rev, *, local=False):
    """Return the full commit id of a revision, or None if it is refused.

    A revision that is empty, starts with ``-`` or does not verify is refused.
    ``local`` is passed to ``_run_git``.
    """
    if not rev or rev.startswith('-'):
        return None
    try:
        result = _run_git(
            root,
            ['rev-parse', '--verify', '--quiet', '--end-of-options', rev + '^{commit}'],
            local=local,
        )
    except (OSError, ValueError):
        return None
    sha = result.stdout.decode('ascii', 'replace').strip()
    if result.returncode != 0 or not re.fullmatch(_HEX40, sha):
        return None
    return sha


def _read_blobs(root, listIds, *, local=False):
    """Return ``{blob id: bytes}`` from one ``git cat-file --batch`` call.

    Only 40-hex ids taken from ``ls-tree`` are fed to git. A blob git cannot
    return reads as a null-byte stand-in, which is opaque.
    """
    ids = sorted(set(listIds))
    if not ids:
        return {}
    result = _run_git(root, ['cat-file', '--batch'], stdin=('\n'.join(ids) + '\n').encode('ascii'), local=local)
    if result.returncode != 0:
        raise RuntimeError('git cat-file failed')
    data = result.stdout
    blobs = {}
    pos = 0
    for blobId in ids:
        eol = data.find(b'\n', pos)
        if eol < 0:
            raise RuntimeError('unreadable git cat-file output')
        header = data[pos:eol].split()
        if len(header) == 3 and header[0] == blobId.encode('ascii') and header[1] == b'blob':
            size = int(header[2])
            blobs[blobId] = data[eol + 1:eol + 1 + size]
            pos = eol + 1 + size + 1
        else:
            blobs[blobId] = b'\0missing ' + blobId.encode('ascii')
            pos = eol + 1
    return blobs



def _read_local_blob(root, blobId):
    """Read at most one bounded, exact local Git blob without lazy fetch."""
    if root is None or not re.fullmatch(_HEX40, blobId):
        return None
    env = {key: value for key, value in os.environ.items() if key not in _GIT_LOCATION_VARIABLES}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='', GIT_NO_REPLACE_OBJECTS='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    requested = blobId.encode('ascii')
    try:
        with subprocess.Popen(
            ['git', '-C', str(root), 'cat-file', '--batch'], env=env, shell=False,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ) as process:
            def refuse():
                try:
                    process.kill()
                except OSError:
                    pass
                process.wait()
                return None

            process.stdin.write(requested + b'\n')
            process.stdin.close()
            header = process.stdout.readline(128).split()
            if len(header) != 3 or header[:2] != [requested, b'blob'] or not header[2].isdigit():
                return refuse()
            size = int(header[2])
            if size > _SIZE_LIMIT_BYTES:
                return refuse()
            framed = process.stdout.read(size + 1)
            if len(framed) != size + 1 or framed[-1:] != b'\n':
                return refuse()
            data = framed[:-1]
            digest = _blob_digest(size)
            digest.update(data)
            return data if digest.hexdigest() == blobId and process.wait() == 0 else None
    except (OSError, ValueError):
        return None


def _list_revision(root, sha, *, exact=False, local=False):
    """Return ``{path: (blob id, content or None)}`` for the blobs of a commit.

    Content is None until it is read. A git symlink, or an entry whose mode is
    not 100644 or 100755, is never read: its content is a null-byte stand-in,
    which is opaque.
    """
    args = ['--no-replace-objects'] if exact else []
    result = _run_git(root, [*args, 'ls-tree', '-r', '-z', '--full-tree', sha], local=local)
    if result.returncode != 0:
        raise RuntimeError('git ls-tree failed')
    entries = {}
    for record in result.stdout.split(b'\0'):
        if not record:
            continue
        meta, _, rawPath = record.partition(b'\t')
        fields = meta.split()
        if len(fields) != 3 or fields[1] != b'blob':
            continue
        blobId = fields[2].decode('ascii', 'replace')
        if not re.fullmatch(_HEX40, blobId):
            continue
        path = rawPath.decode('utf-8', 'surrogateescape')
        content = None
        if fields[0] == b'120000':
            content = b'\0symlink ' + fields[2]
        elif fields[0] not in (b'100644', b'100755'):
            content = b'\0mode ' + fields[0]  # not a mode git gives a file: opaque, never opened
        entries[path] = (blobId, content)
    return entries


def _blob_digest(size):
    """Return a SHA-1 started with the header git puts before a blob of ``size`` bytes."""
    return hashlib.sha1(b'blob %d\0' % size, usedforsecurity=False)


def _data_blob_id(pathFile):
    """Return the id git would give a data file's content, read in chunks.

    A file that cannot be read gets a fixed stand-in id: it then differs from
    any committed blob and over-selects, never under-selects.
    """
    try:
        size = pathFile.stat().st_size
        digest = _blob_digest(size)
        with pathFile.open('rb') as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b''):
                digest.update(chunk)
        return digest.hexdigest()
    except (OSError, MemoryError):
        return _UNREADABLE_ID


def _read_tracked(root, path, readSource, checked=None, *, reportRefusal=False):
    """Return ``(blob id, content or None)`` for a tracked file, or None if it is not a regular file here.

    ``path`` has passed the name checks of ``_list_tracked``. No part of the
    path from ``root`` is a symlink or junction, and the leaf is a regular file
    by ``lstat``, else None (a missing file, a folder, a device and a FIFO read
    as deleted). The file is opened once, and the handle must be the file
    ``lstat`` saw. Its id is the id git gives its content, hashed in full in
    1 MiB chunks from that handle, with no size cap. For watched source
    (``readSource``) the first ``_SIZE_LIMIT_BYTES`` + 1 bytes are also
    kept: more than that is opaque. A file that cannot be read gets the fixed
    unreadable id, and for a code ``.py`` a null-byte stand-in (opaque, as in the walk).
    ``checked`` (``{path: is a link}``) lets one read check each folder once.
    """
    unreadable = (_UNREADABLE_ID, b'\0unreadable' if readSource else None)
    checked = {} if checked is None else checked
    pathFile = root
    try:
        for part in path.split('/'):
            pathFile = pathFile / part
            if pathFile not in checked:
                checked[pathFile] = pathFile.is_symlink() or pathFile.is_junction()
            if checked[pathFile]:
                return unreadable if reportRefusal else None
    except OSError:  # a name over the file system's limit, in a folder that exists
        return unreadable
    try:
        before = os.lstat(pathFile)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        return unreadable
    if not stat.S_ISREG(before.st_mode):
        return unreadable if reportRefusal else None
    try:
        with pathFile.open('rb') as handle:
            after = os.fstat(handle.fileno())
            if (after.st_dev, after.st_ino) != (before.st_dev, before.st_ino):
                return unreadable
            digest = _blob_digest(after.st_size)
            content = handle.read(_SIZE_LIMIT_BYTES + 1) if readSource else b''
            digest.update(content)
            for chunk in iter(lambda: handle.read(1 << 20), b''):
                digest.update(chunk)
    except (OSError, MemoryError):
        return unreadable
    return digest.hexdigest(), content if readSource else None


def _list_tracked(root, config, err, *, declarations=False):
    """Return ``{path: (blob id, content or None)}`` for the tracked files of the roots that are not walked.

    ``HEAD`` is resolved once and only that id is listed, so untracked and
    ignored files are never seen, and a new file is unseen until committed. If
    ``HEAD`` does not verify nothing is listed and ``err`` says so. A listed
    path is opened in the working tree only if its mode is 100644 or 100755,
    it is printable and encodes to UTF-8, and no ``/``-part is empty, ``.`` or
    ``..``, holds a backslash or one of ``: * ? " < > |``, ends in a dot or a
    space, or is a reserved device name (the list is fixed, on every
    platform). A symlink is never opened: its id is its ``HEAD`` blob id. Any
    other refused path gets an id made from its ``HEAD`` blob id (a committed change to it is seen), is never opened and is named on
    ``err``. A tracked file that is gone, or not a regular file, is left out
    and reads as deleted.
    """
    sha = _verify_revision(root, 'HEAD')
    if sha is None:
        print('tracked roots not listed: HEAD is not a commit here', file=err)
        return {}
    entries = {}
    refused = []
    checked = {}
    for path, (blobId, content) in _list_revision(root, sha).items():
        kind = _kind(path, config)
        if (kind is None or kind == 'walked' and _source_plugin(path, config) is None
                or kind == 'root_file' and content is not None):
            continue
        readDocument = declarations and _is_declaration_document(path, config)
        readSource = _has_source_bytes(path, config) or readDocument
        if content is not None and content.startswith(b'\0symlink '):
            entries[path] = (blobId, content if readSource or path.lower().endswith('.md') else None)
            continue
        try:
            path.encode('utf-8')
            valid = content is None and path.isprintable() and all(
                part not in ('', '.', '..') and not set(part) & set('\\:*?"<>|')
                and not part.endswith(('.', ' ')) and part.split('.', 1)[0].rstrip(' ').upper() not in _RESERVED_NAMES
                for part in path.split('/')
            )
        except UnicodeEncodeError:
            valid = False
        if not valid:
            refused.append(path)
            refusedId = hashlib.sha1(b'refused path ' + blobId.encode('ascii'), usedforsecurity=False).hexdigest()
            entries[path] = (refusedId, b'\0refused path' if readSource or path.lower().endswith('.md') else None)
            continue
        found = _read_tracked(root, path, readSource, checked,
                              reportRefusal=readDocument or _is_declared_source(path, config))
        if found is not None:
            oid, payload = found
            if path.lower().endswith('.md') and payload is not None and oid != _UNREADABLE_ID:
                found = (oid, _TRACKED_MARKDOWN + payload)
            entries[path] = found
    for path in sorted(refused):
        print(f'refused tracked path, not opened: {_safe(path)}', file=err)
    return entries


def _list_worktree(root, config, err=None, *, declarations=False):
    """Return ``{path: (blob id, content)}`` for the files of every root.

    Under the walked roots a ``.py`` file is read; any other file (a data file)
    gets the blob id of its content and no content. The walk does not descend
    into or read any symlink or junction, the root folders themselves
    included, skips ``__pycache__`` folders and untracked paths ignored by Git,
    and lists only regular files. The other roots are listed from ``HEAD``'s
    tracked files (``_list_tracked``), never mixed with the walk.
    """
    walked = [prefix.rstrip('/') for prefix, kind in config['kinds'].items() if kind == 'walked']
    listed = _run_git(root, ['-c', 'core.fsmonitor=false', '--literal-pathspecs', 'ls-files',
                            '--others', '--ignored', '--exclude-standard', '--directory', '-z',
                            '--', *walked], local=True)
    if listed.returncode != 0:
        raise ValueError('could not list Git-ignored paths under the walked roots')
    ignored = set(os.fsdecode(listed.stdout).split('\0'))
    entries = {}
    checked = {}
    for rootName in walked:
        if rootName + '/' in ignored:
            continue
        pathTop = root
        usable = True
        for part in rootName.split('/'):
            pathTop = pathTop / part
            if pathTop.is_symlink() or pathTop.is_junction() or not pathTop.is_dir():
                usable = False
                break
        stack = [pathTop] if usable else []
        while stack:
            pathFolder = stack.pop()
            try:
                children = sorted(pathFolder.iterdir())
            except OSError:
                continue
            for pathChild in children:
                relative = pathChild.relative_to(root).as_posix()
                if relative in ignored or relative + '/' in ignored:
                    continue
                if pathChild.is_symlink() or pathChild.is_junction():
                    continue
                if pathChild.is_dir():
                    if pathChild.name != '__pycache__':
                        stack.append(pathChild)
                elif _source_plugin(relative, config) is not None:
                    # Read plugin source through the tracked listing, even under walked roots.
                    continue
                elif pathChild.is_file() and pathChild.suffix != '.py':
                    if pathChild.suffix.lower() == '.md' or declarations and pathChild.suffix == '.ipynb':
                        found = _read_tracked(root, relative, declarations, checked,
                                              reportRefusal=declarations)
                        if found is not None:
                            oid, payload = found
                            if payload is not None and pathChild.suffix.lower() == '.md' and oid != _UNREADABLE_ID:
                                found = (oid, _TRACKED_MARKDOWN + payload)
                            entries[relative] = found
                    else:
                        entries[relative] = (_data_blob_id(pathChild), None)
                elif pathChild.is_file():
                    try:
                        data = pathChild.read_bytes()
                    except (OSError, MemoryError):
                        data = b'\0unreadable'
                    # The id git would give a blob with this content.
                    digest = _blob_digest(len(data))
                    digest.update(data)
                    entries[relative] = (digest.hexdigest(), data)
    entries.update(_list_tracked(root, config, sys.stderr if err is None else err,
                                 declarations=declarations))
    return entries


def _data_value(path, blobId, content):
    """Keep Markdown file type beside its blob id for later comparisons."""
    raw = blobId.encode('ascii')
    if not path.lower().endswith('.md'):
        return raw
    regular = content is None or content.startswith(_TRACKED_MARKDOWN)
    prefix = _MARKDOWN_FILE if regular and blobId != _UNREADABLE_ID else _MARKDOWN_OTHER
    return prefix + raw


def read_worktree(root, config, err=None):
    """Return ``(tree, ids)`` for the working tree under every root of ``config``.

    ``tree`` is ``{path: bytes}`` as ``select_tests`` takes it: the content of
    each watched source file, and the blob ID of other files. The ID mapping
    preserves Markdown file type alongside its Git blob ID.
    It reads only. The walked roots come from ``_list_worktree``'s walk, which
    never follows a symlink or junction; the others from ``HEAD``'s tracked
    files, opened only after the checks in ``_list_tracked``. ``err`` (default
    stderr) gets the names of refused paths.

    Promises:
    - Under walked roots, omit untracked Git-ignored paths from the returned
      tree and IDs. Include tracked files even when an ignore pattern matches.
    """
    entries = _list_worktree(root, config, err)
    tree, ids = {}, {}
    for path, (blobId, content) in entries.items():
        if _is_code_path(path, config):
            tree[path] = _declared_input(path, content, blobId) if _is_declared_source(path, config) else content
            ids[path] = blobId
            continue
        value = _data_value(path, blobId, content)
        ids[path] = value.decode('ascii')
        if _is_declared_markdown(path, config):
            tree[path] = _declared_input(path, content.removeprefix(_TRACKED_MARKDOWN), blobId)
        elif _source_plugin(path, config) is not None:
            tree[path] = content if content is not None else b'\0unverified ' + value
        else:
            tree[path] = value
    return tree, ids


def _build_trees(root, baseEntries, headEntries, worktreeUsed, config, *, local=False):
    """Return ``(oldTree, newTree)`` as ``{path: bytes}`` from two listings.

    Every ``.py`` file of a code root (see ``config['kinds']``) is read on the HEAD side;
    on the BASE side only a file that differs from HEAD is read, and an equal
    file reuses the HEAD bytes. Any other path (a data file or a path outside
    every root) is never read from git: its blob
    id stands in for its content, and a path outside every root is left out
    when a side is ``WORKTREE``, which is not read there.
    """
    def load_source(path, blobId, content, blobs):
        if content is None:
            if _kind(path, config) in ('plain', 'declared') or _source_plugin(path, config) is not None:
                recovered = _read_local_blob(root, blobId)
                content = recovered if recovered is not None else b'\0missing ' + blobId.encode('ascii')
            else:
                content = blobs[blobId]
        if _is_declared_source(path, config):
            return _declared_input(path, content.removeprefix(_TRACKED_MARKDOWN), blobId)
        return content

    needHead = [
        entry[0] for path, entry in headEntries.items()
        if _has_source_bytes(path, config) and _kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and _source_plugin(path, config) is None
    ]
    blobs = _read_blobs(root, needHead, local=local)
    newTree = {}
    for path, (blobId, content) in headEntries.items():
        if path in config['rootFiles'] and _refused_source(content) and not content.startswith(_TRACKED_MARKDOWN):
            continue
        if _has_source_bytes(path, config):
            newTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or _is_data(path, config):
            newTree[path] = _data_value(path, blobId, content)
    needBase = [
        entry[0] for path, entry in baseEntries.items()
        if _has_source_bytes(path, config) and _kind(path, config) not in ('plain', 'declared') and entry[1] is None
        and _source_plugin(path, config) is None
        and (path not in headEntries or headEntries[path][0] != entry[0])
    ]
    blobs = _read_blobs(root, needBase, local=local)
    oldTree = {}
    for path, (blobId, content) in baseEntries.items():
        if path in config['rootFiles'] and _refused_source(content) and not content.startswith(_TRACKED_MARKDOWN):
            continue
        if _has_source_bytes(path, config):
            same_blob = path in headEntries and headEntries[path][0] == blobId
            same_type = not _is_declared_markdown(path, config) or (
                same_blob and _data_value(path, blobId, content) == _data_value(path, *headEntries[path]))
            if same_blob and same_type:
                oldTree[path] = newTree[path]
            else:
                oldTree[path] = load_source(path, blobId, content, blobs)
        elif not worktreeUsed or _is_data(path, config):
            oldTree[path] = _data_value(path, blobId, content)
    return oldTree, newTree


# ---------------------------------------------------------------------------
# The guard map
# ---------------------------------------------------------------------------


def _dotted_name(path, config):
    """Return the dotted module name of a ``.py`` path; the package folder is named by its import name."""
    parts = path[:-3].split('/')
    if config['packagePrefix'] and path.startswith(config['packagePrefix']):
        parts[0] = config['packageName']
    for entry in config.get('pythonpath', ()):
        if path.startswith(entry + '/'):
            parts = parts[entry.count('/') + 1:]
            break
    if parts[-1] == '__init__':
        parts.pop()
    return '.'.join(parts)


def _is_dunder(name):
    """Return True for a name such as ``__init__``."""
    return name.startswith('__') and name.endswith('__')


def _is_public(qualName):
    """Return True if no part of a qualified name is private."""
    return all(
        not part.startswith('_') or _is_dunder(part)
        for part in qualName.split('.')
    )


def _walk_statements(body):
    """Yield every statement outside the bodies of functions and classes."""
    stack = list(body)
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, _DEFINITION_TYPES):
            stack.extend(
                child for child in ast.iter_child_nodes(node)
                if isinstance(child, _BLOCK_TYPES)
            )


def _import_bindings(nodes, listPackage):
    """Return ``[(bound name, dotted module, member or None)]`` for import statements.

    ``member`` is None when the bound name is a module.
    """
    found = []
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    found.append((alias.asname, alias.name, None))
                else:
                    head = alias.name.split('.')[0]
                    found.append((head, head, None))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                base = node.module
            elif node.level - 1 > len(listPackage):
                continue  # a relative import that climbs out of the package
            else:
                parts = listPackage[:len(listPackage) - (node.level - 1)]
                base = '.'.join(parts + (node.module.split('.') if node.module else [])) or None
            if base is None:
                continue
            for alias in node.names:
                if alias.name != '*':
                    found.append((alias.asname or alias.name, base, alias.name))
    return found


def _refs(node):
    """Return the names a definition's own text uses (a class: header and attributes only)."""
    if isinstance(node, ast.ClassDef):
        parts = [
            *node.bases, *node.keywords, *node.decorator_list,
            *[stmt for stmt in node.body if not isinstance(stmt, _DEFINITION_TYPES)],
        ]
    else:
        parts = [node]
    names = set()
    for part in parts:
        for sub in ast.walk(part):
            if isinstance(sub, ast.Name):
                names.add(sub.id)
            elif isinstance(sub, ast.Attribute):
                names.add(sub.attr)
            elif isinstance(sub, ast.Constant) and isinstance(sub.value, str) and '__doc__' in sub.value:
                names.add('__doc__')  # a string that holds code reading the docstring
    return names


def _attribute_chains(nodes):
    """Return the ``Name.attr.attr`` chains among a tree's nodes as a set of tuples."""
    chains = set()
    for node in nodes:
        if isinstance(node, ast.Attribute):
            parts = []
            current = node
            while isinstance(current, ast.Attribute):
                parts.append(current.attr)
                current = current.value
            if isinstance(current, ast.Name):
                chains.add(tuple([current.id, *reversed(parts)]))
    return chains


def _test_guards(tree, config, issues=None):
    """Return the symbol and file guards a test declares."""
    section = _doc_section(tree, 'Guards')
    if section is None or issues is not None and not any(line.strip() for line in section):
        if issues is not None:
            issues.add('')
        return set(), set()
    symbols, files = set(), set()
    afterList = False
    for line in section:
        line = line.strip()
        if not line:
            afterList = afterList or bool(symbols or files)
            continue
        if not line.startswith('- '):
            if issues is not None and (not afterList or line.startswith(('* ', '+ '))):
                issues.add(line)
            continue
        raw = line[2:].strip()
        entry = raw.strip('`')
        if not entry or raw not in (entry, f'`{entry}`'):
            if issues is not None:
                issues.add(line)
            continue
        if '/' in entry or entry in config['rootFiles']:
            files.add(entry)
        elif re.fullmatch(_GUARD_NAME, entry):
            symbols.add(entry)
        elif issues is not None:
            issues.add(line)
    return symbols, files


def _needle(path, config):
    """Return the names a module must hold, each in some string, to name a changed file.

    Root files and Markdown under the tests root need the complete path.
    Other walked data uses its basename. Tracked data uses its basename and
    parent folder name, even when they occur in separate strings.
    """
    parts = path.rsplit('/', 2)
    if len(parts) == 1 or (path.startswith(config['testsPrefix']) and path.endswith('.md')):
        return (path,)
    return (parts[-1], '' if _kind(path, config) == 'walked' else parts[-2])


def _data_names(nodes, needles):
    """Return the needles whose names all appear in strings of the module, docstrings aside."""
    skip = set()
    for node in nodes:
        if isinstance(node, (ast.Module, *_DEFINITION_TYPES)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                skip.add(id(first.value))
    strings = [node for node in nodes if isinstance(node, ast.Constant) and isinstance(node.value, str)
               and id(node) not in skip]
    text = '\0'.join(node.value for node in strings)
    exact = set()
    if any(len(needle) == 1 for needle in needles):
        # A filename in a list of basenames or appended to another path is not a root path.
        components = set()
        for node in nodes:
            if isinstance(node, (ast.List, ast.Tuple, ast.Set, ast.Dict, ast.JoinedStr, ast.Compare)):
                components.update(id(child) for child in ast.iter_child_nodes(node))
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                components.update((id(node.left), id(node.right)))
            elif isinstance(node, ast.Call):
                called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
                if called == 'joinpath' or len(node.args) > 1 and called in (
                    'join', 'Path', 'PurePath', 'PosixPath', 'WindowsPath', 'PurePosixPath', 'PureWindowsPath',
                ):
                    components.update(id(arg) for arg in node.args)
        exact = {node.value for node in strings if id(node) not in components}
    return {needle for needle in needles
            if (needle[0] in exact if len(needle) == 1 else all(name in text for name in needle))}


def _fixture_args(tree):
    """Return argument names for each top-level fixture."""
    found = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            call = decorator if isinstance(decorator, ast.Call) else None
            target = decorator.func if call else decorator
            if (isinstance(target, ast.Name) and target.id == 'fixture') or (
                isinstance(target, ast.Attribute) and target.attr == 'fixture'
            ):
                found[node.name] = {
                    arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)
                }
    return found


def _plugin_names(tree):
    """Return the module names a conftest lists in ``pytest_plugins`` (string literals only)."""
    found = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == 'pytest_plugins' for target in node.targets
        ):
            value = node.value
            items = value.elts if isinstance(value, (ast.List, ast.Tuple, ast.Set)) else [value]
            found.extend(
                item.value for item in items
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            )
    return found


def _commands(tree):
    """Return ``{function name: (app names, command names)}`` for the ``@app.command(...)`` functions."""
    found = {}
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not (
                isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute)
                and decorator.func.attr == 'command' and isinstance(decorator.func.value, ast.Name)
            ):
                continue
            given = [
                item.value for item in (*decorator.args[:1], *[k.value for k in decorator.keywords if k.arg == 'name'])
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            ]
            names = set(given) or {node.name, node.name.replace('_', '-')}
            found[node.name] = ({decorator.func.value.id, 'app'}, names)
    return found


def _summarize(path, rawBytes, config, needles=(), *, declarations=False):
    """Return what the guard map needs to know about one module, or None if opaque."""
    if len(rawBytes) > _SIZE_LIMIT_BYTES:
        return None
    isTest = _is_test_file(path, config)
    listPackage = path.rsplit('/', 1)[0].split('/') if '/' in path else []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = _source_tree(_normalize_newlines(rawBytes))
            summary = {'path': path, 'kinds': {}, 'topDefs': set(), 'refs': {}}
            definitions = _collect_definitions(tree.body, '', [])
            for qualName, node in definitions:
                kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
                summary['kinds'].setdefault(qualName, kind)
                if '.' not in qualName:
                    summary['topDefs'].add(qualName)
                if not isTest:
                    summary['refs'].setdefault(qualName, set()).update(_refs(node))
            if declarations:
                summary['declarations'] = _promise_texts(tree, definitions) if not isTest else {}
            statements = list(_walk_statements(tree.body))
            summary['imports'] = {
                bound: (target, member)
                for bound, target, member in _import_bindings(statements, listPackage)
            }
            summary['exports'] = {
                entry.value for node in statements
                if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                and '__all__' in _assigned(node) and isinstance(node.value, (ast.List, ast.Tuple, ast.Set))
                for entry in node.value.elts
                if isinstance(entry, ast.Constant) and isinstance(entry.value, str)
            }
            summary['topNames'] = {
                name for node in statements
                if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                for name in _assigned(node)
            }
            nodes = list(ast.walk(tree))  # one walk; every pass below reads this list
            allImports = _import_bindings(nodes, listPackage)
            summary['allImports'] = allImports
            summary['chains'] = _attribute_chains(nodes)
            summary['dataNames'] = _data_names(nodes, needles) if needles else set()
            summary['commands'] = _commands(tree)
            if path.startswith(config['testsPrefix']) and not isTest:
                summary['fixtureArgs'] = _fixture_args(tree)
            if _is_conftest(path, config):
                summary['plugins'] = _plugin_names(tree)
            if isTest:
                fixtureNames = set()
                names = set()
                rawModules = set()
                dotted = set()  # every absolute module name imported, and every short string
                listsFolders = False
                for node in nodes:
                    if isinstance(node, ast.Name):
                        names.add(node.id)
                    elif isinstance(node, ast.Attribute):
                        names.add(node.attr)
                    elif isinstance(node, ast.alias):
                        names.update(node.name.split('.'))
                    elif isinstance(node, ast.arg):
                        fixtureNames.add(node.arg)
                    elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) <= 100:
                        fixtureNames.add(node.value)
                    if isinstance(node, ast.Import):
                        dotted.update(alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        dotted.add(node.module)
                        dotted.update(node.module + '.' + alias.name for alias in node.names)
                    if isinstance(node, ast.Call):
                        called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, 'id', '')
                        listsFolders = listsFolders or called in _LISTING_CALLS
                for _bound, target, member in allImports:
                    rawModules.add(target)
                    if member is not None:
                        rawModules.add(target + '.' + member)
                issues = set()
                promises, fileGuards = _test_guards(tree, config, issues)
                summary['guardIssues'] = issues
                summary.update(
                    names=names, rawModules=rawModules, fixtureNames=fixtureNames,
                    promises=promises, fileGuards=fileGuards,
                    imported=dotted | fixtureNames,
                    lists={
                        prefix.rstrip('/') for prefix, kind in config['kinds'].items() if kind == 'listed'
                    } & fixtureNames if listsFolders else set(),
                )
                if declarations:
                    summary['absoluteImports'] = dotted
    except _OPAQUE_ERRORS:
        return None
    return summary


def _resolve_member(index, module, name, seen):
    """Resolve ``module.name`` through re-exports.

    Returns ``('def', path, top name)``, ``('module', dotted)``,
    ``('opaque', path)`` (the name comes from a module that cannot be read) or
    None. ``<package>.<name>`` that the package does not define itself
    resolves through the package's re-export module (``reexport_module``), if the table names one.
    """
    key = (module, name)
    if key in seen:
        return None
    seen.add(key)
    if module in index['opaque']:
        return ('opaque', index['opaque'][module])
    summary = index['modules'].get(module)
    if summary is None and module in index['removedImports']:
        removedPath, names = index['removedImports'][module]
        if name in names:
            return ('opaque', removedPath)
    if summary is not None:
        if name in summary['topDefs']:
            return ('def', summary['path'], name)
        bound = summary['imports'].get(name)
        if bound is not None:
            target, member = bound
            if member is None:
                if target in index['packages']:
                    return ('module', target)
            else:
                found = _resolve_member(index, target, member, seen)
                if found is not None:
                    return found
        if name in summary['topNames']:
            return ('def', summary['path'], name)
    if module == index['config']['packageName'] and index['config']['reexport_module']:
        found = _resolve_member(index, module + '.' + index['config']['reexport_module'], name, seen)
        if found is not None:
            return found
    child = module + '.' + name
    if child in index['packages']:
        return ('module', child)
    return None


def _record_importer(index, entity, pathTest):
    """Note that a test reaches a definition (or an opaque module)."""
    if entity[0] == 'def':
        index['importers'].setdefault((entity[1], entity[2]), set()).add(pathTest)
    elif entity[0] == 'opaque':
        index['importers'].setdefault((entity[1], ''), set()).add(pathTest)


def _test_import_entities(index, summary):
    """Resolve the modules and definitions named by a test's import expressions."""
    aliases = {}
    for bound, target, member in summary['allImports']:
        if target not in index['packages']:
            continue
        entity = ('module', target) if member is None else _resolve_member(index, target, member, set())
        if entity is None:
            continue
        yield entity
        if entity[0] == 'module':
            aliases[bound] = entity
    for chain in summary['chains']:
        entity = aliases.get(chain[0])
        for part in chain[1:]:
            if entity is None or entity[0] != 'module':
                break
            entity = _resolve_member(index, entity[1], part, set())
            if entity is not None:
                yield entity


def _build_index(codeTree, config, needles=(), *, removedImports=None, summaries=None, infer=True):
    """Parse every module of the HEAD tree and map what each test reaches.

    ``needles`` are data file names; each module records which of them appear
    in its strings. ``removedImports`` supplies original module identities
    for import-only names that disappeared with their module.
    """
    index = {
        'modules': {}, 'opaque': {}, 'packages': set(),
        'tests': {}, 'importers': {}, 'promised': {}, 'conftests': {}, 'plugins': {}, 'added': set(),
        'config': config, 'removedImports': removedImports or {}, 'setupRoots': {}, 'guardImports': {},
    }
    for dotted in index['removedImports']:
        parts = dotted.split('.')
        index['packages'].update('.'.join(parts[:end]) for end in range(1, len(parts) + 1))
    for path in sorted(codeTree):
        if not _is_code_path(path, config):
            continue
        if _is_conftest(path, config):
            index['setupRoots'][path] = {path}
        dotted = _dotted_name(path, config)
        parts = dotted.split('.')
        for end in range(1, len(parts) + 1):
            index['packages'].add('.'.join(parts[:end]))
        summary = summaries[path] if summaries is not None else _summarize(path, codeTree[path], config, needles)
        if summary is None:
            index['opaque'][dotted] = path
            continue
        index['modules'][dotted] = summary
        if _is_conftest(path, config):
            index['conftests'][path] = summary
        if _is_test_file(path, config):
            index['tests'][path] = summary
    # Plugin modules: files a conftest registers in ``pytest_plugins`` (read by
    # parsing, never by importing), each with the conftest that registered it.
    # A conftest that cannot be parsed may register any module beside it.
    for pathConftest in sorted(path for path in codeTree if _is_conftest(path, config)):
        folder = pathConftest.rsplit('/', 1)[0]
        summary = index['conftests'].get(pathConftest)
        if summary is None:
            for path in codeTree:
                if path.startswith(folder + '/') and not _is_test_file(path, config) and not _is_conftest(path, config):
                    index['plugins'].setdefault(path, pathConftest)
            continue
        for name in summary['plugins']:
            rel = name.replace('.', '/')
            for candidate in (f'{folder}/{rel}.py', f'{folder}/{rel}/__init__.py', f'{rel}.py', f'{rel}/__init__.py'):
                if candidate in codeTree and candidate.startswith(config['testsPrefix']):
                    index['plugins'].setdefault(candidate, pathConftest)
                    index['setupRoots'].setdefault(candidate, set()).add(pathConftest)
    index['fixtureModules'] = [
        *index['conftests'].values(),
        *(index['modules'][_dotted_name(path, config)] for path in index['plugins'] if _dotted_name(path, config) in index['modules']),
    ]
    if not infer:
        return index
    for pathTest, summary in index['tests'].items():
        for entity in _test_import_entities(index, summary):
            _record_importer(index, entity, pathTest)
        for name in summary['promises']:
            index['promised'].setdefault(name.rsplit('.', 1)[-1], []).append((name, pathTest))
        for bound, module, member in summary['allImports']:
            if bound in summary['promises'] and member is not None:
                owner = _resolve_member(index, module, member, set())
                if owner is not None and owner[0] == 'def':
                    index['guardImports'].setdefault((pathTest, bound), set()).add(owner[1:])
    return index


def _name_matches(path, qualName, promised, config):
    """Return True if a ``Guards:`` name stands for a qualified definition name.

    A name matches the definition's qualified name, or ends it (``method`` for
    ``Class.method``). A top-level function also matches a dotted module path
    plus its name, when that path is the tail of the module's dotted name
    (compared by whole components): ``temporal.f`` for ``preparation/temporal.py: f``.
    """
    if qualName == promised or qualName.endswith('.' + promised):
        return True
    prefix, _dot, last = promised.rpartition('.')
    if not prefix or '.' in qualName or last != qualName:
        return False
    parts, tail = _dotted_name(path, config).split('.'), prefix.split('.')
    return parts[-len(tail):] == tail


def _command_guards(index, path, qualName):
    """Return the tests that reach the app of a command function and name the command."""
    summary = index['modules'].get(_dotted_name(path, index['config']))
    found = summary['commands'].get(qualName) if summary else None
    if not found:
        return set()
    apps, names = found
    reach = set()
    for app in apps:
        reach |= index['importers'].get((path, app), set())
    return {
        test for test in reach
        if names & (index['tests'][test]['fixtureNames'] | index['tests'][test]['names'])
    }


def _guards(index, path, qualName, promises=True):
    """Return the test files that guard one definition.

    A function or class is guarded by the tests that reach it by an exact
    import; a method by the tests that reach its class and name the method (a
    special method such as ``__init__`` by every test that reaches the class);
    and any definition by the tests whose ``Guards:`` list names it (unless
    ``promises`` is False: a name that is only an import in its file is no
    definition for a promise to name). A bare guard with one directly imported
    binding uses that precise owner.
    """
    top = qualName.split('.')[0]
    tests = set(index['importers'].get((path, top), ()))
    last = qualName.rsplit('.', 1)[-1]
    if '.' in qualName and not _is_dunder(last):
        tests = {name for name in tests if last in index['tests'][name]['names']}
    tests |= _command_guards(index, path, qualName)
    if promises and path not in index['added']:  # a file new in the newer tree was promised by no test
        for promised, pathTest in index['promised'].get(last, ()):
            imported = index['guardImports'].get((pathTest, promised), ())
            if (len(imported) != 1 or (path, qualName) in imported) and _name_matches(
                path, qualName, promised, index['config'],
            ):
                tests.add(pathTest)
    return tests


def _module_guards(index, path):
    """Return every test that guards anything in a module."""
    tests = set()
    for (pathKey, _top), found in index['importers'].items():
        if pathKey == path:
            tests |= found
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if summary is not None:
        for qualName in summary['kinds']:
            tests |= _guards(index, path, qualName)
    return tests


def _reaching_publics(summary, qualName):
    """Return the public definitions in a module that reach a private one.

    Reaching follows names used in a definition's own text, through other
    private definitions of the same file.
    """
    reach = {qualName.rsplit('.', 1)[-1]}
    publics = set()
    grown = True
    while grown:
        grown = False
        for other, names in summary['refs'].items():
            if other == qualName or not (names & reach):
                continue
            if _is_public(other):
                publics.add(other)
            else:
                simple = other.rsplit('.', 1)[-1]
                if simple not in reach:
                    reach.add(simple)
                    grown = True
    return publics


def _deleted_guards(index, path, qualName):
    """Return the HEAD tests that still reach or name a definition gone from HEAD."""
    tests = set()
    for summary in index['modules'].values():
        if qualName in summary['kinds']:
            tests |= _guards(index, summary['path'], qualName)
    tests |= _guards(index, path, qualName)
    simple = qualName.rsplit('.', 1)[-1]
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if '.' not in qualName or summary is None or qualName.split('.')[0] not in summary['topDefs']:
        tests |= {
            name for name, found in index['tests'].items() if simple in found['names']
        }
    return tests


def _definition_guards_of(index, summary, path, qualName):
    """Return the guards of a definition; for a class, those of its methods too."""
    tests = _guards(index, path, qualName)
    if summary['kinds'].get(qualName) == 'class':
        for other in summary['kinds']:
            if other.startswith(qualName + '.'):
                tests |= _guards(index, path, other)
    return tests


def _definition_guards(index, path, qualName, status, strict=False):
    """Return ``(tests, fallback)`` for one changed definition of a non-test module.

    ``strict`` is for a definition reached by a spread: a private one nothing
    public reaches then contributes nothing, instead of every guard of its module.
    """
    if qualName in ('__getattr__', '__dir__') and path.endswith('/__init__.py'):
        # The lazy-name hook of a package: every test that imports a name from it.
        package = _dotted_name(path, index['config'])
        return {
            name for name, found in index['tests'].items()
            if any(target == package and member is not None for _b, target, member in found['allImports'])
        }, True
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if status == 'deleted' or summary is None or qualName not in summary['kinds']:
        return _deleted_guards(index, path, qualName), False
    if _is_public(qualName):
        return _definition_guards_of(index, summary, path, qualName), False
    tests = set()
    for public in _reaching_publics(summary, qualName):
        tests |= _definition_guards_of(index, summary, path, public)
    if tests or strict:
        return tests, False
    return _module_guards(index, path), True


def _names_module(summary, path, dotted):
    """Return whether a test's Guards list names a module: the file, a folder holding it, or its dotted name."""
    for entry in summary['fileGuards']:
        if entry == path or path.startswith(entry.rstrip('/') + '/'):
            return True
    return any(entry == dotted or entry.startswith(dotted + '.') for entry in summary['promises'])


def _trusts_list(summary, path, dotted):
    """Return whether a test's written Guards list lets the selector ignore a bare import of the module.

    The list must parse whole (no unparsed line), hold an entry, and name nothing of the module.
    """
    return bool(
        not summary['guardIssues'] and (summary['promises'] or summary['fileGuards'])
        and not _names_module(summary, path, dotted)
    )


def _opaque_guards(index, path, skipped=None):
    """Return every test that guards or imports an opaque (unparseable) module.

    With ``skipped`` (a set), a test that only imports the module and carries a
    Guards list that does not name it is left out and recorded there.
    """
    dotted = _dotted_name(path, index['config'])
    tests = _module_guards(index, path)
    for name, found in index['tests'].items():
        if dotted not in found['rawModules']:
            continue
        if skipped is not None and _trusts_list(found, path, dotted):
            if name not in tests:
                skipped.add(name)
            continue
        tests.add(name)
    return tests


def _tests_below(index, pathConftest):
    """Return every test in the folder of a conftest, subfolders included."""
    folder = pathConftest.rsplit('/', 1)[0] + '/'
    return {name for name in index['tests'] if name.startswith(folder)}


def _fixture_closure(index, names):
    """Return the fixture names plus every conftest or plugin-module fixture that asks for one of them."""
    closure = set(names)
    grown = True
    while grown:
        grown = False
        for summary in index['fixtureModules']:
            for fixture, args in summary['fixtureArgs'].items():
                if fixture not in closure and args & closure:
                    closure.add(fixture)
                    grown = True
    return closure


def _users(index, path, name):
    """Return ``{(path, qualified name)}`` of the definitions whose own text uses a top-level name.

    A definition uses a name if it names it in the same file, or names an import
    that resolves to it (a module alias counts when the definition also names
    the attribute). A function of the table's ``dispatch_file`` whose name starts with ``dispatch_prefix``
    uses every top-level name of the family modules that file imports, because
    it reaches them through a helper that returns the module.
    """
    config = index['config']
    if 'usedBy' not in index:
        usedBy = {}
        for summary in index['modules'].values():
            home = summary['path']
            if _is_test_file(home, index['config']) or _is_conftest(home, index['config']):
                continue
            top = summary['topDefs'] | summary['topNames']
            direct = {}
            aliases = {}
            for bound, target, member in summary['allImports']:
                if member is None:
                    entity = ('module', target) if target in index['packages'] else None
                elif target in index['packages']:
                    entity = _resolve_member(index, target, member, set())
                else:
                    entity = None
                if entity is not None and entity[0] == 'def':
                    direct[bound] = (entity[1], entity[2])
                elif entity is not None and entity[0] == 'module':
                    aliases[bound] = entity[1]
            for qualName, refs in summary['refs'].items():
                own = qualName.split('.')[0]
                dispatch = bool(config['dispatch_file']) and home == config['packagePrefix'] + config['dispatch_file'] and qualName.startswith(
                    config['dispatch_prefix'])
                found = {(home, ref) for ref in (refs & top) - {own}}
                found |= {direct[ref] for ref in refs & direct.keys()}
                for alias, module in aliases.items():
                    other = index['modules'].get(module)
                    if other is not None and (alias in refs or dispatch):
                        for ref in refs & (other['topDefs'] | other['topNames'] | other['imports'].keys()):
                            entity = _resolve_member(index, module, ref, set())
                            if entity is not None and entity[0] == 'def':
                                found.add((entity[1], entity[2]))
                for key in found:
                    usedBy.setdefault(key, set()).add((home, qualName))
        index['usedBy'] = usedBy
    return index['usedBy'].get((path, name), set())


def _spread_guards(index, path, name):
    """Return ``(tests, fallback, silent)`` for the definitions that directly use a top-level name.

    One level: the tests guarding each user. A user that is a ``dispatch_prefix`` function of the dispatch file is a
    conduit, so the direct users of that function count as well. A user no
    test guards contributes nothing and is returned in ``silent``.
    """
    config = index['config']
    tests = set()
    silent = []
    fallback = False
    todo = list(_users(index, path, name))
    seen = set()
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        found, broad = _definition_guards(index, key[0], key[1], 'changed', strict=True)
        tests |= found
        fallback = fallback or broad
        if (config['dispatch_file'] and key[0] == config['packagePrefix'] + config['dispatch_file']
                and key[1].startswith(config['dispatch_prefix'])):
            todo.extend(_users(index, key[0], key[1].split('.')[0]))
        elif not found:
            silent.append(key)
    return tests, fallback, sorted(silent)


def _reaches_name(found, packages, exported):
    """Return True if a test imports ``exported`` from one of ``packages`` or reads it as an attribute of one."""
    modules = {}
    for bound, target, member in found['allImports']:
        if member is not None and member == exported and target in packages:
            return True
        modules[bound] = target if member is None else target + '.' + member
    for chain in found['chains']:
        dotted = modules.get(chain[0])
        for part in chain[1:]:
            if dotted is None:
                break
            if part == exported and dotted in packages:
                return True
            dotted += '.' + part
    return False


def _unit_guards(index, path, key, status):
    """Return ``(tests, fallback, silent)`` for one changed module-code unit of a non-test module.

    The tests that import the name, those guarding the public definitions that
    reach it in the same file, and those guarding the definitions of other
    files that directly use it (dispatch callers included). A re-exported name
    or an ``__all__`` entry also selects the tests that import it from the
    module (or read it as an attribute of it). A module-docstring unit selects
    the guards of the definitions that read ``__doc__``. Nothing found: every
    guard of the module, a fallback; except for an *added* name, import or
    table entry, which nothing could use yet, so it selects nothing.
    ``silent`` lists the users of the unit that no test guards.
    """
    name = key[1:]
    base = name.split('[', 1)[0]
    home = _dotted_name(path, index['config'])
    summary = index['modules'].get(home)
    if summary is None:
        removed = index['removedImports'].get(home)
        if removed is not None and removed[0] == path and base in removed[1]:
            tests = _opaque_guards(index, path)
            tests |= _declared_path_guards(index, path)
            tests |= {test for test, found in index['tests'].items() if home in found['imported']}
            return tests, False, []
        return _deleted_guards(index, path, base), False, []
    if key == _MODULE_PROMISE_UNIT:
        tests = _module_guards(index, path)
        if path == summary['path'] and path in index['retainedModules']:
            tests |= _declared_path_guards(index, path)
        return tests, False, []
    tests = set()
    broad = False
    silent = []
    if key == '@__doc__':
        for qualName, refs in summary['refs'].items():
            if '__doc__' in refs:
                found, wide = _definition_guards(index, path, qualName, 'changed')
                tests |= found
                broad = broad or wide
    elif not key.startswith('@code:'):
        importOnly = base in summary['imports'] and base not in summary['kinds'] and base not in summary['topNames']
        tests |= _guards(index, path, base, promises=not importOnly)
        for public in _reaching_publics(summary, base):
            tests |= _definition_guards_of(index, summary, path, public)
        found, broad, silent = _spread_guards(index, path, base)
        tests |= found
        if base == '__all__' or base in summary['imports']:
            exported = name[len('__all__['):-1].strip('\'"') if base == '__all__' else base
            config = index['config']
            packages = {home, config['packageName']} if (
                config['reexport_module'] and home == config['packageName'] + '.' + config['reexport_module']) else {home}
            tests |= {
                test for test, found in index['tests'].items()
                if exported in found['names'] and _reaches_name(found, packages, exported)
            }
    if tests:
        return tests, broad, silent
    if status == 'added' and key != '@__doc__' and not key.startswith('@code:'):
        return tests, False, silent
    return _module_guards(index, path), True, silent


# ---------------------------------------------------------------------------
# The public entry points
# ---------------------------------------------------------------------------


def _select_for_data(index, paths, proseEdits, selected, unguarded, fallbacks):
    """Add guards for changed data and changed declared-root promises.

    A module names a file if its strings (a docstring aside) hold the names
    ``_needle`` gives. A test that names it selects itself, a conftest the
    tests below it, any other module all its guards (a fallback); an
    unparseable module is taken to name changed folder data. A root file
    needs an exact guard or complete root path literal. Two more
    rules, for the roots that are not walked: a test that holds a string equal
    to a ``listed`` root's folder name and calls a listing function (``glob``,
    ``iterdir`` and the like) is selected by any change there; and a changed
    ``.py`` file under a ``plain`` root selects the tests that import its
    dotted name in any absolute form, or hold a string equal to it.
    Declared roots keep only explicit guards and enter here after a promise
    change or an unverifiable declaration.
    """
    for path in paths:
        found, broad = _data_guards(index, path, path in proseEdits)
        selected |= found
        if broad:
            fallbacks.append((path, ''))
        if not found:
            unguarded.append((path, ''))


def _data_guards(index, path, prose):
    """Return ``(tests, broad)`` for one changed data file.

    ``prose`` is True for an edit to regular Markdown, which keeps only the
    explicit file and folder guards. ``broad`` is True when a module named the
    file by its strings (or could not be parsed), which the caller reports as a
    fallback. The rules are those described for ``_select_for_data``.
    """
    kind = _kind(path, index['config'])
    guards = {path}
    if kind != 'listed' or path.lower().endswith('.md'):
        parts = path.split('/')
        guards.update('/'.join(parts[:depth]) + '/' for depth in range(1, len(parts)))
    elif kind == 'listed':
        guards.update(prefix for prefix, rootKind in index['config']['kinds'].items()
                      if rootKind == 'listed' and path.startswith(prefix))
    found = {name for name, test in index['tests'].items() if guards & test['fileGuards']}
    if kind == 'declared' or prose:
        return found, False
    needle = _needle(path, index['config'])
    named = [] if not index['config'].get('text_guards', True) else [
        (summary['path'], False) for summary in index['modules'].values()
        if needle in summary['dataNames']
    ]
    if kind != 'root_file' and index['config'].get('text_guards', True):
        named.extend((opaquePath, True) for opaquePath in index['opaque'].values())
    for pathModule, opaque in named:
        if _is_test_file(pathModule, index['config']):
            found.add(pathModule)
        elif _is_conftest(pathModule, index['config']):
            found |= _tests_below(index, pathModule)
        else:
            found |= _opaque_guards(index, pathModule) if opaque else _module_guards(index, pathModule)
    if kind == 'listed':
        found |= {name for name, test in index['tests'].items() if path.split('/')[0] in test['lists']}
    return found, bool(named)


def _declared_guards(index, path, name, skipped=None):
    """Return the tests connected to one declared source promise.

    ``skipped``, a set, collects the importers a module promise leaves out
    because their Guards list does not name the module.
    """
    tests = _declared_path_guards(index, path)
    wholeFile = bool(tests)  # a test that guards the file or its folder whole leaves no owner in it unguarded
    summary = index['modules'].get(_dotted_name(path, index['config']))
    if name == _MODULE_PROMISE_UNIT:
        tests |= _opaque_guards(index, path, skipped)
        fallback, unguarded = False, []
        if summary is not None:
            for top in sorted(summary['topDefs'] | summary['topNames']):
                callers, broad, silent = _spread_guards(index, path, top)
                tests |= callers
                fallback |= broad
                unguarded.extend(silent)
        return tests, fallback, [] if wholeFile else unguarded
    name = name.removesuffix(_PROMISE_SUFFIX)
    if summary is None or name not in summary['kinds']:
        return tests, False, []
    guards, fallback = _definition_guards(index, path, name, 'changed')
    callers, broad, silent = _spread_guards(index, path, name.split('.')[0])
    return tests | guards | callers, fallback or broad, [] if wholeFile else silent


def _is_promise_unit(name):
    return name == _MODULE_PROMISE_UNIT or name.endswith(_PROMISE_SUFFIX)


def _export_aliases(oldIndex):
    """Return ``{(module, member): {(module, alias)}}`` for the import bindings of one index, read once."""
    if 'exportAliases' not in oldIndex:
        aliases = {}
        for module, summary in oldIndex['modules'].items():
            for alias, (target, member) in summary['imports'].items():
                if member is not None:
                    aliases.setdefault((target, member), set()).add((module, alias))
        oldIndex['exportAliases'] = aliases
    return oldIndex['exportAliases']


def _export_guards(oldIndex, index, path, name, declarations):
    """Return the tests a public binding reaches when its promise changed or disappeared, or None.

    ``name`` is a public import binding or ``__all__`` member of the module at
    ``path``. It is judged against ``oldIndex`` (where it is bound) and
    ``index`` (the newer side); None means the selector would not report it:
    it resolves to no definition with a promise, or its promise is the same.
    """
    config = index['config']
    facade = config['packageName'] + '.' + config['reexport_module'] if config['reexport_module'] else None
    aliases = _export_aliases(oldIndex)
    module = _dotted_name(path, config)
    old = oldIndex['modules'].get(module)
    if old is None:
        return None
    new = index['modules'].get(module, {})
    lost = old['exports'] - new.get('exports', set())
    owner = _resolve_member(oldIndex, module, name, set())
    if owner is None or owner[0] != 'def':
        return None
    before = declarations(owner, old=True)
    if not before:
        return None
    current = _resolve_member(index, module, name, set())
    if name not in lost and before == declarations(current, old=False):
        return None
    # Follow old exposed names, including unchanged facades that import the lost name.
    addresses = {}
    seen = set()
    pending = [(module, name)]
    while pending:
        address = pending.pop()
        if address in seen:
            continue
        seen.add(address)
        home, member = address
        addresses.setdefault(member, set()).add(home)
        pending.extend(aliases.get(address, ()))
        if home == facade:
            pending.append((config['packageName'], member))

    def uses_export(summary):
        return any(_reaches_name(summary, modules, member) for member, modules in addresses.items())

    owners = [
        (oldIndex['modules'][home]['path'], alias)
        for alias, modules in addresses.items()
        for home in modules if home in oldIndex['modules']
    ]
    direct = {
        test for test, summary in oldIndex['tests'].items()
        if uses_export(summary)
        or any(_name_matches(home, alias, guard, config)
               for home, alias in owners for guard in summary['promises'])
    }
    callers = set()
    for callerPath, callerName in _users(oldIndex, owner[1], owner[2]):
        caller = oldIndex['modules'].get(_dotted_name(callerPath, config))
        if caller is not None and uses_export(caller):
            callers |= _definition_guards(oldIndex, callerPath, callerName, 'changed', strict=True)[0]
    if name in lost or module == facade or direct or callers:
        direct |= _declared_path_guards(oldIndex, path)
        return direct | callers
    return None


def _changed_exports(oldIndex, index, paths, declarations):
    """Yield public bindings whose previous promise changed or disappeared."""
    config = index['config']
    for path in sorted(paths):
        module = _dotted_name(path, config)
        old = oldIndex['modules'].get(module)
        if old is None:
            continue
        new = index['modules'].get(module, {})
        lost = old['exports'] - new.get('exports', set())
        rebound = {
            name for name, binding in old['imports'].items()
            if _is_public(name) and new.get('imports', {}).get(name) != binding
        }
        for name in sorted(lost | rebound):
            affected = _export_guards(oldIndex, index, path, name, declarations)
            if affected is not None:
                yield path, affected


def _coverage_module():
    if __package__:
        from . import test_graph_coverage
    else:
        import test_graph_coverage
    return test_graph_coverage


def _select_setup_promises(index, previous, oldTree, newTree, changes, opaque, selected, unguarded, fallbacks):
    """Apply written setup guards and protect against unreadable declarations."""
    if not (changes or opaque):
        return
    coverage = _coverage_module()
    sides = ((previous, oldTree), (index, newTree))
    edges = [coverage._index_guards(side, tree, coverage._owner_names(side))[0]
             for side, tree in sides] if changes else []
    testPaths = {path for path in newTree if _is_test_file(path, index['config'])}
    for path, unit in sorted(changes):
        name = '' if unit == _MODULE_PROMISE_UNIT else unit.removesuffix(_PROMISE_SUFFIX)
        guards = set()
        for mapping in edges:
            guards |= coverage._explicit(mapping, (path, name))
        selected |= guards & testPaths
        if not guards:
            unguarded.append((path, name))
    for path in sorted(opaque):
        roots = previous['setupRoots'].get(path, set()) | index['setupRoots'].get(path, set())
        folders = tuple(root.rsplit('/', 1)[0] + '/' for root in roots)
        possible = {test for side, _tree in sides for test, summary in side['tests'].items()
                    if summary['promises'] or test in _declared_path_guards(side, path)}
        possible.update(path for side, _tree in sides for path in side['opaque'].values())
        selected |= {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        fallbacks.append((path, ''))


def _declared_path_guards(index, path):
    """Return guards naming the source or one of its enclosing directories."""
    parts = path.split('/')
    names = {path} | {'/'.join(parts[:depth]) + '/' for depth in range(1, len(parts))}
    return {test for test, summary in index['tests'].items() if names & summary['fileGuards']}


def _declared_changes(paths, oldTree, newTree, config):
    """Find changed path membership, changed document promises and unknown documents."""
    changed, unknown = set(), set()
    for path in paths:
        if _kind(path, config) != 'declared':
            continue
        if (path in oldTree) != (path in newTree):
            changed.add(path)
        if not _is_declared_source(path, config) or path.endswith('.py'):
            continue
        old, new = oldTree.get(path), newTree.get(path)
        try:
            notebook = path.endswith('.ipynb')
            before = _read_document(old, notebook=notebook) if old is not None else None
            after = _read_document(new, notebook=notebook) if new is not None else None
        except _OPAQUE_ERRORS:
            unknown.add(path)
        else:
            if before != after:
                changed.add(path)
    return changed, unknown


def _guard_declaration(raw, config):
    """Read normalized test promise and file guard declarations."""
    if raw is None or len(raw) > _SIZE_LIMIT_BYTES:
        return None
    issues = set()
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            promises, paths = _test_guards(_source_tree(_normalize_newlines(raw)), config, issues)
    except _OPAQUE_ERRORS:
        return None
    return promises, paths, issues


def _select_guard_edits(oldCode, newCode, edited, selected, dataChanged, config):
    """Select edited test declarations, reporting those independent of changed data."""
    changedInputs = set(dataChanged)
    changedInputs.update(prefix for prefix, kind in config['kinds'].items()
                         if kind == 'listed' and any(path.startswith(prefix) for path in dataChanged))
    guardOnly = set()
    for path in edited:
        if path in selected or path not in oldCode:
            continue
        before = _guard_declaration(oldCode[path], config)
        after = _guard_declaration(newCode[path], config)
        if before is None or after is None or before == after:
            continue
        selected.add(path)
        if not before[1] & changedInputs:
            guardOnly.add(path)
    return sorted(guardOnly)


class _Ids(dict):
    """Content hashes for a tree's paths; a path the tree lacks reads as empty."""

    def __missing__(self, path):
        return ''


def _plugin_declarations(tree, config):
    declarations, unreadable = {}, set()
    if config.get('plugins'):
        for path, raw in tree.items():
            plugin = _source_plugin(path, config)
            if plugin is None:
                continue
            try:
                declarations[path] = plugin.declarations(raw)
            except _OPAQUE_ERRORS:
                unreadable.add(path)
    return declarations, unreadable


def _plugin_test_guards(tree, config, declarations):
    """Return exact guard paths, including the setup entry each native test loads."""
    guards = {}
    for path in tree:
        name = test_plugin(path, config)
        if name in config.get('plugins', {}) and _source_plugin(path, config) is not None:
            declared = declarations.get(path)
            guards[path] = set(declared.guards if declared else ())
            guards[path].add(config['plugins'][name]['setup'])
    return guards


def _edited_owner_tests(oldTree, newTree, config):
    """Return the tests that name an owner or file whose own content differs between two trees.

    A whole-file or owner guard follows edits to that input. The plugin
    entries also distinguish a caller's promise input from a body change.
    """
    keys = []
    for tree in (oldTree, newTree):
        ids = _Ids((path, hashlib.sha1(raw, usedforsecurity=False).hexdigest()) for path, raw in tree.items())
        keys.append(result_keys(tree, ids, config))
    picked, unverified, guarded = set(), set(), set()
    for test, current in keys[1].items():
        stored = keys[0].get(test, {})
        wanted = lambda held: {name: value for name, value in held.items()
                               if name.startswith(('body:', 'file:', 'plugin:'))}
        if key_mismatch(wanted(stored), wanted(current)):
            picked.add(test)
        for name, value in current.items():
            if name.startswith('plugin:'):
                if value == 'unresolved' or value.startswith('unverified:'):
                    unverified.add(test)
                elif name.startswith('plugin:file:'):
                    guarded.add(name.removeprefix('plugin:file:'))
    return picked, unverified, guarded


@_reuse_source_analysis()
def select_tests(oldTree, newTree, config, worktreeLimited=False):
    """Name the test files to rerun for the difference between two trees.

    Promises:
    - Shared setup edits surface for a verification decision. A readable
      setup declaration affects saved passes through its explicit guards.
    - Parsed test guard edits select their own test; changed product promises
      continue to select their guards and callers.

    Parameters
    ----------
    oldTree, newTree : dict
        ``{path: bytes}`` for the older and the newer version.
    config : dict
        What ``load_config`` returned for this command; the same object ends up as ``index['config']``.
    worktreeLimited : bool, optional
        True if a side is the working tree, which is read only under the roots
        of ``config['kinds']``; it is passed through to the result.

    Returns
    -------
    dict
        ``selected``: test paths to rerun (only test files under the tests root, without
        control characters). ``guard_only``: selected tests due only to a parsed
        guard-list edit. ``edited``: test files added or changed.
        ``changed``: changed definitions as ``(path, qualified name, status)``;
        a name starting with ``@`` is a unit of module code (a bound name, a
        table entry, a statement, or the module docstring of a file that reads
        ``__doc__``). ``unguarded``: changed definitions, units, fixtures and
        data files no test guards, as ``(path, name)`` (the name is empty for
        a data file or a whole conftest). ``fallbacks``: broad cases, as
        ``(path, name)``; the name is empty for a whole opaque module, a
        conftest or a data file. ``notAnalyzed``: changed paths outside every
        root, which select nothing here.
        ``notPrinted``: selected paths that are not safe to print.
        ``opaque``: every ``.py`` file of the newer tree that cannot
        be parsed safely, changed or not; listed only when something changed.
        ``worktreeLimited``: the argument, so a caller can see that changes
        outside the roots were not checked.
    """
    paths = sorted(set(oldTree) | set(newTree))
    changedPaths = [
        path for path in paths
        if oldTree.get(path) != newTree.get(path)
        or (_is_declared_source(path, config) and _refused_source(newTree.get(path)))
    ]
    notAnalyzed = [path for path in changedPaths if not _is_code_path(path, config) and not _is_data(path, config)]
    dataChanged = [path for path in changedPaths if _is_data(path, config) and _kind(path, config) != 'declared']
    declaredChanges, unknownDocuments = _declared_changes(changedPaths, oldTree, newTree, config)
    proseEdits = {path for path in dataChanged if oldTree.get(path, b'').startswith(_MARKDOWN_FILE)
                  and newTree.get(path, b'').startswith(_MARKDOWN_FILE)}
    oldCode = {path: raw for path, raw in oldTree.items() if _is_code_path(path, config)}
    newCode = {path: raw for path, raw in newTree.items() if _is_code_path(path, config)}
    report = _changed_definitions(oldCode, newCode, config)
    edited = sorted(
        path for path in newCode
        if _is_test_file(path, config) and oldCode.get(path) != newCode[path]
    )
    selected = set()
    unguarded = []
    fallbacks = []
    trusted = {}
    # Nothing analyzed differs: nothing to select, so the HEAD tree is not parsed.
    needles = {_needle(path, config) for path in dataChanged if path not in proseEdits}
    testsPrefix = config['testsPrefix']
    definitions = report['definitions']
    changedBindings = {
        path for path, name, status in definitions
        if not path.startswith(testsPrefix) and status != 'added'
        and name.startswith('@') and not name.startswith('@code:')
        and name != _MODULE_PROMISE_UNIT
    }
    unknownPython = {path for path in changedPaths if path.endswith('.py') and _is_declared_source(path, config)
                     and (_refused_source(oldTree.get(path)) or _refused_source(newTree.get(path)))}
    # An owner whose body changed but whose Promises did not selects nothing (saved passes stay current),
    # yet one with a Promises block and no guard must still be named unguarded.
    bodyOwners = []
    promisedNames = {}
    for path, qualName, status in definitions:
        if (path.startswith(testsPrefix) or status == 'deleted' or qualName.startswith('@')
                or _is_promise_unit(qualName) or path not in newCode):
            continue
        if path not in promisedNames:
            promisedNames[path] = _module_definitions(newCode[path], promises=True)[1]
        if qualName + _PROMISE_SUFFIX in promisedNames[path]:
            bodyOwners.append((path, qualName))
    needsIndex = bool(bodyOwners or dataChanged or declaredChanges or unknownDocuments or unknownPython
                      or edited or report['opaque'] or changedBindings) or any(
        path.startswith(testsPrefix) or _is_promise_unit(name) for path, name, _status in definitions
    )
    productPaths = set()
    removedImports = {}
    for path in sorted(oldCode.keys() - newCode.keys()):
        if not path.startswith(testsPrefix):
            continue
        summary = _summarize(path, oldCode[path], config)
        if summary is not None:
            imported = summary['imports'].keys() - summary['topDefs'] - summary['topNames']
            if imported:
                removedImports[_dotted_name(path, config)] = (path, imported)
    index = (_build_index(newCode, config, needles, removedImports=removedImports)
             if needsIndex else None)
    if index is not None:
        index['added'] = set(newCode) - set(oldCode)
        index['retainedModules'] = (oldCode.keys() & newCode.keys()) - set(report['opaque'])
    priorIndex = None

    def previous_index():
        nonlocal priorIndex
        if priorIndex is None:
            priorIndex = _build_index(oldCode, config, removedImports=removedImports)
        return priorIndex

    promiseDigests = {}

    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def':
            return {}
        _tag, path, qualName = owner
        key = (path, old)
        if key not in promiseDigests:
            code = oldCode if old else newCode
            promiseDigests[key] = _module_definitions(code.get(path), promises=True)[1]
        return {
            name[len(qualName):]: digest for name, digest in promiseDigests[key].items()
            if name.endswith(_PROMISE_SUFFIX) and (name == qualName + _PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    setupPaths = set(index['setupRoots']) if index is not None else set()
    registrationChanged = any(
        _is_conftest(path, config) and name.split('[', 1)[0] == '@pytest_plugins'
        for path, name, _status in definitions
    ) or any(_is_conftest(path, config) for path in report['opaque'])
    lostHelper = any(path.startswith(testsPrefix) and not _is_test_file(path, config)
                     for path in oldCode.keys() - newCode.keys())
    if index is not None and (registrationChanged or lostHelper):
        setupPaths.update(previous_index()['setupRoots'])
    setupPromises, setupReview = set(), set()
    if index is not None:
        for path, qualName in bodyOwners:
            if not _declared_guards(index, path, qualName + _PROMISE_SUFFIX)[0]:
                unguarded.append((path, qualName))
    for path, qualName, status in definitions:
        if not path.startswith(testsPrefix):
            if not _is_promise_unit(qualName):
                continue
            productPaths.add(path)
            tests, fallback, silent = set(), False, []
            skipped = set()
            for side in ([index] if status == 'added' else [previous_index(), index]):
                found, broad, missed = _declared_guards(side, path, qualName, skipped)
                tests |= found
                fallback |= broad
                silent.extend(missed)
            selected |= tests
            if qualName == _MODULE_PROMISE_UNIT and skipped - tests:
                trusted[path] = sorted(skipped - tests)
            unguarded.extend(silent)
            if fallback:
                fallbacks.append((path, qualName.removesuffix(_PROMISE_SUFFIX)))
            if not tests:
                unguarded.append((path, qualName.removesuffix(_PROMISE_SUFFIX)))
            continue
        if _is_test_file(path, config):
            if path in newCode:
                selected.add(path)
            continue
        if path in setupPaths:
            if _is_promise_unit(qualName):
                setupPromises.add((path, qualName))
            else:
                setupReview.add((path, qualName))
            continue
        summary = index['modules'].get(_dotted_name(path, config))
        parts = qualName.split('.')
        silent = []
        if qualName.startswith('@'):
            tests, fallback, silent = _unit_guards(index, path, qualName, status)
        elif summary is not None and any(
            summary['kinds'].get('.'.join(parts[:end])) == 'function' for end in range(1, len(parts))
        ):
            continue  # inside a function, whose own hash already covers it
        else:
            tests, fallback = _definition_guards(index, path, qualName, status)
        selected |= tests
        unguarded.extend(silent)
        if fallback:
            fallbacks.append((path, qualName))
        if not tests:
            unguarded.append((path, qualName))
    if changedBindings:
        for path, affected in _changed_exports(previous_index(), index, changedBindings, declarations):
            productPaths.add(path)
            selected |= affected
    opaquePaths = set(report['opaque']) | unknownPython
    opaqueSetup = opaquePaths & setupPaths
    unverified = set()
    for path in sorted(opaquePaths):
        if path in opaqueSetup:
            setupReview.add((path, ''))
        elif _is_test_file(path, config):
            if path in newCode:
                selected.add(path)
        else:
            fallbacks.append((path, ''))
            affected = _opaque_guards(index, path) | _opaque_guards(previous_index(), path)
            affected |= _declared_path_guards(index, path)
            if not path.startswith(testsPrefix):
                productPaths.add(path)
                declared = _is_declared_source(path, config)
                for side in (previous_index(), index):
                    if declared:
                        affected.update(_declared_path_guards(side, path))
                    summary = side['modules'].get(_dotted_name(path, config))
                    if summary is not None:
                        for name in summary['kinds']:
                            affected |= _declared_guards(side, path, name + _PROMISE_SUFFIX)[0]
                oldUnreadable = path in oldCode and _module_definitions(oldCode[path], promises=True)[0]
                if oldUnreadable:
                    # A prior declaration may have disappeared. Known imports and guards
                    # cannot resolve name-only guards against that lost source.
                    for side in (previous_index(), index):
                        affected |= {test for test, summary in side['tests'].items() if summary['promises']}
                        affected |= {test for test in side['opaque'].values() if _is_test_file(test, config)}
                    affected |= {test for test in newCode if _is_test_file(test, config)}
                if not affected:
                    affected |= {test for test in newCode if _is_test_file(test, config)}
            selected |= affected
            if _is_declared_source(path, config):
                unverified.update(affected)
    if setupPromises or opaqueSetup:
        _select_setup_promises(index, previous_index(), oldTree, newTree, setupPromises, opaqueSetup,
                               selected, unguarded, fallbacks)
    _select_for_data(index, dataChanged, proseEdits, selected, unguarded, fallbacks)
    declaredChanges.update(path for path in productPaths if _kind(path, config) == 'declared')
    for path in sorted(declaredChanges | unknownDocuments):
        guards = _declared_path_guards(index, path) | _declared_path_guards(previous_index(), path)
        if path in unknownDocuments:
            unverified.update(guards or {test for test in newCode if _is_test_file(test, config)})
            fallbacks.append((path, ''))
        elif not guards:
            unguarded.append((path, ''))
        selected.update(guards)
    selected.update(unverified)
    # Broad tests reach declared package behavior and watched data the import map cannot see.
    broad = tuple(config['testsPrefix'] + folder + '/' for folder in config['broad_folders'])
    packagePrefix = config['packagePrefix']
    triggers = [
        path for path in changedPaths
        if path not in proseEdits and (
            _kind(path, config) in ('plain', 'listed') and (path in dataChanged or path in productPaths)
            or packagePrefix and path.startswith(packagePrefix) and (path in productPaths or path in dataChanged))
    ]
    if index is not None and broad and triggers:
        found = {path for path in index['tests'] if path.startswith(broad)}
        selected |= found
        if found:
            fallbacks.append((triggers[0], ''))
    selected.update(path for path in edited if path not in oldCode)  # a new test file runs itself
    guardOnly = _select_guard_edits(oldCode, newCode, edited, selected, dataChanged, config)
    selected.intersection_update(newCode)
    if changedPaths or config.get('plugins'):
        affected, pluginUnverified, pluginGuarded = _edited_owner_tests(oldTree, newTree, config)
        selected.update(affected)
        unverified.update(pluginUnverified)
        unguarded = [unit for unit in unguarded if unit[1] or unit[0] not in pluginGuarded]
    if config.get('plugins'):
        edited = sorted(set(edited) | {
            path for path in changedPaths if path in newTree and _source_plugin(path, config) is not None
            and test_plugin(path, config) in config['plugins']})
    printable = sorted(path for path in selected if _is_test_file(path, config) and path.isprintable())
    return {
        'selected': printable,
        'guard_only': guardOnly,
        'unverified': sorted(unverified & set(printable)),
        'edited': edited,
        'changed': report['definitions'],
        'unguarded': sorted(set(unguarded)),
        'fallbacks': sorted(set(fallbacks)),
        'trusted': trusted,
        'setupReview': sorted(setupReview),
        'notAnalyzed': notAnalyzed,
        'notPrinted': sorted(selected - set(printable)),
        'opaque': sorted(index['opaque'].values()) if index else [],
        'worktreeLimited': bool(worktreeLimited),
    }


def _sha256(text):
    """Return the SHA-256 of text as hex."""
    return hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()


def _span(node):
    """Return the first and last line of a statement, a definition's decorators included."""
    return min([node.lineno, *(item.lineno for item in getattr(node, 'decorator_list', ()))]), node.end_lineno


def _bound_names(node):
    """Return the names a module-level statement binds, as the selector's module units name them."""
    if isinstance(node, _DEFINITION_TYPES):
        return (node.name,)
    if isinstance(node, ast.Import):
        return tuple(alias.asname or alias.name.split('.')[0] for alias in node.names)
    if isinstance(node, ast.ImportFrom):
        return tuple(alias.asname or alias.name for alias in node.names if alias.name != '*')
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        names = _assigned(node)
        if names:
            return tuple(dict.fromkeys(names))
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        if all(isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) for target in targets):
            return tuple(dict.fromkeys(target.value.id for target in targets))
    return ()


@_source_fact
def _source_layout(rawBytes):
    """Return the lines of a source file and where its names are bound, or None if it cannot be parsed.

    The result is a dict: ``lines`` (bytes, newline-normalized), ``tree``,
    ``source`` (the newline-normalized bytes), ``named`` (``[(names, first line, last line)]`` for each statement outside
    function and class bodies that binds names) and ``qualified`` (``{qualified
    definition name: [(first line, last line)]}``).
    """
    if rawBytes is None or len(rawBytes) > _SIZE_LIMIT_BYTES:
        return None
    normalized = _normalize_newlines(rawBytes)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = _source_tree(normalized)
            named = [
                (frozenset(names), *_span(node)) for node in _walk_statements(tree.body)
                if hasattr(node, 'lineno') and (names := _bound_names(node))
            ]
            qualified = {}
            for qualName, node in _collect_definitions(tree.body, '', []):
                qualified.setdefault(qualName, []).append(_span(node))
    except _OPAQUE_ERRORS:
        return None
    return {'lines': normalized.split(b'\n'), 'tree': tree, 'named': named, 'qualified': qualified,
            'source': normalized}


def _lines_hash(lines, numbers, source=None):
    """Return the SHA-256 of the numbered lines (1-based), in file order.

    With ``source`` (the file's normalized bytes) the lines are taken without comments and blank lines
    (``_comment_free_lines``) when the file allows it.
    """
    stripped = None if source is None else _comment_free_lines(source)
    if stripped is not None:
        text = '\n'.join(stripped[number - 1] for number in sorted(numbers) if stripped[number - 1] is not None)
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    return hashlib.sha256(b'\n'.join(lines[number - 1] for number in sorted(numbers))).hexdigest()


def _line_groups(layout):
    """Partition a file's lines into entries, so that every line is in exactly one.

    Returns ``({frozenset of names: set of line numbers}, rest line numbers)``.
    Statements that bind the same names form one entry, and statements that
    share a line form one entry named by all their names. ``rest`` is every
    code line no name covers. A blank or comment-only line outside every
    statement goes with the entry of the code line above it (``rest`` when
    that line is in ``rest`` or there is none), so adding or removing a
    function does not change its neighbours.
    """
    groups = {}
    for names, first, last in layout['named']:
        groups.setdefault(names, set()).update(range(first, last + 1))
    while True:
        owner, clash = {}, None
        for names, covered in groups.items():
            for number in covered:
                if owner.setdefault(number, names) != names:
                    clash = (owner[number], names)
                    break
            if clash:
                break
        if clash is None:
            break
        merged = groups.pop(clash[0]) | groups.pop(clash[1])
        key = clash[0] | clash[1]
        groups[key] = groups.get(key, set()) | merged
    rest = set()
    current = None
    for number, line in enumerate(layout['lines'], 1):
        if number in owner:
            current = owner[number]
        elif line.strip() and not line.lstrip().startswith(b'#'):
            current = None
            rest.add(number)
        elif current is None:
            rest.add(number)
        else:
            groups[current].add(number)
    return groups, rest


def _owner_hash(layout, name):
    """Return the SHA-256 of the lines of the owner ``name`` (qualified, or a bound name), or None.

    The lines are taken without comments and blank lines when the file allows it (``_comment_free_lines``).
    """
    spans = set(layout['qualified'].get(name, ()))
    spans.update((first, last) for names, first, last in layout['named'] if name in names)
    if not spans:
        return None
    numbers = [number for first, last in sorted(spans) for number in range(first, last + 1)]
    stripped = _comment_free_lines(layout['source'])
    if stripped is not None:
        text = '\n'.join(stripped[number - 1] for number in numbers if stripped[number - 1] is not None)
        return hashlib.sha256(text.encode('utf-8')).hexdigest()
    return hashlib.sha256(b'\n'.join(layout['lines'][number - 1] for number in numbers)).hexdigest()


def _test_hash(raw, layout):
    """Return the SHA-256 of a test file without its module docstring, or of all of it if it reads ``__doc__``.

    Comments and blank lines are removed first (``_comment_free_lines``; a file that allows no removal is hashed
    as it is), then the docstring is cut from what is left, so a comment-only or blank-line-only edit changes
    nothing.
    """
    normalized = _normalize_newlines(raw)
    tree = layout['tree']
    text = _comment_free_text(normalized)
    if text is not None:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                tree = _source_tree(text.encode('utf-8'))
            normalized = text.encode('utf-8')
        except _OPAQUE_ERRORS:
            tree = layout['tree']
    first = tree.body[0] if tree.body else None
    if b'__doc__' in raw or not (
        isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)
    ):
        return hashlib.sha256(normalized).hexdigest()
    starts = [0]
    for line in normalized.split(b'\n'):
        starts.append(starts[-1] + len(line) + 1)
    start = starts[first.lineno - 1] + first.col_offset
    end = starts[first.end_lineno - 1] + first.end_col_offset
    return hashlib.sha256(normalized[:start] + normalized[end:]).hexdigest()


def _blob_of(path, ids):
    """Return the 40-hex blob id inside a path's id value."""
    return ids.get(path, '').rpartition(':')[2]


def _fixture_kinds(tree):
    """Return ``{name: 'fixture' | 'autouse' | 'hook'}`` for the fixtures and ``pytest_`` hooks of a setup module."""
    kinds = {}
    fixtures = _fixture_args(tree)
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name in fixtures:
            autouse = any(
                isinstance(decorator, ast.Call) and any(
                    keyword.arg == 'autouse' and isinstance(keyword.value, ast.Constant) and keyword.value.value is True
                    for keyword in decorator.keywords)
                for decorator in node.decorator_list)
            kinds[node.name] = 'autouse' if autouse else 'fixture'
        elif node.name.startswith('pytest_'):
            kinds[node.name] = 'hook'
    return kinds


def _nests_outside_functions(summary, name, qualName):
    """Return True if ``qualName`` is nested in the top-level ``name`` with no function between them."""
    if not qualName.startswith(name + '.'):
        return False
    parts = qualName.split('.')
    return all(summary['kinds'].get('.'.join(parts[:end])) == 'class' for end in range(1, len(parts)))


def _support_entries(index, path, raw, ids, closures, edges, testPaths, opaque):
    """Yield ``(entry name, value, holders)`` for one non-test Python file under the tests root.

    There is one entry for each name the file binds at its top level (names
    bound together, or on one line, share an entry), plus ``@rest`` for the
    lines no name covers. A file that cannot be parsed has ``@rest`` alone.
    """
    from_coverage = _coverage_module()._explicit
    setup = path in index['setupRoots']
    below = set()
    for conftest in index['setupRoots'].get(path, ()):
        below |= _tests_below(index, conftest)
    fileGuards = _declared_path_guards(index, path)
    dotted = _dotted_name(path, index['config'])
    summary = index['modules'].get(dotted)
    layout = _source_layout(raw) if summary is not None and path not in opaque else None
    prefix = f'support:{path}::'
    if summary is None or layout is None:
        holders = _opaque_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
        if setup:
            folders = tuple(root.rsplit('/', 1)[0] + '/' for root in index['setupRoots'].get(path, ()))
            possible = {test for test, found in index['tests'].items() if found['promises'] or test in _declared_path_guards(index, path)}
            possible.update(opaque for opaque in index['opaque'].values())
            holders |= below | {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        yield prefix + '@rest', 'opaque:' + _blob_of(path, ids), holders
        return
    kinds = _fixture_kinds(layout['tree']) if setup else {}
    groups, rest = _line_groups(layout)

    def direct(name):
        if kinds.get(name) == 'fixture':
            return {test for test, closure in closures().items() if name in closure}
        return below

    def holders_of(name):
        tests = set(from_coverage(edges, (path, name)))
        for qualName in summary['kinds']:
            if qualName.startswith(name + '.'):
                tests |= from_coverage(edges, (path, qualName))
        if setup:
            if name in kinds or name not in summary['topDefs']:
                return tests | direct(name)
            reached = {name}
            grown = True
            while grown:
                grown = False
                for qualName, refs in summary['refs'].items():
                    top = qualName.split('.')[0]
                    if top not in reached and refs & reached:
                        reached.add(top)
                        grown = True
            for other in reached - {name}:
                if other in kinds:
                    tests |= direct(other)
            return tests
        nested = [name, *(qualName for qualName in summary['kinds'] if _nests_outside_functions(summary, name, qualName))]
        if name in summary['kinds']:
            for qualName in nested:
                tests |= _definition_guards(index, path, qualName, 'changed')[0]
        if name in summary['topNames'] or name in summary['imports']:
            tests |= _unit_guards(index, path, '@' + name, 'changed')[0]
            if name == '__all__':
                for exported in sorted(summary['exports']):
                    tests |= _unit_guards(index, path, f'@__all__[{exported!r}]', 'changed')[0]
        for qualName in [name, *(q for q in summary['kinds'] if q.startswith(name + '.'))]:
            tests |= _deleted_guards(index, path, qualName)
        return tests

    for names, numbers in sorted(groups.items(), key=lambda item: sorted(item[0])):
        holders = set()
        for name in names:
            holders |= holders_of(name)
        yield prefix + ','.join(sorted(names)), _lines_hash(layout['lines'], numbers, layout['source']), holders
    holders = _module_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
    if b'__doc__' in raw:
        holders |= _unit_guards(index, path, '@__doc__', 'changed')[0]
    if setup:
        holders |= below
    yield prefix + '@rest', _lines_hash(layout['lines'], rest, layout['source']), holders


def _guarded_content(token, ids, config, tracked, tree=None):
    """Return a hash of the tracked file or folder a guard names, or None if there is none.

    This is for a guard that has no promise block to resolve to. A file's value is
    its Git blob id; a folder (a token ending in ``/``) gets a hash of the sorted
    ``(path, blob id)`` pairs of the tracked files under it. The blob id comes from
    ``ids`` when the path is listed there, else from the working file. ``tracked``
    caches the ``HEAD`` listing across calls. A name that is not tracked, or has no
    readable file, gives None, so the entry stays ``unresolved``. A ``.py`` file's value is the hash of its
    source without comments and blank lines (``_stable_hash``; its source is read from ``tree`` or from the
    working file, one read more per guarded Python file); any other file keeps its blob id.
    """
    root = config.get('root')
    if root is None:
        return None
    if 'paths' not in tracked:
        try:
            sha = _verify_revision(root, 'HEAD')
            tracked['paths'] = set() if sha is None else set(_list_revision(root, sha))
        except (OSError, RuntimeError):
            tracked['paths'] = set()
    folder = token.endswith('/')
    names = sorted(path for path in tracked['paths'] if path.startswith(token)) if folder else (
        [token] if token in tracked['paths'] else [])
    pairs = []
    for path in names:
        python = path.endswith('.py')
        if path in ids:
            raw = (tree or {}).get(path)
            if python and raw is None:
                found = _read_tracked(root, path, True)
                raw = None if found is None else found[1]
            pairs.append([path, _stable_hash(path, raw, _blob_of(path, ids))])
            continue
        found = _read_tracked(root, path, python)
        if found is not None:
            pairs.append([path, _stable_hash(path, found[1], found[0])])
    if not pairs:
        return None
    return pairs[0][1] if not folder else _sha256(json.dumps(pairs))


def _add_plugin_keys(keys, tree, ids, config, declarations, unreadable, guards, edges):
    """Join plugin declarations to per-file keys using the same resolved guard map as coverage."""
    def file_value(path):
        if path not in tree or _kind(path, config) is None:
            return 'unresolved'
        if path in unreadable:
            return 'unverified:' + _blob_of(path, ids)
        return _stable_hash(path, tree[path], ids[path])

    for test, files in guards.items():
        keys[test] = {'graph:key': '1', 'plugin:test:' + test: file_value(test)}
        keys[test].update(('plugin:file:' + path, file_value(path)) for path in files)
    for caller, declaration in declarations.items():
        tests = edges.get((caller, ''), ())
        if not tests:
            continue
        for callee in declaration.calls:
            value = file_value(callee)
            if value != 'unresolved' and not value.startswith('unverified:'):
                source = declarations.get(callee)
                if source is not None:
                    value = _sha256(json.dumps(source.promises))
                elif _is_code_path(callee, config):
                    refused, _ = _module_definitions(tree[callee], promises=True)
                    value = ('unverified:' + _blob_of(callee, ids) if refused else
                             _sha256(json.dumps(_block_digests(tree[callee]), sort_keys=True)))
                else:
                    value = 'unresolved'
            for test in tests:
                keys[test]['plugin:promise:' + callee] = value


@_reuse_source_analysis()
def result_keys(tree, ids, config):
    """Return ``{test path: {entry: value}}``: what each test file's saved result rests on.

    ``tree`` and ``ids`` are as ``read_worktree`` and ``read_revision`` return them.

    Promises:
    - Each test file's key describes the inputs it guards and uses in the supplied tree.
    - Comparable input hashes come from the source or Git blob IDs. They do
      not depend on Python's syntax tree dump format.
    """
    codeTree = {path: raw for path, raw in tree.items() if _is_code_path(path, config)}
    allPaths = {path for path in tree if _kind(path, config) is not None}
    dataPaths = sorted(path for path in allPaths if _is_data(path, config) and _kind(path, config) != 'declared')
    needles = {_needle(path, config) for path in dataPaths}
    index = _build_index(codeTree, config, needles)
    index['added'] = set()
    opaque = set(index['opaque'].values()) | {
        path for path, raw in codeTree.items() if _module_definitions(raw, promises=False)[0]}
    index['retainedModules'] = set(codeTree) - opaque
    testPaths = sorted(path for path in codeTree if _is_test_file(path, config))
    testSet = set(testPaths)
    keys = {path: {'graph:key': '1'} for path in testPaths}
    broad = [path for path in testPaths if path.startswith(
        tuple(config['testsPrefix'] + folder + '/' for folder in config['broad_folders']))]
    broadEntries = []
    packagePrefix = config['packagePrefix']

    def put(entry, value, holders, path=None):
        for test in sorted(holders & testSet):
            keys[test][entry] = value
        kind = _kind(path, config) if path is not None else None
        if path is not None and (kind in ('plain', 'listed') or packagePrefix and path.startswith(packagePrefix)):
            broadEntries.append((entry, value))

    # The test files' own entries.
    for path in testPaths:
        raw = codeTree[path]
        layout = None if path in opaque else _source_layout(raw)
        declaration = None if layout is None else _guard_declaration(raw, config)
        blob = _blob_of(path, ids)
        keys[path]['test:' + path] = 'opaque:' + blob if layout is None else _test_hash(raw, layout)
        keys[path]['guards:' + path] = 'opaque:' + blob if declaration is None else _sha256(json.dumps(
            [sorted(declaration[0]), sorted(declaration[1]), sorted(declaration[2])]))

    # Promise blocks and the public names that carry them.
    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def' or owner[1] in opaque:
            return {}
        _tag, ownerPath, qualName = owner
        return {
            name[len(qualName):]: digest for name, digest in _block_digests(codeTree.get(ownerPath)).items()
            if name.endswith(_PROMISE_SUFFIX) and (name == qualName + _PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    emptyIndex = _build_index({}, config)
    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']):
            continue
        declared = _kind(path, config) == 'declared'
        if path in opaque:
            value = ('unverified:' + _blob_of(path, ids) if declared and _refused_source(codeTree[path])
                     else _stable_hash(path, codeTree[path], ids[path]))
            put('opaque:' + path, value, testSet, path)
            continue
        for unit, digest in _block_digests(codeTree[path]).items():
            tests = _declared_guards(index, path, unit)[0]
            if declared:
                tests = tests | _declared_path_guards(index, path)
            put(f'promise:{path}::{unit.removesuffix(_PROMISE_SUFFIX)}', digest, tests, path)
        summary = index['modules'].get(_dotted_name(path, config))
        if summary is None:
            continue
        for name in sorted(summary['exports'] | {name for name in summary['imports'] if _is_public(name)}):
            owner = _resolve_member(index, _dotted_name(path, config), name, set())
            tests = _export_guards(index, emptyIndex, path, name, declarations)
            if tests is None:
                continue
            binding = summary['imports'].get(name)
            put(f'export:{path}::{name}', _sha256(json.dumps(
                [[list(binding) if binding else None, name in summary['exports']], owner[1], owner[2],
                 sorted(declarations(owner, old=True).items())])), tests, path)

    # Markdown in a declared root.
    for path in sorted(allPaths):
        if _kind(path, config) != 'declared' or path.endswith('.py'):
            continue
        raw = tree[path]
        guards = _declared_path_guards(index, path)
        if not path.lower().endswith('.md'):
            put('declared:' + path, ids[path], guards)
            continue
        try:
            document = None if _refused_source(raw) else _read_document(raw, notebook=False)
            value = 'unverified:' + _blob_of(path, ids) if _refused_source(raw) else (
                'none' if document is None else _sha256(document[0]))
        except _OPAQUE_ERRORS:
            value = 'unverified:' + _blob_of(path, ids)
        put('declared:' + path, value, guards or (testSet if value.startswith('unverified:') else set()))

    # Whole files, owners and tokens a test names.
    coverage = _coverage_module()
    declarations, unreadable = _plugin_declarations(tree, config)
    pluginGuards = _plugin_test_guards(tree, config, declarations) if config.get('plugins') else {}
    edges, _resolutions, _tokens, issues = coverage._index_guards(
        index, allPaths, coverage._owner_names(index), plugin_guards=pluginGuards)
    layouts = {}
    for (ownerPath, ownerName), tests in sorted(edges.items()):
        if ownerName == '':
            put(f'file:{ownerPath}', _stable_hash(ownerPath, codeTree.get(ownerPath), ids[ownerPath]), tests)
            if ownerPath in unreadable:
                put(f'plugin:file:{ownerPath}', 'unverified:' + _blob_of(ownerPath, ids), tests)
            continue
        if ownerPath not in layouts:
            layouts[ownerPath] = None if ownerPath in opaque else _source_layout(codeTree.get(ownerPath))
        layout = layouts[ownerPath]
        digest = None if layout is None else _owner_hash(layout, ownerName)
        put(f'body:{ownerPath}::{ownerName}', digest or _sha256(ids.get(ownerPath, '')), tests)
    tracked = {}
    for kind, test, token in sorted(issues):
        if kind in ('unresolved-guard', 'ambiguous-guard', 'unreadable-guard') and test in keys:
            value = _guarded_content(token, ids, config, tracked, tree) if kind == 'unresolved-guard' else None
            keys[test]['guard:' + token] = value or 'unresolved'

    # Data files.
    for path in dataPaths:
        found, _broad = _data_guards(index, path, tree[path].startswith(_MARKDOWN_FILE))
        put('data:' + path, ids[path], found, path if not tree[path].startswith(_MARKDOWN_FILE) else None)

    # Helpers, fixtures and plugins under the tests root.
    closures = {}

    def fixture_closures():
        if not closures:
            closures.update({test: _fixture_closure(index, summary['fixtureNames'])
                             for test, summary in index['tests'].items()})
        return closures

    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']) and not _is_test_file(path, config):
            for entry, value, holders in _support_entries(
                    index, path, codeTree[path], ids, fixture_closures, edges, testPaths, opaque):
                put(entry, value, holders)

    for test in broad:
        keys[test].update(broadEntries)
    _add_plugin_keys(keys, tree, ids, config, declarations, unreadable, pluginGuards, edges)
    return keys


def key_mismatch(stored, current):
    """Return the sorted names of the entries in which two keys differ.

    An entry that is in only one key differs. An entry of ``current`` whose value
    is ``unresolved`` or starts with ``unverified:`` always differs, since it
    cannot be compared.
    """
    names = {name for name in stored.keys() | current.keys() if stored.get(name) != current.get(name)}
    names.update(
        name for name, value in current.items() if value == 'unresolved' or value.startswith('unverified:'))
    return sorted(names)


def read_revision(root, sha, config):
    """Return ``(tree, ids)`` for one commit, as ``select`` builds its newer side, or None.

    Every Git call is local: it fetches nothing and honors no replace ref. None
    unless ``sha`` is a 40-hex commit id that Git returns unchanged, or if Git
    fails. A blob over the size limit reads as an unparseable stand-in.
    """
    if not isinstance(sha, str) or not re.fullmatch(_HEX40, sha):
        return None
    try:
        if _verify_revision(root, sha, local=True) != sha:
            return None
        listing = _list_revision(root, sha, exact=True, local=True)
        _old, tree = _build_trees(root, {}, listing, False, config, local=True)
    except (OSError, RuntimeError):
        return None
    ids = {}
    for path, (blobId, content) in listing.items():
        ids[path] = blobId if _is_code_path(path, config) else _data_value(path, blobId, content).decode('ascii')
    for path, raw in tree.items():
        if len(raw) > _SIZE_LIMIT_BYTES:
            tree[path] = b'\0oversized ' + ids[path].rpartition(':')[2].encode('ascii')
    return tree, ids


def failure_spread(tree, failedFiles, config):
    """Return the test files that guard the direct users of what a failed file guards.

    Every definition of the package and the test helpers is asked which test
    files guard it; those that a failed file guards are kept, and the union of
    ``_spread_guards`` over their top-level names is returned, one level, minus
    the failed files themselves.

    Parameters
    ----------
    tree : dict
        ``{path: bytes}`` as ``read_worktree`` returns it.
    failedFiles : iterable of str
        Test paths that failed.
    config : dict
        What ``load_config`` returned for this command.

    Returns
    -------
    list of str
        Sorted, printable test paths.
    """
    failed = set(failedFiles)
    index = _build_index({path: raw for path, raw in tree.items() if _is_code_path(path, config)}, config)
    spread = set()
    for summary in index['modules'].values():
        path = summary['path']
        if _is_test_file(path, config) or _is_conftest(path, config):
            continue
        tops = {
            qualName.split('.')[0] for qualName in summary['refs']
            if _guards(index, path, qualName) & failed
        }
        for top in tops:
            spread |= _spread_guards(index, path, top)[0]
    if config.get('plugins'):
        declarations, _ = _plugin_declarations(tree, config)
        guards = _plugin_test_guards(tree, config, declarations)
        paths = {path for path in tree if _kind(path, config) is not None}
        coverage = _coverage_module()
        edges, _, _, _ = coverage._index_guards(
            index, paths, coverage._owner_names(index), plugin_guards=guards)
        failedInputs = {path for (path, _), tests in edges.items() if tests & failed}
        for caller, declaration in declarations.items():
            if failedInputs.intersection(declaration.calls):
                spread.update(edges.get((caller, ''), ()))
    return sorted(
        path for path in spread - failed
        if _is_test_file(path, config) and path.isprintable()
    )


def _safe(text):
    """Return a path that is safe to show in a terminal."""
    return text if text.isprintable() else ascii(text)


_CONFIG_LIMIT = 64 * 1024
_CONFIG_STRING = 100
_CONFIG_LIST = 32
_CONFIG_KINDS = {'package': 'walked', 'tests': 'walked', 'code': 'code', 'plain': 'plain',
                 'listed': 'listed', 'declared': 'declared'}
_OPTIONAL_CONFIG_KEYS = {'watched_distributions', 'unread_folders', 'unread_files', 'text_guards', 'pythonpath',
                         'plugins'}
_CONFIG_KEYS = {
    'roots': list, 'root_files': list, 'reexport_module': str, 'dispatch_file': str, 'dispatch_prefix': str,
    'skip_marker': str, 'skip_folder': str, 'skip_plugin': str, 'guard_marker': str,
    'pytest_config': str, 'canary_folders': list, 'broad_folders': list, 'program_folders': list, 'home_files': list,
    'deps_skip_extras': list, 'deps_skip_packages': list, 'programs': list,
}
# Table keys that only steer what the selector reads or which files a canary runs. They cannot change a
# test's result, so the environment fingerprint's settings hash leaves them out.
_CLERICAL_KEYS = frozenset({'unread_folders', 'unread_files', 'canary_folders', 'broad_folders', 'text_guards',
                            'root_files', 'home_files'})
_NAME = r'[A-Za-z_][A-Za-z0-9_]{0,99}'
_PROGRAM_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]{0,39}'
_FOLDER_PART = r'[A-Za-z0-9_][A-Za-z0-9._-]*'
_HOME_PART = r'\.?[A-Za-z0-9_][A-Za-z0-9._-]*'
_DEPS_NAME = r'[A-Za-z0-9][A-Za-z0-9._-]*'
_OPERATORS = ('and', 'or', 'not')


def _config_text(value, key, pattern, empty=False):
    """Return ``value`` if it is text of at most 100 characters that fully matches ``pattern``.

    ``empty`` also accepts ``''`` (the feature is off). Anything else raises ``ValueError`` naming ``key``.
    """
    if not isinstance(value, str) or len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: must be text of at most {_CONFIG_STRING} characters')
    if not value:
        if empty:
            return value
        raise ValueError(f'{key}: must not be empty')
    if not re.fullmatch(pattern, value) or value in _OPERATORS and pattern == _NAME:
        raise ValueError(f'{key}: {_safe(value)[:60]!r} does not follow the rule for its kind')
    return value


def _config_path(value, key, home=False, empty=False):
    """Return the ``/``-separated parts of a folder or file path the table names.

    Each part is a plain name (a repository part may not start with ``.``; a home part may, but not
    ``.git``), not ending in ``.``, not a reserved device name; the path has no leading or trailing ``/``.
    """
    if empty and value == '':
        return []
    if not isinstance(value, str):
        raise ValueError(f'{key}: must be text')
    parts = value.split('/')
    for part in parts:
        _config_text(part, key, _HOME_PART if home else _FOLDER_PART)
        if (part.endswith('.') or part.split('.', 1)[0].rstrip(' ').upper() in _RESERVED_NAMES
                or home and part.casefold() == '.git'):
            raise ValueError(f'{key}: {_safe(part)[:60]!r} is not allowed in a path')
    if len(value) > _CONFIG_STRING:
        raise ValueError(f'{key}: a path may hold at most {_CONFIG_STRING} characters')
    return parts


def _config_entries(value, key, keys, limit=_CONFIG_LIST):
    """Return the entries of a list of tables, each holding only ``keys`` (a dict of name to required)."""
    if not isinstance(value, list) or len(value) > limit or not all(isinstance(entry, dict) for entry in value):
        raise ValueError(f'{key}: must be a list of at most {limit} tables')
    for entry in value:
        extra = set(entry) - set(keys)
        if extra:
            raise ValueError(f'{key}: unknown key {_safe(str(sorted(extra)[0]))[:60]!r}')
        missing = [name for name, required in keys.items() if required and name not in entry]
        if missing:
            raise ValueError(f'{key}: an entry has no {missing[0]}')
    return value


def _validate_plugins(table, testsPath):
    """Check plugin names, scopes and tracked input names as data."""
    plugins = table.get('plugins', {})
    if not isinstance(plugins, dict) or len(plugins) > len(test_graph_plugins.PLUGINS):
        raise ValueError('plugins: must be a table of registered plugin settings')
    skip = table['skip_folder']
    scopes = []
    for name, entry in plugins.items():
        plugin = test_graph_plugins.PLUGINS.get(name)
        if plugin is None or plugin.declarations is None:
            raise ValueError('plugins: an unregistered native plugin was named')
        label = 'plugins.' + name
        if not isinstance(entry, dict) or set(entry) != {'tests', 'setup', 'canaries'}:
            raise ValueError(f'{label}: supply only tests, setup and canaries')
        prefix = '/'.join(_config_path(entry['tests'], label + '.tests')) + '/'
        if not prefix.startswith(testsPath + '/') or any(
                prefix.casefold().startswith(other) or other.startswith(prefix.casefold()) for other in scopes):
            raise ValueError(f'{label}.tests: use a distinct scope inside the tests root')
        scopes.append(prefix.casefold())
        setup = '/'.join(_config_path(entry['setup'], label + '.setup'))
        reserved = {table['pytest_config'], *table.get('unread_files', ())}
        if (not setup.endswith(plugin.declaration_extension) or plugin.test_name(setup.rsplit('/', 1)[-1])
                or setup in reserved or any(setup.startswith(folder + '/') for folder in table.get('unread_folders', ()))):
            raise ValueError(f'{label}.setup: use a readable plugin source file outside test discovery')
        canaries = entry['canaries']
        if not isinstance(canaries, list) or not 0 < len(canaries) <= _CONFIG_LIST:
            raise ValueError(f'{label}.canaries: name one or more test files (at most {_CONFIG_LIST})')
        for path in canaries:
            _config_path(path, label + '.canaries')
            if (not path.startswith(prefix) or not plugin.test_name(path.rsplit('/', 1)[-1])
                    or path in table.get('unread_files', ())
                    or any(path.startswith(folder + '/') for folder in table.get('unread_folders', ()))
                    or skip and path.casefold().startswith(f'{testsPath}/{skip}/'.casefold())):
                raise ValueError(f'{label}.canaries: use test files within the plugin scope')
        if len({path.casefold() for path in canaries}) != len(canaries):
            raise ValueError(f'{label}.canaries: test files must be distinct')


def _validate_table(table):
    """Raise ``ValueError`` naming the key unless ``table`` follows every rule of the configuration table.

    The rules are the plan's Validation paragraph; this checks values only (no file is looked at).
    """
    if not isinstance(table, dict):
        raise ValueError('[tool.test_graph] must be a table')
    for key in table:
        if key not in _CONFIG_KEYS and key not in _OPTIONAL_CONFIG_KEYS:
            raise ValueError(f'unknown key {_safe(str(key))[:60]!r}')
    for key, kind in _CONFIG_KEYS.items():
        if key not in table:
            raise ValueError(f'{key}: the key is absent')
        if not isinstance(table[key], kind) or isinstance(table[key], bool):
            raise ValueError(f'{key}: must be {"text" if kind is str else "a list"}')
    key = 'watched_distributions'
    watched = table.get(key, [])
    if not isinstance(watched, list) or len(watched) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} names')
    for value in watched:
        _config_text(value, key, r'[a-z][a-z0-9_]*')
    if len(set(watched)) != len(watched):
        raise ValueError(f'{key}: names must be unique')
    key = 'unread_folders'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in unread:
        _config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: folders must be unique')
    key = 'unread_files'
    unread = table.get(key, [])
    if not isinstance(unread, list) or len(unread) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} files')
    for value in unread:
        _config_path(value, key)
    if len(set(unread)) != len(unread):
        raise ValueError(f'{key}: files must be unique')
    key = 'pythonpath'
    extra = table.get(key, [])
    if not isinstance(extra, list) or len(extra) > _CONFIG_LIST:
        raise ValueError(f'{key}: must be a list of at most {_CONFIG_LIST} folders')
    for value in extra:
        _config_path(value, key)
    if len(set(extra)) != len(extra):
        raise ValueError(f'{key}: folders must be unique')
    if not isinstance(table.get('text_guards', True), bool):
        raise ValueError('text_guards: must be true or false')
    for key in ('root_files', 'canary_folders', 'broad_folders', 'program_folders', 'home_files', 'deps_skip_extras',
                'deps_skip_packages'):
        if len(table[key]) > _CONFIG_LIST:
            raise ValueError(f'{key}: at most {_CONFIG_LIST} entries')
    roots = _config_entries(table['roots'], 'roots', {'path': True, 'kind': True, 'name': False}, 16)
    if not roots:
        raise ValueError('roots: at least one root is needed')
    seen = []
    for entry in roots:
        parts = _config_path(entry['path'], 'roots')
        if not isinstance(entry['kind'], str) or entry['kind'] not in _CONFIG_KINDS:
            raise ValueError(f'roots: the kind must be one of {", ".join(_CONFIG_KINDS)}')
        if (entry['kind'] == 'package') != ('name' in entry):
            raise ValueError('roots: only the package root has a name, and it must')
        if 'name' in entry:
            _config_text(entry['name'], 'roots', _NAME)
            if len(parts) != 1:
                raise ValueError('roots: the package path must be one folder name')
        seen.append('/'.join(parts).casefold() + '/')
    kinds = [entry['kind'] for entry in roots]
    if kinds.count('package') > 1 or kinds.count('tests') != 1 or not ({'package', 'code'} & set(kinds)):
        raise ValueError('roots: one tests root, at most one package root, and at least one package or code root')
    for index, prefix in enumerate(seen):
        if any(prefix.startswith(other) or other.startswith(prefix) for other in seen[:index]):
            raise ValueError('roots: no root may be inside, or equal to, another')
    _config_text(table['reexport_module'], 'reexport_module', _NAME, empty=True)
    if 'package' not in kinds:
        for key in ('reexport_module', 'dispatch_file'):
            if table[key]:
                raise ValueError(f'{key}: must be empty without a package root')
    if table['dispatch_file'] and not _config_path(table['dispatch_file'], 'dispatch_file')[-1].endswith('.py'):
        raise ValueError('dispatch_file: must end in .py')
    _config_text(table['dispatch_prefix'], 'dispatch_prefix', _NAME, empty=True)
    if bool(table['dispatch_file']) != bool(table['dispatch_prefix']):
        raise ValueError('dispatch_prefix: empty exactly when dispatch_file is empty')
    for key in ('skip_marker', 'skip_plugin', 'guard_marker'):
        _config_text(table[key], key, _NAME, empty=True)
    if len(_config_path(table['pytest_config'], 'pytest_config')) != 1:
        raise ValueError('pytest_config: must be a file name in the root')
    taken = {entry['path'].split('/')[0].casefold() for entry in roots} | {table['pytest_config'].casefold()}
    for name in table['root_files']:
        if len(_config_path(name, 'root_files')) != 1 or name.casefold() in taken:
            raise ValueError('root_files: use distinct file names in the root that do not match other roots or pytest_config')
        taken.add(name.casefold())
    skip = '/'.join(_config_path(table['skip_folder'], 'skip_folder', empty=True)).casefold()
    testsPath = next(entry['path'] for entry in roots if entry['kind'] == 'tests')
    _validate_plugins(table, testsPath)
    if not table['canary_folders'] and not table.get('plugins'):
        raise ValueError('canary_folders: at least one folder')
    for folder in table['canary_folders']:
        name = '/'.join(_config_path(folder, 'canary_folders')).casefold()
        if skip and (name == skip or name.startswith(skip + '/')):
            raise ValueError('canary_folders: a canary folder may not be inside the skip folder')
    for folder in table['broad_folders']:
        _config_path(folder, 'broad_folders')
    for folder in table['program_folders']:
        _config_path(folder, 'program_folders', home=True)
    fileNames = [_config_path(name, 'home_files', home=True)[-1].casefold() for name in table['home_files']]
    if len(set(fileNames)) != len(fileNames):
        raise ValueError('home_files: the file names must differ')
    for name in table['deps_skip_extras']:
        _config_text(name, 'deps_skip_extras', _DEPS_NAME)
    for name in table['deps_skip_packages']:
        _config_text(name, 'deps_skip_packages', _DEPS_NAME + r'\*?')
    programs = _config_entries(table['programs'], 'programs', {'name': True, 'marker': False})
    names = [_config_text(entry['name'], 'programs', _PROGRAM_NAME).casefold() for entry in programs]
    if len(set(names)) != len(names) or any(
            name.split('.', 1)[0].rstrip(' ').upper() in _RESERVED_NAMES for name in names):
        raise ValueError('programs: names must differ ignoring case and not be a device name')
    markers = [_config_text(entry['marker'], 'programs', _NAME) for entry in programs if 'marker' in entry]
    if len(set(markers)) != len(markers) or set(markers) & {table['skip_marker'], table['guard_marker']}:
        raise ValueError('programs: markers must differ from each other and from the skip and guard markers')
    if table['skip_marker'] and table['skip_marker'] == table['guard_marker']:
        raise ValueError('guard_marker: must differ from skip_marker')


def _exact_entry(pathBase, parts, key, isFile=False):
    """Check that each part is the exact name (case too) of an entry of its parent; return the path.

    Every part must be a real folder (no link or junction); the last must be a regular, non-link
    file when ``isFile``. Raises ``ValueError`` naming ``key``.
    """
    pathCurrent = Path(pathBase)
    for index, part in enumerate(parts):
        wantFile = isFile and index == len(parts) - 1
        try:
            with os.scandir(pathCurrent) as entries:
                found = next((entry for entry in entries if entry.name == part), None)
        except OSError:
            found = None
        if found is None:
            raise ValueError(f'{key}: {_safe(part)!r} is not there (spelling and case count)')
        if found.is_symlink() or found.is_junction() or not (
                found.is_file(follow_symlinks=False) if wantFile else found.is_dir(follow_symlinks=False)):
            raise ValueError(f'{key}: {_safe(part)!r} is a link or not a {"file" if wantFile else "folder"}')
        pathCurrent = pathCurrent / part
    return pathCurrent


def read_pyproject(folder):
    """Return the parsed ``pyproject.toml`` of one folder as a dict, or None when the folder has no such file.

    The file must be a regular, non-link file of at most 64 KiB, in strict UTF-8 and TOML, parsed as data with
    ``tomllib``; anything else is a ``ValueError`` with fixed text and no file content.
    """
    folder = Path(folder)
    problem = 'pyproject.toml is not a plain TOML file of at most 64 KiB'
    try:
        info = os.lstat(folder / 'pyproject.toml')
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError:
        raise ValueError(problem) from None
    if not stat.S_ISREG(info.st_mode) or getattr(info, 'st_file_attributes', 0) & getattr(
            stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0):
        raise ValueError(problem)
    try:
        with open(folder / 'pyproject.toml', 'rb') as handle:
            raw = handle.read(_CONFIG_LIMIT + 1)
        if len(raw) > _CONFIG_LIMIT:
            raise ValueError(problem)
        return tomllib.loads(raw.decode('utf-8'))
    except (OSError, ValueError, RecursionError, MemoryError):  # ValueError: bad UTF-8 or TOML, or an integer over Python's digit limit
        raise ValueError(problem) from None


def settings_hash(table):
    """Return the hash of the settings that can change a test's result: the environment fingerprint's part.

    The table minus ``_CLERICAL_KEYS`` and ``watched_distributions`` (the runner binds the measured
    distributions separately), as sorted JSON. A key not named there counts.
    """
    kept = {key: value for key, value in table.items()
            if key not in _CLERICAL_KEYS and key != 'watched_distributions'}
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode('utf-8')).hexdigest()


def load_config(start):
    """Return the validated ``[tool.test_graph]`` table of the repository the tool is in, as a plain dict.

    The walk goes from ``start`` (the tool's folder) upward and stops at the first folder that holds a
    ``.git`` entry (folder or file); it never looks above it. That folder is the root, and its
    ``pyproject.toml`` must hold the table. A table found in any folder without a ``.git`` entry, or
    none in the one with it, is refused. The old ``tool.test_board`` key is refused as well.
    The result holds the table's own keys with their validated
    values, plus ``root`` (a ``Path``), ``toolFolder`` (the tool's folder, ``/``-separated, relative to the
    root: ``start``), ``packagePrefix``, ``packageName``, ``testsPrefix`` and ``kinds``
    (prefix ending in ``/`` to ``walked``, ``code``, ``plain`` or ``listed``), ``hash`` (SHA-256 of the
    table alone, as sorted JSON, so it is the same in every worktree) and ``settingsHash`` (``settings_hash``).

    Every failure is a ``ValueError`` naming the key and the rule, or one with fixed text for a file that
    cannot be read; no file content is quoted. Nothing is imported or run.
    """
    folder = Path(start).resolve()
    while True:
        # The folder's pyproject.toml, read by ``read_pyproject`` (None when the folder has none).
        table = None
        parsed = read_pyproject(folder)
        if parsed is not None:
            tool = parsed.get('tool')
            if isinstance(tool, dict):
                if 'test_board' in tool:
                    if 'test_graph' in tool:
                        raise ValueError('pyproject.toml contains both tool.test_board and tool.test_graph')
                    raise ValueError('rename [tool.test_board] to [tool.test_graph] in pyproject.toml')
                table = tool.get('test_graph')
        if os.path.lexists(folder / '.git'):
            break
        if table is not None:
            raise ValueError('a [tool.test_graph] table is in a folder that is not the repository top')
        if folder.parent == folder:
            raise ValueError('no repository (.git) holds the tool')
        folder = folder.parent
    if table is None:
        raise ValueError('pyproject.toml in the repository top has no [tool.test_graph] table')
    _validate_table(table)
    toolParts = list(Path(start).resolve().relative_to(folder).parts)  # the walk began at start, so folder holds it
    plugins = table.get('plugins', {})
    rootFiles = frozenset(table['root_files']) | {entry['setup'] for entry in plugins.values()}
    config = dict(table, packagePrefix='', packageName='', rootFiles=rootFiles)
    config['root'] = folder
    config['toolFolder'] = '/'.join(toolParts)
    config['kinds'] = {}
    config['text_guards'] = table.get('text_guards', True)
    config['unread'] = tuple(path + '/' for path in table.get('unread_folders', []))
    config['unreadFiles'] = frozenset(table.get('unread_files', []))
    toolCase = [part.casefold() for part in toolParts]
    for entry in table['roots']:
        prefix = entry['path'] + '/'
        config['kinds'][prefix] = _CONFIG_KINDS[entry['kind']]
        if entry['kind'] == 'package':
            config['packagePrefix'], config['packageName'] = prefix, entry['name']
        elif entry['kind'] == 'tests':
            config['testsPrefix'] = prefix
        else:
            continue
        if toolCase[:prefix.count('/')] == [part.casefold() for part in prefix.split('/')[:-1]]:
            raise ValueError('roots: the tool folder may not be at or under the tests or package root')
    config['hash'] = hashlib.sha256(json.dumps(table, sort_keys=True).encode('utf-8')).hexdigest()
    config['settingsHash'] = settings_hash(table)
    for entry in table['roots']:
        _exact_entry(folder, entry['path'].split('/'), 'roots')
    for name, entry in plugins.items():
        label = 'plugins.' + name
        _exact_entry(folder, entry['tests'].split('/'), label + '.tests')
        _exact_entry(folder, entry['setup'].split('/'), label + '.setup', isFile=True)
        for path in entry['canaries']:
            _exact_entry(folder, path.split('/'), label + '.canaries', isFile=True)
    if config['packagePrefix']:
        _exact_entry(folder, [*config['packagePrefix'].split('/')[:-1], '__init__.py'], 'roots', isFile=True)
    config['codeRootNames'] = {
        name: name for entry in table['roots'] if entry['kind'] == 'code'
        for name in [entry['path']] if re.fullmatch(_NAME, name) and name not in _OPERATORS
    } if not config['packagePrefix'] else {}
    config['pythonpath'] = tuple(table.get('pythonpath', []))
    for entry in config['pythonpath']:
        pathEntry = _exact_entry(folder, entry.split('/'), 'pythonpath')
        if entry in config['codeRootNames']:
            # Tests import the packages inside it by their own names, not by the folder's.
            del config['codeRootNames'][entry]
            for child in sorted(os.listdir(pathEntry)):
                if (re.fullmatch(_NAME, child) and child not in _OPERATORS
                        and (pathEntry / child / '__init__.py').is_file()
                        and not (pathEntry / child).is_symlink()):
                    config['codeRootNames'][child] = f'{entry}/{child}'
    _exact_entry(folder, [table['pytest_config']], 'pytest_config', isFile=True)
    for name in table['root_files']:
        _exact_entry(folder, [name], 'root_files', isFile=True)
    pathPackage = folder.joinpath(*config['packagePrefix'].split('/')[:-1])
    if table['dispatch_file']:
        _exact_entry(pathPackage, table['dispatch_file'].split('/'), 'dispatch_file', isFile=True)
    if table['reexport_module']:
        try:
            _exact_entry(pathPackage, [table['reexport_module'] + '.py'], 'reexport_module', isFile=True)
        except ValueError:
            _exact_entry(pathPackage, [table['reexport_module'], '__init__.py'], 'reexport_module', isFile=True)
    pathTests = folder.joinpath(*config['testsPrefix'].split('/')[:-1])
    if table['skip_folder']:
        _exact_entry(pathTests, table['skip_folder'].split('/'), 'skip_folder')
    for name in table['canary_folders']:
        _exact_entry(pathTests, name.split('/'), 'canary_folders')
    for name in table['broad_folders']:
        _exact_entry(pathTests, name.split('/'), 'broad_folders')
    return config


_INIT_SKIP = {'dev', 'docs', 'build', 'dist', 'node_modules'}  # and the tests folder, added by ``init_table``


def _plain_folder(path):
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISDIR(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & getattr(
        stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0)


def _init_testpaths(root, parsed):
    """Return the one test folder name ``init`` uses: pytest's ``testpaths``, or ``tests`` when it is unset.

    ``testpaths`` is read from ``pytest.ini`` (a ``[pytest]`` string) when that file exists, and only from it, as pytest
    does; else from ``[tool.pytest.ini_options]`` of the parsed ``pyproject.toml`` (a list, or a string). A string with two names counts as two. The setting must name
    exactly one plain top-level folder of the repository holding a Python test file; anything else is a
    ``ValueError`` with fixed text.
    """
    value = None
    pathIni = root / 'pytest.ini'
    if pathIni.is_file():
        parser = configparser.ConfigParser(interpolation=None, strict=True)
        try:
            if os.lstat(pathIni).st_size > _CONFIG_LIMIT:
                raise ValueError
            parser.read_string(pathIni.read_text(encoding='utf-8'))
        except (OSError, ValueError, configparser.Error):
            raise ValueError('pytest.ini is not a plain settings file of at most 64 KiB') from None
        if parser.has_option('pytest', 'testpaths'):
            value = parser.get('pytest', 'testpaths')
    if value is None and not pathIni.is_file():
        table = ((parsed or {}).get('tool') or {}).get('pytest')
        options = table.get('ini_options') if isinstance(table, dict) else None
        value = options.get('testpaths') if isinstance(options, dict) else None
    if value is None:
        names = ['tests']
    elif isinstance(value, str):
        names = value.split()
    elif isinstance(value, list) and all(isinstance(item, str) for item in value):
        names = [part for item in value for part in item.split()]
    else:
        raise ValueError('testpaths is not a string or a list of strings')
    if len(names) != 1:
        raise ValueError('testpaths must name exactly one folder: init supports one top-level tests folder')
    name = names[0].rstrip('/')
    if not (re.fullmatch(_FOLDER_PART, name) and name not in ('.', '..')) or not _plain_folder(root / name):
        if value is None:
            raise ValueError('no tests/ folder: put the Python tests in tests/ and run init again')
        raise ValueError('testpaths must name one plain top-level folder of the repository '
                         '(not a nested path, a glob, a file or a folder outside it)')
    if name in _INIT_SKIP:
        raise ValueError('testpaths names a folder init never uses as the tests folder')
    found = False
    for _folder, folders, entries in os.walk(root / name):
        folders[:] = [folder for folder in folders if folder != '__pycache__']
        found = found or any(entry.startswith('test') and entry.endswith('.py') for entry in entries)
    if not found:
        raise ValueError(f'no Python test file in {name}/: add a test there and run init again')
    return name


def init_table(start, *, plugin=None, setup=None, native_canaries=(), tests_root=None, source_roots=None):
    """Append a complete default ``[tool.test_graph]`` table to the repository's ``pyproject.toml``.

    The repository is the first folder holding ``.git`` from ``start`` upward. Return the root and the
    names chosen; raise ``ValueError`` with fixed text, writing nothing, on any refusal.
    """
    root = Path(start).resolve()
    while not os.path.lexists(root / '.git'):
        if root.parent == root:
            raise ValueError('no repository (.git) holds the tool')
        root = root.parent
    target = root / 'pyproject.toml'
    parsed = read_pyproject(root)  # refuses a link, a non-file and an unreadable file
    tool = (parsed or {}).get('tool')
    if isinstance(tool, dict) and ('test_graph' in tool or 'test_board' in tool):
        raise ValueError('pyproject.toml already has a [tool.test_graph] table')
    raw = b''
    if parsed is not None:
        with open(target, 'rb') as handle:
            raw = handle.read(_CONFIG_LIMIT + 1)
    if plugin is None:
        folderTests = _init_testpaths(root, parsed)
        activePython = True
    else:
        folderTests = tests_root or 'tests'
        _exact_entry(root, _config_path(folderTests, 'tests'), 'tests')
        _exact_entry(root, _config_path(setup, 'setup'), 'setup', isFile=True)
        for path in native_canaries:
            _exact_entry(root, _config_path(path, 'canary'), 'canary', isFile=True)
        pytestNames = test_graph_plugins.PLUGINS['pytest'].test_name
        activePython = any(pytestNames(name) for _, _, files in os.walk(root / folderTests) for name in files)
    skip = _INIT_SKIP | {folderTests}
    roots = [(folderTests, 'tests')]
    pythonpath = []
    source = root / 'src'

    def packages(folder):
        return sorted(name for name in os.listdir(folder)
                      if name not in skip and re.fullmatch(_NAME, name) and name not in _OPERATORS
                      and _plain_folder(folder / name) and (folder / name / '__init__.py').is_file())
    imports = []
    if activePython:
        if _plain_folder(source) and packages(source):
            roots.append(('src', 'code'))
            pythonpath.append('src')
            imports = packages(source)
        else:
            imports = packages(root)
            roots += [(name, 'code') for name in imports]
        if len(roots) == 1 and plugin is None:
            raise ValueError('no Python package folder (src/<name>/__init__.py or <name>/__init__.py)')
    if plugin:
        for name in source_roots or ('src',):
            _exact_entry(root, _config_path(name, 'source-root'), 'source-root')
            if (name, 'code') not in roots:
                roots.append((name, 'code'))
    # The canary runs when the environment changes, so it must hold tests: the first test
    # subfolder that has some, else a new one with a test that imports the project.
    canaries = sorted(name for name in os.listdir(root / folderTests)
                      if activePython and re.fullmatch(_FOLDER_PART, name) and name != '__pycache__'
                      and _plain_folder(root / folderTests / name)
                      and any(entry.startswith('test') and entry.endswith('.py')
                              for entry in os.listdir(root / folderTests / name)))
    created = None
    if activePython and not canaries:
        created = root / folderTests / 'canary'
        canaries = ['canary']
        if os.path.lexists(created):
            raise ValueError(f'{folderTests}/canary exists but holds no tests: add a quick test there and run init again')
    pytestConfig = 'pytest.ini' if (root / 'pytest.ini').is_file() else 'pyproject.toml'
    quoted = lambda items: '[' + ', '.join(json.dumps(item) for item in items) + ']'
    lines = ['[tool.test_graph]',
             '# Written by `python dev/tools/test_graph.py init`; see dev/rules/testing.md.',
             'roots = [',
             *(f'    {{path = {json.dumps(path)}, kind = {json.dumps(kind)}}},' for path, kind in roots),
             ']']
    if pythonpath:
        lines.append(f'pythonpath = {quoted(pythonpath)}')
    lines += [f'pytest_config = {json.dumps(pytestConfig)}',
              '# A path that only appears in a test\'s text is not a guard; only `Guards:` lines count.',
              'text_guards = false',
              'unread_folders = ["dev/plans", "dev/proposals", "dev/strategy", "dev/reflections"]',
              f'canary_folders = {quoted(canaries[:1])}',
              *(f'{key} = []' for key in ('root_files', 'broad_folders', 'program_folders', 'home_files',
                                          'deps_skip_extras', 'deps_skip_packages', 'programs')),
              *(f'{key} = ""' for key in ('reexport_module', 'dispatch_file', 'dispatch_prefix', 'skip_marker',
                                          'skip_folder', 'skip_plugin', 'guard_marker'))]
    if plugin:
        lines += ['', f'[tool.test_graph.plugins.{plugin}]', f'tests = {json.dumps(folderTests)}',
                  f'setup = {json.dumps(setup)}', f'canaries = {quoted(native_canaries)}']
    text = '\n'.join(lines) + '\n'
    _validate_table(tomllib.loads(text)['tool']['test_graph'])
    separator = b'' if not raw else b'\n' if raw.endswith(b'\n') else b'\n\n'
    data = raw + separator + text.encode('utf-8')
    if len(data) > _CONFIG_LIMIT:
        raise ValueError('pyproject.toml would exceed 64 KiB with the table')
    if parsed is not None and read_pyproject(root) != parsed:
        raise ValueError('pyproject.toml changed while init read it')
    handle, temporary = tempfile.mkstemp(dir=root, prefix='.pyproject-', suffix='.tmp')
    made = False
    try:
        with os.fdopen(handle, 'wb') as output:
            output.write(data)
        if parsed is not None:
            os.chmod(temporary, stat.S_IMODE(os.lstat(target).st_mode))
        if created is not None:
            # The canary folder is written before the commit point (os.replace); a failure
            # before it removes the folder, so a rerun never meets a half-made canary.
            created.mkdir()
            made = True
            (created / 'test_canary.py').write_text(
                '"""The test environment starts and the project imports.\n\n'
                'Written by `test_graph.py init`: the graph runs tests/canary when the environment\n'
                'changes. Put a few quick tests here instead if you like.\n"""\n'
                'import importlib\n\n\n'
                'def test_the_project_imports():\n'
                f'    for name in {imports!r}:\n'
                '        importlib.import_module(name)\n', encoding='utf-8')
        os.replace(temporary, target)
    except BaseException:
        if made:
            (created / 'test_canary.py').unlink(missing_ok=True)
            created.rmdir()
        raise
    finally:
        Path(temporary).unlink(missing_ok=True)
    return root, [path for path, _kind in roots], pythonpath, canaries[0] if canaries else None, created is not None


def main(argv=None, out=None, err=None, start=None):
    """Run the command line; return the exit status.

    ``select`` prints the selected test paths to ``out``; the unguarded list,
    the fallbacks and the not-analyzed paths go to ``err``. A revision that
    starts with ``-`` or does not verify is refused with status 2. Every
    command first reads the ``[tool.test_graph]`` table (``load_config``, from
    ``start``, default this file's folder); a missing or bad table is status 2.
    The repository it reads is the one that holds the table.

    Promises:
    - ``coverage`` reports candidate tests for implementation changes and
      diagnoses gaps in explicit guards. An incomplete comparison exits 2.
    - ``lookup`` explains each candidate test's explicit guard, resolved import
      or direct caller relationship. An ambiguous owner lists its candidates.
    - Both commands read source without starting pytest or writing evidence.
    - The handoff report identifies shared setup edits for a decision about
      which named tests to run.
    """
    out = sys.stdout if out is None else out
    err = sys.stderr if err is None else err
    parser = argparse.ArgumentParser(prog='test_graph', description=__doc__.split('\n\n')[0])
    sub = parser.add_subparsers(dest='verb', required=True)
    init = sub.add_parser('init', help="append a default [tool.test_graph] table to the repository's pyproject.toml")
    init.add_argument('--plugin', choices=[name for name, spec in test_graph_plugins.PLUGINS.items()
                                          if spec.declarations is not None])
    init.add_argument('--setup', help='tracked setup file for the native plugin')
    init.add_argument('--canary', action='append', help='native canary test file; repeat to name more')
    init.add_argument('--tests-root', help='tests root when initializing a native plugin')
    init.add_argument('--source-root', action='append', help='source or case root; repeat to name more')
    select = sub.add_parser('select', help='name the test files that guard a change')
    select.add_argument('base', nargs='?', default='HEAD')
    select.add_argument('head', nargs='?', default=_WORKTREE)
    select.add_argument('--long', action='store_true', help='also list the paths behind each trusted-list line')
    coverage = sub.add_parser('coverage', help='name tests and check explicit promise coverage')
    coverage.add_argument('base', nargs='?')
    coverage.add_argument('head', nargs='?')
    coverage.add_argument('--current', action='store_true', help='report current gaps without comparing a base')
    lookup = sub.add_parser('lookup', help='find tests for a source owner')
    lookup.add_argument('owner')
    replay = sub.add_parser('replay', help='measure select over a list of commits')
    replay.add_argument('--commits', required=True, help='file with one revision per line')
    replay.add_argument('--junit', help='junit XML report, for the seconds of each selection')
    try:
        args = parser.parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 2
    if args.verb == 'init':
        try:
            startPath = Path(__file__).resolve().parent if start is None else start
            if args.plugin:
                if not args.setup or not args.canary:
                    raise ValueError('--plugin needs --setup and at least one --canary')
                root, roots, pythonpath, canary, created = init_table(
                    startPath, plugin=args.plugin, setup=args.setup, native_canaries=args.canary,
                    tests_root=args.tests_root, source_roots=args.source_root)
            else:
                if any((args.setup, args.canary, args.tests_root, args.source_root)):
                    raise ValueError('native init settings need --plugin')
                root, roots, pythonpath, canary, created = init_table(startPath)
        except (OSError, ValueError) as error:
            print(f'refused: {error}', file=err)
            return 2
        print(f"wrote [tool.test_graph] to {root / 'pyproject.toml'}: roots {', '.join(roots)}"
              + (f"; pythonpath {', '.join(pythonpath)}" if pythonpath else '')
              + (f'; canary folder {roots[0]}/{canary}' if canary else '')
              + (' (created with one import test; commit it)' if created else '')
              + (f"; {args.plugin} canaries {', '.join(args.canary)}" if args.plugin else ''),
              file=out)
        return 0
    try:
        config = load_config(Path(__file__).resolve().parent if start is None else start)
    except ValueError as error:
        print(f'refused: {error}', file=err)
        return 2
    root = config['root']
    if args.verb == 'replay':
        return _replay(root, args.commits, args.junit, out, err, config)
    if args.verb == 'coverage' and args.current and args.base is not None:
        print('refused: --current does not take a revision range', file=err)
        return 2
    declarations = args.verb in ('coverage', 'lookup')
    current = args.verb == 'lookup' or args.verb == 'coverage' and args.current
    sides = [_WORKTREE] if current else [
        'HEAD' if args.base is None else args.base,
        _WORKTREE if args.head is None else args.head,
    ]
    if any(side != _WORKTREE and (not side or side.startswith('-')) for side in sides):
        print('refused: a revision may not start with "-"', file=err)
        return 2
    shas = []
    for side in sides:
        sha = None if side == _WORKTREE else _verify_revision(root, side)
        if side != _WORKTREE and sha is None:
            print(f'refused: {_safe(side)!r} is not a commit here', file=err)
            return 2
        shas.append(sha)
    scope = _reuse_source_analysis() if args.verb == 'select' and shas[0] != shas[1] else nullcontext()
    with scope:
        try:
            listings = [
                (_list_worktree(root, config, err, declarations=True) if declarations else _list_worktree(root, config, err))
                if sha is None else _list_revision(root, sha)
                for sha in shas
            ]
            oldListings = {} if current else listings[0]
            oldTree, newTree = _build_trees(root, oldListings, listings[-1], None in shas, config)
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        try:
            if declarations:
                return _coverage_module().report(
                    config, shas, oldListings, listings[-1], oldTree, newTree, out, err,
                    current=current, owner=args.owner if args.verb == 'lookup' else None,
                )
            return _print_selection(select_tests(oldTree, newTree, config, None in shas), out, err, config,
                                    long=args.long)
        except Exception as error:  # a crash must never look like "nothing to run"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2


def _junit_seconds(pathJunit):
    """Return ``{test file path: seconds}`` from a junit XML report.

    A test case's file is the dotted class name up to its first ``test_`` part.
    The report is parsed with ``xml.etree.ElementTree.parse`` only.
    """
    seconds = {}
    for case in xml.etree.ElementTree.parse(pathJunit).iter('testcase'):  # nosec B314: the junit file pytest just wrote for this run
        parts = (case.get('classname') or '').split('.')
        starts = [index for index, part in enumerate(parts) if part.startswith('test_')]
        if not starts:
            continue
        path = '/'.join(parts[:starts[0] + 1]) + '.py'
        seconds[path] = seconds.get(path, 0.0) + float(case.get('time') or 0)
    return seconds


def _replay(root, pathCommits, pathJunit, out, err, config):
    """Measure the selector on each commit; return the exit status.

    Every line of ``pathCommits`` is a revision; one that does not verify, or
    has no parent, is refused with status 2. For each commit, the selection is
    computed on two trees that differ only under the package folder: the parent's
    package with the commit's everything else, against the commit's whole tree.
    So a test file the commit itself added or edited is selected only when the
    package change selects it. Each test file the commit added or edited is
    printed as ``selected``, or as ``missed`` with ``new`` or ``edited``; the
    last line gives the pairs selected over all pairs (recall).
    """
    try:
        revs = Path(pathCommits).read_text(encoding='utf-8').split()
        seconds = _junit_seconds(pathJunit) if pathJunit else {}
    except (OSError, UnicodeDecodeError, ValueError, xml.etree.ElementTree.ParseError) as error:
        print(f'replay failed: {type(error).__name__}', file=err)
        return 2
    commits = []
    for rev in revs:
        sha = _verify_revision(root, rev)
        parent = None if sha is None else _verify_revision(root, sha + '^1')
        if parent is None:
            print(f'refused: {_safe(rev)!r} is not a commit with a parent here', file=err)
            return 2
        commits.append((sha, parent))
    total = sum(seconds.values())
    pairs = hits = 0
    spent = []
    sourceRoots = (config['packagePrefix'],) if config['packagePrefix'] else tuple(
        prefix for prefix, kind in config['kinds'].items() if kind == 'code')
    for sha, parent in commits:
        try:
            parentListing = _list_revision(root, parent)
            commitListing = _list_revision(root, sha)
            # Package from the parent; everything else from the commit.
            oldListing = {
                path: entry for path, entry in commitListing.items()
                if not path.startswith(sourceRoots)
            }
            oldListing.update(
                (path, entry) for path, entry in parentListing.items()
                if path.startswith(sourceRoots)
            )
            oldTree, newTree = _build_trees(root, oldListing, commitListing, False, config)
            selected = set(select_tests(oldTree, newTree, config)['selected'])
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        except Exception as error:  # a crash must never look like "nothing selected"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2
        edited = []
        for path, (blobId, _content) in commitListing.items():
            if _is_test_file(path, config) and (
                path not in parentListing or parentListing[path][0] != blobId
            ):
                if not path.isprintable():  # as in select: named on stderr, never a pair
                    print(f'not printed: {_safe(path)}', file=err)
                    continue
                edited.append((path, 'edited' if path in parentListing else 'new'))
        edited.sort()
        count = sum(1 for path, _kind in edited if path in selected)
        pairs += len(edited)
        hits += count
        print(f'{sha} edited {len(edited)} selected {count}', file=out)
        for path, kind in edited:
            if path in selected:
                print(f'  selected {path}', file=out)
            else:
                print(f'  missed {kind} {path}', file=out)
        if seconds:
            picked = sum(seconds.get(path, 0.0) for path in selected)
            spent.append(picked)
            print(f'  seconds {picked:.1f} of {total:.1f}', file=out)
    recall = f'{100 * hits / pairs:.1f}%' if pairs else 'n/a'
    print(f'pairs {pairs} selected {hits} recall {recall}', file=out)
    if spent:
        print(f'median seconds {statistics.median(spent):.1f} of {total:.1f}', file=out)
    return 0


def _print_selection(result, out, err, config, long=False):
    """Print a selection: test paths to ``out``, everything else to ``err``; return 0."""
    for path in result['selected']:
        print(path, file=out)
    for path, name in result['unguarded']:
        print(f'unguarded: {_safe(path)} {name}'.rstrip(), file=err)
    for path, name in result['fallbacks']:
        print(f'fallback: {_safe(path)} {name}'.rstrip(), file=err)
    for path, skippedTests in sorted(result['trusted'].items()):
        print(f'trusted-list: {_safe(path)} skipped {len(skippedTests)} importers', file=err)
        if long:
            for test in skippedTests:
                print(f'  {_safe(test)}', file=err)
    for path, name in result['setupReview']:
        print(f'setup review: {_safe(path)} {_safe(name)}'.rstrip(), file=err)
    for path in result['notAnalyzed']:
        print(f'not analyzed: {_safe(path)}', file=err)
    for path in result['notPrinted']:
        print(f'not printed: {_safe(path)}', file=err)
    for path in result['opaque']:
        print(f'opaque (cannot be parsed, guards unknown): {_safe(path)}', file=err)
    if result['worktreeLimited']:
        print(
            f'working tree: changes outside {", ".join(config["kinds"])} are not checked',
            file=err,
        )
    return 0


if __name__ == '__main__':
    sys.exit(main())
