# Test host: posix
# SPDX-License-Identifier: MIT
"""What the Meter's configuration reader accepts and refuses.

The consent file's reader settings take their defaults when absent and refuse a
value the reader cannot use, and a bad Windows folder map makes the whole file invalid.
A config file is read only when it is plain, unlinked and within its size limit.

Guards:
- dev.tools._meter.providers.antigravity.settings.validate_settings
- dev.tools._meter.core.config.validate_config_bytes
- dev.tools._meter.core.config.read_account_json
- dev/tools/meter.py
- dev/tools/_meter/core/config.py::Unavailable

Whole-file guard reasons:
dev/tools/meter.py — computed-load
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
    assert validate(json.dumps(base).encode())["tools"]["antigravity"]["cache_read_field"] == "cache_read_tokens"
    base["tools"] = {"antigravity": {"cache_read_field": None}}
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


@pytest.mark.parametrize("case", ["plain", "missing-ok", "missing", "linked", "hard-linked", "oversized",
                                  "linked-folder"])
def test_a_config_file_is_read_only_when_plain_unlinked_and_within_its_limit(tmp_path, case):
    namespace = runpy.run_path(str(METER), run_name="meter_cfg_test")
    read, unavailable = namespace["read_account_json"], namespace["Unavailable"]
    real = tmp_path / "real"
    real.mkdir()
    (real / "meter.json").write_bytes(b"{}")
    path, root, limit = real / "meter.json", None, 16
    if case in ("missing-ok", "missing"):
        path = real / "absent.json"
    elif case == "linked":
        path = real / "linked.json"
        path.symlink_to(real / "meter.json")
    elif case == "hard-linked":
        os.link(real / "meter.json", tmp_path / "second-name")
    elif case == "oversized":
        limit = 1
    elif case == "linked-folder":
        (tmp_path / "through").symlink_to(real, target_is_directory=True)
        path, root = tmp_path / "through" / "meter.json", tmp_path
    if case == "plain":
        assert read(path, limit, missing_ok=False) == b"{}"
    elif case == "missing-ok":
        assert read(path, limit, missing_ok=True) is None
    else:
        with pytest.raises(unavailable) as refused:
            read(path, limit, missing_ok=False, reason="config_invalid", root=root)
        assert refused.value.reason == "config_invalid"
