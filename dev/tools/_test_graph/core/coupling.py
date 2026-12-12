# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read-only report of how far each test reaches into the private parts of the project files it imports.

Private reach is, for one test, the number of distinct names it uses from a project file that the file defines and
its reader does not list as public (``public`` in ``core/facts.py``). A name the file does not define (a standard
library attribute, a local, another module's helper) is never counted, and a file under the tests root (a fixture or
a test helper) is not a target. A test's declaration is present when its ``Guards:`` list names something. The report
reads the graph's own test list and import links, so every language the graph reads has a section: counted numbers
for a language whose reader says which names are public, "private reach not checked" for one that does not, and
"not applicable" for Markdown.

Promises:
- Report each test's private reach and declaration presence from the graph's own reads, in its language's section.
- Print "private reach not checked" for a language whose reader cannot say which names are private, never a zero.
- Count a name once however often a test uses it, and never a name its file does not define or a file under the tests root.
- Leave out a test file inside a nested repository, worktree or virtual environment, which is a separate tree.
- Start no test and write no graph state or file; a file the graph cannot read is a scan failure.
- Advisory mode exits zero. Strict mode exits one on private reach, a missing declaration or a scan failure.
"""

import json
import os
from collections import defaultdict
from io import StringIO

from . import select
from .. import languages

_REFUSED = 'private reach not checked: this language\'s reader does not say which names its files keep private'


def _language(path, config):
    """Name the language of a test path by the folder of its reader."""
    reader = select.code_reader(path, config)
    return None if reader is None else reader.__name__.split('.')[-2]


def _by_names(path, config):
    """Say whether the reader of a path links a whole-file include or import by the names the test spells."""
    return bool(getattr(select.code_reader(path, config), 'REACH_BY_NAMES', False))


def _in_separate_tree(root, path):
    """True when a folder between the repository top and the file holds a ``.git`` entry or a ``pyvenv.cfg``."""
    folder = root
    for part in path.split('/')[:-1]:
        folder = folder / part
        if os.path.lexists(folder / '.git') or os.path.lexists(folder / 'pyvenv.cfg'):
            return True
    return False


def _checks_reach(path, config):
    """Say whether the reader of a path sets ``PRIVATE_REACH``, that is, states which names are private."""
    reader = select.code_reader(path, config)
    return bool(getattr(reader, 'PRIVATE_REACH', False))


def _private(owner, name):
    """True when the file's reader says it defines ``name`` and does not list it as public."""
    return owner is not None and (name in owner['kinds'] or name in owner['imports']) and name not in owner['public']


def _unreadable_imports(index, summary):
    """Return opaque files reached by a test's imports and attribute chains."""
    opaque, bound = set(), {}

    def record(entity):
        if entity is not None and entity[0] == 'opaque':
            opaque.add(entity[1])
        elif entity is not None and entity[0] == 'module' and entity[1] in index['opaque']:
            opaque.add(index['opaque'][entity[1]])
        return entity

    for name, target, member in summary['allImports']:
        if target not in index['packages']:
            continue
        entity = record(('module', target) if member is None else select.resolve_member(index, target, member, set()))
        if name:
            bound[name] = entity
    for chain in summary['chains']:
        entity = bound.get(chain[0])
        for part in chain[1:]:
            if entity is None or entity[0] != 'module':
                break
            entity = record(select.resolve_member(index, entity[1], part, set()))
    return opaque


def _reach(index, summary, byPath, testsPrefix, byNames=False):
    """Return the ``{(path, name)}`` of private names this test uses from the project files it imports."""
    found = set()

    def count(owner, name):
        """Record a private name of a file outside the tests root."""
        if owner is not None and not owner['path'].startswith(testsPrefix) and _private(owner, name):
            found.add((owner['path'], name))

    bound = {}
    for name, target, member in summary['allImports']:
        if target not in index['packages']:
            continue
        if member is None:
            entity = ('module', target)
            owner = index['modules'].get(target)
            language = _language(summary['path'], index['config'])
            direct = language not in ('c', 'cpp') or name.endswith(('.c', '.cpp'))
            if byNames and direct and owner is not None:  # a direct whole-file import: names the test spells
                for defined in owner['kinds']:
                    if defined in summary['names']:
                        count(owner, defined)
        else:
            count(index['modules'].get(target), member)
            entity = select.resolve_member(index, target, member, set())
        if name and entity is not None and entity[0] in ('module', 'def'):
            bound[name] = entity
    for chain in sorted(summary['chains']):
        entity = bound.get(chain[0])
        qualified = entity[2] if entity is not None and entity[0] == 'def' else None
        for part in chain[1:]:
            if entity is None:
                break
            if entity[0] == 'module':
                count(index['modules'].get(entity[1]), part)
                entity = select.resolve_member(index, entity[1], part, set())
                qualified = entity[2] if entity is not None and entity[0] == 'def' else None
            else:  # a class or function of a project file: its members are qualified by its name
                owner = byPath.get(entity[1])
                qualified = qualified + '.' + part
                if owner is None or qualified not in owner['kinds']:
                    break
                count(owner, qualified)
    return found


