#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Archive the committed lifecycle files supplied on the command line.

Promises:
- Move only eligible, explicitly named documents and owned companion files.
- Record plan costs from the saved project report or warn and mark them unknown.
- Preserve sources on a refused move and never overwrite an archive file.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import NamedTuple

import link_check
from claim_check import scannable_lines

# A plain ``import git_read`` is unbound: on Windows its ``run_git`` refuses
# until the helper was loaded from its literal pin and bound. link_check loads
# the pinned helper that way, so archive uses that same bound module instead
# of carrying a second loader.
git_read = link_check._GIT_READ


KINDS = {"plans", "proposals", "strategy"}
DATED = re.compile(r"\d{4}-\d{2}-\d{2}-[^/]+\.md\Z")
REGULAR = {b"100644", b"100755"}
FILE_LIMIT = 16 * 1024 * 1024
COST_HEADER = re.compile(
    r"(?m)^\| Step \| Model \| Tier \| Replies \| Weighted(?: tokens)? \|(?: Wait \|| Elapsed \|)?\n"
    r"(?:\|[^\n]+\|\n)*"
)


class Move(NamedTuple):
    source: Path
    target: Path
    data: bytes
    identity: tuple[int, ...]


def _paths(names):
    sources = set()
    for name in names:
        path = PurePosixPath(name)
        if (path.is_absolute() or path.as_posix() != name or len(path.parts) < 3
                or path.parts[0] != "dev" or path.parts[1] not in KINDS
                or path.parts[2] == "archive" or ".." in path.parts
                or any(c in name for c in '\\:*?[]') or not name.isprintable()
                or path in sources):
            raise ValueError(f"invalid or repeated archive file {name!r}")
        sources.add(path)
    documents = {p for p in sources if len(p.parts) == 3 and DATED.fullmatch(p.name)
                 and not p.name.endswith("--appendix.md")}
    for path in sources - documents:
        if not any(path == doc.with_name(doc.stem + "--appendix.md")
                   or doc.with_suffix("") in path.parents for doc in documents):
            raise ValueError(f"name the owning document alongside {path}")
    return sorted(sources), documents


def _git(root, *args):
    result = git_read.run_git(root, args)
    if result.state != "completed" or result.returncode != 0:
        raise ValueError(f"could not verify the Git {args[0]} view")
    return result.stdout


def _git_entries(raw, *, index):
    if raw and not raw.endswith(b"\0"):
        raise ValueError("Git returned an incomplete file list")
    result = {}
    for record in raw.split(b"\0")[:-1]:
        metadata, name = record.split(b"\t", 1)
        mode, first, second = metadata.split()
        oid, kind = (first, second) if index else (second, first)
        decoded = os.fsdecode(name)
        if (mode not in REGULAR or kind != (b"0" if index else b"blob")
                or decoded in result or not re.fullmatch(rb"[0-9a-f]{40}|[0-9a-f]{64}", oid)):
            raise ValueError(f"Git does not record a single regular file for {decoded}")
        result[decoded] = mode, oid
    return result


def _check_target(root, relative, *, create=False):
    folder = root
    for part in relative.parts[:-1]:
        folder /= part
        if create:
            folder.mkdir(exist_ok=True)
        try:
            info = folder.lstat()
        except FileNotFoundError:
            return
        if not stat.S_ISDIR(info.st_mode) or git_read._is_reparse(info):
            raise ValueError(f"archive parent is not a plain directory: {folder.relative_to(root)}")
    if os.path.lexists(root / relative):
        raise ValueError(f"archive destination already exists: {relative}")


def _status(raw, path):
    text = raw.decode("utf-8")
    header = re.split(r"(?m)^## ", text, maxsplit=1)[0]
    fields = list(re.finditer(r"(?m)^\*\*Status\*\*:[ \t]*([^\r\n]+)", header))
    if len(fields) != 1:
        raise ValueError(f"expected one status header in {path}")
    value = fields[0].group(1).strip()
    kind = path.parts[1]
    if kind == "plans" and value == "ready-to-archive":
        field = fields[0]
        return text[:field.start(1)] + "archived" + text[field.end(1):]
    if kind == "proposals" and value in {"accepted", "rejected", "superseded"}:
        decisions = re.split(r"(?m)^## Decision\b[^\n]*\n", text)
        if len(decisions) > 1:
            decision = re.split(r"(?m)^## ", decisions[-1], maxsplit=1)[0]
            if re.search(rf"(?im)^\*\*{value}\b", decision):
                return None
    if (kind == "strategy" and value.split(" ", 1)[0] in {"settled", "promoted"}
            and not re.search(r"(?m)^\*\*Type\*\*:[ \t]*living-reference\b", header)):
        return None
    raise ValueError(f"document is not ready to archive: {path}")


