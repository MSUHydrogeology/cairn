#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Assign every test file to exactly one tier, from a per-tier configuration.

The testing rules ask that a test's tier come from where it
lives, never from a label someone remembers to apply. Cairn's ordinary tests
are grouped under ``unit/``, ``contract/``, ``integration/``, and ``security/``;
workflow tests and protected apparatus remain at their approved paths.
The ``[tool.test_graph_roster]`` table of ``pyproject.toml`` maps file-name
patterns to tiers, and discovery stays recursive; the first tier whose pattern
matches a file owns it. ``check`` fails when a test file matches no tier or a
pattern matches no file, so a new test is placed automatically by its name or
stopped until a pattern places it. The table needs all three keys,
``system_independent``, ``tiers`` and ``release_only``; a table that lacks one
is refused, never read as "all hosts".

  python -B dev/tools/test_graph_roster.py check
  python -B dev/tools/test_graph_roster.py list [TIER]
  python -B dev/tools/test_graph_roster.py list --json
  python -B dev/tools/test_graph_roster.py cert-files [--host mac|linux|windows]
  python -B dev/tools/test_graph_roster.py release-only [--host mac|linux|windows]

The runner passes the same verbs through ``test_graph_run.py roster ...``.

``cert-files`` prints the test files Linux and Windows run at certification:
every test file except the Cairn-only ones in ``RELEASE_EXCLUDED_TESTS``
(``tests/security_manifest.py``, read as data and never imported), the
release-only files without that host and the files the ``system_independent`` list in
``[tool.test_graph_roster]`` names. A file on none of these lists runs on every
host. A release-only file is one that exists only to protect Cairn's own
release cut; the ``release_only`` groups in ``[tool.test_graph_roster]``
name each one with the hosts that run it and a reason. With no ``--host`` the
output uses the Linux selection. Use ``--host windows`` to include release-only
files listed for Windows.
``--host mac`` selects every committed test file, including the Mac-only
security and system-independent files. ``check`` also refuses a
``system_independent`` pattern that places no file, matches a security-tier file
or matches an excluded file.

``release-only`` prints those files, one path per line, with the counts on
standard error; ``--host`` keeps the files that host runs. ``check`` refuses a
``release_only`` pattern that places no file, a file two groups both place, a
file that ``system_independent`` also lists, a malformed group, and any file of
``RELEASE_EXCLUDED_TESTS`` that no group places or that a group lists for
Linux or Windows, so the two lists cannot drift.

It reads files and writes nothing. It reads ``pyproject.toml`` only through
``test_graph.read_pyproject``, so the table is read by the same code that reads
the graph's own settings.

Promises:
- Refuses a tier that has no patterns, saying so plainly.
- Fails the check on a test file that no pattern places.
- Fails the check on a pattern that an earlier tier shadows.
- Refuses a duplicate tier name.
- Fails the check on a release-excluded file that no release-only group
  places.
- Refuses a certification file list that names untracked paths.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import sys
from pathlib import Path
import runpy
_ROOT_HELPER = Path(__file__).resolve().parent / "repo_root.py"
if not _ROOT_HELPER.is_file():  # a template copy: the shared helper in templates/skills/_lib
    _ROOT_HELPER = next(p for p in Path(__file__).resolve().parents if p.name == "templates").parent / "templates" / "skills" / "_lib" / "repo_root.py"
_REPO_ROOT = Path(runpy.run_path(str(_ROOT_HELPER))["repo_root"]())

if __package__:
    from . import test_graph
else:
    import test_graph

ROOT = _REPO_ROOT

CONFIG = ROOT / "pyproject.toml"
TEST_DIR = ROOT / "tests"
_INVENTORY_SCHEMA = "cairn-test-inventory/1"
_INVENTORY_COUNTING_METHOD = "recursive-test-files-utf8-replace-splitlines-v1"


