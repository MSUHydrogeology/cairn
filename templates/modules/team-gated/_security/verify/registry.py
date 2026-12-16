# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Admit only fixed local checks and select declared capabilities independently."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# ---------------------------------------------------------------------------
# Aggregate exit ladder
# ---------------------------------------------------------------------------
CLEAN = 0
INCOMPLETE = 5
FINDINGS = 10
DEGRADED = 20

# ---------------------------------------------------------------------------
# The binding-mode / evidence-mode closed vocabularies
# ---------------------------------------------------------------------------
_EVIDENCE_MODES: frozenset[str] = frozenset({"offline", "loopback"})
#: Deliberately ONE member: a future "living runner" cannot appear by
#: omission, only by a source edit widening this frozenset -- which is a
#: registry-schema change and therefore its own Security Review.
_RUNNER_BINDING_MODES: frozenset[str] = frozenset({"immutable_digest"})
_POLICY_BINDING_MODES: frozenset[str] = frozenset(
    {"none", "immutable_digest", "living_state"})

#: The admitted child-process argv vector(s) (api-web-security-modules /
#: a THIRD closed set alongside the two apparatus
#: bindings above, not a member of them. The
#: two api-web-security-modules facades' `local` subcommand takes the
#: dispatcher's bounded `--child-document` flag, and the content scanner uses
#: ``--dispatcher``. These are the only admitted invocation shapes. This is what makes a `deployed-passive` (or
#: any other) argv structurally unreachable from this dispatcher -- refused
#: here, at registry construction, never at the child process. Widening
#: this frozenset is a registry-schema change and carries its own Security
#: Review, exactly as widening `_RUNNER_BINDING_MODES` would.
_ARGV_MODES: frozenset[tuple[str, ...]] = frozenset({
    ("local", "--child-document"),
    ("--dispatcher",),
})


# ---------------------------------------------------------------------------
# The registry entry -- a source-owned, closed-vocabulary, frozen record
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RegistryEntry:
    """One admitted local security-verification leg.

    Twelve fields, apparatus-level only: no ``principal``, no ``scope``
    -- those are child-policy semantics with no apparatus field, by decision.
    Every field is REQUIRED and has NO default (a defaulted binding mode is
    the *silently changed mode* failure a required field forecloses); the
    dataclass-generated ``__init__`` refuses a missing field and NAMES it
    (``TypeError: __init__() missing ... argument: '<field>'``) and refuses
    an unrecognized keyword and NAMES it too (``unexpected keyword argument
    '<name>'``) -- both are the constructor's own closed-vocabulary behavior
    rather than custom code layered on top. ``frozen=True`` additionally
    makes any post-construction assignment raise -- mode-immutability
    at the object level.

    Promises:
    - Restricts a child check to its approved command, mode, binding and result contract.
    """

    module_id: str
    runner_repository_path: str
    argv_mode: tuple[str, ...]
    policy_repository_path: str | None
    child_schema_version: str
    capability_contract_version: str
    evidence_mode: str
    accepted_process_exits: frozenset[int]
    result_to_aggregate_mapping: "dict[str, tuple[int, int]]"
    runner_binding_mode: str
    policy_binding_mode: str
    additional_immutable_paths: tuple[str, ...]

    def __post_init__(self) -> None:
        """Promises:
        - Reject unapproved arguments, evidence modes, or bindings, invalid
          additional paths, and disagreement between policy mode and path.
        """
        if self.argv_mode not in _ARGV_MODES:
            raise ValueError(
                f"argv_mode {self.argv_mode!r} is not one of "
                f"{sorted(_ARGV_MODES)}")
        if self.evidence_mode not in _EVIDENCE_MODES:
            raise ValueError(
                f"evidence_mode {self.evidence_mode!r} is not one of "
                f"{sorted(_EVIDENCE_MODES)}")
        if self.runner_binding_mode not in _RUNNER_BINDING_MODES:
            raise ValueError(
                f"runner_binding_mode {self.runner_binding_mode!r} is not "
                f"one of {sorted(_RUNNER_BINDING_MODES)}")
        if self.policy_binding_mode not in _POLICY_BINDING_MODES:
            raise ValueError(
                f"policy_binding_mode {self.policy_binding_mode!r} is not "
                f"one of {sorted(_POLICY_BINDING_MODES)}")
        if not isinstance(self.additional_immutable_paths, tuple) or any(
                not isinstance(path, str) or not path
                for path in self.additional_immutable_paths):
            raise ValueError(
                "additional_immutable_paths must be a tuple of nonempty paths")
        if len(set(self.additional_immutable_paths)) != len(
                self.additional_immutable_paths):
            raise ValueError("additional_immutable_paths contains duplicates")
        if self.runner_repository_path in self.additional_immutable_paths:
            raise ValueError("additional_immutable_paths repeats the runner path")
        wants_path = self.policy_binding_mode != "none"
        has_path = self.policy_repository_path is not None
        if wants_path != has_path:
            raise ValueError(
                f"policy_binding_mode {self.policy_binding_mode!r} and "
                f"policy_repository_path {self.policy_repository_path!r} "
                "disagree: policy_binding_mode == 'none' iff "
                "policy_repository_path is None")


