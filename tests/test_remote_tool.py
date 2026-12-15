"""The remote tool builds the right remote commands and reads its host file safely.

Guards:
- dev.tools.remote.remote_command
- dev.tools.remote.load_hosts
- dev.tools.remote.main
- dev.tools.remote.clean
- dev.tools.remote.check
- dev.tools.remote.sync
- dev.tools.remote._check_here
- dev.tools.remote._last_graph_run
- dev.tools.remote._run_here
- dev.tools.remote.identity
- dev.tools.remote.launch
- dev/tools/remote.py

Whole-file guard reasons:
dev/tools/remote.py — computed-load
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from dev.tools import remote
from tests._session_tree import install_session

POSIX = {"ssh": "linux-dev", "os": "posix", "checkout": "/home/cairn/Code/cairn",
         "transfer": "/home/cairn/Transfer", "python": "/home/cairn/env/bin/python3.13"}
WINDOWS = {"ssh": "cairn-windows", "os": "windows", "checkout": "C:\\Users\\cairn\\Code\\cairn",
           "transfer": "C:\\Users\\cairn\\Transfer", "python": "C:\\envs\\cairn\\python.exe",
           "path_prefix": "C:\\Program Files\\Git\\usr\\bin"}
WSL = {"wsl": "Ubuntu", "os": "posix", "checkout": "/home/cairn/project",
       "transfer": "/home/cairn/Transfer", "transfer_windows": r"\\\\wsl.localhost\\Ubuntu\\home\\cairn\\Transfer",
       "python": "/usr/bin/python3"}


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


def test_host_commands_set_environment_before_path_in_file_order():
    env = {"MODEL_HOME": "/opt/model data", "RUN_MODE": "shared"}
    posix = dict(POSIX, env=env)
    assert remote.remote_command(dict(posix, path_prefix=["/opt/tool bin", "/usr/local/bin"]), ["{python}"]) == (
        "cd /home/cairn/Code/cairn && export MODEL_HOME='/opt/model data' && export RUN_MODE=shared && "
        "export PATH='/opt/tool bin:/usr/local/bin':\"$PATH\" && /home/cairn/env/bin/python3.13"
    )
    assert remote.remote_command(dict(posix, path_prefix="/one:/two"), ["{python}"]) == (
        "cd /home/cairn/Code/cairn && export MODEL_HOME='/opt/model data' && export RUN_MODE=shared && "
        "export PATH=/one:/two:\"$PATH\" && /home/cairn/env/bin/python3.13"
    )
    windows = dict(WINDOWS, env={"RUN_MODE": "shared & ready", "MODEL_HOME": r"C:\model data"},
                   path_prefix=[r"C:\Program Files\Git\usr\bin", r"D:\tools"])
    assert remote.remote_command(windows, ["{python}"]) == (
        r'cd /d "C:\Users\cairn\Code\cairn" && set "RUN_MODE=shared & ready" && set "MODEL_HOME=C:\model data" && '
        r'set "PATH=C:\Program Files\Git\usr\bin;D:\tools;%PATH%" && C:\envs\cairn\python.exe'
    )
    assert remote.remote_command(dict(POSIX, path_prefix=[]), ["{python}"]) == remote.remote_command(POSIX, ["{python}"])


@pytest.mark.parametrize("host, updates, field", [
    (WINDOWS, {"env": {"Path": "C:/tools"}}, "path_prefix"),
    (WINDOWS, {"env": {"tmp": "C:/scratch"}}, "tmp"),
    (WINDOWS, {"env": {"RUN_MODE": 'a"b'}}, "RUN_MODE"),
    (WINDOWS, {"env": {"RUN_MODE": "a%b"}}, "RUN_MODE"),
    (WINDOWS, {"path_prefix": [r"C:\tool;D:\tool"]}, "path_prefix entry 1"),
    (POSIX, {"env": {"PYTEST_ADDOPTS": "-q"}}, "PYTEST_ADDOPTS"),
    (POSIX, {"env": {"A\nB": "value"}}, r"A\nB"),
    (POSIX, {"env": {"1A": "value"}}, "1A"),
    (POSIX, {"env": {"A": "bad\x7fvalue"}}, "env 'A'"),
    (POSIX, {"env": {"MODEL_HOME": "\ud800"}}, "env 'MODEL_HOME'"),
    (WINDOWS, {"path_prefix": ["C:\\tools\\\udfff"]}, "path_prefix entry 1"),
    (POSIX, {"env": {"A": ""}}, "env 'A'"),
    (POSIX, {"env": []}, "env"),
    (POSIX, {"path_prefix": 7}, "path_prefix"),
])
def test_run_refuses_invalid_settings_in_any_host_before_transport(tmp_path, monkeypatch, capsys, host, updates, field):
    path = tmp_path / "hosts.json"
    path.write_text(json.dumps({"chosen": POSIX, "bad-host": dict(host, **updates)}), encoding="utf-8")
    monkeypatch.setenv("CAIRN_REMOTES", str(path))

    def unexpected_transport(*args, **kwargs):
        pytest.fail("an invalid host file reached the transport")

    monkeypatch.setattr(remote, "_ssh", unexpected_transport)
    assert remote.main(["run", "chosen", "--", "{python}", "-V"]) == 2
    error = capsys.readouterr().err
    assert "bad-host" in error and field in error


def test_load_hosts_refuses_a_missing_file_a_missing_key_and_an_unknown_os(tmp_path):
    with pytest.raises(ValueError, match=r"absent\.json"):
        remote.load_hosts(tmp_path / "absent.json")
    path = tmp_path / "remotes.json"
    path.write_text(json.dumps({"linux": {k: v for k, v in POSIX.items() if k != "python"}}))
    with pytest.raises(ValueError) as exc:
        remote.load_hosts(path)
    assert "linux" in str(exc.value) and "python" in str(exc.value)
    path.write_text(json.dumps({"mac": dict(POSIX, os="darwin")}))
    with pytest.raises(ValueError) as exc:
        remote.load_hosts(path)
    assert all(word in str(exc.value) for word in ("mac", "os", "posix", "windows"))
    path.write_text(json.dumps({"linux": POSIX}))
    assert remote.load_hosts(path) == {"linux": POSIX}


def test_load_hosts_reads_the_file_named_by_cairn_remotes(tmp_path, monkeypatch):
    path = tmp_path / "chosen-hosts.json"
    path.write_text(json.dumps({"chosen": POSIX}), encoding="utf-8")
    monkeypatch.setenv("CAIRN_REMOTES", str(path))
    assert remote.load_hosts() == {"chosen": POSIX}


@pytest.mark.parametrize("host, valid", [
    (WSL, True),
    ({**WSL, "ssh": "also-ssh"}, False),
    ({k: v for k, v in WSL.items() if k != "wsl"}, False),
    ({k: v for k, v in WSL.items() if k != "transfer_windows"}, False),
    ({**POSIX, "transfer_windows": "unexpected"}, False),
])
def test_host_transport_configuration(tmp_path, host, valid):
    path = tmp_path / "hosts.json"
    path.write_text(json.dumps({"host": host}))
    if valid:
        assert remote.load_hosts(path) == {"host": host}
    else:
        with pytest.raises(ValueError):
            remote.load_hosts(path)


def test_wsl_run_uses_exec_and_identity_reports_distribution(monkeypatch):
    calls = []
    def run(words, **kwargs):
        calls.append(words)
        return subprocess.CompletedProcess(words, 0, "", "")
    monkeypatch.setattr(remote.subprocess, "run", run)
    monkeypatch.setattr(remote, "load_hosts", lambda path=None: {"linux": WSL})
    assert remote.main(["run", "linux", "--", "printf", "%s", "a b"]) == 0
    assert calls[0][:6] == ["wsl.exe", "-d", "Ubuntu", "--exec", "sh", "-c"]
    assert remote.identity()["host"] == "Ubuntu"


def test_sync_refuses_hostile_branch_before_copy(monkeypatch):
    monkeypatch.setattr(remote, "_repo_root", lambda: pytest.fail("must refuse before accessing the checkout"))
    assert remote.sync(WINDOWS, 'x"&calc&"') == 2


@pytest.mark.parametrize("host, status, reported_digest, next_step", [
    (WINDOWS, 255, "", "ssh <alias>"),
    (WINDOWS, 1, "", "path_prefix"),
    (POSIX, 127, "", "PATH"),
    (POSIX, 0, "0" * 63, "PATH"),
    (POSIX, 0, "0" * 64, None),
])
def test_sync_distinguishes_bundle_verification_failures(
        tmp_path, monkeypatch, capsys, host, status, reported_digest, next_step):
    git = ["git", "-C", str(tmp_path)]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "test"], check=True)
    monkeypatch.setattr(remote, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(remote, "load_hosts", lambda: {"test": host})
    monkeypatch.setattr(remote, "_copy_bundle", lambda *_: True)

    def ssh(_host, command, *, capture=False):
        assert "sha256sum" in command and capture
        return subprocess.CompletedProcess(command, status, reported_digest, "untrusted host diagnostic")

    monkeypatch.setattr(remote, "_ssh", ssh)
    assert remote.main(["sync", "test", "--branch", "main"]) == 1
    output = capsys.readouterr().err
    if next_step is None:
        assert "SHA-256" in output and "PATH" not in output and "ssh <alias>" not in output
    assert "untrusted host diagnostic" not in output
    if next_step is not None:
        assert next_step in output
    if status == 255:
        assert "path_prefix" not in output


@pytest.mark.parametrize("state, status", [("missing", 0), ("subfolder", 0), ("directory", 1)])
def test_sync_runs_environment_init_in_the_checkout(tmp_path, monkeypatch, capfd, state, status):
    root = tmp_path / "checkout"
    checkout = root / "nested" if state == "subfolder" else root
    install_session(checkout)
    git = ["git", "-C", str(root)]
    subprocess.run([*git, "init", "-q", "-b", "main"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "install session"], check=True)

    record = root / ".git" / "cairn" / "local-env.json"
    if state == "directory":
        record.mkdir(parents=True)
    transfer = tmp_path / "transfer"
    transfer.mkdir()
    host = {**POSIX, "checkout": str(checkout), "transfer": str(transfer), "python": sys.executable}
    monkeypatch.setattr(remote, "_repo_root", lambda: root)

    def copy_bundle(host, bundle):
        shutil.copy2(bundle, transfer)
        return True

    def ssh(host, command, *, capture=False):
        _, folder, _, *words = shlex.split(command)
        if words[0] == "sha256sum":
            digest = hashlib.sha256(Path(words[1]).read_bytes()).hexdigest()
            return subprocess.CompletedProcess(words, 0, digest, "")
        return subprocess.run(words, cwd=folder, text=True, capture_output=capture)

    monkeypatch.setattr(remote, "_copy_bundle", copy_bundle)
    monkeypatch.setattr(remote, "_ssh", ssh)
    assert remote.sync(host, "main") == status
    output = capfd.readouterr()
    if state == "missing":
        assert json.loads(record.read_text(encoding="utf-8"))["interpreter"] == os.path.abspath(sys.executable)
        assert "local-env.json" in output.out
    elif state == "directory":
        assert record.is_dir()
        assert "local-env.json" in output.err
    else:
        assert not record.exists()
        assert output.err


def test_wsl_launcher_copies_bundle_and_uses_exec(tmp_path, monkeypatch):
    transfer = tmp_path / "transfer"
    transfer.mkdir()
    host = {**WSL, "transfer_windows": str(transfer)}
    monkeypatch.setattr(remote, "load_hosts", lambda path=None: {"linux": host})
    def bundle(_commit, folder):
        path = Path(folder) / "run.bundle"
        path.write_bytes(b"bundle")
        return path
    monkeypatch.setattr(remote, "_bundle", bundle)
    calls = []
    class Child:
        stdin = io.BytesIO()
        def wait(self):
            return 0
    def popen(words, **kwargs):
        calls.append(words)
        return Child()
    monkeypatch.setattr(remote.subprocess, "Popen", popen)
    assert remote.launch("a" * 40, ["--preview"]) == 0
    assert (transfer / "run.bundle").read_bytes() == b"bundle"
    assert calls[0][:6] == ["wsl.exe", "-d", "Ubuntu", "--exec", "sh", "-c"]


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


@pytest.mark.parametrize("status, next_step", [(2, "remote.py sync <host>"), (255, "ssh <alias>")])
def test_check_preserves_the_host_status_and_explains_failure(monkeypatch, capsys, status, next_step):
    def ssh(_host, command, *, capture=False):
        assert not capture
        print("host stdout")
        print("host stderr", file=sys.stderr)
        return subprocess.CompletedProcess(command, status)

    monkeypatch.setattr(remote, "_ssh", ssh)
    monkeypatch.setattr(remote, "load_hosts", lambda: {"test": POSIX})
    assert remote.main(["check", "test"]) == status
    output = capsys.readouterr()
    assert output.out == "host stdout\n"
    streamed, diagnostic = output.err.splitlines()
    assert streamed == "host stderr"
    assert str(status) in diagnostic
    assert next_step in diagnostic
    if status == 255:
        assert "remote.py sync" not in diagnostic


@pytest.mark.parametrize("with_log", [False, True])
def test_check_reports_only_safe_fields(tmp_path, capsys, monkeypatch, with_log):
    common = tmp_path / ".git"
    if with_log:
        (common / "test-graph").mkdir(parents=True)
        (common / "test-graph/runs.jsonl").write_text(
            '{"files":8,"status":3,"run":"private-log-field"}\n{', encoding="utf-8")

    def run(words, **kwargs):
        if words[:2] == ["git", "var"]:
            assert kwargs["stdout"] == subprocess.DEVNULL and kwargs["stderr"] == subprocess.DEVNULL
            return subprocess.CompletedProcess(words, 0)
        if words[0] == "git":
            output = f"{common}\n{'a' * 40}\n"
        else:
            output = "python3.13 python -m pytest -k private-argument\n"
        return subprocess.CompletedProcess(words, 0, output, "")

    monkeypatch.setattr(remote.subprocess, "run", run)
    assert remote.main(["_check_here"]) == 0
    output = capsys.readouterr().out
    assert "a" * 40 in output and re.findall(r"\b\d+\b", output) == (["1", "8", "3"] if with_log else ["1"])
    assert "private-argument" not in output and "private-log-field" not in output
    if with_log:
        names = [f"tests/subdirectory_{n:04d}/test_a_long_module_name_{n:04d}.py" for n in range(1000)]
        line = json.dumps({"files": 1000, "names": names, "run": "x", "status": 0}, sort_keys=True)
        assert len(line) > 40_000
        (common / "test-graph/runs.jsonl").write_text('{"files":2,"status":1}\n' + line + "\n", encoding="utf-8")
        assert remote.main(["_check_here"]) == 0
        output = capsys.readouterr().out
        assert re.findall(r"\b\d+\b", output) == ["1", "1000", "0"]
        assert "subdirectory_" not in output


def test_check_reports_git_identity_readiness_without_disclosure(tmp_path, capfd, monkeypatch):
    for name in tuple(os.environ):
        if name.upper().startswith("GIT_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.chdir(tmp_path)

    def git(*words):
        subprocess.run(["git", *words], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    git("init", "-q", "--template=")
    git("config", "--local", "user.useConfigOnly", "true")
    git("config", "--local", "user.name", "Private Readiness Name")
    git("config", "--local", "user.email", "private-readiness@example.test")
    git("-c", "commit.gpgsign=false", "commit", "-qm", "readiness fixture", "--allow-empty")

    assert remote.main(["_check_here"]) == 0
    output = capfd.readouterr()
    available = output.out.splitlines()[-2:]
    assert len(available) == 2 and available[0] != available[1]
    assert "Private Readiness Name" not in output.out + output.err
    assert "private-readiness@example.test" not in output.out + output.err
    assert not output.err

    git("config", "--local", "--unset", "user.name")
    git("config", "--local", "--unset", "user.email")
    assert remote.main(["_check_here"]) == 0
    output = capfd.readouterr()
    missing = output.out.splitlines()[-2:]
    assert len(missing) == 2
    for before, after in zip(available, missing):
        label, _, value = before.partition(": ")
        other, _, unavailable = after.partition(": ")
        assert label == other and value and unavailable and value != unavailable
    assert not output.err


def _request(words):
    return base64.urlsafe_b64encode(json.dumps(["run", words]).encode("ascii")).decode("ascii")


@pytest.fixture
def local_vm(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout"
    tools = checkout / "dev/tools"
    tools.mkdir(parents=True)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.chdir(checkout)
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
    return checkout, scratch


def test_direct_pytest_uses_and_removes_private_scratch(local_vm):
    checkout, scratch = local_vm
    result = checkout / "used-temp"
    (checkout / "test_example.py").write_text(
        'import os\nfrom pathlib import Path\n'
        'def test_private_base(tmp_path):\n'
        '    Path("used-temp").write_text(str(tmp_path))\n'
        '    assert tmp_path.is_relative_to(Path(os.environ["TMPDIR"]))\n',
        encoding="utf-8")
    assert remote.main(["_run_here", _request([sys.executable, "-m", "pytest", "-q", "test_example.py"])]) == 0
    used = Path(result.read_text())
    assert used.is_relative_to(scratch) and not used.exists()
    assert not list(scratch.iterdir())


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
    assert str(used) not in capsys.readouterr().err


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
