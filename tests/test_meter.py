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
import io
import json
import os
import runpy
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from tests._repo_root import repository_root

ROOT = repository_root(Path(__file__))
METER = ROOT / "dev/tools/meter.py"
MODELS = ROOT / "dev/.cairn/meter-models.json"

START = datetime(2026, 11, 4, 0, 0, tzinfo=timezone.utc)   # the first refresh
LATER = datetime(2026, 11, 6, 0, 0, tzinfo=timezone.utc)   # every refresh after it
WHEN = "2026-11-05T12:00:00Z"                                # when the logged work happened
REMOTE = "https://example.test/team/project.git"
PLAN = "dev/plans/sample-plan.md"

CODEX_THREAD = "019a0000-0000-7000-8000-000000000001"
CLAUDE_SESSION = "claude-session-0001"
AG_CONVERSATION = "7a6b5c4d-3e2f-4a1b-8c9d-0e1f2a3b4c5d"

pytestmark = pytest.mark.skipif(os.name != "posix", reason="the meter keeps its files private by POSIX modes")


class Setup:
    """A throwaway account home with one project and one folder of logs per provider."""

    def __init__(self, root, consent=True):
        self.home = root / "account-home"
        (self.home / ".cairn").mkdir(parents=True, mode=0o700)
        (self.home / ".cairn").chmod(0o700)
        self.project = root / "approved-project"
        for folder in (".git", "dev/measurement"):
            (self.project / folder).mkdir(parents=True)
        (self.project / ".git/config").write_text(
            '[remote "origin"]\n\turl = %s\n' % REMOTE, encoding="utf-8")
        (self.project / "dev/intents.jsonl").write_bytes(b"")
        self.roots = {name: root / (name + "-logs") for name in ("codex", "claude", "antigravity")}
        for folder in self.roots.values():
            folder.mkdir()
        if consent:
            config = {"version": 1, "enabled": True,
                      "sources": [{"alias": name + "-source", "tool": name, "root": str(folder)}
                                  for name, folder in self.roots.items()],
                      "projects": [{"alias": "sample", "path": str(self.project), "remote": REMOTE}]}
            self.write_private(self.home / ".cairn/meter.json", json.dumps(config).encode())
        self.put_prices(self.project)

    @staticmethod
    def put_prices(project, data=None):
        """The project's own price file, as the adopting agent fills it."""
        (project / "dev/.cairn").mkdir(parents=True, exist_ok=True)
        (project / "dev/.cairn/meter-models.json").write_bytes(
            MODELS.read_bytes() if data is None else data)

    @staticmethod
    def write_private(path, data):
        path.write_bytes(data)
        path.chmod(0o600)

    def export(self):
        return self.project / "dev/measurement/meter.json"

    def stage(self, run_key, step, when="2026-11-05T11:00:00Z"):
        """A stage line as `intent.py stage` writes it: when, which run, which plan and step."""
        line = {"event": "stage", "ts": when, "run": run_key,
                "plan": PLAN, "step": step}
        with open(self.project / "dev/intents.jsonl", "ab") as handle:
            handle.write(json.dumps(line).encode() + b"\n")


def lines(*records):
    return b"".join(json.dumps(record).encode() + b"\n" for record in records)


def codex_log(project):
    usage = {"input_tokens": 20, "cached_input_tokens": 8, "cache_write_input_tokens": 0,
             "output_tokens": 4, "reasoning_output_tokens": 2, "total_tokens": 24}
    row = lambda kind, payload: {"type": kind, "timestamp": WHEN, "payload": payload}
    return lines(
        row("session_meta", {"id": CODEX_THREAD, "session_id": CODEX_THREAD, "source": "cli",
                             "thread_source": "user", "history_mode": "legacy"}),
        row("turn_context", {"turn_id": "turn-a", "cwd": str(project)}),
        row("token_usage_record", {"thread_id": CODEX_THREAD, "session_id": CODEX_THREAD,
                                   "turn_id": "turn-a", "root_turn_id": "turn-a",
                                   "response_id": "response-a", "usage": usage,
                                   "turn_token_usage": usage, "thread_token_usage": usage}))


def claude_log(project):
    return lines(
        {"type": "user", "timestamp": WHEN, "sessionId": CLAUDE_SESSION,
         "message": {"content": "SECRET-PROMPT: refactor the loader"}},
        {"type": "assistant", "timestamp": WHEN, "sessionId": CLAUDE_SESSION,
         "requestId": "request-a", "cwd": str(project),
         "message": {"id": "message-a", "model": "synthetic-model", "content": "SECRET-REPLY",
                     "usage": {"input_tokens": 10, "output_tokens": 4,
                               "cache_creation_input_tokens": 2, "cache_read_input_tokens": 8}}})


def antigravity_log():
    return lines({"created_at": WHEN, "input_tokens": 120, "output_tokens": 30,
                  "content": "SECRET-REPLY"})