# ---------------------------------------------------------------------------
# HIGH-RISK SECURITY-REVIEW SURFACE -- verbatim, hash-pinned by the install
# lockfile (channel 3 of the three-channel designation carried by this
# module's shipped doctrine, ``security.md``: channel 1 is the
# customizable ``AGENTS.md`` slot, channel 2 is ``dev/modules/security.md``).
# The registry and binding-mode schema (``RegistryEntry`` in registry.py),
# the child result schema validated in results.py, and EVERY registry
# entry are a high-risk Security-Review surface. Keep this comment and the
# review it requires with every entry. The code in binding.py checks the policy binding.
#
# A dormant entry for an unaccepted or uninstalled capability is not
# permitted. Admission requires an accepted capability proposal, a reviewed
# plan with execution evidence for the exact evidence mode, a complete
# lockfile mapping group, schema and precedence tests, and a Security
# Review of the registry change. A living-state policy binding also needs
# execution evidence for compensating controls and Maintainer ratification.
# The offline content-security entry has no adopter-controlled path or
# policy field. The API and web entries bind their policy paths as living
# state in the lockfile.
# ---------------------------------------------------------------------------
_TOOL_PREFIX = "dev/tools/"
_LAUNCHER_REL = _TOOL_PREFIX + "security.py"
_CHECK_COMMANDS = {
    "content-security": "content",
    "api-access-security": "api",
    "web-hosting-security": "web",
}
_SETTINGS_PREFIX = "dev/.cairn/"
_REGISTRY: dict[str, RegistryEntry] = {
    "content-security": RegistryEntry(
        module_id="content-security",
        runner_repository_path=(_TOOL_PREFIX + "_security/content/__init__.py"),
        argv_mode=("--dispatcher",),
        policy_repository_path=None,
        child_schema_version="cairn.security.capability-result.v1",
        capability_contract_version="1",
        evidence_mode="offline",
        accepted_process_exits=frozenset({0, 5, 10, 20}),
        result_to_aggregate_mapping={
            "CLEAN": (0, CLEAN), "INCOMPLETE": (5, INCOMPLETE),
            "FINDINGS": (10, FINDINGS), "DEGRADED": (20, DEGRADED),
        },
        runner_binding_mode="immutable_digest",
        policy_binding_mode="none",
        additional_immutable_paths=(
            (_SETTINGS_PREFIX + "content_scan_roots.txt"),
            (_SETTINGS_PREFIX + "content_scan_residuals.txt"),
            (_SETTINGS_PREFIX + "content_scan_allowlist.txt"),
        ),
    ),
    "api-access-security": RegistryEntry(
        module_id="api-access-security",
        runner_repository_path=(_TOOL_PREFIX + "_security/network/api.py"),
        argv_mode=("local", "--child-document"),
        policy_repository_path="dev/.cairn/api-access-policy.json",
        child_schema_version="cairn.security.capability-result.v1",
        capability_contract_version="1",
        evidence_mode="loopback",
        accepted_process_exits=frozenset({0, 5, 10, 20}),
        result_to_aggregate_mapping={
            "CLEAN": (0, CLEAN),
            "INCOMPLETE": (5, INCOMPLETE),
            "FINDINGS": (10, FINDINGS),
            "DEGRADED": (20, DEGRADED),
        },
        runner_binding_mode="immutable_digest",
        policy_binding_mode="living_state",
        additional_immutable_paths=(),
    ),
    "web-hosting-security": RegistryEntry(
        module_id="web-hosting-security",
        runner_repository_path=(_TOOL_PREFIX + "_security/network/web.py"),
        argv_mode=("local", "--child-document"),
        policy_repository_path="dev/.cairn/web-hosting-policy.json",
        child_schema_version="cairn.security.capability-result.v1",
        capability_contract_version="1",
        evidence_mode="loopback",
        accepted_process_exits=frozenset({0, 5, 10, 20}),
        result_to_aggregate_mapping={
            "CLEAN": (0, CLEAN),
            "INCOMPLETE": (5, INCOMPLETE),
            "FINDINGS": (10, FINDINGS),
            "DEGRADED": (20, DEGRADED),
        },
        runner_binding_mode="immutable_digest",
        policy_binding_mode="living_state",
        additional_immutable_paths=(),
    ),
}


