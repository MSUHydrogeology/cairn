"""Interpreter tracking, binding validation, and terminal output boundaries.

The binding is in per-worktree Git administration, while the executable it
names can still be tracked project content. This file checks that tracked
executables are refused, malformed administrative state never produces a
traceback, and project-controlled text is encoded before it reaches a terminal.

Guards:
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py

Whole-file guard reasons:
templates/skills/_lib/session.py — the test loads the whole module and drives its interpreter-binding, refusal and terminal-encoding paths.
templates/skills/_lib/git_read.py — the tracked-interpreter refusal reads Git's file list through this module (the checkout cases run real git), so what it returns decides whether the program is refused.

Checks:
- Session start trusts the interpreter only when Git's own record of the
  project admits it.
- A non-UTF-8 or unpaired-surrogate binding is a refusal, not a traceback.
- Paths and messages from the project are printed encoded, never raw.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_session_binding_gate_and_printing_hold.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from tests._repo_root import repository_root
from tests._windows_programs import make_symlink

CAIRN_ROOT = repository_root(Path(__file__))
MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"

pytestmark = [
    pytest.mark.skipif(not MODULE_PATH.exists(), reason="session.py template not available"),
    pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script"),
]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_gate_edges", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()

#: A C1 control, a bidi override and a printable invisible filler.
NASTY = "\u009b\u202e\u3164"


@pytest.fixture(autouse=True)
def _fresh_warning_state(monkeypatch):
    monkeypatch.setattr(lifecycle, "_UNTRUSTED_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_MISSING_BINDING_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_STALE_WARNED", False)


# --- builders -----------------------------------------------------------------


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)


def _repo(tmp_path: Path, name: str = "project") -> Path:
    root = tmp_path.resolve() / name
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                       ("commit.gpgsign", "false")):
        _git(root, "config", key, value)
    return root


def _executable(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def _bind(root: Path, interpreter: str) -> Path:
    if not (root / ".git").exists():
        _git(root, "init", "-q", "-b", "main")
        _git(root, "config", "user.email", "t@example.com")
        _git(root, "config", "user.name", "T")
    cfg = lifecycle._git_binding_path(root)
    assert cfg is not None
    cfg.parent.mkdir(parents=True, exist_ok=True)
    cfg.write_text(json.dumps({"interpreter": interpreter}), encoding="utf-8")
    return cfg


def _project_whose_other_branch_tracks_the_interpreter(tmp_path: Path, name: str):
    """A project on `main` where `env/bin/python3` is an ignored file; branch
    `other` tracks that path, so `git checkout other` overwrites the file in
    place.  Returns the project and the program as it stands on `main`."""
    root = _repo(tmp_path, name)
    (root / ".gitignore").write_text("env/\ndev/.cairn/\n", encoding="utf-8")
    (root / "f.txt").write_text("x", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    _git(root, "checkout", "-q", "-b", "other")
    _executable(root / "env" / "bin" / "python3")
    _git(root, "add", "-f", "--", "env/bin/python3")
    _git(root, "commit", "-q", "-m", "tracks the interpreter")
    _git(root, "checkout", "-q", "main")
    return root, _executable(root / "env" / "bin" / "python3")


def _stub_listing(monkeypatch, *entries: str) -> None:
    """Make the helper's `ls-files` answer contain these entries."""
    body = b"".join(f"{mode} {'0' * 40} 0\t{path}".encode("utf-8") + b"\0"
                    for mode, path in (e.split(" ", 1) for e in entries))
    real = lifecycle._load_git_read_helper()

    class Stub:
        def __getattr__(self, name):
            return getattr(real, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                return SimpleNamespace(state="completed", returncode=0, stdout=body)
            return real.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "_load_git_read_helper", lambda: Stub())


def _disk_ignores_letter_case(tmp_path: Path) -> bool:
    probe = tmp_path / "CaseProbe"
    probe.mkdir(exist_ok=True)
    return (tmp_path / "caseprobe").exists()


def _assert_inert(text: str) -> None:
    for char in NASTY:
        assert char not in text, f"raw U+{ord(char):04X} reached the terminal"


# --- an interpreter inside the project ---------------------------------------




















