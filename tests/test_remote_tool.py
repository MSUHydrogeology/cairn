"""The remote tool builds the right remote commands and reads its host file safely.

Guards:
- dev.tools.remote.remote_command
- dev.tools.remote.load_hosts
- dev.tools.remote.main
- dev.tools.remote.clean
- dev.tools.remote.check
"""

from __future__ import annotations

import base64
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from dev.tools import remote

POSIX = {"ssh": "linux-dev", "os": "posix", "checkout": "/home/cairn/Code/cairn",
         "transfer": "/home/cairn/Transfer", "python": "/home/cairn/env/bin/python3.13"}
WINDOWS = {"ssh": "cairn-windows", "os": "windows", "checkout": "C:\\Users\\cairn\\Code\\cairn",
           "transfer": "C:\\Users\\cairn\\Transfer", "python": "C:\\envs\\cairn\\python.exe",
           "path_prefix": "C:\\Program Files\\Git\\usr\\bin"}


def test_posix_command_runs_in_the_checkout_with_the_configured_python_and_quotes_words():
    got = remote.remote_command(POSIX, ["{python}", "-m", "pytest", "-k", "a b", "refs/tags/*:refs/tags/*"])
    # What the remote shell will see: the checkout first, then each word intact.
    assert shlex.split(got) == ["cd", "/home/cairn/Code/cairn", "&&", "/home/cairn/env/bin/python3.13",
                                "-m", "pytest", "-k", "a b", "refs/tags/*:refs/tags/*"]


def test_windows_command_changes_drive_puts_the_prefix_first_on_path_and_quotes_spaces():
    got = remote.remote_command(WINDOWS, ["{python}", "-k", "a b", "x&y"])
    assert got.startswith('cd /d "C:\\Users\\cairn\\Code\\cairn"')
    assert got.index("C:\\Program Files\\Git\\usr\\bin;%PATH%") < got.index("C:\\envs\\cairn\\python.exe")
    assert '"a b"' in got and '"x&y"' in got


def test_load_hosts_refuses_a_missing_file_a_missing_key_and_an_unknown_os(tmp_path):
    with pytest.raises(ValueError, match="no host file"):
        remote.load_hosts(tmp_path / "absent.json")
    path = tmp_path / "remotes.json"
    path.write_text(json.dumps({"linux": {k: v for k, v in POSIX.items() if k != "python"}}))
    with pytest.raises(ValueError, match="lacks python"):
        remote.load_hosts(path)
    path.write_text(json.dumps({"mac": dict(POSIX, os="darwin")}))
    with pytest.raises(ValueError, match="os must be"):
        remote.load_hosts(path)
    path.write_text(json.dumps({"linux": POSIX}))
    assert remote.load_hosts(path) == {"linux": POSIX}


def test_main_sends_a_commit_to_the_launcher_and_a_host_name_to_the_remote_run(monkeypatch, capsys):
    seen = []
    monkeypatch.setattr(remote, "launch", lambda commit, arguments: seen.append(("launch", commit, arguments)) or 0)
    monkeypatch.setattr(remote, "_run_remote", lambda host, words, route: seen.append((route, words)) or 0)
    monkeypatch.setattr(remote, "load_hosts", lambda path=None: {"linux": POSIX})
    monkeypatch.setattr(remote, "identity", lambda: {"name": "cairn-remote"})
    commit = "a" * 40
    assert remote.main(["run", commit, "--", "--preview"]) == 0
    assert remote.main(["run", "linux", "--", "echo", "hi"]) == 0
    assert remote.main(["identity"]) == 0
    assert seen == [("launch", commit, ["--preview"]), ("run", ["echo", "hi"])]
    assert json.loads(capsys.readouterr().out) == {"name": "cairn-remote"}


def test_the_file_imports_without_the_checkout_beside_it(tmp_path):
    copy = tmp_path / "remote.py"
    shutil.copy(Path(remote.__file__), copy)
    done = subprocess.run([sys.executable, "-I", "-c", "import runpy, sys; runpy.run_path(sys.argv[1], run_name='x')", str(copy)],
                          capture_output=True, text=True, check=False, cwd=tmp_path)
    assert done.returncode == 0, done.stderr


