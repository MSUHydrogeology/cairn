#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Archive the finished lifecycle documents named on the command line.

Run it from the checkout root: ``python dev/tools/archive.py dev/plans/<plan>.md``.

"""
from __future__ import annotations

import argparse
from bisect import bisect_right
import importlib.util
import json
import math
import os
import posixpath
import re
import runpy
import stat
import subprocess
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path, PurePosixPath

_HERE = Path(__file__).resolve().parent


def _sibling(name):
    """Load a sibling tool from this folder by its file path."""
    spec = importlib.util.spec_from_file_location(f"_cairn_archive_{name}", _HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {name}.py beside archive.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_services():
    """Load files and Git from this installation."""
    helper = _HERE / "tool_startup.py"
    if not helper.is_file():  # a template copy: the shared helper in templates/skills/_lib
        helper = next(p for p in _HERE.parents if p.name == "templates") / "skills" / "_lib" / "tool_startup.py"
    startup = runpy.run_path(str(helper))
    session = startup["load_package"](helper.parent, "_session", "_cairn_archive_session")
    return session.bounded_service("files"), session.load_git_read_helper()


files, git_read = _load_services()

KINDS = {"plans", "proposals", "strategy"}
DATED = re.compile(r"\d{4}-\d{2}-\d{2}-[^/]+\.md\Z")
REGULAR = {b"100644", b"100755"}
FILE_LIMIT = 16 * 1024 * 1024
TURNAROUND_LOG = "dev/measurement/agent-turnaround.jsonl"
_ARCHIVE_STAGE_END = "cairn-internal/archive-stage-end"
TURNAROUND_NOTE = ("Agent turnaround sums the observed dispatches and shows their count. "
                   "Timing uses the requested model. Meter usage comes from separate observations.")
COST_KEY = ("step", "model", "tier")
COST_COLUMNS = ("Replies", "Weighted tokens", "Test time", "Agent turnaround", "Test files run")
TEST_NAME_BOUND = 1000  # the graph's run log omits the file names of a run over this many files
COST_HEADER = re.compile(
    r"(?m)^\| Step \| Model \| Tier \| Replies \| Weighted(?: tokens)? \|"
    r"(?: (?:Wait|Elapsed|Test time) \|)?(?: Agent turnaround \|)?(?: Test files run \|)?\n"
    r"(?:\|[^\n]+\|\n)*"
    r"(?:\nCommits: [^\n]*\n)?"
)
LINK = re.compile(r"(\]\()([^)\s#]+)((?:#[^)\s]*)?\))")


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
        raise ValueError(f"could not read the Git {args[0]} view")
    return result.stdout


def _status(text, path):
    header = re.split(r"(?m)^## ", text, maxsplit=1)[0]
    fields = list(re.finditer(r"(?m)^\*\*Status\*\*:[ \t]*([^\r\n]+)", header))
    if len(fields) != 1:
        raise ValueError(f"expected one status header in {path}")
    value = fields[0].group(1).strip()
    kind = path.parts[1]
    if kind == "plans" and value == "ready-to-archive":
        field = fields[0]
        return text[:field.start(1)] + "archived" + text[field.end(1):]
    if kind == "proposals" and value.split(" ", 1)[0] in {"accepted", "rejected", "superseded"}:
        return text
    if (kind == "strategy" and value.split(" ", 1)[0] in {"settled", "promoted"}
            and not re.search(r"(?m)^\*\*Type\*\*:[ \t]*living-reference\b", header)):
        return text
    raise ValueError(f"document is not ready to archive (Status: {value}): {path}")


def _plan_costs(root, refresh, sources):
    """The Meter's cost report for this checkout as `(report, note, reason)`.

    The Meter picks this checkout's project from the consent file and builds the
    report from its own ledger; with `refresh` it reads the logs first.
    """
    try:
        meter = _sibling("meter")
    except Exception:
        reason = "the meter is not installed"
        return None, reason, reason
    try:
        return meter.plan_costs(root, refresh, sources)
    except Exception:
        reason = "Meter report could not be built"
        return None, reason, reason


def _literal(value):
    if value is None:
        return "unknown"
    return re.sub(r"[^a-zA-Z0-9 ._+-]", lambda m: f"&#{ord(m[0])};", str(value))


def _closeout_lines(text):
    lines, closeout, fence = set(), False, False
    for number, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence and line.startswith("## "):
            closeout = bool(re.match(r"## (?:Implementation closeout|Closeout|Plan costs)\b",
                                     line, re.IGNORECASE))
        if closeout and not fence:
            lines.add(number)
    return lines


def _records(lines):
    for line in lines:
        try:
            record = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if isinstance(record, dict):
            yield record


def _checked_records(path):
    raw, _, _ = files.checked_bytes(str(path), FILE_LIMIT)
    return _records(raw.decode("utf-8").split("\n")[:-1])


def _valid_turnaround(row):
    if set(row) != {"id", "plan", "step", "model", "tier", "elapsed_ms"}:
        return False
    for field, pattern in (("id", r"[a-f0-9]{32}"), ("model", r"[A-Za-z0-9][A-Za-z0-9._+-]{0,79}"),
                           ("tier", r"[a-z][a-z0-9_-]{0,31}")):
        if not isinstance(row[field], str) or not re.fullmatch(pattern, row[field]):
            return False
    if (not isinstance(row["plan"], str) or not isinstance(row["step"], str)
            or not row["step"].isprintable() or not row["step"].strip()
            or len(row["step"]) > 256
            or type(row["elapsed_ms"]) is not int or not 0 <= row["elapsed_ms"] < 2**53):
        return False
    try:
        return bool(_paths([row["plan"]])[1])
    except ValueError:
        return False


def _record_turnaround(root, receipt):
    if not isinstance(receipt, dict) or set(receipt) != {"stage", "id", "model", "tier", "elapsed_ms"}:
        raise ValueError("expected stage, id, model, tier and elapsed_ms")
    stage = receipt["stage"]
    if (not isinstance(stage, dict) or set(stage) != {"event", "run", "ts", "plan", "step"}
            or stage["event"] != "stage" or not isinstance(stage["run"], str)
            or not re.fullmatch(r"[a-f0-9]{64}", stage["run"]) or not isinstance(stage["ts"], str)):
        raise ValueError("expected a captured intent stage")
    row = {key: receipt[key] for key in ("id", "model", "tier", "elapsed_ms")}
    row.update(plan=stage["plan"], step=stage["step"])
    if not _valid_turnaround(row):
        raise ValueError("invalid turnaround record")
    data = (json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n").encode("ascii")
    if len(data) >= 512:
        raise ValueError("invalid or oversized turnaround record")
    if os.open not in os.supports_dir_fd or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise ValueError("turnaround recording needs no-follow directory-relative open")

    files.lstat_chain(str(_HERE / "_intent/shared.py"), leaf_regular=True)
    intent = _sibling("_intent/shared")
    if intent._REPO_ROOT != root or not any(stage == other for other in _checked_records(intent.INTENTS_LOG_PATH)):
        raise ValueError("captured stage is absent from the current intent log")
    destination = root / TURNAROUND_LOG
    parent = files.lstat_chain(str(destination.parent))[-1]
    snapshot = git_read.select_git(root)
    if snapshot is None:
        raise ValueError("no usable Git executable")
    ignored = subprocess.run([snapshot.resolved, "-C", str(root), "check-ignore", "-q", "--", TURNAROUND_LOG],
                             capture_output=True, timeout=10, env=git_read.base_environment())
    if ignored.returncode != 0:
        raise ValueError("turnaround file must be ignored and untracked")

    directory_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        if not os.path.samestat(parent, os.fstat(directory_fd)):
            raise ValueError("measurement directory changed before append")
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(destination.name, flags, 0o600, dir_fd=directory_fd)
        try:
            opened = os.fstat(fd)
            named = files.lstat_chain(str(destination), leaf_regular=True)[-1]
            if (not os.path.samestat(opened, named) or not stat.S_ISREG(opened.st_mode)
                    or opened.st_nlink != 1 or opened.st_size + len(data) > FILE_LIMIT):
                raise ValueError("turnaround file is replaced, linked or too large")
            if os.write(fd, data) != len(data):
                raise OSError("partial turnaround record write")
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        os.close(directory_fd)


def _turnaround_cells(root, path):
    observed = defaultdict(set)
    try:
        for row in _checked_records(root / TURNAROUND_LOG):
            if _valid_turnaround(row):
                key = tuple(_literal(row[field]) for field in COST_KEY)
                observed[row["id"]].add((row["plan"], key, row["elapsed_ms"]))
    except (OSError, UnicodeDecodeError, files.FileError, git_read.GitReadError):
        return {}
    totals = defaultdict(list)
    for dispatch in observed.values():
        for plan, key, elapsed in dispatch:
            if plan == path:
                durations = totals[key]
                if len(dispatch) == 1:
                    durations.append(elapsed)
    return {key: (f"{sum(values) / 1000:g} s ({len(values)} run{'s' if len(values) != 1 else ''})"
                  if values else "unknown")
            for key, values in totals.items()}


def _stage_logs(root):
    """Locate the checkout's local stages and its verified shared intent log."""
    local = root / "dev" / "intents.jsonl"
    try:
        files.lstat_chain(str(_HERE / "_intent/shared.py"), leaf_regular=True)
        intent = _sibling("_intent/shared")
        if intent._REPO_ROOT == root and intent.INTENTS_LOG_PATH != local:
            return local, intent.INTENTS_LOG_PATH
    except (OSError, ValueError, RuntimeError, files.FileError, git_read.GitReadError):
        pass
    return (local,)


