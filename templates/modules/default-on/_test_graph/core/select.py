# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Name tests whose declared promises or test inputs changed.

  python test_graph.py select [BASE [HEAD]]
  python test_graph.py replay --commits FILE

BASE and HEAD are git revisions or ``WORKTREE``; the defaults are ``HEAD`` and
``WORKTREE``. ``select`` prints one test path per line; what no test guards,
the broad cases and the paths it did not analyze go to stderr. ``replay``
runs ``select`` on each commit in FILE (one revision per line) against its
parent, and prints the test files each commit added or edited: selected when
the commit's package change selects them (their own edit does not count), else
missed, marked new or edited, with the saved pass seconds of the selected files.

This module selects from the trees ``trees.py`` reads, the index ``index.py`` builds and the guard rules in
``guards.py``. It reads source only through the language readers (``languages/``), which parse it and never
import or run it, writes no file, and uses only the standard library.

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
- ``select_tests`` selects a test with a ``Guards:`` list for product code only
  through that list and promise callers; a test with no list through its
  reader's default links (imports, calls, includes); for support code under the
  tests root it follows exact imports, re-exports and setup requests for every test.
  A changed test body selects its own file.
- A parsed test guard-list edit selects that test alone; formatting that leaves
  the parsed declaration unchanged does not select it. A new test selects itself.
- A changed or lost function promise reaches its guards and the guards of its
  direct callers in the same file or another file, including literal-path loaders. A
  top-of-file promise reaches the tests whose list names the file, and the
  tests with no list that reach it by their reader's links. An
  unreadable declaration withholds credit from tests whose promises cannot be compared.
- Data changes select exact file guards and matching glob guards as well
  as the existing name and import routes. Root files match complete names and are
  always data. Broad notebook selection follows declared promises and folder data.
- A glob has the same selection and coverage edges as its whole-file matches.
- Edits to existing regular Markdown select only declared file or glob
  guards. Added, deleted, unreadable and nonregular paths retain the data rules.
- ``read_revision`` reads one commit's tree as ``select`` does, or returns None.
"""

import hashlib
import re
import statistics
from pathlib import Path

from . import config as test_graph_config, facts, guards as test_graph_guards, index as test_graph_index, keys as test_graph_keys, paths as test_graph_paths, trees
from .. import languages


def changed_definitions(oldTree, newTree, config):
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

    Promises:
    - Return ``{'definitions': [(path, qualified name, status)], 'opaque': [path]}`` for every file whose bytes
      differ, with status ``added``, ``deleted`` or ``changed``.
    - List a changed module that is opaque on either side under ``opaque``; a rename shows as a deletion and an
      addition.
    """
    definitions = []
    opaque = []
    for path in sorted(set(oldTree) | set(newTree)):
        oldBytes = oldTree.get(path)
        newBytes = newTree.get(path)
        if oldBytes == newBytes:
            continue
        promises = not test_graph_paths.is_test_file(path, config)
        reader = test_graph_paths.code_reader(path, config)
        oldOpaque, oldDigests = languages.definition_digests(reader, path, oldBytes, config, promises=promises)
        newOpaque, newDigests = languages.definition_digests(reader, path, newBytes, config, promises=promises)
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
# The public entry points
# ---------------------------------------------------------------------------


def _select_for_data(index, paths, proseEdits, selected, unguarded, fallbacks):
    """Add guards for changed data and changed declared-root promises.

    A module names a file if its strings (a docstring aside) hold the names
    ``_needle`` gives. A test that names it selects itself, a folder setup file
    the tests below it, any other module all its guards (a fallback); an
    unparseable module is taken to name changed folder data. A root file
    needs an exact guard or complete root path literal. Two more
    rules, for the roots that are not walked: a test whose listing call
    (``glob``, ``iterdir`` and the like) takes a receiver or argument built
    from a ``listed`` root's folder name, directly or through one local
    assignment, is selected by any change there; and a changed
    ``.py`` file under a ``plain`` root selects the tests that import its
    dotted name in any absolute form, or hold a string equal to it.
    Declared roots keep only explicit guards and enter here after a promise
    change or an unverifiable declaration.
    """
    for path in paths:
        found, broad = test_graph_guards.data_guards(index, path, path in proseEdits)
        selected |= found
        if broad:
            fallbacks.append((path, ''))
        if not found:
            unguarded.append((path, ''))


