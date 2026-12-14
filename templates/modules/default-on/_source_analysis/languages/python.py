# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read Python's definitions, visibility, references and declarations from source."""

import ast
import re
import warnings
from dataclasses import dataclass

from .. import facts, scan, source_fact
from .python_syntax import parse_source

ROLE = 'code'

_OPAQUE_ERRORS = facts.OPAQUE_ERRORS
_SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_MODULE_PROMISE_UNIT = facts.MODULE_PROMISE_UNIT
_PROMISE_SUFFIX = facts.PROMISE_SUFFIX


def handles(path):
    """Recognize Python source paths.

    Promises:
    - Return True for a path ending in the exact suffix ``.py``.
    """
    return path.endswith('.py')


def normalize_newlines(raw):
    """Normalize byte-level line endings.

    Promises:
    - Convert CRLF and bare CR to LF and preserve every other byte.
    """
    return raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')


_IMPORT_NAME = r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*'


DEFINITION_TYPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


BLOCK_TYPES = (ast.stmt, ast.excepthandler, ast.match_case)


@source_fact
def _parsed_source(source):
    """Parse the exact bytes with the default module parser and keep its syntax refusal."""
    try:
        return parse_source(source)
    except SyntaxError:
        return None


def source_tree(source):
    """Return a shared read-only syntax tree or signal an opaque input.

    Promises:
    - Parse each exact input once in the active operation and raise SyntaxError for refused syntax.
    """
    tree = _parsed_source(source)
    if tree is None:
        raise SyntaxError('unparseable Python source')
    return tree


@dataclass(eq=False)
class _Source:
    raw: bytes
    normalized: bytes
    tree: ast.Module


@source_fact
def parsed_source(raw):
    """Supply the read-only syntax tree and both original and normalized source bytes.

    Promises:
    - Return None for oversized, unreadable or invalid Python bytes.
    """
    if not isinstance(raw, bytes) or len(raw) > _SIZE_LIMIT_BYTES:
        return None
    try:
        normalized = normalize_newlines(raw)
        return _Source(raw, normalized, source_tree(normalized))
    except _OPAQUE_ERRORS:
        return None


