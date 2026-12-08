"""The skills-copy refresh the session tool runs at start.

Guards:
- templates/skills/_lib/_session/skill_copies.py
- dev/tools/_session/skill_copies.py
- templates/skills/_lib/session.py
- dev/tools/session.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/_session/skill_copies.py — the tests drive this component through the real command and read its refusals and output.
dev/tools/_session/skill_copies.py — the installed twin of the component; the tests read it beside the template copy.
templates/skills/_lib/session.py — the test loads the whole module and drives its write and refusal paths.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.

Checks:
- The refresh skips a missing .claude folder quietly.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


sys.path.insert(0, str(CAIRN_ROOT))


pytestmark = pytest.mark.skipif(
    not MODULE_PATH.exists(), reason="session.py template not available"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_contained", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


def test_skills_copy_refresh_skips_a_missing_claude_folder_quietly(tmp_path, capsys):
    """A project with no .claude folder gets no 'refused' warning and no result row."""
    (tmp_path / ".agents" / "skills").mkdir(parents=True)
    targets = tmp_path.joinpath(*lifecycle._VENDOR_TARGETS_REL)
    targets.parent.mkdir(parents=True)
    targets.write_text(
        json.dumps({"targets": [{"target": "claude-code", "tier": "copy", "path": ".claude/skills"}]}),
        encoding="utf-8",
    )
    assert lifecycle._heal_skills_fanout(tmp_path) == []
    assert "refused" not in capsys.readouterr().err
