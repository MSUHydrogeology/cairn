# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read-only test discovery and explicit guard comparison for test_graph.

Promises:
- Current coverage inventories missing public-symbol promises, missing file promises (in a code file only when it has no functions or classes), private-symbol promises, resolved guard claims and input classes it cannot classify.
- Import reach appears only as the ``import`` label; the ``caller`` route counts only the explicit guards of direct users.
- Coverage reports start no tests and write no graph state.
"""

from collections import defaultdict

from . import facts, guards as test_graph_guards, index as test_graph_index, keys, paths as test_graph_paths, select, trees
from .. import languages


def _read_declarations(listing, index, documentCache):
    """Collect declarations and keep paths with incomplete inspection visible."""
    config = index['config']
    declarations = {}
    incomplete = {(path, '') for path in index['opaque'].values()}
    incomplete.update((path, '') for path, (_, content) in listing.items() if content == b'\0refused path')
    for summary in index['modules'].values():
        path = summary['path']
        for name, phrases in summary['declarations'].items():
            name = '' if name == facts.MODULE_PROMISE_UNIT else name.removesuffix(facts.PROMISE_SUFFIX)
            if not all(phrases):
                incomplete.add((path, name))
            else:
                declarations[path, name] = tuple(phrases)
    for path, (blobId, content) in listing.items():
        if not test_graph_paths.is_declaration_document(path, config):
            continue
        if content is not None:
            content = trees.untag_tracked(path, content)
            if content.startswith(b'\0'):
                incomplete.add((path, ''))
                continue
        document = test_graph_paths.document_reader(path)
        notebook = document.is_notebook(path)
        key = (blobId, notebook)
        if key not in documentCache:
            raw = trees.read_local_blob(config['root'], blobId) if content is None else content
            try:
                documentCache[key] = True, document.read_document(raw, notebook=notebook)
            except (ValueError, RecursionError, MemoryError):
                documentCache[key] = False, None
        complete, declaration = documentCache[key]
        if declaration is not None:
            declarations[path, ''] = declaration
        if not complete:
            incomplete.add((path, ''))
    return declarations, incomplete


def _read_outside_declarations(tree, config, declarations, incomplete):
    """Add the promises of a plugin source file no code root holds (the setup file), read through its reader."""
    for path, raw in tree.items():
        if test_graph_paths.source_plugin(path, config) is None or test_graph_paths.is_code_path(path, config):
            continue
        summary = languages.summarize(test_graph_paths.code_reader(path, config), path, raw, config, declarations=True)
        for unit, phrases in (summary or {}).get('declarations', {}).items():
            name = '' if unit == facts.MODULE_PROMISE_UNIT else unit.removesuffix(facts.PROMISE_SUFFIX)
            if all(phrases):
                declarations[path, name] = tuple(phrases)
            else:
                incomplete.add((path, name))


def _renames(root, shas, oldListings, listing):
    """Read committed rename hints, or match equal worktree blobs without a diff."""
    removed = oldListings.keys() - listing.keys()
    added = listing.keys() - oldListings.keys()
    if not removed or not added:
        return {}
    if None in shas:
        previous, current = defaultdict(list), defaultdict(list)
        for path in removed:
            previous[oldListings[path][0]].append(path)
        for path in added:
            current[listing[path][0]].append(path)
        return {previous[blob][0]: current[blob][0] for blob in previous.keys() & current.keys()
                if len(previous[blob]) == len(current[blob]) == 1}
    git = trees.git_reader()
    result = git.run_git(str(root), ('diff-tree', '-r', '--name-status', '-z', '--find-renames', *shas, '--'),
                         timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
    if not result.ok:
        raise RuntimeError('git rename comparison failed')
    records = iter(result.stdout.decode('utf-8', 'surrogateescape').rstrip('\0').split('\0'))
    renamed = {}
    for status in records:
        before = next(records, '')
        if status.startswith(('R', 'C')):
            after = next(records, '')
            if status.startswith('R'):
                renamed[before] = after
    return renamed


def _correspondence(before, after, renamed, added, removed):
    """Link retained declarations, including an unambiguous move."""
    pairs, uncertain = {}, set()
    claims = defaultdict(set)
    for oldKey, text in before.items():
        path, name = oldKey
        destination = renamed.get(path, path)
        candidate = (destination, name)
        if candidate in after:
            claims[candidate].add(oldKey)
            continue
        candidates = {key for key in after if key[0] == destination and after[key] == text}
        if destination != path and len(candidates) == 1:
            claims[candidates.pop()].add(oldKey)
        elif destination != path and candidates:
            uncertain.add(('uncertain-move', path, name))
        elif path in removed and any(current[0] in added and current[1] == name and after[current] == text
                                     for current in after):
            uncertain.add(('uncertain-move', path, name))
    for current, matches in claims.items():
        if len(matches) == 1:
            pairs[matches.pop()] = current
        else:
            uncertain.update(('uncertain-move', *key) for key in matches)
    return pairs, uncertain


def _import_reach(index, path, name):
    """Return the tests that reach an owner (a whole file when ``name`` is empty) by import.

    Coverage shows this as the ``import`` route; outside the tests root selection uses it only for tests with no ``Guards:`` list.
    """
    if name:
        return test_graph_guards.import_reach(index, path, name)
    if not test_graph_paths.is_code_path(path, index['config']):
        return set()
    module = test_graph_index.dotted_name(path, index['config'])
    return {test for test, summary in index['tests'].items()
            if module in summary.get('absoluteImports', ())
            or ('module', module) in test_graph_index.test_import_entities(index, summary)}


def _candidates(index, edges, owners, *, plugin_calls=None, plugin_promises=None):
    """Map each candidate file to the routes by which it reaches an owner."""
    candidates = defaultdict(set)
    for path, name in owners:
        direct = test_graph_guards.explicit(edges, (path, name))
        inferred = _import_reach(index, path, name)
        callers = set()
        if name:  # a member's callers name the member, not its container, as in ``guards.declared_guards``
            for asked in dict.fromkeys((name.split('.')[0], name)):
                for userPath, userName in test_graph_guards.users(index, path, asked):
                    callers.update(test_graph_guards.explicit(edges, (userPath, userName)))
        if plugin_promises is None or path in plugin_promises:
            for caller in (plugin_calls or {}).get(path, ()):
                callers.update(test_graph_guards.explicit(edges, (caller, '')))
        for paths, reason in ((direct, 'guard'), (inferred, 'import'), (callers, 'caller')):
            for pathTest in paths:
                candidates[pathTest].add(reason)
    return candidates


def _show(candidates, out):
    for path, reasons in sorted(candidates.items()):
        print(f"{test_graph_paths.display(path)}\t{','.join(sorted(reasons))}", file=out)


def _suggest_setup_checks(index, candidates, owners, liveTests, renamed):
    """Offer possible setup requests for the handoff only. The test framework resolves the actual setup."""
    for path, name in owners:
        summary = index['modules'].get(test_graph_index.dotted_name(path, index['config']))
        if summary is None or name not in summary.get('setupRequests', {}):
            continue
        names = test_graph_guards.setup_closure(index, {name})
        for root in index['setupRoots'].get(path, ()):
            for test in test_graph_guards.tests_below(index, root):
                current = renamed.get(test, test)
                if current in liveTests and names & index['tests'][test]['requestedNames']:
                    candidates[current].add('setup-request')


def _describe(key):
    path, name = key
    return test_graph_paths.display(f'{path}:{name}' if name else path)


def _deliberation(path):
    """Keep planning and reflection records out of the maintained inventory."""
    parts = path.split('/')
    return any(part in {'plans', 'proposals', 'strategy', 'reflections', 'upstream'}
               for part in parts[:-1])


def _is_public(summary, name):
    """Say whether a top-level or member name is public in a module summary."""
    return name in summary['public'] or ('.' not in name and name in summary['exports'])


def _inventory(index, listing, declarations, edges, out, tokens, tokenOwners, *, since=None):
    """Report missing declarations and how each declared contract is guarded.

    With ``since`` (the earlier index and listing), print only the missing-promise rows, for code files added
    since then and for public names that were not public at the same path there.
    """
    config = index['config']
    for path, raw in listing.items():
        if _deliberation(path) or path.startswith(config['testsPrefix']):
            continue
        if since is not None:
            oldIndex, oldListing = since
            added = path not in oldListing
            oldSummary = oldIndex['modules'].get(test_graph_index.dotted_name(path, config))
        else:
            added = True
        kind = test_graph_paths.kind(path, config)
        if test_graph_paths.is_code_path(path, config):
            summary = index['modules'].get(test_graph_index.dotted_name(path, config))
            if summary is None:
                if since is None:
                    print(f'unclassified-input\t{test_graph_paths.display(path)}\tunreadable Python', file=out)
                continue
            # Empty package markers carry no behavior to declare.
            if test_graph_paths.code_reader(path, config).is_package_init(path) and not summary['kinds'] and not summary['topNames'] and not summary['imports']:
                continue
            # A file with functions or classes keeps its promises on them; only one without needs a file block.
            if (path, '') not in declarations and not summary['kinds'] and added:
                print(f'missing-file-promise\t{test_graph_paths.display(path)}', file=out)
            for name, definitionKind in sorted(summary['kinds'].items()):
                parents = name.split('.')[:-1]
                if any(summary['kinds'].get('.'.join(parents[:i])) != 'class'
                       for i in range(1, len(parents) + 1)):
                    continue
                # Definitions nested in functions are implementation details;
                # members beneath class-only paths remain callable contracts.
                if len(parents) > 1 and not keys.nests_outside_functions(summary, parents[0], name):
                    continue
                if len(parents) == 1 and summary['kinds'].get(parents[0]) != 'class':
                    continue
                if len(parents) == 0 and definitionKind not in ('function', 'class'):
                    continue
                public = _is_public(summary, name)
                key = (path, name)
                if since is not None:
                    if public and key not in declarations and (path, '') not in declarations and not (
                            oldSummary is not None and name in oldSummary['kinds'] and _is_public(oldSummary, name)):
                        print(f'missing-symbol-promise\t{_describe(key)}', file=out)
                    continue
                if not public:
                    if key not in declarations:
                        continue
                    print(f'private-symbol-promise\t{_describe(key)}', file=out)
                    print(f'guard-coverage\t{_describe(key)}\t{_guard_class(index, edges, key, tokens, tokenOwners)}',
                          file=out)
                    continue
                if key not in declarations:
                    if (path, '') in declarations:
                        print(f'shared-contract-review\t{_describe(key)}', file=out)
                    else:
                        print(f'missing-symbol-promise\t{_describe(key)}', file=out)
                print(f'guard-coverage\t{_describe(key)}\t{_guard_class(index, edges, key, tokens, tokenOwners)}', file=out)
        elif since is not None:
            if added and (path, '') not in declarations and (
                    test_graph_paths.source_plugin(path, config) is not None
                    or path.lower().endswith('.md') and test_graph_paths.is_declaration_document(path, config)):
                print(f'missing-file-promise\t{test_graph_paths.display(path)}', file=out)
        elif test_graph_paths.source_plugin(path, config) is not None:
            if (path, '') not in declarations:
                print(f'missing-file-promise\t{test_graph_paths.display(path)}', file=out)
            print(f'guard-coverage\t{test_graph_paths.display(path)}\t{_guard_class(index, edges, (path, ""), tokens, tokenOwners)}',
                  file=out)
        elif path.lower().endswith('.ipynb'):
            print(f'unclassified-input\t{test_graph_paths.display(path)}\tnotebook behavior', file=out)
        elif path.lower().endswith('.md') and test_graph_paths.is_declaration_document(path, config):
            if (path, '') not in declarations:
                print(f'missing-file-promise\t{test_graph_paths.display(path)}', file=out)
            print(f'guard-coverage\t{test_graph_paths.display(path)}\t{_guard_class(index, edges, (path, ''), tokens, tokenOwners)}',
                  file=out)
        elif kind is not None and test_graph_paths.is_data(path, config):
            print(f'unclassified-input\t{test_graph_paths.display(path)}\t{path.rsplit(".", 1)[-1]} data', file=out)


def _drift_rows(index, declarations, edges, calls):
    """Return the two advisory drift rows of current coverage as lines.

    ``promise-caller-reach`` counts the test files a promise change reaches only
    through a direct caller: for each Python function promise, the tests a
    changed block selects minus those a new block selects; for each plugin
    callee, the tests on its callers' files minus those on its own file.
    ``most-guarded`` lists up to 15 owners by the tests whose guards name them.
    """
    reach = set()
    for path, name in declarations:
        if name:
            reach |= (test_graph_guards.declared_guards(index, path, name, 'changed')[0]
                      - test_graph_guards.declared_guards(index, path, name, 'added')[0])
    byFile = defaultdict(set)
    for (path, _name), tests in edges.items():
        byFile[path] |= tests
    for callee, callers in calls.items():
        reach |= set().union(*(byFile.get(caller, set()) for caller in callers)) - byFile.get(callee, set())
    lines = [f'promise-caller-reach\t{len(reach)}']
    ranked = sorted((key for key in edges if edges[key]), key=lambda key: (-len(edges[key]), _describe(key)))
    lines.extend(f'most-guarded\t{_describe(key)}\t{len(edges[key])}' for key in ranked[:15])
    return lines


def _guard_class(index, edges, key, tokens, tokenOwners):
    """Describe explicit coverage, including broad guards and import-only claims."""
    direct = test_graph_guards.explicit(edges, key)
    path, name = key
    inferred = _import_reach(index, path, name)
    if direct:
        matching = {
            token for token, owners in tokenOwners.items()
            if (key in owners or name and (path, '') in owners) and tokens[token] & direct
        }
        if matching & index['globs'].keys():
            label = 'broader-glob-guard'
        elif key[1] and key[0] in matching:
            label = 'broader-file-guard'
        else:
            label = 'explicit-guard'
        return f'{label}+import-only' if inferred - direct else label
    return 'import-only' if inferred else 'no-guard'


def _changed_owners(oldTree, newTree, config):
    """Find edited definitions without treating their edits as promise changes."""
    code = [{path: raw for path, raw in tree.items() if test_graph_paths.is_code_path(path, config)}
            for tree in (oldTree, newTree)]
    changed = select.changed_definitions(*code, config)['definitions']
    owners = set()
    for path, name, _ in changed:
        if name == facts.MODULE_PROMISE_UNIT:
            name = ''
        elif name.startswith('@'):
            name = name[1:].partition('[')[0] if not name.startswith(('@code:', '@__doc__')) else ''
        owners.add((path, name.removesuffix(facts.PROMISE_SUFFIX)))
    return owners


def _binding_changes(previous, index, changed):
    """Compare each edited binding before combining their canonical owners."""
    config = index['config']
    bound, removed = set(), set()
    for path, name in changed:
        if name and test_graph_paths.is_code_path(path, config):
            module = test_graph_index.dotted_name(path, config)
            before, _ = test_graph_guards.member(previous, module, name)
            owners, _ = test_graph_guards.member(index, module, name)
            bound.update(owners)
            removed.update(before - owners)
    return bound, removed


def _previous_candidates(candidates, index, previous, edges, owners, renamed):
    """Recover references in retained tests to affected bindings from the base."""
    for key in owners:
        for path in test_graph_guards.explicit(edges, key):
            path = renamed.get(path, path)
            if path in index['tests']:
                candidates[path].add('guard')
    bindings = {(path, name.split('.')[0]) for path, name in owners if name}
    if bindings:
        for path, summary in index['tests'].items():
            if any(entity[0] == 'def' and entity[1:] in bindings
                   for entity in test_graph_index.test_import_entities(previous, summary)):
                candidates[path].add('import')


def report(config, shas, oldListings, listing, oldTree, tree, out, err, *, current, owner):
    """Print discovery and guard comparison over current or verified source.

    Promises:
    - Current coverage reports public-symbol gaps, file gaps (in a code file only when it has no functions or classes), private-symbol promises and guard coverage without launching tests or writing graph state.
    - Current coverage also prints two advisory drift rows: ``promise-caller-reach``, the test files a promise change reaches only through a direct caller, and ``most-guarded``, the owners the most tests guard.
    - A comparison of two commits also prints, to the error stream beside the ``advisory`` rows, ``missing-file-promise`` rows for files added in the range and ``missing-symbol-promise`` rows for public names that are new or newly public in it; these rows change neither the exit status nor selection.
    - Show each declared glob and its match count, including zero. Lookup accepts the pattern itself.
    - Incomplete inspection retains the existing nonzero exit result.
    """
    cache, documents = {}, {}

    def inspect_side(codeTree, entries, infer):
        summaries = {}
        for path, raw in codeTree.items():
            if test_graph_paths.is_code_path(path, config):
                key = (path, raw)
                if key not in cache:
                    cache[key] = test_graph_index.summarize(path, raw, config, declarations=True)
                summaries[path] = cache[key]
        index = test_graph_index.build_index(codeTree, config, summaries=summaries, infer=infer, snapshot=codeTree)
        declarations, incomplete = _read_declarations(entries, index, documents)
        pluginCalls, pluginUnreadable = test_graph_guards.plugin_calls(codeTree, config) if config.get('plugins') else ({}, set())
        pluginGuards = test_graph_guards.plugin_test_guards(codeTree, config) if config.get('plugins') else {}
        for test, paths in index['readerDependencies'].items():
            pluginGuards.setdefault(test, set()).update(paths)
        _read_outside_declarations(codeTree, config, declarations, incomplete)
        calls = defaultdict(set)
        for caller, targets in pluginCalls.items():
            for callee in targets:
                calls[callee].add(caller)
        incomplete.update((path, '') for path in pluginUnreadable)
        names = test_graph_guards.owner_names(index)
        paths = {path for path in entries if test_graph_paths.kind(path, config) is not None}
        for path, (blob, raw) in getattr(codeTree, 'reader_inputs', {}).items():
            if blob is not None and raw is not None:
                paths.add(path)
            elif blob is not None:
                incomplete.add((path, ''))
        for test in index['readerUnavailable']:
            incomplete.add((test, ''))
            incomplete.update((path, '') for path in index['readerDependencies'].get(test, ()))
        tokenOwners = {}
        edges, bound, tokens, issues = test_graph_guards.index_guards(
            index, paths, names, tokenOwners=tokenOwners, plugin_guards=pluginGuards)
        issues.update(('unresolved-call', caller, target) for target in calls.keys() - paths
                      for caller in calls[target])
        guards = edges, bound, tokens, issues
        return index, declarations, incomplete, names, guards, tokenOwners, calls, pluginGuards

    index, declarations, incomplete, names, guards, tokenOwners, pluginCalls, pluginGuards = inspect_side(
        tree, listing, infer=True)
    edges, bound, tokens, issues = guards
    for token, matches in index['globs'].items():
        if owner is None or owner == token or owner in matches:
            for test in sorted(tokens[token]):
                print(f'glob-guard\t{test_graph_paths.display(test)}\t{token}\t{len(matches)}', file=err)
    if owner in index['globs']:
        _show({test: {'guard'} for test in tokens[owner]}, out)
        return 0
    if current and owner is None:
        _inventory(index, listing, declarations, edges, out, tokens, tokenOwners)
        for line in _drift_rows(index, declarations, edges, pluginCalls):
            print(line, file=out)
    if owner is not None:
        module = index['modules'].get(owner)
        pathOwner = module['path'] if module is not None else owner
        wholeFile = pathOwner in listing and test_graph_paths.kind(pathOwner, config) is not None
        if wholeFile:
            summary = module or index['modules'].get(test_graph_index.dotted_name(pathOwner, config))
            namesInModule = set(summary['kinds']) | summary['topNames'] if summary else set()
            owners = {(pathOwner, name) for name in namesInModule | {''}}
            unreadable = {path for path, _ in incomplete if path == pathOwner}
        else:
            owners, unreadable = test_graph_guards.resolve(index, names, owner)
            unreadable.update(path for path, name in owners & incomplete)
            if owner in index['opaque']:
                unreadable.add(index['opaque'][owner])
        if unreadable or not owners or len(owners) > 1 and not wholeFile:
            kind = 'unreadable-owner' if unreadable else 'ambiguous-owner' if owners else 'unknown-owner'
            print(f'{kind}\t{test_graph_paths.display(owner)}', file=err)
            for key in sorted(owners | {(path, '') for path in unreadable}):
                print(f'candidate\t{_describe(key)}', file=err)
            return 2
        _show(_candidates(index, edges, owners, plugin_calls=pluginCalls), out)
        return 0

    gaps = {key for key in declarations if not test_graph_guards.explicit(edges, key)}
    new = set()
    if not current:
        oldIndex, oldDeclarations, oldIncomplete, _, oldGuards, _, oldCalls, _ = inspect_side(
            oldTree, oldListings, infer=False)
        oldEdges, oldBound, oldTokens, oldIssues = oldGuards
        renamed = _renames(config['root'], shas, oldListings, listing)
        pairs, new = _correspondence(oldDeclarations, declarations, renamed,
                                     listing.keys() - oldListings.keys(), oldListings.keys() - listing.keys())
        previous = {key: before for before, key in pairs.items()}
        issuesBefore = {(kind, renamed.get(path, path), label) for kind, path, label in oldIssues}
        new.update(issues - issuesBefore)
        for key in gaps:
            before = previous.get(key)
            if before is None or oldDeclarations[before] != declarations[key] or test_graph_guards.explicit(oldEdges, before):
                new.add(('uncovered', *key))
        for token in oldBound.keys() & bound.keys():
            (before,), (after,) = oldBound[token], bound[token]
            if pairs.get(before, before) != after:
                sameTests = {renamed.get(path, path) for path in oldTokens[token]} & tokens[token]
                new.update(('rebound-guard', path, token) for path in sameTests)
        owners = _changed_owners(oldTree, tree, config)
        setup = index['setupRoots'].keys() | oldIndex['setupRoots'].keys()
        setupOwners = {key for key in owners | incomplete | oldIncomplete if key[0] in setup}
        changedPaths = {path for path in oldListings.keys() | listing.keys()
                        if oldListings.get(path, (None,))[0] != listing.get(path, (None,))[0]}
        owners.update((path, '') for path in changedPaths if not test_graph_paths.is_code_path(path, config))
        boundNow, removedBindings = _binding_changes(oldIndex, index, owners)
        changedPromises = {key[0] for key in declarations.keys() | oldDeclarations.keys()
                           if declarations.get(key) != oldDeclarations.get(key)}
        candidates = _candidates(index, edges, owners | boundNow,
                                 plugin_calls=pluginCalls, plugin_promises=changedPromises)
        for target in changedPromises & oldCalls.keys():
            for caller in oldCalls[target]:
                for oldTest in test_graph_guards.explicit(oldEdges, (caller, '')):
                    test = renamed.get(oldTest, oldTest)
                    if test in index['tests'] or test in pluginGuards:
                        candidates[test].add('caller')
        _previous_candidates(candidates, index, oldIndex, oldEdges, removedBindings, renamed)
        _suggest_setup_checks(index, candidates, setupOwners, index['tests'], {})
        _suggest_setup_checks(oldIndex, candidates, setupOwners, index['tests'], renamed)
        for path in changedPaths & (index['tests'].keys() | pluginGuards.keys()):
            candidates[path].add('changed-test')
        _show(candidates, out)
        for key in sorted(setupOwners):
            print(f'setup-review\t{_describe(key)}', file=err)
        incomplete |= oldIncomplete
    issues.update(('uncovered', *key) for key in gaps)
    if not current:
        _inventory(index, listing, declarations, edges, err, tokens, tokenOwners, since=(oldIndex, oldListings))
    for kind, path, label in sorted(issues | new):
        level = 'new' if (kind, path, label) in new else 'advisory'
        detail = keys.guard_diagnostic(label) if kind == 'invalid-header' and label in index['invalidPatterns'].get(path, ()) else ''
        print(f'{level}\t{kind}\t{_describe((path, label))}' + (f'\t{detail}' if detail else ''), file=err)
    for key in sorted(incomplete):
        print(f'incomplete\t{_describe(key)}', file=err)
    return 2 if incomplete else 1 if new else 0
