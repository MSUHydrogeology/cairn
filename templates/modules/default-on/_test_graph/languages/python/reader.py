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
import io
import re
import tokenize
import warnings
from dataclasses import dataclass

from .. import TestFiles, source_fact as _source_fact
from .. import scan
from ...core import facts

_OPAQUE_ERRORS = facts.OPAQUE_ERRORS
_SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_MODULE_PROMISE_UNIT = facts.MODULE_PROMISE_UNIT
_PROMISE_SUFFIX = facts.PROMISE_SUFFIX
_SUFFIX = '.py'


def _test_name(name):
    """Return whether a file name is a pytest test module: ``test_*.py`` or ``*_test.py`` (the case counts)."""
    return name.endswith('.py') and (name.startswith('test_') or name.endswith('_test.py'))


TEST_FILES = TestFiles(suffix='.py', name_test=_test_name)
normalize_newlines = scan.Reader.normalize_newlines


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


@dataclass(eq=False)
class _Source:
    raw: bytes
    normalized: bytes
    tree: ast.Module


@_source_fact
def _parse(raw):
    """Supply the cached syntax tree and its source bytes to the shared reader."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            normalized = normalize_newlines(raw)
            return _Source(raw, normalized, _source_tree(normalized))
    except _OPAQUE_ERRORS:
        return None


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


def _file_bytes(path, parsed):
    """Supply the whole-file bytes after applying Python's token rules."""
    text = _comment_free_text(parsed.normalized) if path.endswith(_SUFFIX) else None
    return None if text is None else text.encode('utf-8')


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
    return scan.code_unit_key(ast.dump(node))[-8:]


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
        block = scan.section_lines((ast.get_docstring(node) or '').splitlines(), 'Promises')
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
                add(scan.code_unit_key(text), text)
        elif isinstance(node, ast.Pass) or (
            isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        ):
            continue
        else:
            text = _shallow_dump(node)
            add(scan.code_unit_key(text), text)
    return units


@_source_fact
def _definition_units(parsed, *, promises):
    """Supply ordered text for AST units, keeping all occurrences of a repeated name."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = parsed.tree
            docText = ast.get_docstring(tree, clean=False) if b'__doc__' in parsed.raw else None
            texts = _promise_texts(tree, _collect_definitions(tree.body, '', [])) if promises else {}
            tree = _without_docstrings(tree)
            ast.dump(tree)
            for qualName, node in _collect_definitions(tree.body, '', []):
                texts.setdefault(qualName, []).append(_definition_text(node))
            for key, parts in _module_units(tree, docText).items():
                texts.setdefault(key, []).extend(parts)
    except _OPAQUE_ERRORS:
        return None
    return texts


@_source_fact
def _promise_units(parsed):
    """Supply normalized docstring promise text without dumping the syntax tree."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = parsed.tree
            return _promise_texts(tree, _collect_definitions(tree.body, '', []))
    except _OPAQUE_ERRORS:
        return None


_GUARD_NAME = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'


_LISTING_CALLS = ('glob', 'rglob', 'iterdir', 'listdir', 'walk', 'scandir')


def _scope_nodes(scope):
    """Yield the nodes of one function or module body, not those of nested functions."""
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        yield node
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            pending.extend(ast.iter_child_nodes(node))


def _listed_roots(tree, roots):
    """Return the ``roots`` whose folder a listing call takes a path built from.

    The call's receiver or an argument holds the constant ``R`` or one starting
    ``R/``, directly or through a plain name assigned from such an expression
    in the same function or at module level. One assignment step is followed.
    """
    if not roots:
        return set()

    def built_from(expr):
        found = set()
        for part in ast.walk(expr):
            if isinstance(part, ast.Constant) and isinstance(part.value, str):
                found.update(r for r in roots if part.value == r or part.value.startswith(r + '/'))
        return found

    def assigned(scope):
        names = {}
        for node in _scope_nodes(scope):
            if isinstance(node, ast.Assign) and node.value is not None:
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        names.setdefault(target.id, set()).update(built_from(node.value))
            elif isinstance(node, ast.AnnAssign) and node.value is not None and isinstance(node.target, ast.Name):
                names.setdefault(node.target.id, set()).update(built_from(node.value))
        return names

    found = set()
    moduleNames = assigned(tree)
    for scope in [tree, *(n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))]:
        names = moduleNames if scope is tree else {**moduleNames, **assigned(scope)}
        for node in _scope_nodes(scope):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            called = func.attr if isinstance(func, ast.Attribute) else getattr(func, 'id', '')
            if called not in _LISTING_CALLS:
                continue
            operands = [*node.args, *(k.value for k in node.keywords)]
            if isinstance(func, ast.Attribute):
                operands.append(func.value)
            for operand in operands:
                found |= built_from(operand)
                if isinstance(operand, ast.Name):
                    found |= names.get(operand.id, set())
    return found


