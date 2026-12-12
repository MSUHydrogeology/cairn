"""Public CLI checks for the architecture outline and reuse leads.

Guards:
- dev.tools.code_map.main
- dev/tools/code_map.py
- dev/tools/tool_startup.py
- dev/tools/_session/__init__.py
- dev/tools/_session/contained.py
- dev/tools/_session/encoder.py
- dev/tools/_session/end.py
- dev/tools/_session/environment.py
- dev/tools/_session/git_state.py
- dev/tools/_session/handoff.py
- dev/tools/_session/interpreter.py
- dev/tools/_session/lock.py
- dev/tools/_session/shared.py
- dev/tools/_session/skill_copies.py
- dev/tools/_session/start.py

Whole-file guard reasons:
dev/tools/code_map.py — the copied CLI builds outlines, recommendations and escaped summaries asserted by the test.
dev/tools/tool_startup.py — the copied CLI executes this helper to load the session package.
dev/tools/_session/__init__.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/contained.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/encoder.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/end.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/environment.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/git_state.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/handoff.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/interpreter.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/lock.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/shared.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/skill_copies.py — the copied session package imports this component before the CLI builds its outline.
dev/tools/_session/start.py — the copied session package imports this component before the CLI builds its outline.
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
    # Isolated child interpreters can write bytecode beside the copied tools.
    shutil.copytree(source, tools, ignore=shutil.ignore_patterns("__pycache__"))
    script = tools / "code_map.py"

    def run(root, *args):
        result = subprocess.run([sys.executable, "-I", str(script), "--root", str(root), *args],
                                capture_output=True, timeout=65, check=False)
        return result, json.loads(result.stdout)

    return run


def test_outline_planned_and_recommend(tmp_path, run_map):
    (tmp_path / "api.py").write_text(
        'def read_data():\n    """Read data records."""\n    return 1\n')
    (tmp_path / "copy.py").write_text(
        'def _read_copy():\n    """Read data records."""\n    return 1\n')
    (tmp_path / "consumer.py").write_text('from copy import _read_copy\n')
    (tmp_path / "other.py").write_text('def paint():\n    """Paint walls."""\n    pass\n')
    (tmp_path / "twin.py").write_bytes((tmp_path / "api.py").read_bytes())
    plan = tmp_path / "plan.md"
    plan.write_text('## Planned symbols\n| Symbol | Job |\n|---|---|\n| read_data | Read data records |\n')
    process, result = run_map(tmp_path, "--outline")
    assert process.returncode == 0, result["diagnostics"]
    assert [(x["name"], x["summary"]) for x in result["outline"]] == [
        ("read_data", "Read data records."), ("paint", "Paint walls.")]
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


def test_promise_precedes_docstring_fallback(tmp_path, run_map):
    (tmp_path / "api.py").write_text(
        'def public():\n    """Fallback text.\n\n    Promises:\n    - Preferred text.\n    """\n    pass\n')
    process, result = run_map(tmp_path, "--outline")
    assert process.returncode == 0
    assert result["outline"][0]["summary"] == "Preferred text."
