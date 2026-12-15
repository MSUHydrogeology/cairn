"""CLI contracts for the prose report and exact replacer.

Guards:
- templates/modules/team-gated/prose.py
- templates/modules/team-gated/_prose/diff.py
- templates/modules/team-gated/_prose/replace.py
- templates/skills/_lib/_bounded/files/__init__.py::open_regular
- templates/skills/_lib/_bounded/files/__init__.py::write_replacing
- dev/tools/_git_read/**

Whole-file guard reasons:
templates/modules/team-gated/prose.py — program
templates/modules/team-gated/_prose/diff.py — program
templates/modules/team-gated/_prose/replace.py — program
dev/tools/_git_read/** — computed-load
"""
from __future__ import annotations

import hashlib
import runpy
import json
import os
import re
import shutil
import subprocess
import sys
import time
import types
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
TEMPLATE = ROOT / "templates" / "modules" / "team-gated"
GIT_HELPER = ROOT / "dev" / "tools" / "_git_read"
ROOT_HELPER = ROOT / "dev" / "tools" / "tool_startup.py"
GIT_SHA = {f"dev/tools/_git_read/{part.name}": hashlib.sha256(part.read_bytes()).hexdigest()
           for part in sorted(GIT_HELPER.glob("*.py"))}


def _git(path: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=path, check=True,
                          stdout=subprocess.PIPE, text=True).stdout.strip()


def _repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "--initial-branch=main")
    _git(repo, "config", "user.email", "cairn-test@example.invalid")
    _git(repo, "config", "user.name", "Cairn test")
    scripts = repo / "dev" / "tools"
    scripts.mkdir(parents=True)
    shutil.copyfile(TEMPLATE / "prose.py", scripts / "prose.py")
    (scripts / "_prose").mkdir()
    for name in ("__init__.py", "diff.py", "replace.py"):
        shutil.copyfile(TEMPLATE / "_prose" / name, scripts / "_prose" / name)
    (repo / "dev" / ".cairn").mkdir(parents=True)
    shutil.copyfile(TEMPLATE / "prose_roots.txt", repo / "dev" / ".cairn" / "prose_roots.txt")
    source_tools = repo / "templates" / "modules" / "team-gated"
    source_tools.mkdir(parents=True)
    shutil.copyfile(scripts / "prose.py", source_tools / "prose.py")
    shutil.copytree(scripts / "_prose", source_tools / "_prose")
    source_helper = repo / "templates" / "skills" / "_lib"
    source_helper.mkdir(parents=True)
    for folder in (source_helper, scripts):
        shutil.copytree(GIT_HELPER.parent / "_bounded", folder / "_bounded", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(GIT_HELPER, folder / "_git_read", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT_HELPER, source_helper / "tool_startup.py")
    shutil.copyfile(ROOT_HELPER, scripts / "tool_startup.py")
    for folder in (source_helper, scripts):
        shutil.copytree(ROOT / "dev" / "tools" / "_session", folder / "_session",
                        ignore=shutil.ignore_patterns("__pycache__"))
    (repo / "dev" / ".cairn" / "content_scan_roots.txt").write_text(
        "# content-scan-roots v1\n!AGENTS.md\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text(
        "Keep every tool output bounded. This protects the user.\n", encoding="utf-8")
    (repo / "dev" / ".cairn" / "cairn-lock.yml").write_text(
        "# generated fixture\n" + json.dumps({"files": [
            *({"dst": dst, "verbatim": True, "hash": "sha256:" + sha} for dst, sha in GIT_SHA.items()),
            {"dst": "dev/tools/_prose/diff.py", "verbatim": True,
             "hash": "sha256:" + hashlib.sha256((scripts / "_prose/diff.py").read_bytes()).hexdigest()},
        ]}), encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "fixture base")
    return repo, _git(repo, "rev-parse", "HEAD")


def _run(repo: Path, command: str, *args: str, timeout: float = 20,
         folder: str = "dev/tools") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(repo / folder / "prose.py"), command, *args],
                          cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True, timeout=timeout)


def _tool_folder(repo: Path, layout: str) -> Path:
    return repo / ("templates/modules/team-gated" if layout == "source" else "dev/tools")


def _run_layout(repo: Path, command: str, layout: str, *args: str) -> subprocess.CompletedProcess:
    return _run(repo, command, *args, folder=str(_tool_folder(repo, layout)))


def _run_stdin(repo: Path, *args: str, input_text: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(repo / "dev/tools/prose.py"), "replace", *args],
                          cwd=repo, input=input_text, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True, timeout=20)


def _replace_report_lock_hash(repo: Path, digest: str) -> None:
    lock_path = repo / "dev" / ".cairn" / "cairn-lock.yml"
    lock = json.loads(lock_path.read_text(encoding="utf-8").split("\n", 1)[1])
    matches = [row for row in lock["files"] if row.get("dst") == "dev/tools/_prose/diff.py"]
    assert len(matches) == 1
    matches[0]["hash"] = "sha256:" + digest.removeprefix("sha256:")
    lock_path.write_text("# fixture\n" + json.dumps(lock), encoding="utf-8")