def _table(config: Path) -> dict:
    """Return the ``[tool.test_graph_roster]`` table of the folder holding ``config``.

    ``config`` is a file named ``pyproject.toml``; it is read by
    ``test_graph.read_pyproject``, never by a name imported from it, so the
    reader is the one module object the caller checked. A missing file or table
    is refused."""
    parsed = test_graph.read_pyproject(config.parent)
    tool = parsed.get("tool") if parsed is not None else None
    table = tool.get("test_graph_roster") if isinstance(tool, dict) else None
    if not isinstance(table, dict):
        raise ValueError(f"{config.name}: no [tool.test_graph_roster] table")
    return table


def load_tiers(config: Path = CONFIG) -> list[dict]:
    """Return the tiers in priority order, each with name and patterns."""
    tiers = _table(config).get("tiers")
    if not isinstance(tiers, list) or not tiers:
        raise ValueError(f"{config.name}: 'tiers' must be a non-empty list")
    for i, tier in enumerate(tiers):
        patterns = tier.get("patterns") if isinstance(tier, dict) else None
        if not isinstance(tier, dict) or not isinstance(tier.get("name"), str) \
                or not isinstance(patterns, list) or not patterns \
                or not all(isinstance(p, str) and p for p in patterns):
            raise ValueError(f"{config.name}: tier {i + 1} needs a name and a "
                             "non-empty list of patterns")
    names = [t["name"] for t in tiers]
    if len(set(names)) != len(names):
        raise ValueError(f"{config.name}: duplicate tier name")
    return tiers


def native_test_paths(root: Path, *, tracked_paths=None) -> set[str]:
    """Read native membership from configured scopes and Git, independently of collection."""
    parsed = test_graph.read_pyproject(root) or {}
    tool = parsed.get("tool", {})
    graph = tool.get("test_graph", {}) if isinstance(tool, dict) else {}
    if not isinstance(graph, dict) or not graph.get("plugins"):
        return set()
    config = test_graph.load_config(root / "dev/tools")
    if tracked_paths is None:
        result = test_graph._run_git(root, ["ls-files", "--stage", "-z", "--", "tests"])
        if result.returncode:
            raise ValueError("the tracked native test roster could not be read")
        names = set()
        for entry in result.stdout.split(b"\0"):
            mode, delimiter, path = entry.partition(b"\t")
            fields = mode.split()
            if delimiter and len(fields) == 3 and fields[0] in (b"100644", b"100755") and fields[2] == b"0":
                names.add(path.decode("utf-8"))
        tracked_paths = names
    return {path for path in tracked_paths if path.startswith("tests/") and
            test_graph.test_plugin(path, config) not in (None, "pytest")}


def find_test_files(test_dir: Path = TEST_DIR) -> list[Path]:
    """Discover Python test modules and independently targeted native files.

    pytest collects ``test_*.py`` and ``*_test.py`` in subfolders too, so a
    file the check skipped would be a test with no tier. A ``*_test.py`` name
    matches no ``test_*`` pattern, so the check stops it until one is added."""
    found = set(test_dir.rglob("test_*.py")) | set(test_dir.rglob("*_test.py"))
    found.update(test_dir.parent / path for path in native_test_paths(test_dir.parent))
    return sorted(p for p in found if "__pycache__" not in p.parts)


def classify(files: list[Path], tiers: list[dict]):
    """Return (tier of each file stem, unplaced stems, (tier, pattern) pairs
    that place no file). The first tier with a matching pattern wins.

    A pattern places no file when it matches nothing, or when every file it
    matches is already owned by an earlier tier; either way the configuration
    claims a placement that never happens, so it is reported."""
    owner: dict[str, str] = {}
    placing: set[tuple[str, str]] = set()
    for path in files:
        stem = path.stem
        for tier in tiers:
            hits = [p for p in tier["patterns"] if fnmatch.fnmatchcase(stem, p)]
            if hits:
                owner[stem] = tier["name"]
                placing.update((tier["name"], p) for p in hits)
                break
    unplaced = sorted(p.stem for p in files if p.stem not in owner)
    unused = [(t["name"], p) for t in tiers for p in t["patterns"]
              if (t["name"], p) not in placing]
    return owner, unplaced, unused


