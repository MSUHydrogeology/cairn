# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Python reader of the test graph: Python source in, the facts of ``core/facts.py`` out.

This module only parses source with ``ast`` and ``tokenize``. It never imports or runs the code it reads. It holds
every Python convention the core would otherwise need: the leading-underscore privacy test, ``__all__``, dunder
names, the dotted module name, pytest fixtures and ``conftest``, ``@app.command`` declarations and the directory-listing
calls that name data a test reads. The core receives them as facts.

Promises:
- ``summarize`` gives the facts of one source file, or None when the file is opaque (over the size limit, or
  unparseable, or not UTF-8 decodable); nothing raises for such a file.
- A digest covers a definition's code without comments, blank lines or docstrings, so an edit to only those changes
  no digest of a file that parses.
- The comment-free digest of a whole file (``file_digest``) falls back to the Git blob id for a file that cannot be
  read that way.
"""

import ast
import copy
import hashlib
import io
import re
import tokenize
import warnings

from .. import source_fact as _source_fact
from ...core import facts

ROLE = 'code'
PRIVATE_REACH = True  # `public` follows the language's own rule, so `coupling` can count private reach

_OPAQUE_ERRORS = facts.OPAQUE_ERRORS
_SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_MODULE_PROMISE_UNIT = facts.MODULE_PROMISE_UNIT
_PROMISE_SUFFIX = facts.PROMISE_SUFFIX


_DEFINITION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


_BLOCK_TYPES = (ast.stmt, ast.excepthandler, ast.match_case)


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


_GUARD_NAME = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'


_LISTING_CALLS = ('glob', 'rglob', 'iterdir', 'listdir', 'walk', 'scandir')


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


def _summarize(path, rawBytes, config, needles=(), *, declarations=False, isTest=False):
    """Return what the guard map needs to know about one module, or None if opaque.

    ``isTest`` is True when the core reads the path as a test file."""
    if len(rawBytes) > _SIZE_LIMIT_BYTES:
        return None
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
            if is_support(path, config):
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
    summary['public'] = {name for name in (*summary['kinds'], *summary['imports']) if _is_public(name)}
    return summary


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


# ---------------------------------------------------------------------------
# What the core calls
# ---------------------------------------------------------------------------


def handles(path):
    """Return True for a Python source path."""
    return path.endswith('.py')


def module_name(path, config):
    """Return the dotted module name of a source path; the package folder is named by its import name."""
    return _dotted_name(path, config)


def is_special(name):
    """Return True for a special method name such as ``__init__``."""
    return _is_dunder(name)


def is_support(path, config):
    """Return True for a ``conftest.py`` under the tests root."""
    return path.startswith(config['testsPrefix']) and path.rsplit('/', 1)[-1] == 'conftest.py'


def is_package_init(path):
    """Return True for a package's ``__init__.py``."""
    return path.endswith('/__init__.py')


def plugin_candidates(folder, name):
    """Return the paths a ``pytest_plugins`` entry ``name`` could name, from a conftest in ``folder``, in order."""
    rel = name.replace('.', '/')
    return (f'{folder}/{rel}.py', f'{folder}/{rel}/__init__.py', f'{rel}.py', f'{rel}/__init__.py')


def normalize_newlines(raw):
    """Return the source with CRLF and bare CR line endings turned into LF."""
    return _normalize_newlines(raw)


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return the facts of one source file (see ``core/facts.py``), or None if it is opaque."""
    return _summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)


def definition_digests(raw, *, promises):
    """Return ``(opaque, {unit key: digest})`` for a file; see ``core/facts.py``."""
    return _module_definitions(raw, promises=promises)


def block_digests(raw):
    """Return ``{unit key: digest}`` of each promise block of a file, or an empty dictionary if it is opaque."""
    return _block_digests(raw)


def file_digest(path, raw, blob):
    """Return the key value for a whole file: its comment-free digest, else its Git blob id ``blob``."""
    return _stable_hash(path, raw, blob)


def declared_input(path, raw):
    """Raise unless ``raw`` is a readable file whose every promise block is written out."""
    raw.decode('utf-8')
    tree = _source_tree(_normalize_newlines(raw))
    definitions = _collect_definitions(tree.body, '', [])
    if not all(all(parts) for parts in _promise_texts(tree, definitions).values()):
        raise ValueError('empty Python promise declaration')


def guard_declaration(raw, config):
    """Read normalized test promise and file guard declarations."""
    return _guard_declaration(raw, config)


def test_file_limit(root, name, *, default=None):
    """Read the shared pytest threshold ``name`` from the tests folder's ``conftest.py`` as a literal."""
    return _test_file_limit(root, name, default=default)


def source_layout(raw):
    """Return the lines of a file and where its names are bound, or None if it cannot be parsed."""
    return _source_layout(raw)


def lines_hash(layout, numbers):
    """Return the digest of the numbered lines (1-based) of a laid-out file."""
    return _lines_hash(layout['lines'], numbers, layout['source'])


def line_groups(layout):
    """Partition a file's lines into entries, so that every line is in exactly one."""
    return _line_groups(layout)


def owner_hash(layout, name):
    """Return the digest of the lines of the owner ``name`` (qualified, or a bound name), or None."""
    return _owner_hash(layout, name)


def test_hash(raw, layout):
    """Return the digest of a test file without its module docstring, or of all of it if it reads ``__doc__``."""
    return _test_hash(raw, layout)


def fixture_kinds(layout):
    """Return ``{name: 'fixture' | 'autouse' | 'hook'}`` for the fixtures and ``pytest_`` hooks of a setup module."""
    return _fixture_kinds(layout['tree'])