def test_report_cli_uses_committed_base_roots_and_shows_rule_change(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    (repo / "AGENTS.md").write_text("Keep every tool output available.\n", encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "change rule")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert "CHANGED AGENTS.md" in result.stdout
    assert "bounded" in result.stdout and "available" in result.stdout


@pytest.mark.parametrize("layout", ["installed", "source"])
def test_report_cli_marks_a_heading_move_by_unit_position(
        tmp_path: Path, layout: str) -> None:
    repo, _initial = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = "## Anchor\n## Moving heading\n## Middle\n## End\n"
    after = "## Anchor\n## Middle\n## End\n## Moving heading\n"
    target.write_text(before, encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "heading move base")
    base = _git(repo, "rev-parse", "HEAD")
    target.write_text(after, encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "move heading")

    result = _run_layout(repo, "diff", layout, base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert "INCOMPLETE" not in result.stdout
    removed = re.search(
        r"REMOVED AGENTS\.md \[heading\] \[before unit (\d+)\]: (.+)",
        result.stdout,
    )
    added = re.search(
        r"ADDED AGENTS\.md \[heading\] \[after unit (\d+)\]: (.+)",
        result.stdout,
    )
    assert removed and added, result.stdout
    assert removed.group(2) == added.group(2) == "## Moving heading"
    assert removed.group(1) != added.group(1)


@pytest.mark.parametrize("layout", ["installed", "source"])
def test_replacer_report_marks_a_list_item_swap_by_unit_position(
        tmp_path: Path, layout: str) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = (
        "## Anchor\n- alpha requirement kept\n- beta requirement checked\n"
        "## End\n"
    )
    after = (
        "## Anchor\n- beta requirement checked\n- alpha requirement kept\n"
        "## End\n"
    )
    target.write_text(before, encoding="utf-8")
    old, new = tmp_path / "old.txt", tmp_path / "new.txt"
    old.write_text("- alpha requirement kept\n- beta requirement checked\n",
                   encoding="utf-8")
    new.write_text("- beta requirement checked\n- alpha requirement kept\n",
                   encoding="utf-8")

    result = _run_layout(
        repo, "replace", layout, "AGENTS.md", "--old-file", str(old),
        "--new-file", str(new),
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert "INCOMPLETE" not in result.stdout
    assert target.read_text(encoding="utf-8") == after
    removed = re.search(
        r"REMOVED AGENTS\.md \[list\] \[before unit (\d+)\]: (.+)",
        result.stdout,
    )
    added = re.search(
        r"ADDED AGENTS\.md \[list\] \[after unit (\d+)\]: (.+)",
        result.stdout,
    )
    assert removed and added, result.stdout
    assert removed.group(2) == added.group(2) == "- beta requirement checked"
    assert removed.group(1) != added.group(1)


def test_report_uses_base_roots_and_places_list_notice_first(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    manifest = repo / "dev" / ".cairn" / "prose_roots.txt"
    manifest.write_text("# prose-roots v1\nnew.md\n", encoding="utf-8")
    (repo / "new.md").write_text("Newly listed prose must not enter this base report.\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("Keep every tool output available.\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "new.md", "AGENTS.md")
    _git(repo, "commit", "-m", "change roots and rule")

    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0].startswith("NOTICE first: dev/.cairn/prose_roots.txt")
    assert "CHANGED AGENTS.md" in result.stdout
    assert "new.md" not in result.stdout


def test_report_places_tool_policy_notice_first(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    tool = repo / "dev/tools/_prose/diff.py"
    tool.write_text(tool.read_text(encoding="utf-8") + "\n# harmless tool policy change\n", encoding="utf-8")
    _git(repo, "add", "dev/tools/_prose/diff.py"); _git(repo, "commit", "-m", "change report tool")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines()[0].startswith("NOTICE first: dev/tools/_prose/diff.py")


def test_report_refuses_a_negated_prose_root_in_base_manifest(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    manifest = repo / "dev" / ".cairn" / "prose_roots.txt"
    manifest.write_text("# prose-roots v1\n!AGENTS.md\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt"); _git(repo, "commit", "-m", "invalid prose roots")
    result = _run(repo, "diff", "HEAD", "HEAD")
    assert result.returncode == 2
    assert result.stdout == ""
    manifest.write_text("# prose-roots v1\nAGENTS.md\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt")
    _git(repo, "commit", "-m", "restore the ordinary root")
    assert _run(repo, "diff", "HEAD", "HEAD").returncode == 0


@pytest.mark.parametrize("manifest", [
    "", "# wrong sentinel\n", "../outside\n", "/absolute\n", "-option\n",
])
def test_report_refuses_malformed_prose_root_manifests(tmp_path: Path, manifest: str) -> None:
    repo, _base = _repo(tmp_path)
    path = repo / "dev" / ".cairn" / "prose_roots.txt"
    path.write_text(manifest, encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt"); _git(repo, "commit", "-m", "malformed roots")
    result = _run(repo, "diff", "HEAD", "HEAD")
    assert result.returncode == 2
    assert "INCOMPLETE" in result.stderr


def test_report_refuses_a_missing_base_prose_roots_list(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    (repo / "dev" / ".cairn" / "prose_roots.txt").unlink()
    _git(repo, "add", "-u", "dev/.cairn/prose_roots.txt"); _git(repo, "commit", "-m", "remove roots list")
    result = _run(repo, "diff", "HEAD", "HEAD")
    assert result.returncode == 2
    assert "dev/.cairn/prose_roots.txt" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("old_place", ["dev/tools", "scripts"])
def test_report_reads_a_tree_from_before_the_manifests_moved(tmp_path: Path, old_place: str) -> None:
    repo, _base = _repo(tmp_path)
    for name in ("prose_roots.txt", "content_scan_roots.txt"):
        old = repo / old_place / name
        old.parent.mkdir(parents=True, exist_ok=True)
        (repo / "dev" / ".cairn" / name).rename(old)
    _git(repo, "add", "-A"); _git(repo, "commit", "-m", "tree before the move")
    before_move = _git(repo, "rev-parse", "HEAD")
    for name in ("prose_roots.txt", "content_scan_roots.txt"):
        (repo / "dev" / ".cairn").mkdir(parents=True, exist_ok=True)
        (repo / old_place / name).rename(repo / "dev" / ".cairn" / name)
    (repo / "AGENTS.md").write_text("Keep every tool output available.\n", encoding="utf-8")
    _git(repo, "add", "-A"); _git(repo, "commit", "-m", "move the manifests")
    result = _run(repo, "diff", before_move, "HEAD")
    assert result.returncode == 0, result.stderr
    notices, change, _ = result.stdout.partition("CHANGED AGENTS.md")
    assert change
    for name in ("prose_roots.txt", "content_scan_roots.txt"):
        assert any(line.startswith("NOTICE ") and f"{old_place}/{name}" in line
                   for line in notices.splitlines())


def test_report_uses_explicit_default_branch_and_refuses_missing_metadata(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    _git(repo, "branch", "stable-base", base)
    (repo / "AGENTS.md").write_text("Keep all tool output bounded. This protects the user.\n", encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "change from default branch")
    explicit = _run(repo, "diff", "--default-branch", "stable-base")
    assert explicit.returncode == 0, explicit.stderr
    assert "CHANGED AGENTS.md" in explicit.stdout

    missing = _run(repo, "diff")
    assert missing.returncode == 2
    assert "--default-branch" in missing.stderr
    assert missing.stdout == ""


def test_report_refuses_an_ambiguous_merge_base(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    _git(repo, "checkout", "-b", "left")
    (repo / "AGENTS.md").write_text("Keep all output bounded. This protects the user.\n", encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "left change")
    left_commit = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-b", "right", base)
    (repo / "rule.txt").write_text("Another branch adds a separate prose file.\n", encoding="utf-8")
    _git(repo, "add", "rule.txt"); _git(repo, "commit", "-m", "right change")
    right_commit = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-b", "left-merge", left_commit)
    _git(repo, "merge", "--no-ff", "right", "-m", "left merges right")
    _git(repo, "checkout", "-b", "right-merge", right_commit)
    _git(repo, "merge", "--no-ff", left_commit, "-m", "right merges left")

    # Independent merge commits from the original tips have two best common ancestors.
    _git(repo, "checkout", "left-merge")
    result = _run(repo, "diff", "--default-branch", "right-merge")
    assert result.returncode == 2
    assert set(_git(repo, "merge-base", "--all", "left-merge", "right-merge").splitlines()) == {
        left_commit, right_commit}
    assert result.stdout == ""


def test_report_escapes_hidden_characters_in_repository_paths(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules\n", encoding="utf-8")
    rules = repo / "rules"
    rules.mkdir()
    path = rules / f"rule{chr(0x202E)}.md"
    path.write_text("Keep the original wording.\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules"); _git(repo, "commit", "-m", "add hidden-name prose")
    base = _git(repo, "rev-parse", "HEAD")
    path.write_text("Keep the changed wording.\n", encoding="utf-8")
    _git(repo, "add", "rules"); _git(repo, "commit", "-m", "change hidden-name prose")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert "rule\\u202e.md" in result.stdout
    assert chr(0x202E) not in result.stdout


def test_report_refuses_an_oversized_base_manifest(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    manifest = repo / "dev" / ".cairn" / "prose_roots.txt"
    manifest.write_text("# prose-roots v1\n" + "x" * (64 * 1024), encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt"); _git(repo, "commit", "-m", "oversized roots")
    result = _run(repo, "diff", "HEAD", "HEAD")
    assert result.returncode == 2
    assert "INCOMPLETE" in result.stderr


def test_report_refuses_an_oversized_changed_file(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules/large.md\n", encoding="utf-8")
    target = repo / "rules" / "large.md"
    target.parent.mkdir()
    target.write_text("small\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules"); _git(repo, "commit", "-m", "small tracked file")
    base = _git(repo, "rev-parse", "HEAD")
    target.write_text("x" * (8 * 1024 * 1024 + 1), encoding="utf-8")
    _git(repo, "add", "rules/large.md"); _git(repo, "commit", "-m", "oversized prose")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 2
    assert "INCOMPLETE" in (result.stdout + result.stderr)


def test_report_enforces_aggregate_read_cap(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules\n", encoding="utf-8")
    rules = repo / "rules"
    rules.mkdir()
    (rules / "a.md").write_text("old rule a\n", encoding="utf-8")
    (rules / "b.md").write_text("old rule b\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules"); _git(repo, "commit", "-m", "aggregate fixtures")
    base = _git(repo, "rev-parse", "HEAD")
    (rules / "a.md").write_text("new rule a\n", encoding="utf-8")
    (rules / "b.md").write_text("new rule b\n", encoding="utf-8")
    _git(repo, "add", "rules"); _git(repo, "commit", "-m", "change aggregate fixtures")
    script = repo / "dev/tools/_prose/diff.py"
    source = script.read_text(encoding="utf-8")
    assert source.count("_TOTAL_CAP = 128 * 1024 * 1024") == 1
    script.write_text(source.replace("_TOTAL_CAP = 128 * 1024 * 1024", "_TOTAL_CAP = 24"), encoding="utf-8")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 2
    assert result.stdout == ""
    combined_size = sum((rules / path).stat().st_size * 2 for path in ("a.md", "b.md"))
    script.write_text(source.replace("_TOTAL_CAP = 128 * 1024 * 1024",
                                     f"_TOTAL_CAP = {combined_size}"), encoding="utf-8")
    within = _run(repo, "diff", base, "HEAD")
    assert within.returncode == 0, within.stderr
    assert all(f"CHANGED rules/{path}" in within.stdout for path in ("a.md", "b.md"))


def test_report_marks_raw_evidence_missing_when_output_cap_is_reached(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules.yml\n", encoding="utf-8")
    target = repo / "rules.yml"
    target.write_text("x" * 4000, encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules.yml"); _git(repo, "commit", "-m", "raw output fixture")
    base = _git(repo, "rev-parse", "HEAD")
    target.write_text("y" * 4000, encoding="utf-8")
    script = repo / "dev/tools/_prose/diff.py"
    source = script.read_text(encoding="utf-8")
    assert source.count("_OUT_CAP = 8 * 1024 * 1024") == 1
    script.write_text(source.replace("_OUT_CAP = 8 * 1024 * 1024", "_OUT_CAP = 1024"), encoding="utf-8")
    _git(repo, "add", "rules.yml", "dev/tools/_prose/diff.py"); _git(repo, "commit", "-m", "exceed rendered cap")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 2
    assert "RAW EVIDENCE INCOMPLETE" in result.stdout


def test_report_shows_bounded_raw_evidence_for_yaml_svg_and_python_gaps(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules.yml\nasset.svg\nchecks.py\n", encoding="utf-8")
    # newline="\n": the report quotes raw bytes, so text-mode CRLF on Windows would show.
    (repo / "rules.yml").write_text("checks:\n  allowed: true\n", encoding="utf-8", newline="\n")
    (repo / "asset.svg").write_text("<svg><title>Old rule</title></svg>\n", encoding="utf-8", newline="\n")
    (repo / "checks.py").write_text(
        '# Never remove this guard.\nSHORT = "Never push."\n', encoding="utf-8", newline="\n")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules.yml", "asset.svg", "checks.py")
    _git(repo, "commit", "-m", "add raw evidence fixtures")
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "rules.yml").write_text(
        "checks:\n  allowed: true\n  forbidden: true" + chr(0x202E) + "\n",
        encoding="utf-8", newline="\n")
    (repo / "asset.svg").write_text("<svg><title></title></svg>\n", encoding="utf-8", newline="\n")
    (repo / "checks.py").write_text(
        '# Guard is removed.\nSHORT = "Always push."\n', encoding="utf-8", newline="\n")
    _git(repo, "add", "rules.yml", "asset.svg", "checks.py")
    _git(repo, "commit", "-m", "change raw evidence fixtures")

    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert any(line.startswith("NOT COMPARED rules.yml:") and "'.yml'" in line
               for line in result.stdout.splitlines())
    assert 'RAW ADDED rules.yml [before lines 3, after lines 3]' in result.stdout
    assert 'after="  forbidden: true\\u202e\\n"' in result.stdout
    assert any(line.startswith("NOT COMPARED asset.svg:") and "'.svg'" in line
               for line in result.stdout.splitlines())
    assert 'RAW REMOVED asset.svg [before lines 1, after lines 1]' in result.stdout
    assert 'before="Old rule" ; after=""' in result.stdout
    assert 'RAW CHANGED checks.py [before lines 1-2, after lines 1-2]' in result.stdout
    assert "Guard is removed." in result.stdout
    assert re.search(r"^GAPS checks\.py: 2\b", result.stdout, re.M)


def test_report_marks_raw_span_cap_and_invalid_utf8_incomplete(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nlarge.yml\ninvalid.svg\n", encoding="utf-8")
    (repo / "large.yml").write_text("x" * 65537, encoding="utf-8")
    (repo / "invalid.svg").write_bytes(b"<svg>valid</svg>\n")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "large.yml", "invalid.svg")
    _git(repo, "commit", "-m", "add incomplete raw fixtures")
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "large.yml").write_text("y" * 65537, encoding="utf-8")
    (repo / "invalid.svg").write_bytes(b"<svg>\xff</svg>\n")
    _git(repo, "add", "large.yml", "invalid.svg"); _git(repo, "commit", "-m", "break raw evidence")

    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 2, result.stderr
    prefix = "RAW EVIDENCE INCOMPLETE "
    incomplete = {line.removeprefix(prefix).split(":", 1)[0]
                  for line in result.stdout.splitlines() if line.startswith(prefix)}
    assert incomplete == {"large.yml", "invalid.svg"}
    assert (repo / "large.yml").stat().st_size == 64 * 1024 + 1
    with pytest.raises(UnicodeDecodeError):
        (repo / "invalid.svg").read_text(encoding="utf-8")


@pytest.mark.parametrize(("name", "before", "after", "expected"), [
    ("rules.md", b"A useful starting rule.\n", b"A changed starting rule.\xff\n", "invalid-utf8"),
    ("check.py", b"VALUE = 'One useful constant with enough words here.'\n",
     b"def broken(:\n", "parse"),
    ("rules.md", b"A useful starting rule.\n", b"", "linked"),
    ("rules.md", b"A useful starting rule.\n",
     b"INCOMPLETE is ordinary prose and RAW EVIDENCE INCOMPLETE is too.\n", "status-like"),
    ("rules/ordinary\u2028INCOMPLETE forged.md", b"A useful starting rule.\n",
     b"A changed starting rule.\n", "unicode-separator"),
])
def test_report_exit_status_tracks_generated_coverage_lines(
        tmp_path: Path, name: str, before: bytes, after: bytes, expected: str) -> None:
    repo, _initial = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    root_spec = "rules/" if expected == "unicode-separator" else name
    roots.write_text(f"# prose-roots v1\n{root_spec}\n", encoding="utf-8")
    target = repo / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(before)
    _git(repo, "add", "dev/.cairn/prose_roots.txt", name)
    _git(repo, "commit", "-m", "add status fixture")
    base = _git(repo, "rev-parse", "HEAD")
    if expected == "linked":
        target.unlink()
        target.symlink_to("elsewhere.md")
    else:
        target.write_bytes(after)
    _git(repo, "add", name)
    _git(repo, "commit", "-m", "change status fixture")

    result = _run(repo, "diff", base, "HEAD")
    if expected in {"invalid-utf8", "parse", "linked"}:
        assert result.returncode == 2, result.stdout
        assert "INCOMPLETE " in result.stdout
    else:
        assert result.returncode == 0, result.stderr
        if expected == "status-like":
            assert "CHANGED rules.md" in result.stdout
        elif expected == "unicode-separator":
            assert "CHANGED rules/ordinary\\u2028INCOMPLETE forged.md" in result.stdout


def test_report_output_deadline_refuses_an_unread_full_pipe(tmp_path: Path) -> None:
    repo, _initial = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = "\n".join(f"Original rule number {index} has a useful explanation." for index in range(1100))
    after = before.replace("Original", "Updated")
    target.write_text(before, encoding="utf-8")
    _git(repo, "add", "AGENTS.md")
    _git(repo, "commit", "-m", "add pipe fixture")
    base = _git(repo, "rev-parse", "HEAD")
    target.write_text(after, encoding="utf-8")
    script = repo / "dev/tools/_prose/diff.py"
    source = script.read_text(encoding="utf-8")
    assert source.count("_RUN_CAP = 120.0") == 1
    script.write_text(source.replace("_RUN_CAP = 120.0", "_RUN_CAP = 5.0"), encoding="utf-8")
    _replace_report_lock_hash(repo, hashlib.sha256(script.read_bytes()).hexdigest())
    _git(repo, "add", "AGENTS.md", "dev/tools/_prose/diff.py", "dev/.cairn/cairn-lock.yml")
    _git(repo, "commit", "-m", "shorten output deadline")

    started = time.monotonic()
    proc = subprocess.Popen([sys.executable, str(repo / "dev/tools/prose.py"), "diff", base, "HEAD"], cwd=repo,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        code = proc.wait(timeout=8)
        stdout = proc.stdout.read() if proc.stdout else b""
        stderr = proc.stderr.read() if proc.stderr else b""
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()
    assert time.monotonic() - started < 8
    assert code == 2
    if os.name == "nt":
        # An unread Windows pipe gave no partial report (stdout was empty); assert
        # the tool's own refusal diagnostic instead of partial output.
        assert b"INCOMPLETE:" in stderr, stderr
    else:
        assert b"CHANGED AGENTS.md" in stdout or b"NOTICE first:" in stdout


def test_exact_replacer_uses_raw_report_for_unsupported_target(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules.yml\n", encoding="utf-8")
    target = repo / "rules.yml"
    target.write_text("guard: forbidden\n", encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules.yml")
    _git(repo, "commit", "-m", "install unsupported target fixture")
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_text("forbidden", encoding="utf-8")
    new.write_text("allowed", encoding="utf-8")
    result = _run(repo, "replace", "rules.yml", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert target.read_text(encoding="utf-8") == "guard: allowed\n"
    assert any(line.startswith("NOT COMPARED rules.yml:") and "'.yml'" in line
               for line in result.stdout.splitlines())
    assert 'RAW CHANGED rules.yml' in result.stdout
    assert 'before="forbidden" ; after="allowed"' in result.stdout


@pytest.mark.skipif(os.name != "nt", reason="Windows creation and change times are required")
@pytest.mark.native("nt")
def test_replacer_reads_rewritten_windows_fragment_after_creation(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    target.write_bytes(b"bounded")
    old, new = tmp_path / "old.txt", tmp_path / "new.txt"
    old.write_bytes(b"bounded")
    new.write_bytes(b"available")
    created_path = new.stat()
    with new.open("rb") as stream:
        created_descriptor = os.fstat(stream.fileno())
    birth = getattr(created_path, "st_birthtime_ns", None)
    assert type(birth) is int
    time.sleep(0.02)
    with new.open("r+b") as stream:
        stream.seek(0)
        stream.write(b"available")
        stream.flush()
        os.fsync(stream.fileno())
        descriptor_change = os.fstat(stream.fileno())
    rewritten_path = new.stat()
    assert created_path.st_dev == rewritten_path.st_dev
    assert created_path.st_ino == rewritten_path.st_ino
    assert created_path.st_size == rewritten_path.st_size
    assert rewritten_path.st_ctime_ns == birth
    assert rewritten_path.st_birthtime_ns == birth
    assert descriptor_change.st_birthtime_ns == birth
    assert descriptor_change.st_ctime_ns != created_descriptor.st_ctime_ns
    assert descriptor_change.st_ctime_ns != birth, (
        "descriptor ctime must expose the rewritten file change time")
    assert new.read_bytes() == b"available"

    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old),
                  "--new-file", str(new))
    assert result.returncode == 0, result.stdout + result.stderr
    assert target.read_bytes() == b"available"


def test_report_counts_short_python_strings_and_compares_long_constants_once(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    roots = repo / "dev" / ".cairn" / "prose_roots.txt"
    roots.write_text("# prose-roots v1\nrules.py\n", encoding="utf-8")
    source = repo / "rules.py"
    source.write_text(
        '"""This docstring has six words at least."""\n'
        'SHORT = "Never push."\n'
        'JOINED = ("This constant has six words "\n'
        '          "when the literals join.")\n'
        'FSTRING = f"Never push now {value}"\n', encoding="utf-8")
    _git(repo, "add", "dev/.cairn/prose_roots.txt", "rules.py")
    _git(repo, "commit", "-m", "add Python prose fixture")
    old = _git(repo, "rev-parse", "HEAD")
    source.write_text(
        '"""This docstring now has six words at least."""\n'
        'SHORT = "Always push."\n'
        'JOINED = ("This constant now has six words "\n'
        '          "when the literals join.")\n'
        'FSTRING = f"Always push now {value}"\n', encoding="utf-8")
    _git(repo, "add", "rules.py"); _git(repo, "commit", "-m", "change Python prose")
    result = _run(repo, "diff", old, "HEAD")
    assert result.returncode == 0, result.stderr
    assert "CHANGED rules.py" in result.stdout
    assert "docstring now" in result.stdout
    assert "constant now" in result.stdout
    assert re.search(r"^GAPS rules\.py: 4\b", result.stdout, re.M)


def test_report_cli_refuses_a_substituted_git_helper(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    helper = repo / "dev" / "tools" / "_git_read" / "__init__.py"
    helper.write_text("raise RuntimeError('must not execute')\n", encoding="utf-8")
    result = _run(repo, "diff", base, "HEAD")
    assert result.returncode == 2
    assert "INCOMPLETE" in result.stderr


def test_fresh_scaffold_install_runs_both_public_prose_clis_with_real_lock(
        tmp_path: Path) -> None:
    repo = tmp_path / "adopter"
    repo.mkdir()
    _git(repo, "init", "--initial-branch=main")
    _git(repo, "config", "user.email", "cairn-test@example.invalid")
    _git(repo, "config", "user.name", "Cairn test")
    _git(repo, "commit", "--allow-empty", "-m", "adopter base")
    profile = tmp_path / "profile.yml"
    profile.write_text(
        "project_name: Prose CLI test\n"
        "test_command: pytest\n"
        "modules:\n  - content-security\n",
        encoding="utf-8",
    )
    installed = subprocess.run(
        [sys.executable, str(ROOT / "install" / "scaffold.py"),
         "--config", str(profile), "--target", str(repo),
         "--cairn-root", str(ROOT), "--allow-dev"],
        cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=30,
    )
    assert installed.returncode == 0, installed.stdout + installed.stderr
    lock_text = (repo / "dev" / ".cairn" / "cairn-lock.yml").read_text(encoding="utf-8")
    lock = json.loads("\n".join(line for line in lock_text.splitlines()
                               if not line.lstrip().startswith("#")))
    records = {row["dst"]: row for row in lock["files"]}
    for destination in (*GIT_SHA, "dev/tools/_prose/diff.py"):
        data = (repo / destination).read_bytes()
        assert records[destination]["verbatim"] is True
        assert records[destination]["hash"] == "sha256:" + hashlib.sha256(data).hexdigest()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "fresh Cairn install")
    installed_revision = _git(repo, "rev-parse", "HEAD")

    rule = repo / "AGENTS.md"
    old_line, *remaining_lines = rule.read_bytes().splitlines(keepends=True)
    if old_line.endswith(b"\r\n"):
        terminator = b"\r\n"
    elif old_line.endswith((b"\n", b"\r")):
        terminator = old_line[-1:]
    else:
        terminator = b""
    content = old_line[:-len(terminator)] if terminator else old_line
    new_line = content + b" (CLI fixture)" + terminator
    old, new = tmp_path / "old.txt", tmp_path / "new.txt"
    old.write_bytes(old_line)
    new.write_bytes(new_line)
    replaced = _run(repo, "replace", "AGENTS.md", "--old-file", str(old),
                    "--new-file", str(new), folder="dev/tools")
    assert replaced.returncode == 0, replaced.stdout + replaced.stderr
    assert "CHANGED AGENTS.md" in replaced.stdout
    assert rule.read_bytes() == new_line + b"".join(remaining_lines)
    _git(repo, "add", "AGENTS.md")
    _git(repo, "commit", "-m", "edit through installed replacer")

    report = _run(repo, "diff", installed_revision, "HEAD", folder="dev/tools")
    assert report.returncode == 0, report.stderr
    assert "CHANGED AGENTS.md" in report.stdout
    assert "CLI fixture" in report.stdout


# Declared exception (internal hook): A planted module under the ordinary package name
# must not substitute for the captured report source used by the replacer.
@pytest.mark.parametrize("layout", ["installed", "source"])
def test_report_binding_ignores_poisoned_module_cache(tmp_path: Path, layout: str,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    repo, _base = _repo(tmp_path)
    load = runpy.run_path(str(_tool_folder(repo, layout) / "prose.py"))["load_command"]
    name = "_prose.diff"
    poisoned = types.ModuleType(name)
    poisoned.POISONED = True
    monkeypatch.setitem(sys.modules, name, poisoned)

    bound = load("replace")._report_binding()
    assert bound is not poisoned
    assert not hasattr(bound, "POISONED")


def test_template_source_cli_uses_its_fixed_helper_layout(tmp_path: Path) -> None:
    repo, base = _repo(tmp_path)
    (repo / "AGENTS.md").write_text("Keep all tool output bounded. This protects the user.\n", encoding="utf-8")
    _git(repo, "add", "AGENTS.md"); _git(repo, "commit", "-m", "change rule")
    result = _run_layout(repo, "diff", "source", base, "HEAD")
    assert result.returncode == 0, result.stderr
    assert "CHANGED AGENTS.md" in result.stdout


@pytest.mark.parametrize("layout", ["installed", "source"])
def test_exact_replacer_preserves_raw_crlf_and_reports_the_edit(tmp_path: Path, layout: str) -> None:
    repo, _base = _repo(tmp_path)
    old, new = tmp_path / "old.bin", tmp_path / "new.bin"
    old.write_bytes(b"bounded.\r\n")
    new.write_bytes(b"available.\r\n")
    (repo / "AGENTS.md").write_bytes(
        b"Keep every tool output bounded.\r\nThis protects the user.\r\n")
    result = _run_layout(repo, "replace", layout, "AGENTS.md", "--old-file", str(old),
                         "--new-file", str(new))
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert (repo / "AGENTS.md").read_bytes() == b"Keep every tool output available.\r\nThis protects the user.\r\n"
    assert "CHANGED AGENTS.md" in result.stdout
    assert list(repo.glob(".cairn-write-*")) == []


def test_overlapping_match_failure_and_batch_failure_leave_target_unchanged(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    target.write_bytes(b"ababa\n")
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"aba"); new.write_bytes(b"x")
    before = target.read_bytes()
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 1
    assert re.search(r"\b2\b", result.stdout) and "[1, 1]" in result.stdout
    assert target.read_bytes() == before
    target.write_bytes(b"ab\nother\n")
    before = target.read_bytes()
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps([{"old": "ab", "new": "xy"}, {"old": "missing", "new": "q"}]), encoding="utf-8")
    result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 1
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


@pytest.mark.parametrize("target_name", [
    "../AGENTS.md", "/AGENTS.md", "C:/AGENTS.md", "a\\b", ".git/config",
    "GIT~1/AGENTS.md", "folder//AGENTS.md", "./AGENTS.md",
])
def test_replacer_refuses_unsafe_target_components(tmp_path: Path, target_name: str) -> None:
    repo, _base = _repo(tmp_path)
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    target = repo / "AGENTS.md"
    before = target.read_bytes()
    result = _run(repo, "replace", target_name, "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_refuses_hard_link_targets(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    peer = repo / "peer.md"
    try:
        os.link(target, peer)
    except (OSError, NotImplementedError):
        pytest.skip("hard links unavailable")
    before = target.read_bytes()
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2
    assert target.read_bytes() == before and peer.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_preserves_target_mode(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    target.chmod(0o640)
    expected_mode = target.stat().st_mode & 0o777
    if os.name == "posix":
        assert expected_mode == 0o640
    before = target.read_bytes()
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert target.read_bytes() == before.replace(b"bounded", b"available")
    assert target.stat().st_mode & 0o777 == expected_mode


@pytest.mark.parametrize("oversized", ["target", "old", "new", "stdin"])
def test_replacer_refuses_each_oversized_single_file_input(tmp_path: Path, oversized: str) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    if oversized == "target":
        target.write_bytes(b"x" * (8 * 1024 * 1024 + 1))
    before = target.read_bytes()
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded" if oversized != "old" else b"x" * (8 * 1024 * 1024 + 1))
    new.write_bytes(b"available" if oversized != "new" else b"y" * (8 * 1024 * 1024 + 1))
    if oversized == "stdin":
        result = _run_stdin(repo, "AGENTS.md", "--old-file", "-", "--new-file", str(new),
                            input_text="x" * (8 * 1024 * 1024 + 1))
    else:
        result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_refuses_oversized_json_batch_and_decoded_pair(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = target.read_bytes()
    batch = tmp_path / "batch.json"
    batch.write_bytes(b" " * (16 * 1024 * 1024 + 1))
    result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 2 and target.read_bytes() == before

    limit = 8 * 1024 * 1024
    # With a valid-sized pair, the command reaches matching, which returns 1
    # for the deliberately absent old text. One more byte must refuse earlier.
    batch.write_text(json.dumps([{"old": "missing-fixture-text", "new": "x" * limit}]),
                     encoding="utf-8")
    within = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert within.returncode == 1 and target.read_bytes() == before
    batch.write_text(json.dumps([{"old": "missing-fixture-text", "new": "x" * (limit + 1)}]),
                     encoding="utf-8")
    result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_refuses_more_than_256_batch_pairs(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = target.read_bytes()
    batch = tmp_path / "batch.json"
    pairs = [{"old": "missing-fixture-text", "new": "y"}] * 256
    batch.write_text(json.dumps(pairs), encoding="utf-8")
    within = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert within.returncode == 1 and target.read_bytes() == before
    batch.write_text(json.dumps([*pairs, pairs[0]]), encoding="utf-8")
    result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


@pytest.mark.parametrize("bad_input", ["empty-old", "invalid-utf8", "duplicate-json-key", "extra-json-key"])
def test_replacer_refuses_empty_or_malformed_sources(tmp_path: Path, bad_input: str) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    before = target.read_bytes()
    if bad_input == "empty-old":
        old, new = tmp_path / "old", tmp_path / "new"
        old.write_bytes(b""); new.write_bytes(b"replacement")
        result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    elif bad_input == "invalid-utf8":
        old, new = tmp_path / "old", tmp_path / "new"
        old.write_bytes(b"\xff"); new.write_bytes(b"replacement")
        result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    else:
        batch = tmp_path / "batch.json"
        raw = '[{"old":"bounded","old":"bounded","new":"changed"}]'
        if bad_input == "extra-json-key":
            raw = '[{"old":"bounded","new":"changed","extra":true}]'
        batch.write_text(raw, encoding="utf-8")
        result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_accepts_new_text_from_stdin_and_refuses_two_stdin_sources(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    old = tmp_path / "old"
    old.write_bytes(b"bounded")
    success = _run_stdin(repo, "AGENTS.md", "--old-file", str(old), "--new-file", "-",
                         input_text="available")
    assert success.returncode == 0, (success.stdout, success.stderr)
    assert (repo / "AGENTS.md").read_text(encoding="utf-8").startswith("Keep every tool output available.")

    before = (repo / "AGENTS.md").read_bytes()
    both = _run_stdin(repo, "AGENTS.md", "--old-file", "-", "--new-file", "-", input_text="ignored")
    assert both.returncode == 2
    assert (repo / "AGENTS.md").read_bytes() == before


def test_replacer_refuses_oversized_result_before_write(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    target.write_bytes(b"Xzz")
    before = target.read_bytes()
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"zz"); new.write_bytes(b"x" * (8 * 1024 * 1024))
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2
    assert len(before) - len(old.read_bytes()) + new.stat().st_size == 8 * 1024 * 1024 + 1
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_enforces_cumulative_matching_work_limit(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    pairs = [{"old": f"marker-{index:02d}", "new": f"review-{index:02d}"}
             for index in range(9)]
    markers = "".join(item["old"] for item in pairs).encode("ascii")
    target.write_bytes(b"x" * (1024 - len(markers)) + markers)
    before = target.read_bytes()
    batch = tmp_path / "batch.json"
    batch.write_text(json.dumps(pairs), encoding="utf-8")
    # Equal-length replacements keep the work per pair constant. Lower the
    # cap in the fixture's tool copy so both sides can run on every host.
    work = sum(2 * (len(before) + len(item["old"])) for item in pairs)
    script = repo / "dev/tools/_prose/replace.py"
    source = script.read_text(encoding="utf-8")
    original_cap = "_WORK_CAP = 128 * 1024 * 1024"
    assert source.count(original_cap) == 1
    script.write_text(source.replace(original_cap, f"_WORK_CAP = {work - 1}"), encoding="utf-8")
    result = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert result.returncode == 2
    assert target.read_bytes() == before
    assert list(repo.glob(".cairn-write-*")) == []

    script.write_text(source.replace(original_cap, f"_WORK_CAP = {work}"), encoding="utf-8")
    within = _run(repo, "replace", "AGENTS.md", "--batch", str(batch))
    assert within.returncode == 0, (within.stdout, within.stderr)
    expected = before
    for item in pairs:
        expected = expected.replace(item["old"].encode(), item["new"].encode())
    assert target.read_bytes() == expected


def test_replacer_refuses_a_target_changed_before_atomic_replace(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    script = repo / "dev/tools/_prose/replace.py"
    source = script.read_text(encoding="utf-8")
    call = "    atomic_replace(full, old_target, result)"
    mutation = (
        "    with open(full, 'wb') as external_change:\n"
        "        external_change.write(b'external concurrent content\\n')\n" + call
    )
    assert source.count(call) == 1
    script.write_text(source.replace(call, mutation), encoding="utf-8")
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")

    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2
    assert target.read_bytes() == b"external concurrent content\n"
    assert list(repo.glob(".cairn-write-*")) == []


def _inject_after_temporary_write(repo: Path, body: str) -> None:
    """Run *body* (statements) inside the replacer's last check, after the temporary file is written."""
    script = repo / "dev/tools/_prose/replace.py"
    source = script.read_text(encoding="utf-8")
    anchor = "    def unchanged():\n        _deadline()\n"
    assert source.count(anchor) == 1
    script.write_text(source.replace(anchor, anchor + body), encoding="utf-8")


def test_replacer_refuses_changed_bytes_in_the_same_file_after_the_temporary_file_is_written(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    _inject_after_temporary_write(
        repo, "        with open(path, 'r+b') as external_change:\n"
              "            external_change.write(b'External')\n")
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    inode = target.stat().st_ino
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2, result.stdout
    assert target.read_bytes().startswith(b"External") and target.stat().st_ino == inode
    assert list(repo.glob(".cairn-write-*")) == []


@pytest.mark.native("posix")
def test_replacer_refuses_a_folder_swapped_for_a_link_after_the_temporary_file_is_written(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    (repo / "docs").mkdir()
    original = b"Keep every tool output bounded.\n"
    (repo / "docs" / "note.md").write_bytes(original)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "note.md").write_bytes(original)
    _inject_after_temporary_write(
        repo, "        os.rename(os.path.join(_ROOT, 'docs'), os.path.join(_ROOT, 'docs-real'))\n"
              f"        os.symlink({str(outside)!r}, os.path.join(_ROOT, 'docs'))\n")
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    result = _run(repo, "replace", "docs/note.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2, (result.stdout, result.stderr)
    assert (outside / "note.md").read_bytes() == original
    assert (repo / "docs-real" / "note.md").read_bytes() == original
    assert list(outside.iterdir()) == [outside / "note.md"]  # nothing was written outside the folder


def test_replacer_refuses_by_name_without_a_usable_session_kernel(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    kernel = repo / "dev" / "tools" / "_session"
    elsewhere = tmp_path / "elsewhere"
    kernel.rename(elsewhere)
    before = (repo / "AGENTS.md").read_bytes()
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    result = _run(repo, "replace", "AGENTS.md", "--old-file", str(old), "--new-file", str(new))
    assert result.returncode == 2 and "_session" in result.stdout
    assert (repo / "AGENTS.md").read_bytes() == before


@pytest.mark.parametrize("layout", ["installed", "source"])
def test_replacer_returns_three_after_a_postwrite_report_failure(tmp_path: Path, layout: str) -> None:
    repo, _base = _repo(tmp_path)
    target = repo / "AGENTS.md"
    report = _tool_folder(repo, layout) / "_prose/diff.py"
    failed_report = (
        "def report_text_change(*args):\n"
        "    raise RuntimeError('report failed after write')\n"
    ).encode("ascii")
    report.write_bytes(failed_report)
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")

    result = _run_layout(repo, "replace", layout, "AGENTS.md", "--old-file", str(old),
                         "--new-file", str(new))
    assert result.returncode == 3
    expected = b"Keep every tool output available. This protects the user.\n"
    if os.name == "nt":
        expected = expected.replace(b"\n", b"\r\n")  # _repo wrote the file in text mode
    assert target.read_bytes() == expected
    assert list(repo.glob(".cairn-write-*")) == []


def test_replacer_rejects_link_and_retained_open_stdin_times_out(tmp_path: Path) -> None:
    repo, _base = _repo(tmp_path)
    old, new = tmp_path / "old", tmp_path / "new"
    old.write_bytes(b"bounded"); new.write_bytes(b"available")
    link = repo / "linked.md"
    try:
        link.symlink_to(repo / "AGENTS.md")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")
    before = (repo / "AGENTS.md").read_bytes()
    linked = _run(repo, "replace", "linked.md", "--old-file", str(old), "--new-file", str(new))
    assert linked.returncode == 2
    assert (repo / "AGENTS.md").read_bytes() == before

    # A separate copy shortens only the internal deadline so this real CLI
    # subprocess exercises an input pipe deliberately kept open by its parent.
    script = repo / "dev/tools/_prose/replace.py"
    script.write_text(script.read_text(encoding="utf-8").replace(
        "_DEADLINE_SECONDS = 120.0", "_DEADLINE_SECONDS = 0.4"), encoding="utf-8")
    proc = subprocess.Popen([sys.executable, str(repo / "dev/tools/prose.py"), "replace", "AGENTS.md", "--old-file", "-",
                             "--new-file", str(new)], cwd=repo, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        proc.wait(timeout=4)
    except subprocess.TimeoutExpired:
        proc.kill(); proc.communicate(); pytest.fail("retained-open stdin blocked the CLI")
    out = proc.stdout.read(); err = proc.stderr.read()
    proc.stdin.close()
    assert proc.returncode == 2, (out, err)
    assert (repo / "AGENTS.md").read_bytes() == before


@pytest.mark.parametrize("layout", ["installed", "source"])
def test_replacer_report_step_is_not_redirected_by_lock_src_or_cwd(
        tmp_path: Path, layout: str) -> None:
    """The replacer's report step runs the prose report from its fixed place.
    A decoy report named in the lock record's ``src`` and sitting in the
    working directory is never run, and the edit still lands and is reported."""
    repo, _base = _repo(tmp_path)
    decoy = repo / "decoy" / "diff.py"
    decoy.parent.mkdir()
    marker = tmp_path / "decoy-executed"
    decoy.write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n",
        encoding="utf-8")
    if layout == "installed":
        lock_path = repo / "dev" / ".cairn" / "cairn-lock.yml"
        lock = json.loads(lock_path.read_text(encoding="utf-8").split("\n", 1)[1])
        for row in lock["files"]:
            if row.get("dst") == "dev/tools/_prose/diff.py":
                row["src"] = "decoy/diff.py"
        lock_path.write_text("# fixture\n" + json.dumps(lock), encoding="utf-8")
    old, new = tmp_path / "old.txt", tmp_path / "new.txt"
    old.write_text("bounded.", encoding="utf-8")
    new.write_text("available.", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, str(_tool_folder(repo, layout) / "prose.py"), "replace",
         "AGENTS.md", "--old-file", str(old), "--new-file", str(new)],
        cwd=decoy.parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=20)
    edited = (repo / "AGENTS.md").read_text(encoding="utf-8")
    assert (marker.exists(), result.returncode, "available." in edited,
            "CHANGED AGENTS.md" in result.stdout) == (False, 0, True, True), (
        result.stdout, result.stderr)
