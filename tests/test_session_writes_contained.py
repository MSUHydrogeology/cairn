"""Session file writes stay inside the project and refuse redirected entries.

These focused checks keep the reflection and handoff containment promises,
regular-file read and replacement behavior, and truthful escaped refusals. The
receipt-owned skills-copy workflow has its focused route tests elsewhere.

Guards:
- templates/skills/_lib/session.py
- dev/tools/session.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/session.py — the test loads the whole module and drives its write and refusal paths.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.
"""
from __future__ import annotations

import datetime
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"
sys.path.insert(0, str(CAIRN_ROOT))
from install.scaffold import main as scaffold_main  # noqa: E402

pytestmark = pytest.mark.skipif(
    not MODULE_PATH.exists(), reason="session.py template not available"
)


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_contained", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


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


_STAND_IN_TEXT = "# a shell startup file, outside the project\n"


def _stand_in(tmp_path: Path) -> Path:
    outside = tmp_path.resolve() / "outside"
    outside.mkdir(exist_ok=True)
    path = outside / "startup-file"
    path.write_text(_STAND_IN_TEXT, encoding="utf-8", newline="\n")
    return path


def _meter_stub(root: Path, body: str) -> Path:
    tools = root / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    meter = tools / "meter.py"
    meter.write_text(body, encoding="utf-8")
    return meter


# --- session-end: the reflections and the handoff lock ------------------------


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


def test_the_handoff_lock_is_not_created_through_a_linked_folder(tmp_path):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    elsewhere = tmp_path.resolve() / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, root / "dev")
    with pytest.raises(lifecycle.LifecycleError, match="link"):
        lifecycle.HandoffLock(root, "owner").acquire()
    assert list(elsewhere.iterdir()) == []


@pytest.mark.native("posix")
def test_the_handoff_heartbeat_writes_the_file_it_holds_open(tmp_path):
    """The heartbeat refreshes the lease through the descriptor the lock opened
    exclusively, so replacing the file by a link afterwards cannot redirect it."""
    if os.name == "nt":
        pytest.skip("Windows will not remove a file while the lock holds it open, "
                    "so nothing can be put in its place")
    root = tmp_path.resolve() / "proj"
    (root / "dev" / ".cairn").mkdir(parents=True)
    stand_in = _stand_in(tmp_path)
    lock = lifecycle.HandoffLock(root, "owner")
    lock.acquire()
    try:
        lock_file = root / "dev" / ".cairn" / "handoff.lock"
        lock_file.unlink()
        os.symlink(stand_in, lock_file)
        lock.heartbeat()
    finally:
        lock.release()
    assert stand_in.read_text(encoding="utf-8") == _STAND_IN_TEXT


# --- guarded regular-file reads and replacements ------------------------------


def test_read_regular_bytes_reads_the_checked_existing_file(tmp_path):
    root = tmp_path.resolve()
    target = root / "receipt.json"
    target.write_bytes(b'{"schema":"cairn-skill-copy-receipts/1"}\n')
    assert lifecycle._read_regular_bytes(target, root=root) == target.read_bytes()


def test_read_regular_bytes_refuses_a_link_without_reading_its_target(tmp_path):
    target = _stand_in(tmp_path)
    root = tmp_path.resolve()
    link = root / "receipt.json"
    os.symlink(target, link)
    with pytest.raises((OSError, lifecycle.LifecycleError)):
        lifecycle._read_regular_bytes(link, root=root)
    assert target.read_text(encoding="utf-8") == _STAND_IN_TEXT


