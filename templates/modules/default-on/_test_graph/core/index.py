# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Build the code index from each reader's source references and test imports.

The readers (``languages/``) parse source and never import or run it; this module only collects the facts they
return (``core/facts.py``) and resolves the imports between them.

Promises:
- Index every root file through its language reader. Resolve test imports and source references from the supplied
  snapshot without running or importing any source.
"""


from fnmatch import fnmatchcase

from . import facts, paths
from .. import languages


# ---------------------------------------------------------------------------
# The guard map
# ---------------------------------------------------------------------------


def dotted_name(path, config):
    """Return the module name of a code path, as its reader names it (a path no code reader handles names itself).

    Promises:
    - Return the module name that the path's code reader gives it, or the path itself when no code reader handles
      it.
    """
    reader = paths.code_reader(path, config)
    return path if reader is None else reader.module_name(path, config)


def summarize(path, rawBytes, config, needles=(), *, declarations=False):
    """Return the facts (``core/facts.py``) of one code file, or None if its reader refuses it as opaque.

    Promises:
    - Return the facts of one code file from its reader, marked as a test when it is one; return None when the
      reader refuses it as opaque.
    """
    return languages.summarize(
        paths.code_reader(path, config), path, rawBytes, config, needles,
        declarations=declarations, isTest=paths.is_test_file(path, config),
    )


def needle(path, config):
    """Return the names a module must hold, each in some string, to name a changed file.

    Root files and Markdown under the tests root need the complete path.
    Other walked data uses its basename. Tracked data uses its basename and
    parent folder name, even when they occur in separate strings.

    Promises:
    - Return the complete path for a root file or a document named by its path; otherwise the basename and, for
      tracked data, the parent folder name (``''`` for walked data).
    """
    parts = path.rsplit('/', 2)
    document = paths.document_reader(path)
    if len(parts) == 1 or (document is not None and document.named_by_path(path, config)):
        return (path,)
    return (parts[-1], '' if paths.kind(path, config) == 'walked' else parts[-2])


def bindings(summary, name):
    """Promises:
    - Return the declared possibilities for an indexed binding.
    """
    return languages.source_package().resolver.bindings(summary, name)


def resolve_member(index, module, name, seen):
    """Promises:
    - Resolve an indexed member through every possible re-export without looping.
    """
    return languages.source_package().resolver.resolve_member(index, module, name, seen)


def _record_importer(index, entity, pathTest):
    """Note that a test reaches a definition (or an opaque module)."""
    if entity[0] == 'def':
        index['importers'].setdefault((entity[1], entity[2]), set()).add(pathTest)
    elif entity[0] == 'opaque':
        index['importers'].setdefault((entity[1], ''), set()).add(pathTest)


def test_import_entities(index, summary):
    """Resolve the modules and definitions named by a test's import expressions.

    Promises:
    - Yield every known eligible target of the test's bindings and attribute chains, using only the index.
    """
    aliases = {}
    for bound, target, member in summary['allImports']:
        if target not in index['packages']:
            continue
        entities = {('module', target)} if member is None else resolve_member(index, target, member, set())
        yield from entities
        if bound:
            aliases.setdefault(bound, set()).update(entity[1] for entity in entities if entity[0] == 'module')
        by_names = summary.get('readerNamedImports', {}).get((bound, target, member))
        if member is None and by_names is not None and target in index['modules']:
            owner = index['modules'][target]
            names = owner['kinds'].keys() if by_names else owner['public']
            for name in names & summary['names']:
                yield ('def', owner['path'], name)
    for chain in summary['chains']:
        modules = aliases.get(chain[0], ())
        for part in chain[1:]:
            if not modules:
                break
            entities = {entity for module in modules for entity in resolve_member(index, module, part, set())}
            yield from entities
            modules = {entity[1] for entity in entities if entity[0] == 'module'}


def _refused_input(path, snapshot, opaque):
    """Say whether an indexed file is present but could not be read."""
    if path in opaque:
        return True
    raw = snapshot.get(path)
    return path in snapshot and (raw is None or paths.refused_source(raw) or raw.startswith((b'refused:', b'md-other:')))


def _refused_guard(token, snapshot, opaque, config, *, concrete=False):
    """A whole-file guard in a plain root can use the full blob ID above the parser's size limit."""
    path, exact_member, _ = (token, '', '') if concrete else token.partition('::')
    if not exact_member and paths.kind(path, config) == 'plain':
        raw = snapshot.get(path)
        if raw is not None and len(raw) > facts.SIZE_LIMIT_BYTES and not paths.refused_source(raw):
            return False
    return _refused_input(path, snapshot, opaque)


