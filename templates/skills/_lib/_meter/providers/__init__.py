# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Fixed readers for approved sources, including records left by earlier configurations."""

from . import antigravity, claude, codex  # vendor-ok: built-in input formats

_READERS = {p.NAME: p for p in (codex, claude, antigravity)}  # vendor-ok: fixed registry
TOOLS = tuple(_READERS)


def provider_for(tool):
    """Look up a built-in reader without using an input string as a module path.

    Promises:
    - Return only a registered provider, or None for an unknown tool.
    """
    return _READERS.get(tool) if isinstance(tool, str) else None


def copied_history():
    """Return the reader for the existing copied-history contract.

    Promises:
    - Interpret saved history even if that source has since been removed.
    """
    return next(p.history for p in _READERS.values() if p.COPIED_HISTORY)


def inferred_project_reasons(tool):
    """Identify project evidence inferred from text.

    Promises:
    - Include possible inference when a saved row has lost its source label.
    """
    return tuple(p.INFERRED_REASON for p in _READERS.values()
                 if (tool is None or p.NAME == tool) and hasattr(p, "INFERRED_REASON"))


def unattributed_reason(tool):
    """Identify a source whose unassigned work can belong to any project.

    Promises:
    - Return its existing reason or None for other or unknown tools.
    """
    return getattr(provider_for(tool), "UNATTRIBUTED_REASON", None)