def _step_runs(root, path):
    """Pair each graph run with the plan step declared when it began, as (step, run line, end), or None.

    The run's end is cut at an archive close; a run with no matching declaration is skipped.
    """
    try:
        common = Path(os.fsdecode(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")).strip())
        runs = _checked_records(common / "test-graph" / "runs.jsonl")
    except (OSError, UnicodeDecodeError, ValueError, files.FileError, git_read.GitReadError):
        return None

    stages = defaultdict(set)
    have_stages = False
    for log in _stage_logs(root):
        try:
            events = _checked_records(log)
        except (OSError, UnicodeDecodeError, files.FileError, git_read.GitReadError):
            continue
        have_stages = True
        for event in events:
            if event.get("event") != "stage" or not all(
                    isinstance(event.get(key), str) and event[key] for key in ("run", "plan", "step")):
                continue
            try:
                when = datetime.fromisoformat(str(event["ts"]).replace("Z", "+00:00")).timestamp()
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            stages[event["run"]].add((when, event["plan"], event["step"]))
    if not have_stages:
        return None

    timelines = {}
    for run, entries in stages.items():
        ordered = sorted(entries)
        times = [event[0] for event in ordered]
        if len(set(times)) == len(times):
            timelines[run] = times, ordered

    paired = []
    for run in runs:
        identity = run.get("run")
        if not isinstance(identity, str) or identity not in timelines:
            continue
        try:
            start, end = float(run["start"]), float(run["end"])
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not math.isfinite(start) or not math.isfinite(end) or start > end:
            continue
        times, ordered = timelines[identity]
        index = bisect_right(times, start) - 1
        if index < 0:
            continue
        _, artifact, step = ordered[index]
        if artifact != path or step == _ARCHIVE_STAGE_END:
            continue
        if index + 1 < len(ordered) and ordered[index + 1][1:] == (artifact, _ARCHIVE_STAGE_END):
            end = min(end, times[index + 1])
        paired.append((step, run, start, end))
    return paired


def _test_times(paired):
    """Seconds of graph time per step."""
    seconds = defaultdict(float)
    for step, _, start, end in paired:
        seconds[step] += end - start
    return seconds


def _test_file_names(paired):
    """Per step, the distinct test files its runs named, and whether a run was too big to name them."""
    names, over = defaultdict(set), set()
    for step, run, _, _ in paired:
        listed = run.get("names")
        if isinstance(listed, list):
            names[step].update(name for name in listed if isinstance(name, str))
        if run.get("names_omitted") is True:
            over.add(step)
    return names, over


def _test_time_cell(seconds, step):
    if seconds is None:
        return None
    if step not in seconds:
        return "none"
    return f"{round(seconds[step], 1):g} s"


def _test_files_cell(files, step):
    if files is None:
        return None
    names, over = files
    if step in over:
        return f"over {TEST_NAME_BOUND}"
    return str(len(names[step])) if names.get(step) else "none"


def _commit_count(root, path):
    """Commits that changed the plan's file or name it, read before the archive commit; None if Git cannot say."""
    name = PurePosixPath(path).name
    try:
        found = set(_git(root, "log", "--format=%H", "--", path).split())
        found |= set(_git(root, "log", "--format=%H", "-F", f"--grep={name}").split())
    except ValueError:
        return None
    return len(found)


def _existing_costs(text, path):
    """Read existing cost rows before a refresh can write new Meter output."""
    closeout_lines = _closeout_lines(text)
    matches = []
    for match in COST_HEADER.finditer(text):
        first = text.count("\n", 0, match.start()) + 1
        count = match[0].count("\n")
        if all(number in closeout_lines for number in range(first, first + count)):
            matches.append(match)
    if len(matches) > 1:
        raise ValueError(f"ambiguous cost tables in {path}")
    if not matches:
        return None, {}
    span = matches[0]
    header, _, *rows = span[0].splitlines()
    columns = [cell.strip() for cell in header.strip("|").split("|")]
    previous = {}
    for line in rows:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != len(columns):
            raise ValueError(f"malformed saved cost row in {path}")
        key = tuple(cells[:3])
        if key == ("Plan total", "unknown", "unknown") and set(cells[3:]) == {"unknown"}:
            continue
        if key in previous:
            raise ValueError(f"ambiguous saved cost rows in {path}")
        values = dict(zip(columns, cells))
        values["Weighted tokens"] = values.get("Weighted tokens", values.get("Weighted", "unknown"))
        previous[key] = [values.get(column, "unknown") for column in COST_COLUMNS]
    return span, previous


def _proposal_sources(text, path):
    """Accept only the named proposal's exact active and archived paths."""
    header = re.split(r"(?m)^## ", text, maxsplit=1)[0]
    if re.search(r"(?m)^\*\*Proposal costs\*\*:[ \t]*omit[ \t]*$", header):
        return ()
    fields = re.findall(r"(?m)^\*\*Source proposal\*\*:[ \t]*([^\r\n]+)", header)
    if len(fields) != 1:
        return ()
    source = fields[0].strip()
    if link := re.fullmatch(r"\[[^\]]+\]\(([^\s()]+)\)", source):
        source = link[1]
    source = source.strip("`")
    if not source.startswith("dev/"):
        source = posixpath.normpath(posixpath.join(posixpath.dirname(path), source))
    match = re.fullmatch(r"dev/proposals/(?:archive/)?([^/]+)", source)
    if not match:
        return ()
    live = f"dev/proposals/{match[1]}"
    try:
        if not _paths([live])[1]:
            return ()
    except ValueError:
        return ()
    return live, f"dev/proposals/archive/{match[1]}"


def _project_attribution(aggregates, sources):
    """Use the days this table covers, including other project work on those days."""
    days = {row["day"] for row in aggregates
            if row["day"] and row["plan"] in sources and row["tie_status"] == "tied"
            and row["events"]}
    if not days:
        return ""
    assigned = recorded = 0
    for row in aggregates:
        if row["day"] in days:
            recorded += row["events"]
            if row["tie_status"] == "tied":
                assigned += row["events"]
    period = (f"on {min(days)} UTC" if len(days) == 1
              else f"on the {len(days)} UTC days with work in this table")
    unit = "reply" if recorded == 1 else "replies"
    return (f"Project attribution {period} was {assigned / recorded:.1%} "
            f"({assigned:,} of {recorded:,} recorded {unit} assigned to a plan or proposal). ")


def _cost_table(root, text, path, report, note, problem, existing):
    span, rows = existing
    sources = (path, *_proposal_sources(text, path))
    usage = [row for row in report["by_plan_step"] if row["plan"] in sources and row["events"] > 0] if report else []
    if usage:
        note = _project_attribution(report.get("aggregates", ()), sources) + note
    else:
        problem = problem or "no measured rows match this plan"
    if problem:
        explanation = f"No current matching Meter costs: {problem}."
        print(f"archive: warning: costs unknown or saved for {path}. {explanation}", file=sys.stderr)
        note = explanation if note == problem else f"{note} {explanation}"
    has_turnaround = False
    for source in sources:
        # Stage names cannot contain a colon, so a qualified proposal step
        # cannot collide with a plan step or another proposal path.
        prefix = "" if source == path else _literal(f"{source}: ")
        timing = _turnaround_cells(root, source)
        has_turnaround |= bool(timing)
        measurements = [row for row in usage if row["plan"] == source]
        paired = _step_runs(root, source) if measurements else None
        seconds = _test_times(paired) if paired is not None else None
        files = _test_file_names(paired) if paired is not None else None
        column = {name: number for number, name in enumerate(COST_COLUMNS)}
        for row in measurements:
            step, model, tier = (_literal(row[field]) for field in COST_KEY)
            cells = rows.setdefault((prefix + step, model, tier), ["unknown"] * len(COST_COLUMNS))
            weighted = row["reference_tokens"]["total"]
            can_update_usage = not problem or cells[:2] == ["unknown", "unknown"]
            if can_update_usage and (weighted is not None or cells[1] == "unknown"):
                cells[:2] = _literal(row["events"]), _literal(weighted)
            elapsed = _test_time_cell(seconds, row["step"])
            if elapsed is not None and (elapsed != "none" or cells[column["Test time"]] == "unknown"):
                cells[column["Test time"]] = elapsed
            count = _test_files_cell(files, row["step"])
            if count is not None and (count != "none" or cells[column["Test files run"]] == "unknown"):
                cells[column["Test files run"]] = count
        for (step, model, tier), elapsed in timing.items():
            key = (prefix + step, model, tier)
            if elapsed != "unknown":
                rows.setdefault(key, ["unknown"] * len(COST_COLUMNS))[column["Agent turnaround"]] = elapsed
    lines = ["| Step | Model | Tier | " + " | ".join(COST_COLUMNS) + " |",
             "|---|---|---|" + "---:|" * len(COST_COLUMNS)]
    for key, cells in rows.items():
        lines.append("| " + " | ".join((*key, *cells)) + " |")
    if not rows:
        lines.append("| Plan total |" + " unknown |" * (len(COST_COLUMNS) + 2))
    if has_turnaround and TURNAROUND_NOTE not in text:
        note += "\n\n" + TURNAROUND_NOTE
    commits = _commit_count(root, path)
    commit_line = (f"Commits: {commits} before the archive commit (changed the plan or name it)."
                   if commits is not None else "Commits: unknown (Git history could not be read).")
    table = note + "\n\n" + "\n".join(lines) + "\n\n" + commit_line + "\n"
    if span:
        prefix = text[:span.start()]
        saved_note = re.search(r"(?m)^Saved Meter report age \d+ min\. Overall coverage is unknown\.[^\n]*\n\n\Z",
                               prefix)
        if saved_note:
            prefix = prefix[:saved_note.start()]
        return prefix + table + text[span.end():]
    separator = "\n" if text.endswith("\n") else "\n\n"
    return text + separator + "## Plan costs\n\n" + table


def _tracked(root):
    """Tracked regular files as {path: mode}."""
    raw = _git(root, "ls-files", "-z", "--cached", "--stage")
    result = {}
    for record in raw.split(b"\0")[:-1]:
        metadata, name = record.split(b"\t", 1)
        mode = metadata.split()[0]
        if mode in REGULAR:
            result[os.fsdecode(name)] = mode
    return result


def _repoint_text(text, name, moved, source=None):
    """Replace each moved repository path, and relative Markdown links to it.

    ``source`` is the document's path before this run moved it. Its relative links
    resolve from that old folder and are written again from the new one, so a moved
    document's links to other files stay correct.
    """
    for old, new in moved:
        # Whole paths only: not inside a longer path (x/dev/plans/...) and not with a longer
        # file name (...sample.md.bak).
        pattern = r"(?<![\w./-])" + re.escape(old) + r"(?![\w/-]|\.\w)"
        text = re.sub(pattern, lambda _match, new=new: new, text)
    if name.endswith(".md"):
        folder = posixpath.dirname(name)
        origin = posixpath.dirname(source or name)
        targets = dict(moved)

        def relink(match):
            target = match.group(2)
            if "://" in target or target.startswith(("/", "mailto:")):
                return match.group(0)
            resolved = posixpath.normpath(posixpath.join(origin, target))
            destination = targets.get(resolved, resolved)
            if posixpath.normpath(posixpath.join(folder, target)) == destination:
                return match.group(0)
            return match.group(1) + posixpath.relpath(destination, folder or ".") + match.group(3)
        text = LINK.sub(relink, text)
    return text


def _frozen(name, moved_now):
    """An archived file under dev/ keeps its bytes unless this run moved it."""
    parts = PurePosixPath(name).parts
    return parts[:1] == ("dev",) and "archive" in parts[1:] and name not in moved_now


def _repoint(root, moved):
    changed = []
    moved_now = {new for _old, new in moved}
    origin = {new: old for old, new in moved}
    for name in sorted(_tracked(root)):
        if _frozen(name, moved_now):
            continue
        path = root / name
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_size > FILE_LIMIT:
                continue
            raw = path.read_bytes()
            if b"\0" in raw:
                continue
            text = raw.decode("utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        updated = _repoint_text(text, name, moved, origin.get(name))
        if updated != text:
            files.write_replacing(path, updated.encode("utf-8"), require_mode=True)
            changed.append(name)
    return changed


def _git_mv(root, source, target):
    snapshot = git_read.select_git(root)
    if snapshot is None:
        raise ValueError("no usable Git executable")
    result = subprocess.run([snapshot.resolved, "-C", str(root), "mv", "--", source, target],
                            capture_output=True, text=True)
    if result.returncode != 0:
        # Escape Git's own message: control bytes from a hostile path or config never reach the terminal.
        shown = "".join(c if c.isprintable() else f"\\x{ord(c):02x}" for c in result.stderr.strip())
        raise ValueError(f"git mv failed for {source}: {shown}")


def _check_destination(root, target):
    """Require a new exact destination under plain existing directories."""
    if os.path.lexists(root / target):
        raise ValueError(f"archive destination already exists: {target}")
    for parent in target.parents:
        destination = root / parent
        if os.path.lexists(destination):
            info = files.lstat_chain(str(destination))[-1]
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError(f"archive destination is not a directory: {parent}")
            break


#: Hits listed in a refusal; the rest are counted.
_CONTENT_HITS_SHOWN = 20


def _load_content_scan():
    """Load the sibling content scanner from its bytes, with no
    bytecode cache, registered so its dataclasses load; ``None`` when it is
    absent.  Any other failure raises."""
    folder = _HERE / "_security/content"
    helper = _HERE / "tool_startup.py"
    if _HERE.parts[-3:] == ("templates", "modules", "default-on"):
        templates = next(p for p in _HERE.parents if p.name == "templates")
        helper = templates / "skills/_lib/tool_startup.py"
        folder = templates / "modules/team-gated/_security/content"
    if not (folder / "__init__.py").is_file():
        return None
    startup = runpy.run_path(str(helper))
    root = startup["repo_root"]()
    return startup["load_source_package"](
        "_cairn_archive_content_scan", folder,
        lambda name: startup["read_source"](folder / name, 1024 * 1024, root=root),
        attrs={"__cairn_startup_api__": startup})


def _content_refusal(root, rendered):
    """Check the batch's final bytes for the committer's home path and the
    scanner's flags; raise ``ValueError`` on a hit, before anything moves.

    Promises:
    - Raise on any hit and name each as escaped path, line and pattern id,
      never the line's text; list at most a fixed number and count the rest.
    - Print one fixed line and return when the scanner is absent or the check
      cannot run; never print exception text or a folder name.
    """
    try:
        scan = _load_content_scan()
        if scan is None:
            print("archive: the content check is not installed; it did not run")
            return
        files = [(str(path), data if data is not None else (root / path).read_bytes())
                 for path, _target, data in rendered]
        hits, notes = scan.check_commit_text(root, files)
        hits = sorted(hits)
    except Exception:  # noqa: BLE001 -- a check that cannot run is a note
        print("archive: the content check could not run; continuing")
        return
    for note in notes:
        print(f"archive: {note}")
    if not hits:
        return
    shown = [f"{ascii(path)} line {int(line)}: {ascii(pid)[1:-1]}"
             for path, line, pid in hits[:_CONTENT_HITS_SHOWN]]
    if len(hits) > _CONTENT_HITS_SHOWN:
        shown.append(f"and {len(hits) - _CONTENT_HITS_SHOWN} more")
    raise ValueError(
        f"content check found {len(hits)} hit(s); nothing was moved. "
        "Write ~ for a home path, or remove the flagged text: "
        + "; ".join(shown))


def archive(root, names, *, refresh_meter=False):
    """Archive the named documents and return the moved pairs and repointed files.

    Promises:
    - Verify the entire batch before an explicit Meter refresh and check it
      again before moving files.
    - Use the verified main checkout report only when the local checkout is
      unconfigured; keep that checkout for a saved retry after refresh failure.
    - Request all exact plan and eligible proposal rows before display limits.
    - Show project attribution only for the UTC days with recorded work on
      this plan or its included proposal. Count each project reply once.
    - Write matched plan and source-proposal costs by row. Preserve earlier
      measured usage if the export was not refreshed or lacks that row.
      Keep independent timing when new measurements are unavailable.
    - Warn per plan when current matching Meter costs are unavailable and
      still archive the prepared batch with any verified saved evidence.
    - Refuse the batch before the first move when the content check finds a hit.
    """
    paths, documents = _paths(names)
    if Path(os.fsdecode(_git(root, "rev-parse", "--show-toplevel")).strip()).resolve() != root:
        raise ValueError("run from the checkout root")
    tracked = _tracked(root)
    dirty = _git(root, "status", "--porcelain=v1", "-z", "--", *map(str, paths))
    for path in paths:
        if str(path) not in tracked:
            raise ValueError(f"not a tracked regular file: {path}")
    if dirty:
        raise ValueError("commit or discard changes to the named files first")
    plan = []
    for path in paths:
        target = PurePosixPath(*path.parts[:2], "archive", *path.parts[2:])
        _check_destination(root, target)
        raw = text = existing = None
        if path in documents:
            raw = (root / path).read_bytes()
            text = _status(raw.decode("utf-8"), path)
            if path.parts[1] == "plans":
                existing = _existing_costs(text, path)
        plan.append((path, target, raw, text, existing))
    report, note, problem = None, "", None
    sources = {source for path, _, _, text, existing in plan if existing is not None
               for source in (str(path), *_proposal_sources(text, str(path)))}
    if sources:
        selected = root
        report, note, problem = _plan_costs(selected, refresh_meter, sources)
        if problem == "checkout is not configured for Meter":
            logs = _stage_logs(root)
            if len(logs) == 2:
                try:
                    main = Path(os.fsdecode(_git(logs[1].parent, "rev-parse", "--show-toplevel")).strip())
                    if main.is_absolute() and main / "dev" / "intents.jsonl" == logs[1]:
                        selected = main
                        report, note, problem = _plan_costs(selected, refresh_meter, sources)
                except (OSError, ValueError, files.FileError, git_read.GitReadError):
                    pass
        if refresh_meter and report is None:
            saved, saved_note, _ = _plan_costs(selected, False, sources)
            if saved is not None:
                report, note = saved, saved_note
        elif not refresh_meter:
            problem = "Meter refresh was not requested for this batch" if report is not None else note
    rendered = []
    for path, target, raw, text, existing in plan:
        if existing is not None:
            text = _cost_table(root, text, str(path), report, note, problem, existing)
        data = text.encode("utf-8") if text is not None else None
        rendered.append((path, target, data if data != raw else None))
    if sources and refresh_meter:
        if _git(root, "status", "--porcelain=v1", "-z", "--", *map(str, paths)):
            raise ValueError("named archive files changed during Meter refresh")
        for _path, target, _data in rendered:
            _check_destination(root, target)
    _content_refusal(root, rendered)
    for path, target, data in rendered:
        (root / target).parent.mkdir(parents=True, exist_ok=True)
        _git_mv(root, str(path), str(target))
        if data is not None:
            (root / target).write_bytes(data)
        print(f"{path} -> {target}")
    moved = [(str(path), str(target)) for path, target, _ in rendered]
    changed = _repoint(root, moved)
    for name in changed:
        print(f"repointed: {name}")
    return moved, changed


def main(argv=None):
    """Run the archive command.

    Promises:
    - Archive only a plan at ``ready-to-archive``, a proposal that is ``accepted``,
      ``rejected`` or ``superseded``, or a settled or promoted strategy note; refuse
      anything else, a file that is untracked or differs from HEAD, or an existing
      archive destination, and change nothing.
    - Set a plan's Status to ``archived`` and write its cost table: each step's
      replies and tokens for the plan and its designated source proposal from the
      report the Meter builds for this checkout or its verified main checkout when
      the local checkout is unconfigured, local graph test time and observed
      agent turnaround. Keep previously measured rows when current evidence is
      incomplete.
    - On an explicit Meter refresh, check the entire archive batch first. Warn for
      each plan without current matching costs and continue using any saved rows.
    - Record one completed dispatch against its exact saved stage. The pilot
      appends only to an ignored local file in a verified directory and rejects
      unsupported append hosts. A repeated dispatch never adds another duration.
    - Move each file with ``git mv`` into its folder's ``archive/`` and repoint
      the old repository path, and relative Markdown links to it, in tracked text
      files (including allowlist keys such as ``dev/.cairn/claim-check-allow.json``).
      Tracked files already under a ``dev/`` archive folder stay byte-for-byte, except
      the documents this run moved, whose own references are still repointed.
    - Refuse the whole batch, before anything moves, when a file's final bytes hold
      the committer's home path or trip the content scanner's checks; print one
      fixed line and go on when the scanner is absent or cannot run.
    """
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("files", nargs="*", help="exact repository-relative documents and companion files")
    parser.add_argument("--record-turnaround", action="store_true", help="record a completed dispatch from one JSON line on stdin")
    parser.add_argument("--refresh-meter", action="store_true", help="refresh Meter once before archiving the plan batch")
    args = parser.parse_args(argv)
    if args.record_turnaround == bool(args.files):
        parser.error("supply archive files or --record-turnaround")
    if args.record_turnaround and args.refresh_meter:
        parser.error("--refresh-meter requires archive files")
    try:
        root = Path.cwd().resolve()
        if args.record_turnaround:
            data = sys.stdin.readline(2048)
            if not data.endswith("\n") or sys.stdin.read(1):
                raise ValueError("expected one short turnaround JSON line")
            _record_turnaround(root, json.loads(data))
        else:
            archive(root, args.files, refresh_meter=args.refresh_meter)
        return 0
    except (OSError, ValueError, UnicodeDecodeError, RecursionError, files.FileError, git_read.GitReadError, subprocess.TimeoutExpired) as exc:
        print(f"archive: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
