# SPDX-License-Identifier: MIT
"""What the Meter's configuration reader accepts and refuses.

The consent file's reader settings take their defaults when absent and refuse a
value the reader cannot use; a bad Windows folder map makes the whole file invalid;
and the ledger is read through a linked account folder.

Guards:
- dev/tools/_meter/config.py
- dev/tools/meter.py

Whole-file guard reasons:
dev/tools/_meter/config.py — every test validates or reads through this file.
dev/tools/meter.py — every test loads the launcher with `runpy` and calls the names it forwards.
"""

import json
import os
import runpy

import pytest

from tests.meter_support import LABEL, MAP, METER, REMOTE

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


def test_reader_settings_come_from_the_consent_file_with_defaults_otherwise():
    namespace = runpy.run_path(str(METER), run_name="meter_cfg_test")
    validate = namespace["validate_config_bytes"]
    base = {"version": 1, "enabled": True, "sources": [], "projects": []}
    assert validate(json.dumps(base).encode())["tools"]["antigravity"]["cache_read_field"] is None
    base["tools"] = {"antigravity": {"cache_read_field": "cache_read_tokens"}}
    assert validate(json.dumps(base).encode())["tools"]["antigravity"]["cache_read_field"] == "cache_read_tokens"
    base["tools"] = {"antigravity": {"cache_read_field": "usage"}}
    with pytest.raises(namespace["Unavailable"]):
        validate(json.dumps(base).encode())


def _base_config(**extra):
    config = {"version": 1, "enabled": True,
              "sources": [{"alias": "codex-source", "tool": "codex", "root": "/logs/codex"},
                          {"alias": "claude-source", "tool": "claude", "root": "/logs/claude"}],
              "projects": [{"alias": "sample", "path": "/work/sample", "remote": REMOTE}]}
    config.update(extra)
    return json.dumps(config).encode()


@pytest.mark.parametrize("maps", [
    pytest.param("text", id="not-a-list"),
    pytest.param([{**MAP, "extra": 1}], id="extra-key"),
    pytest.param([{"source": "codex-source", "workdir": LABEL}], id="missing-key"),
    pytest.param([{**MAP, "source": "nobody"}], id="unknown-source"),
    pytest.param([{**MAP, "source": "claude-source"}], id="source-is-not-codex"),
    pytest.param([{**MAP, "project": "nobody"}], id="unknown-project"),
    pytest.param([{**MAP, "workdir": "/work/other"}], id="not-a-windows-path"),
    pytest.param([{**MAP, "workdir": "C:\\Work\\..\\x"}], id="dotdot-component"),
    pytest.param([{**MAP, "workdir": "/work/sample"}], id="equals-a-project-path"),
    pytest.param([MAP, dict(MAP)], id="repeated-pair"),
    pytest.param([{**MAP, "workdir": "C:\\Work\\n%d" % number} for number in range(65)],
                 id="more-than-64"),
])
def test_a_bad_workdir_map_makes_the_whole_config_invalid(maps):
    namespace = runpy.run_path(str(METER), run_name="meter_cfg_test")
    with pytest.raises(Exception):
        namespace["validate_config_bytes"](_base_config(workdir_maps=maps))


def test_the_ledger_is_read_through_a_linked_account_folder(tmp_path):
    """Promises:

    - The ledger is read when the Meter's account folder is a link, so a person who links that folder keeps their ledger.
    - A ledger file over the read limit is refused rather than read.
    """
    namespace = runpy.run_path(str(METER), run_name="meter_link_test")
    real = tmp_path / "real"
    real.mkdir()
    (real / "ledger.json").write_bytes(b"{}")
    (tmp_path / "meter").symlink_to(real, target_is_directory=True)
    kernel = namespace["_kernel"]()   # the ledger read: a link is followed, a file over its limit is refused
    assert kernel.read_regular_bytes(tmp_path / "meter" / "ledger.json", 100,
                                      root=tmp_path / "meter", follow_links=True) == b"{}"
    with pytest.raises(kernel.RegularFileTooLarge):
        kernel.read_regular_bytes(tmp_path / "meter" / "ledger.json", 1, root=tmp_path / "meter", follow_links=True)
