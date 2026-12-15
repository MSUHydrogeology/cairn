# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Result keys: the hashes a saved result depends on.

Promises:
- ``result_keys`` gives each test file the hashes of what it guards and uses, built from the
  selector's own guard rules; no hash depends on ``ast.dump``.
"""

import hashlib
import json
import re

from . import config as test_graph_config, facts, guards as test_graph_guards, index as test_graph_index, paths as test_graph_paths, trees
from .. import languages


def _stable_hash(path, raw, blob, config):
    """Return the key value for a whole file: its reader's comment-free digest, else its Git blob id ``blob``.

    A path no code reader handles keeps its blob id.
    """
    reader = test_graph_paths.code_reader(path, config)
    return blob if reader is None else languages.file_digest(reader, path, raw, blob, config)
_INPUT_DIGESTS = {}


def _sha256(text):
    """Return the SHA-256 of text as hex."""
    return hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()


def _blob_of(path, ids):
    """Return the 40-hex blob id inside a path's id value."""
    return ids.get(path, '').rpartition(':')[2]


def nests_outside_functions(summary, name, qualName):
    """Return True if ``qualName`` is nested in the top-level ``name`` with no function between them.

    Promises:
    - Return True when ``qualName`` sits inside the top-level ``name`` through classes only; False when a function
      lies between them or ``qualName`` is not under ``name``.
    """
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
    from_coverage = test_graph_guards.explicit
    setup = path in index['setupRoots']
    below = set()
    for pathSetup in index['setupRoots'].get(path, ()):
        below |= test_graph_guards.tests_below(index, pathSetup)
    fileGuards = test_graph_guards.declared_path_guards(index, path)
    dotted = test_graph_index.dotted_name(path, index['config'])
    reader = test_graph_paths.code_reader(path, index['config'])
    summary = index['modules'].get(dotted)
    layout = reader.source_layout(raw) if summary is not None and path not in opaque else None
    prefix = f'support:{path}::'
    if summary is None or layout is None:
        holders = test_graph_guards.opaque_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
        if setup:
            folders = tuple(root.rsplit('/', 1)[0] + '/' for root in index['setupRoots'].get(path, ()))
            possible = {test for test, found in index['tests'].items() if found['promises'] or test in test_graph_guards.declared_path_guards(index, path)}
            possible.update(opaque for opaque in index['opaque'].values())
            holders |= below | {test for test in testPaths if not folders or test.startswith(folders) or test in possible}
        yield prefix + '@rest', 'opaque:' + _blob_of(path, ids), holders
        return
    kinds = reader.setup_kinds(layout) if setup else {}
    groups, rest = reader.line_groups(layout)

    def direct(name):
        if kinds.get(name) == 'by_name':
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
        nested = [name, *(qualName for qualName in summary['kinds'] if nests_outside_functions(summary, name, qualName))]
        if name in summary['kinds']:
            for qualName in nested:
                tests |= test_graph_guards.definition_guards(index, path, qualName, 'changed')[0]
        if name in summary['topNames'] or name in summary['imports']:
            tests |= test_graph_guards.unit_guards(index, path, '@' + name, 'changed')[0]
            if name == '__all__':
                for exported in sorted(summary['exports']):
                    tests |= test_graph_guards.unit_guards(index, path, f'@__all__[{exported!r}]', 'changed')[0]
        for qualName in [name, *(q for q in summary['kinds'] if q.startswith(name + '.'))]:
            tests |= test_graph_guards.deleted_guards(index, path, qualName)
        return tests

    for names, numbers in sorted(groups.items(), key=lambda item: sorted(item[0])):
        holders = set()
        for name in names:
            holders |= holders_of(name)
        yield prefix + ','.join(sorted(names)), reader.lines_hash(layout, numbers), holders
    holders = test_graph_guards.module_guards(index, path) | fileGuards | from_coverage(edges, (path, ''))
    if b'__doc__' in raw:
        holders |= test_graph_guards.unit_guards(index, path, '@__doc__', 'changed')[0]
    if setup:
        holders |= below
    yield prefix + '@rest', reader.lines_hash(layout, rest), holders


