# SPDX-License-Identifier: MIT
"""The security family's membership is pinned to the set its Security Review reviewed.

A change to ``SECURITY_FAMILY`` shows up as a diff against the reviewed set in
this file, not as an edit to the manifest that passes on its own say-so.

Guards:
- tests/security_manifest.py
- dev/release/check_release_test_members.py::required_files
- dev/tools/_test_graph/core/roster.py::release_policy
- pyproject.toml

Whole-file guard reasons:
tests/security_manifest.py — the test loads this file and compares its security-family members with the independently reviewed set.
pyproject.toml — the test pins the digest of the release policy this file holds, so any policy edit reruns it.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from dev.release.check_release_test_members import required_files
from dev.tools._test_graph.core.roster import release_policy
from tests._repo_root import repository_root

TESTS_DIR = Path(__file__).resolve().parent


def _manifest():
    spec = importlib.util.spec_from_file_location(
        "_cairn_security_manifest_probe", TESTS_DIR / "security_manifest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: The manifest's exact membership as reviewed by its Security Review
#: (2026-08-24). A member added or dropped alongside a plausible owner and
#: reason would pass a check that reads only the live manifest, because the
#: expected and observed sets come from the same edited file. Measured during this review: adding one unrelated, well-formed
#: entry to ``SECURITY_FAMILY`` left the other eight checks in this file green
#: while its tests silently left the per-change loop -- exactly the failure
#: mode this family exists to catch. This is the one check with an oracle
#: outside the manifest.
_REVIEWED_MEMBERS = frozenset({
    "test_api_access_security.py",
    "test_default_security_stance.py",
    "test_portable_security_sweeps.py",
    "test_security_capability_install.py",
    "test_security_check.py",
    "test_security_finding_confidentiality.py",
    "test_security_leaf.py",
    "test_security_lint.py",
    "test_security_net.py",
    "test_security_stack.py",
    "test_security_verification.py",
    "test_skills_security.py",
    "test_web_hosting_security.py",
})


def test_the_manifest_still_names_exactly_the_reviewed_set() -> None:
    """A member added or dropped alongside a plausible owner/reason passes
    every check above, because each is differential against the live manifest
    rather than against any fact outside it. Pinning the reviewed set here
    means a future change to ``SECURITY_FAMILY``'s membership is a diff
    against this line, not a manifest edit that passes on its own say-so.
    """
    assert set(_manifest().SECURITY_FAMILY) == _REVIEWED_MEMBERS


def test_mac_must_pass_roster_matches_the_independent_security_family() -> None:
    root = repository_root(Path(__file__))
    assert set(release_policy(root / "pyproject.toml")["must_pass"]["mac"]) == required_files(root, None)


# The release policy (no-skip tiers, must-pass lists, approved skips and the release Python) as last reviewed.
# A policy edit changes this digest; update it only with the reviewed policy diff in the commit body.
_REVIEWED_POLICY_SHA256 = "43214b9effe656cc8dfcc369efb31e49ec929b4c799ae9581aca288f79119d43"


def test_release_policy_matches_the_reviewed_digest() -> None:
    root = repository_root(Path(__file__))
    assert release_policy(root / "pyproject.toml")["digest"] == _REVIEWED_POLICY_SHA256
