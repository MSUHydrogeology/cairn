# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Join parent and child launch evidence after provider parsing."""

from .stages import _parse_utc_instant


def attach_delegations(batches, retained, claude_aliases, codex_aliases=()):  # vendor-ok: source adapter
    """Join normalized launch evidence and return revisions to retained replies.

    Promises:
    - Attach a launch only when parent and child agree in the same approved
      source and project and the launch precedes or coincides with the reply.
    - Revoke a disputed link and keep the conflict across later refreshes.
    """
    candidates = {}
    claude_proofs = {}
    claude_conflicts = set()
    codex_proofs = {}  # vendor-ok: source adapter
    codex_conflicts = set()  # vendor-ok: source adapter
    codex_parents = {}  # vendor-ok: source adapter
    for batch in batches:
        alias = batch["source_alias"]
        for child, parent, project, started in batch.get("native_spawns", ()):
            candidates.setdefault((alias, child), set()).add((parent, project, started))
            if batch["tool"] == "claude":
                claude_proofs.setdefault((alias, child, project), set()).add((parent, started))
            elif batch["tool"] == "codex":  # vendor-ok: source adapter
                codex_proofs.setdefault((alias, child), set()).add((parent, project, started))
        if batch["tool"] == "codex":  # vendor-ok: source adapter
            for child, parent in batch.get("native_parents", {}).items():
                codex_parents.setdefault((alias, child), set()).add(parent)

    children = []
    codex_children = []  # vendor-ok: source adapter
    codex_set = set(codex_aliases)
    for row in retained:
        if (row["ownership"] != "proven" or row["run_kind"] != "subagent"
                or row["project_alias"] is None or row["run_scope"] is None):
            continue
        c_aliases = codex_set.intersection(row["source_aliases"])
        if c_aliases:
            codex_children.append(row)
            for alias in c_aliases:
                key = (alias, row["run_scope"])
                if "delegation_conflict" in row["reasons"]:
                    codex_conflicts.add(key)
                link = row["delegation"]
                if link is not None:
                    codex_parents.setdefault(key, set()).add(link["parent_scope"])
                    codex_proofs.setdefault(key, set()).add(
                        (link["parent_scope"], row["project_alias"], link["started_at"]))
        aliases = claude_aliases.intersection(row["source_aliases"])
        if not aliases:
            continue
        children.append(row)
        for alias in aliases:
            key = (alias, row["run_scope"], row["project_alias"])
            if "delegation_conflict" in row["reasons"]:
                claude_conflicts.add(key)
            link = row["delegation"]
            if link is not None:
                claude_proofs.setdefault(key, set()).add((link["parent_scope"], link["started_at"]))

    def verified_claude_link(row, aliases):
        keys = [(alias, row["run_scope"], row["project_alias"]) for alias in aliases]
        found = set().union(*(claude_proofs.get(key, ()) for key in keys))
        if len(found) > 1 or any(key in claude_conflicts for key in keys):
            return None, True
        if found and row["observed_at"] is not None:
            (parent, started), = found
            if _parse_utc_instant(row["observed_at"]) >= _parse_utc_instant(started):
                return {"parent_scope": parent, "started_at": started}, False
        return None, False

    def verified_codex_link(row, aliases):  # vendor-ok: source adapter
        child = row["run_scope"]
        parent_claims = set().union(*(codex_parents.get((alias, child), ()) for alias in aliases))
        found = set().union(*(codex_proofs.get((alias, child), ()) for alias in aliases))
        conflict = (any((alias, child) in codex_conflicts for alias in aliases)
                    or len(found) > 1 or len(parent_claims) > 1)
        if conflict:
            return None, True
        if found and len(parent_claims) == 1:
            (parent, project, started), = found
            claimed_parent, = parent_claims
            if (claimed_parent == parent and row["project_alias"] == project
                    and row["observed_at"] is not None
                    and _parse_utc_instant(row["observed_at"]) >= _parse_utc_instant(started)):
                return {"parent_scope": parent, "started_at": started}, False
        return None, False

    for batch in batches:
        parents = batch.get("native_parents", {})
        alias = batch["source_alias"]
        for row in batch.get("events", ()):
            child = row.get("run_scope")
            if child not in parents or row["ownership"] != "proven":
                continue
            if batch["tool"] == "claude":
                link, conflict = verified_claude_link(row, (alias,))
                if conflict:
                    row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
                elif link is not None and link["parent_scope"] == parents[child]:
                    row["delegation"] = link
                continue
            if batch["tool"] == "codex":  # vendor-ok: source adapter
                link, conflict = verified_codex_link(row, (alias,))
                if conflict:
                    row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
                elif link is not None:
                    row["delegation"] = link
                continue
            found = candidates.get((alias, child), ())
            if len(found) != 1:
                continue
            (parent, project, started), = found
            if parents[child] == parent and row["project_alias"] == project:
                row["delegation"] = {"parent_scope": parent, "started_at": started}
    revisions = []
    for row in children:
        link, conflict = verified_claude_link(row, claude_aliases.intersection(row["source_aliases"]))
        if conflict and "delegation_conflict" not in row["reasons"]:
            revisions.append({**row, "delegation": None,
                              "reasons": sorted(set(row["reasons"]) | {"delegation_conflict"})})
        elif link is not None and row["delegation"] != link:
            revisions.append({**row, "delegation": link})
    for row in codex_children:
        c_aliases = codex_set.intersection(row["source_aliases"])
        link, conflict = verified_codex_link(row, c_aliases)
        if conflict:
            if row["delegation"] is not None or "delegation_conflict" not in row["reasons"]:
                revisions.append({**row, "delegation": None,
                                  "reasons": sorted(set(row["reasons"]) | {"delegation_conflict"})})
        elif row["delegation"] is None and link is not None:
            revisions.append({**row, "delegation": link})
    return revisions
