# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Resolve guards: which tests a change to a file, a definition or a promise reaches.

These are the rules the selector (``select.py``), the result keys (``keys.py``) and the coverage report
(``coverage.py``) share, so a guard means the same thing to each of them.

Promises:
- Resolve each ``Guards:`` entry, import, test setup, data and plugin edge to the tests it reaches, the same way for
  selection, result keys and coverage.
"""

import posixpath
from collections import defaultdict

from . import config as test_graph_config, facts, index as test_graph_index, paths
from .. import languages


def member(index, module, tail):
    """Follow known source bindings and require the exact requested class member.

    Promises:
    - Return ``(owners, opaque)``: the ``(path, qualified name)`` definitions that ``tail`` names in ``module``
      after following known source bindings, and the opaque modules met on the way.
    - Add an owner only when the exact requested class member exists; a missing member adds nothing.
    """
    top, _, suffix = tail.partition('.')
    owners, opaque = set(), set()
    for found in test_graph_index.resolve_member(index, module, top, set()):
        if found[0] == 'opaque':
            opaque.add(found[1])
        elif found[0] == 'module':
            if suffix:
                bound, unreadable = member(index, found[1], suffix)
                owners.update(bound)
                opaque.update(unreadable)
        else:
            _, path, name = found
            if suffix:
                name += '.' + suffix
                if name not in index['modules'][test_graph_index.dotted_name(path, index['config'])]['kinds']:
                    continue
            owners.add((path, name))
    return owners, opaque


def owner_names(index):
    """Index shared short names once, including aliases defined in the checkout.

    Promises:
    - Return ``{short name: {(module, name)}}`` for every top-level name, import binding and definition of the
      non-test and setup modules, each definition also under its last dotted part.
    - Leave out the modules of the tests root that are not setup roots.
    """
    names = defaultdict(set)
    for module, summary in index['modules'].items():
        if summary['path'].startswith(index['config']['testsPrefix']) and summary['path'] not in index['setupRoots']:
            continue
        topNames = summary['topNames'] | summary['imports'].keys()
        for name in topNames:
            names[name].add((module, name))
        for name in summary['kinds']:
            names[name].add((module, name))
            names[name.rsplit('.', 1)[-1]].add((module, name))
    return names


def resolve(index, names, token):
    """Resolve full module names first, then short module or owner spellings.

    Promises:
    - Return ``(owners, opaque)`` for one guard token, as ``member`` does.
    - Prefer the longest full module name that prefixes the token; only when none matches, try short module
      spellings and the owners listed in ``names``.
    """
    parts = token.split('.')
    for split in range(len(parts) - 1, 0, -1):
        module = '.'.join(parts[:split])
        if module in index['modules'] or module in index['opaque']:
            return member(index, module, '.'.join(parts[split:]))
    candidates = set(names.get(token, ()))
    if len(parts) > 1:
        for module in index['modules'].keys() | index['opaque'].keys():
            start = module.split('.')
            for split in range(min(len(start), len(parts) - 1), 0, -1):
                if start[-split:] == parts[:split]:
                    candidates.add((module, '.'.join(parts[split:])))
                    break
        # An unqualified public alias can also own a class member.
        candidates.update((module, token) for module, _ in names.get(parts[0], ()))
    owners, opaque = set(), set()
    for module, name in candidates:
        bound, unreadable = member(index, module, name)
        owners.update(bound)
        opaque.update(unreadable)
    return owners, opaque


def index_guards(index, paths, names, *, tokenOwners=None, plugin_guards=None):
    """Resolve each explicit token once and count only its valid edges.

    Promises:
    - Return ``(edges, resolutions, tokens, issues)``: ``{(path, qualified name) or (path, ''): tests}`` for every
      guard that resolves, each token's owners, the tests naming each token, and the problems found.
    - Report an unresolved guard, an invalid header entry or a bad member guard in ``issues`` for each test that
      names it, instead of counting an edge.
    - Count each configuration-derived plugin guard (``plugin_guards``) as a whole-file edge when the file is in
      ``paths``, else as an unresolved guard.
    """
    config = index['config']
    tokens = defaultdict(set)
    issues = set()
    for path, summary in index['tests'].items():
        for token in summary.get('guardIssues', ()):
            issues.add(('invalid-header', path, token))
        for token in summary['promises'] | summary['fileGuards']:
            tokens[token].add(path)
    edges, resolutions = defaultdict(set), {}
    for token, tests in tokens.items():
        if '::' in token:
            owners, problem = _guard_member(index, token)
            if problem:
                issues.update((problem, path, token) for path in tests)
                continue
            if len(owners) == 1:
                resolutions[token] = owners
        elif token in paths:
            owners = {(token, '')}
        elif token.endswith('/') or config['kinds'].get(token) == 'listed' or any(
                kind == 'declared' and token.startswith(root) and token.endswith('/')
                for root, kind in config['kinds'].items()):
            owners = {(path, '') for path in paths if path.startswith(token)}
        elif '/' in token or token in config['rootFiles']:
            owners = set()
        elif token in index['modules'] and not index['modules'][token]['path'].startswith(config['testsPrefix']):
            # A dotted module name: its top-of-file block selects the test (``_names_module``); no owner edge.
            if tokenOwners is not None:
                tokenOwners[token] = set()
            continue
        else:
            owners, opaque = resolve(index, names, token)
            kind = 'unreadable-guard' if opaque else 'ambiguous-guard' if len(owners) > 1 else 'unresolved-guard'
            if len(owners) != 1 or opaque:
                issues.update((kind, path, token) for path in tests)
                continue
            resolutions[token] = owners
        if tokenOwners is not None:
            tokenOwners[token] = owners
        if not owners and config['kinds'].get(token) not in ('listed', 'declared'):
            issues.update(('unresolved-guard', path, token) for path in tests)
        for key in owners:
            edges[key].update(tests)
    for test, files in (plugin_guards or {}).items():
        for path in files:
            tokens[path].add(test)
            if path in paths:
                edges[path, ''].add(test)
            else:
                issues.add(('unresolved-guard', test, path))
    return edges, resolutions, tokens, issues


def explicit(edges, key):
    """Return the tests that explicitly guard one definition or its whole file.

    Promises:
    - Return the union of the tests guarding ``key`` and those guarding ``key``'s whole file in ``edges``.
    """
    return edges.get(key, set()) | edges.get((key[0], ''), set())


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
    parts, tail = test_graph_index.dotted_name(path, config).split('.'), prefix.split('.')
    return parts[-len(tail):] == tail


def _command_guards(index, path, qualName):
    """Return the tests that reach the app of a command function and name the command."""
    summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
    found = summary['commands'].get(qualName) if summary else None
    if not found:
        return set()
    apps, names = found
    reach = set()
    for app in apps:
        reach |= index['importers'].get((path, app), set())
    return {
        test for test in reach
        if names & (index['tests'][test]['requestedNames'] | index['tests'][test]['names'])
    }


def _guard_member(index, token):
    """Resolve a ``path::name`` guard to the one definition of a code file it names.

    ``name`` is a qualified definition name, or the last part of exactly one. Returns ``(owners, problem)``:
    ``owners`` is ``{(path, qualified name)}`` (empty when the path is no code file here or holds no such
    definition), and ``problem`` is ``'unreadable-guard'`` for a file the reader refused or ``'ambiguous-guard'``
    for a name that ends two definitions.
    """
    path, separator, name = token.partition('::')
    config = index['config']
    if not (separator and name and paths.is_code_path(path, config)):
        return set(), None
    dotted = test_graph_index.dotted_name(path, config)
    if dotted in index['opaque']:
        return set(), 'unreadable-guard'
    summary = index['modules'].get(dotted)
    if summary is None:
        return set(), None
    found = {qualName for qualName in summary['kinds'] if qualName == name}
    found = found or {qualName for qualName in summary['kinds'] if qualName.endswith('.' + name)}
    return {(path, qualName) for qualName in found}, 'ambiguous-guard' if len(found) > 1 else None


def _member_guards(index):
    """Return ``{(path, qualified name): the tests whose guards name that definition as path::name}``, built once."""
    if 'memberGuards' not in index:
        found = {}
        for test, summary in index['tests'].items():
            for token in summary['fileGuards']:
                if '::' in token:
                    owners, problem = _guard_member(index, token)
                    if not problem:
                        for owner in owners:
                            found.setdefault(owner, set()).add(test)
        index['memberGuards'] = found
    return index['memberGuards']


def import_reach(index, path, qualName):
    """Return the tests that reach one definition by import, inheritance or a named command.

    A function or class is reached by the tests that import it exactly; a
    method by the tests that reach its class and name the method (a special
    method such as ``__init__`` by every test that reaches the class); a class
    and its methods by the tests that inherit it; a command function by the
    tests that reach its app and name the command. Selection uses this for
    support code under the tests root and, elsewhere, only for tests with no
    ``Guards:`` list (``_default_reach``); ``coverage`` shows it as ``import``.

    Promises:
    - Return the tests that import the definition exactly, those that reach a method's class and name the method
      (every such test for a special method), those that inherit the class, and those that reach a command's app and
      name the command.
    """
    top = qualName.split('.')[0]
    tests = set(index['importers'].get((path, top), ()))
    owner, dot, last = qualName.rpartition('.')
    if dot and not paths.code_reader(path, index['config']).is_special(last):
        tests = {name for name in tests if last in index['tests'][name]['names']}
    tests.update(index['classInheritors'].get((path, qualName), ()))
    if dot:
        tests.update(index['classInheritors'].get((path, owner), ()))
    return tests | _command_guards(index, path, qualName)


def _default_reach(index, path, tests):
    """Keep the tests that a reader's default links (import, call, include) may select for ``path``.

    Under the tests root that is every such test; elsewhere only the tests
    with no ``Guards:`` list, because a test with a list is selected only by it.
    """
    if test_graph_index.under_tests(index, path):
        return set(tests)
    return {test for test in tests if test_graph_index.unlinked(index, test)}


def guards(index, path, qualName, promises=True):
    """Return the test files that guard one definition.

    A definition is guarded by the tests whose ``Guards:`` list names it,
    as ``path::name`` or as a dotted name (unless ``promises`` is False: a
    name that is only an import in its file is no definition for a promise
    to name). A bare guard with one directly imported binding uses that
    precise owner. The tests that reach it by import, inheritance or a named
    command also guard it when it is under the tests root, or when they have
    no ``Guards:`` list.

    Promises:
    - Return the tests whose ``Guards:`` list names the indexed definition, and those that reach it by import when it is under the tests root or they have no list.
    - Use only indexed facts and respect the ``promises`` switch.
    """
    memo = index.setdefault('guardMemo', {})
    key = (path, qualName, bool(promises))
    cached = memo.get(key)
    if cached is not None:
        return set(cached)
    tests = _default_reach(index, path, import_reach(index, path, qualName))
    last = qualName.rpartition('.')[2]
    if promises and path not in index['added']:  # a file new in the newer tree was promised by no test
        tests |= _member_guards(index).get((path, qualName), set())
        for promised, pathTest in index['promised'].get(last, ()):
            imported = index['guardImports'].get((pathTest, promised), ())
            if (len(imported) != 1 or (path, qualName) in imported) and _name_matches(
                path, qualName, promised, index['config'],
            ):
                tests.add(pathTest)
    memo[key] = frozenset(tests)
    return set(tests)


def module_guards(index, path):
    """Return every test that guards anything in a module, and the importers ``_default_reach`` keeps.

    Promises:
    - Return every test that guards any definition of the module at ``path``, plus the importers that the language
      default keeps.
    """
    tests = set()
    for (pathKey, _top), found in index['importers'].items():
        if pathKey == path:
            tests |= _default_reach(index, path, found)
    summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
    if summary is not None:
        for qualName in summary['kinds']:
            tests |= guards(index, path, qualName)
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
            if other in summary['public']:
                publics.add(other)
            else:
                simple = other.rsplit('.', 1)[-1]
                if simple not in reach:
                    reach.add(simple)
                    grown = True
    return publics


def deleted_guards(index, path, qualName):
    """Return the HEAD tests that still guard a definition gone from HEAD, and those ``_default_reach`` keeps that name it.

    Promises:
    - Return the tests that still guard a definition gone from the newer side, wherever its name is defined now,
      plus the default-reach tests that name it when it was a top-level definition or its module is unreadable.
    """
    tests = set()
    for summary in index['modules'].values():
        if qualName in summary['kinds']:
            tests |= guards(index, summary['path'], qualName)
    tests |= guards(index, path, qualName)
    simple = qualName.rsplit('.', 1)[-1]
    summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
    if '.' not in qualName or summary is None or qualName.split('.')[0] not in summary['topDefs']:
        tests |= _default_reach(index, path, {
            name for name, found in index['tests'].items() if simple in found['names']
        })
    return tests


def _definition_guards_of(index, summary, path, qualName):
    """Return the guards of a definition; for a class, those of its methods too."""
    tests = guards(index, path, qualName)
    if summary['kinds'].get(qualName) == 'class':
        for other in summary['kinds']:
            if other.startswith(qualName + '.'):
                tests |= guards(index, path, other)
    return tests


def definition_guards(index, path, qualName, status, strict=False):
    """Return ``(tests, fallback)`` for one changed definition of a non-test module.

    ``strict`` is for a definition reached by a spread: a private one nothing
    public reaches then contributes nothing, instead of every guard of its module.

    Promises:
    - Return ``(tests, fallback)`` for one changed definition of a non-test module; ``fallback`` is True when the
      answer is broader than the definition's own guards.
    - Treat a deleted or unknown definition as ``deleted_guards`` does, a public one by its own guards, and a
      package's lazy-name hook by the tests that import a name from the package.
    - With ``strict``, return no tests for a private definition that nothing public reaches.
    """
    if qualName in ('__getattr__', '__dir__') and paths.code_reader(path, index['config']).is_package_init(path):
        # The lazy-name hook of a package: the tests ``_default_reach`` keeps that import a name from it.
        package = test_graph_index.dotted_name(path, index['config'])
        return _default_reach(index, path, {
            name for name, found in index['tests'].items()
            if any(target == package and member is not None for _b, target, member in found['allImports'])
        }), True
    summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
    if status == 'deleted' or summary is None or qualName not in summary['kinds']:
        return deleted_guards(index, path, qualName), False
    if qualName in summary['public']:
        return _definition_guards_of(index, summary, path, qualName), False
    tests = set()
    for public in _reaching_publics(summary, qualName):
        tests |= _definition_guards_of(index, summary, path, public)
    if tests or strict:
        return tests, False
    return module_guards(index, path), True


def _names_module(summary, path, dotted):
    """Return whether a test's Guards list names a module: the file, a folder holding it, or its dotted name."""
    for entry in summary['fileGuards']:
        if entry == path or path.startswith(entry.rstrip('/') + '/'):
            return True
    return dotted in summary['promises']