def load_hosts(config: Path = CONFIG) -> list[str]:
    """Return the ``system_independent`` patterns; the key is required.

    A file that matches one of them is run on the Mac only at certification.
    Unlisted means system-dependent, so a new test file runs on every host."""
    patterns = _table(config).get("system_independent")
    if not isinstance(patterns, list) \
            or not all(isinstance(p, str) and p for p in patterns):
        raise ValueError(f"{config.name}: needs a 'system_independent' "
                         "list of patterns")
    return patterns


def load_release_excluded(test_dir: Path = TEST_DIR) -> frozenset[str]:
    """Return the test paths in ``RELEASE_EXCLUDED_TESTS``, read as data.

    The list lives in ``security_manifest.py`` beside the tests. It is parsed
    and its literal read, never imported, so reading it runs no code. Each row
    is (test path, subjects, reason); the test path is the first item."""
    manifest = test_dir / "security_manifest.py"
    if not manifest.is_file():
        raise ValueError("refused: the release-excluded list (tests/security_manifest.py) is part of "
                         "Cairn's own tooling and this project has none")
    try:
        tree = ast.parse(manifest.read_text(encoding="utf-8"), filename=manifest.name)
    except (OSError, SyntaxError, ValueError) as exc:
        raise ValueError(f"cannot read RELEASE_EXCLUDED_TESTS from {manifest.name}: "
                         f"{exc}") from None
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            name, value = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            name, value = node.targets[0].id, node.value
        else:
            continue
        if name != "RELEASE_EXCLUDED_TESTS" or value is None:
            continue
        try:
            rows = ast.literal_eval(value)
        except (ValueError, TypeError, SyntaxError):
            rows = None
        if not isinstance(rows, tuple) or not all(
                isinstance(row, tuple) and len(row) == 3 and isinstance(row[0], str)
                for row in rows):
            raise ValueError(f"RELEASE_EXCLUDED_TESTS in {manifest.name} is not a "
                             "tuple of (test path, subjects, reason) rows")
        return frozenset(row[0] for row in rows)
    raise ValueError(f"no RELEASE_EXCLUDED_TESTS found in {manifest.name}")


def _repo_path(path: Path, test_dir: Path) -> str:
    """The repository-relative name the release manifest uses for a test file."""
    return "tests/" + path.relative_to(test_dir).as_posix()


def _files_matching(pattern: str, files: list[Path]) -> list[Path]:
    """The test files one pattern matches, by the matcher the tiers use."""
    owner, _unplaced, _unused = classify(files, [{"name": "hosts",
                                                  "patterns": [pattern]}])
    return [p for p in files if p.stem in owner]


def host_problems(patterns: list[str], files: list[Path], owner: dict[str, str],
                  excluded: frozenset[str], test_dir: Path) -> list[str]:
    """Plain messages for each ``system_independent`` pattern that cannot stand."""
    problems = []
    for pattern in patterns:
        hits = _files_matching(pattern, files)
        if not hits:
            problems.append(f"system_independent pattern {pattern!r} places no "
                            "test file")
            continue
        secure = [p.name for p in hits if owner.get(p.stem) == "security"]
        if secure:
            problems.append(
                f"system_independent pattern {pattern!r} matches "
                f"{', '.join(secure)} in the security tier; hostile-input and "
                "trust tests depend on the system, so remove the pattern")
        listed = [p.name for p in hits if _repo_path(p, test_dir) in excluded]
        if listed:
            problems.append(
                f"system_independent pattern {pattern!r} matches "
                f"{', '.join(listed)}, which RELEASE_EXCLUDED_TESTS already "
                "lists; keep the two lists apart")
    return problems


RELEASE_HOSTS = ("mac", "linux", "windows")