def _matches_glob(pattern, path):
    """Track reachable component boundaries, so repeated ** never backtracks."""
    parts = path.split('/')
    positions = {0}
    for component in pattern.split('/'):
        if component == '**':
            positions = range(min(positions), len(parts) + 1)
        else:
            positions = {i + 1 for i in positions if i < len(parts) and fnmatchcase(parts[i], component)}
            if not positions:
                return False
    return len(parts) in positions and (component != '**' or min(positions) < len(parts))


def resolve_guard_globs(tokens, admitted):
    """Resolve validated guard patterns in a single graph view.

    Promises:
    - Return sorted matches, including empty tuples, for each distinct glob in tokens.
    - Use only admitted paths. Match case and leading dots literally, * within a component and ** across levels.
    """
    patterns = sorted({token for token in tokens if '*' in token})
    if not patterns:
        return {}
    pathsByRoot = {pattern.split('/')[0]: [] for pattern in patterns}
    for path in sorted(admitted):
        root, slash, _ = path.partition('/')
        if slash and root in pathsByRoot:
            pathsByRoot[root].append(path)
    return {pattern: tuple(path for path in pathsByRoot[pattern.split('/')[0]] if _matches_glob(pattern, path))
            for pattern in patterns}


def _guard_paths(index, snapshot, cache):
    """Keep original declarations for reporting and give native readers concrete inputs."""
    if 'globs' not in cache:
        tokens = (token for summary in index['tests'].values() for token in summary['fileGuards'])
        admitted = (path for path in snapshot if paths.kind(path, index['config']) is not None)
        cache['globs'] = resolve_guard_globs(tokens, admitted)
    globs = index['globs'] = cache['globs']
    modules = dict(index['modules'])
    index['pathGuards'] = {}
    index['invalidPatterns'] = {}
    for test, summary in index['tests'].items():
        # Other malformed header lines retain their existing advisory behavior.
        for issue in summary.get('guardIssues', ()):
            value = issue.strip().strip('`')
            if value.endswith('/') or any(char in value for char in '*?[]{}\\'):
                index['invalidPatterns'].setdefault(test, set()).add(issue)
        concrete = {path for token in summary['fileGuards'] for path in globs.get(token, (token,))}
        for path in concrete:
            index['pathGuards'].setdefault(path, set()).add(test)
        if globs.keys() & summary['fileGuards']:
            modules[dotted_name(test, index['config'])] = dict(summary, fileGuards=concrete)
    return modules