def opaque_guards(index, path):
    """Return every test that guards an opaque (unparseable) module.

    Those are the module's guards, the tests whose list names the module or a
    member of it (which cannot be resolved), and the tests that import it
    which ``_default_reach`` keeps.

    Promises:
    - Return the guards of an unparseable module: its module guards, the tests whose list names the module or a
      member of it, and the default-reach tests that import it.
    """
    dotted = test_graph_index.dotted_name(path, index['config'])
    tests = module_guards(index, path)
    for name, found in index['tests'].items():
        if _names_module(found, path, dotted) or any(entry.startswith(dotted + '.') for entry in found['promises']):
            tests.add(name)
    return tests | _default_reach(index, path, {
        name for name, found in index['tests'].items() if dotted in found['rawModules']})


def tests_below(index, pathSetup):
    """Return every test in the folder of a folder setup file, subfolders included.

    Promises:
    - Return every indexed test inside the folder setup file's folder, subfolders included.
    """
    folder = pathSetup.rsplit('/', 1)[0] + '/'
    return {name for name in index['tests'] if name.startswith(folder)}


def setup_closure(index, names):
    """Return the requested setup names plus every setup definition that asks for one of them.

    Promises:
    - Return ``names`` plus every setup definition of a folder setup file or setup module that asks, directly or
      through another setup definition, for one of them.
    """
    closure = set(names)
    grown = True
    while grown:
        grown = False
        for summary in index['setupProviders']:
            for name, args in summary['setupRequests'].items():
                if name not in closure and args & closure:
                    closure.add(name)
                    grown = True
    return closure