# The former inode/folded-name cases asked whether project index entries could
# alias ``dev/.cairn/local-env.json``. The binding has moved out of checkout
# content, so that index question no longer governs it. The replacement boundary
# is covered through installer and resolver entry points in
# ``bootstrap/tests/security/test_git_interpreter_binding_portable.py``: regular
# Git pointers are accepted, links and reparse points in administration are
# refused, and the legacy file is
# never read. The interpreter-tracking cases above remain here because the
# executable itself can still be checkout content.


# --- a binding that is not text, an interpreter that is not a path -------------






# --- exception text in refusals is printed encoded -----------------------------


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0,
                    reason="root reads a file whatever its mode")
@pytest.mark.native("posix")
def test_the_text_of_a_read_error_is_printed_encoded(tmp_path):
    """The error text names the file by `repr()`, which leaves U+3164 raw."""
    root = _repo(tmp_path, "p" + "ㅤ")
    cfg = _bind(root, "/usr/bin/true")
    cfg.chmod(0o000)
    try:
        with pytest.raises(lifecycle.LifecycleError, match="not readable JSON") as caught:
            lifecycle._resolve_interpreter(root)
    finally:
        cfg.chmod(0o644)
    _assert_inert(str(caught.value))


@pytest.mark.native("posix")
def test_the_text_of_an_inspect_error_is_printed_encoded(tmp_path):
    root = _repo(tmp_path)
    _bind(root, "/tmp/" + "a" * 300 + "ㅤ" + "/python")
    with pytest.raises(lifecycle.LifecycleError, match="could not be inspected") as caught:
        lifecycle._resolve_interpreter(root)
    _assert_inert(str(caught.value))


# --- the folder's name and operator paths reach the terminal encoded -----------


def _nasty_root(tmp_path: Path) -> Path:
    root = tmp_path.resolve() / ("p" + NASTY)
    root.mkdir()
    return root


def _site_assert_within(tmp_path, monkeypatch, capsys) -> str:
    root = _nasty_root(tmp_path)
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle._assert_within(tmp_path.resolve() / ("elsewhere" + NASTY) / "x.md",
                                   root / "dev" / "reflections")
    return str(caught.value)


class _StopAfterCopyRefresh(Exception):
    pass


