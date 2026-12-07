# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors
"""The solver imports from this project in the test environment.

Guards:
- groundwater.solve
"""

from groundwater import solve


def test_import():
    assert callable(solve)