def _source_links(index, code, modules, snapshot, opaque):
    """Complete source references on copies, separate from the readers' test defaults."""
    config = index['config']
    inputs = getattr(snapshot, 'reader_inputs', {})
    scopes = {}
    for dotted, summary in modules.items():
        path = summary['path']
        if path in index['tests'] or path in index['setupRoots'] or path in config['rootFiles']:
            continue
        reader = paths.code_reader(path, config)
        if hasattr(reader, 'complete_snapshot') or summary.get('pathReferences') or summary.get('readerPartial'):
            scopes.setdefault(reader, {})[path] = dotted

    # Revision snapshots can also hold IDs for files outside the graph roots.
    admitted = None
    for reader, scope in scopes.items():
        complete = getattr(reader, 'complete_snapshot', None)
        bind = getattr(reader, 'source_bindings', None)
        answers, calls = {}, {}
        if bind is not None:
            answers, calls = bind(code, modules, inputs, config, callers=set(scope))
        elif complete is not None:
            answers = complete(code, modules, inputs, config, callers=set(scope))
        for path, dotted in scope.items():
            summary = modules[dotted]
            links, dependencies, unavailable, partial = answers.get(path, ((), (), False, False))
            if bind is not None:
                summary = dict(summary, sourceCalls=calls.get(path, {}))
            elif links:
                # A completed include with no bound name brings the target's names into scope.
                named = {link: True for link in links if not link[0] and link[2] is None}
                summary = dict(summary, allImports=[*summary['allImports'], *links], readerNamedImports=named)
            whole = set()
            if summary.get('pathReferences') or summary.get('readerPartial'):
                if admitted is None:
                    admitted = {item for item in snapshot if paths.kind(item, config) is not None}
                summary, whole, refused, unsettled = languages.source_package().resolver.resolve_references(
                    index, summary, admitted, lambda item: _refused_input(item, snapshot, opaque),
                    lambda item: dotted_name(item, config), source=True)
                unavailable |= refused
                partial |= unsettled
            index['modules'][dotted] = summary
            metadata = set()
            for item in whole.union(dependencies):
                if paths.code_reader(item, config) is None:
                    metadata.add(item)
                else:
                    # Required source must be readable, but its body is not a caller input.
                    unavailable |= item not in code or item in opaque
            if metadata or unavailable or partial:
                index['sourceInputs'][path] = metadata, unavailable, partial