def load_release_only(config: Path = CONFIG) -> list[dict]:
    """Return the ``release_only`` groups; the key is required.

    Each group names its hosts at certification (including the Mac), a
    one-line reason and file-stem patterns. A missing key and a malformed
    group are refused."""
    table = _table(config)
    if "release_only" not in table:
        raise ValueError(f"{config.name}: needs a 'release_only' list of groups")
    raw = table["release_only"]
    if not isinstance(raw, list):
        raise ValueError(f"{config.name}: 'release_only' must be a list of groups")
    groups = []
    for i, group in enumerate(raw, 1):
        where = f"{config.name}: release_only group {i}"
        if not isinstance(group, dict):
            raise ValueError(f"{where} must be an object")
        names = group.get("hosts")
        if (not isinstance(names, list) or not names
                or not all(isinstance(n, str) for n in names)
                or len(set(names)) != len(names)
                or any(n not in RELEASE_HOSTS for n in names)
                or "mac" not in names):
            raise ValueError(f"{where} needs a 'hosts' list drawn from "
                             f"{', '.join(RELEASE_HOSTS)} that includes 'mac' "
                             "(the Mac runs the whole suite)")
        reason = group.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"{where} needs a 'reason' in plain words")
        patterns = group.get("patterns")
        if (not isinstance(patterns, list) or not patterns
                or not all(isinstance(p, str) and p for p in patterns)):
            raise ValueError(f"{where} needs a non-empty list of 'patterns'")
        groups.append({"hosts": tuple(names), "reason": reason,
                       "patterns": patterns})
    return groups


def release_only_files(groups: list[dict], files: list[Path]
                       ) -> tuple[dict[Path, tuple[str, ...]], list[str]]:
    """Map each release-only test file to the hosts that run it.

    The second item names every file that two groups both place: its hosts
    would be ambiguous, so ``check`` refuses it. The first group to place a
    file keeps it."""
    placed: dict[Path, tuple[str, ...]] = {}
    doubled: list[str] = []
    for group in groups:
        mine: set[Path] = set()
        for pattern in group["patterns"]:
            mine.update(_files_matching(pattern, files))
        for path in sorted(mine):
            if path in placed:
                if path.name not in doubled:
                    doubled.append(path.name)
            else:
                placed[path] = group["hosts"]
    return placed, doubled


def release_only_problems(groups: list[dict], files: list[Path],
                          independent: list[str], excluded: frozenset[str],
                          test_dir: Path) -> list[str]:
    """Plain messages for each ``release_only`` fault ``check`` refuses.

    Whether a file really is release machinery is a judgment this cannot make;
    it keeps the lists consistent: every pattern places a file, no file has two
    owners or sits on ``system_independent`` too, and every file of
    ``RELEASE_EXCLUDED_TESTS`` is placed, on the Mac only."""
    problems = []
    for group in groups:
        for pattern in group["patterns"]:
            if not _files_matching(pattern, files):
                problems.append(f"release_only pattern {pattern!r} places no "
                                "test file")
    placed, doubled = release_only_files(groups, files)
    for name in doubled:
        problems.append(f"release_only groups both place {name}; list a file "
                        "in one group only")
    if independent:
        owner, _unplaced, _unused = classify(
            files, [{"name": "system_independent", "patterns": independent}])
        for path in sorted(placed):
            if path.stem in owner:
                problems.append(f"{path.name} is on both release_only and "
                                "system_independent; keep the two lists apart")
    by_path = {_repo_path(p, test_dir): p for p in files}
    for repo_path in sorted(excluded):
        found = by_path.get(repo_path)
        if found is None:
            continue
        if found not in placed:
            problems.append(f"RELEASE_EXCLUDED_TESTS lists {repo_path}, but no "
                            "release_only pattern places it; add it, for the "
                            "Mac only, so the two lists agree")
        elif placed[found] != ("mac",):
            additional = ", ".join(host for host in placed[found] if host != "mac")
            problems.append(f"RELEASE_EXCLUDED_TESTS keeps {repo_path} to the "
                            f"Mac, but release_only lists it for {additional}")
    return problems


