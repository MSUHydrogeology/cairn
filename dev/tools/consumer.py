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
from typing import NamedTuple

import git_read


_RECORD = "dev/release/consumer.md"
_TIERS = "tests/test_tiers.json"
_PROTECTED = (
    "dev/modules/consumer.md", "dev/tools/consumer.py", "tests/security_manifest.py",
    "tests/fixtures/gate_manifest.json", "tests/fixtures/scaffold_ast_baseline.json",
)
_OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
_TEST_PATH = re.compile(r"(?<![\w./-])(?P<path>[\w./-]+\.py)(?P<node>::[\w:]+(?:\[[^`\n]*?\])?)?")
_INLINE_TEST = re.compile(r"`((?:test_\w+|Test[A-Z]\w*)(?:\[[^`]+\]|\*)?)`")
_READ_LIMIT = 8 * 1024 * 1024


class Blob(NamedTuple):
    mode: bytes
    oid: str
    size: int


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
    items = _json(raw)["tiers"]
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


def _live(path):
    parts = PurePosixPath(path).parts
    return (path != _RECORD and "archive" not in parts
            and not path.startswith(("dev/.cairn/", "dev/proposals/", "dev/plans/",
                                     "dev/measurement/", "dev/reflections/", "dev/release/")))


def _policy(path):
    return _live(path) and (path in ("AGENTS.md", "RULES.md", "OPERATOR.md", "dev/agent_collaboration.md")
                            or (path.endswith((".md", ".txt")) and path.startswith((
                                "dev/rules/", "dev/modules/", "docs/", "install/", "release/", "templates/", "tests/"))))


def _guard_source(path):
    return _live(path) and (path.endswith((".md", ".txt")) or (
        path.startswith(("dev/tools/", "install/", "release/", "templates/", "tests/"))
        and path.endswith((".py", ".ps1", ".sh"))))


def _removed_lines(root, before, after):
    changed = {path: blob for path, blob in before.items() if _policy(path) and after.get(path) != blob}
    remaining = dict(_texts(root, {path: after[path] for path in changed if path in after}))
    removed = set()
    for path, original in _texts(root, changed):
        kept = Counter(remaining.get(path, "").splitlines())
        for number, line in enumerate(original.splitlines(), 1):
            if kept[line]:
                kept[line] -= 1
            elif line.strip():
                removed.add(f"{path}:{number}")
    return removed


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


def _references(path, line, basenames, lost):
    named_paths = set()
    for match in _TEST_PATH.finditer(line):
        name = match["path"]
        relative = posixpath.normpath(posixpath.join(posixpath.dirname(path), name))
        for target in {name, relative, *basenames.get(name, ())}:
            if target in lost:
                named_paths.add(target)
                if (match["node"] or "") in lost[target]:
                    return True
    for pattern in _INLINE_TEST.findall(line):
        for target in named_paths or lost:
            if any(suffix and (suffix[2:].rsplit("::", 1)[-1] == pattern
                   or (pattern.endswith("*") and suffix.rsplit("::", 1)[-1].startswith(pattern[:-1])))
                   for suffix in lost[target]):
                return True
    return False


def _check_references(root, after, collections, removed_lines):
    losses = {}
    for host, (before_ids, after_ids) in collections.items():
        lost = {}
        for alias in _aliases(before_ids) - _aliases(after_ids):
            path, sep, node = alias.partition("::")
            lost.setdefault(path, set()).add(sep + node)
        if lost:
            losses[host] = lost
    if not losses and not removed_lines:
        return
    basenames = {}
    for path in {path for lost in losses.values() for path in lost}:
        basenames.setdefault(posixpath.basename(path), set()).add(path)
    for path, text in _texts(root, {path: blob for path, blob in after.items() if _guard_source(path)}):
        for line in text.splitlines():
            for host, lost in losses.items():
                if _references(path, line, basenames, lost):
                    raise ValueError(f"surviving reference to a removed guard on {host}: {path}")
            if removed_lines and any(token in removed_lines for token in line.split("`")):
                raise ValueError(f"surviving reference to a removed rule line: {path}")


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
    test_cuts = {node for old, new in collections.values() for node in old - new}
    rule_cuts = _removed_lines(root, before, after)
    if _RECORD not in after:
        raise ValueError("the candidate needs a committed Consumer record")
    record = next(_texts(root, {_RECORD: after[_RECORD]}))[1]
    actual, recorded = test_cuts | rule_cuts, _recorded_removals(record, base)
    if actual != recorded:
        raise ValueError(f"removal record mismatch: {len(actual - recorded)} unrecorded, "
                         f"{len(recorded - actual)} unmatched")
    _check_references(root, after, collections, rule_cuts)
    return {"checks_passed": [2, 3], "base": base, "head": head, "hosts": sorted(collections),
            "removed_test_ids": len(test_cuts), "removed_rule_lines": len(rule_cuts)}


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
