#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Local security-verification dispatcher -- the optional evidence router.

Runs **no check itself**. It reads which security capabilities the adopter
has installed, looks each up in a **source-owned registry** (module-level
``registry._REGISTRY`` -- no adopter file can add, steer, or widen an entry),
runs that capability's own ``local`` runner as a child process under a
hardened, minimal-environment, bounded invocation, validates what comes
back against the registry entry's own declared schema, and prints one
aggregate verdict. Standard library only; ships verbatim (byte-for-byte,
hash-pinned by the install lockfile) to an adopter's ``dev/tools/`` directory,
so it never imports Cairn's own ``install/`` engine tooling -- an adopter
tree never has one.

Deliberately NOT representable, by construction rather than by runtime
refusal: a ``deployed``, ``credentialed``, ``active``, or otherwise unknown
evidence mode. ``evidence_mode`` is a closed two-member set
(``{"offline", "loopback"}``); the CLI's own ``mode`` argument accepts only
``"local"``.

Exit ladder (reused from
``templates/modules/team-gated/_security/audit/__init__.py``'s precedent,
precedence ``DEGRADED > FINDINGS > INCOMPLETE > CLEAN``, plus a fifth,
distinct state):

* ``0``  CLEAN -- every selected capability's local leg is admitted and
  reports no finding.
* ``5``  INCOMPLETE -- a selected capability has no admitted local registry
  entry (unsupported at this Cairn version), or a leg's own contract reports
  incomplete coverage.
* ``10`` FINDINGS -- an admitted leg reports a finding.
* ``20`` DEGRADED -- a binding check failed (missing/mismatched digest,
  symlinked runner or policy, unrecognized lockfile-record key, missing
  lockfile record), or a child could not be trusted to have run cleanly
  (timeout, output over the byte cap, invalid UTF-8/JSON, a result whose
  identifying fields disagree with the registry entry, an exit code that
  disagrees with its declared result).
* ``NOT_APPLICABLE`` (exit ``0``, a *distinct* state from CLEAN) -- no
  installed capability has an admitted local registry entry. It means "no
  security evidence was gathered", never "nothing is wrong", and the human
  and machine output are both contractually forbidden from using words that
  claim coverage (``CLEAN``, ``secure``, ``passed security``, ``verified``,
  ``no vulnerabilities``).

Command separation is not actor authentication (recorded in full in this
module's shipped doctrine, ``security.md``, and in
``install/SAFETY.md``): a shell process cannot prove who invoked it, and an
agent with the operator's terminal and credentials could run any script
directly. This dispatcher's authority is strictly narrowing -- it can only
ever refuse or downgrade, never grant a capability an adopter file did not
already select and Cairn's own registry did not already admit.

Promises:
- Reports a capability it does not recognize as incomplete, and launches no
  child for it.
- Degrades a leg without launching its runner when the runner or policy
  digest does not match.
- Degrades, before the runner launches, when the interpreter binding has
  been tampered with.
- Reports a misbehaving or timed-out child as degraded, and prints nothing
  raw from it.
- Excludes proxies and unrelated or deployed credentials. Only the API
  child receives credentials named by its validated local policy.
- With no capability selected, prints the not-applicable line, exits 0 and
  claims no security coverage.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from typing import Any

PACKAGE_FILES = ("__init__.py", "registry.py", "binding.py", "child.py", "results.py")
# The loader supplies command_source_paths and load_network_policy.

_REPO_ROOT = __cairn_startup_api__["repo_root"]()

from . import binding, child, registry, results
from .registry import CLEAN, DEGRADED, FINDINGS, INCOMPLETE, Degraded, RegistryEntry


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

