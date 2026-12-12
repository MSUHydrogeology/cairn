# SPDX-License-Identifier: MIT
"""What a person relies on from the usage meter, exercised through its command line.

A realistic small usage log from each provider is refreshed with consent and has to
land under the right plan and step. Without consent nothing is read. The exported
project file holds no private text. A plan with no recorded stages reports its cost
as unknown and nothing fails.

Guards:
- dev/tools/meter.py
- dev/tools/_meter/report.py
- dev/tools/_meter/readers.py
- dev/tools/_meter/scan.py
- dev/tools/_meter/ledger.py
- dev/tools/_meter/pricing.py
- dev/tools/_meter/stages.py
- dev/tools/_meter/linereader.py
- dev/tools/_meter/config.py
- dev/.cairn/meter-models.json

Whole-file guard reasons:
dev/tools/meter.py — every test drives its `refresh` command and reads the files it writes.
dev/tools/_meter/report.py — the `--report` tests read the report the meter prints and call its grouping.
dev/tools/_meter/readers.py — every provider test reads its log through the readers this file holds.
dev/tools/_meter/scan.py — every test drives `refresh`, which this file runs and answers.
dev/tools/_meter/ledger.py — every test refreshes, reads and checks the ledger this file holds.
dev/tools/_meter/pricing.py — the price-file tests and every weighting test run through this file.
dev/tools/_meter/stages.py — every test ties replies to plan steps through this file.
dev/tools/_meter/linereader.py — every test reads provider logs through the line readers this file holds.
dev/tools/_meter/config.py — every test drives `refresh`, which reads the consent file and the limits this file holds.
dev/.cairn/meter-models.json — a refresh needs the installed model settings.
"""

import builtins
import hashlib
import json
import os
import runpy
import shutil
from datetime import datetime, timezone

import pytest

from tests.meter_support import (
    METER,
    MODELS,
    START,
    WHEN,
    REMOTE,
    PLAN,
    CODEX_THREAD,
    CLAUDE_SESSION,
    AG_CONVERSATION,
    LABEL,
    MAP,
    Setup,
    lines,
    codex_log,
    claude_log,
    antigravity_log,
    write_logs,
    read_export,
    run_meter,
    refresh_after_work,
    run_key,
)

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


PROVIDERS = [
    pytest.param("codex", ("thread", CODEX_THREAD), "C1",
                 {"fresh_input": 12, "cache_read": 8, "cache_write": 0, "output": 4}, id="codex"),
    pytest.param("claude", ("session", CLAUDE_SESSION), "C2",
                 {"fresh_input": 10, "cache_read": 8, "cache_write": 2, "output": 4}, id="claude"),
    pytest.param("antigravity", ("conversation", AG_CONVERSATION), "C3",
                 {"fresh_input": 120, "cache_read": None, "cache_write": None, "output": 30},
                 id="antigravity"),
]


@pytest.mark.parametrize("provider, native, step, kinds", PROVIDERS)
def test_one_provider_log_is_tied_to_its_plan_and_step(
        tmp_path, monkeypatch, capsys, provider, native, step, kinds):
    setup = Setup(tmp_path)
    setup.stage(run_key(provider, *native), step)
    export = refresh_after_work(setup, monkeypatch, capsys, provider)
    row, = export["by_plan_step"]
    assert (row["plan"], row["step"], row["events"]) == (PLAN, step, 1)
    assert row["kinds"] == kinds
    assert export["untied"] is None


