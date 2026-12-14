# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The two formats the graph's core reads from a language's child: strict JSON and the per-file progress file.

A language's runner writes both and the core alone reads them, so every language is held to the same checks. A runner
that needs more from a progress file (Python's worker reports and node ids) supplies the optional hooks
``progress_evidence`` and ``progress_check`` the store's saver calls; this module checks only what every language shares.

Promises:
- ``load_json`` parses UTF-8 JSON bytes and raises ``ValueError`` for input over its limit, invalid UTF-8, a repeated key,
  a non-finite number or nesting too deep to parse.
- ``ProgressReader`` reads new bytes of the progress file up to ``PROGRESS_LIMIT``, parses each line with ``load_json``,
  accepts one header line and then file lines, and records the first problem.
- ``progress_file_line`` returns a file line's path, cases, outcomes and seconds only when the path is listed, ``errors``
  is false, case names are unique and non-empty, and outcomes and finite non-negative seconds name exactly those cases.
"""

import json
import math

PROGRESS_NAME = 'progress.jsonl'  # the per-file lines, in the run's progress folder
PROGRESS_LIMIT = 64 * 1024 * 1024


def _refuse_duplicates(pairs):
    """Build a dict from JSON pairs, refusing a repeated key."""
    found = {}
    for key, value in pairs:
        if key in found:
            raise ValueError('repeated key')
        found[key] = value
    return found


def _refuse_constant(name):
    """Refuse ``NaN`` and ``Infinity`` when parsing JSON."""
    raise ValueError(name)


def load_json(raw, limit):
    """Parse UTF-8 JSON bytes of at most ``limit`` bytes without repeated keys or non-finite numbers.

    Promises:
    - Return the parsed value of UTF-8 JSON bytes no longer than ``limit``.
    - Raise ``ValueError`` for input that is not bytes or is over ``limit``, invalid UTF-8, invalid JSON, a repeated
      key, a non-finite number or nesting too deep to parse.
    """
    if not isinstance(raw, bytes) or len(raw) > limit:
        raise ValueError('JSON is not bytes or exceeds its limit')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_refuse_duplicates, parse_constant=_refuse_constant)
    except (ValueError, RecursionError) as error:
        raise ValueError('invalid JSON') from error


class ProgressReader:
    """Read the per-file lines a run writes while it runs. Every value is data, checked before use.

    ``broken`` names the first problem; after it nothing more is read. ``header`` is the header line once it is read;
    ``take`` hands over the file lines read since the last call.
    """

    def __init__(self):
        self.offset, self.rest, self.header, self.lines, self.broken = 0, b'', None, [], ''

    def read(self, folder):
        if self.broken:
            return
        try:
            with open(folder / PROGRESS_NAME, 'rb') as handle:
                handle.seek(self.offset)
                data = handle.read(PROGRESS_LIMIT + 1 - self.offset)
        except FileNotFoundError:
            return
        except OSError:
            self.broken = 'the progress file could not be read'
            return
        self.offset += len(data)
        if self.offset > PROGRESS_LIMIT:
            self.broken = 'the progress file is too large'
            return
        *complete, self.rest = (self.rest + data).split(b'\n')
        for raw in complete:
            try:
                line = load_json(raw, PROGRESS_LIMIT)
            except ValueError:
                self.broken = 'a progress line is not usable JSON'
                return
            kind = line.get('kind') if isinstance(line, dict) else None
            if kind == 'header' and self.header is None and not self.lines:
                self.header = line
            elif kind == 'file' and self.header is not None:
                self.lines.append(line)
            else:
                self.broken = 'the progress lines are out of order'
                return

    def take(self):
        lines, self.lines = self.lines, []
        return lines


def progress_file_line(line, paths):
    """Return ``(path, collected, outcomes, seconds)`` of a usable file line, or None.

    The caller classifies the outcomes (the store does), so this module needs nothing from it.
    """
    path, collected = line.get('path'), line.get('collected')
    outcomes, seconds = line.get('outcomes'), line.get('seconds')
    if not (isinstance(path, str) and path in paths and line.get('errors') is False
            and isinstance(collected, list) and collected and len(set(collected)) == len(collected)
            and all(isinstance(case, str) for case in collected)
            and isinstance(outcomes, dict) and set(outcomes) == set(collected)
            and isinstance(seconds, dict) and set(seconds) == set(collected)
            and all(type(value) in (int, float) and math.isfinite(value) and value >= 0
                    for value in seconds.values())):
        return None
    return path, collected, outcomes, seconds