def _load_target(folder, literal, codePaths):
    """Return the first code path a load literal names from ``folder`` or an enclosing folder, or None."""
    if literal.startswith('/') or '\\' in literal or ':' in literal:
        return None
    parts = folder.split('/') if folder else []
    for depth in range(len(parts), -1, -1):
        candidate = posixpath.normpath(posixpath.join(*parts[:depth], literal))
        if candidate in codePaths:
            return candidate
    return None


def _load_holders(index):
    """Return ``{(path, holder): the code paths it loads}``, built once per index.

    A holder is a definition whose reader recorded load literals (``loads``):
    file names in its own text, beside a call that loads a file by its path.
    Each literal resolves against the holder file's folder, then each
    enclosing folder up to the root; the first tracked code file is kept.
    """
    if 'loadHolders' not in index:
        codePaths = {summary['path'] for summary in index['modules'].values()} | set(index['opaque'].values())
        found = {}
        for summary in index['modules'].values():
            folder = summary['path'].rpartition('/')[0]
            for qualName, literals in summary.get('loads', {}).items():
                targets = {target for literal in literals
                           if (target := _load_target(folder, literal, codePaths)) is not None}
                if targets:
                    found[summary['path'], qualName] = targets
        index['loadHolders'] = found
    return index['loadHolders']


