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


def copied_history(proof):
    """Promises:
    - Select the handler for the saved proof's format even after consent changes.
    - Reject missing, unknown or ambiguous formats.
    """
    if not isinstance(proof, dict):
        raise ValueError
    matches = [p.history for p in _READERS.values()
               if p.COPIED_HISTORY and p.history.HISTORY_CONTRACT == proof.get("contract")]
    if len(matches) != 1:
        raise ValueError
    return matches[0]


def verify_forks(batches):
    """Promises:
    - Compare copied histories only within the provider that supplied each batch.
    - Collect verified proofs and conflicts without counting a context log.
    """
    groups = {}
    for batch in batches:
        provider = provider_for(batch["tool"])
        if provider.COPIED_HISTORY:
            groups.setdefault(provider.NAME, []).append(batch)
    proofs, conflicts = [], set()
    for tool, logs in groups.items():
        verified, disputed = provider_for(tool).forks.verify_copied_forks(logs)
        proofs.extend(verified)
        conflicts.update(disputed)
    return proofs, conflicts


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