def build_index(codeTree, config, needles=(), *, removedImports=None, summaries=None, infer=True, snapshot=None, guard_cache=None):
    """Parse every module of the HEAD tree and map what each test reaches.

    ``needles`` are data file names; each module records which of them appear
    in its strings. ``removedImports`` supplies original module identities
    for import-only names that disappeared with their module.

    Promises:
    - Return the index of modules, opaque modules, packages and tests the selector and the reports read.
    - Parse source only; no project code is imported or run. A module that cannot be read is listed as opaque.
    - With ``infer`` false, skip the map of what each test reaches.
    - Let enabled readers complete links from the supplied snapshot without changing cached per-file summaries.
    - Keep source bindings by enclosing definition where the reader supplies them. Report required metadata,
      unavailable inputs and partial answers separately for each source.
    - Check every glob match as a whole file.
    - Record unavailable and partial reader answers separately, and index inheritance links by their class.
    - Record a reader's whole-file links (``readerFiles``) for tests with no ``Guards:`` list, and for every test when the file is under the tests root.
    - Add reader-completed owner facts to copies before resolving links, preserving cached per-file summaries.
    - Index only reader-requested root-file sources, without changing their tree values or Git IDs.
    """
    index = {
        'modules': {}, 'opaque': {}, 'packages': set(),
        'tests': {}, 'importers': {}, 'promised': {}, 'folderSetups': {}, 'setupModules': {}, 'added': set(),
        'config': config, 'removedImports': removedImports or {}, 'setupRoots': {}, 'guardImports': {},
        'readerDependencies': {}, 'readerUnavailable': set(), 'readerPartial': set(), 'readerFiles': {},
        'readerOpaqueImports': {}, 'sourceInputs': {},
        'classInheritors': {}, 'guardMemo': {},
    }
    for dotted in index['removedImports']:
        parts = dotted.split('.')
        index['packages'].update('.'.join(parts[:end]) for end in range(1, len(parts) + 1))
    for path in sorted(codeTree):
        if not paths.is_code_path(path, config):
            continue
        if paths.is_folder_setup(path, config):
            index['setupRoots'][path] = {path}
        dotted = dotted_name(path, config)
        parts = dotted.split('.')
        for end in range(1, len(parts) + 1):
            index['packages'].add('.'.join(parts[:end]))
        summary = summaries[path] if summaries is not None else summarize(path, codeTree[path], config, needles)
        if summary is None:
            index['opaque'][dotted] = path
            if paths.is_test_file(path, config):
                index['readerUnavailable'].add(path)
            continue
        index['modules'][dotted] = summary
        if paths.is_folder_setup(path, config):
            index['folderSetups'][path] = summary
        if paths.is_test_file(path, config):
            index['tests'][path] = summary
    # Add source facts only for requested bounded inputs; their normal tree entries remain data.
    readers = {reader for path in codeTree if (reader := paths.code_reader(path, config)) is not None}
    inputs = getattr(snapshot, 'reader_inputs', {})
    sourceTree = {path: raw for path, raw in codeTree.items() if paths.is_code_path(path, config)}
    for reader in readers:
        request = getattr(reader, 'snapshot_sources', None)
        if request is None:
            continue
        for path in request(codeTree, snapshot or {}, config):
            raw = (snapshot or {}).get(path)
            if raw is None or paths.refused_source(raw) or paths.code_reader(path, config) is not reader or paths.kind(path, config) != 'root_file':
                continue
            summary = summarize(path, raw, config, needles, declarations=summaries is not None)
            dotted = dotted_name(path, config)
            parts = dotted.split('.')
            index['packages'].update('.'.join(parts[:end]) for end in range(1, len(parts) + 1))
            if summary is None:
                index['opaque'][dotted] = path
            else:
                sourceTree[path] = raw
                index['modules'][dotted] = summary
    # Complete optional owner facts on copies: coverage may cache the original per-file summaries.
    for reader in readers:
        complete_owners = getattr(reader, 'complete_owners', None)
        if complete_owners is None:
            continue
        for path, (kinds, public, incomplete) in complete_owners(sourceTree, index['modules'], inputs, config).items():
            dotted = dotted_name(path, config)
            summary = index['modules'].get(dotted)
            if summary is None or paths.code_reader(path, config) is not reader:
                continue
            updated = dict(summary)
            updated['kinds'] = {**summary['kinds'], **kinds}
            updated['public'] = summary['public'] | public
            updated['readerIncomplete'] = incomplete
            index['modules'][dotted] = updated
            if path in index['tests']:
                index['tests'][path] = updated
    snapshot = codeTree if snapshot is None else snapshot
    readerModules = _guard_paths(index, snapshot, {} if guard_cache is None else guard_cache)
    # Complete optional cross-file links on copies: coverage may cache the original per-file summaries.
    for reader in readers:
        complete = getattr(reader, 'complete_snapshot', None)
        if complete is None:
            continue
        for path, (links, dependencies, unavailable, partial) in complete(
                sourceTree, readerModules, inputs, config).items():
            if path not in codeTree or paths.code_reader(path, config) is not reader or not paths.is_test_file(path, config):
                continue
            index['readerDependencies'][path] = set(dependencies)
            if unavailable:
                index['readerUnavailable'].add(path)
            summary = index['tests'].get(path)
            if summary is None:
                continue
            if partial and not unavailable:
                index['readerPartial'].add(path)
            updated = dict(summary)
            updated['allImports'] = [*summary['allImports'], *links]
            updated['imports'] = {**summary['imports'], **{bound: (target, member)
                                                          for bound, target, member in links if bound}}
            for bound, target, member in links:
                if not bound and member is not None:
                    index['classInheritors'].setdefault((target, member), set()).add(path)
            targets = {target for _, target, _ in links}
            updated['rawModules'] = summary['rawModules'] | targets
            updated['imported'] = summary['imported'] | targets
            index['tests'][path] = updated
            index['modules'][dotted_name(path, config)] = updated
    # Setup modules: files a folder setup file registers (read by parsing, never by
    # importing), each with the folder setup file that registered it. A folder
    # setup file that cannot be parsed may register any module beside it.
    for pathSetup in sorted(path for path in codeTree if paths.is_folder_setup(path, config)):
        folder = pathSetup.rsplit('/', 1)[0]
        summary = index['folderSetups'].get(pathSetup)
        if summary is None:
            for path in codeTree:
                if path.startswith(folder + '/') and not paths.is_test_file(path, config) and not paths.is_folder_setup(path, config):
                    index['setupModules'].setdefault(path, pathSetup)
            continue
        for name in summary['setupModules']:
            for candidate in paths.code_reader(pathSetup, config).setup_module_candidates(folder, name):
                if candidate in codeTree and candidate.startswith(config['testsPrefix']):
                    index['setupModules'].setdefault(candidate, pathSetup)
                    index['setupRoots'].setdefault(candidate, set()).add(pathSetup)
    index['setupProviders'] = [
        *index['folderSetups'].values(),
        *(index['modules'][dotted_name(path, config)] for path in index['setupModules'] if dotted_name(path, config) in index['modules']),
    ]
    opaque = set(index['opaque'].values())
    _source_links(index, sourceTree, readerModules, snapshot, opaque)
    for pathTest, summary in index['tests'].items():
        updated, whole, unavailable, partial = languages.source_package().resolver.resolve_references(
            index, summary, snapshot, lambda path: _refused_input(path, snapshot, opaque),
            lambda path: dotted_name(path, config),
        )
        index['tests'][pathTest] = index['modules'][dotted_name(pathTest, config)] = updated
        for path in whole:
            # A whole-file reader link selects and keys a test only as ``_default_reach`` allows.
            if under_tests(index, path) or unlinked(index, pathTest):
                index['readerFiles'].setdefault(path, set()).add(pathTest)
        entities = set(test_import_entities(index, updated))
        refused = {entity[1] for entity in entities if entity[0] == 'opaque'}
        refused.update(index['opaque'][entity[1]] for entity in entities
                       if entity[0] == 'module' and entity[1] in index['opaque'])
        if refused:
            index['readerOpaqueImports'][pathTest] = refused
        unavailable |= any(_refused_guard(path, snapshot, opaque, config, concrete=token in index['globs'])
                           for token in updated['fileGuards'] for path in index['globs'].get(token, (token,)))
        if unavailable:
            index['readerUnavailable'].add(pathTest)
        if pathTest in index['readerUnavailable']:
            index['readerPartial'].discard(pathTest)
        elif partial or refused:
            index['readerPartial'].add(pathTest)
        if not infer:
            continue
        for entity in entities:
            _record_importer(index, entity, pathTest)
        for name in summary['promises'] | {token for token in summary['fileGuards'] if _guard_name(index, token)}:
            index['promised'].setdefault(name.rsplit('.', 1)[-1], []).append((name, pathTest))
        for bound, module, member in updated['allImports']:
            if bound in summary['promises'] and member is not None:
                owners = resolve_member(index, module, member, set())
                index['guardImports'].setdefault((pathTest, bound), set()).update(
                    owner[1:] for owner in owners if owner[0] == 'def')
    return index


def _guard_name(index, token):
    """Return whether a header-list entry with no folder is a definition name, as ``coverage`` resolves it.

    The comment-header readers put every entry in ``fileGuards``; one that is no
    code file, root file or folder (``Box.value``) names a definition.
    """
    config = index['config']
    if '/' in token or '::' in token or token in config['rootFiles'] or not facts.MEMBER_NAME.fullmatch(token):
        return False
    if 'codePathSet' not in index:
        index['codePathSet'] = {summary['path'] for summary in index['modules'].values()} | set(index['opaque'].values())
    return token not in index['codePathSet']


def under_tests(index, path):
    """Return whether a path is under the tests root, where support code keeps import reach.

    Promises:
    - Return True exactly when ``path`` starts with the configured tests root.
    """
    return path.startswith(index['config']['testsPrefix'])


def unlinked(index, test):
    """Return whether a test's ``Guards:`` list names nothing, so its reader's default links select it.

    Promises:
    - Return True for an indexed test with no list. A malformed pattern does not enable default links.
    """
    summary = index['tests'].get(test)
    return summary is not None and not (summary['promises'] or summary['fileGuards'] or test in index['invalidPatterns'])
