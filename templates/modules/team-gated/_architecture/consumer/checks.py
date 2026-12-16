# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Compare a Consumer sweep's committed cuts with its record, read-only."""

from __future__ import annotations

import argparse
from collections import Counter
from fnmatch import fnmatchcase
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import sys
import tomllib
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

_RECORD = "dev/measurement/consumer.md"
_TIERS = "pyproject.toml"
_MANIFEST = "tests/security_manifest.json"
_PROTECTED = (
    "dev/modules/consumer.md", "dev/tools/architecture.py",
    "dev/tools/tool_startup.py", "dev/tools/session.py",
    "dev/tools/_prose/markdown.py",
    "dev/tools/_architecture/__init__.py", "dev/tools/_architecture/consumer/checks.py",
    "dev/tools/_session/__init__.py",
)
_PROTECTED_PACKAGES = ("dev/tools/_architecture/", "dev/tools/_session/", "dev/tools/_git_read/",
                       "dev/tools/_source_analysis/", "dev/tools/_bounded/")
_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_TEST_PATH = re.compile(
    r"(?<![\w./-])(?P<path>[\w./-]+\.[\w-]+)(?P<node>::[\w:*?]+(?:\[[^`\n]*?\])?)?"
)
_BARE_TEST = re.compile(r"(?<![\w/-])((?:test_|Test(?=[A-Z]))[\w*?]+(?:\[[^`\]\n]+\])?)(?![\w*?])")
_INLINE_TEST = re.compile(r"`([^`\n]+)`")
_GUARD_TEXT = re.compile(r"\b(?:guards?|guarded|safeguards?|pinned by|covered by|validated by|tested by|checked by|nodes of)\b", re.I)
_RULE_COORDINATE = re.compile(r"(?<![\w./-])([\w./-]+\.(?:md|txt)):(?:L)?(\d+)\b")
_READ_LIMIT = 8 * 1024 * 1024
_TEXT_BUDGET = 128 * 1024 * 1024


class _Blob(NamedTuple):
    mode: bytes
    oid: str
    size: int


class _RuleLoss(NamedTuple):
    lines: set[str]
    links: set[tuple[str, str]]
    names: set[str]


def _git(root, *args):
    read = git_read.run_git(root, args, output_limit=_READ_LIMIT)
    if read.state != "completed" or read.returncode != 0:
        raise ValueError(f"could not read Git {args[0]}")
    return read.stdout


def _sweep_trees(root, base, head):
    for oid in (base, head):
        if not _OID.fullmatch(oid) or _git(root, "cat-file", "-t", oid) != b"commit\n":
            raise ValueError("use full Git commit IDs for both revisions")
    if base != head:
        ancestry = _git(root, "rev-list", "--ancestry-path", "--boundary", f"{base}..{head}")
        if ("-" + base).encode("ascii") not in ancestry.splitlines():
            raise ValueError("the candidate must descend from the starting commit")
    return _tree(root, base), _tree(root, head)


def _tree(root, commit):
    raw = _git(root, "ls-tree", "-r", "-l", "-z", "--full-tree", commit)
    if raw and not raw.endswith(b"\0"):
        raise ValueError("incomplete Git tree")
    entries = {}
    for entry in raw.split(b"\0")[:-1]:
        meta, path_raw = entry.split(b"\t", 1)
        mode, kind, oid, size = meta.split()
        path = path_raw.decode("utf-8")
        if (path in entries or not path.isprintable() or kind != b"blob"
                or mode not in (b"100644", b"100755")):
            raise ValueError("a committed path is ambiguous or is not a regular file")
        entries[path] = _Blob(mode, oid.decode("ascii"), int(size))
    return entries


def _texts(root, entries):
    """Read Git blobs in bounded batches, using their known byte lengths."""
    if sum(blob.size for blob in entries.values()) > _TEXT_BUDGET:
        raise ValueError("committed text exceeds the comparison limit")
    batch = []
    total = 0
    for path, blob in entries.items():
        if blob.size > _READ_LIMIT:
            raise ValueError(f"committed text is too large: {path}")
        if batch and (total + blob.size > _READ_LIMIT or len(batch) == 64):
            yield from _batch_text(root, batch, total)
            batch, total = [], 0
        batch.append((path, blob))
        total += blob.size
    if batch:
        yield from _batch_text(root, batch, total)


