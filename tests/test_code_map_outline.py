"""Public CLI checks for the architecture outline and reuse leads.

Guards:
- dev.tools._architecture.code_map.analysis.caller_evidence
- dev.tools._source_analysis.languages.python_syntax.parse_source
- dev.tools._source_analysis.resolver.direct_users
- dev.tools._architecture.code_map.analysis.outline_entries
- dev.tools._architecture.code_map.analysis.planned_lines
- dev.tools._architecture.code_map.analysis.recommendations
- dev.tools._architecture.code_map.analysis.word_lead
- dev/tools/architecture.py
- dev.tools._architecture.code_map.analysis.parse_source_worker
- dev.tools._architecture.code_map.cli.main
- dev.tools._architecture.code_map.cli.run_discovery
- dev.tools._architecture.code_map.scan._escape_field
- dev.tools._architecture.code_map.scan._walk
- dev.tools._architecture.code_map.scan.scan_worker
- dev.tools._architecture.consumer.discovery.discover

Whole-file guard reasons:
dev/tools/architecture.py — program
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root


@pytest.fixture(scope="module")
def run_map(tmp_path_factory):
    source = repository_root(Path(__file__)) / "dev/tools"
    root = tmp_path_factory.mktemp("code-map-tools")
    (root / "AGENTS.md").write_text("# Fixture\n")
    tools = root / "dev" / "tools"
    tools.mkdir(parents=True)
    for name in ("architecture.py", "tool_startup.py"):
        shutil.copy2(source / name, tools / name)
    for package in ("_bounded", "_architecture", "_source_analysis", "_session", "_git_read", "_prose"):
        shutil.copytree(source / package, tools / package, ignore=shutil.ignore_patterns("__pycache__"))
    script = tools / "architecture.py"

    def run(root, *args, command=("map",)):
        result = subprocess.run([sys.executable, "-I", str(script), *command, "--root", str(root), *args],
                                capture_output=True, timeout=65, check=False)
        return result, json.loads(result.stdout)

    return run


def test_discovery_reports_leads_and_unavailable_reference_evidence(tmp_path, run_map):
    (tmp_path / "api.py").write_text(
        'def _obsolete(): pass\n'
        'def _callback(): pass\n'
        'def _imported(): pass\n'
        'def _attribute(): pass\n'
        'def _named(): pass\n'
        'register(_callback)\n'
        'register("_named")\n'
        '@registered\n'
        'def _decorated(): pass\n')
    (tmp_path / "client.py").write_text(
        "from api import _imported as hook\n"
        "import api\n"
        "api._attribute()\n")
    (tmp_path / "model.m").write_text("function answer = model(); answer = 42; end\n")
    process, result = run_map(tmp_path, command=("consumer", "discover"))
    assert process.returncode == 1
    assert result["status"] == "incomplete"
    assert [(row["path"], row["line"], row["name"]) for row in result["candidates"]] == [
        ("api.py", 1, "_obsolete"),
    ]
    assert {row["name"] for row in result["possible_indirect_uses"]} == {
        "_named", "_decorated",
    }
    assert {row["path"] for row in result["evidence_gaps"]} == {"model.m"}


def test_outline_planned_and_recommend(tmp_path, run_map):
    (tmp_path / "api.py").write_text(
        'def read_data():\n    """Read data records."""\n    return 1\n')
    (tmp_path / "copy.py").write_text(
        'def _read_copy():\n    """Read data records."""\n    return 1\n')
    (tmp_path / "consumer.py").write_text('from copy import _read_copy\n')
    (tmp_path / "twin.py").write_bytes((tmp_path / "api.py").read_bytes())
    plan = tmp_path / "plan.md"
    plan.write_text('## Planned symbols\n| Symbol | Job |\n|---|---|\n| read_data | Read data records |\n')
    process, result = run_map(tmp_path, "--outline")
    assert process.returncode == 0, result["diagnostics"]
    assert [(x["name"], x["summary"]) for x in result["outline"]] == [("read_data", "Read data records.")]
    assert [x["name"] for x in result["shared_but_private"]] == ["_read_copy"]
    process, result = run_map(tmp_path, "--planned", str(plan))
    assert process.returncode == 0
    assert result["planned"][0]["leads"][0]["name"] == "read_data"
    process, result = run_map(tmp_path, "--recommend")
    assert process.returncode == 0
    assert result["recommendations"]["private_functions"] > 0
    assert any(x["name"] == "read_data" for group in result["recommendations"]["folders"] for x in group["leads"])


def test_recommend_prefers_rare_words(tmp_path, run_map):
    (tmp_path / "home.py").write_text('def quartz():\n    """Quartz."""\n    pass\n')
    (tmp_path / "copy.py").write_text('def _copy():\n    """Return path quartz."""\n    pass\n')
    (tmp_path / "decoys.py").write_text(''.join(
        f'def decoy_{i}():\n    """Return path."""\n    pass\n' for i in range(30)))
    process, result = run_map(tmp_path, "--recommend")
    assert process.returncode == 0, result["diagnostics"]
    leads = result["recommendations"]["folders"][0]["leads"]
    assert next(row for row in leads if row["name"] == "quartz")["word"] == 1
    assert sum(row["word"] for row in leads if row["name"].startswith("decoy_")) == 4


@pytest.mark.parametrize("mode", ["--outline", "--changed"])
def test_outline_escapes_controls_after_cut(tmp_path, run_map, mode):
    (tmp_path / "api.py").write_text(
        'def public():\n    """' + 'x' * 195 + '\u202e\U000e0041\x1b' + 'z' * 10 + '"""\n    pass\n',
        encoding="utf-8",
    )
    args = (mode, "api.py") if mode == "--changed" else (mode,)
    process, result = run_map(tmp_path, *args)
    assert process.returncode == 0
    summary = (result["files"][0]["public"][0]["summary"] if mode == "--changed"
               else result["outline"][0]["summary"])
    assert '\\u202e' in summary and '\\U000e0041' in summary and '\\x1b' in summary
    assert summary.endswith('zz')


def test_outline_finds_relative_module_attribute(tmp_path, run_map):
    package = tmp_path / "pkg"
    package.mkdir()
    (package / "api.py").write_text('def _helper(): pass\n')
    (package / "use.py").write_text('from . import api\napi._helper()\n')
    (tmp_path / "other.py").write_text('def _helper(): return 1\n')
    process, result = run_map(tmp_path, "--outline")
    assert process.returncode == 0
    assert [(row["path"], row["name"]) for row in result["shared_but_private"]] == [
        ("pkg/api.py", "_helper")]
    assert [(link["path"], link["caller_path"], link["caller_line"], link["kind"])
            for link in result["caller_evidence"]["callers"] if link["name"] == "_helper"] == [
        ("pkg/api.py", "pkg/use.py", 2, "resolved")]


def test_promise_precedes_docstring_fallback(tmp_path, run_map):
    (tmp_path / "api.py").write_text(
        'def public():\n    """Fallback text.\n\n    Promises:\n    - Preferred text.\n    """\n    pass\n')
    process, result = run_map(tmp_path, "--outline")
    assert process.returncode == 0
    assert result["outline"][0]["summary"] == "Preferred text."
