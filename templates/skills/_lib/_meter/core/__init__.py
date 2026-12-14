# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Meter's shared rules for collection, assignment, accounting and reporting.

Promises:
- Accept normalized observations from built-in readers through facts.read_records.
- Keep file access, counting and pricing under the same rules for every source.
"""
