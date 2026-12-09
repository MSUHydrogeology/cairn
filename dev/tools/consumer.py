#!/usr/bin/env python3
"""Compare a Consumer sweep's committed cuts with its record, read-only.

Promises:
- Check the committed removal record against Git and matched test inventories.
- Refuse surviving references to removed guards and changed protected controls.
- Report checks 2 and 3 only, without editing files or running tests.
"""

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

import git_read
from link_check import _LINK_RE, _REFDEF_RE, file_anchors


_RECORD = "dev/measurement/consumer.md"
_TIERS = "pyproject.toml"
_PROTECTED = (
    "dev/modules/consumer.md", "dev/tools/consumer.py", "tests/security_manifest.py",
)
_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_TEST_PATH = re.compile(r"(?<![\w./-])(?P<path>[\w./-]+\.py)(?P<node>::[\w:*?]+(?:\[[^`\n]*?\])?)?")
_BARE_TEST = re.compile(r"(?<![\w/-])((?:test_|Test(?=[A-Z]))[\w*?]+(?:\[[^`\]\n]+\])?)(?![\w*?])")
_INLINE_TEST = re.compile(r"`([^`\n]+)`")
_GUARD_TEXT = re.compile(r"\b(?:guards?|guarded|safeguards?|pinned by|covered by|validated by|tested by|checked by|nodes of)\b", re.I)
_RULE_COORDINATE = re.compile(r"(?<![\w./-])([\w./-]+\.(?:md|txt)):(?:L)?(\d+)\b")
_READ_LIMIT = 8 * 1024 * 1024


class Blob(NamedTuple):
    mode: bytes
    oid: str
    size: int


class RuleLoss(NamedTuple):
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
        entries[path] = Blob(mode, oid.decode("ascii"), int(size))
    return entries


def _texts(root, entries):
    """Read Git blobs in bounded batches, using their known byte lengths."""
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


def _test_file(path):
    name = PurePosixPath(path).name
    return path.startswith("tests/") and (fnmatchcase(name, "test_*.py") or fnmatchcase(name, "*_test.py"))


def _inventory(side, commit, entries):
    ids = side["ids"]
    if side["commit"] != commit or not isinstance(ids, list) or not ids:
        raise ValueError("collection is empty or does not match its revision")
    for node in ids:
        if not isinstance(node, str) or not node.isprintable():
            raise ValueError("collection contains an invalid test ID")
        path, separator, name = node.partition("::")
        if not name or not separator or path not in entries or not _test_file(path):
            raise ValueError("collection contains a test ID outside its committed tree")
    if len(set(ids)) != len(ids):
        raise ValueError("collection contains duplicate test IDs")
    return set(ids)


