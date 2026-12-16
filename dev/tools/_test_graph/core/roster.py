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

  python -B dev/tools/test_graph.py roster check
  python -B dev/tools/test_graph.py roster list [TIER]
  python -B dev/tools/test_graph.py roster list --json
  python -B dev/tools/test_graph.py roster release-files [--host mac|linux|windows]
  python -B dev/tools/test_graph.py roster release-only [--host mac|linux|windows]

The ``roster`` verb of ``test_graph.py`` passes these verbs to this module.

``release-files`` prints the test files Linux and Windows run at the release check:
every test file except the
release-only files without that host and the files the ``system_independent`` list in
``[tool.test_graph_roster]`` names. A source declaration can further
restrict the hosts for a file. A release-only file exists only to protect Cairn's own
release cut; the ``release_only`` groups in ``[tool.test_graph_roster]``
name each one with the hosts that run it and a reason. With no ``--host`` the
output uses the Linux selection. Use ``--host windows`` to include release-only
files listed for Windows.
``--host mac`` includes the Mac-only security and system-independent files
and excludes files declared for a different host. ``check`` also refuses a
``system_independent`` pattern that places no file, matches a security-tier file.

``release-only`` prints those files, one path per line, with the counts on
standard error; ``--host`` keeps the files that host runs. ``check`` refuses a
``release_only`` pattern that places no file, a file two groups both place, a
file that ``system_independent`` also lists, a malformed group, and a test under
``tests/release/`` that no ``release_only`` group places. When that folder
exists, ``check`` also refuses release-only tests outside it.

It reads files and writes nothing. It reads ``pyproject.toml`` only through
``config.read_pyproject``, so the table is read by the same code that reads
the graph's own settings.

Promises:
- Refuses a tier that has no patterns, saying so plainly.
- Fails the check on a test file that no pattern places.
- Fails the check on a pattern that an earlier tier shadows.
- Fails the check on a test under ``tests/release/`` with no ``release_only`` group.
- Fails the check on a release-only test outside ``tests/release/`` when the folder exists.
- Refuses a duplicate tier name.
- Refuses a release file list that names untracked paths.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path
from . import config as test_graph_config, paths, trees
from .. import languages
_REPO_ROOT = Path(paths.repo_root_api()["repo_root"]())

ROOT = _REPO_ROOT

CONFIG = ROOT / "pyproject.toml"
TEST_DIR = ROOT / "tests"
_RELEASE_FOLDER = "release"
_INVENTORY_SCHEMA = "cairn-test-inventory/1"
_INVENTORY_COUNTING_METHOD = "recursive-test-files-utf8-replace-splitlines-v1"


def _table(config: Path) -> dict:
    """Return the ``[tool.test_graph_roster]`` table of the folder holding ``config``.

    ``config`` is a file named ``pyproject.toml``; it is read by
    ``config.read_pyproject``, never by a name imported from it, so the
    reader is the one module object the caller checked. A missing file or table
    is refused."""
    parsed = test_graph_config.read_pyproject(config.parent)
    tool = parsed.get("tool") if parsed is not None else None
    table = tool.get("test_graph_roster") if isinstance(tool, dict) else None
    if not isinstance(table, dict):
        raise ValueError(f"{config.name}: no [tool.test_graph_roster] table")
    return table


