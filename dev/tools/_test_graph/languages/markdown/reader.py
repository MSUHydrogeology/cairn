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
    """Check a document used as a declared graph input.

    Promises:
    - Raise ValueError for an unreadable document or a malformed, repeated or empty Promise block.
    """
    read_document(raw, notebook=is_notebook(path))


def named_by_path(path, config):
    """Identify Markdown under the tests root.

    Promises:
    - Return True for a path ending in ``.md`` under the configured tests root.
    """
    return path.startswith(config['testsPrefix']) and path.endswith('.md')


def tag_tracked(path, found):
    """Keep the file type with its tracked Markdown content.

    Promises:
    - Add the regular Markdown marker to readable tracked Markdown bytes and preserve the blob ID.
    """
    oid, payload = found
    if payload is not None and is_markdown(path) and oid != _UNREADABLE_ID:
        return oid, _TRACKED_MARKDOWN + payload
    return found


def untag_tracked(content):
    """Read the contents of a tracked Markdown entry.

    Promises:
    - Remove an initial regular Markdown marker and preserve every other byte.
    """
    return content.removeprefix(_TRACKED_MARKDOWN)


def is_tracked(content):
    """Recognize content marked by the graph.

    Promises:
    - Return True only when the content begins with the regular Markdown marker.
    """
    return content.startswith(_TRACKED_MARKDOWN)


def data_value(path, blobId, content):
    """Give the graph a value for comparing a document in two trees.

    Promises:
    - Store the Markdown type marker beside the blob ID. For other paths store only the blob ID.
    """
    raw = blobId.encode('ascii')
    if not is_markdown(path):
        return raw
    regular = content is None or content.startswith(_TRACKED_MARKDOWN)
    prefix = _MARKDOWN_FILE if regular and blobId != _UNREADABLE_ID else _MARKDOWN_OTHER
    return prefix + raw


def is_regular_value(value):
    """Recognize the value of a regular Markdown file.

    Promises:
    - Return True only for values beginning with the regular Markdown file marker.
    """
    return value.startswith(_MARKDOWN_FILE)