def _dotted_name(path, config):
    """Return the dotted module name of a ``.py`` path; the package folder is named by its import name."""
    parts = path[:-3].split('/')
    if config.get('packagePrefix') and path.startswith(config['packagePrefix']):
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


def _relative_module(name, level, package):
    """Resolve an import's leading dots against its package name."""
    if level > len(package):
        return None
    parts = package[:len(package) - level + 1]
    return '.'.join(parts + ([name] if name else [])) or None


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
            base = _relative_module(node.module, node.level, listPackage) if node.level else node.module
            if base is None:
                continue
            for alias in node.names:
                if alias.name != '*':
                    found.append((alias.asname or alias.name, base, alias.name))
    return found


def _top_imports(statements, body, package):
    """Keep conditional bindings that can survive the last unconditional import of a name."""
    unconditional = set(body)
    candidates = {}
    for node in reversed(statements):
        for bound, target, member in _import_bindings((node,), package):
            if node in unconditional:
                candidates[bound] = []
            candidates.setdefault(bound, []).append((target, member))
    bindings = {bound: tuple(dict.fromkeys(found)) for bound, found in candidates.items()}
    return ({bound: found[0] for bound, found in bindings.items()},
            {bound: found for bound, found in bindings.items() if len(found) > 1})


def _module_references(nodes, package, config):
    """Find exact dotted imports and importlib calls without importing project code."""
    local_roots = {config.get('packageName')} | {
        prefix.split('/', 1)[0] for prefix, kind in config.get('kinds', {}).items() if kind != 'listed'
    }
    references, partial = [], False
    importlib_aliases, import_functions = set(), set()
    assigned = {}
    for node in nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                head = alias.name.split('.')[0]
                # An unaliased dotted import loads the child and binds the package.
                # The statement binding is already recorded by _import_bindings.
                bound = alias.asname or (head if alias.name == head else '')
                references.append((bound, (alias.name,), None, True, head in local_roots))
                if alias.name == 'importlib':
                    importlib_aliases.add(bound)
        elif isinstance(node, ast.ImportFrom):
            target = _relative_module(node.module, node.level, package) if node.level else node.module
            partial |= bool(node.level and not target)
            if target is not None:
                local = bool(node.level or target.split('.')[0] in local_roots)
                for alias in node.names:
                    bound = alias.asname or alias.name
                    references.append((bound, (target,), None if alias.name == '*' else alias.name, True, local))
                    if not node.level and node.module == 'importlib' and alias.name == 'import_module':
                        import_functions.add(bound)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Call):
            targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
            assigned[node.value] = tuple(target.id for target in targets if isinstance(target, ast.Name))
    for node in nodes:
        if not isinstance(node, ast.Call):
            continue
        called = node.func
        if not (isinstance(called, ast.Name) and called.id in import_functions
                or isinstance(called, ast.Attribute) and called.attr == 'import_module'
                and isinstance(called.value, ast.Name) and called.value.id in importlib_aliases):
            continue
        keywords = {item.arg: item.value for item in node.keywords}
        name = node.args[0] if node.args else keywords.get('name')
        if not isinstance(name, ast.Constant) or not isinstance(name.value, str):
            partial = True
            continue
        target = name.value
        relative = target.startswith('.')
        if relative:
            anchor = node.args[1] if len(node.args) > 1 else keywords.get('package')
            parts = package if isinstance(anchor, ast.Name) and anchor.id == '__package__' else []
            if isinstance(anchor, ast.Constant) and isinstance(anchor.value, str) and re.fullmatch(_GUARD_NAME, anchor.value):
                parts = anchor.value.split('.')
            name = target.lstrip('.')
            target = _relative_module(name, len(target) - len(name), parts)
        if not target or not re.fullmatch(_GUARD_NAME, target):
            partial = True
            continue
        local = relative or target.split('.')[0] in local_roots
        references.extend((bound, (target,), None, True, local) for bound in ('', *assigned.get(node, ())))
    return tuple(dict.fromkeys(references)), partial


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