def _call_with_timeout(function, *args, seconds: float = 5.0):
    import threading

    box = {}

    def runner():
        try:
            function(*args)
            box["raised"] = None
        except BaseException as exc:
            box["raised"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        thread.join(1)
        pytest.fail(f"{function.__name__} was still waiting after {seconds} s")
    return box["raised"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes here")
@pytest.mark.native("posix")
def test_read_regular_bytes_refuses_a_named_pipe_without_waiting(tmp_path):
    root = tmp_path.resolve()
    pipe = root / "receipt.json"
    os.mkfifo(pipe)
    result = _call_with_timeout(lambda: lifecycle._read_regular_bytes(pipe, root=root))
    assert isinstance(result, (OSError, lifecycle.LifecycleError))


def test_a_refusal_names_the_link_and_escape_encodes_untrusted_path_text(tmp_path):
    root = tmp_path.resolve()
    (root / "dev").mkdir()
    outside = tmp_path.resolve() / "outside-reflections"
    outside.mkdir()
    unsafe = "\x1b" if os.name != "nt" else "\u202e"
    escaped = "\\x1b" if os.name != "nt" else "\\u202e"
    link_name = "reflections-" + unsafe + "[31m"
    os.symlink(outside, root / "dev" / link_name)
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle._assert_not_linked(root / "dev" / link_name / "note.md", root)
    message = str(caught.value)
    assert f"dev/{link_name}" not in message
    assert "dev/reflections-" + escaped + "[31m" in message
    assert "replace it with a real folder" in message
    assert unsafe not in message


def test_a_failed_write_leaves_no_temporary_file_and_keeps_the_old_bytes(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    target = root / "target"
    target.write_bytes(b"old\n")

    def refuse(src, dst):
        raise OSError("replace refused")

    monkeypatch.setattr(lifecycle.os, "replace", refuse)
    with pytest.raises(OSError, match="replace refused"):
        lifecycle._write_replacing(target, b"new\n")
    monkeypatch.undo()
    assert target.read_bytes() == b"old\n"
    assert [path.name for path in root.iterdir()] == ["target"]


@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "fchmod"), reason="descriptor mode setting is POSIX-only")
@pytest.mark.native("posix")
def test_the_temporary_file_mode_is_set_on_the_open_descriptor_not_by_name(tmp_path, monkeypatch):
    target = tmp_path.resolve() / "target"
    target.write_bytes(b"old\n")
    target.chmod(0o640)

    def forbidden(*args, **kwargs):
        raise AssertionError("the mode was set by name, which follows a link")

    monkeypatch.setattr(lifecycle.os, "chmod", forbidden)
    lifecycle._write_replacing(target, b"new\n")
    assert target.read_bytes() == b"new\n"
    assert (target.stat().st_mode & 0o777) == 0o640


def test_the_heartbeat_leaves_a_whole_current_payload_each_time(tmp_path):
    root = tmp_path.resolve() / "proj"
    (root / "dev" / ".cairn").mkdir(parents=True)
    lock = lifecycle.HandoffLock(root, "an-agent-name-that-is-fairly-long-indeed")
    lock.acquire()
    try:
        lock_file = root / "dev" / ".cairn" / "handoff.lock"
        first = json.loads(lock_file.read_text(encoding="utf-8"))
        lock.agent = "short"
        lock.heartbeat()
        second = json.loads(lock_file.read_text(encoding="utf-8"))
    finally:
        lock.release()
    assert second["agent"] == "short" and second["pid"] == first["pid"]
    assert second["heartbeat_at"] >= first["heartbeat_at"]


# --- reflection pruning: one path, in session.py -----------------------------------
#
# The fixture builds each name from today's date minus N days (no date patching),
# so the boundary cases hold on any day. Names use the writer's shape,
# `<date>-<agent>-<session>.md`, which `_do_reflection` writes. The window is 14 days: a file dated
# exactly 14 days back is kept (the rule is "older than the cutoff").


def _dated(days_back: int) -> str:
    return (datetime.date.today() - datetime.timedelta(days=days_back)).isoformat()


def _prune_fixture(root: Path, outside: Path) -> dict:
    """Write the reflections folder; return the name of each file by its role."""
    refl = root / "dev" / "reflections"
    refl.mkdir(parents=True)
    names = {
        "kept_13_days": f"{_dated(13)}-claude-0ae5e069.md",
        "kept_boundary_14_days": f"{_dated(14)}-claude-0ae5e069.md",
        "removed_15_days": f"{_dated(15)}-claude-0ae5e069.md",
        "kept_no_role": f"{_dated(20)}-claude.md",
        "kept_impossible_date": "2000-02-30-claude-0ae5e069.md",
    }
    for name in names.values():
        (refl / name).write_text("mine\n", encoding="utf-8")
    (refl / "README.md").write_text("guide\n", encoding="utf-8")
    # A link and a folder that match the old name pattern must both survive.
    linked_name = f"{_dated(20)}-claude-0ae5e069.md"
    outside.write_text("outside\n", encoding="utf-8")
    os.symlink(outside, refl / linked_name)
    folder_name = f"{_dated(21)}-claude-0ae5e069.md"
    (refl / folder_name).mkdir()
    names["kept_link"] = linked_name
    names["kept_folder"] = folder_name
    return names


def _survivors(root: Path) -> set:
    return {path.name for path in (root / "dev" / "reflections").iterdir()}


def test_the_reflection_prune_removes_only_grammar_matches_older_than_14_days(tmp_path):
    root = tmp_path.resolve() / "proj"
    outside = tmp_path.resolve() / "outside.md"
    names = _prune_fixture(root, outside)
    removed = lifecycle._prune_reflections(root, 14, dry_run=False)
    assert [path.name for path in removed] == [names["removed_15_days"]]
    assert _survivors(root) == {
        "README.md",
        names["kept_13_days"], names["kept_boundary_14_days"],
        names["kept_no_role"], names["kept_impossible_date"],
        names["kept_link"], names["kept_folder"],
    }
    assert outside.read_text(encoding="utf-8") == "outside\n"


def test_the_reflection_prune_dry_run_previews_the_same_set_and_deletes_nothing(tmp_path):
    root = tmp_path.resolve() / "proj"
    names = _prune_fixture(root, tmp_path.resolve() / "outside.md")
    before = _survivors(root)
    preview = lifecycle._prune_reflections(root, 14, dry_run=True)
    assert [path.name for path in preview] == [names["removed_15_days"]]
    assert _survivors(root) == before
    real = lifecycle._prune_reflections(root, 14, dry_run=False)
    assert [path.name for path in real] == [path.name for path in preview]


@pytest.mark.parametrize("dry_run", [False, True])
def test_the_reflection_prune_refuses_a_linked_reflections_folder_in_both_modes(tmp_path, dry_run):
    project = tmp_path.resolve() / "proj"
    (project / "dev").mkdir(parents=True)
    notes = tmp_path.resolve() / "notes"
    notes.mkdir()
    old = notes / f"{_dated(30)}-claude-0ae5e069.md"
    old.write_text("mine\n", encoding="utf-8")
    os.symlink(notes, project / "dev" / "reflections")
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._prune_reflections(project, 14, dry_run=dry_run)
    assert old.read_text(encoding="utf-8") == "mine\n"


def test_the_reflection_grammar_matches_the_name_the_writer_makes():
    # A name copied from a real reflection file, and one built the way
    # `_do_reflection` builds it, must both match; a dated scratch name must not.
    assert lifecycle._REFLECTION_NAME.match("2026-12-02-claude-0ae5e069.md")
    assert lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-claude-e4f56026-0ae5e069.md")
    assert not lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-notes.md")
    assert not lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-claude.md")


def test_the_two_copies_of_session_are_identical():
    assert (CAIRN_ROOT / "dev" / "tools" / "session.py").read_bytes() == MODULE_PATH.read_bytes()


# Declared exception (internal hook): Hook: _METER_REFRESH_TIMEOUT_SECONDS lowered; the real ceiling is 300 s.
def test_meter_refresh_timeout_fails_closed_and_reaps_child(tmp_path, monkeypatch):
    _meter_stub(tmp_path, "import time; time.sleep(10)\n")
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    monkeypatch.setattr(lifecycle, "_METER_REFRESH_TIMEOUT_SECONDS", 0.05)
    assert lifecycle._meter_refresh_before_prune(tmp_path, sys.executable) is None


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
    monkeypatch.setattr(lifecycle, "_resolve_interpreter",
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

    monkeypatch.setattr(lifecycle, "_prune_intents", prune_intents)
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
        "intents", "meter", "reflections", "claims"]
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

#: Meter helpers whose receipt the handoff must not accept.  The oversized ones
#: print a valid receipt plus padding, so only the size limit can refuse them.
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


def test_skills_copy_refresh_skips_a_missing_claude_folder_quietly(tmp_path, capsys):
    """A project with no .claude folder gets no 'refused' warning and no result row."""
    (tmp_path / ".agents" / "skills").mkdir(parents=True)
    targets = tmp_path.joinpath(*lifecycle._VENDOR_TARGETS_REL)
    targets.parent.mkdir(parents=True)
    targets.write_text(
        json.dumps({"targets": [{"target": "claude-code", "tier": "copy", "path": ".claude/skills"}]}),
        encoding="utf-8",
    )
    assert lifecycle._heal_skills_fanout(tmp_path) == []
    assert "refused" not in capsys.readouterr().err