def _saved_costs(root):
    import meter

    try:
        home = meter._fixed_user_home()
        config = meter.load_config(home / ".cairn" / "meter.json")
        if not config or not config["enabled"]:
            return None, "Meter collection is disabled"
        project = meter._current_report_project(config, root)
        if project is None:
            return None, "checkout is not configured for Meter"
        export = root / "dev" / "measurement" / "meter.json"
        raw, info, _ = git_read._checked_bytes(str(export), meter._PULSE._PULSE_MAX_REPORT_BYTES)
        report = meter._PULSE._parse_meter_aggregate(raw)
        if report["schema"] != "cairn-meter-project/4" or report["project_alias"] != project["alias"]:
            return None, "saved report is for a different project or format"
        age = (time.time_ns() - info[4]) // 60_000_000_000
        if age < 0:
            return None, "saved report has an invalid modification time"
        note = f"Saved Meter report age {age} min. Overall coverage is unknown."
        if "retained_recovery_partial" in report["coverage"]["reasons"]:
            note += " Recent attribution recovery was partial."
        if report["untied"]:
            note += f" {report['untied']['events']} project replies have no plan assignment."
        return report, note
    except (meter.Unavailable, git_read.GitReadError, ValueError, OSError):
        return None, "saved Meter report is absent or could not be verified"


def _literal(value):
    if value is None:
        return "unknown"
    return re.sub(r"[^a-zA-Z0-9 ._+-]", lambda m: f"&#{ord(m[0])};", str(value))


def _cost_table(text, path, report, note):
    closeout = False
    closeout_lines = set()
    for number, line in scannable_lines(text):
        if line.startswith("## "):
            closeout = bool(re.match(r"## (?:Implementation closeout|Closeout|Plan costs)\b",
                                     line, re.IGNORECASE))
        if closeout:
            closeout_lines.add(number)
    matches = []
    for match in COST_HEADER.finditer(text):
        first = text.count("\n", 0, match.start()) + 1
        count = match[0].count("\n")
        if all(number in closeout_lines for number in range(first, first + count)):
            matches.append(match)
    if len(matches) > 1:
        raise ValueError(f"ambiguous cost tables in {path}")
    lines = ["| Step | Model | Tier | Replies | Weighted tokens | Wait |",
             "|---|---|---|---:|---:|---:|"]
    if report:
        waits = defaultdict(int)
        for row in report["wait"]["by_plan_step"]:
            if row["plan"] == path:
                waits[row["step"]] += row["wall_wait_ms"]
        for row in report["by_plan_step"]:
            if row["plan"] == path and row["events"] > 0:
                step = row["step"]
                wait = waits.pop(step, None)
                fields = (step, row["model"], row["tier"], row["events"],
                          row["reference_tokens"]["total"],
                          f"{wait / 1000:g} s" if wait is not None else None)
                lines.append("| " + " | ".join(map(_literal, fields)) + " |")
    if len(lines) == 2:
        if matches and re.search(r"(?m)^\|[^|\n]*\|[^|\n]*\|[^|\n]*\| [1-9]\d* \|", matches[0][0]):
            return text
        lines.append("| Plan total | unknown | unknown | unknown | unknown | unknown |")
        if report:
            note += " No measured rows match this plan."
            print(f"archive: warning: costs unknown for {path}. "
                  "Refresh Meter and check the plan's stage declarations.", file=sys.stderr)
        else:
            print(f"archive: warning: costs unknown for {path}. {note}.", file=sys.stderr)
    table = note + "\n\n" + "\n".join(lines) + "\n"
    if matches:
        span = matches[0]
        prefix = text[:span.start()]
        saved_note = re.search(r"(?m)^Saved Meter report age \d+ min\. Overall coverage is unknown\.[^\n]*\n\n\Z",
                               prefix)
        if saved_note:
            prefix = prefix[:saved_note.start()]
        return prefix + table + text[span.end():]
    separator = "\n" if text.endswith("\n") else "\n\n"
    return text + separator + "## Plan costs\n\n" + table


