# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Bind the components of Cairn's local checker.

Promises:
- List the package sources loaded by the local checker so the release
  security scan can check the same files.
"""

PACKAGE_FILES = (
    "__init__.py", "source.py", "report.py", "documents.py", "layout.py",
    "neutrality.py", "redundancy.py",
)

from . import documents, layout, neutrality, redundancy, report, source
