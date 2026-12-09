"""The published skills matrix stays consistent with its public generator.

Guards:
- install._scaffold.install.load_vendor_targets
- install._scaffold.install.render_compatibility_matrix
- templates/skills/_data/vendor_targets.yml
- docs/skills-compatibility.md

Whole-file guard reasons:
templates/skills/_data/vendor_targets.yml — the vendor manifest is the input to the generated matrix.
docs/skills-compatibility.md — the committed table is compared with the generated matrix.

Checks:
- The committed compatibility matrix is the output of
  ``render_compatibility_matrix`` for the shipped target definitions.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import (  # noqa: E402
    load_vendor_targets,
    render_compatibility_matrix,
)

TEMPLATES_ROOT = CAIRN_ROOT / "templates"
MATRIX_DOC = CAIRN_ROOT / "docs" / "skills-compatibility.md"

pytestmark = pytest.mark.skipif(
    not (TEMPLATES_ROOT / "skills").exists(),
    reason="templates/skills not available",
)

_VALID_LEVELS = {"native", "manual-fallback", "unsupported"}
_VALID_SUPPRESS = {"declared-flag", "mitigated", "cli-backstop-only"}


def test_committed_matrix_matches_generator():
    expected = render_compatibility_matrix(TEMPLATES_ROOT)
    assert MATRIX_DOC.read_text(encoding="utf-8") == expected, (
        "docs/skills-compatibility.md is stale -- regenerate it with "
        "render_compatibility_matrix (it is generated, not hand-edited)."
    )


def test_targets_use_the_route_and_trial_vocabulary():
    for row in load_vendor_targets(TEMPLATES_ROOT):
        assert row["level"] in _VALID_LEVELS, row["target"]
        assert row["auto_suppress"] in _VALID_SUPPRESS, row["target"]
        tried = row["tried"]
        assert tried == "not yet" or (
            isinstance(tried, dict) and tried.get("date") and tried.get("by")
        ), row["target"]