def users(index, path, name):
    """Return ``{(path, qualified name)}`` of the definitions whose own text uses a top-level name or a member.

    A definition uses a name if it names it in the same file, or names an import
    that resolves to it (a module alias counts when the definition also names
    the attribute). A file loaded by a literal path works like a module alias:
    a definition uses a top-level name of it when its own text names that name
    and names a holder of the file (``_load_holders``): the holder itself, a
    holder in its own file, or a holder it imports by name. A definition uses a
    member ``C.m`` of its own file, a sibling member included, when its own
    text names ``m``. A function of the table's ``dispatch_file`` whose name starts with ``dispatch_prefix``
    uses every top-level name of the family modules that file imports, because
    it reaches them through a helper that returns the module.

    Promises:
    - Return all indexed direct users of the name, following alternative bindings and literal-path loads.
    - Count a same-file definition whose own text names a member's last name part as a user of that member.
    - Read only indexed facts; open no source file.
    """
    config = index['config']
    if 'usedBy' not in index:
        usedBy = {}
        holders = _load_holders(index)
        loaded = {key: {test_graph_index.dotted_name(target, config) for target in targets} for key, targets in holders.items()}
        for summary in index['modules'].values():
            home = summary['path']
            if paths.is_test_file(home, index['config']) or paths.is_folder_setup(home, index['config']):
                continue
            top = summary['topDefs'] | summary['topNames']
            members = {}
            for member in summary['kinds']:
                if '.' in member:
                    members.setdefault(member.rsplit('.', 1)[1], set()).add(member)
            direct = {}
            aliases = {}
            for bound, target, member in summary['allImports']:
                if not bound:
                    continue
                if target not in index['packages']:
                    continue
                entities = {('module', target)} if member is None else test_graph_index.resolve_member(index, target, member, set())
                for entity in entities:
                    if entity[0] == 'def':
                        direct.setdefault(bound, set()).add(entity[1:])
                    elif entity[0] == 'module':
                        aliases.setdefault(bound, set()).add(entity[1])
            # A holder named in a definition's text stands for the modules it loads.
            holderNames = {}
            for (holderPath, holder), modules in loaded.items():
                if holderPath == home:
                    holderNames.setdefault(holder.rsplit('.', 1)[-1], set()).update(modules)
            for bound, owners in direct.items():
                for owner in owners & loaded.keys():
                    holderNames.setdefault(bound, set()).update(loaded[owner])
            for qualName, refs in summary['refs'].items():
                own = qualName.split('.')[0]
                dispatch = bool(config['dispatch_file']) and home == config['packagePrefix'] + config['dispatch_file'] and qualName.startswith(
                    config['dispatch_prefix'])
                found = {(home, ref) for ref in (refs & top) - {own}}
                found |= {(home, member) for ref in refs & members.keys() for member in members[ref] if member != qualName}
                found |= {binding for ref in refs & direct.keys() for binding in direct[ref]}
                reached = set(loaded.get((home, qualName), ()))
                for alias, modules in aliases.items():
                    if alias in refs or dispatch:
                        reached |= modules
                for holder, modules in holderNames.items():
                    if holder in refs:
                        reached |= modules
                for module in reached & index['modules'].keys():
                    other = index['modules'][module]
                    for ref in refs & (other['topDefs'] | other['topNames'] | other['imports'].keys()):
                        found.update(entity[1:] for entity in test_graph_index.resolve_member(index, module, ref, set())
                                     if entity[0] == 'def')
                for key in found:
                    usedBy.setdefault(key, set()).add((home, qualName))
        index['usedBy'] = usedBy
    return index['usedBy'].get((path, name), set())


