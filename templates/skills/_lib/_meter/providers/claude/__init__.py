# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Evidence available from this built-in reader.

Promises:
- Describe supported launch and log formats independently of enabled accounts.
"""

NAME = "claude"  # vendor-ok: registered input format
LAUNCH = "nested"
COPIED_HISTORY = False
RESUME_HEADER = False
CONVERSATIONS = False
WORKDIR_MAPS = False
