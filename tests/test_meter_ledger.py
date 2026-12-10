# SPDX-License-Identifier: MIT
"""The Meter's ledger lock.

A live holder keeps the lock busy, so a second refresh is refused rather than taking
it over, and a long run renews its lease.

Guards:
- dev/tools/_meter/ledger.py
- dev/tools/_meter/config.py
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/_meter/ledger.py — the test takes, renews and releases the lock this file holds.
dev/tools/_meter/config.py — the lock is taken through the kernel and the `Unavailable` refusal this file defines.
dev/tools/meter.py — the test loads the launcher with `runpy` and calls the names it forwards.
"""

import json
import os
import runpy

import pytest

from tests.meter_support import METER

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def test_the_ledger_lock_is_busy_for_a_live_holder_and_renewed_by_a_long_run(tmp_path, monkeypatch):
    """Promises:

    - A second refresh is refused with ledger_busy while a live process holds the ledger lock, and never takes it over.
    - The lock file is private to its owner, a long run renews its lease, and releasing it removes the file.
    """
    namespace = runpy.run_path(str(METER), run_name="meter_lock_test")
    take, release, beat = namespace["_take_lock"], namespace["_release_lock"], namespace["_beat"]
    area = tmp_path / "meter"
    area.mkdir(mode=0o700)
    held = take(area)
    assert ((area / "ledger.lock").stat().st_mode & 0o777) == 0o600
    with pytest.raises(namespace["Unavailable"]) as busy:   # this process is alive: never taken over
        take(area)
    assert busy.value.reason == "ledger_busy"
    first = json.loads((area / "ledger.lock").read_text())["heartbeat_at"]
    namespace["_LEASE"]["beat"] -= 61   # a minute has passed since the last renewal
    beat()
    assert json.loads((area / "ledger.lock").read_text())["heartbeat_at"] >= first
    release(held)
    assert not (area / "ledger.lock").exists()
