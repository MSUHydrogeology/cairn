#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Validate the shared security network engine before either check runs.

Promises:
- Requires the preloaded network modules to agree on the engine contract.
- Reports an incomplete engine before any policy or credential read.
"""
from __future__ import annotations

PACKAGE_FILES = ("__init__.py", "engine.py", "policy.py", "net.py", "report.py")

from .engine import ENGINE_CONTRACT, ENGINE_MEMBERS, EngineIncomplete, verify_engine_complete