_PATH_LOADERS = frozenset({'spec_from_file_location', 'run_path', 'load_source'})


def _load_literals(node):
    """Return the ``.py`` file names a definition's own text loads by path, as a sorted tuple.

    The text is read as ``_refs`` reads it. Only a definition that calls
    ``spec_from_file_location``, ``run_path`` or ``load_source`` holds load
    literals: then every string literal in its text that ends in ``.py`` counts,
    docstrings and f-string pieces aside. Any other definition holds none.
    """
    if isinstance(node, ast.ClassDef):
        parts = [stmt for stmt in node.body if not isinstance(stmt, _DEFINITION_TYPES)]
    else:
        parts = [node]
    skip = {id(node.body[0].value)} if node.body and isinstance(node.body[0], ast.Expr) else set()
    loads = False
    literals = set()
    for part in parts:
        for sub in ast.walk(part):
            if isinstance(sub, _DEFINITION_TYPES) and sub.body and isinstance(sub.body[0], ast.Expr):
                skip.add(id(sub.body[0].value))  # a docstring
            elif isinstance(sub, ast.JoinedStr):
                skip.update(id(value) for value in sub.values)
            elif isinstance(sub, ast.Call):
                func = sub.func
                name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
                loads = loads or name in _PATH_LOADERS
            elif (isinstance(sub, ast.Constant) and isinstance(sub.value, str) and sub.value.endswith('.py')
                  and id(sub) not in skip):
                literals.add(sub.value)
    return tuple(sorted(literals)) if loads else ()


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
    section = scan.section_lines((ast.get_docstring(tree) or '').splitlines(), 'Guards')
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
    dotted = _dotted_name(path, config)
    package_name = dotted if path.endswith('/__init__.py') else dotted.rpartition('.')[0]
    package = package_name.split('.') if package_name else []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            tree = _source_tree(normalize_newlines(rawBytes))
            summary = {'path': path, 'kinds': {}, 'topDefs': set(), 'refs': {}, 'loads': {}}
            definitions = _collect_definitions(tree.body, '', [])
            for qualName, node in definitions:
                kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
                summary['kinds'].setdefault(qualName, kind)
                if '.' not in qualName:
                    summary['topDefs'].add(qualName)
                if not isTest:
                    summary['refs'].setdefault(qualName, set()).update(_refs(node))
                    if literals := _load_literals(node):
                        summary['loads'][qualName] = literals
            if declarations:
                summary['declarations'] = _promise_texts(tree, definitions) if not isTest else {}
            statements = list(_walk_statements(tree.body))
            summary['imports'], summary['importAlternatives'] = _top_imports(statements, tree.body, package)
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
            allImports = _import_bindings(nodes, package)
            summary['allImports'] = allImports
            summary['chains'] = _attribute_chains(nodes)
            summary['dataNames'] = _data_names(nodes, needles) if needles else set()
            summary['commands'] = _commands(tree)
            if path.startswith(config['testsPrefix']) and not isTest:
                summary['setupRequests'] = _fixture_args(tree)
            if is_folder_setup(path, config):
                summary['setupModules'] = _plugin_names(tree)
            if isTest:
                summary['moduleReferences'], summary['readerPartial'] = _module_references(nodes, package, config)
                requestedNames = set()  # each argument and short string: the fixtures a test may ask for
                names = set()
                rawModules = set()
                dotted = set()  # every absolute module name imported, and every short string
                for node in nodes:
                    if isinstance(node, ast.Name):
                        names.add(node.id)
                    elif isinstance(node, ast.Attribute):
                        names.add(node.attr)
                    elif isinstance(node, ast.alias):
                        names.update(node.name.split('.'))
                    elif isinstance(node, ast.arg):
                        requestedNames.add(node.arg)
                    elif isinstance(node, ast.Constant) and isinstance(node.value, str) and len(node.value) <= 100:
                        requestedNames.add(node.value)
                    if isinstance(node, ast.Import):
                        dotted.update(alias.name for alias in node.names)
                    elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                        dotted.add(node.module)
                        dotted.update(node.module + '.' + alias.name for alias in node.names)
                for _bound, target, member in allImports:
                    rawModules.add(target)
                    if member is not None:
                        rawModules.add(target + '.' + member)
                issues = set()
                promises, fileGuards = _test_guards(tree, config, issues)
                summary['guardIssues'] = issues
                summary.update(
                    names=names, rawModules=rawModules, requestedNames=requestedNames,
                    promises=promises, fileGuards=fileGuards,
                    imported=dotted | requestedNames,
                    lists=_listed_roots(tree, {
                        prefix.rstrip('/') for prefix, kind in config['kinds'].items() if kind == 'listed'
                    }),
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
            promises, paths = _test_guards(_source_tree(normalize_newlines(raw)), config, issues)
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
def _layout_from_source(parsed):
    """Supply binding spans for groups and ordered definition spans for owner hashes."""
    named, qualified = [], {}
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            for node in _walk_statements(parsed.tree.body):
                if hasattr(node, 'lineno') and (names := _bound_names(node)):
                    named.append((frozenset(names), *_span(node)))
            for qualName, node in _collect_definitions(parsed.tree.body, '', []):
                qualified.setdefault(qualName, []).append(_span(node))
    except _OPAQUE_ERRORS:
        return None
    groups = {}
    spans = {name: set(ranges) for name, ranges in qualified.items()}
    for names, first, last in named:
        groups.setdefault(names, []).append(range(first, last + 1))
        for name in names:
            spans.setdefault(name, set()).add((first, last))
    owners = {
        name: tuple(range(first, last + 1) for first, last in sorted(ranges))
        for name, ranges in spans.items()
    }
    lines = parsed.normalized.split(b'\n')
    code = [line if line.strip() and not line.lstrip().startswith(b'#') else None for line in lines]
    fields = {'lines': lines, 'tree': parsed.tree, 'named': named, 'qualified': qualified, 'source': parsed.normalized}
    return scan.SourceLayout(fields, parsed=parsed, group_ranges=groups, owner_ranges=owners, code=code,
                             merge_overlaps=True)


def _line_bytes(layout, numbers):
    """Read hashed lines using the token rules, falling back to the exact normalized bytes."""
    stripped = _comment_free_lines(layout.parsed.normalized)
    if stripped is not None:
        text = '\n'.join(stripped[number - 1] for number in numbers if stripped[number - 1] is not None)
        return text.encode('utf-8')
    return b'\n'.join(layout['lines'][number - 1] for number in numbers)


def _test_bytes(raw, layout):
    """Supply a test's code without its module docstring, or all code if it reads ``__doc__``.

    Comments and blank lines are removed first (``_comment_free_lines``; a file that allows no removal is hashed
    as it is), then the docstring is cut from what is left, so a comment-only or blank-line-only edit changes
    nothing.
    """
    normalized = normalize_newlines(raw)
    tree = layout.parsed.tree
    text = _comment_free_text(normalized)
    if text is not None:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                tree = _source_tree(text.encode('utf-8'))
            normalized = text.encode('utf-8')
        except _OPAQUE_ERRORS:
            tree = layout.parsed.tree
    first = tree.body[0] if tree.body else None
    if b'__doc__' in raw or not (
        isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)
    ):
        return normalized
    starts = [0]
    for line in normalized.split(b'\n'):
        starts.append(starts[-1] + len(line) + 1)
    start = starts[first.lineno - 1] + first.col_offset
    end = starts[first.end_lineno - 1] + first.end_col_offset
    return normalized[:start] + normalized[end:]


