"""The local quality checker reads registered counts and checks the Quickstart.

Guards:
- dev.tools.quality_check.main
- dev.tools._quality_check.documents.check_documents
- dev.tools._quality_check.documents.check_tree
- dev.tools._prose.counts.verify_text
- dev.tools._prose.measurements.load_registry
- install._scaffold.config.expand_preset
- docs/quickstart.md
- install/profiles/solo-greenfield.yml

Whole-file guard reasons:
docs/quickstart.md — document
install/profiles/solo-greenfield.yml — document
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from dev.tools import quality_check
from tests._repo_root import repository_root


ROOT = repository_root(Path(__file__))


@pytest.mark.parametrize(
    ("key", "number", "expected"),
    [("sample-lines", 2, 0), ("sample-lines", 3, 1), ("unknown-count", 2, 1)],
)
def test_registered_counts_in_a_named_file(tmp_path, key, number, expected):
    registry = tmp_path / "dev/.cairn/measurements.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({
        "sample-lines": {"kind": "invariant", "fn": "count_lines", "target": "sample.txt"},
    }), encoding="utf-8")
    (tmp_path / "sample.txt").write_text("first\nsecond\n", encoding="utf-8")
    guide = tmp_path / "guide.md"
    guide.write_text(f"The sample has {number} lines. <!-- verify: {key} -->\n", encoding="utf-8")
    assert quality_check.main(["--root", str(tmp_path), str(guide)]) == expected


def test_quickstart_checks_the_real_preset_count(tmp_path, capsys):
    profile = "install/profiles/solo-greenfield.yml"
    guide = "docs/quickstart.md"
    assert quality_check.main([str(ROOT / guide), "--report"]) == 0

    (tmp_path / profile).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / profile, tmp_path / profile)
    (tmp_path / guide).parent.mkdir()
    marker = "<!-- verify-preset: solo-greenfield -->"
    original = (ROOT / guide).read_text(encoding="utf-8")
    line = next(line for line in original.splitlines() if marker in line)
    wrong, count = re.subn(r"\*\*[0-9]+\*\*", "**999**", line)
    assert count == 1
    check = tmp_path / guide
    check.write_text(wrong, encoding="utf-8")
    assert quality_check.main(["--root", str(tmp_path), str(check), "--report"]) == 1
    rows = capsys.readouterr().out.splitlines()
    assert any(guide in row and "999" in row for row in rows)