def release_policy(config: Path = CONFIG) -> dict:
    """Read the committed release skip and must-pass policy.

    An optional ``release_python`` names the ``major.minor`` Python version a release must use.

    Promises:
    - Refuse malformed or duplicate policy entries.
    - Return a canonical digest covering all policy entries; an absent ``release_python`` leaves the digest as it was.
    """
    table = _table(config)
    tiers = table.get('no_skip_tiers', [])
    must = table.get('must_pass', {host: [] for host in ('mac', 'linux', 'windows')})
    rows = table.get('approved_skips', [])
    def strings(items):
        return isinstance(items, list) and all(isinstance(x, str) and x for x in items) and len(set(items)) == len(items)
    if not strings(tiers) or not isinstance(must, dict) or set(must) != {'mac', 'linux', 'windows'}:
        raise ValueError('the release policy has invalid tiers or hosts')
    if not set(tiers) <= {item['name'] for item in load_tiers(config)}:
        raise ValueError('the release policy names an unknown tier')
    if any(not strings(paths) or any(not p.startswith('tests/') or '..' in p.split('/') or '\\' in p for p in paths)
           for paths in must.values()):
        raise ValueError('the release policy has invalid must-pass paths')
    if not isinstance(rows, list):
        raise ValueError('the release policy has invalid approved skips')
    normalized = []
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {'host', 'node', 'reason', 'predicates'}
                or row['host'] not in must or not isinstance(row['node'], str) or '::' not in row['node']
                or not row['node'].startswith('tests/') or not isinstance(row['reason'], str) or not row['reason']
                or not strings(row['predicates']) or not row['predicates']):
            raise ValueError('the release policy has an invalid approved skip')
        normalized.append({'host': row['host'], 'node': row['node'], 'reason': row['reason'],
                           'predicates': list(row['predicates'])})
    normalized.sort(key=lambda row: (row['host'], row['node'], row['reason'], row['predicates']))
    if len({(r['host'], r['node'], r['reason']) for r in normalized}) != len(normalized):
        raise ValueError('the release policy repeats an approved skip')
    policy = {'no_skip_tiers': sorted(tiers), 'must_pass': {h: sorted(p) for h, p in sorted(must.items())},
              'approved_skips': normalized}
    if 'release_python' in table:
        version = table['release_python']
        if not isinstance(version, str) or not re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}', version):
            raise ValueError('the release policy has an invalid release_python (use "major.minor")')
        policy['release_python'] = version
    policy['digest'] = hashlib.sha256(json.dumps(policy, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return policy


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
    """Read native membership from configured scopes and Git, independently of collection.

    Promises:
    - Return configured test paths of the languages that name their test files by suffix from the supplied tracked paths or Git index.
    - Refuse an unreadable Git index when no tracked paths were supplied.
    """
    plugins = _graph_plugins(root)
    if all((rule := languages.test_files(name)) is not None and rule.name_test is not None for name in plugins):
        return set()
    config = test_graph_config.load_config(root / "dev/tools")
    if tracked_paths is None:
        git = trees.git_reader()
        result = git.run_git(str(root), ("ls-files", "-z", "-s", "--", "tests"),
                             timeout=60.0, output_limit=git.HISTORY_MAX_BYTES)
        if not result.ok:
            raise ValueError("the tracked native test roster could not be read")
        names = set()
        for entry in result.stdout.split(b"\0"):
            mode, delimiter, path = entry.partition(b"\t")
            fields = mode.split()
            if delimiter and len(fields) == 3 and fields[0] in (b"100644", b"100755") and fields[2] == b"0":
                names.add(path.decode("utf-8"))
        tracked_paths = names
    return {path for path in tracked_paths if path.startswith("tests/")
            and (name := paths.test_plugin(path, config)) is not None and languages.test_files(name).name_test is None}


def _graph_plugins(root):
    """Return the language entries of the ``[tool.test_graph]`` table in ``root``'s ``pyproject.toml``, or ``{}``."""
    parsed = test_graph_config.read_pyproject(root) or {}
    tool = parsed.get("tool", {})
    graph = tool.get("test_graph") if isinstance(tool, dict) else None
    plugins = graph.get("plugins") if isinstance(graph, dict) else None
    return plugins if isinstance(plugins, dict) else {}


def _enabled_rules(root):
    """Return the test-file rules of the languages the ``pyproject.toml`` in ``root`` enables, or refuse.

    Raises ``ValueError`` when the file has no ``[tool.test_graph]`` table or the table enables no registered language.
    """
    rules = [rule for name in _graph_plugins(root) if (rule := languages.test_files(name)) is not None]
    if not rules:
        raise ValueError("pyproject.toml has no [tool.test_graph] table that enables a language")
    return rules


def find_test_files(test_dir: Path = TEST_DIR) -> list[Path]:
    """Discover the test modules of each enabled language that has its own name rule, and independently targeted native files.

    A language's name rule matches files in subfolders too, so a file the
    check skipped would be a test with no tier. A name that no tier pattern
    matches stops the check until one is added.

    Promises:
    - Return the files under ``test_dir`` that an enabled language's own name rule names, and the tracked test files of
      the enabled languages that name theirs by suffix.
    - Refuse with ``ValueError`` when the ``pyproject.toml`` beside ``test_dir`` has no ``[tool.test_graph]`` table or
      enables no language.
    """
    named = [rule.test_name for rule in _enabled_rules(test_dir.parent) if rule.name_test is not None]
    found = {path for path in test_dir.rglob("*") if path.is_file() and any(test(path.name) for test in named)}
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

    A file that matches one of them is run on the Mac only at the release check.
    Unlisted means system-dependent, so a new test file runs on every host."""
    patterns = _table(config).get("system_independent")
    if not isinstance(patterns, list) \
            or not all(isinstance(p, str) and p for p in patterns):
        raise ValueError(f"{config.name}: needs a 'system_independent' "
                         "list of patterns")
    return patterns


def _repo_path(path: Path, test_dir: Path) -> str:
    """The repository-relative name the release manifest uses for a test file."""
    return "tests/" + path.relative_to(test_dir).as_posix()


def _files_matching(pattern: str, files: list[Path]) -> list[Path]:
    """The test files one pattern matches, by the matcher the tiers use."""
    owner, _unplaced, _unused = classify(files, [{"name": "hosts",
                                                  "patterns": [pattern]}])
    return [p for p in files if p.stem in owner]


def host_problems(patterns: list[str], files: list[Path], owner: dict[str, str]) -> list[str]:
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
    return problems


RELEASE_HOSTS = ("mac", "linux", "windows")


def load_release_only(config: Path = CONFIG) -> list[dict]:
    """Return the ``release_only`` groups; the key is required.

    Each group names its hosts at the release check (including the Mac), a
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
                          independent: list[str], *, test_dir: Path = TEST_DIR) -> list[str]:
    """Plain messages for each ``release_only`` fault ``check`` refuses.

    Whether a file really is release machinery is a judgment this cannot make;
    it keeps the lists consistent: every pattern places a file, no file has two
    owners or sits on ``system_independent`` too, and every test under
    ``tests/release/`` has a group. When that folder exists, every test
    in a release-only group lives inside it."""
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
    release_folder = test_dir / _RELEASE_FOLDER
    uses_release_folder = release_folder.is_dir()
    for path in files:
        in_release_folder = path.is_relative_to(release_folder)
        if in_release_folder and path not in placed:
            problems.append(f"{_repo_path(path, test_dir)} needs a release_only group")
        elif uses_release_folder and path in placed and not in_release_folder:
            problems.append(f"{_repo_path(path, test_dir)} is listed in release_only; "
                            "move it under tests/release/")
    if independent:
        owner, _unplaced, _unused = classify(
            files, [{"name": "system_independent", "patterns": independent}])
        for path in sorted(placed):
            if path.stem in owner:
                problems.append(f"{path.name} is on both release_only and "
                                "system_independent; keep the two lists apart")
    return problems


def release_files(files: list[Path], *, host: str = "linux",
                        config: Path = CONFIG, test_dir: Path = TEST_DIR,
                        root: Path = ROOT,
                        tracked_paths: set[str] | frozenset[str] | None = None,
                        require_tracked: bool = False) -> list[str]:
    """Select the independent release roster from already discovered files.

    Callers running the release check supply the exact candidate test paths from
    their independently verified candidate. Requiring them checks both for
    discovered extras and for candidate test files missing from discovery.
    """
    if host not in ("mac", "linux", "windows"):
        raise ValueError(f"unknown release host {host!r}")
    if not files:
        raise ValueError("release roster is empty")
    relative = [_repo_path(p, test_dir) for p in files]
    if len(relative) != len(set(relative)):
        raise ValueError("release roster has duplicate test paths")
    if require_tracked and tracked_paths is None:
        raise ValueError("release roster requires independently verified tracked paths")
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
            raise ValueError("release roster path mismatch (" + "; ".join(parts) + ")")
        tiers = load_tiers(config)
        owner, unplaced, unused = classify(files, tiers)
        if unplaced or unused:
            raise ValueError("release roster has invalid tier placement")
        hosts = load_hosts(config)
        problems = host_problems(hosts, files, owner)
        release = load_release_only(config)
        problems += release_only_problems(release, files, hosts, test_dir=test_dir)
        if problems:
            raise ValueError("invalid release roster membership: " + "; ".join(problems))
    else:
        hosts = load_hosts(config)
        release = load_release_only(config)
    if host == "mac":
        chosen = files
    else:
        independent, _u, _v = classify(
            files, [{"name": "system_independent", "patterns": hosts}])
        release_hosts = release_only_files(release, files)[0]
        chosen = [p for p in files
                  if p.stem not in independent
                  and (release_hosts.get(p) is None
                       or host in release_hosts[p])]
    result = sorted(_repo_path(p, test_dir) for p in chosen)
    if not result:
        raise ValueError("release roster is empty")
    return result


def files_for_host(root: Path, host: str) -> set[str]:
    """Select candidates from the project roster before reading source declarations.

    Promises:
    - Return the test paths assigned to the requested host by the roster.
      Each command then applies host declarations from the sources it checks.
    - Refuse unknown hosts and invalid roster settings.
    """
    root = Path(root)
    return set(release_files(
        find_test_files(root / "tests"), host=host, config=root / "pyproject.toml",
        test_dir=root / "tests", root=root))


def _declared_hosts(root, files, host, chosen):
    """Apply source declarations to a roster, validating all discovered test files."""
    from . import facts, release
    files_api = paths.file_service()
    graph_config = {'root': None, 'plugins': _graph_plugins(root)}
    marks = {}
    for path in files:
        relative = _repo_path(path, root / 'tests')
        hook = getattr(languages.reader_for(relative), 'file_marks', None)
        if hook is not None:
            try:
                raw = files_api.read_regular_bytes(path, facts.SIZE_LIMIT_BYTES, root=root)
            except (OSError, files_api.FileError) as exc:
                raise ValueError(f'cannot read test host declarations in {relative}') from exc
            marks.update(hook(relative, raw, config=graph_config)['marks'])
    return sorted(release.platform_files(chosen, marks, host))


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

    - Report tier membership and the native release file rosters.
    - Refuse malformed tier declarations and placements that leave a test or pattern unmatched.
    """
    ap = argparse.ArgumentParser(prog="test_graph_roster", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="verb", required=True)
    sub.add_parser("check", help="fail on an unplaced file or an unused pattern")
    ls = sub.add_parser("list", help="files and lines per tier")
    ls.add_argument("tier", nargs="?")
    ls.add_argument("--json", action="store_true",
                    help="emit the complete aggregate tier inventory")
    cert = sub.add_parser("release-files", help="print the test files Linux and "
                          "Windows run at the release check")
    cert.add_argument("--host", choices=RELEASE_HOSTS,
                      help="select a host (default: linux), respecting file declarations")
    rel = sub.add_parser("release-only", help="print the test files that exist "
                         "only to protect Cairn's own release cut")
    rel.add_argument("--host", choices=RELEASE_HOSTS,
                     help="keep only the files this host runs at the release check")
    args = ap.parse_args(argv)

    try:
        tiers = load_tiers(config)
        hosts = load_hosts(config)
        release = load_release_only(config)
    except ValueError as exc:
        print(f"invalid tier configuration: {exc}", file=err)
        return 2
    try:
        files = find_test_files(test_dir)
    except ValueError as exc:
        print(f"refused: {exc}", file=err)
        return 2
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

    if args.verb == "release-files":
        try:
            lines = release_files(
                files, host=args.host or "linux", config=config,
                test_dir=test_dir, root=root)
            lines = _declared_hosts(test_dir.parent, files, args.host or 'linux', lines)
        except ValueError as exc:
            print(str(exc), file=err)
            return 2
        out.write("".join(f"{line}\n" for line in lines))
        release_hosts = release_only_files(release, files)[0]
        kept_release = sum(1 for p in files
                           if args.host == "windows"
                           and "windows" in release_hosts.get(p, ()))
        host_name = {"mac": "Mac", "linux": "Linux", "windows": "Windows"}[args.host or "linux"]
        print(f"release-files: {len(lines)} of {len(files)} test files run on {host_name} "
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
        if args.host is not None:
            try:
                chosen = _declared_hosts(test_dir.parent, files, args.host, chosen)
            except ValueError as exc:
                print(str(exc), file=err)
                return 2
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
        problems = host_problems(hosts, files, owner)
        problems += release_only_problems(release, files, hosts, test_dir=test_dir)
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

