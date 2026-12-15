# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Resolve source bindings using caller-supplied files and module names."""

import posixpath


def bindings(summary, name):
    """Return the declared alternatives for a binding, or its ordinary single binding.

    Promises:
    - Return a binding's declared alternatives when the summary has them, else a one-item tuple of its ordinary
      binding, else ``()``.
    """
    alternatives = summary.get('importAlternatives', {}).get(name)
    if alternatives is not None:
        return alternatives
    bound = summary.get('imports', {}).get(name)
    return () if bound is None else (bound,)


def resolve_member(index, module, name, seen):
    """Resolve ``module.name`` through re-exports.

    Returns a set of ``('def', path, top name)``, ``('module', dotted)`` or
    ``('opaque', path)`` (the name comes from a module that cannot be read).
    ``<package>.<name>`` that the package does not define itself
    resolves through the package's re-export module (``reexport_module``), if the table names one.

    Promises:
    - Follow every possible re-export without looping, and return an empty set for an unknown name.
    - Read only the index; no file is opened.
    """
    key = (module, name)
    if key in seen:
        return set()
    seen = seen | {key}
    if module in index['opaque']:
        return {('opaque', index['opaque'][module])}
    summary = index['modules'].get(module)
    if summary is None and module in index['removedImports']:
        removedPath, names = index['removedImports'][module]
        if name in names:
            return {('opaque', removedPath)}
    if summary is not None:
        if name in summary['topDefs']:
            return {('def', summary['path'], name)}
        found = set()
        for target, member in bindings(summary, name):
            if member is None and target in index['packages']:
                found.add(('module', target))
            elif member is not None:
                found.update(resolve_member(index, target, member, seen))
        if found:
            return found
        if name in summary['topNames']:
            return {('def', summary['path'], name)}
    if module == index['config']['packageName'] and index['config']['reexport_module']:
        found = resolve_member(index, module + '.' + index['config']['reexport_module'], name, seen)
        if found:
            return found
    child = module + '.' + name
    if child in index['packages']:
        return {('module', child)}
    return set()


def _path_choices(candidates, ordered, paths, unreadable):
    """Keep present candidates, then stop an ordered lookup at a concrete match or refusal."""
    found = []
    for candidate in candidates:
        path, target, _ = candidate
        if path not in paths:
            continue
        refused = unreadable(path)
        found.append((candidate, refused))
        if ordered and (refused or target != ''):
            break
    return found


