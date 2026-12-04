"""The VM tool builds the right remote commands and reads its host file safely.

Guards:
- dev.tools.vm.remote_command
- dev.tools.vm.selected_files
- dev.tools.vm.load_hosts
- dev.tools.vm.graph
- dev.tools.vm.clean
- dev.tools.vm.check
"""

from __future__ import annotations

import json
import shlex
import subprocess

import pytest

from dev.tools import vm

POSIX = {"ssh": "linux-dev", "os": "posix", "checkout": "/home/cairn/Code/cairn",
         "transfer": "/home/cairn/Transfer", "python": "/home/cairn/env/bin/python3.13"}
WINDOWS = {"ssh": "cairn-windows", "os": "windows", "checkout": "C:\\Users\\cairn\\Code\\cairn",
           "transfer": "C:\\Users\\cairn\\Transfer", "python": "C:\\envs\\cairn\\python.exe",
           "path_prefix": "C:\\Program Files\\Git\\usr\\bin"}


def test_posix_command_runs_in_the_checkout_with_the_configured_python_and_quotes_words():
    got = vm.remote_command(POSIX, ["{python}", "-m", "pytest", "-k", "a b", "refs/tags/*:refs/tags/*"])
    # What the remote shell will see: the checkout first, then each word intact.
    assert shlex.split(got) == ["cd", "/home/cairn/Code/cairn", "&&", "/home/cairn/env/bin/python3.13",
                                "-m", "pytest", "-k", "a b", "refs/tags/*:refs/tags/*"]


def test_windows_command_changes_drive_puts_the_prefix_first_on_path_and_quotes_spaces():
    got = vm.remote_command(WINDOWS, ["{python}", "-k", "a b", "x&y"])
    assert got.startswith('cd /d "C:\\Users\\cairn\\Code\\cairn"')
    assert got.index("C:\\Program Files\\Git\\usr\\bin;%PATH%") < got.index("C:\\envs\\cairn\\python.exe")
    assert '"a b"' in got and '"x&y"' in got


def test_selected_files_reads_only_the_indented_launch_lines():
    preview = ("preview: 2 initial test file(s)\n  refresh: 2 file(s)\n"
               "    tests/test_b.py  guarded definition changed; prior 1s\n"
               "    tests/test_a.py  own file edited\n  tests/not_a_launch.py\n")
    assert sorted(vm.selected_files(preview)) == ["tests/test_a.py", "tests/test_b.py"]


def test_load_hosts_refuses_a_missing_file_a_missing_key_and_an_unknown_os(tmp_path):
    with pytest.raises(ValueError, match="no host file"):
        vm.load_hosts(tmp_path / "absent.json")
    path = tmp_path / "vms.json"
    path.write_text(json.dumps({"linux": {k: v for k, v in POSIX.items() if k != "python"}}))
    with pytest.raises(ValueError, match="lacks python"):
        vm.load_hosts(path)
    path.write_text(json.dumps({"mac": dict(POSIX, os="darwin")}))
    with pytest.raises(ValueError, match="os must be"):
        vm.load_hosts(path)
    path.write_text(json.dumps({"linux": POSIX}))
    assert vm.load_hosts(path) == {"linux": POSIX}


def test_graph_runs_only_the_approved_count_and_passes_it_on(monkeypatch):
    sent = []

    def ssh(host, command, *, capture=False):
        sent.append(command)
        preview = "  refresh: 2 file(s)\n    tests/test_a.py  own file edited\n    tests/test_b.py  no pass yet\n"
        return subprocess.CompletedProcess(command, 0, preview, "")

    monkeypatch.setattr(vm, "_ssh", ssh)
    assert vm.graph(POSIX, 3, False) == 2 and len(sent) == 1
    assert vm.graph(POSIX, 2, False) == 0
    assert "--maintainer-approved 2 -n 2 --files tests/test_a.py tests/test_b.py" in sent[2]


def test_clean_and_check_use_only_read_only_commands(monkeypatch):
    commands = []

    def ssh(_host, command, *, capture=False):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(vm, "_ssh", ssh)
    monkeypatch.setattr(vm, "load_hosts", lambda: {"linux": POSIX})
    assert vm.main(["clean", "linux"]) == 0
    assert vm.main(["check", "linux"]) == 0
    assert commands == [
        vm.remote_command(POSIX, ["git", "--no-optional-locks", "status", "--porcelain"]),
        vm.remote_command(POSIX, ["{python}", "dev/tools/vm.py", "_check_here"]),
    ]


@pytest.mark.parametrize("with_log", [False, True])
def test_check_reports_only_safe_fields(tmp_path, capsys, monkeypatch, with_log):
    common = tmp_path / ".git"
    if with_log:
        (common / "test-graph").mkdir(parents=True)
        (common / "test-graph/runs.jsonl").write_text(
            '{"files":8,"status":3,"run":"private-log-field"}\n{', encoding="utf-8")

    def run(words, **kwargs):
        if words[0] == "git":
            output = f"{common}\n{'a' * 40}\n"
        else:
            output = "python3.13 python -m pytest -k private-argument\n"
        return subprocess.CompletedProcess(words, 0, output, "")

    monkeypatch.setattr(vm.subprocess, "run", run)
    assert vm.main(["_check_here"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"Checkout commit: {'a' * 40}",
        "Visible VM test processes: 1",
        "Last graph run: " + ("8 test files, exit 3" if with_log else "unavailable"),
    ]


def test_sync_defaults_to_the_current_branch(monkeypatch):
    seen = []
    monkeypatch.setattr(vm, "load_hosts", lambda: {"linux": POSIX})
    monkeypatch.setattr(vm, "sync", lambda host, branch: seen.append(branch) or 0)
    monkeypatch.setattr(vm, "current_branch", lambda: "feature-x")
    assert vm.main(["sync", "linux"]) == 0 and seen == ["feature-x"]
    assert vm.main(["sync", "linux", "--branch", "x"]) == 0 and seen[-1] == "x"