def _prepare(root, names):
    paths, documents = _paths(names)
    args = tuple(map(str, paths))
    targets = {path: PurePosixPath(*path.parts[:2], "archive", *path.parts[2:]) for path in paths}
    query = args + tuple(map(str, targets.values()))
    if Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel")).strip()).resolve() != root:
        raise ValueError("run from the checkout root")
    head = _git(root, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_entries(_git(root, "ls-tree", "-z", os.fsdecode(head), "--", *query), index=False)
    index = _git_entries(_git(root, "ls-files", "-z", "-s", "--", *query), index=True)
    if tree != index or set(tree) != set(args):
        raise ValueError("every named file must match the committed Git index")
    report, note = _saved_costs(root) if any(p.parts[1] == "plans" for p in documents) else (None, "")
    moves = []
    for path in paths:
        source = root / path
        target = targets[path]
        _check_target(root, target)
        raw, identity, _ = git_read._checked_bytes(str(source), FILE_LIMIT)
        if os.name == "nt":  # a Windows handle stat reports other timestamps than the path stat
            identity = git_read._stat_key(git_read._lstat_chain(str(source), leaf_regular=True)[-1])
        mode, oid = tree[str(path)]
        framed = f"blob {len(raw)}\0".encode() + raw
        digest = hashlib.new("sha1" if len(oid) == 40 else "sha256", framed,
                             usedforsecurity=False).hexdigest().encode()
        if digest != oid or (os.name != "nt" and bool(identity[2] & stat.S_IXUSR) != (mode == b"100755")):
            raise ValueError(f"working file differs from HEAD: {path}")
        prepared = _status(raw, path) if path in documents else None
        data = raw if prepared is None else _cost_table(prepared, str(path), report, note).encode()
        moves.append(Move(source, root / target, data, identity))
    if _git(root, "rev-parse", "--verify", "HEAD").strip() != head:
        raise ValueError("HEAD changed during preflight")
    return moves


def _verify_source(move):
    info = git_read._lstat_chain(str(move.source), leaf_regular=True)[-1]
    if git_read._stat_key(info) != move.identity:
        raise ValueError(f"source changed while archiving: {move.source}")


def _same_regular_file(path, original):
    try:
        info = git_read._lstat_chain(str(path), leaf_regular=True)[-1]
        return os.path.samestat(info, original)
    except git_read.GitReadError:
        return False


def _move(root, move):
    _verify_source(move)
    relative = move.target.relative_to(root)
    _check_target(root, relative, create=True)
    fd, name = tempfile.mkstemp(prefix=".cairn-archive-", dir=move.target.parent)
    temp = Path(name)
    mode = stat.S_IMODE(move.identity[2])
    info = os.fstat(fd)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(move.data)
            if hasattr(os, "fchmod"):
                os.fchmod(stream.fileno(), mode)
        _check_target(root, relative)
        if not _same_regular_file(temp, info):
            raise ValueError(f"archive temporary changed: {relative}")
        os.link(temp, move.target)
    finally:
        if _same_regular_file(temp, info):
            temp.unlink()
    if not hasattr(os, "fchmod") and _same_regular_file(move.target, info):
        move.target.chmod(mode)
    _verify_source(move)
    if not _same_regular_file(move.target, info):
        raise ValueError(f"archive destination changed: {relative}")
    move.source.unlink()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("files", nargs="+", help="exact repository-relative documents and companion files")
    args = parser.parse_args(argv)
    root = Path.cwd().resolve()
    pending = []
    done = 0
    try:
        pending = _prepare(root, args.files)
        for move in pending:
            _move(root, move)
            done += 1
            print(f"{move.source.relative_to(root).as_posix()} -> {move.target.relative_to(root).as_posix()}")
        return 0
    except (OSError, ValueError, git_read.GitReadError) as exc:
        print(f"archive: {exc}", file=sys.stderr)
        for unfinished in pending[done:]:
            print(f"Pending: {unfinished.source.relative_to(root).as_posix()}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