def spread_guards(index, path, name):
    """Return ``(tests, fallback, silent)`` for the definitions that directly use a top-level name.

    One level: the tests guarding each user, by name or by a whole-file or
    folder guard on the user's file. A user that is a ``dispatch_prefix`` function of the dispatch file is a
    conduit, so the direct users of that function count as well. A user no
    test guards contributes nothing and is returned in ``silent``.

    Promises:
    - Return ``(tests, fallback, silent)``: the tests guarding each definition that directly uses ``name``, by name
      or by a whole-file or folder guard on its file.
    - Follow a dispatch-prefix function of the dispatch file one step further to its own direct users.
    - List in ``silent`` each user that no test guards; it adds no tests.
    """
    config = index['config']
    tests = set()
    silent = []
    fallback = False
    todo = list(users(index, path, name))
    seen = set()
    while todo:
        key = todo.pop()
        if key in seen:
            continue
        seen.add(key)
        found, broad = definition_guards(index, key[0], key[1], 'changed', strict=True)
        found |= declared_path_guards(index, key[0])
        tests |= found
        fallback = fallback or broad
        if (config['dispatch_file'] and key[0] == config['packagePrefix'] + config['dispatch_file']
                and key[1].startswith(config['dispatch_prefix'])):
            todo.extend(users(index, key[0], key[1].split('.')[0]))
        elif not found:
            silent.append(key)
    return tests, fallback, sorted(silent)