def _collections(evidence, base, head, before, after):
    pairs = evidence["collections"]
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("supply at least one matched test collection")
    result = {}
    for pair in pairs:
        host, settings = pair["host"], pair["settings"]
        if (host not in ("mac", "linux", "windows") or host in result
                or not isinstance(settings, str) or not settings.strip() or not settings.isprintable()):
            raise ValueError("each collection pair needs a distinct host and matched settings label")
        result[host] = _inventory(pair["before"], base, before), _inventory(pair["after"], head, after)
    for index, tree in enumerate((before, after)):
        covered = {node.partition("::")[0] for pair in result.values() for node in pair[index]}
        missing = sorted(path for path in tree if _test_file(path) and path not in covered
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
    root_guides = {"AGENTS.md", "RULES.md", "OPERATOR.md", "SECURITY.md", "VENDOR.md"}
    return path == _RELEASE_GUIDE or (_live(path) and (path in root_guides or path == "dev/agent_collaboration.md"
                            or (path.endswith((".md", ".txt")) and path.startswith((
                                "dev/rules/", "dev/modules/", "docs/", "install/", "templates/", "tests/")))))


def _guard_source(path):
    return path == _RELEASE_GUIDE or _release_tool(path) or (
        _live(path) and (path.endswith((".md", ".txt")) or (
            path.startswith(("dev/tools/", "install/", "templates/", "tests/"))
            and path.endswith((".py", ".ps1", ".sh")))))


def _removed_rules(root, before, after):
    changed = {path: blob for path, blob in before.items() if _policy(path) and after.get(path) != blob}
    remaining = dict(_texts(root, {path: after[path] for path in changed if path in after}))
    removed = RuleLoss(set(), set(), set())
    for path, original in _texts(root, changed):
        current = remaining.get(path, "")
        kept = Counter(current.splitlines())
        removed.links.update((path, anchor) for anchor in file_anchors(original) - file_anchors(current))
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
        stem = node.split("[", 1)[0]
        qualified.add(node)
        parts = stem.split("::")
        qualified.update("::".join(parts[:end]) for end in range(1, len(parts) + 1))
    return qualified


def _matches(pattern, names):
    return pattern in names or (any(char in pattern for char in "*?[")
                                and any(fnmatchcase(name, pattern) for name in names))


def _references(path, line, basenames, known_paths, lost):
    named_paths = set()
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
        targets = _LINK_RE.findall(line)
        reference = _REFDEF_RE.match(line)
        if reference:
            targets.append(reference[1])
        for target in targets:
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


def _check_references(root, after, collections, rules):
    losses = {}
    for host, (before_ids, after_ids) in collections.items():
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
            losses[host] = basenames, known_paths, lost
    if not losses and not rules.lines:
        return
    for path, text in _texts(root, {path: blob for path, blob in after.items() if _guard_source(path)}):
        for line in text.splitlines():
            for host, (basenames, known_paths, lost) in losses.items():
                if _references(path, line, basenames, known_paths, lost):
                    raise ValueError(f"surviving reference to a removed guard on {host}: {path}")
            if rules.lines and _rule_reference(path, line, rules):
                raise ValueError(f"surviving reference to a removed rule: {path}")


def check(root, base, head, evidence_path):
    before, after = _sweep_trees(root, base, head)
    for path in _PROTECTED:
        if path not in before or before[path] != after.get(path):
            raise ValueError(f"protected control changed or is missing: {path}")
    for tree in (before, after):
        if _TIERS not in tree:
            raise ValueError(f"protected tier configuration missing: {_TIERS}")
    start_tier = _security_entry(next(_texts(root, {_TIERS: before[_TIERS]}))[1])
    end_tier = _security_entry(next(_texts(root, {_TIERS: after[_TIERS]}))[1])
    if before[_TIERS].mode != after[_TIERS].mode or start_tier != end_tier:
        raise ValueError("protected security tier changed")

    evidence, _, _ = git_read._checked_bytes(str(evidence_path), _READ_LIMIT)
    collections = _collections(_json(evidence), base, head, before, after)
    cuts_by_host = {host: sorted(old - new) for host, (old, new) in collections.items()}
    test_cuts = {node for cuts in cuts_by_host.values() for node in cuts}
    rule_cuts = _removed_rules(root, before, after)
    if _RECORD not in after:
        raise ValueError("the candidate needs a committed Consumer record")
    record = next(_texts(root, {_RECORD: after[_RECORD]}))[1]
    actual, recorded = test_cuts | rule_cuts.lines, _recorded_removals(record, base)
    if actual != recorded:
        raise ValueError(f"removal record mismatch: {len(actual - recorded)} unrecorded, "
                         f"{len(recorded - actual)} unmatched")
    _check_references(root, after, collections, rule_cuts)
    return {"checks_passed": [2, 3], "independent_review_required": True, "base": base, "head": head,
            "removed_test_ids_by_host": cuts_by_host, "removed_test_ids": len(test_cuts),
            "removed_rule_lines": len(rule_cuts.lines)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--evidence", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = check(Path.cwd(), args.base, args.head, args.evidence.absolute())
    except (KeyError, TypeError, AttributeError, IndexError, RecursionError, UnicodeError):
        print("consumer: incomplete or invalid evidence", file=sys.stderr)
        return 2
    except (ValueError, OSError, git_read.GitReadError) as error:
        reason = str(error) if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError) else "unreadable evidence"
        print(f"consumer: {reason}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
