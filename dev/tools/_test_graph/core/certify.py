# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Shared standard-library rules for graph result status and the records a run writes.

The project adapters own candidate verification, selection and release
admission. This module owns the read-only projection and the records a run
writes. Call ``merge_outcomes`` only inside the graph's existing writer lock.
"""

from __future__ import annotations

from copy import deepcopy


def green(board: dict, path: str, unchanged) -> dict:
    """Classify one file's records using ``unchanged(record, kind)`` as input proof.

    ``unchanged(record, kind)`` must return true only when the selector proves that the
    record's inputs still apply to the current candidate. The newest live
    pass/skip and failure sequence determine the state, matching graph rules.
    """
    entry = board.get('files', {}).get(path, {})
    states = {'pass': 'green', 'skip': 'skipped', 'fail': 'failed'}
    records = ((record, kind) for kind in states for record in entry.get(kind, ()))
    # Stable ordering keeps a pass or skip ahead of a failure at the same sequence.
    # Older input records need no comparison once a newer applicable result wins.
    for record, kind in sorted(records, key=lambda item: -item[0]['seq']):
        if unchanged(record, kind):
            return {'state': states[kind], 'record': record}
    return {'state': 'stale', 'record': None}


def project(board: dict, required, explain, *, admitted: bool) -> dict:
    """Project a read-only verdict for ``required`` files.

    ``explain(path, board)`` returns an empty string only when the file's
    saved result still applies to the current tree and passes the caller's
    rules. Adapters must perform their independent candidate and roster
    admission before setting ``admitted``.

    Promises:
    - Report a gap for a required file whose saved result does not meet the caller's rules. Pass only when there are no gaps.
    """
    rows, gaps = [], {}
    for path in sorted(set(required)):
        if not admitted:
            gaps[path] = 'the candidate was not admitted'
            continue
        reason = explain(path, board)
        if reason:
            gaps[path] = reason
        else:
            rows.append(path)
    return {'rows': rows, 'gaps': gaps, 'verdict': not gaps}


_KEPT_RECORDS = 3  # records of one outcome a file keeps, each for a different key


def merge_outcomes(board: dict, keys: dict, commit: str, seq: int, results: dict, worktree: str) -> None:
    """Write each result as a record that carries its own key and the commit it ran at.

    ``keys`` maps a test file to its result key. A new record replaces any record
    of the same outcome with an equal key; a file keeps the newest few records of
    an outcome, each for a different key. A result with no key is not recorded,
    so its file stays stale and reruns. A result's ``skips`` (each skipped case's
    outcome, phase, reason and source) is saved with its record when the runner gave one.
    """
    for path, result in results.items():
        if path not in keys:
            continue
        records = board['files'].setdefault(path, {}).setdefault(result['outcome'], [])
        records[:] = [record for record in records if record['key'] != keys[path]]
        record = {
            'key': dict(keys[path]), 'commit': commit, 'seq': seq, 'skipped': result['skipped'],
            'seconds': result['seconds'], 'worktree': worktree,
        }
        if result.get('skips'):
            record['skips'] = deepcopy(result['skips'])
        records.append(record)
        records.sort(key=lambda record: record['seq'])
        del records[:-_KEPT_RECORDS]
