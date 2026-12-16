#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate the shared security network engine before either check runs.

Promises:
- Requires the preloaded network modules to agree on the engine contract.
- Reports an incomplete engine before any policy or credential read.
"""
from __future__ import annotations

#: Engine contract version.  Every member declares it; a member that disagrees
#: is a partial or mixed install and is refused rather than run.
ENGINE_CONTRACT = "1"

#: The complete member set.  ``__init__.py`` is included because a copy of the
#: engine that lost its package marker is not importable at all, and naming it
#: keeps this list the single answer to "what does a complete engine contain".
PACKAGE_FILES = ("__init__.py", "policy.py", "net.py", "report.py")
ENGINE_MEMBERS = PACKAGE_FILES

_ENGINE_INCOMPLETE_CODE = "engine_incomplete"


class EngineIncomplete(RuntimeError):
    """A member is absent, is not a regular file, or declares a wrong contract.

    Carries the same ``code`` / ``reason`` pair as
    :class:`~._security.network.report.SecurityRefusal` so a facade's refusal
    handler treats the two uniformly.  It is defined here rather than in
    ``report.py`` for a load-bearing reason: ``report.py`` is itself one of the
    members that can be missing, so the exception raised when it is missing
    cannot live in it.

    Promises:
    - Carries a fixed reason for incomplete engine evidence.
    """

    code = _ENGINE_INCOMPLETE_CODE

    def __init__(self, reason: str = "member_absent") -> None:
        self.reason = reason
        super().__init__(f"{_ENGINE_INCOMPLETE_CODE}:{reason}")


def verify_engine_complete() -> str:
    """Verify contract agreement across the fixed, bound source set.  Returns the contract version.

    The facades call this as their first act, ahead of argument parsing, policy
    reading and every credential lookup.  Criterion A-10 executes a facade
    against a copy of the engine with one member removed and requires exit 20
    with no policy read.

    Promises:
    - Returns the engine contract version only when each preloaded module declares
      that version.
    - Raises ``EngineIncomplete`` on absence or contract disagreement.
    """
    try:
        from . import net, policy, report
    except ImportError as exc:
        raise EngineIncomplete("member_absent") from exc

    for module in (net, policy, report):
        if getattr(module, "ENGINE_CONTRACT", None) != ENGINE_CONTRACT:
            raise EngineIncomplete("contract_disagreement")
    return ENGINE_CONTRACT
