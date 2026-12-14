# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Join parent and child launch evidence after provider parsing."""

from ..providers import provider_for
from .stages import parse_utc_instant


def _match_calls(batches):
    """Require a unique path under the recorded parent, in both directions."""
    calls, headers, children = {}, {}, {}
    disputed = set()
    for batch in batches:
        alias = batch["source_alias"]
        for parent, project, path, start, end, token in batch.get("spawn_calls", ()):
            calls.setdefault((alias, parent, path), set()).add((project, start, end, token))
        if provider_for(batch["tool"]).LAUNCH != "call":
            continue
        for child, parent in batch.get("native_parents", {}).items():
            if batch.get("header_conflict"):
                disputed.add((alias, child))
            if batch.get("child_header"):
                path, created = batch["child_header"]
                key = alias, parent, path
                headers.setdefault((alias, child), set()).add((key, created))
                children.setdefault(key, set()).add(child)
    matches = {}
    for identity, entries in headers.items():
        if len(entries) != 1:
            disputed.add(identity)
            continue
        (key, created), = entries
        candidates = calls.get(key, ())
        if len(candidates) > 1 or len(children[key]) > 1:
            disputed.add(identity)
        elif candidates:
            (project, start, end, token), = candidates
            if parse_utc_instant(start) <= parse_utc_instant(created) <= parse_utc_instant(end):
                matches[identity] = (key[1], project, start, end, token)
    return matches, disputed


def attach_delegations(batches, retained, source_tools):
    """Join launch evidence and return revisions to retained replies.

    Promises:
    - Attach a launch only when parent and child agree in the same approved
      source and project and the launch precedes or coincides with the reply.
    - Require a unique child header for a task result and independent child
      usage inside a nested call. Never transfer those proofs between sources.
    - Revoke a disputed link and keep the conflict across later refreshes.
    """
    calls, disputes = _match_calls(batches)
    proofs, claims, conflicts = {}, {}, set()
    modes = {alias: provider_for(tool).LAUNCH for alias, tool in source_tools.items()}
    paired = {alias for alias, mode in modes.items() if mode in ("call", "nested")}

    def remember(alias, child, project, link):
        key = alias, child, project
        if key in proofs and proofs[key] != link:
            conflicts.add(key)
        else:
            proofs[key] = link

    for batch in batches:
        alias = batch["source_alias"]
        for child, parent, project, start in batch.get("native_spawns", ()):
            remember(alias, child, project, {"parent_scope": parent, "started_at": start})
        for child, parent, project, start, end, token in batch.get("nested_spawns", ()):
            remember(alias, child, project, {
                "parent_scope": parent, "started_at": start, "finished_at": end,
                "kind": "nested", "source": alias, "proof": token})
        if modes.get(alias) == "call":
            for child, parent in batch.get("native_parents", {}).items():
                claims.setdefault((alias, child), set()).add(parent)
    for (alias, child), (parent, project, start, end, token) in calls.items():
        key = alias, child, project
        # A compatible typed launch already identifies the child directly.
        if key in proofs and proofs[key]["parent_scope"] == parent:
            continue
        remember(alias, child, project, {
            "parent_scope": parent, "started_at": start, "finished_at": end,
            "kind": "call", "source": alias, "proof": token})

    held = []
    for row in retained:
        if (row["ownership"] != "proven" or row["run_kind"] != "subagent"
                or row["project_alias"] is None or row["run_scope"] is None):
            continue
        aliases = paired.intersection(row["source_aliases"])
        if not aliases:
            continue
        held.append((row, aliases))
        link = row["delegation"]
        for alias in aliases:
            child = row["run_scope"]
            if "delegation_conflict" in row["reasons"]:
                conflicts.add((alias, child, row["project_alias"]))
            if not link or link.get("source", alias) != alias:
                continue
            if modes.get(alias) == "call":
                claims.setdefault((alias, child), set()).add(link["parent_scope"])
            if "source" in link or len(row["source_aliases"]) == 1:
                remember(alias, child, row["project_alias"], link)

    def resolve(row, aliases):
        child, project = row["run_scope"], row["project_alias"]
        selected = row["delegation"]
        for alias in aliases:
            key = alias, child, project
            link = proofs.get(key)
            parents = claims.get((alias, child), set())
            if key in conflicts or len(parents) > 1:
                return None, True
            if not link:
                continue
            parent = link["parent_scope"]
            if modes.get(alias) == "call" and parents != {parent}:
                continue
            if link.get("kind") == "call" and (alias, child) in disputes:
                return None, True
            if link.get("kind") == "nested":
                ancestor = proofs.get((alias, parent, project))
                if ancestor and ancestor.get("kind") == "nested":
                    return None, True
            if selected and selected != link:
                return None, True
            if row["observed_at"] is None:
                continue
            observed = parse_utc_instant(row["observed_at"])
            if observed < parse_utc_instant(link["started_at"]):
                continue
            if link.get("kind") == "nested" and observed > parse_utc_instant(link["finished_at"]):
                continue
            selected = link
        return selected, False

    def update(row, aliases):
        link, conflict = resolve(row, aliases)
        if conflict:
            row["reasons"] = sorted(set(row["reasons"]) | {"delegation_conflict"})
        row["delegation"] = link

    for batch in batches:
        parents = batch.get("native_parents", {})
        alias = batch["source_alias"]
        for row in batch.get("events", ()):
            child = row.get("run_scope")
            if child not in parents or row["ownership"] != "proven":
                continue
            if alias in paired:
                update(row, (alias,))
            else:
                # This provider records a parent on the child itself.
                link = proofs.get((alias, child, row["project_alias"]))
                if (link and link["parent_scope"] == parents[child]
                        and (alias, child, row["project_alias"]) not in conflicts):
                    row["delegation"] = link
    revisions = []
    for row, aliases in held:
        revised = row.copy()
        update(revised, aliases)
        if revised != row:
            revisions.append(revised)
    return revisions
