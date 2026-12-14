# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""Parse Python source for graph and outline readers without loading project code."""

import ast
import warnings


def parse_source(source):
    """Parse supplied Python bytes or text as one module.

    Promises:
    - Return the Python syntax tree for valid input. The caller treats it as read-only.
    - Raise the parser's error on invalid input. Run no project code.
    """
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return ast.parse(source)
