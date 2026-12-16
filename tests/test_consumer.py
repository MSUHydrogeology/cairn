"""Exercise Cairn's read-only Consumer command against committed sweep evidence.

Guards:
- dev.tools._prose.markdown.targets
- dev.tools._prose.markdown.file_anchors
- dev.tools._prose.markdown.github_slug
- dev.tools._architecture.consumer.checks.check
- dev.tools._architecture.consumer.checks.main
- dev/tools/architecture.py

Whole-file guard reasons:
dev/tools/architecture.py — program
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tests._repo_root import repository_root


TOOLS = repository_root(Path(__file__)) / "dev/tools"
AGED = "tests/test_sample.py::test_legacy_behavior"
KEPT = "tests/test_sample.py::test_kept"
REMOVED_FILE = "tests/test_retired.py::test_retired"
RULE = "dev/rules/example.md:3"
RECORD = "dev/measurement/consumer.md"
RELEASE_GUIDE = "dev/release/RELEASE_PROCESS.md"
TIERS = '[[tool.test_graph_roster.tiers]]\nname = "security"\npatterns = ["test_gate"]\n'
MANIFEST = "tests/security_manifest.json"


def _git(root, *args):
    return subprocess.check_output(
        ["git", "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}",
         "-c", "user.name=Consumer Fixture", "-c", "user.email=consumer@example.test",
         "-c", "commit.gpgsign=false", *args], cwd=root, text=True,
    ).strip()


def _put(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _commit(root):
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "Consumer fixture")
    return _git(root, "rev-parse", "HEAD")


@pytest.fixture
def sweep(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    tools = root / "dev/tools"
    tools.mkdir(parents=True)
    for name in ("architecture.py", "session.py", "tool_startup.py"):
        shutil.copyfile(TOOLS / name, tools / name)
    for name in ("_bounded", "_architecture", "_source_analysis", "_session", "_git_read"):
        shutil.copytree(TOOLS / name, tools / name, ignore=shutil.ignore_patterns("__pycache__"))
    (tools / "_prose").mkdir()
    shutil.copyfile(TOOLS / "_prose/markdown.py", tools / "_prose/markdown.py")
    files = {
        "AGENTS.md": "# Fixture project\n",
        "SECURITY.md": "# Safety\n\nKeep the root safeguard.\n",
        RECORD: "# Consumer record\n",
        RELEASE_GUIDE: "# Release procedure\n\nKeep the release checks.\n",
        "dev/modules/consumer.md": "# Protected module\n",
        MANIFEST: json.dumps({"tests/test_gate.py": {"owner": "fixture", "reason": "guard"}}),
        "pyproject.toml": TIERS,
        "tests/test_sample.py": "def test_legacy_behavior(): pass\ndef test_kept(): pass\n",
        "tests/test_retired.py": "def test_retired(): pass\n",
        "tests/test_gate.py": "def test_gate(): pass\n",
        "dev/rules/example.md": "## Example\n\n### Retired guard\nThis rule has complete wording.\nbinary\nrelease binary\n\nIndependent guard must keep the data.\n",
    }
    for path, text in files.items():
        _put(root, path, text)
    base = _commit(root)
    _put(root, "tests/test_sample.py", "def test_kept(): pass\n")
    (root / "tests/test_retired.py").unlink()
    _put(root, "dev/rules/example.md", "## Example\nThis rule has complete wording.\nbinary\nrelease binary\n\nIndependent guard must keep the data.\n")
    return root, base


@pytest.mark.parametrize(("case", "message"), [
    ("valid", None),
    ("unrecorded-test", "1 unrecorded"),
    ("unrecorded-rule", "1 unrecorded"),
    ("source-guard", "removed guard on mac: dev/tools/helper.py"),
    ("release-source-guard", "removed guard on mac: dev/release/security_check.py"),
    ("release-guide-rule", "1 unrecorded"),
    ("bare-guard", "removed guard on mac: dev/tools/helper.py"),
    ("host-family", "removed guard on windows: install/_scaffold/SECURITY_MUTATIONS.md"),
    ("rule-link", "removed rule: install/SAFETY.md"),
    ("rule-name", "removed rule: install/SAFETY.md"),
    ("quoted-rule-name", "removed rule: install/SAFETY.md"),
    ("rule-word-fragment", None),
    ("rule-phrase-fragment", None),
    ("complete-rule-line", "removed rule: install/SAFETY.md"),
    ("safety-rule", "2 unrecorded"),
    ("control", "protected control changed"),
    ("parser", "protected control changed or is missing: dev/tools/_prose/markdown.py"),
    ("bad-tier", "protected tier configuration is not valid TOML"),
    ("no-tier-table", "missing or duplicate security tier"),
    ("tiers-not-tables", "missing or duplicate security tier"),
    ("tier-changed", "protected security tier changed"),
])
def test_consumer_checks_committed_cuts(sweep, case, message):
    root, base = sweep
    entries = [AGED, REMOVED_FILE, RULE]
    if case == "unrecorded-test":
        entries.remove(AGED)
    if case == "unrecorded-rule":
        entries.remove(RULE)
    if case == "source-guard":
        _put(root, "dev/tools/helper.py", "# Drift guard: `tests/test_retired.py`\n")
    if case == "release-source-guard":
        _put(root, "dev/release/security_check.py", "# Drift guard: `tests/test_retired.py`\n")
    if case == "release-guide-rule":
        _put(root, RELEASE_GUIDE, "# Release procedure\n")
    if case == "bare-guard":
        _put(root, "dev/tools/helper.py", "# Guard: test_retired\n")
    if case == "host-family":
        _put(root, "install/_scaffold/SECURITY_MUTATIONS.md",
             "Pinned by the test_*_behavior nodes of `tests/test_sample.py`.\n")
    if case == "rule-link":
        _put(root, "install/SAFETY.md", "See [the safeguard](../dev/rules/example.md#retired-guard).\n")
    if case == "rule-name":
        _put(root, "install/SAFETY.md", "The safeguard here is Retired guard.\n")
    if case == "quoted-rule-name":
        _put(root, "install/SAFETY.md", "Use the `Retired guard`.\n")
    if case == "rule-word-fragment":
        _put(root, "dev/rules/example.md", "## Example\nThis rule has complete wording.\nrelease binary\n\nIndependent guard must keep the data.\n")
        _put(root, "install/SAFETY.md", 'An unrelated quoted word is `binary`.\n')
        entries.append("dev/rules/example.md:5")
    if case == "rule-phrase-fragment":
        _put(root, "dev/rules/example.md", "## Example\nThis rule has complete wording.\nbinary\n\nIndependent guard must keep the data.\n")
        _put(root, "install/SAFETY.md", 'An unrelated phrase is "release binary".\n')
        entries.append("dev/rules/example.md:6")
    if case == "complete-rule-line":
        _put(root, "dev/rules/example.md", "## Example\nThis rule has complete wording.\nbinary\nrelease binary\n")
        _put(root, "install/SAFETY.md", "The safeguard here is Independent guard must keep the data.\n")
        entries.append("dev/rules/example.md:8")
    if case == "valid":
        _put(root, "tests/README.md", "Keep [the guard](test_sample.py::test_kept).\n")
        _put(root, "dev/tools/helper.py", "# Guard: test_kept\n")
    if case == "safety-rule":
        (root / "SECURITY.md").unlink()
    if case == "control":
        _put(root, MANIFEST, json.dumps({"tests/test_gate.py": {"owner": "fixture", "reason": "edited"}}))
    if case == "parser":
        parser = root / "dev/tools/_prose/markdown.py"
        parser.write_bytes(parser.read_bytes() + b"\n# changed parser\n")
    if case == "bad-tier":
        _put(root, "pyproject.toml", TIERS + 'name = "other"\n')
    if case == "tier-changed":
        _put(root, "pyproject.toml", TIERS.replace("test_gate", "test_gate_other"))
    if case == "tiers-not-tables":
        _put(root, "pyproject.toml", 'tool.test_graph_roster.tiers = ["security"]\n')
    if case == "no-tier-table":
        _put(root, "pyproject.toml", "[tool.test_graph_roster]\nsystem_independent = []\n")
    lines = "".join(f"- 2026-11-27 | remove | {entry} | checked | promise fails\n" for entry in entries)
    _put(root, RECORD, f"# Consumer record\n\n## Sweep {base}\n\n{lines}")
    head = _commit(root)
    old = [AGED, KEPT, REMOVED_FILE]

    def pair(host, new):
        return {"host": host, "settings": "matched fixture", "method": "fixture IDs",
                "before": {"commit": base, "ids": old}, "after": {"commit": head, "ids": new}}

    collections = [pair("mac", [KEPT])]
    if case == "host-family":
        collections = [pair("mac", [AGED, KEPT]), pair("windows", [KEPT])]
    evidence = {
        "base": base, "test_roots": ["tests"], "protected_paths": [],
        "policy_sources": [], "coverage_gaps": [],
        "required_collections": [{"host": row["host"], "settings": row["settings"]}
                                 for row in collections],
        "collections": collections,
    }
    _put(root.parent, "collections.json", json.dumps(evidence))
    _git(root, "checkout", "--detach", "-q", base)
    command = [sys.executable, "-I", "-B", "dev/tools/architecture.py", "consumer", "check",
               "--base", base, "--head", head, "--evidence", str((root.parent / "collections.json").resolve())]
    status = _git(root, "status", "--porcelain")
    run = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=30)
    assert _git(root, "status", "--porcelain") == status
    if message is not None:
        assert run.returncode == 2, run.stdout + run.stderr
        assert message in run.stderr
        return
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == {
        "base": base, "head": head, "checks_passed": [2, 3], "independent_review_required": True,
        "removed_rule_lines": 2 if case in ("rule-word-fragment", "rule-phrase-fragment") else 1,
        "removed_test_ids": 2, "removed_test_ids_by_host": {"mac": [REMOVED_FILE, AGED]},
        "removed_test_ids_by_collection": [
            {"host": "mac", "settings": "matched fixture", "ids": [REMOVED_FILE, AGED]},
        ],
    }
