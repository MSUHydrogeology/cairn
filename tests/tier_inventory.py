#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Assign every test file to exactly one tier, from a per-tier configuration.

The testing-discipline module asks that a test's tier come from where it
lives, never from a label someone remembers to apply. Cairn's ordinary tests
are grouped under ``unit/``, ``contract/``, ``integration/``, and ``security/``;
workflow tests and protected apparatus remain at their approved paths.
``tests/test_tiers.json`` maps file-name patterns to tiers, and discovery stays
recursive; the first tier whose pattern matches a file owns it. ``check`` fails
when a test file matches no tier or a pattern matches no file, so a new test is
placed automatically by its name or stopped until a pattern places it.

  python tests/tier_inventory.py check
  python tests/tier_inventory.py list [TIER]
  python tests/tier_inventory.py list --json
  python tests/tier_inventory.py files TIER    # paths for a scoped pytest run
  python tests/tier_inventory.py cert-files [--host mac|linux|windows] [--write PATH]
  python tests/tier_inventory.py release-only [--host mac|windows]

``files`` only prints paths. A tier larger than the broad-run guard allows
is still refused by that guard outside a certifying run; this tool does not
work around it.

``cert-files`` prints the test files Linux and Windows run at certification:
every test file except the Cairn-only ones in ``RELEASE_EXCLUDED_TESTS``
(``tests/security_manifest.py``, read as data and never imported), the
release-only files without that host and the files the ``system_independent`` list in
``tests/test_tiers.json`` names. A file on none of these lists runs on every
host. A release-only file is one that exists only to protect Cairn's own
release cut; the ``hosts.release_only`` groups in ``tests/test_tiers.json``
name each one with the hosts that run it and a reason. With no ``--host`` the
output uses the Linux selection. Use ``--host windows`` to include release-only
files listed for Windows.
``--host mac`` selects every committed test file, including the Mac-only
security and system-independent files.
``--write PATH`` also saves the lines to a new file at an absolute path, for
``python -m pytest @PATH``; it never replaces a file. ``check`` also refuses a
``system_independent`` pattern that places no file, matches a security-tier file
or matches an excluded file.

``release-only`` prints those files, one path per line, with the counts on
standard error; ``--host`` keeps the files that host runs. ``check`` refuses a
``release_only`` pattern that places no file, a file two groups both place, a
file that ``system_independent`` also lists, a malformed group, and any file of
``RELEASE_EXCLUDED_TESTS`` that no group places or that a group lists for
Linux or Windows, so the two lists cannot drift.

Standard library only; it reads files and writes nothing, except the one new
file ``cert-files --write`` is asked for.
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

CONFIG = ROOT / "tests" / "test_tiers.json"
TEST_DIR = ROOT / "tests"
_INVENTORY_SCHEMA = "cairn-test-inventory/1"
_INVENTORY_COUNTING_METHOD = "recursive-test-files-utf8-replace-splitlines-v1"


def load_tiers(config: Path = CONFIG) -> list[dict]:
    """Return the tiers in priority order, each with name, about and patterns."""
    data = json.loads(config.read_text(encoding="utf-8"))
    tiers = data.get("tiers")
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


def find_test_files(test_dir: Path = TEST_DIR) -> list[Path]:
    """Every file pytest would collect as a test module, at any depth, sorted.

    pytest collects ``test_*.py`` and ``*_test.py`` in subfolders too, so a
    file the check skipped would be a test with no tier. A ``*_test.py`` name
    matches no ``test_*`` pattern, so the check stops it until one is added."""
    found = set(test_dir.rglob("test_*.py")) | set(test_dir.rglob("*_test.py"))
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
    """Return the ``system_independent`` patterns; none when "hosts" is absent.

    A file that matches one of them is run on the Mac only at certification.
    Unlisted means system-dependent, so a new test file runs on every host."""
    hosts = json.loads(config.read_text(encoding="utf-8")).get("hosts")
    if hosts is None:
        return []
    patterns = hosts.get("system_independent") if isinstance(hosts, dict) else None
    if not isinstance(patterns, list) \
            or not all(isinstance(p, str) and p for p in patterns):
        raise ValueError(f"{config.name}: 'hosts' needs a 'system_independent' "
                         "list of patterns")
    return patterns


def load_release_excluded(test_dir: Path = TEST_DIR) -> frozenset[str]:
    """Return the test paths in ``RELEASE_EXCLUDED_TESTS``, read as data.

    The list lives in ``security_manifest.py`` beside the tests. It is parsed
    and its literal read, never imported, so reading it runs no code. Each row
    is (test path, subjects, reason); the test path is the first item."""
    manifest = test_dir / "security_manifest.py"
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


