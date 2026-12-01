# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Shared standard-library rules for graph result status and release receipts.

The project adapters own candidate verification, selection, and release
admission. This module owns the read-only projection and the replacement of
the current certification base and its eligible rows. Call ``merge`` only
inside the board's existing writer lock, after the adapter has admitted the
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


def project(board: dict, required, explain, *, admitted: bool, base=None) -> dict:
    """Project a read-only release verdict for ``required`` files.

    ``explain(path, receipt, board, base)`` returns an empty string only when
    the immutable acquisition remains eligible for the exact current input.
    Adapters must perform their independent candidate, roster, collection,
    runtime and skip admission before setting ``admitted``. This precedence
    keeps development green state and configured ordinary skips from
    admitting a Cairn release receipt.
    """
    rows, gaps = {}, {}
    saved = board.get('certification', {})
    for path in sorted(set(required)):
        receipt = saved.get(path)
        if not admitted:
            gaps[path] = 'release evidence was not admitted'
            continue
        reason = explain(path, receipt, board, base)
        if reason:
            gaps[path] = reason
        else:
            rows[path] = receipt
    return {'rows': rows, 'gaps': gaps, 'verdict': not gaps}


def merge_outcomes(board: dict, snapshot: str, seq: int, results: dict, moves: dict,
                   worktree: str, *, keep_failure=None) -> None:
    """Carry proven rows and replace actual outcomes under the board writer lock.

    A concurrent writer may already have changed a record, so a move only
    applies to the identical row that was read. The release adapter can keep a
    failure at its original inputs for later independent comparisons.
    """
    for path, entry in moves.items():
        for kind in ('pass', 'skip', 'fail'):
            kept = board['files'].get(path, {}).get(kind, [])
            if entry in kept:
                if kind == 'fail' and keep_failure is not None and keep_failure(path, entry):
                    break
                if all(record['snapshot'] != snapshot for record in kept):
                    kept.remove(entry)
                    kept.append(dict(entry, snapshot=snapshot))
                break
    for path, result in results.items():
        records = board['files'].setdefault(path, {}).setdefault(result['outcome'], [])
        records[:] = [record for record in records if record['snapshot'] != snapshot]
        records.append({
            'snapshot': snapshot, 'seq': seq, 'skipped': result['skipped'],
            'seconds': result['seconds'], 'worktree': worktree,
        })


def merge(board: dict, *, base: dict, carried: dict, new: dict, required) -> None:
    """Replace the current release base and its rows in one board mutation.

    The caller runs this within the existing writer lock. ``carried`` contains
    only rows returned by an admitted ``project``; ``new`` contains freshly
    admitted acquisitions. Existing acquisition fields are copied as data and
    never rewritten. The base is replaced exactly once alongside the rows.
    """
    paths = set(required)
    if set(carried) - paths or set(new) - paths:
        raise ValueError('release merge includes a file outside the admitted roster')
    if set(carried) & set(new):
        raise ValueError('release merge gives a file both carried and new evidence')
    rows = {path: deepcopy(receipt) for path, receipt in carried.items()}
    rows.update({path: deepcopy(receipt) for path, receipt in new.items()})
    board['certification'] = rows
    board['certification_base'] = deepcopy(base)
