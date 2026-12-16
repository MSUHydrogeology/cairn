# Test host: posix
# SPDX-License-Identifier: MIT
"""How the Meter ties a reply to a plan step from the work log.

A verified launch keeps its original step across parent switches. An explicit
end stops inheritance even if the parent later starts a different step.
The stage read follows a linked project root
but refuses a linked folder or file below it, and an append to the log while it is
read does not drop the capture.

Guards:
- dev.tools._meter.core.stages.capture_project_stages
- dev/tools/meter.py
- dev.tools._meter.core.stages.assign_reply

Whole-file guard reasons:
dev/tools/meter.py — computed-load
"""

import os
import runpy
from datetime import datetime, timezone

import pytest

from tests.meter_support import CLAUDE_SESSION, METER, Setup, run_key

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def test_a_verified_launch_keeps_its_step_until_an_explicit_end():
    assign = runpy.run_path(str(METER), run_name="meter_stage_test")["assign_reply"]
    record = {"run_scope": "child", "run_key": "child", "run_kind": "subagent",
              "source_aliases": ["local"], "reasons": [],
              "delegation": {"parent_scope": "parent", "started_at": "2026-12-02T10:00:00Z"}}
    start = datetime(2026, 12, 2, 10, tzinfo=timezone.utc)
    stages = {("proj", "parent"): [
        (start, "planA", "s1"),
        (start.replace(second=10), "planB", "s2"),
        (start.replace(second=20), "planB", "cairn-internal/archive-stage-end"),
        (start.replace(second=30), "planC", "s3")]}
    sources = {"local": "codex"}
    assert assign("proj", record, start.replace(second=15), stages, sources)[:3] == ("tied", "planA", "s1")
    assert assign("proj", record, start.replace(second=35), stages, sources)[0] == "untied"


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
    kernel = capture.__globals__["session_kernel"]()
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
