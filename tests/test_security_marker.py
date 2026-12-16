# SPDX-License-Identifier: MIT
"""Check the security family against the independently reviewed paths and policy.

Guards:
- dev/release/check_release_test_members.py::required_files
- dev/tools/_test_graph/core/roster.py::release_policy
- tests/security_manifest.json
- pyproject.toml

Whole-file guard reasons:
tests/security_manifest.json — document
pyproject.toml — document
"""

from __future__ import annotations

from pathlib import Path

from dev.release.check_release_test_members import required_files
from dev.tools._test_graph.core.roster import release_policy
from tests._repo_root import repository_root

# The manifest's membership as reviewed on 2026-08-24, with current file paths.
_REVIEWED_MEMBERS = frozenset({
    "tests/test_api_access_security.py",
    "tests/test_default_security_stance.py",
    "tests/release/test_portable_security_sweeps.py",
    "tests/test_security_capability_install.py",
    "tests/release/test_security_check.py",
    "tests/test_security_finding_confidentiality.py",
    "tests/test_security_leaf.py",
    "tests/test_security_lint.py",
    "tests/test_security_net.py",
    "tests/test_security_stack.py",
    "tests/test_security_verification.py",
    "tests/test_skills_security.py",
    "tests/test_web_hosting_security.py",
})


def test_the_manifest_still_names_exactly_the_reviewed_set() -> None:
    root = repository_root(Path(__file__))
    assert required_files(root, None) == _REVIEWED_MEMBERS | {"tests/test_security_marker.py"}


def test_mac_must_pass_roster_matches_the_independent_security_family() -> None:
    root = repository_root(Path(__file__))
    assert set(release_policy(root / "pyproject.toml")["must_pass"]["mac"]) == required_files(root, None)


# The release policy (no-skip tiers, must-pass lists, approved skips and the release Python) as last reviewed.
# A policy edit changes this digest; update it only with the reviewed policy diff in the commit body.
_REVIEWED_POLICY_SHA256 = "43214b9effe656cc8dfcc369efb31e49ec929b4c799ae9581aca288f79119d43"


def test_release_policy_matches_the_reviewed_digest() -> None:
    root = repository_root(Path(__file__))
    assert release_policy(root / "pyproject.toml")["digest"] == _REVIEWED_POLICY_SHA256
