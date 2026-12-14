# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Read promise declarations from Markdown and notebook source."""

import json
import re

from ..facts import SIZE_LIMIT_BYTES as _SIZE_LIMIT_BYTES

ROLE = 'document'


def handles(path):
    """Recognize a Markdown or notebook path.

    Promises:
    - Accept ``.md`` and ``.ipynb`` suffixes regardless of case.
    """
    return path.lower().endswith(('.md', '.ipynb'))


def is_markdown(path):
    """Recognize a Markdown path.

    Promises:
    - Accept the ``.md`` suffix regardless of case.
    """
    return path.lower().endswith('.md')


def is_notebook(path):
    """Recognize the notebook suffix used when reading declarations.

    Promises:
    - Return True for a path ending in the exact suffix ``.ipynb``.
    """
    return path.endswith('.ipynb')


def read_document(raw, *, notebook):
    """Read a Markdown promise declaration, including the first Markdown cell of a notebook.

    Promises:
    - Return the promise as a one-item tuple with folded whitespace, or None when there is no declaration.
    - Raise ValueError for an unreadable document or a malformed, repeated or empty block.
    - Read notebook cells as data without running them.
    """
    if raw is None or len(raw) > _SIZE_LIMIT_BYTES or b'\0' in raw:
        raise ValueError('unreadable document')
    source = raw.decode('utf-8')
    if notebook:
        document = json.loads(source)
        cells = document.get('cells') if isinstance(document, dict) else None
        if not isinstance(cells, list) or any(not isinstance(cell, dict) for cell in cells):
            raise ValueError('invalid notebook cells')
        cell = next((cell for cell in cells if cell.get('cell_type') == 'markdown'), None)
        if cell is None:
            return None
        source = cell.get('source')
        if isinstance(source, list) and all(isinstance(line, str) for line in source):
            source = ''.join(source)
        if not isinstance(source, str) or '\0' in source:
            raise ValueError('invalid notebook source')
    starts = list(re.finditer(r'<!--\s*promises\s*:', source, re.IGNORECASE))
    if not starts:
        return None
    block, stop, _ = source[starts[0].end():].partition('-->')
    if not stop or len(starts) != 1 or not block.strip():
        raise ValueError('invalid promise block')
    return (' '.join(block.split()),)