def resolve_references(index, summary, paths, unreadable, module_name, *, gaps=None, source=False):
    """Resolve a file's supplied candidate groups using the indexed source facts.

    Promises:
    - Keep all visible links, respect local ownership and honor each reader's candidate order.
    - Report unavailable required paths separately from partial answers. For source callers, this includes an
      unreadable implementation paired with a chosen header.
    - If requested, report missing, ambiguous and unreadable references, including imports outside the index.
    - Open no files and leave the input summary unchanged.
    """
    links, whole, scoped = set(), set(), {}
    named = dict(summary.get('readerNamedImports', {}))
    unavailable, partial = False, summary.get('readerPartial', False)

    def gap(kind, targets):
        if gaps is not None:
            gaps.append((kind, tuple(targets)))

    if partial:
        gap('unresolved-reference', ())
    for bound, candidates, member, ordered, local in summary.get('moduleReferences', ()):
        matches = [target for target in candidates if target in index['packages']]
        if not matches:
            partial |= local or any(target.rpartition('.')[0] in index['packages'] for target in candidates)
            gap('missing-import' if local else 'outside-index', candidates)
        if len(matches) > 1 and not ordered:
            gap('ambiguous-import', matches)
        for target in matches[:1] if ordered else matches:
            if not bound and member is None and target in index['modules']:
                whole.add(index['modules'][target]['path'])
            if member is not None:
                entities = resolve_member(index, target, member, set())
                if not entities:
                    partial = True
                    gap('unresolved-member', (target + '.' + member,))
                elif len(entities) > 1:
                    gap('ambiguous-import', (target + '.' + member,))
                for entity in sorted(entities):
                    if entity[0] == 'opaque':
                        gap('unreadable-import', (entity[1],))
            if target in index['opaque']:
                gap('unreadable-import', (index['opaque'][target],))
            links.add((bound, target, member))
    reference_owners = summary.get('pathReferenceOwners', {})
    for group, (bound, candidates, member, ordered, missing) in enumerate(summary.get('pathReferences', ())):
        choices = _path_choices(candidates, ordered, paths, unreadable)
        if not choices:
            partial |= missing == 'partial'
            unavailable |= missing == 'unavailable'
            if missing == 'unavailable':
                whole.update(path for path, _, _ in candidates)
            gap('missing-required-path' if missing == 'unavailable' else 'missing-path',
                (path for path, _, _ in candidates))
            continue
        partial |= len(choices) > 1
        if len(choices) > 1:
            gap('ambiguous-path', (path for (path, _, _), _ in choices))
        for (path, target, by_names), refused in choices:
            if refused:
                gap('unreadable-path', (path,))
                unavailable |= len(choices) == 1
                partial = True
                if len(choices) == 1:
                    whole.add(path)
                continue
            if target != path or not bound and member is None and not by_names:
                whole.add(path)
            if target == '':
                partial = True
            if not target or target not in paths:
                continue
            if source and path != target and unreadable(target):
                whole.add(target)
                unavailable = True
                gap('unreadable-path', (target,))
                continue
            if source and path == target and not bound and not by_names:
                continue
            dotted = module_name(target)
            if dotted not in index['packages']:
                if path == target:
                    whole.add(path)
                continue
            if member is not None and not resolve_member(index, dotted, member, set()):
                partial = True
                gap('unresolved-member', (dotted + '.' + member,))
            link = (bound, dotted, member)
            owner = reference_owners.get(group)
            if owner:
                names = scoped.setdefault(owner, {})
            else:
                links.add(link)
                names = named
            names[link] = names.get(link, False) or by_names
    additions = links.difference(summary['allImports'])
    if additions or named or scoped:
        summary = dict(summary)
        summary['allImports'] = [*summary['allImports'], *sorted(additions, key=lambda item: (item[0], item[1], item[2] or ''))]
        if named:
            summary['readerNamedImports'] = named
        if scoped:
            summary['readerScopedImports'] = scoped
        if 'rawModules' in summary:
            targets = {target for _, target, _ in links}
            summary['rawModules'] = summary['rawModules'] | targets
            summary['imported'] = summary['imported'] | targets
    return summary, whole, unavailable, partial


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




def direct_users(index, path, name, module_name, *, include=None, details=False):
    """Find direct users among source summaries already admitted by the caller.

    Promises:
    - Follow alternative imports, direct aliases and literal-path loads.
    - Follow a source reader's resolved bindings within the definitions where they are visible. When the reader
      supplies per-definition path call facts, an omitted definition has no path calls.
    - Count a same-file definition that names a member's last name part as a use of that member.
    - Include configured dispatch in the result and mark it as inferred in detailed evidence.
    - In detailed mode return each caller's relation and any available source line. With no target path, return
      the whole detailed reverse map.
    - Open no files.
    """
    if details:
        users = _direct_users(index, module_name, include, details)
        return users if path is None else users.get((path, name), {})
    if 'usedBy' not in index:
        index['usedBy'] = _direct_users(index, module_name, include, False)
    return index['usedBy'].get((path, name), set())


def _bindings_used(index, summary):
    """Map local spellings to their candidate definitions and modules."""
    direct, aliases = {}, {}
    paths = summary.get('readerNamedImports', {})
    for bound, target, member in summary['allImports']:
        if not bound or (bound, target, member) in paths or target not in index['packages']:
            continue
        entities = {('module', target)} if member is None else resolve_member(index, target, member, set())
        for entity in entities:
            if entity[0] == 'def':
                direct.setdefault(bound, set()).add(entity[1:])
            elif entity[0] == 'module':
                aliases.setdefault(bound, set()).add(entity[1])
    return direct, aliases


def _path_uses(index, imports, refs):
    """Match path-based bindings to references in one definition."""
    uses = {}
    for (bound, target, member), by_names in imports.items():
        other = index['modules'].get(target)
        if other is None:
            continue
        names = other['kinds'].keys() if by_names else other['public']
        if member is not None:
            defs = {(bound, member)} if bound in refs and member in other['public'] else ()
        elif bound:
            prefix = bound + '.'
            defs = ((ref, ref[len(prefix):]) for ref in refs if ref.startswith(prefix))
        else:
            defs = ((ref, ref) for ref in refs & names)
        for ref, name in defs:
            if name in names:
                uses.setdefault(ref, set()).add((other['path'], name))
    return uses