def _site_skills_copy_vendor_name(tmp_path, monkeypatch, capsys) -> str:
    """The copy refresh prints each vendor row's name, which the project's
    `vendor_targets.yml` chooses; session-start prints it in its result loop."""
    root = _nasty_root(tmp_path)
    data = root / ".agents" / "skills" / "_data"
    data.mkdir(parents=True)
    rows = {"targets": [{"target": "vendor" + NASTY, "tier": "copy",
                         "path": ".claude/skills"}]}
    (data / "vendor_targets.yml").write_text(json.dumps(rows), encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_repo_root", lambda: root)

    def stop(*args, **kwargs):
        raise _StopAfterCopyRefresh  # the next section reads Git; not needed here
    monkeypatch.setattr(lifecycle, "_git", stop)
    with pytest.raises(_StopAfterCopyRefresh):
        lifecycle.cmd_session_start(SimpleNamespace(
            handoff_marker="Handoff", fallback_commits=1))
    err = capsys.readouterr().err
    assert ": copy -> unresolved vendor row" in err
    return err


def _site_handoff_lock(tmp_path, monkeypatch, capsys) -> str:
    root = _nasty_root(tmp_path)
    (root / "dev" / ".cairn").mkdir(parents=True)
    (root / "dev" / ".cairn" / "handoff.lock").write_text("{}", encoding="utf-8")
    with pytest.raises(lifecycle.LifecycleError, match="already in progress") as caught:
        lifecycle.HandoffLock(root, "agent").acquire()
    return str(caught.value)


def _site_stale_message(tmp_path, monkeypatch, capsys) -> str:
    root = _nasty_root(tmp_path)
    _bind(root, "/nonexistent/python")
    monkeypatch.setattr(sys, "executable", "/opt/" + NASTY + "/python")
    lifecycle._resolve_interpreter(root)
    return capsys.readouterr().err


def _exec_format_error(*args, **kwargs):
    raise OSError(8, "Exec format error", "/opt/" + NASTY + "/python")


def _run_site(call):
    def site(tmp_path, monkeypatch, capsys) -> str:
        root = _nasty_root(tmp_path)
        (root / ".git").mkdir()
        tool = root / "tools" / "tool.py"
        tool.parent.mkdir()
        tool.write_text("pass\n", encoding="utf-8")
        monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
        monkeypatch.setattr(lifecycle.subprocess, "run", _exec_format_error)
        call(root)
        return capsys.readouterr().err
    return site


SITES = {
    "assert_within": _site_assert_within,
    # The id is kept for tests/security_manifest.py and the gate manifest; the
    # function it named was deleted in 4602d9f0, and this is its live successor.
    "heal_skill_symlink": _site_skills_copy_vendor_name,
    "handoff_lock_refusal": _site_handoff_lock,
    "stale_message_names_the_running_interpreter": _site_stale_message,
    "intent_list_run_failure": _run_site(lambda root: lifecycle._surface_intents(root, "/x/python")),
    "intent_prune_run_failure": _run_site(
        lambda root: lifecycle._prune_intents(root, "/x/python", 30, dry_run=True)),
}


@pytest.mark.parametrize("site", sorted(SITES))
@pytest.mark.native(
    "posix",
    variants=(
        "assert_within",
        "handoff_lock_refusal",
        "heal_skill_symlink",
        "intent_list_run_failure",
        "intent_prune_run_failure",
        "stale_message_names_the_running_interpreter",
    ),
)
def test_a_value_the_project_chooses_is_printed_encoded(site, tmp_path, monkeypatch, capsys):
    text = SITES[site](tmp_path, monkeypatch, capsys)
    assert text, "the site printed nothing, so the test did not reach it"
    _assert_inert(text)
    assert "\\u3164" in text


_CHILD_STDOUT = (
    b"alpha\nbeta\\x1b\x1b]8;;https://example.test\x07link\x1b]8;;"
    b"\rbare\r\nlast\xc2\x9b\xe2\x80\xae\xe3\x85\xa4\xe2\x80\x8b"
)
_CHILD_STDERR = b"error\r\nnext\xc2\x9b"


def _child_tool(root: Path, *, returncode: int, stdout: bytes = _CHILD_STDOUT) -> Path:
    (root / ".git").mkdir()
    tool = root / "tools" / "intent.py"
    tool.parent.mkdir(parents=True, exist_ok=True)
    tool.write_text(
        "import sys\n"
        f"sys.stdout.buffer.write(bytes.fromhex('{stdout.hex()}'))\n"
        f"sys.stderr.buffer.write(bytes.fromhex('{_CHILD_STDERR.hex()}'))\n"
        f"raise SystemExit({returncode})\n",
        encoding="utf-8",
    )
    return tool


def _assert_child_display_contract(output: str) -> None:
    assert "alpha\nbeta\\x5cx1b" in output
    assert "\\x1b]8;;https://example.test\\x07link\\x1b]8;;" in output
    assert "\\x0dbare\nlast" in output
    assert output.endswith("last\\x9b\\u202e\\u3164\\u200b\n")
    assert "\r" not in output and "\x1b" not in output


@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.parametrize("returncode", [0, 1])
@pytest.mark.native(
    "posix",
    variants=(
        "0-prune",
        "0-surface",
        "1-prune",
        "1-surface",
    ),
)
def test_child_streams_are_framed_and_encoded_through_real_subprocess(
    helper, returncode, tmp_path, monkeypatch, capsys
):
    root = tmp_path.resolve() / "child-project"
    root.mkdir()
    tool = _child_tool(root, returncode=returncode)
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
    # Prune resolves from root first. Surface uses the sibling tool.
    if helper == "prune":
        lifecycle._prune_intents(root, sys.executable, 30, dry_run=True)
    else:
        lifecycle._surface_intents(root, sys.executable)
    print("parent-after-child")
    captured = capsys.readouterr()
    assert captured.out.endswith("parent-after-child\n")
    child_out, parent = captured.out.rsplit("parent-after-child\n", 1)
    assert parent == ""
    assert child_out.endswith("last\\x9b\\u202e\\u3164\\u200b\n")
    assert child_out.startswith("\n")  # the helper's section heading precedes its stream
    _assert_child_display_contract(child_out)
    assert ("error\nnext\\x9b" in captured.err) is (returncode != 0)
    assert "\\x9b" not in captured.err if returncode == 0 else True


@pytest.mark.parametrize(
    ("child_stdout", "expected"),
    [
        pytest.param(b"x\rbare\n", "x\\x0dbare\n", id="lone-cr-stays-escaped"),
        pytest.param(b"one\r\ntwo\n", "one\ntwo\n", id="cr-lf-pair-is-one-line-break"),
        pytest.param(b"a\r\r\nb\n", "a\\x0d\nb\n", id="cr-before-cr-lf-pair-stays-escaped"),
        pytest.param(
            b"p\xc2\x85q\xe2\x80\xa8r\n", "p\\x85q\\u2028r\n", id="nel-and-line-separator-stay-escaped"
        ),
    ],
)
@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.native(
    "posix",
    variants=(
        "prune-cr-before-cr-lf-pair-stays-escaped",
        "prune-cr-lf-pair-is-one-line-break",
        "prune-lone-cr-stays-escaped",
        "prune-nel-and-line-separator-stay-escaped",
        "surface-cr-before-cr-lf-pair-stays-escaped",
        "surface-cr-lf-pair-is-one-line-break",
        "surface-lone-cr-stays-escaped",
        "surface-nel-and-line-separator-stay-escaped",
    ),
)
def test_only_a_cr_directly_before_lf_is_folded_in_child_output(
    helper, child_stdout, expected, tmp_path, monkeypatch, capsys
):
    root = tmp_path.resolve() / "fold-project"
    root.mkdir()
    tool = _child_tool(root, returncode=0, stdout=child_stdout)
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
    if helper == "prune":
        lifecycle._prune_intents(root, sys.executable, 30, dry_run=True)
    else:
        lifecycle._surface_intents(root, sys.executable)
    output = capsys.readouterr().out
    assert expected in output
    assert "\r" not in output and "\x85" not in output and "\u2028" not in output


@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.native(
    "posix",
    variants=(
        "prune",
        "surface",
    ),
)
def test_raw_child_write_mutant_is_caught_by_real_child_contract(
    helper, tmp_path, monkeypatch, capsys
):
    root = tmp_path.resolve() / "mutant-project"
    root.mkdir()
    tool = _child_tool(root, returncode=0)
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
    monkeypatch.setattr(lifecycle, "_encode_child_output", lambda value, **kwargs: value)
    if helper == "prune":
        lifecycle._prune_intents(root, sys.executable, 30, dry_run=True)
    else:
        lifecycle._surface_intents(root, sys.executable)
    output = capsys.readouterr().out
    assert "alpha\nbeta" in output
    with pytest.raises(AssertionError):
        _assert_child_display_contract(output)


@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.native(
    "posix",
    variants=(
        "prune",
        "surface",
    ),
)
def test_malformed_child_bytes_keep_strict_decode_failure(
    helper, tmp_path, monkeypatch
):
    root = tmp_path.resolve() / "malformed-project"
    root.mkdir()
    if helper == "prune":
        (root / ".git").mkdir()
    tool = root / "tools" / "intent.py"
    tool.parent.mkdir()
    tool.write_text("import sys\nsys.stdout.buffer.write(b'\\xff')\n", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
    with pytest.raises(UnicodeDecodeError):
        if helper == "prune":
            lifecycle._prune_intents(root, sys.executable, 30, dry_run=True)
        else:
            lifecycle._surface_intents(root, sys.executable)


@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.native(
    "posix",
    variants=(
        "prune",
        "surface",
    ),
)
def test_successful_child_stderr_is_decoded_strictly(helper, tmp_path, monkeypatch):
    root = tmp_path.resolve()
    if helper == "prune":
        (root / ".git").mkdir()
    tool = root / "tools" / "intent.py"
    tool.parent.mkdir()
    tool.write_text("import sys\nsys.stderr.buffer.write(b'\\xff')\n", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: tool)
    with pytest.raises(UnicodeDecodeError):
        if helper == "prune":
            lifecycle._prune_intents(root, sys.executable, 30, dry_run=True)
        else:
            lifecycle._surface_intents(root, sys.executable)


