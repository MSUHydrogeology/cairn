# SPDX-License-Identifier: MIT
"""How the Meter ties a reply to a plan step from the work log.

A delegated reply stays untied if the parent's step changed during the sub-agent's run
(that it ties to the parent's earlier step is shown by `test_a_child_reply_is_tied_to_the_parent_step_when_both_carry_the_mapped_label` in `test_meter.py`).
The stage read follows a linked project root
but refuses a linked folder or file below it, and an append to the log while it is
read does not drop the capture.

Guards:
- dev/tools/_meter/stages.py
- dev/tools/_meter/config.py
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/_meter/stages.py — every test ties a reply to a step or reads the stages through this file.
dev/tools/_meter/config.py — `stages.py` reads through the kernel and limits this file defines, and the append test patches that kernel.
dev/tools/meter.py — every test loads the launcher with `runpy` and calls the names it forwards.
"""

import os
import runpy
from datetime import datetime, timezone

import pytest

from tests.meter_support import CLAUDE_SESSION, METER, Setup, run_key

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def _delegated_record(started_at):
    return {"run_scope": "child", "run_key": "child", "run_kind": "agent",
            "delegation": {"parent_scope": "parent", "started_at": started_at}}


def test_a_parent_step_change_during_the_subagent_leaves_its_reply_untied():
    """Promises:

    - A reply from a sub-agent is not tied to any plan step when the parent's step changed while the sub-agent ran, so cost is never charged to the wrong step.
    """
    tie = runpy.run_path(str(METER), run_name="meter_tie_test")["_tie_record"]
    stages = {("proj", "parent"): [
        (datetime(2026, 12, 2, 9, 59, tzinfo=timezone.utc), "planA", "s1"),
        (datetime(2026, 12, 2, 10, 0, 10, tzinfo=timezone.utc), "planA", "s2")]}
    reply = datetime(2026, 12, 2, 10, 0, 30, tzinfo=timezone.utc)
    assert tie("proj", _delegated_record("2026-12-02T10:00:00+00:00"), reply, stages)[0] == "untied"


def test_the_stage_read_follows_a_linked_project_root_but_refuses_a_linked_folder_or_file_below_it(tmp_path):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    capture = runpy.run_path(str(METER), run_name="meter_root_test")["capture_project_stages"]
    linked_root = tmp_path / "linked-project"
    linked_root.symlink_to(setup.project, target_is_directory=True)
    stages, _skipped, status = capture({"alias": "sample", "path": str(linked_root)})
    assert status == "captured" and len(stages) == 1
    log = setup.project / "dev/intents.jsonl"
    log_bytes = log.read_bytes()
    real_dev = setup.project / "real-dev"
    (setup.project / "dev").rename(real_dev)
    (setup.project / "dev").symlink_to(real_dev, target_is_directory=True)
    assert capture({"alias": "sample", "path": str(setup.project)}) == ([], 0, "attribution_unavailable")
    (setup.project / "dev").unlink()
    real_dev.rename(setup.project / "dev")
    log.unlink()
    (setup.project / "elsewhere.jsonl").write_bytes(log_bytes)
    log.symlink_to(setup.project / "elsewhere.jsonl")
    assert capture({"alias": "sample", "path": str(setup.project)}) == ([], 0, "attribution_unavailable")


def test_an_append_to_the_work_log_during_the_read_does_not_drop_the_stage_capture(tmp_path):
    """Promises:

    - A step recorded in the work log is still captured when the log grows while the Meter reads it, so a refresh does not lose the step.
    """
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    namespace = runpy.run_path(str(METER), run_name="meter_append_test")
    capture = namespace["capture_project_stages"]
    kernel = capture.__globals__["_kernel"]()
    real, calls = kernel.read_regular_bytes, []

    def changing_once(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("regular file changed during the read")
        return real(*args, **kwargs)

    kernel.read_regular_bytes = changing_once
    try:
        stages, _skipped, status = capture({"alias": "sample", "path": str(setup.project)})
    finally:
        kernel.read_regular_bytes = real
    assert status == "captured" and len(stages) == 1 and len(calls) == 2
