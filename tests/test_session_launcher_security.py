"""The session command end to end, security-tier cases.

Runs the real command (session start, session end, handoff) against scratch
projects: the safety layer's marker and lock, interpreter fallbacks, contained
writes and meter refresh, and terminal output that must never carry raw project text.

Guards:
- templates/skills/_lib/tool_startup.py
- dev/tools/tool_startup.py
- templates/skills/_lib/_session/
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py
- dev/tools/session.py
- dev/tools/git_read.py
- dev/tools/intent.py
- dev/tools/_intent/__init__.py
- dev/tools/_intent/cli.py
- dev/tools/_intent/conflict.py
- dev/tools/_intent/hooks.py
- dev/tools/_intent/identity.py
- dev/tools/_intent/record_io.py
- dev/tools/_intent/shared.py

Whole-file guard reasons:
dev/tools/_intent/__init__.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/cli.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/conflict.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/hooks.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/identity.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/record_io.py — the handoff test copies the intent package and drives the real claim and release commands through it.
dev/tools/_intent/shared.py — the handoff test copies the intent package and drives the real claim and release commands through it.
templates/skills/_lib/tool_startup.py — the template launcher loads this sibling before the test can call the session component.
dev/tools/tool_startup.py — the real-command fixture copies this helper with the development launcher, which loads it before running session-end.
templates/skills/_lib/_session/ — these tests run whole commands, which load and exercise every file of the package.
templates/skills/_lib/session.py — the test loads the whole module and drives its interpreter-binding, refusal and terminal-encoding paths.
templates/skills/_lib/git_read.py — the tracked-interpreter refusal reads Git's file list through this module (the checkout cases run real git), so what it returns decides whether the program is refused.
dev/tools/session.py, dev/tools/git_read.py, dev/tools/intent.py and the seven `dev/tools/_intent/` modules -- the real-command test copies them into a scratch repository and runs `session-end` and the intent `claim` and `release` commands as subprocesses; the package is imported as one unit.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.

Checks:
- Session end is reflection-only by default; a handoff without its marker refuses without writing.
- A stale binding degrades with guidance and is never rewritten; a tampered one refuses.
- Writes stay inside the project and refuse redirected entries.
- Values the project chooses are printed encoded.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from tests._repo_root import repository_root
from tests._session_tree import install_session
from tests._windows_programs import make_symlink
from tests.session_support import _git, repo


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


pytestmark = pytest.mark.skipif(not MODULE_PATH.exists(), reason="session.py template not available")


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_gate_edges", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


NASTY = "\u009b\u202e\u3164"


@pytest.fixture(autouse=True)
def _fresh_warning_state(monkeypatch):
    monkeypatch.setattr(lifecycle, "_UNTRUSTED_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_MISSING_BINDING_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_STALE_WARNED", False)


def _repo(tmp_path: Path, name: str = "project") -> Path:
    root = tmp_path.resolve() / name
    root.mkdir(parents=True)
    _git(root, "init", "-q", "-b", "main")
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                       ("commit.gpgsign", "false")):
        _git(root, "config", key, value)
    return root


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


def _assert_inert(text: str) -> None:
    for char in NASTY:
        assert char not in text, f"raw U+{ord(char):04X} reached the terminal"


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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
            lifecycle.resolve_interpreter(root)
    finally:
        cfg.chmod(0o644)
    _assert_inert(str(caught.value))


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
@pytest.mark.native("posix")
def test_the_text_of_an_inspect_error_is_printed_encoded(tmp_path):
    root = _repo(tmp_path)
    _bind(root, f"{tmp_path.resolve()}/" + "a" * 300 + "ㅤ" + "/python")
    with pytest.raises(lifecycle.LifecycleError, match="could not be inspected") as caught:
        lifecycle.resolve_interpreter(root)
    _assert_inert(str(caught.value))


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
    lifecycle.resolve_interpreter(root)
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
        lambda root: lifecycle.prune_intents(root, "/x/python", 30, dry_run=True)),
}


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


@pytest.fixture(autouse=True)
def _tools_sit_where_an_adopter_has_them(monkeypatch):
    """The kernel is loaded from the template folder; say its tools sit under
    ``dev/tools``, as in an adopter, so scratch projects can hold stand-ins."""
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")


def _install_synthetic_meter(root: Path) -> None:
    tools = root / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    (tools / "meter.py").write_text(
        "print('{\"schema\":\"cairn-meter-refresh/1\","
        "\"status\":\"ok\",\"reason\":\"none\","
        "\"coverage\":\"unknown\"}')\n",
        encoding="utf-8",
    )


@pytest.fixture(autouse=True)
def _reset_stale_warned_sentinel():
    """The module-level ``_STALE_WARNED`` sentinel persists across
    test *nodes* (the module loads once per session via `_load()` above), so
    without this reset the first stale-path test to run would trip the
    sentinel and every subsequent node would silently observe zero warnings.
    Reset before AND after, so a test's own leftover state never leaks either
    direction."""
    lifecycle._STALE_WARNED = False
    lifecycle._MISSING_BINDING_WARNED = False
    yield
    lifecycle._STALE_WARNED = False
    lifecycle._MISSING_BINDING_WARNED = False


def _binding_path(root: Path) -> Path:
    path = lifecycle._git_binding_path(root)
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def test_session_end_default_is_reflection_only(repo, capsys):
    # No flag: writes a reflection, runs no destructive/handoff step.
    rc = lifecycle.main(["session-end"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "reflection-only goodnight complete" in out
    assert "mutation manifest" not in out


def test_handoff_without_marker_refuses_nonblocking(repo, capsys):
    rc = lifecycle.main(["session-end", "--handoff"])
    assert rc == 1  # refuses, does not block on input
    assert "no maintainer-designation marker" in capsys.readouterr().err


def test_handoff_dry_run_emits_manifest_no_marker_no_writes(repo, capsys):
    # A stale reflection that *would* be pruned by a real handoff.
    refl = repo / "dev" / "reflections"
    refl.mkdir(parents=True)
    old = refl / "2000-01-01-someone-0ae5e069.md"
    old.write_text("old", encoding="utf-8")

    rc = lifecycle.main(["session-end", "--handoff", "--dry-run"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "mutation manifest" in out
    assert "would prune 1 reflection" in out
    assert old.exists()  # dry-run mutated nothing


def test_handoff_with_marker_runs_and_prunes(repo, monkeypatch, capsys):
    refl = repo / "dev" / "reflections"
    refl.mkdir(parents=True)
    old = refl / "2000-01-01-someone-0ae5e069.md"
    old.write_text("old", encoding="utf-8")
    _install_synthetic_meter(repo)
    monkeypatch.setenv("CAIRN_HANDOFF_OWNER", "1")

    rc = lifecycle.main(["session-end", "--handoff"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "pruned 1 reflection" in out
    assert not old.exists()  # the stale reflection was pruned
    assert not (lifecycle._state_dir(repo) / "handoff.lock").exists()  # released


def test_real_cli_preparation_preserves_targets_and_user_command_prunes(
    repo,
):
    """Exercise preparation, a changed intent log, then the guarded user path."""
    old_reflection = repo / "dev" / "reflections" / "2000-01-01-old-0ae5e069.md"
    old_reflection.parent.mkdir(parents=True)
    old_reflection.write_bytes(b"old reflection\n")
    intent_log = repo / "dev" / "intents.jsonl"
    session_cli = CAIRN_ROOT / "dev" / "tools" / "session.py"
    intent_cli = CAIRN_ROOT / "dev" / "tools" / "intent.py"
    git_read_cli = CAIRN_ROOT / "dev" / "tools" / "git_read.py"
    # Install real sibling tools into this disposable repository so their
    # file-relative ledgers are confined here rather than to Cairn's checkout.
    tools = install_session(repo, lib=CAIRN_ROOT / "dev" / "tools")
    shutil.copy2(intent_cli, tools / "intent.py")
    shutil.copytree(CAIRN_ROOT / "dev" / "tools" / "_intent", tools / "_intent")
    _install_synthetic_meter(repo)
    session_cli = tools / "session.py"
    intent_cli = tools / "intent.py"
    env = os.environ.copy()
    env["CAIRN_AGENT"] = "test-owner"
    env["CAIRN_SESSION"] = "handoff-prep"
    env.pop("CAIRN_HANDOFF_OWNER", None)

    before = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--prepare-handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert before.returncode == 0, before.stderr
    assert "would prune 1 reflection" in before.stdout
    assert "active work-intents" in before.stdout
    assert "cannot prove that no session is appending" in before.stdout
    assert old_reflection.read_bytes() == b"old reflection\n"
    assert not intent_log.exists()
    assert list(
        (repo / "dev" / "reflections").glob("*-test-owner-handoff-prep.md")
    )

    # A claim appended after preparation appears in the next read; no readiness
    # state was saved, and preparation leaves the changed log byte-for-byte.
    claimed = subprocess.run(
        [sys.executable, str(intent_cli), "claim", "--files", "late.py",
         "--action", "claim after preparation", "--agent", "late-session"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert claimed.returncode == 0, claimed.stderr
    claim_id = claimed.stdout.strip().splitlines()[-1]
    changed_log = intent_log.read_bytes()
    after = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--prepare-handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert after.returncode == 0, after.stderr
    assert "late.py" in after.stdout
    assert intent_log.read_bytes() == changed_log
    assert old_reflection.read_bytes() == b"old reflection\n"

    released = subprocess.run(
        [sys.executable, str(intent_cli), "release", claim_id],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert released.returncode == 0, released.stderr
    env["CAIRN_HANDOFF_OWNER"] = "1"
    user_run = subprocess.run(
        [sys.executable, str(session_cli), "session-end", "--handoff"],
        cwd=repo, env=env, capture_output=True, text=True, check=False,
    )
    assert user_run.returncode == 0, user_run.stderr
    assert "pruned 1 reflection" in user_run.stdout
    assert "does not fill in the reflection" in user_run.stdout
    assert not old_reflection.exists()
    assert not (repo / "dev" / ".cairn" / "handoff.lock").exists()


def test_handoff_marker_via_state_file(repo, capsys):
    (lifecycle._state_dir(repo)).mkdir(parents=True)
    (lifecycle._state_dir(repo) / "handoff-owner").write_text("", encoding="utf-8")
    _install_synthetic_meter(repo)
    rc = lifecycle.main(["session-end", "--handoff"])
    assert rc == 0
    assert "guarded pruning complete" in capsys.readouterr().out


def test_interpreter_resolved_from_local_env_and_reported(repo, capsys):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    # A real, absolute, non-symlinked executable: the running interpreter,
    # resolved to defeat any /var -> /private/var symlink on the leaf path.
    interp = str(Path(sys.executable).resolve())
    _binding_path(repo).write_text(
        json.dumps({"interpreter": interp}), encoding="utf-8")

    rc = lifecycle.main(["session-start"])

    out = capsys.readouterr().out
    assert rc == 0
    assert f"interpreter: {Path(interp).as_posix()}  (from local-env.json)" in out


def test_absent_local_env_uses_fallback_with_guidance(repo, capsys):
    rc = lifecycle.main(["session-start"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "(from fallback)" in captured.out
    assert "no per-worktree Git interpreter binding" in captured.err


def _make_exe(path: Path, body: str = "#!/bin/sh\nexit 0\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


@pytest.mark.parametrize("bad", [
    {"interpreter": "relative/python"},          # not absolute
    pytest.param({"kind": "present-nonexec"}, marks=pytest.mark.skipif(
        os.name != "posix", reason="present non-executable case is POSIX-only")),
    {"kind": "present-dir"},                      # present, a directory
    {"nope": "/usr/bin/python"},                  # wrong schema (no interpreter key)
    {"kind": "extra-key"},                        # a valid interpreter plus one more key
], ids=["bad0", "bad1", "bad2", "bad3", "extra-key"])
@pytest.mark.native(
    "posix",
    variants=(
        "bad1",
    ),
)
def test_tampered_local_env_refuses(repo, bad):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    if bad.get("kind") == "present-nonexec":
        nonexec = repo / "nonexec"
        nonexec.write_text("not executable", encoding="utf-8")
        bad = {"interpreter": str(nonexec)}
    elif bad.get("kind") == "present-dir":
        adir = repo / "adir"
        adir.mkdir()
        bad = {"interpreter": str(adir)}
    elif bad.get("kind") == "extra-key":
        bad = {"interpreter": str(_make_exe(repo / "bin" / "python")),
               "evil": "x"}
    _binding_path(repo).write_text(json.dumps(bad), encoding="utf-8")
    # Refuses before running anything: session-start resolves eagerly.
    rc = lifecycle.main(["session-start"])
    assert rc == 1


@pytest.mark.parametrize("stale_kind", ["plain-absent", "appended-argument", "linked-parent-absent-leaf"],
                          ids=["plain-absent", "appended-argument", "linked-parent-absent-leaf"])
def test_stale_interpreter_path_degrades_with_guidance(repo, stale_kind, capsys):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    if stale_kind == "plain-absent":
        stale = str(repo / "no" / "such" / "python")
    elif stale_kind == "appended-argument":
        stale = f"{repo / 'python'} --foo"
    else:
        real_dir = repo / "realdir"
        real_dir.mkdir()
        link_dir = repo / "linkdir"
        try:
            make_symlink(link_dir, real_dir)
        except (OSError, NotImplementedError):
            pytest.skip("host refused to create a symlink")
        stale = str(link_dir / "python")
    _binding_path(repo).write_text(
        json.dumps({"interpreter": stale}), encoding="utf-8")

    rc = lifecycle.main(["session-start"])

    out, err = capsys.readouterr()
    assert rc == 0
    assert "(from fallback-stale)" in out
    assert lifecycle._REBIND_REMEDY in err
    # The Decision's binding condition requires both the stale value and
    # the substituted interpreter named in the warning, not merely a generic
    # remedy string.
    # The warning prints a path with `/` on Windows so it can be pasted back.
    assert stale.replace(os.sep, "/") in err
    assert sys.executable.replace(os.sep, "/") in err


def test_stale_binding_is_not_rewritten(repo):
    """The resolver contains no write path against `local-env.json`
    today -- this is a forward regression guard against the explicitly-
    rejected auto-rebind alternative, not a guard against a mechanism that
    presently exists."""
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    cfg = _binding_path(repo)
    stale = str(repo / "no" / "such" / "python")
    payload = json.dumps({"interpreter": stale})
    cfg.write_text(payload, encoding="utf-8")
    before = cfg.read_bytes()

    lifecycle.main(["session-start"])

    assert cfg.read_bytes() == before


@pytest.mark.skipif(os.name != "posix" or os.geteuid() == 0,
                     reason="EACCES-parent case needs a non-root POSIX host")
@pytest.mark.native("posix")
def test_uninspectable_interpreter_path_refuses(repo):
    sd = lifecycle._state_dir(repo)
    sd.mkdir(parents=True)
    blocked = repo / "blocked"
    blocked.mkdir()
    inner = blocked / "python"
    _binding_path(repo).write_text(
        json.dumps({"interpreter": str(inner)}), encoding="utf-8")
    os.chmod(blocked, 0o000)
    try:
        with pytest.raises(lifecycle.LifecycleError) as exc:
            lifecycle.resolve_interpreter(repo)
        assert "could not be inspected" in str(exc.value)
    finally:
        os.chmod(blocked, 0o755)


def test_full_handoff_surfaces_intents(repo, tmp_path, monkeypatch, capsys):
    # Finding 2: the real (non-dry-run) handoff actually runs the active-intent
    # read its manifest promises -- not just session-start.
    fake_intent = _make_exe(
        tmp_path / "fake_intent.py",
        body="import sys; print('INTENT-LIST-RAN', ' '.join(sys.argv[1:]))\n",
    )
    monkeypatch.setattr(
        lifecycle, "_sibling_tool",
        lambda name: fake_intent if name == "intent.py" else None,
    )
    _install_synthetic_meter(repo)
    monkeypatch.setenv("CAIRN_HANDOFF_OWNER", "1")

    rc = lifecycle.main(["session-end", "--handoff"])

    out = capsys.readouterr().out
    assert rc == 0
    assert "INTENT-LIST-RAN list" in out  # invoked as [interp, intent, "list"]


sys.path.insert(0, str(CAIRN_ROOT))


def _init_repo(root: Path) -> None:
    for args in (
        ("init", "-q"),
        ("config", "user.email", "t@example.com"),
        ("config", "user.name", "T"),
        ("config", "commit.gpgsign", "false"),
    ):
        subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)
    (root / "f.txt").write_text("x", encoding="utf-8")
    subprocess.run(["git", "add", "f.txt"], cwd=str(root), check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "initial"], cwd=str(root), check=True, capture_output=True
    )


def _linked_reflections(tmp_path: Path):
    root = tmp_path.resolve() / "proj"
    (root / "dev").mkdir(parents=True)
    notes = tmp_path.resolve() / "notes"
    notes.mkdir()
    (notes / "2020-01-02-an-old-diary-entry.md").write_text("mine\n", encoding="utf-8")
    os.symlink(notes, root / "dev" / "reflections")
    return root, notes


def test_the_reflection_is_not_written_through_a_linked_folder(tmp_path, monkeypatch, capsys):
    root, notes = _linked_reflections(tmp_path)
    _init_repo(root)
    monkeypatch.chdir(root)
    monkeypatch.setenv("CAIRN_AGENT", "tester")
    monkeypatch.setenv("CAIRN_SESSION", "abc12345")
    assert lifecycle.main(["session-end"]) == 1
    assert "link" in capsys.readouterr().err
    assert [p.name for p in notes.iterdir()] == ["2020-01-02-an-old-diary-entry.md"]


def test_the_two_copies_of_session_are_identical():
    assert (CAIRN_ROOT / "dev" / "tools" / "session.py").read_bytes() == MODULE_PATH.read_bytes()


def _receipt_stub(status, reason, exit_code):
    """A stub Meter that prints one closed receipt and exits with exit_code."""
    receipt = ('{"schema":"cairn-meter-refresh/1","status":"%s","reason":"%s",'
               '"coverage":"unknown"}' % (status, reason))
    return "import sys\nprint(%r)\nsys.exit(%d)\n" % (receipt, exit_code)


def _full_handoff_with_meter(tmp_path, monkeypatch, capsys, receipt_body):
    root = tmp_path.resolve()
    _init_repo(root)
    trace = root / "handoff-order.txt"
    reflection = root / "dev" / "reflections" / "2000-01-01-old.md"
    reflection.parent.mkdir(parents=True)
    reflection.write_bytes(b"synthetic old reflection\n")
    intents = root / "dev" / "intents.jsonl"
    intents.parent.mkdir(parents=True, exist_ok=True)
    intents.write_bytes(b"synthetic intent bytes\n")
    (root / "dev" / "tools").mkdir(parents=True, exist_ok=True)
    (root / "dev" / "tools" / "meter.py").write_text(
        "from pathlib import Path\n"
        "with (Path(__file__).parents[2] / 'handoff-order.txt').open('a') as f:\n"
        "    f.write('meter\\n')\n"
        + receipt_body,
        encoding="utf-8",
    )

    def record(value):
        with trace.open("a", encoding="utf-8") as handle:
            handle.write(value + "\n")

    class Lock:
        def __init__(self, *_args):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def heartbeat(self):
            pass

    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    monkeypatch.setattr(lifecycle, "_repo_root", lambda: root)
    monkeypatch.setattr(lifecycle, "_designation_marker_present", lambda _root: True)
    monkeypatch.setattr(lifecycle, "resolve_interpreter",
                        lambda _root: (sys.executable, "synthetic"))
    monkeypatch.setattr(lifecycle, "_resolve_agent", lambda _root: "synthetic-owner")
    monkeypatch.setattr(lifecycle, "HandoffLock", Lock)
    monkeypatch.setattr(lifecycle, "_surface_intents", lambda *_args: record("intents"))
    reflection_prunes = []

    def prune_reflections(_root, _days, *, dry_run):
        if not dry_run:
            record("reflections")
            reflection_prunes.append(True)
        return []

    monkeypatch.setattr(lifecycle, "_prune_reflections", prune_reflections)

    def prune_intents(*_args, **_kwargs):
        record("claims")

    monkeypatch.setattr(lifecycle, "prune_intents", prune_intents)
    result = lifecycle.main(["session-end", "--handoff"])
    output = capsys.readouterr()
    return root, trace, reflection, intents, reflection_prunes, result, output


def test_real_handoff_refreshes_after_intent_surface_and_before_both_pruners(
        tmp_path, monkeypatch, capsys):
    receipt = "print('{\"schema\":\"cairn-meter-refresh/1\",\"status\":\"ok\",\"reason\":\"none\",\"coverage\":\"unknown\"}')\n"
    root, trace, reflection, intents, prunes, result, output = _full_handoff_with_meter(
        tmp_path, monkeypatch, capsys, receipt)
    assert result == 0, output.err
    assert trace.read_text(encoding="utf-8").splitlines() == [
        "intents", "meter", "meter", "reflections", "claims"]   # refresh, then the report child
    assert prunes == [True]
    assert reflection.read_bytes() == b"synthetic old reflection\n"
    assert intents.read_bytes() == b"synthetic intent bytes\n"


def test_handoff_continues_the_prunes_after_a_partial_meter_refresh(
        tmp_path, monkeypatch, capsys):
    root, trace, reflection, intents, prunes, result, output = _full_handoff_with_meter(
        tmp_path, monkeypatch, capsys, _receipt_stub("partial", "catching_up", 5))
    assert result == 0, output.err
    assert {"reflections", "claims"} <= set(trace.read_text(encoding="utf-8").splitlines())
    assert prunes == [True]
    assert "partial" in output.err and "catching_up" in output.err
    assert "unavailable" not in output.err


_RECEIPT_OK = ('{"schema":"cairn-meter-refresh/1","status":"ok",'
               '"reason":"none","coverage":"unknown"}')


_BAD_METER_RECEIPTS = {
    "unavailable": (
        "import sys\n"
        "print('{\"schema\":\"cairn-meter-refresh/1\",\"status\":\"unavailable\","
        "\"reason\":\"source_changed\",\"coverage\":\"unknown\"}')\n"
        "sys.stderr.write('SECRET-ERROR')\n"),
    "extra-key": (
        "print('{\"schema\":\"cairn-meter-refresh/1\",\"status\":\"ok\","
        "\"reason\":\"none\",\"coverage\":\"unknown\",\"secret\":1}')\n"),
    "duplicate-key": (
        "print('{\"schema\":\"bad\",\"schema\":\"cairn-meter-refresh/1\","
        "\"status\":\"ok\",\"reason\":\"none\",\"coverage\":\"unknown\"}')\n"),
    "not-json": "print('not json PRIVATE-SENTINEL')\n",
    "child-fails": ("import sys; print('PRIVATE-SENTINEL'); "
                    "sys.stderr.write('SECRET-ERROR'); sys.exit(2)\n"),
    "oversized-stdout": f"print('{_RECEIPT_OK}' + ' ' * 100000)\n",
    "oversized-stderr": (
        f"import sys\nprint('{_RECEIPT_OK}')\n"
        "sys.stderr.write('SECRET-ERROR' + 'x' * 100000)\n"),
    # Partial must exit 5, ok must exit 0, the reason must be a known partial one.
    "partial-with-exit-zero": _receipt_stub("partial", "catching_up", 0),
    "ok-with-exit-five": _receipt_stub("ok", "none", 5),
    "partial-unknown-reason": _receipt_stub("partial", "source_changed", 5),
    "partial-exit-seven": _receipt_stub("partial", "catching_up", 7),
}


@pytest.mark.parametrize("kind", sorted(_BAD_METER_RECEIPTS))
def test_failed_meter_receipt_skips_both_pruners_and_hides_child_text(
        tmp_path, monkeypatch, capsys, kind):
    root, trace, reflection, intents, prunes, result, output = _full_handoff_with_meter(
        tmp_path, monkeypatch, capsys, _BAD_METER_RECEIPTS[kind])
    assert result == 5
    assert trace.read_text(encoding="utf-8").splitlines() == ["intents", "meter"]
    assert prunes == []
    assert reflection.read_bytes() == b"synthetic old reflection\n"
    assert intents.read_bytes() == b"synthetic intent bytes\n"
    shown = output.out + output.err
    assert "SECRET-ERROR" not in shown and "PRIVATE-SENTINEL" not in shown


def _report_stub(report_body):
    """A stub Meter: the refresh child prints the closed receipt, the day child `report_body`."""
    return (
        "import sys\n"
        "if 'day' in sys.argv:\n"
        + "".join("    " + line + "\n" for line in report_body.splitlines())
        + "else:\n"
        "    print(%r)\n" % _RECEIPT_OK)


def test_the_handoff_prints_the_report_line_by_line_through_the_encoder(
        tmp_path, monkeypatch, capsys):
    body = "print('plan  a|b  3')\nprint('\\x1b[31mred')\nprint('x' * 500)\n"
    root, trace, reflection, intents, prunes, result, output = _full_handoff_with_meter(
        tmp_path, monkeypatch, capsys, _report_stub(body))
    assert result == 0, output.err
    assert "a\\x7cb" in output.out and "|" not in output.out
    assert "\x1b" not in output.out and "x" * 201 not in output.out
    assert prunes == [True]


@pytest.mark.parametrize("report_body", [
    pytest.param("import sys; print('partial'); sys.exit(3)\n", id="child-fails"),
    pytest.param("print('x' * 100000)\n", id="oversized-output"),
])
def test_a_report_child_that_fails_or_floods_never_changes_the_prune(
        tmp_path, monkeypatch, capsys, report_body):
    root, trace, reflection, intents, prunes, result, output = _full_handoff_with_meter(
        tmp_path, monkeypatch, capsys, _report_stub(report_body))
    assert result == 0, output.err
    assert prunes == [True]
    assert "report could not be read" in output.err
    assert "x" * 50 not in output.out


def test_a_report_child_cannot_outrun_its_timeout(tmp_path, monkeypatch):
    tools = tmp_path / "dev" / "tools"
    tools.mkdir(parents=True)
    (tools / "meter.py").write_text("import time; time.sleep(10)\n", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    monkeypatch.setattr(lifecycle, "_METER_REFRESH_TIMEOUT_SECONDS", 0.05)
    assert lifecycle.meter_report_after_refresh(tmp_path, sys.executable) is None
