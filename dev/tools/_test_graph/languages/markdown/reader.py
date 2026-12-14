# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Keep the graph's typed Markdown file values and document validation."""

from .. import source_package
from ...core import facts

_source = source_package().markdown
ROLE = _source.ROLE
handles = _source.handles
is_markdown = _source.is_markdown
is_notebook = _source.is_notebook
read_document = _source.read_document

_UNREADABLE_ID = facts.UNREADABLE_ID
_MARKDOWN_FILE = b'md-file:'
_MARKDOWN_OTHER = b'md-other:'
_TRACKED_MARKDOWN = b'\0regular Markdown '


def declared_input(path, raw):
    """Raise unless ``raw`` is a readable document with at most one well-formed promise block."""
    read_document(raw, notebook=is_notebook(path))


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