def collect_definitions(nodes, prefix, found):
    """Append ``(qualified name, node)`` for each definition, in source order.

    Promises:
    - Keep qualified names in source order and return the supplied list.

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
        if isinstance(node, DEFINITION_TYPES):
            qualName = prefix + node.name
            found.append((qualName, node))
            collect_definitions(node.body, qualName + '.', found)
        else:
            children = [
                child for child in ast.iter_child_nodes(node)
                if isinstance(child, BLOCK_TYPES)
            ]
            collect_definitions(children, prefix, found)
    return found


def assigned(node):
    """Return the names a module-level assignment statement binds.

    Promises:
    - Include names unpacked from assignment targets in their binding order.
    """
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    return [
        sub.id for target in targets for sub in ast.walk(target)
        if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Store)
    ]


def promise_texts(tree, definitions):
    """Return normalized promise text by declaration.

    Promises:
    - Group docstring declarations by qualified name and give the module's promises their own key.
    """
    sections = [(_MODULE_PROMISE_UNIT, tree)]
    sections.extend((name + _PROMISE_SUFFIX, node) for name, node in definitions)
    texts = {}
    for key, node in sections:
        block = scan.section_lines((ast.get_docstring(node) or '').splitlines(), 'Promises')
        if block is not None:
            texts.setdefault(key, []).append(' '.join(' '.join(block).split()))
    return texts


def module_name(path, config):
    """Return the dotted module name of a Python source path.

    Promises:
    - Apply the supplied package name and first matching search root.
    - Name a package initializer by its package.
    """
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


def is_special(name):
    """Recognize a special Python name.

    Promises:
    - Return True when a name starts and ends with two underscores.
    """
    return name.startswith('__') and name.endswith('__')


def _is_public(qualName):
    """Return True if no part of a qualified name is private."""
    return all(
        not part.startswith('_') or is_special(part)
        for part in qualName.split('.')
    )


def walk_statements(body):
    """Yield every statement outside the bodies of functions and classes.

    Promises:
    - Visit statements inside control-flow blocks in the enclosing scope.
    """
    stack = list(body)
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, DEFINITION_TYPES):
            stack.extend(
                child for child in ast.iter_child_nodes(node)
                if isinstance(child, BLOCK_TYPES)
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
            if isinstance(anchor, ast.Constant) and isinstance(anchor.value, str) and re.fullmatch(_IMPORT_NAME, anchor.value):
                parts = anchor.value.split('.')
            name = target.lstrip('.')
            target = _relative_module(name, len(target) - len(name), parts)
        if not target or not re.fullmatch(_IMPORT_NAME, target):
            partial = True
            continue
        local = relative or target.split('.')[0] in local_roots
        references.extend((bound, (target,), None, True, local) for bound in ('', *assigned.get(node, ())))
    return tuple(dict.fromkeys(references)), partial


def _reference_nodes(node):
    """Visit the same definition body for name evidence and locations."""
    if isinstance(node, ast.Module):
        pending = list(reversed(node.body))
        while pending:
            child = pending.pop()
            if not isinstance(child, DEFINITION_TYPES):
                yield child
                pending.extend(reversed(list(ast.iter_child_nodes(child))))
        return
    if isinstance(node, ast.ClassDef):
        parts = [
            *node.bases, *node.keywords, *node.decorator_list,
            *[stmt for stmt in node.body if not isinstance(stmt, DEFINITION_TYPES)],
        ]
    else:
        parts = [node]
    for part in parts:
        yield from ast.walk(part)


def _reference_names(node):
    """Yield the name and line of each use in this definition."""
    for sub in _reference_nodes(node):
        if isinstance(sub, ast.Name):
            yield sub.id, sub.lineno
        elif isinstance(sub, ast.Attribute):
            yield sub.attr, sub.lineno
        elif isinstance(sub, ast.Constant) and isinstance(sub.value, str) and '__doc__' in sub.value:
            yield '__doc__', sub.lineno


_PATH_LOADERS = frozenset({'spec_from_file_location', 'run_path', 'load_source'})


def _load_literals(node):
    """Return the ``.py`` file names a definition's own text loads by path, as a sorted tuple.

    The text is read from the same source scope as the name references. Only a definition that calls
    ``spec_from_file_location``, ``run_path`` or ``load_source`` holds load
    literals: then every string literal in its text that ends in ``.py`` counts,
    docstrings and f-string pieces aside. Any other definition holds none.
    """
    if isinstance(node, ast.ClassDef):
        parts = (sub for stmt in node.body if not isinstance(stmt, DEFINITION_TYPES) for sub in ast.walk(stmt))
    else:
        parts = _reference_nodes(node)
    skip = {id(node.body[0].value)} if node.body and isinstance(node.body[0], ast.Expr) else set()
    loads = False
    literals = set()
    for sub in parts:
        if isinstance(sub, DEFINITION_TYPES) and sub.body and isinstance(sub.body[0], ast.Expr):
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


def span(node):
    """Read a statement's source span.

    Promises:
    - Return its inclusive first and last source lines, including any decorators.
    """
    return min([node.lineno, *(item.lineno for item in getattr(node, 'decorator_list', ()))]), node.end_lineno


def summarize_tree(path, tree, config, *, declarations=False, owners=True, links=True, locations=False, nodes=None):
    """Project the requested facts from the supplied syntax tree.

    Promises:
    - Preserve possible import bindings and exact module references.
    - Keep source locations, when requested, without mutating the supplied tree.
    """
    dotted = module_name(path, config)
    package_name = dotted if path.endswith('/__init__.py') else dotted.rpartition('.')[0]
    package = package_name.split('.') if package_name else []
    summary = {'path': path, 'kinds': {}, 'topDefs': set(), 'refs': {}, 'loads': {}}
    definitions = collect_definitions(tree.body, '', [])
    for name, node in definitions:
        kind = 'class' if isinstance(node, ast.ClassDef) else 'function'
        summary['kinds'].setdefault(name, kind)
        if '.' not in name:
            summary['topDefs'].add(name)
    if owners:
        spans, lines = {}, {}
        for name, node in ([*definitions, ('<module>', tree)] if locations else definitions):
            refs = summary['refs'].setdefault(name, set())
            if locations:
                if node is not tree:
                    spans.setdefault(name, []).append(span(node))
                used_at = lines.setdefault(name, {})
                for used, line in _reference_names(node):
                    refs.add(used)
                    used_at[used] = min(line, used_at.get(used, line))
            else:
                refs.update(used for used, _line in _reference_names(node))
            if literals := _load_literals(node):
                summary['loads'][name] = literals
        if locations:
            summary.update(definitionSpans=spans, refLines=lines)
    if declarations:
        summary['declarations'] = promise_texts(tree, definitions) if owners else {}
    statements = list(walk_statements(tree.body))
    summary['imports'], summary['importAlternatives'] = _top_imports(statements, tree.body, package)
    summary['exports'] = {
        entry.value for node in statements
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
        and '__all__' in assigned(node) and isinstance(node.value, (ast.List, ast.Tuple, ast.Set))
        for entry in node.value.elts
        if isinstance(entry, ast.Constant) and isinstance(entry.value, str)
    }
    summary['topNames'] = {
        name for node in statements
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
        for name in assigned(node)
    }
    nodes = list(ast.walk(tree)) if nodes is None else nodes
    summary['allImports'] = _import_bindings(nodes, package)
    summary['chains'] = _attribute_chains(nodes)
    summary['commands'] = _commands(tree)
    if links:
        summary['moduleReferences'], summary['readerPartial'] = _module_references(nodes, package, config)
    summary['public'] = {name for name in (*summary['kinds'], *summary['imports']) if _is_public(name)}
    return summary


def summarize(path, raw, config=None, *, declarations=False):
    """Summarize Python source, including reference and definition locations.

    Promises:
    - Return None for opaque input. Read only the supplied source and run no code.
    - Keep the first source line for each named reference in each definition and at module scope.
    - Keep possible module aliases and flag unresolved computed imports.
    """
    parsed = parsed_source(raw)
    if parsed is None:
        return None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            return summarize_tree(path, parsed.tree, config or {}, declarations=declarations, locations=True)
    except _OPAQUE_ERRORS:
        return None


def resolution_settings(table, paths):
    """Read optional project import mappings within the already scanned paths.

    Promises:
    - Return source lookup settings and any invalid or unavailable mappings.
    - Use only the given file and directory names and never open a path.
    - Keep ordinary import lookup and each usable mapping when another setting fails.
    """
    config = dict(packagePrefix='', packageName='', pythonpath=[], dispatch_file='',
                  dispatch_prefix='', reexport_module='')
    gaps = []
    if table is None:
        return config, gaps
    if not isinstance(table, dict):
        return config, ['test_graph: expected a table']

    def identifier(value):
        return (isinstance(value, str) and len(value) <= 100
                and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', value)
                and value not in {'and', 'or', 'not'})

    def literal_path(value):
        if not isinstance(value, str) or len(value) > 100:
            return False
        reserved = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'}
        return all(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9._-]*', part)
                   and not part.endswith('.') and part.partition('.')[0].upper() not in reserved
                   and not re.fullmatch(r'(COM|LPT)[0-9]', part.partition('.')[0].upper())
                   for part in value.split('/'))

    roots = table.get('roots', [])
    if not isinstance(roots, list) or len(roots) > 16 or not all(isinstance(root, dict) for root in roots):
        gaps.append('roots: expected a list of at most 16 root tables')
        roots = []
    packages = [root for root in roots if root.get('kind') == 'package']
    if packages:
        root = packages[0]
        path, name = root.get('path'), root.get('name')
        if (len(packages) != 1 or not literal_path(path) or '/' in path
                or not identifier(name)):
            gaps.append('roots: unusable package mapping')
        elif path + '/__init__.py' not in paths:
            gaps.append('roots: package initializer is unavailable in the scan')
        else:
            config.update(packagePrefix=path + '/', packageName=name)

    extra = table.get('pythonpath', [])
    if not isinstance(extra, list) or len(extra) > 32:
        gaps.append('pythonpath: expected a list of at most 32 folders')
    else:
        for path in extra:
            if not literal_path(path) or path in config['pythonpath']:
                gaps.append('pythonpath: unusable search folder')
            elif not any(item.startswith(path + '/') for item in paths):
                gaps.append('pythonpath: search folder is unavailable in the scan')
            else:
                config['pythonpath'].append(path)

    dispatch = table.get('dispatch_file', '')
    prefix = table.get('dispatch_prefix', '')
    package = config['packagePrefix']
    if (dispatch, prefix) != ('', ''):
        if not package or not literal_path(dispatch) or not dispatch.endswith('.py') or not identifier(prefix):
            gaps.append('dispatch_file and dispatch_prefix: unusable dispatcher mapping')
        elif package + dispatch not in paths:
            gaps.append('dispatch_file: dispatcher is unavailable in the scan')
        else:
            config.update(dispatch_file=dispatch, dispatch_prefix=prefix)

    reexport = table.get('reexport_module', '')
    if reexport != '':
        if not package or not identifier(reexport):
            gaps.append('reexport_module: unusable export mapping')
        elif not any(package + reexport + suffix in paths for suffix in ('.py', '/__init__.py')):
            gaps.append('reexport_module: export module is unavailable in the scan')
        else:
            config['reexport_module'] = reexport
    return config, list(dict.fromkeys(gaps))