def write_logs(setup, *providers):
    """Add logs after the start refresh, as a person's tools would while they work."""
    if "codex" in providers:
        (setup.roots["codex"] / "session.jsonl").write_bytes(codex_log(setup.project))
    if "claude" in providers:
        (setup.roots["claude"] / "session.jsonl").write_bytes(claude_log(setup.project))
    if "antigravity" in providers:
        conversation = setup.roots["antigravity"] / "brain" / AG_CONVERSATION
        logs = conversation / ".system_generated/logs"
        logs.mkdir(parents=True)
        (logs / "transcript.jsonl").write_bytes(antigravity_log())
        # The tool names the project in the conversation's saved notes; that is how it is attributed.
        (conversation / "notes.md").write_text("worked in %s today\n" % setup.project,
                                                     encoding="utf-8")


def read_export(setup, now=LATER):
    """The project's usage aggregate, as the Meter builds it from its ledger (nothing is written to the project)."""
    namespace = runpy.run_path(str(METER), run_name="meter_export_test")
    # run_path returns a copy of the launcher's names; plan_costs reads the live names of the module that defines it.
    live = namespace["plan_costs"].__globals__
    live["_fixed_user_home"] = lambda: setup.home
    live["_now_utc"] = lambda: now
    namespace["_forward_patches"]()
    report, _note, reason = namespace["plan_costs"](setup.project, False)
    assert report is not None, reason
    return report


def run_meter(setup, monkeypatch, capsys, *arguments, now=LATER, limits=None):
    """Run `meter.py <arguments>` as the command line does; the account home is the sandbox."""
    namespace = runpy.run_path(str(METER), run_name="meter_cli_test")
    main = namespace["main"]
    main.__globals__["_fixed_user_home"] = lambda: setup.home
    main.__globals__["_now_utc"] = lambda: now
    saved = {} if limits is None else {name: main.__globals__[name] for name in limits}
    main.__globals__.update(limits or {})
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    monkeypatch.setattr(sys, "argv", [str(METER), *arguments])
    monkeypatch.chdir(setup.project)
    try:
        code = main()
    finally:
        # The launcher loads its package once, so a limit passed on to it stays until it is put back.
        if saved:
            main.__globals__.update(saved)
            namespace["_forward_patches"]()
    return code, capsys.readouterr().out


def refresh_after_work(setup, monkeypatch, capsys, *providers):
    """The first refresh marks the start; the second counts logs written since."""
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json", now=START)
    assert code == 0, out
    write_logs(setup, *providers)
    code, out = run_meter(setup, monkeypatch, capsys, "refresh", "--json")
    assert code == 0 and json.loads(out)["status"] == "ok", out
    return read_export(setup)


def run_key(provider, kind, native_id):
    namespace = runpy.run_path(str(METER), run_name="meter_key_test")
    return namespace["_scoped_run_key"](provider, kind, native_id)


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