def load_release_only(config: Path = CONFIG) -> list[dict] | None:
    """Return the ``release_only`` groups.

    Returns None when the configuration has no ``release_only`` key, so a
    configuration written before the list existed keeps working. Each group
    names its hosts at certification (including the Mac), a one-line reason
    and file-stem patterns. A malformed group is refused."""
    hosts = json.loads(config.read_text(encoding="utf-8")).get("hosts")
    if not isinstance(hosts, dict) or "release_only" not in hosts:
        return None
    raw = hosts["release_only"]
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
        if release is not None:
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
        release_hosts = release_only_files(release, files)[0] if release is not None else {}
        chosen = [p for p in files
                  if _repo_path(p, test_dir) not in excluded
                  and p.stem not in independent
                  and (release_hosts.get(p) is None
                       or host in release_hosts[p])]
    result = sorted(_repo_path(p, test_dir) for p in chosen)
    if not result:
        raise ValueError("certification roster is empty")
    return result


def main(argv: list[str] | None = None, *, config: Path = CONFIG,
         test_dir: Path = TEST_DIR, root: Path = ROOT,
         out=sys.stdout, err=sys.stderr) -> int:
    """Promises:

    - Report tier membership and the native certification file rosters.
    - Refuse malformed tier declarations and placements that leave a test or pattern unmatched.
    """
    ap = argparse.ArgumentParser(prog="test_tiers", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("check", help="fail on an unplaced file or an unused pattern")
    ls = sub.add_parser("list", help="files and lines per tier")
    ls.add_argument("tier", nargs="?")
    ls.add_argument("--json", action="store_true",
                    help="emit the complete aggregate tier inventory")
    fs = sub.add_parser("files", help="print the paths in one tier")
    fs.add_argument("tier")
    cert = sub.add_parser("cert-files", help="print the test files Linux and "
                          "Windows run at certification")
    cert.add_argument("--host", choices=RELEASE_HOSTS,
                      help="select a host (default: linux); mac selects every test file")
    cert.add_argument("--write", metavar="PATH",
                      help="also save the lines to a new file at this absolute path")
    rel = sub.add_parser("release-only", help="print the test files that exist "
                         "only to protect Cairn's own release cut")
    rel.add_argument("--host", choices=RELEASE_HOSTS,
                     help="keep only the files this host runs at certification")
    args = ap.parse_args(argv)

    try:
        tiers = load_tiers(config)
        hosts = load_hosts(config) if args.verb in ("check", "cert-files") else []
        release = (load_release_only(config)
                   if args.verb in ("check", "cert-files", "release-only")
                   else None)
    except (ValueError, json.JSONDecodeError) as exc:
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
        text = "".join(f"{line}\n" for line in lines)
        if args.write:
            target = Path(args.write)
            if not target.is_absolute():
                print(f"--write needs an absolute path: {args.write}", file=err)
                return 2
            try:
                with open(target, "x", encoding="utf-8", newline="\n") as handle:
                    handle.write(text)
            except FileExistsError:
                print(f"{target} already exists; choose a new path", file=err)
                return 2
            except OSError as exc:
                print(f"cannot write {target}: {exc}", file=err)
                return 2
        out.write(text)
        release_hosts = (release_only_files(release, files)[0]
                         if release is not None else {})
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
        placed = release_only_files(release, files)[0] if release else {}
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
            print(f"UNPLACED {stem}.py: add a pattern for it to {config.name}", file=err)
        for name, pattern in unused:
            print(f"UNUSED   {name}: pattern {pattern!r} places no test file (matches none, or an earlier tier owns them)", file=err)
        problems = []
        if hosts or release is not None:
            try:
                excluded = load_release_excluded(test_dir)
            except ValueError as exc:
                print(str(exc), file=err)
                return 2
            if hosts:
                problems = host_problems(hosts, files, owner, excluded, test_dir)
            if release is not None:
                problems += release_only_problems(
                    release, files, hosts, excluded, test_dir)
        for problem in problems:
            print(f"HOSTS    {problem}", file=err)
        if unplaced or unused or problems:
            return 1
        print(f"ok: {len(files)} test files, each in exactly one of {len(tiers)} tiers", file=out)
        return 0

    by_tier = {name: [p for p in files if owner.get(p.stem) == name] for name in known}
    if args.verb == "files":
        chosen = by_tier[args.tier]
        for p in chosen:
            print(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p, file=out)
        print(f"{len(chosen)} files in tier {args.tier}; a run over many files is "
              "still subject to the broad-run guard", file=err)
        return 0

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
