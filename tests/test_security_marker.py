# SPDX-License-Identifier: MIT
"""The security-family split: membership is what it says it is.

Every check here is written as a **mutation**, not a count. A check asserting
"``-m security`` collects something" passes against an empty manifest, and a
check asserting a fixed number passes against a manifest that swapped one file
for another. The failure this family guards against is silent -- a test that
stops running does not announce itself -- so the checks have to be able to fail
for the right reason.

Guards:
- tests/security_manifest.py
- tests/conftest.py
- dev/release/check_release_test_members.py

Checks:
- The manifest's membership is pinned to the set its Security Review reviewed.
"""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
CAIRN_ROOT = TESTS_DIR.parent


def _manifest():
    spec = importlib.util.spec_from_file_location(
        "_cairn_security_manifest_probe", TESTS_DIR / "security_manifest.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


#: The manifest's exact membership as reviewed by its Security Review
#: (2026-08-24). Every check above is differential against the *live*
#: manifest, so a member added (or dropped, unless it happens to be the one
#: hardcoded victim above) alongside a plausible owner/reason passes every one
#: of them: the expected set and the observed set are both read from the same
#: edited file. Measured during this review: adding one unrelated, well-formed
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


def test_release_exclusion_list_matches_the_reviewed_files() -> None:
    expected = {
        "tests/security/test_check_release_publication.py",
        "tests/test_quality_gate_cli.py",
        "tests/test_quality_gate_order_independence.py",
        "tests/integration/test_quality_gate_redundancy.py",
    }
    manifest = _manifest()
    assert manifest.release_excluded_files() == expected
    assert len(manifest.RELEASE_EXCLUDED_TESTS) == len(expected)


def test_release_required_files_are_pinned_and_tracked() -> None:
    expected = {
        "tests/test_quality_gate_neutrality.py",
        "tests/test_security_check.py",
        "tests/test_security_marker.py",
        "tests/contract/test_release_members_contract.py",
        "tests/test_session_binding_gate_and_printing_hold.py",
        "tests/test_manifest.py",
        "tests/test_verify_integrity.py",
        "tests/test_verify_ref.py",
        "tests/test_security_lint.py",
        "tests/test_loop_fidelity_gate.py",
    }
    manifest = _manifest()
    tracked = set(subprocess.run(
        ["git", "ls-files"], cwd=CAIRN_ROOT, capture_output=True, text=True,
        check=True,
    ).stdout.splitlines())
    assert manifest.RELEASE_REQUIRED_FILES == expected
    assert expected | manifest.release_excluded_files() <= tracked


def test_release_exclusions_select_each_file_from_its_subject() -> None:
    for path, subjects, _reason in _manifest().RELEASE_EXCLUDED_TESTS:
        source = (CAIRN_ROOT / path).read_text(encoding="utf-8", errors="replace")
        for subject in subjects:
            assert subject in source, (path, subject)


def test_no_release_excluded_file_has_a_native_roster_row() -> None:
    excluded = _manifest().release_excluded_files()
    roster = _manifest().NATIVE_ONLY_NODE_IDS
    assert not any(node_id.split("::", 1)[0] in excluded
                   for _host, node_id in roster)


@pytest.mark.parametrize("rows, expected", [
    pytest.param([], None, id="not-a-tuple"),
    pytest.param((("tests/test_ok.py", ("subject.py",)),), None, id="two-item-row"),
    pytest.param(((1, ("subject.py",), "reason"),), None, id="non-string-path"),
    pytest.param((("/tests/test_ok.py", ("subject.py",), "reason"),), None, id="absolute"),
    pytest.param((("tests/../test_ok.py", ("subject.py",), "reason"),), None, id="parent-segment"),
    pytest.param((("bootstrap\\tests\\test_ok.py", ("subject.py",), "reason"),), None, id="backslash"),
    pytest.param((("tests/test_ok/", ("subject.py",), "reason"),), None, id="directory"),
    pytest.param((("tests/_x.py", ("subject.py",), "reason"),), None, id="helper-name"),
    pytest.param((("scripts/repin.py", ("subject.py",), "reason"),), None, id="outside-tree"),
    pytest.param((("tests/test_ok.py", (), "reason"),), None, id="empty-subjects"),
    pytest.param((("tests/test_ok.py", ["subject.py"], "reason"),), None, id="subjects-not-tuple"),
    pytest.param((("tests/test_ok.py", ("subject.py",), ""),), None, id="empty-reason"),
    pytest.param((("tests/test_ok.py", ("subject.py",), "reason"),
                  ("tests/test_ok.py", ("other.py",), "reason")), None, id="duplicate"),
    pytest.param((("tests/test_ok.py", (1,), "reason"),), None, id="non-string-subject"),
    pytest.param((("tests/test_ok.py", ("",), "reason"),), None, id="empty-subject-value"),
    pytest.param((("tests/test_ok.py", ("subject.py",), 1),), None, id="non-string-reason"),
    pytest.param((("tests/test_security_leaf.py", ("subject.py",), "reason"),), None, id="family-file"),
    pytest.param((("tests/test_security_marker.py", ("subject.py",), "reason"),), None, id="required-file"),
    pytest.param((("tests/test_fixture.py", ("scripts/example.py",), "Fixture."),),
                 frozenset({"tests/test_fixture.py"}), id="valid-row"),
    pytest.param((), frozenset(), id="empty-list"),
])
def test_release_exclusion_accessor_validates_its_contract(
    monkeypatch: pytest.MonkeyPatch, rows, expected,
) -> None:
    manifest = _manifest()
    monkeypatch.setattr(manifest, "RELEASE_EXCLUDED_TESTS", rows)
    if expected is None:
        with pytest.raises(ValueError):
            manifest.release_excluded_files()
    else:
        assert manifest.release_excluded_files() == expected
