#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Fixed language selection for the security audit.

Promises:
- Resolves only source-owned language IDs.
"""
from __future__ import annotations

# Aggregate exit tiers -- a DISTINCT space (never collides with a component's
# 0/1/2/3 or 127). Precedence: degraded > findings > incomplete > clean.
_AGG_CLEAN = 0
_AGG_INCOMPLETE = 5     # ran, no findings, but a selected pass did not fully run
_AGG_FINDINGS = 10
_AGG_DEGRADED = 20


class AuditDegraded(Exception):
    """Promises:
    - Represents an audit failure that precludes clean evidence.
    """


def plugin_for(language: str):
    """Promises:
    - Returns the installed plugin for a known language, or refuses it.
    """
    if language == "python":
        from . import python
        return python
    raise AuditDegraded("unsupported audit language")