def _guarded_content(token, ids, config, tracked, tree=None):
    """Check a literal guard outside the admitted roots against tracked files."""
    root = config.get('root')
    if root is None:
        return None
    if 'paths' not in tracked:
        try:
            sha = trees.verify_revision(root, 'HEAD')
            tracked['paths'] = set() if sha is None else set(trees.list_revision(root, sha))
        except (OSError, RuntimeError):
            tracked['paths'] = set()
    if token not in tracked['paths']:
        return None
    code = test_graph_paths.code_reader(token, config) is not None
    raw = (tree or {}).get(token)
    if token in ids and (not code or raw is not None):
        return _stable_hash(token, raw, _blob_of(token, ids), config)
    found = trees.read_tracked(root, token, code)
    if token in ids:
        return _stable_hash(token, None if found is None else found[1], _blob_of(token, ids), config)
    return None if found is None else _stable_hash(token, found[1], found[0], config)


def guard_diagnostic(token):
    """Describe a rejected declaration.

    Promises:
    - Identify the invalid entry and show how to replace a retired directory guard and update its reason.
    """
    value = test_graph_paths.display(token.removeprefix('- ').strip().strip('`'))
    replacement = value + '**' if value.endswith('/') else 'dir/**/*.md'
    return (f'invalid guard {value!r}. Use a literal path or a pattern such as {replacement} '
            'and update its whole-file reason (inventory for existence checks).')


def _add_plugin_keys(keys, tree, ids, config, calls, unreadable, guards, edges):
    """Add the entries that only a plugin has: the setup file's content, and each declared call's promise."""
    def file_value(path):
        if path not in tree or test_graph_paths.kind(path, config) is None:
            return 'unresolved'
        if path in unreadable:
            return 'unverified:' + _blob_of(path, ids)
        return _stable_hash(path, tree[path], ids[path], config)

    for test, files in guards.items():
        if test in keys:
            keys[test].update(('plugin:file:' + path, file_value(path)) for path in files)
    for caller, targets in calls.items():
        # The caller declares its calls for the whole file, so every guard on the file or one of its definitions counts.
        tests = set().union(*(found for (path, _name), found in edges.items() if path == caller))
        if not tests:
            continue
        for callee in targets:
            value = file_value(callee)
            if value != 'unresolved' and not value.startswith('unverified:'):
                if test_graph_paths.is_code_path(callee, config):
                    reader = test_graph_paths.code_reader(callee, config)
                    refused, _ = languages.definition_digests(reader, callee, tree[callee], config, promises=True)
                    value = ('unverified:' + _blob_of(callee, ids) if refused else
                             _sha256(json.dumps(languages.block_digests(reader, callee, tree[callee], config), sort_keys=True)))
                else:
                    value = 'unresolved'
            for test in tests:
                if test in keys:
                    keys[test]['plugin:promise:' + callee] = value


def _source_inputs(index, edges):
    """Pass a source reader's metadata and status to tests guarding any part of that source."""
    if not index['sourceInputs']:
        return
    guarded = {}
    for (path, _name), tests in edges.items():
        if path in index['sourceInputs']:
            guarded.setdefault(path, set()).update(tests)
    for path, (metadata, unavailable, partial) in index['sourceInputs'].items():
        tests = test_graph_guards.module_guards(index, path) | guarded.get(path, set())
        tests.update(index['readerFiles'].get(path, ()))
        if metadata:
            for test in tests:
                index['readerDependencies'].setdefault(test, set()).update(metadata)
        if unavailable:
            index['readerUnavailable'].update(tests)
        elif partial:
            index['readerPartial'].update(tests)
    index['readerPartial'].difference_update(index['readerUnavailable'])