def _direct_users(index, module_name, include, details):
    config = index['config']
    used_by = {}
    loaded = {key: {module_name(target) for target in targets} for key, targets in _load_holders(index).items()}
    local_holders = {}
    for (holder_path, holder), modules in loaded.items():
        names = local_holders.setdefault(holder_path, {})
        names.setdefault(holder.rsplit('.', 1)[-1], set()).update(modules)

    for summary in index['modules'].values():
        home = summary['path']
        if include is not None and not include(home):
            continue
        top = summary['topDefs'] | summary['topNames']
        members = {}
        for member in summary['kinds']:
            if '.' in member:
                members.setdefault(member.rsplit('.', 1)[1], set()).add(member)
        direct, aliases = _bindings_used(index, summary)
        path_imports = summary.get('readerNamedImports', {})
        scoped = summary.get('readerScopedImports', {})
        source_calls = summary.get('sourceCalls', {})
        call_refs = summary.get('readerCallRefs')
        holder_names = local_holders.get(home, {})
        for bound, owners in direct.items():
            for owner in owners & loaded.keys():
                holder_names.setdefault(bound, set()).update(loaded[owner])
        for qual_name, refs in summary['refs'].items():
            own = qual_name.split('.')[0]
            dispatch = (config.get('dispatch_file') and home == config['packagePrefix'] + config['dispatch_file']
                        and qual_name.startswith(config['dispatch_prefix']))
            found = {}

            def add(spelling, targets, relation='resolved'):
                if not targets:
                    return
                if relation == 'resolved' and len(targets) > 1:
                    relation = 'possible'
                for key in sorted(targets) if details else targets:
                    # A resolved link takes priority over ambiguous or inferred evidence to the same name.
                    previous = found.get(key)
                    if not previous or (relation == 'resolved' and previous[0] != 'resolved'):
                        found[key] = (relation, spelling)

            for ref in sorted((refs & top) - {own}) if details else (refs & top) - {own}:
                add(ref, {(home, ref)})
            for ref in sorted(refs & members.keys()) if details else refs & members.keys():
                add(ref, {(home, member) for member in members[ref] if member != qual_name})
            for ref in sorted(refs & direct.keys()) if details else refs & direct.keys():
                add(ref, direct[ref])
            if path_imports or qual_name in scoped:
                imports = {**path_imports, **scoped[qual_name]} if qual_name in scoped else path_imports
                uses = _path_uses(index, imports, refs if call_refs is None else call_refs.get(qual_name, set()))
                for ref, targets in sorted(uses.items()) if details else uses.items():
                    add(ref, targets)
            call_spellings = {}
            for target in source_calls.get(qual_name, ()):
                call_spellings.setdefault(target[1].rsplit('.', 1)[-1], set()).add(target)
            for ref, targets in sorted(call_spellings.items()) if details else call_spellings.items():
                add(ref, targets)
            reached = set(loaded.get((home, qual_name), ()))
            reached.update(module for holder, modules in holder_names.items() if holder in refs for module in modules)
            for alias, modules in aliases.items():
                if alias in refs:
                    reached.update(modules)
            inferred = {module for modules in aliases.values() for module in modules} - reached if dispatch else set()
            linked = reached | inferred
            for module in sorted(linked & index['modules'].keys()) if details else linked & index['modules'].keys():
                other = index['modules'][module]
                names = refs & (other['topDefs'] | other['topNames'] | other['imports'].keys())
                for ref in sorted(names) if details else names:
                    owners = {entity[1:] for entity in resolve_member(index, module, ref, set())
                              if entity[0] == 'def'}
                    add(ref, owners, 'inferred' if module in inferred else 'resolved')
            caller = (home, qual_name)
            for key, (relation, spelling) in found.items():
                if not details:
                    used_by.setdefault(key, set()).add(caller)
                    continue
                line = summary.get('refLines', {}).get(qual_name, {}).get(spelling)
                if line is None:
                    spans = summary.get('definitionSpans', {}).get(qual_name)
                    line = spans[0][0] if spans else None
                used_by.setdefault(key, {})[caller] = (relation, line)
    return used_by
