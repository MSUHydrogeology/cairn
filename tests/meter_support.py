# SPDX-License-Identifier: MIT
"""Setup and helpers that the Meter's test files share.

A throwaway account home with one project and one folder of logs per provider, the
realistic small usage log each provider writes, and the helpers that run the Meter
command the way a person does. The test files import from here; this file holds no test.

Promises:
- `Setup` builds an isolated account home, project and provider log folders, and writes the
  consent file (unless told not to) so a refresh reads only what that file approves.
- `run_meter` runs the launcher's `main` with the given arguments in that sandbox and returns
  its exit code and printed output; any limit it was given is put back afterwards.
- `read_export` and `refresh_after_work` return the project's usage aggregate as the Meter
  builds it from its ledger.
"""

import io
import json
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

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

# A Windows Codex folder label bound to a configured project (issue #109). Every label is made up.
LABEL = "C:\\Users\\someone\\Work\\sample"
MAP = {"source": "codex-source", "workdir": LABEL, "project": "sample"}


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