def _setup_kinds(tree):
    """Return ``{name: 'by_name' | 'all_below'}``: a fixture is asked for by name; autouse fixtures and ``pytest_``
    hooks reach every test below."""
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
            kinds[node.name] = 'all_below' if autouse else 'by_name'
        elif node.name.startswith('pytest_'):
            kinds[node.name] = 'all_below'
    return kinds


# ---------------------------------------------------------------------------
# What the core calls
# ---------------------------------------------------------------------------


def module_name(path, config):
    """Return the dotted module name of a source path; the package folder is named by its import name."""
    return _dotted_name(path, config)


def is_special(name):
    """Return True for a special method name such as ``__init__``."""
    return _is_dunder(name)


def is_folder_setup(path, config):
    """Return True for a file that sets up every test in its folder and below: a ``conftest.py`` under the tests root.

    Promises:
    - Return True for a ``conftest.py`` under the tests root, and False for any other path.
    """
    return path.startswith(config['testsPrefix']) and path.rsplit('/', 1)[-1] == 'conftest.py'


def is_package_init(path):
    """Return True for a package's ``__init__.py``."""
    return path.endswith('/__init__.py')


def setup_module_candidates(folder, name):
    """Return the paths a ``pytest_plugins`` entry ``name`` could name, from a conftest in ``folder``, in order.

    Promises:
    - Return the paths one registration could name, nearest first: beside the conftest, then from the checkout root.
    """
    rel = name.replace('.', '/')
    return (f'{folder}/{rel}.py', f'{folder}/{rel}/__init__.py', f'{rel}.py', f'{rel}/__init__.py')