class Degraded(Exception):
    """A binding check failed closed. ``reason`` is operator-facing text
    authored by this module -- never a raw child byte.

    Promises:
    - Carry a reason when a check cannot produce usable evidence.
    """

    def __init__(self, reason: str) -> None:
        """Promises:
        - Preserve the supplied failure reason for the verifier's report.
        """
        super().__init__(reason)
        self.reason = reason


#: The declared, source-owned set of module IDs this dispatcher treats as a
#: security capability. Explicit declaration keeps
#: selection independent of module naming; content-security is admitted only
#: after its reviewed offline leg and apparatus bindings landed.
#:
#: Deliberately kept SEPARATE from `_REGISTRY` -- never narrow this set to
#: `installed & set(_REGISTRY)`. The fail-closed signal this dispatcher must
#: preserve is: a module that is DECLARED here, IS installed, but has NO
#: admitted `_REGISTRY` entry (an unsupported capability at this Cairn
#: version) is still SELECTED and still reports INCOMPLETE.
#: Filtering on registry membership instead would make that exact case
#: silently invisible -- no leg, no INCOMPLETE, nothing -- which is the
#: property this set exists to protect. Do not "simplify" this to a registry
#: intersection.
_DECLARED_CAPABILITY_MODULES: frozenset[str] = frozenset({
    "content-security", "api-access-security", "web-hosting-security",
})


_LEGACY_SECURITY_IDS = frozenset({
    "api-access-security", "content-security", "portable-security-sweeps",
    "python-security", "security-review", "security-verification", "web-hosting-security",
})


def selected_capability_ids(lock: dict[str, Any]) -> list[str]:
    """Return only recorded checks that this verifier recognizes.

    Promises:
    - Select declared checks from current or legacy records independently
      of admission. Raise Degraded on a malformed or missing selection.
    """
    modules = lock.get("modules")
    if not isinstance(modules, list) or any(not isinstance(m, str) for m in modules):
        raise Degraded("install lockfile modules field is malformed")
    if "security" in lock:
        selection = lock["security"]
        if not isinstance(selection, dict) or set(selection) != {"checks"}:
            raise Degraded("install lockfile security checks record is malformed")
        selected = selection["checks"]
        if (not isinstance(selected, list)
                or any(not isinstance(m, str) or m not in _LEGACY_SECURITY_IDS
                       for m in selected)
                or selected != sorted(set(selected))):
            raise Degraded("install lockfile security checks are malformed")
    else:
        files = lock.get("files")
        has_launcher = isinstance(files, list) and any(
            isinstance(row, dict) and row.get("dst") == _LAUNCHER_REL for row in files)
        if "security" in modules or has_launcher or not (_LEGACY_SECURITY_IDS & set(modules)):
            raise Degraded("install lockfile has no authoritative security checks record")
        selected = modules
    return sorted(set(selected) & _DECLARED_CAPABILITY_MODULES)
