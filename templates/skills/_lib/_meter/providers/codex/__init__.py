# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Evidence available from this built-in reader.

Promises:
- Describe supported launch and log formats independently of enabled accounts.
"""

NAME = "codex"  # vendor-ok: registered input format
LAUNCH = "call"
COPIED_HISTORY = True
RESUME_HEADER = True
CONVERSATIONS = False
WORKDIR_MAPS = True