def summarize(path, raw, config, needles=(), *, declarations=False, isTest=False):
    """Return the facts of one source file, or None if it is opaque.

    Promises:
    - Keep possible module aliases and expose exact local and importlib references for snapshot lookup.
    - Mark a recognizable computed import partial. Parse only the supplied source and run no code.
    """
    return _summarize(path, raw, config, needles, declarations=declarations, isTest=isTest)


def declared_input(path, raw):
    """Raise unless ``raw`` is a readable file whose every promise block is written out."""
    raw.decode('utf-8')
    tree = _source_tree(normalize_newlines(raw))
    definitions = _collect_definitions(tree.body, '', [])
    if not all(all(parts) for parts in _promise_texts(tree, definitions).values()):
        raise ValueError('empty Python promise declaration')


def guard_declaration(raw, config):
    """Read normalized test promise and file guard declarations."""
    return _guard_declaration(raw, config)


def file_marks(path, raw, *, config):
    """Read one test file's marks from its source alone (``marks.file_marks``).

    Promises:
    - Return ``{'left_out', 'guarded', 'marks'}`` and open no file; see ``marks.file_marks``.
    """
    from . import marks  # noqa: PLC0415 (marks imports this module)
    return marks.file_marks(path, raw, config=config)


def declared_skip(raw, node, reason, phase, observed, *, config):
    """Return the conditions under which the source declares one skip, or None (``marks.declared_skip``).

    Promises:
    - Read the source only as syntax and open no file.
    """
    from . import marks  # noqa: PLC0415
    return marks.declared_skip(raw, node, reason, phase, observed, config=config)


def setup_kinds(layout):
    """Return how each setup definition of a setup module reaches tests: ``'by_name'`` or ``'all_below'``.

    Promises:
    - Return ``'by_name'`` for a fixture a test asks for by name, and ``'all_below'`` for an autouse fixture or a
      ``pytest_`` hook, which reach every test below the folder setup file.
    """
    return _setup_kinds(layout.parsed.tree)


class _PythonReader(scan.Reader):
    """Supply Python syntax and canonical inputs to the shared reader."""

    definition_units = staticmethod(_definition_units)
    promise_units = staticmethod(_promise_units)
    file_bytes = staticmethod(_file_bytes)
    layout_from_parsed = staticmethod(_layout_from_source)
    line_bytes = staticmethod(_line_bytes)
    test_bytes = staticmethod(_test_bytes)
    summarize = staticmethod(summarize)
    declared_input = staticmethod(declared_input)
    guard_declaration = staticmethod(guard_declaration)
    setup_kinds = staticmethod(setup_kinds)
    module_name = staticmethod(module_name)
    is_special = staticmethod(is_special)
    is_folder_setup = staticmethod(is_folder_setup)
    is_package_init = staticmethod(is_package_init)
    setup_module_candidates = staticmethod(setup_module_candidates)
    file_marks = staticmethod(file_marks)  # Python's own hooks (``marks.py``), not the shared ``Test host:`` ones
    declared_skip = staticmethod(declared_skip)
    SETUP_REGISTRATION_UNIT = '@pytest_plugins'


_PythonReader(plugin=None, suffix=_SUFFIX, parse=_parse, private_reach=True, reach_by_names=False).install(__name__)
