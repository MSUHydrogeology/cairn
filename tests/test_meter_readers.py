# SPDX-License-Identifier: MIT
"""How the Meter's provider readers attribute a mapped Windows folder label.

A label named in the folder map attributes a record only when the record came from the
source root the map names; from any other root it stays unattributed.

Guards:
- dev/tools/_meter/ledger.py::_dedupe_checkpoint_sequence
- dev/tools/_meter/ledger.py::_empty_agent_runs
- dev/tools/_meter/ledger.py::_fork_sequence_compare
- dev/tools/_meter/ledger.py::_fork_sequence_identity
- dev.tools._meter.readers.read_records

"""

import io
import os
import runpy

import pytest

from tests.meter_support import LABEL, MAP, METER, REMOTE, codex_log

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