def _is_promise_unit(name):
    return name == facts.MODULE_PROMISE_UNIT or name.endswith(facts.PROMISE_SUFFIX)


def _changed_exports(oldIndex, index, paths, declarations):
    """Yield public bindings whose previous promise changed or disappeared."""
    config = index['config']
    for path in sorted(paths):
        module = test_graph_index.dotted_name(path, config)
        old = oldIndex['modules'].get(module)
        if old is None:
            continue
        new = index['modules'].get(module, {})
        lost = old['exports'] - new.get('exports', set())
        rebound = {
            name for name in old['imports']
            if name in old['public'] and test_graph_index.bindings(new, name) != test_graph_index.bindings(old, name)
        }
        for name in sorted(lost | rebound):
            affected = test_graph_guards.export_guards(oldIndex, index, path, name, declarations)
            if affected is not None:
                yield path, affected


def _select_setup_promises(index, previous, oldTree, newTree, changes, opaque, selected, unguarded, fallbacks):
    """Apply written setup guards and protect against unreadable declarations."""
    if not (changes or opaque):
        return
    sides = ((previous, oldTree), (index, newTree))
    edges = [test_graph_guards.index_guards(side, tree, test_graph_guards.owner_names(side))[0]
             for side, tree in sides] if changes else []
    testPaths = {path for path in newTree if test_graph_paths.is_test_file(path, index['config'])}
    for path, unit in sorted(changes):
        name = '' if unit == facts.MODULE_PROMISE_UNIT else unit.removesuffix(facts.PROMISE_SUFFIX)
        guards = set()
        for mapping in edges:
            guards |= test_graph_guards.explicit(mapping, (path, name))
        selected |= guards & testPaths
        if not guards:
            unguarded.append((path, name))
    for path in sorted(opaque):
        roots = previous['setupRoots'].get(path, set()) | index['setupRoots'].get(path, set())
        folders = tuple(root.rsplit('/', 1)[0] + '/' for root in roots)
        possible = {test for side, _tree in sides for test, summary in side['tests'].items()
                    if summary['promises'] or test in test_graph_guards.declared_path_guards(side, path)}
        possible.update(path for side, _tree in sides for path in side['opaque'].values())
        selected |= {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        fallbacks.append((path, ''))


def _declared_changes(paths, oldTree, newTree, config):
    """Find changed path membership, changed document promises and unknown documents."""
    changed, unknown = set(), set()
    for path in paths:
        if test_graph_paths.kind(path, config) != 'declared':
            continue
        if (path in oldTree) != (path in newTree):
            changed.add(path)
        if not test_graph_paths.is_declared_source(path, config) or test_graph_paths.code_reader(path, config) is not None:
            continue
        old, new = oldTree.get(path), newTree.get(path)
        document = test_graph_paths.document_reader(path)
        try:
            notebook = document.is_notebook(path)
            before = document.read_document(old, notebook=notebook) if old is not None else None
            after = document.read_document(new, notebook=notebook) if new is not None else None
        except facts.OPAQUE_ERRORS:
            unknown.add(path)
        else:
            if before != after:
                changed.add(path)
    return changed, unknown


def _select_guard_edits(oldCode, newCode, edited, selected, dataChanged, config):
    """Select edited test declarations, reporting those independent of changed data."""
    changedInputs = set(dataChanged)
    guardOnly = set()
    for path in edited:
        if path in selected or path not in oldCode:
            continue
        reader = test_graph_paths.code_reader(path, config)
        before = languages.guard_declaration(reader, path, oldCode[path], config)
        after = languages.guard_declaration(reader, path, newCode[path], config)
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


def _edited_owner_tests(oldTree, newTree, config, guardCaches):
    """Return the tests that name an owner or file whose own content differs between two trees.

    A whole-file or owner guard follows edits to that input. The plugin
    entries also distinguish a caller's promise input from a body change. A
    tracked program a runner names in ``project_inputs`` (an ``input:`` entry)
    selects that language's tests when it changes.
    """
    keys = []
    inputs = {path for name, entry in config.get('plugins', {}).items()
              for path in test_graph_config.plugin_inputs(name, entry)}
    for tree, cache in zip((oldTree, newTree), guardCaches):
        ids = _Ids((path, hashlib.sha1(raw, usedforsecurity=False).hexdigest()) for path, raw in tree.items())
        for path in inputs:
            if path in tree and re.fullmatch(rb'[a-f0-9]{40}', tree[path]):
                ids[path] = tree[path].decode('ascii')
        keys.append(test_graph_keys.result_keys(tree, ids, config, guard_cache=cache))
    picked, unverified, guarded = set(), set(), set()
    invalid = []
    for test, current in keys[1].items():
        stored = keys[0].get(test, {})
        wanted = lambda held: {name: value for name, value in held.items()
                               if name.startswith(('body:', 'file:', 'plugin:', 'prebuilt:', 'reader:file:', 'input:'))}
        if test_graph_keys.key_mismatch(wanted(stored), wanted(current)):
            picked.add(test)
        for name, value in current.items():
            if name.startswith('invalid:'):
                invalid.append((test, name.removeprefix('invalid:')))
            if name.startswith('plugin:'):
                if value == 'unresolved' or value.startswith('unverified:'):
                    unverified.add(test)
                elif name.startswith('plugin:file:'):
                    guarded.add(name.removeprefix('plugin:file:'))
    return picked, unverified, guarded, invalid


@languages.reuse_source_analysis()
def select_tests(oldTree, newTree, config, worktreeLimited=False):
    """Name the test files to rerun for the difference between two trees.

    Promises:
    - Shared setup edits surface for a verification decision. A readable
      setup declaration affects saved passes through its explicit guards.
    - Parsed test guard edits select their own test. Outside the tests root a
      test with a ``Guards:`` list is selected only through it: a code edit
      selects the tests whose guards name the changed function or file; a
      changed or removed function promise also selects the guards of its
      direct users, one call deep, including callers in other files and literal-path loaders. An added
      function block selects only the function's guards; a top-of-file block
      change selects only the tests whose list names the file, a matching glob
      or its dotted name. A test with no list is selected through
      its reader's default links (imports, calls, includes) by the same rules.
    - Resolve each side from its own inputs. A change to required reader metadata selects tests guarding
      the affected source. Resolving a call alone does not select them for a callee body edit.
    - A file-wide ``Calls:`` declaration still covers every Promise in the named file, even when an automatic
      link also reaches one of them.
    - Compare glob membership on both sides, including the first addition and last deletion.
    - A change to a tracked prebuilt input selects tests of the compilers that can read it.
    - A change to a tracked program a runner names in ``project_inputs`` selects that language's tests.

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
        ``__doc__``). ``unguarded``: changed definitions, units, setup definitions and
        data files no test guards, as ``(path, name)`` (the name is empty for
        a data file or a whole folder setup file). ``fallbacks``: broad cases, as
        ``(path, name)``; the name is empty for a whole opaque module, a
        folder setup file or a data file. ``notAnalyzed``: changed paths outside every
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
        or (test_graph_paths.is_declared_source(path, config) and test_graph_paths.refused_source(newTree.get(path)))
    ]
    readerInputs = {*getattr(oldTree, 'reader_inputs', {}), *getattr(newTree, 'reader_inputs', {}),
                    *getattr(oldTree, 'prebuilt_inputs', {}), *getattr(newTree, 'prebuilt_inputs', {})}
    notAnalyzed = [path for path in changedPaths if path not in readerInputs
                   and not test_graph_paths.is_code_path(path, config) and not test_graph_paths.is_data(path, config)]
    dataChanged = [path for path in changedPaths if test_graph_paths.is_data(path, config) and test_graph_paths.kind(path, config) != 'declared']
    declaredChanges, unknownDocuments = _declared_changes(changedPaths, oldTree, newTree, config)
    proseEdits = {path for path in dataChanged if trees.regular_prose(path, oldTree.get(path, b''))
                  and trees.regular_prose(path, newTree.get(path, b''))}
    oldCode = {path: raw for path, raw in oldTree.items() if test_graph_paths.is_code_path(path, config)}
    newCode = {path: raw for path, raw in newTree.items() if test_graph_paths.is_code_path(path, config)}
    report = changed_definitions(oldCode, newCode, config)
    edited = sorted(
        path for path in newCode
        if test_graph_paths.is_test_file(path, config) and oldCode.get(path) != newCode[path]
    )
    selected = set()
    unguarded = []
    fallbacks = []
    # Nothing analyzed differs: nothing to select, so the HEAD tree is not parsed.
    needles = {test_graph_index.needle(path, config) for path in dataChanged if path not in proseEdits}
    testsPrefix = config['testsPrefix']
    definitions = report['definitions']
    changedBindings = {
        path for path, name, status in definitions
        if not path.startswith(testsPrefix) and status != 'added'
        and name.startswith('@') and not name.startswith('@code:')
        and name != facts.MODULE_PROMISE_UNIT
    }
    unknownPython = {path for path in changedPaths if test_graph_paths.code_reader(path, config) is not None and test_graph_paths.is_declared_source(path, config)
                     and (test_graph_paths.refused_source(oldTree.get(path)) or test_graph_paths.refused_source(newTree.get(path)))}
    # An owner whose body changed but whose Promises did not selects nothing (saved passes stay current),
    # yet one with a Promises block and no guard must still be named unguarded.
    bodyOwners = []
    promisedNames = {}
    for path, qualName, status in definitions:
        if (path.startswith(testsPrefix) or status == 'deleted' or qualName.startswith('@')
                or _is_promise_unit(qualName) or path not in newCode):
            continue
        if path not in promisedNames:
            promisedNames[path] = languages.definition_digests(test_graph_paths.code_reader(path, config), path, newCode[path], config, promises=True)[1]
        if qualName + facts.PROMISE_SUFFIX in promisedNames[path]:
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
        summary = test_graph_index.summarize(path, oldCode[path], config)
        if summary is not None:
            imported = summary['imports'].keys() - summary['topDefs'] - summary['topNames']
            if imported:
                removedImports[test_graph_index.dotted_name(path, config)] = (path, imported)
    oldCache, newCache = {}, {}
    index = (test_graph_index.build_index(newCode, config, needles, removedImports=removedImports, snapshot=newTree, guard_cache=newCache)
             if needsIndex else None)
    if index is not None:
        index['added'] = set(newCode) - set(oldCode)
        index['guardMemo'] = {}
        index['retainedModules'] = (oldCode.keys() & newCode.keys()) - set(report['opaque'])
    priorIndex = None

    def previous_index():
        nonlocal priorIndex
        if priorIndex is None:
            priorIndex = test_graph_index.build_index(oldCode, config, removedImports=removedImports, snapshot=oldTree, guard_cache=oldCache)
        return priorIndex

    promiseDigests = {}

    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def':
            return {}
        _tag, path, qualName = owner
        key = (path, old)
        if key not in promiseDigests:
            code = oldCode if old else newCode
            promiseDigests[key] = languages.definition_digests(test_graph_paths.code_reader(path, config), path, code.get(path), config, promises=True)[1]
        return {
            name[len(qualName):]: digest for name, digest in promiseDigests[key].items()
            if name.endswith(facts.PROMISE_SUFFIX) and (name == qualName + facts.PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    setupPaths = set(index['setupRoots']) if index is not None else set()
    registrationChanged = any(
        test_graph_paths.is_folder_setup(path, config)
        and name.split('[', 1)[0] == test_graph_paths.code_reader(path, config).SETUP_REGISTRATION_UNIT
        for path, name, _status in definitions
    ) or any(test_graph_paths.is_folder_setup(path, config) for path in report['opaque'])
    lostHelper = any(path.startswith(testsPrefix) and not test_graph_paths.is_test_file(path, config)
                     for path in oldCode.keys() - newCode.keys())
    if index is not None and (registrationChanged or lostHelper):
        setupPaths.update(previous_index()['setupRoots'])
    setupPromises, setupReview = set(), set()
    if index is not None:
        for path, qualName in bodyOwners:
            if not test_graph_guards.declared_guards(index, path, qualName + facts.PROMISE_SUFFIX)[0]:
                unguarded.append((path, qualName))
    for path, qualName, status in definitions:
        if not path.startswith(testsPrefix):
            if not _is_promise_unit(qualName):
                continue
            productPaths.add(path)
            tests, fallback, silent = set(), False, []
            for side in ([index] if status == 'added' else [previous_index(), index]):
                found, broad, missed = test_graph_guards.declared_guards(side, path, qualName, status)
                tests |= found
                fallback |= broad
                silent.extend(missed)
            selected |= tests
            unguarded.extend(silent)
            if fallback:
                fallbacks.append((path, qualName.removesuffix(facts.PROMISE_SUFFIX)))
            if not tests:
                unguarded.append((path, qualName.removesuffix(facts.PROMISE_SUFFIX)))
            continue
        if test_graph_paths.is_test_file(path, config):
            if path in newCode:
                selected.add(path)
            continue
        if path in setupPaths:
            if _is_promise_unit(qualName):
                setupPromises.add((path, qualName))
            else:
                setupReview.add((path, qualName))
            continue
        summary = index['modules'].get(test_graph_index.dotted_name(path, config))
        parts = qualName.split('.')
        silent = []
        if qualName.startswith('@'):
            tests, fallback, silent = test_graph_guards.unit_guards(index, path, qualName, status)
        elif summary is not None and any(
            summary['kinds'].get('.'.join(parts[:end])) == 'function' for end in range(1, len(parts))
        ):
            continue  # inside a function, whose own hash already covers it
        else:
            tests, fallback = test_graph_guards.definition_guards(index, path, qualName, status)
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
        elif test_graph_paths.is_test_file(path, config):
            if path in newCode:
                selected.add(path)
        else:
            fallbacks.append((path, ''))
            affected = test_graph_guards.opaque_guards(index, path) | test_graph_guards.opaque_guards(previous_index(), path)
            affected |= test_graph_guards.declared_path_guards(index, path)
            if not path.startswith(testsPrefix):
                productPaths.add(path)
                declared = test_graph_paths.is_declared_source(path, config)
                for side in (previous_index(), index):
                    if declared:
                        affected.update(test_graph_guards.declared_path_guards(side, path))
                    summary = side['modules'].get(test_graph_index.dotted_name(path, config))
                    if summary is not None:
                        for name in summary['kinds']:
                            affected |= test_graph_guards.declared_guards(side, path, name + facts.PROMISE_SUFFIX)[0]
                oldUnreadable = path in oldCode and languages.definition_digests(
                    test_graph_paths.code_reader(path, config), path, oldCode[path], config, promises=True)[0]
                if oldUnreadable:
                    # A prior declaration may have disappeared. Known imports and guards
                    # cannot resolve name-only guards against that lost source.
                    for side in (previous_index(), index):
                        affected |= {test for test, summary in side['tests'].items() if summary['promises']}
                        affected |= {test for test in side['opaque'].values() if test_graph_paths.is_test_file(test, config)}
                    affected |= {test for test in newCode if test_graph_paths.is_test_file(test, config)}
                if not affected:
                    affected |= {test for test in newCode if test_graph_paths.is_test_file(test, config)}
            selected |= affected
            if test_graph_paths.is_declared_source(path, config):
                unverified.update(affected)
    if setupPromises or opaqueSetup:
        _select_setup_promises(index, previous_index(), oldTree, newTree, setupPromises, opaqueSetup,
                               selected, unguarded, fallbacks)
    _select_for_data(index, dataChanged, proseEdits, selected, unguarded, fallbacks)
    removed = set(dataChanged) - newTree.keys()
    if removed:
        prior = previous_index()
        guarded = {path for path in removed if path in prior['pathGuards']}
        for path in guarded:
            selected.update(prior['pathGuards'][path])
        unguarded = [unit for unit in unguarded if unit[0] not in guarded]
    if dataChanged and config.get('plugins'):
        earlier = previous_index()['readerFiles']
        selected.update(test for path in dataChanged for test in earlier.get(path, ()))
    declaredChanges.update(path for path in productPaths if test_graph_paths.kind(path, config) == 'declared')
    for path in sorted(declaredChanges | unknownDocuments):
        guards = test_graph_guards.declared_path_guards(index, path) | test_graph_guards.declared_path_guards(previous_index(), path)
        if path in unknownDocuments:
            unverified.update(guards or {test for test in newCode if test_graph_paths.is_test_file(test, config)})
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
            test_graph_paths.kind(path, config) in ('plain', 'listed') and (path in dataChanged or path in productPaths)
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
    invalid = []
    if changedPaths or config.get('plugins'):
        affected, pluginUnverified, pluginGuarded, invalid = _edited_owner_tests(
            oldTree, newTree, config, (oldCache, newCache))
        selected.update(affected)
        unverified.update(pluginUnverified)
        unguarded = [unit for unit in unguarded if unit[1] or unit[0] not in pluginGuarded]
    printable = sorted(path for path in selected if test_graph_paths.is_test_file(path, config) and path.isprintable())
    return {
        'selected': printable,
        'invalidGuards': invalid,
        'guard_only': guardOnly,
        'unverified': sorted(unverified & set(printable)),
        'edited': edited,
        'changed': report['definitions'],
        'unguarded': sorted(set(unguarded)),
        'fallbacks': sorted(set(fallbacks)),
        'setupReview': sorted(setupReview),
        'notAnalyzed': notAnalyzed,
        'notPrinted': sorted(selected - set(printable)),
        'opaque': sorted(index['opaque'].values()) if index else [],
        'worktreeLimited': bool(worktreeLimited),
    }


def read_revision(root, sha, config):
    """Return ``(tree, ids)`` for one commit, as ``select`` builds its newer side, or None.

    Every Git call is local: it fetches nothing and honors no replace ref. None
    unless ``sha`` is a 40-hex commit id that Git returns unchanged, or if Git
    fails. A blob over the size limit reads as an unparseable stand-in.

    Promises:
    - Read only a verified 40-hex commit through local Git and return its tree and IDs.
    - Return None on revision or Git read failure; mark oversized source as unparseable.
    """
    if not isinstance(sha, str) or not re.fullmatch(test_graph_paths.HEX40, sha):
        return None
    try:
        if trees.verify_revision(root, sha) != sha:
            return None
        listing = trees.list_revision(root, sha)
        _old, tree = trees.build_trees(root, {}, listing, False, config)
    except (OSError, RuntimeError):
        return None
    ids = {}
    for path, (blobId, content) in listing.items():
        ids[path] = blobId if test_graph_paths.is_code_path(path, config) else trees.data_value(path, blobId, content).decode('ascii')
    for path, raw in tree.items():
        if len(raw) > facts.SIZE_LIMIT_BYTES:
            tree[path] = b'\0oversized ' + ids[path].rpartition(':')[2].encode('ascii')
    return tree, ids


def failure_spread(tree, failedFiles, config):
    """Return the test files that guard the direct users of what a failed file guards.

    Every definition of the package and the test helpers is asked which test
    files guard it (``guards``: a product definition through ``Guards:`` lists
    and the import reach of tests with no list, a test helper by import too); those that a failed file guards are
    kept, and the union of ``_spread_guards`` over their top-level names is
    returned, one level, minus the failed files themselves.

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
    index = test_graph_index.build_index({path: raw for path, raw in tree.items() if test_graph_paths.is_code_path(path, config)}, config, snapshot=tree)
    spread = set()
    for summary in index['modules'].values():
        path = summary['path']
        if test_graph_paths.is_test_file(path, config) or test_graph_paths.is_folder_setup(path, config):
            continue
        tops = {
            qualName.split('.')[0] for qualName in summary['refs']
            if test_graph_guards.guards(index, path, qualName) & failed
        }
        for top in tops:
            spread |= test_graph_guards.spread_guards(index, path, top)[0]
    if config.get('plugins'):
        calls, _ = test_graph_guards.plugin_calls(tree, config)
        pluginGuards = test_graph_guards.plugin_test_guards(tree, config)
        paths = {path for path in tree if test_graph_paths.kind(path, config) is not None}
        edges, _, _, _ = test_graph_guards.index_guards(
            index, paths, test_graph_guards.owner_names(index), plugin_guards=pluginGuards)
        failedInputs = {path for (path, _), tests in edges.items() if tests & failed}
        for caller, targets in calls.items():
            if failedInputs.intersection(targets):
                spread.update(*(found for (path, _name), found in edges.items() if path == caller))
    return sorted(
        path for path in spread - failed
        if test_graph_paths.is_test_file(path, config) and path.isprintable()
    )


def replay(root, pathCommits, seconds, out, err, config):
    """Measure the selector on each commit; return the exit status.

    Every line of ``pathCommits`` is a revision; one that does not verify, or
    has no parent, is refused with status 2. For each commit, the selection is
    computed on two trees that differ only under the package folder: the parent's
    package with the commit's everything else, against the commit's whole tree.
    So a test file the commit itself added or edited is selected only when the
    package change selects it. Each test file the commit added or edited is
    printed as ``selected``, or as ``missed`` with ``new`` or ``edited``; the
    last line gives the pairs selected over all pairs (recall). ``seconds`` maps
    a test file to its saved pass seconds; when it holds any, each commit adds
    ``seconds X of Y`` (X the selected files' seconds, Y every file's) and the
    end adds their median.

    Promises:
    - Return 2 when a listed revision does not verify or has no parent, or the commits file cannot be read.
    - For each commit, print every test file it added or edited as ``selected`` or ``missed`` (``new`` or
      ``edited``), judged on two trees that differ only under the package folder, then print the recall over all
      pairs.
    - With saved seconds, print each commit's selected seconds out of the seconds of every file with a saved pass.
    """
    try:
        revs = Path(pathCommits).read_text(encoding='utf-8').split()
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f'replay failed: {type(error).__name__}', file=err)
        return 2
    commits = []
    for rev in revs:
        sha = trees.verify_revision(root, rev)
        parent = None if sha is None else trees.verify_revision(root, sha + '^1')
        if parent is None:
            print(f'refused: {test_graph_paths.display(rev)} is not a commit with a parent here', file=err)
            return 2
        commits.append((sha, parent))
    total = sum(seconds.values())
    pairs = hits = 0
    spent = []
    sourceRoots = (config['packagePrefix'],) if config['packagePrefix'] else tuple(
        prefix for prefix, kind in config['kinds'].items() if kind == 'code')
    for sha, parent in commits:
        try:
            parentListing = trees.list_revision(root, parent)
            commitListing = trees.list_revision(root, sha)
            # Package from the parent; everything else from the commit.
            oldListing = {
                path: entry for path, entry in commitListing.items()
                if not path.startswith(sourceRoots)
            }
            oldListing.update(
                (path, entry) for path, entry in parentListing.items()
                if path.startswith(sourceRoots)
            )
            oldTree, newTree = trees.build_trees(root, oldListing, commitListing, False, config)
            selected = set(select_tests(oldTree, newTree, config)['selected'])
        except (OSError, RuntimeError, ValueError, MemoryError) as error:
            print(f'git failed: {error}', file=err)
            return 2
        except Exception as error:  # a crash must never look like "nothing selected"
            print(f'internal error: {type(error).__name__}', file=err)
            return 2
        edited = []
        for path, (blobId, _content) in commitListing.items():
            if test_graph_paths.is_test_file(path, config) and (
                path not in parentListing or parentListing[path][0] != blobId
            ):
                if not path.isprintable():  # as in select: named on stderr, never a pair
                    print(f'not printed: {test_graph_paths.display(path)}', file=err)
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