def test_all_three_providers_land_in_one_report_with_their_own_steps(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    for provider, native, step, _kinds in (p.values for p in PROVIDERS):
        setup.stage(run_key(provider, *native), step)
    export = refresh_after_work(setup, monkeypatch, capsys, "codex", "claude", "antigravity")
    assert sorted(row["step"] for row in export["by_plan_step"]) == ["C1", "C2", "C3"]
    plan, = export["by_plan"]
    assert (plan["plan"], plan["events"]) == (PLAN, 3)


def test_a_repeat_refresh_does_not_count_the_same_log_twice(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    refresh_after_work(setup, monkeypatch, capsys, "claude")
    code, _out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    export = read_export(setup)
    assert code == 0 and export["by_plan_step"][0]["events"] == 1


def test_log_written_before_the_first_refresh_is_not_counted(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    write_logs(setup, "claude")
    code, _out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    code, _out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    export = read_export(setup)
    assert code == 0 and export["by_plan_step"] == [] and export["untied"] is None


def test_without_a_consent_file_refresh_reads_no_provider_logs(tmp_path, monkeypatch, capsys):
    opened = []
    real_open, real_os_open, real_scandir = builtins.open, os.open, os.scandir

    def spy(real):
        def wrapper(path, *args, **kwargs):
            opened.append(str(path))
            return real(path, *args, **kwargs)
        return wrapper
    monkeypatch.setattr(builtins, "open", spy(real_open))
    monkeypatch.setattr(os, "open", spy(real_os_open))
    monkeypatch.setattr(os, "scandir", spy(real_scandir))

    def reads_of_logs(setup):
        return [path for path in opened if "-logs" in path]

    # Known positive: with consent the same logs are opened.
    consenting = Setup(tmp_path / "with")
    write_logs(consenting, "claude", "codex")
    run_meter(consenting, monkeypatch, capsys, "refresh", "--json", now=START)
    assert reads_of_logs(consenting)
    opened.clear()

    bare = Setup(tmp_path / "without", consent=False)
    write_logs(bare, "claude", "codex")
    code, out = run_meter(bare, monkeypatch, capsys, "refresh", "--json")
    assert json.loads(out)["status"] != "written"
    assert reads_of_logs(bare) == []
    assert not (bare.home / ".cairn/meter").exists() and not bare.export().exists()


def test_exported_project_file_holds_no_private_paths_prompts_or_log_contents(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    refresh_after_work(setup, monkeypatch, capsys, "claude", "codex", "antigravity")
    text = json.dumps(read_export(setup))
    for private in (str(tmp_path), str(setup.home), "account-home", "approved-project",
                    "SECRET-PROMPT", "SECRET-REPLY", "refactor the loader", "session.jsonl",
                    CLAUDE_SESSION, CODEX_THREAD, AG_CONVERSATION, REMOTE, "request-a",
                    "message-a"):
        assert private not in text, private
    assert json.loads(text)["project_alias"] == "sample"


def test_report_prints_counts_without_private_text_and_without_pipe_columns(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    refresh_after_work(setup, monkeypatch, capsys, "claude")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    report = json.loads(out)
    assert code == 0 and report["schema"] == "cairn-meter-report/1"
    assert report["project_alias"] == "sample"
    assert [g["plan"] for g in report["all_by_plan"]] == ["sample-plan"]
    assert report["day_by_tool"][0]["tool"] == "claude"
    assert report["day_by_tool"][0]["replies"] == 1
    assert "SECRET" not in out and CLAUDE_SESSION not in out and str(tmp_path) not in out
    code, text = run_meter(setup, monkeypatch, capsys, "refresh", "--report")
    assert code == 0 and "|" not in text and "sample-plan" in text
    # The Meter writes nothing into the project; the report comes from its ledger.
    assert not setup.export().exists()
    assert list((setup.project / "dev/measurement").iterdir()) == []
    assert "SECRET" not in text and str(tmp_path) not in text and CLAUDE_SESSION not in text
    assert "Coverage: unknown overall" in text


def test_the_report_counts_only_this_checkouts_project_when_two_hold_the_same_plan_name(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    second = tmp_path / "second-project"
    other_remote = "https://example.test/team/second.git"
    for folder in (".git", "dev/measurement"):
        (second / folder).mkdir(parents=True)
    (second / ".git/config").write_text('[remote "origin"]\n\turl = %s\n' % other_remote,
                                        encoding="utf-8")
    (second / "dev/intents.jsonl").write_bytes(b"")
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["projects"].append({"alias": "second", "path": str(second), "remote": other_remote})
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    line = {"event": "stage", "ts": "2026-11-05T11:00:00Z",
            "run": run_key("claude", "session", CLAUDE_SESSION), "plan": PLAN, "step": "C2"}
    with open(second / "dev/intents.jsonl", "ab") as handle:
        handle.write(json.dumps(line).encode() + b"\n")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    (setup.roots["codex"] / "session.jsonl").write_bytes(codex_log(setup.project))
    (setup.roots["claude"] / "session.jsonl").write_bytes(claude_log(second))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    assert code == 0, out
    report = json.loads(out)
    assert report["project_alias"] == "sample"
    assert [(g["plan"], g["replies"]) for g in report["all_by_plan"]] == [("sample-plan", 1)]
    assert [g["tool"] for g in report["day_by_tool"]] == ["codex"]


def test_this_session_counts_its_subagents_and_keeps_unnamed_replies_on_the_reason_line():
    """Promises:

    - The report's this-session block counts the latest session's replies with its sub-agents' replies.
    - A reply the provider does not tie to a session is kept out of that count and named on the reason line, not dropped.
    """
    namespace = runpy.run_path(str(METER), run_name="meter_session_test")
    session_block, build, render = (namespace["_session_block"], namespace["build_report"],
                                    namespace["render_report"])
    kinds = {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 1}

    def entry(minute, run_key, run_kind, run_scope=None, tool="claude", delegation=None):
        event = {"run_key": run_key, "run_kind": run_kind, "run_scope": run_scope,
                 "delegation": delegation,
                 "model": "m", "model_provenance": "selected_context",
                 "effective_model": None, "kinds": dict(kinds)}
        instant = datetime(2026, 11, 5, 12, minute, tzinfo=timezone.utc)
        return (event, tool, instant)
    mine, other = "a" * 64, "b" * 64
    mine_scope = "d" * 64
    events = [
        entry(0, other, "session"),              # an earlier session: not this one
        entry(10, mine, "session", run_scope=mine_scope),  # the latest session starts
        entry(12, "c" * 64, "subagent", run_scope="e" * 64,
              delegation={"parent_scope": mine_scope, "started_at": "2026-11-05T12:00:00Z"}),
        entry(14, None, "unknown", tool="antigravity"),    # no session named, in the window
        entry(20, mine, "session", run_scope=mine_scope),  # the latest session ends
        entry(30, None, "unknown", tool="antigravity"),    # no session named, after the window
    ]
    block = session_block(events, None)
    assert block["named"] is True
    assert sum(row["events"] for row in block["rows"]) == 3
    assert [(row["tool"], row["events"]) for row in block["unnamed_rows"]] == [("antigravity", 1)]
    assert not session_block([entry(5, None, "unknown")], None)["named"]

    aggregate = {"project_alias": "p", "coverage": {"global": "unknown", "reasons": []},
                 "aggregates": [{"week": "2026-W45", "day": "2026-11-05", "tool": "claude",
                                 "model": "m", "tier": "unknown", "plan": None, "step": None,
                                 "tie_status": "untied", "events": 5, "unknown_events": 0,
                                 "kinds": {}, "reference_tokens": {"total": None}}],
                 "session": block}
    report = build(aggregate)
    assert [(g["tool"], g["replies"]) for g in report["session_by_tool"]] == [("claude", 3)]
    assert report["session_unnamed"]["replies"] == 1
    text = render(report)
    assert "This session, by tool, model and tier" in text
    assert "not counted above, 1 replies: the provider names no session" in text
    assert "|" not in text


def test_a_requested_account_is_no_longer_honoured_and_the_report_says_so_once(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["requested_accounts"] = {"claude-source": "someone@example.test"}
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
    export = refresh_after_work(setup, monkeypatch, capsys, "claude")
    assert export["by_plan_step"][0]["events"] == 1      # counted, not set unknown
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report")
    assert code == 0 and out.count("no longer honoured") == 1
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    assert json.loads(out)["notes"] and "no longer honoured" in json.loads(out)["notes"][0]


def test_a_plan_with_no_recorded_stages_has_unknown_cost_and_nothing_fails(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)      # no stage line is ever written
    export = refresh_after_work(setup, monkeypatch, capsys, "claude", "codex")
    assert export["by_plan_step"] == [] and export["by_plan"] == []
    assert export["untied"]["events"] == 2     # the usage is kept, tied to no plan
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    report = json.loads(out)
    assert code == 0
    assert [g["plan"] for g in report["all_by_plan"]] == ["outside plans"]
    assert report["untied"][0]["replies"] == 2


def test_a_malformed_stage_line_is_skipped_and_the_refresh_still_succeeds(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    with open(setup.project / "dev/intents.jsonl", "ab") as handle:
        handle.write(b'{"event":"stage","plan":\n')
    export = refresh_after_work(setup, monkeypatch, capsys, "claude")
    assert export["by_plan_step"] == [] and export["stage_skipped_lines"] >= 1


def test_a_disabled_consent_file_reads_nothing_and_reports_disabled(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["enabled"] = False
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
    write_logs(setup, "claude")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0 and json.loads(out)["status"] == "disabled"
    assert not (setup.home / ".cairn/meter").exists()


def test_bare_status_reports_enabled_separately_from_unavailable(tmp_path, monkeypatch, capsys):
    enabled = Setup(tmp_path / "enabled")
    code_text, out_text = run_meter(enabled, monkeypatch, capsys)
    assert code_text == 5
    assert ("meter: enabled; this command reads only the settings and collects nothing, so usage is unknown here. "
            "Run `meter.py refresh --report` to collect and show it.") in out_text

    code_json, out_json = run_meter(enabled, monkeypatch, capsys, "--json")
    assert code_json == 5
    payload = json.loads(out_json)
    assert payload["schema"] == "cairn-meter-foundation/1"
    assert payload["collection"] == "unavailable"
    assert payload["usage"] and set(payload["usage"].values()) == {"unknown"}

    broken = Setup(tmp_path / "broken")
    broken.write_private(broken.home / ".cairn/meter.json", b"{not valid json")
    code_broken, out_broken = run_meter(broken, monkeypatch, capsys)
    assert code_broken == 5
    assert "meter: unavailable; usage remains unknown for all supported tools" in out_broken


def _ratio(setup, monkeypatch, capsys):
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    return refresh_after_work(setup, monkeypatch, capsys, "claude")


def test_a_project_with_a_price_file_is_weighted_by_it(tmp_path, monkeypatch, capsys):
    export = _ratio(Setup(tmp_path), monkeypatch, capsys)
    assert export["ratio_version"] == json.loads(MODELS.read_bytes())["ratio_version"]


def test_a_project_without_a_price_file_is_counted_and_never_weighted_as_zero(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    (setup.project / "dev/.cairn/meter-models.json").unlink()
    export = _ratio(setup, monkeypatch, capsys)
    assert export["ratio_version"] is None
    assert export["by_plan_step"][0]["events"] == 1
    assert export["by_plan_step"][0]["reference_tokens"]["total"] is None
    assert "models_config_missing" in export["coverage"]["reasons"]


def test_the_account_price_file_and_the_consent_key_are_ignored(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    (setup.project / "dev/.cairn/meter-models.json").unlink()
    setup.write_private(setup.home / ".cairn/meter-models.json", MODELS.read_bytes())
    export = _ratio(setup, monkeypatch, capsys)
    assert export["ratio_version"] is None


@pytest.mark.parametrize("how", ["link", "linked-folder", "tools", "invalid", "oversized"])
def test_a_refused_price_file_is_reported_refused_not_absent(
        tmp_path, monkeypatch, capsys, how):
    setup = Setup(tmp_path)
    target = setup.project / "dev/.cairn/meter-models.json"
    good = json.loads(MODELS.read_bytes())
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    if how == "link":
        (elsewhere / "prices.json").write_bytes(MODELS.read_bytes())
        target.unlink()
        os.symlink(elsewhere / "prices.json", target)
    elif how == "linked-folder":
        (elsewhere / "meter-models.json").write_bytes(MODELS.read_bytes())
        shutil.rmtree(setup.project / "dev/.cairn")
        os.symlink(elsewhere, setup.project / "dev/.cairn")
    elif how == "tools":
        good["tools"] = {"antigravity": {"cache_read_field": "cache_read_tokens"}}
        target.write_text(json.dumps(good), encoding="utf-8")
    elif how == "invalid":
        target.write_text("{", encoding="utf-8")
    else:
        target.write_bytes(b" " * (256 * 1024 + 1))
    export = _ratio(setup, monkeypatch, capsys)
    assert export["ratio_version"] is None
    assert "models_config_refused" in export["coverage"]["reasons"]
    assert "models_config_missing" not in export["coverage"]["reasons"]


def test_each_project_is_priced_by_its_own_file_and_one_without_stays_unpriced(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    second = tmp_path / "second-project"
    for folder in (".git", "dev/measurement"):
        (second / folder).mkdir(parents=True)
    (second / ".git/config").write_text('[remote "origin"]\n\turl = %s\n' % REMOTE, encoding="utf-8")
    (second / "dev/intents.jsonl").write_bytes(b"")
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["projects"].append({"alias": "second", "path": str(second), "remote": REMOTE})
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
    export = _ratio(setup, monkeypatch, capsys)
    assert export["ratio_version"] == json.loads(MODELS.read_bytes())["ratio_version"]
    ledger = json.loads((setup.home / ".cairn/meter/ledger.json").read_text(encoding="utf-8"))
    assert ledger["ratio_version"] is None and ledger["ratio_index"] is None
    assert "models_config_missing" in ledger["coverage"]["reasons"]


def _config_with_maps(setup, maps, extra_sources=()):
    path = setup.home / ".cairn/meter.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    config["sources"].extend(extra_sources)
    config["workdir_maps"] = maps
    setup.write_private(path, json.dumps(config).encode())


def _codex_record_set(setup, root, cwd):
    (root / "session.jsonl").write_bytes(codex_log(cwd))


@pytest.mark.parametrize("cwd, events", [
    pytest.param(LABEL, 1, id="mapped-label"),
    pytest.param("D:\\Other\\Work\\sample", 0, id="other-label-with-the-same-last-folder"),
    pytest.param("c:\\users\\someone\\work\\sample", 0, id="label-is-compared-as-exact-text"),
])
def test_a_mapped_windows_label_attributes_only_that_exact_label(
        tmp_path, monkeypatch, capsys, cwd, events):
    setup = Setup(tmp_path)
    _config_with_maps(setup, [MAP])
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    _codex_record_set(setup, setup.roots["codex"], cwd)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    export = read_export(setup)
    assert sum(row["events"] for row in export["by_plan_step"]) == events
    text = json.dumps(read_export(setup)) + out
    assert "Users" not in text and "someone" not in text and "Other" not in text
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    assert "someone" not in out and "Work" not in out


def test_without_a_map_a_windows_label_is_still_rejected_off_windows(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    _codex_record_set(setup, setup.roots["codex"], LABEL)
    run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    export = read_export(setup)
    assert export["by_plan_step"] == []


@pytest.mark.parametrize("log_in, events", [
    pytest.param("codex", 1, id="the-source-the-label-is-mapped-under"),
    pytest.param("second", 0, id="another-source-with-the-same-label"),
])
def test_a_label_mapped_under_one_source_does_not_attribute_another_sources_record(
        tmp_path, monkeypatch, capsys, log_in, events):
    setup = Setup(tmp_path)
    second = tmp_path / "second-codex-logs"
    second.mkdir()
    _config_with_maps(setup, [MAP], extra_sources=[
        {"alias": "second-source", "tool": "codex", "root": str(second)}])
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    _codex_record_set(setup, {"codex": setup.roots["codex"], "second": second}[log_in], LABEL)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    export = read_export(setup)
    assert sum(row["events"] for row in export["by_plan_step"]) == events


CHILD_THREAD = "019a0000-0000-7000-8000-000000000002"
OTHER_LABEL = "D:\\Other\\Work\\sample"


def _delegation_logs(setup, parent_cwd, child_cwd):
    """A parent thread that spawns a child, and the child's reply, written as two Codex logs."""
    row = lambda stamp, kind, payload: {"type": kind, "timestamp": stamp, "payload": payload}
    usage = {"input_tokens": 20, "cached_input_tokens": 8, "cache_write_input_tokens": 0,
             "output_tokens": 4, "reasoning_output_tokens": 2, "total_tokens": 24}
    parent = lines(
        row(WHEN, "session_meta", {"id": CODEX_THREAD, "session_id": CODEX_THREAD, "source": "cli",
                                   "thread_source": "user", "history_mode": "legacy"}),
        row(WHEN, "turn_context", {"turn_id": "turn-a", "cwd": parent_cwd}),
        row(WHEN, "event_msg", {"type": "collab_agent_spawn_end", "sender_thread_id": CODEX_THREAD,
                                "new_agent_thread_id": CHILD_THREAD, "turn_id": "turn-a"}),
        row(WHEN, "event_msg", {"type": "item_completed", "thread_id": CODEX_THREAD,
                                "turn_id": "turn-a", "started_at_ms": 1793880000000,
                                "completed_at_ms": 1793880001000,
                                "item": {"type": "CommandExecution", "id": "item-a",
                                         "command": ["python", "-m", "pytest", "tests/test_x.py"]}}))
    reply = "2026-11-05T12:00:30Z"
    child = lines(
        row(reply, "session_meta", {
            "id": CHILD_THREAD, "session_id": CODEX_THREAD, "parent_thread_id": CODEX_THREAD,
            "source": {"subagent": {"thread_spawn": {"parent_thread_id": CODEX_THREAD, "depth": 1}}},
            "thread_source": "subagent", "history_mode": "paginated"}),
        row(reply, "turn_context", {"turn_id": "turn-c", "cwd": child_cwd}),
        row(reply, "token_usage_record", {
            "thread_id": CHILD_THREAD, "session_id": CODEX_THREAD, "turn_id": "turn-c",
            "root_turn_id": "turn-c", "response_id": "response-c", "usage": usage,
            "turn_token_usage": usage, "thread_token_usage": usage}))
    root = setup.roots["codex"]
    (root / "parent.jsonl").write_bytes(parent)
    (root / "child.jsonl").write_bytes(child)


def _child_steps(setup, monkeypatch, capsys, parent_cwd):
    """Steps that the child's reply is tied to, after the parent staged step C1 before the spawn."""
    _config_with_maps(setup, [MAP])
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    _delegation_logs(setup, parent_cwd, LABEL)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    export = read_export(setup)
    return [row["step"] for row in export["by_plan_step"] if row["events"]], export


def test_a_child_reply_is_tied_to_the_parent_step_when_both_carry_the_mapped_label(
        tmp_path, monkeypatch, capsys):
    steps, _export = _child_steps(Setup(tmp_path), monkeypatch, capsys, LABEL)
    assert steps == ["C1"]


@pytest.mark.parametrize("resumed", [False, True], ids=["untied", "resumed"])
def test_ended_child_stage_never_falls_back_to_the_active_parent(tmp_path, monkeypatch, capsys, resumed):
    setup = Setup(tmp_path)
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "parent")
    child = run_key("codex", "thread", CHILD_THREAD)
    setup.stage(child, "archive")
    setup.stage(child, "cairn-internal/archive-stage-end", when="2026-11-05T12:00:10Z")
    if resumed:
        setup.stage(child, "follow-up", when="2026-11-05T12:00:20Z")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    _delegation_logs(setup, str(setup.project), str(setup.project))
    parent_log = setup.roots["codex"] / "parent.jsonl"
    with parent_log.open("ab") as handle:
        handle.write(codex_log(setup.project).splitlines(keepends=True)[-1])
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    report = read_export(setup)
    expected = {"parent": 1, "follow-up": 1} if resumed else {"parent": 1}
    assert {row["step"]: row["events"] for row in report["by_plan_step"]} == expected
    assert report["untied"] is None if resumed else report["untied"]["events"] == 1


def test_a_child_reply_is_not_tied_when_the_parent_label_is_not_mapped(
        tmp_path, monkeypatch, capsys):
    steps, _export = _child_steps(Setup(tmp_path), monkeypatch, capsys, OTHER_LABEL)
    assert "C1" not in steps


def test_refresh_drops_provider_timing_and_preserves_usage(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    steps, export = _child_steps(setup, monkeypatch, capsys, LABEL)
    assert steps == ["C1"]
    assert export["wait"]["observed"] is None

    ledger_path = setup.home / ".cairn/meter/ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert ledger["waits"] == []

    # A valid pre-retirement ledger and aggregate with a measured command.
    ledger["waits"] = [{
        "wait_key": "1" * 64, "source_aliases": ["codex-source"],
        "occurrences": [{"file_key": "2" * 64, "generation": 1, "line": 1}],
        "thread_key": "3" * 64, "session_key": "4" * 64,
        "session_digest": "5" * 8, "turn_key": "6" * 64,
        "root_turn_key": "6" * 64, "lineage_key": None,
        "project_alias": "sample", "project_association": "current_local_verified",
        "ownership": "proven", "classification": "pytest",
        "started_at_ms": 1793880000000, "completed_at_ms": 1793880001000,
        "model": None, "model_provenance": "unknown", "reasons": [],
        "run_key": None, "run_kind": "unknown", "run_scope": None, "delegation": None,
    }]
    Setup.write_private(ledger_path, json.dumps(ledger).encode())

    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--report", "--json")
    assert code == 0, out
    assert json.loads(out)["schema"] == "cairn-meter-report/1"
    updated = json.loads(ledger_path.read_text(encoding="utf-8"))
    assert updated["waits"] == []
    for key in ("events", "cursors", "stages", "daily"):
        assert updated[key] == ledger[key]

    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--recover-recent", "--report", "--json")
    assert code == 0, out
    assert json.loads(out)["schema"] == "cairn-meter-report/1"


@pytest.mark.parametrize("number", ["6", "7", "8"])
def test_a_ledger_of_schema_6_to_8_is_set_aside_unread_and_a_new_one_is_built(
        tmp_path, monkeypatch, capsys, number):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    refresh_after_work(setup, monkeypatch, capsys, "claude")
    area = setup.home / ".cairn/meter"
    old = json.dumps({"schema": f"cairn-meter-ledger/{number}",
                      "reader_version": f"cairn-source-readers/{number}",
                      "marker": "NOT-READ"}).encode()
    Setup.write_private(area / "ledger.json", old)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0 and json.loads(out)["status"] == "ok", out
    aside = [path for path in area.iterdir() if path.name.startswith(f"ledger-schema-{number}-")]
    assert len(aside) == 1 and aside[0].read_bytes() == old
    assert (aside[0].stat().st_mode & 0o777) == 0o600
    assert json.loads((area / "ledger.json").read_text(encoding="utf-8"))["schema"] == (
        "cairn-meter-ledger/9")


def test_a_ledger_of_schema_5_is_still_refused_and_kept(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    refresh_after_work(setup, monkeypatch, capsys, "claude")
    area = setup.home / ".cairn/meter"
    old = json.dumps({"schema": "cairn-meter-ledger/5"}).encode()
    Setup.write_private(area / "ledger.json", old)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 5 and json.loads(out)["reason"] == "ledger_old_schema"
    assert (area / "ledger.json").read_bytes() == old


def test_refresh_refuses_an_invalid_saved_cursor_before_reading_sources(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    refresh_after_work(setup, monkeypatch, capsys, "codex")
    ledger_path = setup.home / ".cairn/meter/ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    ledger["cursors"][0]["offset"] = -1
    invalid = json.dumps(ledger).encode()
    Setup.write_private(ledger_path, invalid)
    with (setup.roots["codex"] / "session.jsonl").open("ab") as stream:
        stream.write(b'{}\n')

    browsed = []
    scandir = os.scandir

    def observe(path):
        if str(path) in {str(root) for root in setup.roots.values()}:
            browsed.append(path)
        return scandir(path)

    monkeypatch.setattr(os, "scandir", observe)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 5 and json.loads(out)["reason"] == "ledger_invalid"
    assert browsed == []
    assert ledger_path.read_bytes() == invalid


def _bookmarked_codex_log(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "implement")
    header, context, reply = codex_log(setup.project).splitlines(keepends=True)
    padding = lines({"type": "response_item", "payload": {"unused": "x" * 500}})
    transcript = setup.roots["codex"] / "session.jsonl"
    transcript.write_bytes(header + padding * 20 + context)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    return setup, transcript, context, reply


@pytest.mark.parametrize("conflicting_context", [False, True])
def test_codex_resumes_an_oversized_log_without_counting_the_prefix(
        tmp_path, monkeypatch, capsys, conflicting_context):
    setup, transcript, context, reply = _bookmarked_codex_log(tmp_path, monkeypatch, capsys)
    with transcript.open("ab") as stream:
        if conflicting_context:
            row = json.loads(context)
            row["payload"]["model"] = "different-model"
            stream.write(lines(row))
        stream.write(reply)
    limits = {"MAX_REREAD_BYTES": 8192, "MAX_LINE": 1024, "MAX_BATCH_BYTES": 4096}
    assert transcript.stat().st_size > limits["MAX_REREAD_BYTES"]
    for _ in range(2):
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", limits=limits)
        assert code == 0, out
        report = read_export(setup)
        if conflicting_context:
            assert report["by_plan_step"] == []
        else:
            assert [(row["plan"], row["step"], row["events"])
                    for row in report["by_plan_step"]] == [(PLAN, "implement", 1)]


def test_codex_defers_an_append_that_changes_during_the_read(tmp_path, monkeypatch, capsys):
    setup, transcript, _, reply = _bookmarked_codex_log(tmp_path, monkeypatch, capsys)
    ledger_path = setup.home / ".cairn/meter/ledger.json"
    old_cursors = json.loads(ledger_path.read_text())["cursors"]
    with transcript.open("ab") as stream:
        stream.write(reply)
    source = transcript.stat()
    real_read = os.read
    changed = False

    def read_then_append(fd, size):
        nonlocal changed
        result = real_read(fd, size)
        if not changed and os.path.samestat(os.fstat(fd), source):
            changed = True
            with transcript.open("ab") as stream:
                stream.write(lines({"type": "response_item"}))
        return result

    monkeypatch.setattr(os, "read", read_then_append)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert changed and code == 5 and json.loads(out)["reason"] == "catching_up"
    assert json.loads(ledger_path.read_text())["cursors"] == old_cursors
    assert read_export(setup)["by_plan"] == []


def test_codex_preserves_the_bookmark_if_its_last_line_changed(tmp_path, monkeypatch, capsys):
    setup, transcript, context, reply = _bookmarked_codex_log(tmp_path, monkeypatch, capsys)
    ledger_path = setup.home / ".cairn/meter/ledger.json"
    cursors = json.loads(ledger_path.read_text())["cursors"]
    with transcript.open("r+b") as stream:
        stream.seek(-len(context), os.SEEK_END)
        stream.write(context.replace(b"turn-a", b"turn-b") + reply)
    limits = {"MAX_REREAD_BYTES": 8192, "MAX_LINE": 1024, "MAX_BATCH_BYTES": 4096}
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", limits=limits)
    assert code == 5 and json.loads(out)["reason"] == "source_too_large"
    assert json.loads(ledger_path.read_text())["cursors"] == cursors
    assert read_export(setup)["by_plan"] == []


def test_an_oversized_copied_codex_fork_preserves_its_bookmark(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    _delegation_logs(setup, LABEL, LABEL)
    transcript = setup.roots["codex"] / "child.jsonl"
    header, context, reply = transcript.read_bytes().splitlines(keepends=True)
    row = json.loads(header)
    row["payload"].update(history_mode="legacy", forked_from_id=CODEX_THREAD)
    padding = lines({"type": "response_item", "payload": {"unused": "x" * 500}})
    transcript.write_bytes(lines(row) + padding * 20 + context)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    ledger_path = setup.home / ".cairn/meter/ledger.json"
    cursors = json.loads(ledger_path.read_text())["cursors"]
    assert any(cursor["offset"] == transcript.stat().st_size and cursor["owner_key"]
               for cursor in cursors)
    with transcript.open("ab") as stream:
        stream.write(reply)
    limits = {"MAX_REREAD_BYTES": 8192, "MAX_LINE": 1024, "MAX_BATCH_BYTES": 4096}
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", limits=limits)
    assert code == 5 and json.loads(out)["reason"] == "source_too_large"
    assert json.loads(ledger_path.read_text())["cursors"] == cursors
    assert read_export(setup)["by_plan"] == []


def test_copied_codex_fork_still_needs_the_whole_parent_after_a_parent_append(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    assert run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)[0] == 0
    parent_bytes = codex_log(setup.project)
    parent_header, _, parent_usage = map(json.loads, parent_bytes.splitlines())
    child_header = {**parent_header, "payload": {
        "id": CHILD_THREAD, "session_id": CODEX_THREAD, "parent_thread_id": CODEX_THREAD,
        "forked_from_id": CODEX_THREAD, "thread_source": "subagent", "history_mode": "legacy",
        "source": {"subagent": {"thread_spawn": {"parent_thread_id": CODEX_THREAD, "depth": 1}}},
    }}
    boundary = {**parent_header, "type": "event_msg",
                "payload": {"type": "turn_started", "turn_id": "turn-b"}}
    child_context = {**parent_header, "type": "turn_context", "payload": {
        "turn_id": "turn-b", "root_turn_id": "turn-a", "cwd": str(setup.project),
    }}
    payload = parent_usage["payload"]
    usage = payload["usage"]
    child_reply = {**parent_usage, "payload": {
        **payload, "thread_id": CHILD_THREAD, "turn_id": "turn-b", "response_id": "response-b",
        "thread_token_usage": {key: 2 * value for key, value in usage.items()},
    }}
    padding = lines({"type": "response_item", "payload": {"unused": "x" * 500}})
    parent = setup.roots["codex"] / "a-parent.jsonl"
    child = setup.roots["codex"] / "b-child.jsonl"
    parent.write_bytes(parent_bytes + padding * 12)
    child.write_bytes(lines(child_header) + parent_bytes + lines(boundary, child_context, child_reply))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    ledger_path = setup.home / ".cairn/meter/ledger.json"
    prior = json.loads(ledger_path.read_text())
    assert len(prior["lineages"]) == 1
    with parent.open("ab") as stream:
        stream.write(padding)
    with child.open("ab") as stream:
        stream.write(lines({**child_reply, "payload": {
            **child_reply["payload"], "response_id": "response-c",
            "turn_token_usage": {key: 2 * value for key, value in usage.items()},
            "thread_token_usage": {key: 3 * value for key, value in usage.items()},
        }}))
    limits = {"MAX_LINE": 1024, "MAX_BATCH_BYTES": 4096,
              "MAX_RUN_READ_BYTES": child.stat().st_size * 2 + 4096}
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", limits=limits)
    assert code == 5 and json.loads(out)["reason"] == "catching_up"
    partial = json.loads(ledger_path.read_text())
    assert partial["lineages"] == prior["lineages"]
    assert any(cursor["offset"] == parent.stat().st_size for cursor in partial["cursors"])
    assert not any(cursor["offset"] == child.stat().st_size for cursor in partial["cursors"])
    # Another parent append still requires its complete history for the child.
    with parent.open("ab") as stream:
        stream.write(padding)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    refreshed = json.loads(ledger_path.read_text())
    lineage, = refreshed["lineages"]
    assert lineage["state"] == "verified"
    proof, = lineage["proofs"]
    assert len(proof["child_event_keys"]) == 2


AG_PARENT = "7a6b5c4d-3e2f-4a1b-8c9d-0e1f2a3b4c5f"


def antigravity_transcript(setup, conversation_id=AG_CONVERSATION, *, own_project=True):
    conversation = setup.roots["antigravity"] / "brain" / conversation_id
    log = conversation / ".system_generated/logs/transcript.jsonl"
    log.parent.mkdir(parents=True)
    if own_project:
        (conversation / "notes.md").write_text(str(setup.project), encoding="utf-8")
    return log


def saved_meter_state(setup):
    return json.loads((setup.home / ".cairn/meter/ledger.json").read_text(encoding="utf-8"))


def delegation_view(setup):
    fields = ("run_kind", "run_scope", "delegation", "project_alias")
    events = [tuple(row[key] for key in fields) for row in saved_meter_state(setup)["events"]]
    report = read_export(setup)
    steps = [(row["plan"], row["step"], row["events"]) for row in report["by_plan_step"]]
    return events, steps


@pytest.mark.parametrize("own_project", [True, False])
def test_antigravity_append_uses_parent_from_the_checked_header(tmp_path, monkeypatch, capsys, own_project):
    setup = Setup(tmp_path / "incremental")
    replay = Setup(tmp_path / "replay")
    header = lines({"created_at": WHEN, "content": f"[Message] sender={AG_PARENT}"})
    parent_logs = {}
    for home in (setup, replay):
        home.stage(run_key("antigravity", "conversation", AG_PARENT), "implement")
        parent_log = antigravity_transcript(home, AG_PARENT)
        parent_log.write_bytes(antigravity_log())
        parent_logs[home] = parent_log
    log = antigravity_transcript(setup, own_project=own_project)
    log.write_bytes(header)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    code, out = run_meter(replay, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    antigravity_transcript(replay, own_project=own_project).write_bytes(header + antigravity_log())
    with log.open("ab") as stream:
        stream.write(antigravity_log())
    for home in (setup, replay):
        with parent_logs[home].open("ab") as stream:
            stream.write(lines({"created_at": WHEN, "input_tokens": 50, "output_tokens": 10}))
        code, out = run_meter(home, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
    events, steps = delegation_view(setup)
    assert (events, steps) == delegation_view(replay)
    assert steps == [(PLAN, "implement", 2 if own_project else 1)]
    child, = (event for event in events
              if event[1] == run_key("antigravity", "conversation", AG_CONVERSATION))
    if own_project:
        assert child[0] == "subagent" and child[2]["parent_scope"] == run_key(
            "antigravity", "conversation", AG_PARENT)
    else:
        assert child[3] is None


def test_antigravity_child_message_cannot_reverse_parent_delegation(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("antigravity", "conversation", AG_PARENT), "implement")
    parent = antigravity_transcript(setup, AG_PARENT)
    parent.write_bytes(lines({"created_at": WHEN, "content": "parent prompt"}))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    with parent.open("ab") as stream:
        stream.write(lines({"created_at": WHEN, "content": f"[Message] sender={AG_CONVERSATION}"}))
        stream.write(antigravity_log())
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    events, steps = delegation_view(setup)
    assert events == [("session", run_key("antigravity", "conversation", AG_PARENT), None, "sample")]
    assert steps == [(PLAN, "implement", 1)]


@pytest.mark.parametrize("refusal", ["replaced", "linked", "unreadable", "oversized"])
def test_antigravity_refuses_an_unverifiable_resume(tmp_path, monkeypatch, capsys, refusal):
    setup = Setup(tmp_path)
    log = antigravity_transcript(setup)
    header = lines({"created_at": WHEN, "content": f"[Message] sender={AG_PARENT} " + "x" * 1200})
    padding = lines({"content": "x" * 500})
    log.write_bytes(header + padding * 5)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    prior = saved_meter_state(setup)
    with log.open("ab") as stream:
        stream.write(antigravity_log())
    replacement = tmp_path / "replacement.jsonl"
    if refusal in {"replaced", "linked"}:
        replacement.write_bytes(log.read_bytes())
        if refusal == "replaced":
            replacement.replace(log)
        else:
            log.unlink()
            log.symlink_to(replacement)
    elif refusal == "unreadable":
        real_read = os.read
        info = log.stat()

        def refuse_header(fd, size):
            if os.path.samestat(os.fstat(fd), info) and os.lseek(fd, 0, os.SEEK_CUR) == 0:
                raise OSError("cannot read header")
            return real_read(fd, size)

        monkeypatch.setattr(os, "read", refuse_header)
    limits = {"MAX_LINE": 1024 if refusal == "oversized" else 2048, "MAX_BATCH_BYTES": 8192}
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", limits=limits)
    assert code == 5 and json.loads(out)["reason"] in {"catching_up", "source_too_large"}
    refreshed = saved_meter_state(setup)
    assert refreshed["cursors"] == prior["cursors"]
    assert refreshed["events"] == prior["events"]


def test_claude_append_links_a_retained_child_after_the_parent_result(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path / "incremental")
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "implement")
    cwd = str(setup.project)
    launch = {"type": "assistant", "sessionId": CLAUDE_SESSION, "uuid": "launch",
              "timestamp": WHEN, "cwd": cwd, "message": {"content": [
                  {"type": "tool_use", "name": "Agent", "id": "tool-1"}]}}
    parent = setup.roots["claude"] / "parent.jsonl"
    parent.write_bytes(lines(launch))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    reply = json.loads(claude_log(setup.project).splitlines()[-1])
    reply.update(isSidechain=True, agentId="agent-a")
    child = setup.roots["claude"] / "child.jsonl"
    child.write_bytes(lines(reply))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert read_export(setup)["by_plan"] == []

    result = {"type": "user", "sessionId": CLAUDE_SESSION, "timestamp": WHEN, "cwd": cwd,
              "sourceToolAssistantUUID": "launch", "toolUseResult": {"agentId": "agent-a"},
              "message": {"content": [{"type": "tool_result", "tool_use_id": "tool-1"}]}}
    with parent.open("ab") as stream:
        stream.write(lines(result))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert delegation_view(setup)[1] == [(PLAN, "implement", 1)]

    with child.open("ab") as stream:
        stream.write(lines({**reply, "requestId": "request-b"}))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert delegation_view(setup)[1] == [(PLAN, "implement", 2)]

    replay = Setup(tmp_path / "replay")
    replay.stage(run_key("claude", "session", CLAUDE_SESSION), "implement")
    code, out = run_meter(replay, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    for log in (parent, child):
        (replay.roots["claude"] / log.name).write_bytes(
            log.read_bytes().replace(str(setup.project).encode(), str(replay.project).encode()))
    code, out = run_meter(replay, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert delegation_view(setup) == delegation_view(replay)

    # A second result for the same child disagrees about when the parent launched it.
    later = "2026-11-05T12:01:00Z"
    second_launch = {**launch, "uuid": "launch-2", "timestamp": later,
                     "message": {"content": [{"type": "tool_use", "name": "Agent", "id": "tool-2"}]}}
    second_result = {**result, "sourceToolAssistantUUID": "launch-2", "timestamp": later,
                     "message": {"content": [{"type": "tool_result", "tool_use_id": "tool-2"}]}}
    with parent.open("ab") as stream:
        stream.write(lines(second_launch, second_result))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert delegation_view(setup)[1] == []
    events = saved_meter_state(setup)["events"]
    assert len(events) == 2
    assert all(row["delegation"] is None and "delegation_conflict" in row["reasons"] for row in events)


def test_the_saved_ledger_is_read_through_a_linked_account_folder(tmp_path, monkeypatch, capsys):
    """Promises:

    - The Meter reads its saved ledger when its account folder is a link, so a person who links that folder keeps their ledger.
    - A saved ledger over the read limit is refused: no report is built from it.
    """
    setup = Setup(tmp_path)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    meter = setup.home / ".cairn/meter"
    real = tmp_path / "real-meter"
    meter.rename(real)
    meter.symlink_to(real, target_is_directory=True)
    assert read_export(setup)["project_alias"] == "sample"
    namespace = runpy.run_path(str(METER), run_name="meter_link_test")
    live = namespace["plan_costs"].__globals__
    live["_fixed_user_home"] = lambda: setup.home
    saved = live["MAX_LEDGER_BYTES"]
    live["MAX_LEDGER_BYTES"] = 1
    namespace["_forward_patches"]()
    try:
        report, _note, reason = namespace["plan_costs"](setup.project, False)
    finally:
        live["MAX_LEDGER_BYTES"] = saved   # the launcher loads its package once; put the limit back
        namespace["_forward_patches"]()
    assert report is None and reason


def _drop_ag_cache_read_setting(setup):
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config.pop("tools", None)
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())


def _set_ag_cache_read_field(setup, value):
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["tools"] = {"antigravity": {"cache_read_field": value}}
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())


def test_antigravity_refresh_repairs_held_unknown_cache_reads_once_per_field(
        tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    setup.stage(run_key("antigravity", "conversation", AG_CONVERSATION), "implement")
    _set_ag_cache_read_field(setup, None)
    log = antigravity_transcript(setup)
    absent_log = antigravity_transcript(setup, AG_PARENT, own_project=False)
    pre = lines({"created_at": "2026-11-05T11:55:00Z", "model": "gemini-4-neon",
                 "input_tokens": 99, "output_tokens": 9, "cache_read_tokens": 900})
    log.write_bytes(pre)
    absent_log.write_bytes(pre)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out

    r1 = lines({"created_at": "2026-11-05T12:00:00Z", "model": "gemini-4-neon",
                "input_tokens": 100, "output_tokens": 10, "cache_read_tokens": 200})
    r_absent = lines({"created_at": "2026-11-05T12:01:00Z", "model": "gemini-4-neon",
                      "input_tokens": 50, "output_tokens": 10})
    with log.open("ab") as stream:
        stream.write(r1)
    with absent_log.open("ab") as stream:
        stream.write(r_absent)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    first_events = saved_meter_state(setup)["events"]
    assert len(first_events) == 2
    assert all(row["kinds"]["cache_read"] is None for row in first_events)

    _drop_ag_cache_read_setting(setup)
    r2 = lines({"created_at": "2026-11-05T12:02:00Z", "model": "gemini-4-neon",
                "input_tokens": 100, "output_tokens": 10, "cache_read_tokens": 400})
    with log.open("ab") as stream:
        stream.write(r2)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    second_events = saved_meter_state(setup)["events"]
    assert len(second_events) == 3
    assert all("conflicting_usage" not in row["reasons"] for row in second_events)
    marker = "cache_read_reread_" + hashlib.sha256(b"cache_read_tokens").hexdigest()[:8]
    sample_rows = [row for row in second_events if row["project_alias"] == "sample"]
    absent_row, = [row for row in second_events if row["project_alias"] is None]
    assert sorted(row["kinds"]["cache_read"] for row in sample_rows) == [200, 400]
    assert absent_row["kinds"]["cache_read"] is None and marker in absent_row["reasons"]
    export = read_export(setup)
    assert export["by_plan_step"] == [
        {**export["by_plan_step"][0], "events": 2},
    ]
    assert export["by_plan_step"][0]["reference_tokens"]["total"] == "990"

    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert saved_meter_state(setup)["events"] == second_events


@pytest.mark.parametrize("case", ["known_count_stays", "conflicting_cache_reads", "replaced_same_length"])
def test_antigravity_cache_read_repair_refusals(tmp_path, monkeypatch, capsys, case):
    setup = Setup(tmp_path)
    log = antigravity_transcript(setup)
    pre = lines({"created_at": "2026-11-05T11:55:00Z", "input_tokens": 10, "output_tokens": 1})
    log.write_bytes(pre)
    marker = "cache_read_reread_" + hashlib.sha256(b"cache_read_tokens").hexdigest()[:8]
    if case == "known_count_stays":
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
        assert code == 0, out
        with log.open("ab") as stream:
            stream.write(lines({"created_at": WHEN, "input_tokens": 120, "output_tokens": 30,
                                "cache_read_tokens": 200, "alt_cache": 999}))
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        _set_ag_cache_read_field(setup, "alt_cache")
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        row, = saved_meter_state(setup)["events"]
        assert row["kinds"]["cache_read"] == 200
        return

    _set_ag_cache_read_field(setup, None)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    if case == "conflicting_cache_reads":
        chunk = lines(
            {"created_at": WHEN, "input_tokens": 120, "output_tokens": 30, "cache_read_tokens": 200},
            {"created_at": WHEN, "input_tokens": 120, "output_tokens": 30, "cache_read_tokens": 400},
        )
    else:
        chunk = lines({"created_at": WHEN, "input_tokens": 120, "output_tokens": 30,
                       "cache_read_tokens": 200, "content": "aaaa"})
    with log.open("ab") as stream:
        stream.write(chunk)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    assert saved_meter_state(setup)["events"][0]["kinds"]["cache_read"] is None

    if case == "replaced_same_length":
        replacement = pre + lines({"created_at": WHEN, "input_tokens": 120, "output_tokens": 30,
                                   "cache_read_tokens": 200, "content": "bbbb"})
        assert len(replacement) == len(log.read_bytes())
        staged = log.with_name("replacement.jsonl")
        staged.write_bytes(replacement)
        os.replace(staged, log)

    _drop_ag_cache_read_setting(setup)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    if case == "replaced_same_length":
        assert code == 5 and json.loads(out)["reason"] == "catching_up"
    else:
        assert code == 0, out
    row, = saved_meter_state(setup)["events"]
    assert row["kinds"]["cache_read"] is None and marker in row["reasons"]


@pytest.mark.parametrize("reason", ["disabled", "unconfigured", "remote_changed"])
def test_meter_day_refusals(tmp_path, monkeypatch, capsys, reason):
    setup = Setup(tmp_path)
    if reason == "disabled":
        config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
        config["enabled"] = False
        setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
        code, out = run_meter(setup, monkeypatch, capsys, "day")
        assert code == 0 and "meter day: disabled" in out
        return
    if reason == "unconfigured":
        other = tmp_path / "other"
        other.mkdir()
        setup.project = other
        code, out = run_meter(setup, monkeypatch, capsys, "day")
        assert code == 5 and "meter day:" in out
        return
    write_logs(setup, "claude")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    config = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
    config["projects"][0]["remote"] = "https://example.test/team/other.git"
    setup.write_private(setup.home / ".cairn/meter.json", json.dumps(config).encode())
    code, out = run_meter(setup, monkeypatch, capsys, "day")
    assert code == 5 and "project_remote_mismatch" in out


@pytest.mark.parametrize("order", ["parent_first", "child_first", "same_refresh"])
def test_codex_subagent_counts_in_day_session_and_plan_across_refresh_orders(
        tmp_path, monkeypatch, capsys, order):
    setup = Setup(tmp_path)
    _config_with_maps(setup, [MAP])
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out

    _delegation_logs(setup, LABEL, LABEL)
    row = lambda stamp, kind, payload: {"type": kind, "timestamp": stamp, "payload": payload}
    usage = {"input_tokens": 20, "cached_input_tokens": 8, "cache_write_input_tokens": 0,
             "output_tokens": 4, "reasoning_output_tokens": 2, "total_tokens": 24}
    parent_log = setup.roots["codex"] / "parent.jsonl"
    child_log = setup.roots["codex"] / "child.jsonl"
    with parent_log.open("ab") as handle:
        handle.write(lines(row(WHEN, "token_usage_record", {
            "thread_id": CODEX_THREAD, "session_id": CODEX_THREAD, "turn_id": "turn-a",
            "root_turn_id": "turn-a", "response_id": "response-p", "usage": usage,
            "turn_token_usage": usage, "thread_token_usage": usage})))

    if order == "parent_first":
        saved = child_log.read_bytes()
        child_log.unlink()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        child_log.write_bytes(saved)
    elif order == "child_first":
        saved = parent_log.read_bytes()
        parent_log.unlink()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        parent_log.write_bytes(saved)

    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    with child_log.open("ab") as handle:
        handle.write(lines(row("2026-11-05T12:01:00Z", "token_usage_record", {
            "thread_id": CHILD_THREAD, "session_id": CODEX_THREAD, "turn_id": "turn-c",
            "root_turn_id": "turn-c", "response_id": "response-c2", "usage": usage,
            "turn_token_usage": usage, "thread_token_usage": usage})))
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out

    export = read_export(setup)
    report = runpy.run_path(str(METER), run_name="meter_codex_report_test")["build_report"](export)
    assert [(g["plan"], g["replies"]) for g in report["day_by_plan"]] == [("sample-plan", 3)]
    assert sum(g["replies"] for g in report["session_by_tool"]) == 3
    assert [(r["step"], r["events"]) for r in export["by_plan_step"] if r["events"]] == [("C1", 3)]
    assert export["untied"] is None


@pytest.mark.parametrize("case", [
    "other_parent",
    "spawn_after_child",
    "different_project_new",
    "different_project_retained",
    "contradicting_proof",
    "oversized_parent",
])
def test_codex_delegation_refusals(tmp_path, monkeypatch, capsys, case):
    setup = Setup(tmp_path)
    maps = [MAP]
    if case in {"different_project_new", "different_project_retained"}:
        other_proj = tmp_path / "other-project"
        for folder in (".git", "dev/measurement"):
            (other_proj / folder).mkdir(parents=True)
        (other_proj / ".git/config").write_text(
            '[remote "origin"]\n\turl = https://example.test/team/other.git\n', encoding="utf-8")
        (other_proj / "dev/intents.jsonl").write_bytes(b"")
        cfg = json.loads((setup.home / ".cairn/meter.json").read_text(encoding="utf-8"))
        cfg["projects"].append({
            "alias": "other", "path": str(other_proj),
            "remote": "https://example.test/team/other.git",
        })
        setup.write_private(setup.home / ".cairn/meter.json", json.dumps(cfg).encode())
        maps.append({"source": "codex-source", "workdir": OTHER_LABEL, "project": "other"})
    _config_with_maps(setup, maps)
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out

    other_thread = "019a0000-0000-7000-8000-000000000009"
    row = lambda stamp, kind, payload: {"type": kind, "timestamp": stamp, "payload": payload}
    usage = {"input_tokens": 20, "cached_input_tokens": 8, "cache_write_input_tokens": 0,
             "output_tokens": 4, "reasoning_output_tokens": 2, "total_tokens": 24}

    def write_child(claimed_parent=CODEX_THREAD):
        child = lines(
            row("2026-11-05T12:00:30Z", "session_meta", {
                "id": CHILD_THREAD, "session_id": claimed_parent, "parent_thread_id": claimed_parent,
                "source": {"subagent": {"thread_spawn": {"parent_thread_id": claimed_parent, "depth": 1}}},
                "thread_source": "subagent", "history_mode": "paginated"}),
            row("2026-11-05T12:00:30Z", "turn_context", {"turn_id": "turn-c", "cwd": LABEL}),
            row("2026-11-05T12:00:30Z", "token_usage_record", {
                "thread_id": CHILD_THREAD, "session_id": claimed_parent, "turn_id": "turn-c",
                "root_turn_id": "turn-c", "response_id": "response-c", "usage": usage,
                "turn_token_usage": usage, "thread_token_usage": usage}),
        )
        (setup.roots["codex"] / "child.jsonl").write_bytes(child)

    def write_parent(name, parent_id, cwd, spawn_stamp, *, pad=0):
        extra = [row(WHEN, "event_msg", {"type": "user_message", "text": "x" * pad})] if pad else []
        parent = lines(
            row(WHEN, "session_meta", {"id": parent_id, "session_id": parent_id, "source": "cli",
                                       "thread_source": "user", "history_mode": "legacy"}),
            row(WHEN, "turn_context", {"turn_id": "turn-a", "cwd": cwd}),
            *extra,
            row(spawn_stamp, "event_msg", {"type": "collab_agent_spawn_end",
                                           "sender_thread_id": parent_id,
                                           "new_agent_thread_id": CHILD_THREAD,
                                           "turn_id": "turn-a"}),
        )
        (setup.roots["codex"] / name).write_bytes(parent)

    if case == "other_parent":
        write_parent("parent.jsonl", CODEX_THREAD, LABEL, WHEN)
        write_child(claimed_parent=other_thread)
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    elif case == "spawn_after_child":
        write_parent("parent.jsonl", CODEX_THREAD, LABEL, "2026-11-05T12:01:00Z")
        write_child()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    elif case == "different_project_new":
        write_parent("parent.jsonl", CODEX_THREAD, OTHER_LABEL, WHEN)
        write_child()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    elif case == "different_project_retained":
        write_child()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        write_parent("parent.jsonl", CODEX_THREAD, OTHER_LABEL, WHEN)
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    elif case == "contradicting_proof":
        write_parent("parent.jsonl", CODEX_THREAD, LABEL, WHEN)
        write_child()
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0 and saved_meter_state(setup)["events"][0]["delegation"] is not None
        write_parent("parent2.jsonl", other_thread, LABEL, "2026-11-05T12:00:10Z")
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    else:  # oversized_parent
        write_parent("parent.jsonl", CODEX_THREAD, LABEL, WHEN, pad=900)
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
        assert code == 0, out
        parent_size = (setup.roots["codex"] / "parent.jsonl").stat().st_size
        write_child()
        child_size = (setup.roots["codex"] / "child.jsonl").stat().st_size
        assert child_size < parent_size
        code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json",
                              limits={"MAX_REREAD_BYTES": child_size + 64})
    assert code == 0, out
    receipt = json.loads(out)
    assert receipt["status"] == "ok" and receipt["reason"] == "none"

    events = saved_meter_state(setup)["events"]
    assert len(events) == 1
    assert events[0]["delegation"] is None
    if case == "contradicting_proof":
        assert "delegation_conflict" in events[0]["reasons"]
    if case in {"different_project_new", "different_project_retained"}:
        report_dir = tmp_path / "approved-project"
        monkeypatch.chdir(report_dir)
    export = read_export(setup)
    report = runpy.run_path(str(METER), run_name="meter_codex_report_test")["build_report"](export)
    assert [(g["plan"], g["replies"]) for g in report["day_by_plan"]] == [("outside plans", 1)]
    assert export["by_plan_step"] == []
    assert report["session_named"] is False and report["session_by_tool"] == []


def test_codex_child_first_header_read_respects_small_reread_limit(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    _config_with_maps(setup, [MAP])
    setup.stage(run_key("codex", "thread", CODEX_THREAD), "C1")
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out

    _delegation_logs(setup, LABEL, LABEL)
    parent_log = setup.roots["codex"] / "parent.jsonl"
    child_log = setup.roots["codex"] / "child.jsonl"
    saved_parent = parent_log.read_bytes()
    parent_log.unlink()

    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0, out
    child_size = child_log.stat().st_size
    assert child_size + 64 < 65536

    parent_log.write_bytes(saved_parent)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json",
                          limits={"MAX_REREAD_BYTES": child_size + 64})
    assert code == 0, out
    receipt = json.loads(out)
    assert receipt["status"] == "ok" and receipt["reason"] == "none"

    events = saved_meter_state(setup)["events"]
    assert len(events) == 1 and events[0]["delegation"] is not None
    export = read_export(setup)
    report = runpy.run_path(str(METER), run_name="meter_codex_report_test")["build_report"](export)
    assert [(g["plan"], g["replies"]) for g in report["day_by_plan"]] == [("sample-plan", 1)]
    assert report["session_named"] is False and report["session_by_tool"] == []
    assert [(r["step"], r["events"]) for r in export["by_plan_step"] if r["events"]] == [("C1", 1)]

