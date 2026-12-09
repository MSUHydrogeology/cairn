# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Shared standard-library rules for graph result status and release receipts.

The project adapters own candidate verification, selection, and release
admission. This module owns the read-only projection, the records a run
writes and the replacement of the current certification rows. Call ``merge`` only
inside the graph's existing writer lock, after the adapter has admitted the
candidate and rechecked its identity.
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
    """Project a read-only release verdict for ``required`` files.

    ``explain(path, receipt, board)`` returns an empty string only when the
    saved receipt still applies to the current tree by the status the green
    rule computes. Adapters must perform their independent candidate, roster,
    collection, runtime and skip admission before setting ``admitted``. This
    precedence keeps development green state and configured ordinary skips
    from admitting a Cairn release receipt.
    """
    rows, gaps = {}, {}
    saved = board.get('certification', {})
    for path in sorted(set(required)):
        receipt = saved.get(path)
        if not admitted:
            gaps[path] = 'release evidence was not admitted'
            continue
        reason = explain(path, receipt, board)
        if reason:
            gaps[path] = reason
        else:
            rows[path] = receipt
    return {'rows': rows, 'gaps': gaps, 'verdict': not gaps}


_KEPT_RECORDS = 3  # records of one outcome a file keeps, each for a different key


def merge_outcomes(board: dict, keys: dict, commit: str, seq: int, results: dict, worktree: str) -> None:
    """Write each result as a record that carries its own key and the commit it ran at.

    ``keys`` maps a test file to its result key. A new record replaces any record
    of the same outcome with an equal key; a file keeps the newest few records of
    an outcome, each for a different key. A result with no key is not recorded,
    so its file stays stale and reruns.
    """
    for path, result in results.items():
        if path not in keys:
            continue
        records = board['files'].setdefault(path, {}).setdefault(result['outcome'], [])
        records[:] = [record for record in records if record['key'] != keys[path]]
        records.append({
            'key': dict(keys[path]), 'commit': commit, 'seq': seq, 'skipped': result['skipped'],
            'seconds': result['seconds'], 'worktree': worktree,
        })
        records.sort(key=lambda record: record['seq'])
        del records[:-_KEPT_RECORDS]


def merge(board: dict, *, carried: dict, new: dict, required) -> None:
    """Replace the current release receipts in one graph mutation.

    The caller runs this within the existing writer lock. ``carried`` contains
    only rows returned by an admitted ``project``; ``new`` contains freshly
    admitted acquisitions. Existing acquisition fields are copied as data and
    never rewritten.
    """
    paths = set(required)
    if set(carried) - paths or set(new) - paths:
        raise ValueError('release merge includes a file outside the admitted roster')
    if set(carried) & set(new):
        raise ValueError('release merge gives a file both carried and new evidence')
    rows = {path: deepcopy(receipt) for path, receipt in carried.items()}
    rows.update({path: deepcopy(receipt) for path, receipt in new.items()})
    board['certification'] = rows