def _reaches_name(found, packages, exported):
    """Return True if a test imports ``exported`` from one of ``packages`` or reads it as an attribute of one."""
    modules = {}
    for bound, target, member in found['allImports']:
        if member is not None and member == exported and target in packages:
            return True
        if bound:
            modules.setdefault(bound, set()).add(target if member is None else target + '.' + member)
    for chain in found['chains']:
        targets = modules.get(chain[0], ())
        for part in chain[1:]:
            if not targets:
                break
            if part == exported and packages.intersection(targets):
                return True
            targets = {dotted + '.' + part for dotted in targets}
    return False


def unit_guards(index, path, key, status):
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

    Promises:
    - Return ``(tests, fallback, silent)`` for one changed module-level unit of a non-test module: the tests that
      import it, those guarding same-file public definitions that reach it, and those guarding other files' direct
      users.
    - Also select a re-exported or ``__all__`` name's importers and attribute readers, and for a module docstring
      the guards of definitions that read ``__doc__``.
    - When nothing is found, return every guard of the module as a fallback, except for an added name, import or
      table entry, which selects nothing.
    """
    name = key[1:]
    base = name.split('[', 1)[0]
    home = test_graph_index.dotted_name(path, index['config'])
    summary = index['modules'].get(home)
    if summary is None:
        removed = index['removedImports'].get(home)
        if removed is not None and removed[0] == path and base in removed[1]:
            tests = opaque_guards(index, path)
            tests |= declared_path_guards(index, path)
            tests |= {test for test, found in index['tests'].items() if home in found['imported']}
            return tests, False, []
        return deleted_guards(index, path, base), False, []
    if key == facts.MODULE_PROMISE_UNIT:
        tests = module_guards(index, path)
        if path == summary['path'] and path in index['retainedModules']:
            tests |= declared_path_guards(index, path)
        return tests, False, []
    tests = set()
    broad = False
    silent = []
    if key == '@__doc__':
        for qualName, refs in summary['refs'].items():
            if '__doc__' in refs:
                found, wide = definition_guards(index, path, qualName, 'changed')
                tests |= found
                broad = broad or wide
    elif not key.startswith('@code:'):
        importOnly = base in summary['imports'] and base not in summary['kinds'] and base not in summary['topNames']
        tests |= guards(index, path, base, promises=not importOnly)
        for public in _reaching_publics(summary, base):
            tests |= _definition_guards_of(index, summary, path, public)
        found, broad, silent = spread_guards(index, path, base)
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
    return module_guards(index, path), True, silent


def data_guards(index, path, prose):
    """Return ``(tests, broad)`` for one changed data file.

    ``prose`` is True for an edit to regular Markdown, which keeps only the
    explicit file and folder guards. ``broad`` is True when a module named the
    file by its strings (or could not be parsed), which the caller reports as a
    fallback. The rules are those described for ``_select_for_data``.

    Promises:
    - Return ``(tests, broad)`` for one changed data file: the tests guarding the file or an enclosing folder (or
      listed root) and the tests whose readers read it.
    - For regular Markdown (``prose``), keep only those explicit file and folder guards.
    - Set ``broad`` when a module named the file in its strings or could not be parsed, which the caller reports as
      a fallback.
    """
    kind = paths.kind(path, index['config'])
    guards = {path}
    if kind != 'listed' or paths.is_prose(path):
        parts = path.split('/')
        guards.update('/'.join(parts[:depth]) + '/' for depth in range(1, len(parts)))
    elif kind == 'listed':
        guards.update(prefix for prefix, rootKind in index['config']['kinds'].items()
                      if rootKind == 'listed' and path.startswith(prefix))
    found = {name for name, test in index['tests'].items() if guards & test['fileGuards']}
    found.update(index['readerFiles'].get(path, ()))
    if kind == 'declared' or prose:
        return found, False
    needle = test_graph_index.needle(path, index['config'])
    named = [] if not index['config'].get('text_guards', True) else [
        (summary['path'], False) for summary in index['modules'].values()
        if needle in summary['dataNames']
    ]
    if kind != 'root_file' and index['config'].get('text_guards', True):
        named.extend((opaquePath, True) for opaquePath in index['opaque'].values())
    for pathModule, opaque in named:
        if paths.is_test_file(pathModule, index['config']):
            found.add(pathModule)
        elif paths.is_folder_setup(pathModule, index['config']):
            found |= tests_below(index, pathModule)
        else:
            found |= opaque_guards(index, pathModule) if opaque else module_guards(index, pathModule)
    if kind == 'listed':
        found |= {name for name, test in index['tests'].items() if path.split('/')[0] in test['lists']}
    return found, bool(named)


def declared_guards(index, path, name, status='changed'):
    """Return ``(tests, fallback, silent)`` for one declared source promise.

    A function's block reaches the tests that guard the function and, one
    call deep, those that guard its direct users (``_spread_guards``), the
    same-file users of a member included; a block
    with ``status`` ``'added'`` reaches only the function's guards. A
    top-of-file block reaches the tests whose list names the file, an
    enclosing folder or the module's dotted name, and the tests with no list
    that reach the module or its direct users by their reader's links.

    Promises:
    - Return ``(tests, fallback, silent)`` for one changed declared source promise.
    - A function's block reaches its guards and, one call deep, the guards of its direct users; an added block
      reaches only the function's guards.
    - A top-of-file block reaches the tests whose list names the file, an enclosing folder or the module's dotted
      name, and the no-list tests that reach the module or its direct users.
    """
    tests = declared_path_guards(index, path)
    wholeFile = bool(tests)  # a test that guards the file or its folder whole leaves no owner in it unguarded
    if name == facts.MODULE_PROMISE_UNIT:
        dotted = test_graph_index.dotted_name(path, index['config'])
        tests |= {test for test, found in index['tests'].items() if _names_module(found, path, dotted)}
        reached, fallback = opaque_guards(index, path), False
        summary = index['modules'].get(dotted)
        for top in sorted(summary['topDefs'] | summary['topNames']) if summary is not None else ():
            callers, broad, _silent = spread_guards(index, path, top)
            reached |= callers
            fallback |= broad
        tests |= {test for test in reached if test_graph_index.unlinked(index, test)}
        return tests, fallback, []
    summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
    name = name.removesuffix(facts.PROMISE_SUFFIX)
    if summary is None or name not in summary['kinds']:
        return tests, False, []
    guards, fallback = definition_guards(index, path, name, 'changed')
    if status == 'added':
        return tests | guards, fallback, []
    callers, broad, silent = spread_guards(index, path, name.split('.')[0])
    if '.' in name:  # a member's callers name the member, not its container
        found, wide, quiet = spread_guards(index, path, name)
        callers, broad, silent = callers | found, broad or wide, sorted(set(silent) | set(quiet))
    return tests | guards | callers, fallback or broad, [] if wholeFile else silent


def _export_aliases(oldIndex):
    """Return ``{(module, member): {(module, alias)}}`` for the import bindings of one index, read once."""
    if 'exportAliases' not in oldIndex:
        aliases = {}
        for module, summary in oldIndex['modules'].items():
            for alias in summary['imports']:
                for target, member in test_graph_index.bindings(summary, alias):
                    if member is not None:
                        aliases.setdefault((target, member), set()).add((module, alias))
        oldIndex['exportAliases'] = aliases
    return oldIndex['exportAliases']


def export_guards(oldIndex, index, path, name, declarations):
    """Return the tests a public binding reaches when its promise changed or disappeared, or None.

    ``name`` is a public import binding or ``__all__`` member of the module at
    ``path``. It is judged against ``oldIndex`` (where it is bound) and
    ``index`` (the newer side); None means the selector would not report it:
    it resolves to no definition with a promise, or its promise is the same.
    The tests are those whose Guards list names the binding under one of its
    exposed names, the file guards of the module, and the guards of callers
    that use the binding.

    Promises:
    - Return the tests a public binding or ``__all__`` member reaches when the promise it resolves to changed or
      disappeared between ``oldIndex`` and ``index``.
    - Return None when the binding resolves to no definition with a promise or the promise is unchanged.
    - The tests are those whose Guards list names the binding under one of its exposed names, the module's file
      guards and the guards of callers that use it.
    """
    config = index['config']
    facade = config['packageName'] + '.' + config['reexport_module'] if config['reexport_module'] else None
    aliases = _export_aliases(oldIndex)
    module = test_graph_index.dotted_name(path, config)
    old = oldIndex['modules'].get(module)
    if old is None:
        return None
    new = index['modules'].get(module, {})
    lost = old['exports'] - new.get('exports', set())
    before = {owner: found for owner in test_graph_index.resolve_member(oldIndex, module, name, set())
              if (found := declarations(owner, old=True))}
    if not before:
        return None
    if name not in lost:
        current = {owner: found for owner in test_graph_index.resolve_member(index, module, name, set())
                   if (found := declarations(owner, old=False))}
        if before == current or (len(before) == len(current) == 1 and
                                 next(iter(before.values())) == next(iter(current.values()))):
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
        if any(_name_matches(home, alias, guard, config)
               for home, alias in owners for guard in summary['promises'])
    } | _default_reach(oldIndex, path, {test for test, summary in oldIndex['tests'].items() if uses_export(summary)})
    callers = set()
    for _, ownerPath, ownerName in before:
        for callerPath, callerName in users(oldIndex, ownerPath, ownerName):
            caller = oldIndex['modules'].get(test_graph_index.dotted_name(callerPath, config))
            if caller is not None and uses_export(caller):
                callers |= definition_guards(oldIndex, callerPath, callerName, 'changed', strict=True)[0]
    if name in lost or module == facade or direct or callers:
        direct |= declared_path_guards(oldIndex, path)
        return direct | callers
    return None


def declared_path_guards(index, path):
    """Return guards naming the source or one of its enclosing directories.

    Promises:
    - Return the tests whose Guards list names ``path`` or one of its enclosing folders.
    """
    parts = path.split('/')
    names = {path} | {'/'.join(parts[:depth]) + '/' for depth in range(1, len(parts))}
    return {test for test, summary in index['tests'].items() if names & summary['fileGuards']}


def plugin_calls(tree, config):
    """Return ``({source path: the call paths it declares}, {source paths its reader refuses})`` for plugin sources.

    The declared calls come from the reader's facts (``calls``), as every other declaration does.

    Promises:
    - Return ``({source path: declared call paths}, {unreadable source paths})`` for every plugin source in
      ``tree``, using the reader's ``calls`` facts.
    - Leave out sources that declare no calls; put a source its reader cannot summarize in the unreadable set.
    """
    calls, unreadable = {}, set()
    for path, raw in tree.items():
        if paths.source_plugin(path, config) is None:
            continue
        summary = languages.summarize(
            paths.code_reader(path, config), path, raw, config, isTest=paths.is_test_file(path, config),
        )
        if summary is None:
            unreadable.add(path)
        elif summary['calls']:
            calls[path] = summary['calls']
    return calls, unreadable


def plugin_test_guards(tree, config):
    """Return the guard every native test of a plugin carries from configuration: the setup file it loads.

    This is not a reader fact. The guards a test lists in its own header come from its reader; the setup file is
    named in ``[tool.test_graph.plugins.<name>]``, so a setup edit reruns every test of that plugin.

    Promises:
    - Return ``{native test path: {setup file, configured runner inputs}}`` for every test of an enabled plugin, so
      a setup edit reruns all of that plugin's tests.
    """
    guards = {}
    for path in tree:
        name = paths.test_plugin(path, config)
        if name in config.get('plugins', {}) and paths.source_plugin(path, config) is not None:
            entry = config['plugins'][name]
            guards[path] = {entry['setup'], *test_graph_config.plugin_inputs(name, entry)}
    return guards