def print_selection(result, out, err, config):
    """Print a selection: test paths to ``out``, everything else to ``err``; return 0.

    Promises:
    - Print each selected test path to ``out``, one per line, and every other finding (unguarded, fallback, setup
      review, not analyzed, not printed, opaque, worktree limit) to ``err``; return 0.
    """
    for path in result['selected']:
        print(path, file=out)
    for test, token in result.get('invalidGuards', ()):
        print(f'{test_graph_paths.display(test)}: {test_graph_keys.guard_diagnostic(token)}', file=err)
    for path, name in result['unguarded']:
        print(f'unguarded: {test_graph_paths.display(path)} {name}'.rstrip(), file=err)
    for path, name in result['fallbacks']:
        print(f'fallback: {test_graph_paths.display(path)} {name}'.rstrip(), file=err)
    for path, name in result['setupReview']:
        print(f'setup review: {test_graph_paths.display(path)} {test_graph_paths.display(name)}'.rstrip(), file=err)
    for path in result['notAnalyzed']:
        print(f'not analyzed: {test_graph_paths.display(path)}', file=err)
    for path in result['notPrinted']:
        print(f'not printed: {test_graph_paths.display(path)}', file=err)
    for path in result['opaque']:
        print(f'opaque (cannot be parsed, guards unknown): {test_graph_paths.display(path)}', file=err)
    if result['worktreeLimited']:
        print(
            f'working tree: changes outside {", ".join(config["kinds"])} are not checked',
            file=err,
        )
    return 0

