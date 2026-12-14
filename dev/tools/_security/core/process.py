#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Anthony Kendall and the Cairn contributors

"""Wait for a caller-owned child with a deadline and a combined output cap."""
from __future__ import annotations

import subprocess
import time
from pathlib import Path


def _combined_size(*paths: Path) -> int:
    total = 0
    for path in paths:
        try:
            total += path.stat().st_size
        except OSError:
            pass
    return total


def wait_bounded(proc, out_p: Path, err_p: Path, timeout_s: float,
                  cap: int, *, poll_s: float) -> tuple[bool, bool]:
    """Wait for the child, bounded in **both** wall clock and captured bytes.

    Promises:
    - Returns timeout and overflow status without stopping or cleaning up the child."""
    deadline = time.monotonic() + timeout_s
    while True:
        try:
            proc.wait(timeout=poll_s)
        except subprocess.TimeoutExpired:
            pass
        else:
            return False, _combined_size(out_p, err_p) > cap
        if _combined_size(out_p, err_p) > cap:
            return False, True
        if time.monotonic() >= deadline:
            return True, False