def certification_files(files: list[Path], *, host: str = "linux",
                        config: Path = CONFIG, test_dir: Path = TEST_DIR,
                        root: Path = ROOT,
                        tracked_paths: set[str] | frozenset[str] | None = None,
                        require_tracked: bool = False) -> list[str]:
    """Select the independent certification roster from already discovered files.

    Callers doing certification supply the exact candidate pytest paths from
    their independently verified candidate. Requiring them checks both for
    discovered extras and for candidate test files missing from discovery.
    """
    if host not in ("mac", "linux", "windows"):
        raise ValueError(f"unknown certification host {host!r}")
    if not files:
        raise ValueError("certification roster is empty")
    relative = [_repo_path(p, test_dir) for p in files]
    if len(relative) != len(set(relative)):
        raise ValueError("certification roster has duplicate test paths")
    if require_tracked and tracked_paths is None:
        raise ValueError("certification roster requires independently verified tracked paths")
    if require_tracked:
        tracked = set(tracked_paths)
        missing = sorted(tracked - set(relative))
        extra = sorted(set(relative) - tracked)
        if missing or extra:
            parts = []
            if missing:
                parts.append("missing discovered paths: " + ", ".join(missing))
            if extra:
                parts.append("nontracked paths: " + ", ".join(extra))
            raise ValueError("certification roster path mismatch (" + "; ".join(parts) + ")")
        tiers = load_tiers(config)
        owner, unplaced, unused = classify(files, tiers)
        if unplaced or unused:
            raise ValueError("certification roster has invalid tier placement")
        hosts = load_hosts(config)
        excluded = load_release_excluded(test_dir)
        problems = host_problems(hosts, files, owner, excluded, test_dir)
        release = load_release_only(config)
        problems += release_only_problems(
            release, files, hosts, excluded, test_dir)
        if problems:
            raise ValueError("invalid certification roster membership: " + "; ".join(problems))
    else:
        hosts = load_hosts(config)
        excluded = load_release_excluded(test_dir)
        release = load_release_only(config)
    if host == "mac":
        chosen = files
    else:
        independent, _u, _v = classify(
            files, [{"name": "system_independent", "patterns": hosts}])
        release_hosts = release_only_files(release, files)[0]
        chosen = [p for p in files
                  if _repo_path(p, test_dir) not in excluded
                  and p.stem not in independent
                  and p.suffix == ".py"
                  and (release_hosts.get(p) is None
                       or host in release_hosts[p])]
    result = sorted(_repo_path(p, test_dir) for p in chosen)
    if not result:
        raise ValueError("certification roster is empty")
    return result


def files_for_host(root: Path, host: str) -> set[str]:
    """The test paths one host runs at certification, as ``cert-files`` prints them."""
    root = Path(root)
    return set(certification_files(
        find_test_files(root / "tests"), host=host, config=root / "pyproject.toml",
        test_dir=root / "tests", root=root))


def release_only_paths(root: Path) -> set[str]:
    """The release-only test paths, as ``release-only`` prints them with no host."""
    root = Path(root)
    test_dir = root / "tests"
    placed = release_only_files(
        load_release_only(root / "pyproject.toml"), find_test_files(test_dir))[0]
    return {_repo_path(p, test_dir) for p in placed}