def scan(root, config):
    """Return ``(rows, failures)`` for the tests of the working tree, read the way ``coverage --current`` reads it.

    Promises:
    - Give one row per readable test file with its language, ``private_reach`` (None when unchecked or incomplete)
      and ``missing_promises``; name each refused or unreadable test or imported source file in the failures.
    - Give a partial test a null private reach and a ``partial:<path>`` scan failure.
    - Start no test and write nothing.
    """
    refusals = StringIO()
    failures = []
    with languages.reuse_source_analysis():
        listing = select.list_worktree(root, config, refusals, declarations=True)
        failures.extend('refused:' + line.split(': ', 1)[-1] for line in refusals.getvalue().splitlines())
        _, tree = select.build_trees(root, {}, listing, True, config)
        index = select.build_index(tree, config, infer=False, snapshot=tree)
    byPath = {summary['path']: summary for summary in index['modules'].values()}
    rows = []
    for path, summary in index['tests'].items():
        if _in_separate_tree(root, path):
            continue  # a nested repository, worktree or virtual environment is a separate tree
        language = _language(path, config)
        counted = _checks_reach(path, config)
        opaque = _unreadable_imports(index, summary)
        failures.extend('unreadable:' + target for target in opaque)
        unavailable = path in index['readerUnavailable']
        partial = path in index['readerPartial']
        if unavailable:
            failures.append('unavailable:' + path)
        elif partial:
            failures.append('partial:' + path)
        reach = None
        if counted and not (opaque or unavailable or partial):
            reach = len(_reach(index, summary, byPath, config['testsPrefix'], _by_names(path, config)))
        rows.append({'language': language, 'path': path, 'private_reach': reach,
                     'missing_promises': not (summary['promises'] or summary['fileGuards'])})
    failures.extend('unreadable:' + path for path in index['opaque'].values() if select.is_test_file(path, config) and not _in_separate_tree(root, path))
    rows.sort(key=lambda row: (row['language'], -(row['private_reach'] or 0), not row['missing_promises'], row['path']))
    return rows, sorted(set(failures))


def report(root, config, out, *, strict=False):
    """Print the report and return the exit status.

    Promises:
    - Print one section per language read, worst first, and "not applicable" for Markdown.
    - Return 0 in advisory mode; in strict mode return 1 on private reach, a missing declaration or a scan failure.
    """
    rows, failures = scan(root, config)
    sections = defaultdict(list)
    for row in rows:
        sections[row['language']].append(row)
    print('Test coupling: read-only; no test was started and nothing was written.', file=out)
    print('Private reach counts the distinct private names a test uses from the project files it imports.', file=out)
    print('A null private reach is unchecked or incomplete; see the language heading and scan failures.', file=out)
    print('Refusal tests and hostile-state tests using internal hooks stay; private reach is not a deletion list.', file=out)
    for language in sorted(sections):
        group = sections[language]
        counted = _checks_reach(group[0]['path'], config)
        if counted and any(row['private_reach'] is not None for row in group):
            heading = ', worst first:'
        elif counted:
            heading = '; private reach not checked: input or resolution unavailable:'
        else:
            heading = f'; {_REFUSED}:'
        print(f'{language}: {len(group)} test file(s)' + heading, file=out)
        for row in group:
            print(json.dumps(row, ensure_ascii=True, sort_keys=True), file=out)
    print('markdown: not applicable', file=out)
    if failures:
        print('Scan failures:', file=out)
        for failure in failures:
            print(json.dumps(failure, ensure_ascii=True), file=out)
    found = failures or any(row['private_reach'] or row['missing_promises'] for row in rows)
    return 1 if strict and found else 0