@languages.reuse_source_analysis()
def result_keys(tree, ids, config, *, partial_tests=None, guard_cache=None, guard_globs=None):
    """Return ``{test path: {entry: value}}``: what each test file's saved result rests on.

    ``tree`` and ``ids`` are as ``read_worktree`` and ``read_revision`` return them.

    Promises:
    - Each test file's key describes the inputs it guards and uses in the supplied tree, by the rules ``select_tests`` selects with,
      except that a new function block, which selects only the function's guards, also makes its callers' guards stale.
    - Include the Promises of direct callees across files. A file-wide ``Calls:`` declaration keeps all the
      named file's Promises in the keys of tests guarding the caller file or any of its definitions.
    - Comparable input hashes come from the source or Git blob IDs. They do
      not depend on Python's syntax tree dump format.
    - Include reader-requested metadata for tests and their guarded sources. Missing or unreadable required inputs
      prevent reuse. Source needed only to resolve a call contributes no body hash.
    - Keep partial reader answers eligible for saved results. If supplied, add their test paths to ``partial_tests``.
    - Bind tracked prebuilt compiler inputs to the languages that can read them.
    - Include glob matches as whole files, return the matches through guard_globs when supplied, and mark
      a malformed pattern or retired folder guard unverified so no pass for that test can be saved or reused.
    - Use snapshot IDs for inferred whole-file inputs and reject saved passes for explicit reader refusals.
    - Require fresh compiler results when a project enables strict input checks.
    - Bind each checkout-relative program a runner names in ``project_inputs`` to that language's tests by its committed
      bytes.
    """
    codeTree = {path: raw for path, raw in tree.items() if test_graph_paths.is_code_path(path, config)}
    allPaths = {path for path in tree if test_graph_paths.kind(path, config) is not None}
    dataPaths = sorted(path for path in allPaths if test_graph_paths.is_data(path, config) and test_graph_paths.kind(path, config) != 'declared')
    needles = {test_graph_index.needle(path, config) for path in dataPaths}
    index = test_graph_index.build_index(codeTree, config, needles, snapshot=tree, guard_cache=guard_cache)
    if guard_globs is not None:
        guard_globs.update(index['globs'])
    index['added'] = set()
    index['guardMemo'] = {}
    opaque = set(index['opaque'].values()) | {
        path for path, raw in codeTree.items()
        if languages.definition_digests(test_graph_paths.code_reader(path, config), path, raw, config, promises=False)[0]}
    index['retainedModules'] = set(codeTree) - opaque
    testPaths = sorted(path for path in codeTree if test_graph_paths.is_test_file(path, config))
    testSet = set(testPaths)
    keys = {path: {'graph:key': '1'} for path in testPaths}
    broad = [path for path in testPaths if path.startswith(
        tuple(config['testsPrefix'] + folder + '/' for folder in config['broad_folders']))]
    broadEntries = []
    packagePrefix = config['packagePrefix']

    def put(entry, value, holders, path=None):
        for test in sorted(holders & testSet):
            keys[test][entry] = value
        kind = test_graph_paths.kind(path, config) if path is not None else None
        if path is not None and (kind in ('plain', 'listed') or packagePrefix and path.startswith(packagePrefix)):
            broadEntries.append((entry, value))

    # The test files' own entries.
    for path in testPaths:
        raw = codeTree[path]
        reader = test_graph_paths.code_reader(path, config)
        testDigest = languages.test_hash(reader, path, raw, config, opaque=path in opaque)
        declaration = None if testDigest is None else languages.guard_declaration(reader, path, raw, config)
        blob = _blob_of(path, ids)
        keys[path]['test:' + path] = 'opaque:' + blob if testDigest is None else testDigest
        keys[path]['guards:' + path] = 'opaque:' + blob if declaration is None else _sha256(json.dumps(
            [sorted(declaration[0]), sorted(declaration[1]), sorted(declaration[2])]))

    # Promise blocks and the public names that carry them.
    def declarations(owner, *, old):
        if owner is None or owner[0] != 'def' or owner[1] in opaque:
            return {}
        _tag, ownerPath, qualName = owner
        return {
            name[len(qualName):]: digest
            for name, digest in languages.block_digests(
                test_graph_paths.code_reader(ownerPath, config), ownerPath, codeTree.get(ownerPath), config).items()
            if name.endswith(facts.PROMISE_SUFFIX) and (name == qualName + facts.PROMISE_SUFFIX or name.startswith(qualName + '.'))
        }

    emptyIndex = test_graph_index.build_index({}, config)
    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']):
            continue
        declared = test_graph_paths.kind(path, config) == 'declared'
        if path in opaque:
            value = ('unverified:' + _blob_of(path, ids) if declared and test_graph_paths.refused_source(codeTree[path])
                     else _stable_hash(path, codeTree[path], ids[path], config))
            put('opaque:' + path, value, testSet, path)
            continue
        for unit, digest in languages.block_digests(test_graph_paths.code_reader(path, config), path, codeTree[path], config).items():
            tests = test_graph_guards.declared_guards(index, path, unit)[0]
            if declared:
                tests = tests | test_graph_guards.declared_path_guards(index, path)
            put(f'promise:{path}::{unit.removesuffix(facts.PROMISE_SUFFIX)}', digest, tests, path)
        summary = index['modules'].get(test_graph_index.dotted_name(path, config))
        if summary is None:
            continue
        for name in sorted(summary['exports'] | {name for name in summary['imports'] if name in summary['public']}):
            tests = test_graph_guards.export_guards(index, emptyIndex, path, name, declarations)
            if tests is None:
                continue
            bindings = test_graph_index.bindings(summary, name)
            owners = [owner for owner in sorted(test_graph_index.resolve_member(index, test_graph_index.dotted_name(path, config), name, set()))
                      if owner[0] == 'def']
            if len(owners) == 1 and len(bindings) <= 1:
                owner = owners[0]
                value = [[list(bindings[0]) if bindings else None, name in summary['exports']], owner[1], owner[2],
                         sorted(declarations(owner, old=True).items())]
            else:
                value = [[bindings, name in summary['exports']],
                         [(owner[1:], sorted(declarations(owner, old=True).items())) for owner in owners]]
            put(f'export:{path}::{name}', _sha256(json.dumps(value)), tests, path)

    # Markdown in a declared root.
    for path in sorted(allPaths):
        if test_graph_paths.kind(path, config) != 'declared' or test_graph_paths.code_reader(path, config) is not None:
            continue
        raw = tree[path]
        guards = test_graph_guards.declared_path_guards(index, path)
        if not test_graph_paths.is_prose(path):
            put('declared:' + path, ids[path], guards)
            continue
        try:
            document = None if test_graph_paths.refused_source(raw) else test_graph_paths.document_reader(path).read_document(raw, notebook=False)
            value = 'unverified:' + _blob_of(path, ids) if test_graph_paths.refused_source(raw) else (
                'none' if document is None else _sha256(document[0]))
        except facts.OPAQUE_ERRORS:
            value = 'unverified:' + _blob_of(path, ids)
        put('declared:' + path, value, guards or (testSet if value.startswith('unverified:') else set()))

    # Whole files, owners and tokens a test names.
    calls, unreadable = test_graph_guards.plugin_calls(tree, config) if config.get('plugins') else ({}, set())
    pluginGuards = test_graph_guards.plugin_test_guards(tree, config) if config.get('plugins') else {}
    inputPaths = {path for name, entry in config.get('plugins', {}).items() for path in test_graph_config.plugin_inputs(name, entry)}
    inputIds = {ids[path] for path in inputPaths if path in ids and re.fullmatch(test_graph_paths.HEX40, ids[path])}
    root = config.get('root')
    missing = {blob for blob in inputIds if (str(root), blob) not in _INPUT_DIGESTS}
    if missing and root is not None:
        blobs = trees.read_local_blobs(root, missing)
        if len(_INPUT_DIGESTS) + len(blobs) > 512:
            _INPUT_DIGESTS.clear()
        for blob, raw in blobs.items():
            if raw is not None:
                _INPUT_DIGESTS[(str(root), blob)] = hashlib.sha256(raw).hexdigest()
    prebuilt = getattr(tree, 'prebuilt_inputs', {})
    prebuiltDigests = {}
    for name, suffixes in test_graph_paths.prebuilt_suffixes(config).items():
        inputs = sorted((path, blob) for path, blob in prebuilt.items() if test_graph_paths.is_prebuilt(path, suffixes, config))
        if inputs:
            prebuiltDigests[name] = _sha256(json.dumps(inputs))
    for test in testPaths:
        name = test_graph_paths.test_plugin(test, config)
        if name in config.get('plugins', {}):
            if name in prebuiltDigests:
                keys[test]['prebuilt:' + name] = prebuiltDigests[name]
            if config['plugins'][name].get('strict_inputs', False):
                keys[test]['strict_inputs'] = 'true'
        paths = test_graph_config.plugin_inputs(name, config['plugins'][name]) if name in config.get('plugins', {}) else ()
        for path in paths:
            blob = ids.get(path, '')
            digest = _INPUT_DIGESTS.get((str(root), blob))
            keys[test]['input:' + path] = digest if digest else 'unverified:' + blob
    edges, _resolutions, _tokens, issues = test_graph_guards.index_guards(
        index, allPaths, test_graph_guards.owner_names(index), plugin_guards=pluginGuards)
    layouts = {}
    for (ownerPath, ownerName), tests in sorted(edges.items()):
        if ownerName == '':
            put(f'file:{ownerPath}', _stable_hash(ownerPath, codeTree.get(ownerPath), ids[ownerPath], config), tests)
            if ownerPath in unreadable:
                put(f'plugin:file:{ownerPath}', 'unverified:' + _blob_of(ownerPath, ids), tests)
            continue
        digest = None if ownerPath in opaque else languages.owner_hash(
            test_graph_paths.code_reader(ownerPath, config), ownerPath, codeTree.get(ownerPath), ownerName, config, layouts=layouts)
        put(f'body:{ownerPath}::{ownerName}', digest or _sha256(ids.get(ownerPath, '')), tests)
    tracked = {}
    for kind, test, token in sorted(issues):
        if kind == 'invalid-header' and token in index['invalidPatterns'].get(test, ()) and test in keys:
            keys[test]['plugin:reader:' + test] = 'unverified:' + _blob_of(test, ids)
            keys[test]['invalid:' + token] = 'unverified:guard'
        elif kind in ('unresolved-guard', 'ambiguous-guard', 'unreadable-guard') and test in keys:
            value = _guarded_content(token, ids, config, tracked, tree) if kind == 'unresolved-guard' else None
            keys[test]['guard:' + token] = value or 'unresolved'

    # Data files.
    for path in dataPaths:
        found, _broad = test_graph_guards.data_guards(index, path, trees.regular_prose(path, tree[path]))
        put('data:' + path, ids[path], found, path if not trees.regular_prose(path, tree[path]) else None)
    for path in index['readerFiles'].keys() - set(dataPaths):
        value = ids.get(path, 'unresolved')
        put('reader:file:' + path, value, index['readerFiles'][path])

    # Helpers and setup files under the tests root.
    closures = {}

    def setup_closures():
        if not closures:
            closures.update({test: test_graph_guards.setup_closure(index, summary['requestedNames'])
                             for test, summary in index['tests'].items()})
        return closures

    for path in sorted(codeTree):
        if path.startswith(config['testsPrefix']) and not test_graph_paths.is_test_file(path, config):
            for entry, value, holders in _support_entries(
                    index, path, codeTree[path], ids, setup_closures, edges, testPaths, opaque):
                put(entry, value, holders)

    for test in broad:
        keys[test].update(broadEntries)
    _add_plugin_keys(keys, tree, ids, config, calls, unreadable, pluginGuards, edges)
    _source_inputs(index, edges)
    for test, paths in index['readerDependencies'].items():
        for path in paths:
            blob, raw = getattr(tree, 'reader_inputs', {}).get(path, (ids.get(path), tree.get(path)))
            value = ('unresolved' if blob is None else
                     'unverified:' + blob if raw is None or test in index['readerUnavailable'] else blob)
            keys[test]['plugin:file:' + path] = value
    for test in index['readerUnavailable']:
        keys[test]['plugin:reader:' + test] = 'unverified:' + _blob_of(test, ids)
    if partial_tests is not None:
        partial_tests.update(index['readerPartial'])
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
