#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Check an approved language audit and report each result."""
from __future__ import annotations

import sys
from pathlib import Path

PACKAGE_FILES = ("__init__.py", "preflight.py", "tools.py")
# The loader supplies content, command_source_paths, and this language package.
AuditDegraded = languages.AuditDegraded
plugin_for = languages.plugin_for
_AGG_CLEAN = languages._AGG_CLEAN
_AGG_DEGRADED = languages._AGG_DEGRADED
_AGG_FINDINGS = languages._AGG_FINDINGS
_AGG_INCOMPLETE = languages._AGG_INCOMPLETE

_REPO_ROOT = __cairn_startup_api__["repo_root"]()

from .preflight import (
    integrity_preflight, load_lockfile, required_apparatus_dsts, run_adopted_executable_gate,
)
from .tools import (
    ToolRun, build_child_env, describe_child_env, escape_controls, parse_pass_env, run_tool,
)


# --------------------------------------------------------------------------
# Passes
# --------------------------------------------------------------------------

def run_injection_pass(repo_root: Path, lock: dict) -> tuple[str, int]:
    """Promises:
    - Reports incomplete coverage when the legacy lock omits content scanning.
    - Prints the bound content audit and retains its existing verdict mapping.
    """
    if "security" not in lock and "content-security" not in lock.get("modules", ()):
        print("\n[injection] NOT APPLICABLE -- content-security is not "
              "recorded as installed (incomplete coverage).")
        return "not-applicable", _AGG_INCOMPLETE
    runner = content
    if not callable(getattr(runner, "audit", None)) or not callable(
            getattr(runner, "print_summary", None)):
        raise AuditDegraded("bound content scanner has no audit mode")
    code, files, all_flags, new_flags, stale = runner.audit(repo_root)
    runner.print_summary(code, files, all_flags, new_flags, stale)
    if code in (0, 1):
        return f"content-scan:{code}", _AGG_CLEAN     # advisory findings
    return f"content-scan:{code}", _AGG_DEGRADED      # 2 scan-fail / 3 stale


# --------------------------------------------------------------------------
def aggregate_tier(tiers: list[int]) -> int:
    """The aggregate is the **worst** tier any pass contributed.

    Precedence is degraded > findings > incomplete > clean, which -- because
    the constants ascend 0 < 5 < 10 < 20 -- is exactly ``max``. Extracted from
    ``main`` so the precedence half of the "aggregate space is unchanged" fence
    is checkable by a test rather than promised: swapping ``max`` for ``min``,
    or for last-tier-wins, changes **no constant** and would otherwise pass
    unnoticed.

    Promises:
    - Returns the most severe audit tier.
    """
    return max([_AGG_CLEAN, *tiers])


def _banner(text: str) -> None:
    print(f"\n{'=' * (len(text) + 8)}\n=== {text} ===\n{'=' * (len(text) + 8)}")


def main(argv: list[str] | None = None) -> int:
    """Promises:

    - Verify the apparatus before running content, language or installed-source checks.
    - Preserve the per-check order and the aggregate verdict.
    - Distinguish incomplete evidence from a completed audit and require opt-in for network access.
    """
    args = sys.argv[1:] if argv is None else argv
    allow_egress = ("--allow-network" in args)
    passthrough_env = parse_pass_env(args)

    def run_dependency(argv, *, label):
        return run_tool(argv, label=label, env=build_child_env(passthrough_env))

    plugin = plugin_for()
    _banner(plugin.AUDIT_TITLE)
    print(f"interpreter: {sys.executable}\nrepo root:  {_REPO_ROOT}")
    print("Self-audit of a TRUSTED tree only -- not an untrusted-PR reviewer; "
          "a clean result is a tripwire, not a proof.")

    statuses: list[tuple[str, str]] = []
    tiers: list[int] = []

    # SR-1 integrity preflight + installed-state -- DEGRADED short-circuits.
    try:
        lock = load_lockfile()
        integrity_preflight(_REPO_ROOT, lock)
        description, source_check, dependency_check = plugin.prepare_checks(
            _REPO_ROOT, lock, run_tool=run_tool,
            dependency_run=run_dependency,
            allow_egress=allow_egress,
            environment_description=describe_child_env(passthrough_env))
    except AuditDegraded as exc:
        print(f"\n[preflight] DEGRADED -- {exc}", file=sys.stderr)
        _banner("summary")
        print("preflight: DEGRADED (fail-closed; no passes ran)")
        return _AGG_DEGRADED
    statuses.append(("preflight", "ok"))
    print(f"\n[preflight] OK -- apparatus verified against the lockfile; {description}")

    for label, fn in (
        ("injection", lambda: run_injection_pass(_REPO_ROOT, lock)),
        source_check,
        ("adopted-exec", lambda: run_adopted_executable_gate(_REPO_ROOT, lock)),
        dependency_check,
    ):
        _banner(label)
        try:
            status, tier = fn()
        except AuditDegraded as exc:
            print(f"[{label}] DEGRADED -- {exc}", file=sys.stderr)
            status, tier = f"{label}:degraded", _AGG_DEGRADED
        statuses.append((label, status))
        tiers.append(tier)

    _banner("summary")
    for label, status in statuses:
        print(f"  {label:14s} {status}")
    aggregate = aggregate_tier(tiers)
    tier_name = {_AGG_CLEAN: "CLEAN (tripwire, not proof)",
                 _AGG_INCOMPLETE: "INCOMPLETE COVERAGE -- no findings, but a "
                                  "selected pass did not run (enable it or "
                                  "narrow scope for a clean 0)",
                 _AGG_FINDINGS: "FINDINGS (blocking)",
                 _AGG_DEGRADED: "DEGRADED / UNAVAILABLE / TAMPER"}[aggregate]
    print(f"\naggregate exit {aggregate}: {tier_name}")
    return aggregate
