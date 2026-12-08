# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The Markdown reader of the test graph: prose and notebook files that carry promise comments.

A Markdown file declares its promises in a ``<!-- promises: ... -->`` comment; a notebook declares them in its first
Markdown cell. This module reads that comment, tells Markdown and notebook paths from others, and keeps a Markdown
file's type beside its Git blob id (``md-file:`` for a regular file, ``md-other:`` for a link or an unreadable one) so
a change from one to the other is seen. It never runs a notebook.

Promises:
- ``read_document`` returns the one promise comment of a document as a one-item tuple of its text with whitespace
  folded, None when there is none, and raises ``ValueError`` for a malformed, repeated or empty block or an unreadable document.
- ``data_value`` gives a Markdown path ``md-file:`` or ``md-other:`` before its blob id and any other path its blob id.
"""

import json
import re

from ...core import facts

ROLE = 'document'

_SIZE_LIMIT_BYTES = facts.SIZE_LIMIT_BYTES
_UNREADABLE_ID = facts.UNREADABLE_ID
_MARKDOWN_FILE = b'md-file:'
_MARKDOWN_OTHER = b'md-other:'
_TRACKED_MARKDOWN = b'\0regular Markdown '


def _read_document(raw, *, notebook):
    """Read a promise comment and distinguish an absent declaration from a refusal."""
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


# ---------------------------------------------------------------------------
# What the core calls
# ---------------------------------------------------------------------------


def handles(path):
    """Return True for a Markdown or notebook path."""
    return path.lower().endswith(('.md', '.ipynb'))


def is_markdown(path):
    """Return True for a Markdown file (a ``.md`` suffix in any case)."""
    return path.lower().endswith('.md')


def is_notebook(path):
    """Return True for a notebook (the ``.ipynb`` suffix)."""
    return path.endswith('.ipynb')


def read_document(raw, *, notebook):
    """Read a promise comment and distinguish an absent declaration from a refusal."""
    return _read_document(raw, notebook=notebook)


def declared_input(path, raw):
    """Raise unless ``raw`` is a readable document with at most one well-formed promise block."""
    _read_document(raw, notebook=is_notebook(path))


def file_digest(path, raw, blob):
    """Return the key value of a whole document: its Git blob id."""
    return blob


def named_by_path(path, config):
    """Return True for a Markdown file under the tests root, which a module names by its complete path."""
    return path.startswith(config['testsPrefix']) and path.endswith('.md')


def tag_tracked(path, found):
    """Mark the content of a tracked regular Markdown file in ``(blob id, content)``, so its type is kept."""
    oid, payload = found
    if payload is not None and is_markdown(path) and oid != _UNREADABLE_ID:
        return oid, _TRACKED_MARKDOWN + payload
    return found


def untag_tracked(content):
    """Return ``content`` without the mark ``tag_tracked`` gave it."""
    return content.removeprefix(_TRACKED_MARKDOWN)


def is_tracked(content):
    """Return True for content that ``tag_tracked`` marked."""
    return content.startswith(_TRACKED_MARKDOWN)


def data_value(path, blobId, content):
    """Keep Markdown file type beside its blob id for later comparisons."""
    raw = blobId.encode('ascii')
    if not is_markdown(path):
        return raw
    regular = content is None or content.startswith(_TRACKED_MARKDOWN)
    prefix = _MARKDOWN_FILE if regular and blobId != _UNREADABLE_ID else _MARKDOWN_OTHER
    return prefix + raw


def is_regular_value(value):
    """Return True for a value ``data_value`` made for a regular Markdown file."""
    return value.startswith(_MARKDOWN_FILE)