def _evaluate_capability(module_id: str, repo_root: Path,
                          records: dict[str, Any]) -> dict[str, Any]:
    """Evaluate one selected capability's local leg end to end. Never
    raises: every failure mode maps to a leg dict carrying an ``aggregate``
    int."""
    entry = registry._REGISTRY.get(module_id)
    if entry is None:
        return {
            "module_id": module_id, "aggregate": INCOMPLETE,
            "aggregate_label": "INCOMPLETE",
            "detail": results.safe_render(
                f"{module_id!r} is selected but has no admitted local "
                "security-verification registry entry"),
            "evidence_mode": None, "child_launched": False,
            "runner_digest": None, "policy": None,
        }

    command = registry._CHECK_COMMANDS.get(module_id)
    if command is None:
        return results.degraded_leg(entry, "no fixed child command", child_launched=False)
    try:
        sources = binding.bind_runner(entry, records, repo_root, command)
    except Degraded as exc:
        return results.degraded_leg(entry, exc.reason, child_launched=False)
    runner_digest = "sha256:" + hashlib.sha256(
        sources[entry.runner_repository_path]).hexdigest()

    try:
        policy_report = binding.bind_policy(entry, records, repo_root)
    except Degraded as exc:
        return results.degraded_leg(entry, exc.reason, child_launched=False,
                                    runner_digest=runner_digest)

    credential_names: tuple[str, ...] = ()
    if module_id == "api-access-security":
        try:
            credential_names = binding.load_api_local_credential_names(
                repo_root, sources)
        except Degraded as exc:
            return results.degraded_leg(entry, exc.reason, child_launched=False,
                                        runner_digest=runner_digest,
                                        policy=policy_report)
    try:
        result, out_bytes = child.run_child(
            entry, repo_root, sources, command, credential_names)
    except __cairn_process__.ProcessError as exc:
        incomplete = str(exc) == "process-or-cleanup-incomplete"
        reason = "child cleanup incomplete" if incomplete else "isolated child could not start"
        return results.degraded_leg(entry, reason, child_launched=incomplete,
                                    runner_digest=runner_digest, policy=policy_report)
    except (OSError, Degraded):
        return results.degraded_leg(entry, "isolated child could not start",
                                    child_launched=False, runner_digest=runner_digest,
                                    policy=policy_report)

    return results.validate_reply(entry, result, out_bytes, runner_digest, policy_report)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    """Promises:
    - Accepts local verification only.
    """
    parser = argparse.ArgumentParser(
        prog="security.py verify",
        description="Local security-verification dispatcher.")
    parser.add_argument(
        "mode", choices=("local",),
        help="Evidence mode to run. Only 'local' is a valid choice at v1 -- "
             "'deployed' is not representable, by construction, not by "
             "runtime refusal.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Promises:

    - Aggregate the local checks for the selected installed security capabilities.
    - Distinguish an empty selection from incomplete installed or child-check evidence.
    """
    build_arg_parser().parse_args(argv)  # validates 'local'; unused further

    lock = binding.load_lockfile()
    if lock is None:
        if not registry._REGISTRY:
            # No selected capability can be established without a lockfile;
            # preserve NOT_APPLICABLE only when no source-owned entry exists.
            return results.print_not_applicable(
                "no selected local security capability (install lockfile "
                "unavailable; the shipped registry is empty regardless)")
        return results.print_result(results.build_report([{
            "module_id": None, "aggregate": DEGRADED,
            "aggregate_label": "DEGRADED",
            "detail": "install lockfile unavailable; cannot establish the "
                      "installed capability roster",
            "evidence_mode": None, "child_launched": False,
            "runner_digest": None, "policy": None,
        }]))

    try:
        capability_ids = registry.selected_capability_ids(lock)
        if not capability_ids:
            return results.print_not_applicable("no selected local security capability")
        records = binding.records_by_dst(lock)
    except Degraded as exc:
        return results.print_result(results.build_report([{
            "module_id": None, "aggregate": DEGRADED,
            "aggregate_label": "DEGRADED", "detail": results.safe_render(exc.reason),
            "evidence_mode": None, "child_launched": False,
            "runner_digest": None, "policy": None,
        }]))
    legs = [
        _evaluate_capability(module_id, _REPO_ROOT, records)
        for module_id in capability_ids
    ]
    return results.print_result(results.build_report(legs))
