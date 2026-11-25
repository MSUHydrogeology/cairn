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
    live = {kind: [record for record in board.get('files', {}).get(path, {}).get(kind, ())
                   if unchanged(record, kind)] for kind in ('pass', 'skip', 'fail')}
    latest_result = max(((record, kind) for kind in ('pass', 'skip') for record in live[kind]),
                        key=lambda item: item[0]['seq'], default=None)
    latest_failure = max(live['fail'], key=lambda item: item['seq'], default=None)
    if latest_failure is not None and (latest_result is None or latest_failure['seq'] > latest_result[0]['seq']):
        return {'state': 'failed', 'record': latest_failure}
    if latest_result is None:
        return {'state': 'stale', 'record': None}
    return {'state': 'green' if latest_result[1] == 'pass' else 'skipped', 'record': latest_result[0]}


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