def _batch_text(root, batch, total):
    raw = _git(root, "show", "--format=", *(blob.oid for _, blob in batch))
    if len(raw) != total or b"\0" in raw:
        raise ValueError("incomplete or non-text Git blob")
    start = 0
    for path, blob in batch:
        end = start + blob.size
        yield path, raw[start:end].decode("utf-8")
        start = end


def _unique_keys(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def _json(raw):
    return json.loads(raw, object_pairs_hook=_unique_keys)


def _security_entry(raw):
    try:
        data = tomllib.loads(raw)
    except tomllib.TOMLDecodeError:
        raise ValueError("protected tier configuration is not valid TOML") from None
    tool = data.get("tool")
    table = tool.get("test_graph_roster") if isinstance(tool, dict) else None
    items = table.get("tiers") if isinstance(table, dict) else None
    if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
        raise ValueError("missing or duplicate security tier")
    names = [item["name"] for item in items]
    if len(set(names)) != len(names) or "security" not in names:
        raise ValueError("missing or duplicate security tier")
    index = names.index("security")
    return index, items[index]


def _literal_path(value):
    return (isinstance(value, str) and value.isprintable() and "\\" not in value
            and all(part not in ("", ".", "..") for part in value.split("/")))


def _strings(values, label):
    if (not isinstance(values, list)
            or not all(isinstance(value, str) and value.isprintable() and value.strip()
                       for value in values)):
        raise ValueError(f"{label} must list nonblank strings")
    if len(set(values)) != len(values):
        raise ValueError(f"{label} contains duplicates")
    return values


def _paths(evidence, field, available):
    values = _strings(evidence[field], field)
    for path in values:
        if not _literal_path(path) or path not in available:
            raise ValueError(f"{field} needs literal paths in the starting tree: {path}")
    return set(values)


def _controls(root, evidence, base, before, after):
    if evidence["base"] != base:
        raise ValueError("the independent review evidence does not match the starting commit")
    protected = _paths(evidence, "protected_paths", before) | set(_PROTECTED)
    cairn = _MANIFEST in before
    if cairn:
        protected.add(_MANIFEST)
    protected.update(path for path in before.keys() | after.keys()
                     if path.startswith(_PROTECTED_PACKAGES))
    for path in sorted(protected):
        if path not in before or before[path] != after.get(path):
            raise ValueError(f"protected control changed or is missing: {path}")
    if cairn:
        for tree in (before, after):
            if _TIERS not in tree:
                raise ValueError(f"protected tier configuration missing: {_TIERS}")
        start_tier = _security_entry(next(_texts(root, {_TIERS: before[_TIERS]}))[1])
        end_tier = _security_entry(next(_texts(root, {_TIERS: after[_TIERS]}))[1])
        if before[_TIERS].mode != after[_TIERS].mode or start_tier != end_tier:
            raise ValueError("protected security tier changed")
    return cairn


def _test_file(path):
    name = PurePosixPath(path).name
    return path.startswith("tests/") and (fnmatchcase(name, "test_*.py") or fnmatchcase(name, "*_test.py"))


def _test_path(node):
    return node.partition("::")[0]


def _inventory(side, commit, entries, roots):
    ids = _strings(side["ids"], "collection test IDs")
    if side["commit"] != commit or not ids:
        raise ValueError("collection is empty or does not match its revision")
    for node in ids:
        path, separator, name = node.partition("::")
        if (not name.strip() or not separator or not _literal_path(path)
                or path not in entries or not path.startswith(roots)):
            raise ValueError("collection contains a test ID outside its committed test roots")
    return set(ids)


def _pair_key(pair):
    host, settings = pair["host"], pair["settings"]
    if not all(isinstance(item, str) and item.isprintable() and item.strip()
               for item in (host, settings)):
        raise ValueError("each collection needs a nonblank host and settings label")
    return host, settings


def _collections(evidence, base, head, before, after, cairn):
    required = evidence["required_collections"]
    pairs = evidence["collections"]
    if not isinstance(required, list) or not required or not isinstance(pairs, list):
        raise ValueError("supply the required host and recipe pairs and their matched collections")
    required_keys = {_pair_key(pair) for pair in required}
    if len(required_keys) != len(required):
        raise ValueError("required host and recipe pairs contain duplicates")
    directories = set()
    for path in before:
        directory = posixpath.dirname(path)
        while directory:
            directories.add(directory)
            directory = posixpath.dirname(directory)
    test_roots = _paths(evidence, "test_roots", directories)
    if not test_roots:
        raise ValueError("supply the starting test roots")
    roots = tuple(path + "/" for path in test_roots)
    result = {}
    for pair in pairs:
        key = _pair_key(pair)
        if key in result or key not in required_keys:
            raise ValueError(f"duplicate or unapproved collection pair: {key[0]} / {key[1]}")
        _strings([pair["method"]], "collection method")
        result[key] = (_inventory(pair["before"], base, before, roots),
                       _inventory(pair["after"], head, after, roots))
    missing_keys = required_keys - result.keys()
    if missing_keys:
        host, settings = min(missing_keys)
        raise ValueError(f"required collection is missing: {host} / {settings}")
    additional_roots = tuple(path for path in roots if not cairn or path != "tests/")
    fixtures = _paths(evidence, "fixture_data", before) if "fixture_data" in evidence else set()
    if fixtures:
        collected = {_test_path(node) for pair in result.values() for ids in pair for node in ids}
        for path in sorted(fixtures):
            if not path.startswith(additional_roots) or path in collected or (cairn and _test_file(path)):
                raise ValueError(f"fixture_data must name uncollected data in a portable test root: {path}")
    for index, tree in enumerate((before, after)):
        covered = {_test_path(node) for pair in result.values() for node in pair[index]}
        missing = sorted(path for path in tree if
                         (path.startswith(additional_roots) or (cairn and _test_file(path)))
                         and path not in covered and path not in fixtures
                         and before.get(path) != after.get(path))
        if missing:
            raise ValueError(f"a changed test lacks an applicable collection: {missing[0]}")
    return result


_RELEASE_GUIDE = "dev/release/RELEASE_PROCESS.md"


def _release_tool(path):
    return path.rpartition("/")[0] == "dev/release" and path.endswith((".py", ".ps1", ".sh"))


def _live(path):
    parts = PurePosixPath(path).parts
    return (path != _RECORD and "archive" not in parts
            and not path.startswith(("dev/.cairn/", "dev/proposals/", "dev/plans/",
                                     "dev/measurement/", "dev/reflections/", "dev/release/")))


def _policy(path):
    root_guides = {"AGENTS.md", "OPERATOR.md", "SECURITY.md", "VENDOR.md"}
    return path == _RELEASE_GUIDE or (_live(path) and (path in root_guides or path == "dev/agent_collaboration.md"
                            or (path.endswith((".md", ".txt")) and path.startswith((
                                "dev/rules/", "dev/modules/", "docs/", "install/", "templates/", "tests/")))))


def _guard_source(path):
    return path == _RELEASE_GUIDE or _release_tool(path) or (
        _live(path) and (path.endswith((".md", ".txt")) or (
            path.startswith(("dev/tools/", "install/", "templates/", "tests/"))
            and path.endswith((".py", ".ps1", ".sh")))))


def _removed_rules(root, before, after, policy_sources):
    changed = {path: before[path] for path in policy_sources if after.get(path) != before[path]}
    remaining = dict(_texts(root, {path: after[path] for path in changed if path in after}))
    removed = _RuleLoss(set(), set(), set())
    for path, original in _texts(root, changed):
        current = remaining.get(path, "")
        kept = Counter(current.splitlines())
        removed.links.update((path, anchor) for anchor in markdown_links.file_anchors(original) - markdown_links.file_anchors(current))
        if path not in remaining:
            removed.links.add((path, ""))
        original_lines = original.splitlines()
        for number, line in enumerate(original_lines, 1):
            if kept[line]:
                kept[line] -= 1
            elif line.strip():
                removed.lines.add(f"{path}:{number}")
                removed.links.add((path, f"L{number}"))
                name = _complete_rule_name(line, original_lines, number - 1)
                if name and name not in current.casefold():
                    removed.names.add(name)
    return removed


def _rule_name(text):
    return " ".join(text.strip().lstrip("#>-*").strip(" `*").rstrip(".").casefold().split())


def _complete_rule_name(line, lines, index):
    """Return a heading or complete standalone rule line, not a fragment."""
    stripped = line.strip()
    heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", stripped)
    if heading:
        name = _rule_name(heading[1])
        return name if len(name.split()) > 1 else None
    bullet = re.match(r"^[-*+]\s+(.+)$", stripped)
    candidate = bullet[1] if bullet else stripped
    if (not candidate or len(candidate.split()) < 2
            or not re.search(r"[.!?][`\"']?$", candidate)):
        return None
    if not bullet and ((index and lines[index - 1].strip())
                       or (index + 1 < len(lines) and lines[index + 1].strip())):
        return None
    return _rule_name(candidate)


def _recorded_removals(text, base):
    sections = re.split(r"(?m)^## (.+)\n", text)
    matches = [sections[index + 1] for index in range(1, len(sections), 2)
               if sections[index] == f"Sweep {base}"]
    if len(matches) != 1:
        raise ValueError("the candidate record needs one sweep section for this starting commit")
    recorded = set()
    for line in matches[0].splitlines():
        if " | remove | " not in line:
            continue
        fields = line.split(" | ", 4)
        if (len(fields) != 5 or not re.fullmatch(r"- \d{4}-\d{2}-\d{2}", fields[0])
                or fields[1] != "remove" or not all(value.strip() for value in fields[2:])):
            raise ValueError("a removal entry needs a date, identifier, evidence and restoration condition")
        item = fields[2].strip().removeprefix("`").removesuffix("`")
        if not item.isprintable() or item in recorded:
            raise ValueError("a removal identifier is empty, unsafe or duplicated")
        recorded.add(item)
    return recorded


def _aliases(nodes):
    qualified = set()
    for node in nodes:
        path, _, identity = node.partition("::")
        qualified.add(node)
        parts = [path, *identity.split("[", 1)[0].split("::")]
        qualified.update("::".join(parts[:end]) for end in range(1, len(parts) + 1))
    return qualified


def _matches(pattern, names):
    return pattern in names or (any(char in pattern for char in "*?[")
                                and any(fnmatchcase(name, pattern) for name in names))


def _references(path, line, basenames, known_paths, lost):
    named_paths = set()
    for snippet in _INLINE_TEST.findall(line):
        target, sep, identity = snippet.partition("::")
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
        targets = {target, relative, *basenames.get(target, ())} & known_paths
        named_paths.update(targets)
        if any(_matches(sep + identity, lost.get(target, ())) for target in targets):
            return True
    for match in _TEST_PATH.finditer(line):
        name = match["path"]
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
        targets = {name, relative, *basenames.get(name, ())} & known_paths
        named_paths.update(targets)
        if any(_matches(match["node"] or "", lost.get(target, ())) for target in targets):
            return True
    snippets = _INLINE_TEST.findall(line)
    if _GUARD_TEXT.search(line):
        snippets.append(line)
    patterns = {match for snippet in snippets for match in _BARE_TEST.findall(snippet)}
    if not named_paths:
        patterns.discard("test_*")  # Generic test-discovery notation.
    names = {suffix.rsplit("::", 1)[-1] for target in (named_paths or lost)
             for suffix in lost.get(target, ()) if suffix}
    return any(_matches(pattern, names) for pattern in patterns)


def _rule_reference(path, line, rules):
    directory = posixpath.dirname(path)
    for target, number in _RULE_COORDINATE.findall(line):
        resolved = posixpath.normpath(posixpath.join(directory, target))
        if f"{target}:{number}" in rules.lines or f"{resolved}:{number}" in rules.lines:
            return True
    if path.endswith(".md"):
        for target in markdown_links.targets(line):
            link = urlsplit(target)
            if link.scheme or link.netloc:
                continue
            resolved = posixpath.normpath(posixpath.join(directory, unquote(link.path))) if link.path else path
            if (resolved, unquote(link.fragment)) in rules.links or (resolved, "") in rules.links:
                return True
    quoted_names = {_rule_name(name) for name in _INLINE_TEST.findall(line)}
    if rules.names & quoted_names:
        return True
    if not _GUARD_TEXT.search(line):
        return False
    return any(re.search(r"(?<!\w)" + r"\s+".join(map(re.escape, name.split()))
                         + r"(?!\w)", line, re.I) for name in rules.names)


def _check_references(root, after, collections, rules, policy_sources, cairn):
    losses = {}
    for key, (before_ids, after_ids) in collections.items():
        lost = {}
        before_aliases = _aliases(before_ids)
        for alias in before_aliases - _aliases(after_ids):
            path, sep, node = alias.partition("::")
            lost.setdefault(path, set()).add(sep + node)
        if lost:
            known_paths = {node.partition("::")[0] for node in before_ids | after_ids}
            basenames = {}
            for path in known_paths:
                basenames.setdefault(posixpath.basename(path), set()).add(path)
            losses[key] = basenames, known_paths, lost
    if not losses and not rules.lines:
        return
    sources = {path: blob for path, blob in after.items() if path in policy_sources
               or (_guard_source(path) if cairn else path != _RECORD
                   and path.endswith((".md", ".txt", ".py", ".ps1", ".sh")))}
    for path, text in _texts(root, sources):
        for line in text.splitlines():
            for (host, settings), (basenames, known_paths, lost) in losses.items():
                if _references(path, line, basenames, known_paths, lost):
                    raise ValueError(f"surviving reference to a removed guard on {host}: {path}"
                                     f" (recipe {settings})")
            if rules.lines and _rule_reference(path, line, rules):
                raise ValueError(f"surviving reference to a removed rule: {path}")


def check(root, base, head, evidence_path):
    """Compare approved test inventories and policy sources against two commits.

    Promises:
    - Bind the independent review evidence and all required host and recipe pairs
      to the starting commit. Compare complete test identities and nonblank rule lines.
    - Allow reviewer-listed fixture data only at exact starting paths under
      portable test roots and never for a collected test on either side.
    - Refuse changed protected files or package membership, unaccounted cuts,
      surviving supported references and incomplete coverage.
    - Report the automated parts of closeout checks 2 and 3 without editing files
      or running project code.
    """
    before, after = _sweep_trees(root, base, head)
    if _git(root, "rev-parse", "--verify", "HEAD") != (base + "\n").encode("ascii"):
        raise ValueError("run the checker from the approved starting checkout")
    if _git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise ValueError("run the checker from a clean starting checkout")
    raw = files.read_regular_bytes(evidence_path, _READ_LIMIT)
    evidence = _json(raw)
    cairn = _controls(root, evidence, base, before, after)
    policy_sources = _paths(evidence, "policy_sources", before)
    if cairn:
        policy_sources.update(path for path in before if _policy(path))
    if _RECORD in policy_sources:
        raise ValueError("the Consumer record is not a policy source")
    collections = _collections(evidence, base, head, before, after, cairn)
    gaps = _strings(evidence["coverage_gaps"], "coverage gaps")
    if gaps:
        raise ValueError("direct review required for " + "; ".join(gaps))
    cuts_by_collection = {key: old - new for key, (old, new) in collections.items()}
    cuts_by_host = {}
    for (host, _), cuts in cuts_by_collection.items():
        cuts_by_host.setdefault(host, set()).update(cuts)
    test_cuts = set().union(*cuts_by_collection.values())
    rule_cuts = _removed_rules(root, before, after, policy_sources)
    if _RECORD not in after:
        raise ValueError("the candidate needs a committed Consumer record")
    record = next(_texts(root, {_RECORD: after[_RECORD]}))[1]
    actual, recorded = test_cuts | rule_cuts.lines, _recorded_removals(record, base)
    if actual != recorded:
        raise ValueError(f"removal record mismatch: {len(actual - recorded)} unrecorded, "
                         f"{len(recorded - actual)} unmatched")
    _check_references(root, after, collections, rule_cuts, policy_sources, cairn)
    return {
        "checks_passed": [2, 3], "independent_review_required": True, "base": base, "head": head,
        "removed_test_ids_by_host": {host: sorted(cuts) for host, cuts in cuts_by_host.items()},
        "removed_test_ids_by_collection": [
            {"host": host, "settings": settings, "ids": sorted(cuts)}
            for (host, settings), cuts in sorted(cuts_by_collection.items())
        ],
        "removed_test_ids": len(test_cuts), "removed_rule_lines": len(rule_cuts.lines),
    }


def main(argv=None):
    """Run committed comparison for the Architecture Consumer command.

    Promises:
    - Return success and JSON only when the automated checks pass.
    - Report why coverage or validation failed and return status 2.
    """
    parser = argparse.ArgumentParser(prog="architecture consumer check", description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = check(Path.cwd(), args.base, args.head, args.evidence.absolute())
    except (KeyError, TypeError, AttributeError, IndexError, RecursionError, UnicodeError):
        print("consumer: incomplete or invalid evidence", file=sys.stderr)
        return 2
    except (ValueError, OSError, files.FileError, git_read.GitReadError) as error:
        reason = str(error) if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError) else "unreadable evidence"
        print(f"consumer: incomplete: {reason}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0
