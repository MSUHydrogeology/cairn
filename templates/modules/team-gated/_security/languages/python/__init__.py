#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate and audit Python source and dependency evidence."""
from __future__ import annotations

from .. import AuditDegraded
from .bandit import BanditPolicy, load_bandit_policy, run_bandit_pass
from .dependencies import (
    Coverage, active_pip_audit_version, classify_pip_audit_output,
    pip_audit_argv, run_pip_audit_pass,
)
from .packages import (
    CondaScope, LocalBuilds, annotate_reachability, conda_non_coverage,
    installed_distribution_names, local_build_disposition, resolve_declared_closure,
    survey_local_builds, validate_python_package,
)

AUDIT_TITLE = "Cairn python-security self-audit (tripwire, not proof)"


def prepare_checks(repo_root, lock, *, run_tool, dependency_run, allow_egress,
                   environment_description):
    """Promises:
    - Validates the recorded Python package before preparing any check.
    - Returns the source and dependency checks for caller-owned execution.
    """
    pkg = validate_python_package(repo_root, lock)

    def dependency():
        return run_pip_audit_pass(
            repo_root, allow_egress=allow_egress, run_tool=dependency_run,
            environment_description=environment_description, python_package=pkg)

    return (
        f"python_package = {pkg.relative_to(repo_root.resolve())}",
        ("bandit", lambda: run_bandit_pass(pkg, repo_root, run_tool=run_tool)),
        ("pip-audit", dependency),
    )