def main(argv: list[str] | None = None, *, config: Path = CONFIG,
         test_dir: Path = TEST_DIR, root: Path = ROOT,
         out=sys.stdout, err=sys.stderr) -> int:
    """Promises:

    - Report tier membership and the native certification file rosters.
    - Refuse malformed tier declarations and placements that leave a test or pattern unmatched.
    """
    ap = argparse.ArgumentParser(prog="test_graph_roster", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("check", help="fail on an unplaced file or an unused pattern")
    ls = sub.add_parser("list", help="files and lines per tier")
    ls.add_argument("tier", nargs="?")
    ls.add_argument("--json", action="store_true",
                    help="emit the complete aggregate tier inventory")
    cert = sub.add_parser("cert-files", help="print the test files Linux and "
                          "Windows run at certification")
    cert.add_argument("--host", choices=RELEASE_HOSTS,
                      help="select a host (default: linux); mac selects every test file")
    rel = sub.add_parser("release-only", help="print the test files that exist "
                         "only to protect Cairn's own release cut")
    rel.add_argument("--host", choices=RELEASE_HOSTS,
                     help="keep only the files this host runs at certification")
    args = ap.parse_args(argv)

    try:
        tiers = load_tiers(config)
        hosts = load_hosts(config)
        release = load_release_only(config)
    except ValueError as exc:
        print(f"invalid tier configuration: {exc}", file=err)
        return 2
    files = find_test_files(test_dir)
    owner, unplaced, unused = classify(files, tiers)
    known = [t["name"] for t in tiers]
    if args.verb == "list" and args.json:
        if args.tier:
            print("JSON inventory requires the complete tier list", file=err)
            return 2
        if unplaced or unused:
            print("JSON inventory unavailable: tier placement is invalid", file=err)
            return 2
        by_tier = {name: [p for p in files if owner.get(p.stem) == name]
                   for name in known}
        rows = []
        for tier in tiers:
            name = tier["name"]
            paths = by_tier[name]
            rows.append({
                "name": name,
                "files": len(paths),
                "lines": sum(
                    len(path.read_text(encoding="utf-8", errors="replace").splitlines())
                    for path in paths
                ),
            })
        inventory = {
            "schema": _INVENTORY_SCHEMA,
            "counting_method": _INVENTORY_COUNTING_METHOD,
            "tiers": rows,
            "total": {
                "files": sum(row["files"] for row in rows),
                "lines": sum(row["lines"] for row in rows),
            },
        }
        print(json.dumps(inventory, sort_keys=True), file=out)
        return 0
    if getattr(args, "tier", None) and args.tier not in known:
        print(f"unknown tier {args.tier!r}; tiers are {', '.join(known)}", file=err)
        return 2

    if args.verb == "cert-files":
        try:
            lines = certification_files(
                files, host=args.host or "linux", config=config,
                test_dir=test_dir, root=root)
        except ValueError as exc:
            print(str(exc), file=err)
            return 2
        out.write("".join(f"{line}\n" for line in lines))
        release_hosts = release_only_files(release, files)[0]
        kept_release = sum(1 for p in files
                           if args.host == "windows"
                           and "windows" in release_hosts.get(p, ()))
        host_name = {"mac": "Mac", "linux": "Linux", "windows": "Windows"}[args.host or "linux"]
        print(f"cert-files: {len(lines)} of {len(files)} test files run on {host_name} "
              f"({len(files) - len(lines)} left to the Mac: Cairn-only, "
              "release-only or system-independent)"
              + (f"; release-only files listed for Windows and kept: "
                 f"{kept_release}" if kept_release else ""), file=err)
        return 0

    if args.verb == "release-only":
        placed = release_only_files(release, files)[0]
        chosen = sorted(
            _repo_path(p, test_dir) for p, listed in placed.items()
            if args.host is None or args.host in listed)
        for line in chosen:
            print(line, file=out)
        windows_too = sum(1 for listed in placed.values() if "windows" in listed)
        linux_too = sum(1 for listed in placed.values() if "linux" in listed)
        print(f"release-only: {len(chosen)} of {len(files)} test files"
              + (f" run on {args.host}" if args.host else
                 f" ({len(placed)} run on the Mac, {windows_too} of them also "
                 "on Windows" + (f", {linux_too} on Linux" if linux_too else "") + ")"), file=err)
        return 0

    if args.verb == "check":
        for stem in unplaced:
            suffix = next(path.suffix for path in files if path.stem == stem)
            print(f"UNPLACED {stem}{suffix}: add a pattern for it to {config.name}", file=err)
        for name, pattern in unused:
            print(f"UNUSED   {name}: pattern {pattern!r} places no test file (matches none, or an earlier tier owns them)", file=err)
        try:
            excluded = load_release_excluded(test_dir)
        except ValueError as exc:
            print(str(exc), file=err)
            return 2
        problems = host_problems(hosts, files, owner, excluded, test_dir)
        problems += release_only_problems(release, files, hosts, excluded, test_dir)
        for problem in problems:
            print(f"HOSTS    {problem}", file=err)
        if unplaced or unused or problems:
            return 1
        print(f"ok: {len(files)} test files, each in exactly one of {len(tiers)} tiers", file=out)
        return 0

    by_tier = {name: [p for p in files if owner.get(p.stem) == name] for name in known}
    for name in ([args.tier] if args.tier else known):
        paths = by_tier[name]
        lines = sum(len(p.read_text(encoding="utf-8", errors="replace").splitlines())
                    for p in paths)
        print(f"{name:12} {len(paths):4d} files {lines:8,d} lines", file=out)
    if unplaced:
        print(f"{'unplaced':12} {len(unplaced):4d} files", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