def test_clean_and_check_use_only_read_only_commands(monkeypatch):
    commands = []

    def ssh(_host, command, *, capture=False):
        commands.append(command)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(remote, "_ssh", ssh)
    monkeypatch.setattr(remote, "load_hosts", lambda: {"linux": POSIX})
    assert remote.main(["clean", "linux"]) == 0
    assert remote.main(["check", "linux"]) == 0
    assert commands == [
        remote.remote_command(POSIX, ["git", "--no-optional-locks", "status", "--porcelain"]),
        remote.remote_command(POSIX, ["{python}", "-B", "dev/tools/remote.py", "_check_here"]),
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

    monkeypatch.setattr(remote.subprocess, "run", run)
    assert remote.main(["_check_here"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"Checkout commit: {'a' * 40}",
        "Visible test processes: 1",
        "Last graph run: " + ("8 test files, exit 3" if with_log else "unavailable"),
    ]


def _request(words):
    return base64.urlsafe_b64encode(json.dumps(["run", words]).encode("ascii")).decode("ascii")


@pytest.fixture
def local_vm(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    tools = checkout / "dev/tools"
    tools.mkdir(parents=True)
    shutil.copy(Path(remote.__file__), tools / "remote.py")  # the guard pytest loads
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.chdir(checkout)
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
    return checkout, scratch


@pytest.mark.parametrize("source", ["none", "command", "environment", "config"])
def test_direct_pytest_uses_its_base_and_refuses_conflicts_before_setup(local_vm, monkeypatch, source):
    checkout, scratch = local_vm
    sentinel = checkout.parent / "another-project"
    sentinel.mkdir()
    marker = sentinel / "collected"
    (checkout / "conftest.py").write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).touch()\n", encoding="utf-8")
    (checkout / "test_example.py").write_text(
        'import os\nfrom pathlib import Path\n'
        'def test_private_base(tmp_path):\n'
        '    assert tmp_path.is_relative_to(Path(os.environ["CAIRN_REMOTE_PYTEST_BASETEMP"]))\n',
        encoding="utf-8")
    words = [sys.executable, "-B", "-m", "pytest", "-q", "test_example.py"]
    if source == "command":
        words += ["--basetemp", str(sentinel)]
    elif source == "environment":
        monkeypatch.setenv("PYTEST_ADDOPTS", f'--basetemp="{sentinel}"')
    elif source == "config":
        (checkout / "pytest.ini").write_text(f'[pytest]\naddopts = --basetemp="{sentinel}"\n', encoding="utf-8")
        words += ["-o", "addopts="]  # the override would otherwise hide the conflict
    assert remote.main(["_run_here", _request(words)]) == (0 if source == "none" else 4)
    assert marker.exists() == (source == "none")
    assert sentinel.is_dir() and not list(scratch.iterdir())


@pytest.mark.parametrize("status", [0, 7])
def test_generic_run_owns_only_its_default_scratch(local_vm, capsys, status):
    checkout, scratch = local_vm
    sentinel = scratch / "another-project"
    sentinel.mkdir()
    result = checkout / "used-temp"
    code = (f"from pathlib import Path; import tempfile, sys; "
            f"Path({str(result)!r}).write_text(tempfile.gettempdir()); sys.exit({status})")
    assert remote.main(["_run_here", _request([sys.executable, "-c", code])]) == status
    used = Path(result.read_text())
    assert used.parent == scratch and used != sentinel and not used.exists()
    assert list(scratch.iterdir()) == [sentinel]
    assert "private default scratch only" in capsys.readouterr().err


def test_overlapping_runs_keep_each_others_scratch(local_vm, monkeypatch):
    _checkout, scratch = local_vm
    folders = []
    payload = _request([sys.executable, "-c", "pass"])

    def launch(words, *, env, check=False):
        folder = Path(env["TMPDIR"])
        folders.append(folder)
        (folder / "active").touch()
        if len(folders) == 1:
            assert remote.main(["_run_here", payload]) == 0
            assert (folder / "active").exists()
        return subprocess.CompletedProcess(words, 0)

    monkeypatch.setattr(remote.subprocess, "run", launch)
    assert remote.main(["_run_here", payload]) == 0
    assert len(set(folders)) == 2 and not list(scratch.iterdir())


@pytest.mark.parametrize("redirect", ["root", "descendant"])
def test_vm_cleanup_does_not_reach_replaced_or_redirected_paths(local_vm, monkeypatch, redirect):
    _checkout, scratch = local_vm
    sentinel = scratch / "another-project"
    sentinel.mkdir()
    marker = sentinel / "keep"
    marker.write_text("outside", encoding="utf-8")
    original_mode = marker.stat().st_mode
    run = subprocess.run

    def change_tree(words, *, env, check=False):
        root = Path(env["TMPDIR"])
        if redirect == "root":
            root.rename(root.with_name("original"))
            root.mkdir()
            (root / "keep").write_text("replacement", encoding="utf-8")
        elif os.name == "nt":
            run(["cmd", "/c", "mklink", "/J", str(root / "redirect"), str(sentinel)],
                capture_output=True, check=True)
        else:
            (root / "redirect").symlink_to(sentinel, target_is_directory=True)
        return subprocess.CompletedProcess(words, 0)

    monkeypatch.setattr(remote.subprocess, "run", change_tree)
    assert remote.main(["_run_here", _request([sys.executable, "-c", "pass"])]) == 0
    assert marker.read_text(encoding="utf-8") == "outside"
    assert marker.stat().st_mode == original_mode
    if redirect == "root":
        (replacement,) = scratch.glob("cairn-remote-*")
        assert (replacement / "keep").read_text(encoding="utf-8") == "replacement"


def test_sync_defaults_to_the_current_branch(monkeypatch):
    seen = []
    monkeypatch.setattr(remote, "load_hosts", lambda: {"linux": POSIX})
    monkeypatch.setattr(remote, "sync", lambda host, branch: seen.append(branch) or 0)
    monkeypatch.setattr(remote, "current_branch", lambda: "feature-x")
    assert remote.main(["sync", "linux"]) == 0 and seen == ["feature-x"]
    assert remote.main(["sync", "linux", "--branch", "x"]) == 0 and seen[-1] == "x"