def test_a_plan_is_named_the_same_whether_bare_or_archived_and_untied_work_says_why():
    namespace = runpy.run_path(str(METER), run_name="meter_report_test")
    build, render = namespace["build_report"], namespace["render_report"]
    zero = {"fresh_input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "total": None}

    def row(plan, status, events, total=None):
        return {"week": "2026-W45", "day": "2026-11-05", "tool": "claude", "model": "m",
                "tier": "high", "plan": plan, "step": None, "tie_status": status,
                "events": events, "unknown_events": 0, "kinds": {},
                "reference_tokens": {**zero, "total": total}}
    aggregate = {"project_alias": "p", "coverage": {"global": "unknown", "reasons": []},
                 "aggregates": [row("dev/plans/archive/x.md", "tied", 2, "1500"),
                                row("dev/plans/x.md", "tied", 1, "500"),
                                row("x", "tied", 1),
                                row(None, "untied", 3),
                                row(None, "before_run_tracking", 4, "10")]}
    report = build(aggregate)
    by_plan = {g["plan"]: g for g in report["all_by_plan"]}
    assert set(by_plan) == {"x", "outside plans"}
    assert by_plan["x"]["replies"] == 4 and by_plan["x"]["weighted"] == "2000"
    assert by_plan["x"]["unpriced_replies"] == 1
    assert by_plan["outside plans"]["replies"] == 7
    assert [g["replies"] for g in report["untied"]] == [3, 4]
    text = render(report)
    assert "2,000+" in text and "unknown" in text and "|" not in text
    assert "no plan step was declared" in text


def test_this_session_counts_its_subagents_and_keeps_unnamed_replies_on_the_reason_line():
    namespace = runpy.run_path(str(METER), run_name="meter_session_test")
    session_block, build, render = (namespace["_session_block"], namespace["build_report"],
                                    namespace["render_report"])
    kinds = {"fresh_input": 1, "cache_read": 0, "cache_write": 0, "output": 1}

    def entry(minute, run_key, run_kind, run_scope=None, tool="claude"):
        event = {"run_key": run_key, "run_kind": run_kind, "run_scope": run_scope,
                 "model": "m", "model_provenance": "selected_context",
                 "effective_model": None, "kinds": dict(kinds)}
        instant = datetime(2026, 11, 5, 12, minute, tzinfo=timezone.utc)
        return (event, tool, instant)
    mine, other = "a" * 64, "b" * 64
    events = [
        entry(0, other, "session"),              # an earlier session: not this one
        entry(10, mine, "session"),              # the latest session starts
        entry(12, "c" * 64, "subagent", run_scope=mine),   # its sub-agent
        entry(14, None, "unknown", tool="antigravity"),    # no session named, in the window
        entry(20, mine, "session"),              # the latest session ends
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


def _delegated_record(started_at):
    return {"run_scope": "child", "run_key": "child", "run_kind": "agent",
            "delegation": {"parent_scope": "parent", "started_at": started_at}}


def test_a_delegated_reply_ties_to_the_parent_step_staged_before_its_launch():
    tie = runpy.run_path(str(METER), run_name="meter_tie_test")["_tie_record"]
    stages = {("proj", "parent"): [(datetime(2026, 12, 2, 9, 59, tzinfo=timezone.utc), "planA", "s1")]}
    reply = datetime(2026, 12, 2, 10, 0, 30, tzinfo=timezone.utc)
    assert tie("proj", _delegated_record("2026-12-02T10:00:00+00:00"), reply, stages) == (
        "tied", "planA", "s1")


def test_a_parent_step_change_during_the_subagent_leaves_its_reply_untied():
    tie = runpy.run_path(str(METER), run_name="meter_tie_test")["_tie_record"]
    stages = {("proj", "parent"): [
        (datetime(2026, 12, 2, 9, 59, tzinfo=timezone.utc), "planA", "s1"),
        (datetime(2026, 12, 2, 10, 0, 10, tzinfo=timezone.utc), "planA", "s2")]}
    reply = datetime(2026, 12, 2, 10, 0, 30, tzinfo=timezone.utc)
    assert tie("proj", _delegated_record("2026-12-02T10:00:00+00:00"), reply, stages)[0] == "untied"


# A Windows Codex folder label bound to a configured project (issue #109). Every label is made up.
LABEL = "C:\\Users\\someone\\Work\\sample"


def _config_with_maps(setup, maps, extra_sources=()):
    path = setup.home / ".cairn/meter.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    config["sources"].extend(extra_sources)
    config["workdir_maps"] = maps
    setup.write_private(path, json.dumps(config).encode())


def _codex_record_set(setup, root, cwd):
    (root / "session.jsonl").write_bytes(codex_log(cwd))


MAP = {"source": "codex-source", "workdir": LABEL, "project": "sample"}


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


def test_the_ledger_lock_is_busy_for_a_live_holder_and_renewed_by_a_long_run(tmp_path, monkeypatch):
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


def test_the_ledger_is_read_through_a_linked_account_folder(tmp_path):
    namespace = runpy.run_path(str(METER), run_name="meter_link_test")
    real = tmp_path / "real"
    real.mkdir()
    (real / "ledger.json").write_bytes(b"{}")
    (tmp_path / "meter").symlink_to(real, target_is_directory=True)
    kernel = namespace["_kernel"]()   # the ledger read: a link is followed, a file over its limit is refused
    assert kernel._read_regular_bytes(tmp_path / "meter" / "ledger.json", 100,
                                      root=tmp_path / "meter", follow_links=True) == b"{}"
    with pytest.raises(kernel.RegularFileTooLarge):
        kernel._read_regular_bytes(tmp_path / "meter" / "ledger.json", 1, root=tmp_path / "meter", follow_links=True)


def test_the_stage_read_follows_a_linked_project_root_but_refuses_a_linked_folder_or_file_below_it(tmp_path):
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    capture = runpy.run_path(str(METER), run_name="meter_root_test")["_capture_project_stages"]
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
    setup = Setup(tmp_path)
    setup.stage(run_key("claude", "session", CLAUDE_SESSION), "C2")
    namespace = runpy.run_path(str(METER), run_name="meter_append_test")
    capture = namespace["_capture_project_stages"]
    kernel = capture.__globals__["_kernel"]()
    real, calls = kernel._read_regular_bytes, []

    def changing_once(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise OSError("regular file changed during the read")
        return real(*args, **kwargs)

    kernel._read_regular_bytes = changing_once
    try:
        stages, _skipped, status = capture({"alias": "sample", "path": str(setup.project)})
    finally:
        kernel._read_regular_bytes = real
    assert status == "captured" and len(stages) == 1 and len(calls) == 2
