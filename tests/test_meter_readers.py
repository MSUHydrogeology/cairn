# Test host: posix
# SPDX-License-Identifier: MIT
"""How the Meter's provider readers attribute a mapped Windows folder label.

A label named in the folder map attributes a record only when the record came from the
source root the map names; from any other root it stays unattributed. The Antigravity walk
lists only the log at its fixed path and skips links, and the line stream yields whole lines
and ends with a reason rather than raising.

Guards:
- dev.tools._meter.providers.codex.reader.Reader.decode
- dev.tools._meter.core.facts.read_records
- dev.tools._meter.core.linereader.enumerate_conversations
- dev.tools._meter.core.linereader.ApprovedLineStream
- dev/tools/_meter/core/config.py::Unavailable

"""

import io
import os
import runpy

import pytest

from tests.meter_support import AG_CONVERSATION, LABEL, MAP, METER, REMOTE, codex_log

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def test_a_mapped_label_in_a_record_from_an_unapproved_root_stays_unattributed(tmp_path):
    namespace = runpy.run_path(str(METER), run_name="meter_map_test")
    root = tmp_path / "approved-logs"
    config = {"version": 1, "enabled": True,
              "sources": [{"alias": "codex-source", "tool": "codex", "root": str(root)}],
              "projects": [{"alias": "sample", "path": str(tmp_path / "p"), "remote": REMOTE}],
              "workdir_maps": [MAP]}
    log = codex_log(LABEL)

    def attributed(source_root):
        batch = namespace["read_records"]("codex", io.BytesIO(log).readlines(), config=config,
                                          source_aliases=["codex-source"],
                                          source_root=str(source_root))
        return [event for event in batch["events"] if event.get("project_alias")]

    assert len(attributed(root)) == 1                           # known positive
    assert attributed(tmp_path / "unapproved-logs") == []


def _antigravity_log(root, conversation, data=b'{"input_tokens": 1}\n'):
    logs = root / "brain" / conversation / ".system_generated" / "logs"
    logs.mkdir(parents=True)
    (logs / "transcript.jsonl").write_bytes(data)
    return logs / "transcript.jsonl"


def test_the_antigravity_walk_lists_only_the_fixed_log_path_and_skips_links(tmp_path):
    namespace = runpy.run_path(str(METER), run_name="meter_walk_test")
    walk, unavailable = namespace["enumerate_conversations"], namespace["Unavailable"]
    provider = namespace["providers"].provider_for("antigravity")
    root = tmp_path / "antigravity-logs"
    root.mkdir()
    assert walk(root, provider=provider) == ([], 0, False)                                    # no brain/ folder: no files
    plain, linked_log, linked_folder = (AG_CONVERSATION, AG_CONVERSATION[:-1] + "e",
                                        AG_CONVERSATION[:-1] + "f")
    _antigravity_log(root, plain)
    (root / "brain" / plain / "notes.jsonl").write_bytes(b"{}\n")         # beside the log: not listed
    target = _antigravity_log(tmp_path / "elsewhere", plain)
    (root / "brain" / linked_log / ".system_generated" / "logs").mkdir(parents=True)
    (root / "brain" / linked_log / ".system_generated" / "logs" / "transcript.jsonl").symlink_to(target)
    (root / "brain" / linked_folder).symlink_to(tmp_path / "elsewhere" / "brain" / plain,
                                                target_is_directory=True)
    (root / "brain" / "not-a-conversation").mkdir()
    files, _entries, waiting = walk(root, provider=provider)
    assert [name for name, _ in files] == [
        f"brain/{plain}/.system_generated/logs/transcript.jsonl",
        f"brain/{linked_log}/.system_generated/logs/transcript.jsonl"]
    assert files[0][1]["size"] > 0 and files[1][1] is None and not waiting  # a linked log carries no metadata
    (tmp_path / "linked-root").symlink_to(root, target_is_directory=True)
    for refused in (tmp_path / "missing-root", tmp_path / "linked-root", target):
        with pytest.raises(unavailable):
            walk(refused, provider=provider)



@pytest.mark.parametrize("case", ["whole", "torn-tail", "over-budget", "linked", "linked-folder", "piece"])
def test_the_line_stream_yields_whole_lines_and_ends_with_a_reason_instead_of_raising(tmp_path, case):
    namespace = runpy.run_path(str(METER), run_name="meter_stream_test")
    root = tmp_path / "logs"
    (root / "day").mkdir(parents=True)
    data = b'{"a": 1}\n{"b": 2}\n'
    (root / "day" / "log.jsonl").write_bytes(data + (b'{"torn"' if case == "torn-tail" else b""))
    relative, options, budget = "day/log.jsonl", {}, 1024
    if case == "over-budget":
        budget = 4
    elif case == "linked":
        (root / "day" / "linked.jsonl").symlink_to(root / "day" / "log.jsonl")
        relative = "day/linked.jsonl"
    elif case == "linked-folder":
        (root / "linked-day").symlink_to(root / "day", target_is_directory=True)
        relative = "linked-day/log.jsonl"
    elif case == "piece":
        options = {"piece": True, "max_lines": 1}
    stream = namespace["ApprovedLineStream"](str(root), relative, budget, **options)
    lines = list(stream)
    expected = {"whole": (data.splitlines(keepends=True), None),
                "torn-tail": (data.splitlines(keepends=True), "partial_tail"),
                "over-budget": ([], "source_budget_exceeded"),
                "linked": ([], "source_read_unavailable"),
                "linked-folder": ([], "source_read_unavailable"),
                "piece": (data.splitlines(keepends=True)[:1], None)}[case]
    assert (lines, stream.terminal_reason) == expected
    if case == "piece":
        assert stream.limit_stop
