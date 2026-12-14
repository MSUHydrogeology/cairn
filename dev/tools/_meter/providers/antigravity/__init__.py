# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Evidence available from this built-in reader.

Promises:
- Describe supported launch and log formats independently of enabled accounts.
"""

NAME = "antigravity"  # vendor-ok: registered input format
LAUNCH = "child"
COPIED_HISTORY = False
CONVERSATIONS = True
WORKDIR_MAPS = False
INFERRED_REASON = "antigravity_project_inferred"
UNATTRIBUTED_REASON = "antigravity_unattributed"
