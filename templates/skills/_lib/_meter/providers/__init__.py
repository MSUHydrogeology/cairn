# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Fixed readers for approved sources, including records left by earlier configurations.

Promises:
- Expose the registered readers and dispatch operations for current and saved records.
"""

from . import antigravity, claude, codex  # vendor-ok: built-in input formats
from .registry import (
    TOOLS, copied_history, inferred_project_reasons, provider_for,
    unattributed_reason, verify_forks,
)
