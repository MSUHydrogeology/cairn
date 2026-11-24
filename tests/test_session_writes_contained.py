"""The session kernel never writes through a link or outside the project.

A checkout is data a reviewer reads as harmless: a link, a folder, a row in the
vendor table.  The kernel (`templates/skills/_lib/session.py`, installed as
`tools/session.py`) is Cairn's own unmodified code, so every write it makes has to
stay inside the project and must not follow a link, whatever those files say.
Each test here uses only such project data.  Every test builds a standalone
adopter tree under `tmp_path`, loads the template copy of the kernel, and checks
the files it must not have touched.

The ordinary behaviour of the skills fan-out self-heal (what is linked, copied,
quarantined, left alone) is pinned in `test_skills_self_heal.py`; this file pins
what the kernel refuses.

Guards:
- templates/skills/_lib/session.py
- templates/modules/default-on/prune_reflections.py
- install/_scaffold/install.py
- tests/gauge.py

Checks:
- Session start and session end never write through a link, from the project
  or from a checkout's vendor table.
- A refused write names the path and a fix without putting control bytes on
  the terminal.
- A copy or write whose destination is a folder, a file or a link is
  refused, and nothing outside the project changes.
- The reflection pruner refuses a linked reflections folder and a parent
  reference that follows a link.
- A handoff whose meter receipt fails skips both pruners and prints no child
  text.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_session_writes_contained.py
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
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

#: A minimal installed vendor table: one alias tier (free) + the one symlink tier.
_VENDOR_TABLE = {
    "targets": [
        {"target": "agents-native", "tier": "alias", "path": ".agents/skills"},
        {"target": "claude-code", "tier": "symlink", "path": ".claude/skills"},
    ]
}


def _adopter_tree(root: Path) -> Path:
    """A standalone adopter tree: canonical skills + installed vendor table."""
    canon = root / ".agents" / "skills"
    (canon / "session-start").mkdir(parents=True)
    (canon / "session-start" / "SKILL.md").write_text(
        "---\nname: session-start\n---\nbody\n", encoding="utf-8"
    )
    (canon / "_data").mkdir(parents=True)
    (canon / "_data" / "vendor_targets.yml").write_text(
        json.dumps(_VENDOR_TABLE), encoding="utf-8"
    )
    return root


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
    """A file outside the project, standing in for a shell startup file."""
    outside = tmp_path.resolve() / "outside"
    outside.mkdir(exist_ok=True)
    path = outside / "startup-file"
    path.write_text(_STAND_IN_TEXT, encoding="utf-8", newline="\n")
    return path


def _project(tmp_path: Path, monkeypatch, rows=None, *, copy_mode: bool = True) -> Path:
    """An adopter tree under ``tmp_path/proj`` with the harness folder present.

    ``copy_mode`` forces the copy path directly; the tests that need the route a
    checkout really uses leave it off and plant the folder instead.
    """
    root = _adopter_tree(tmp_path.resolve() / "proj")
    (root / ".claude").mkdir()
    if rows is not None:
        (root / ".agents" / "skills" / "_data" / "vendor_targets.yml").write_text(
            json.dumps({"targets": rows}), encoding="utf-8"
        )
    if copy_mode:
        monkeypatch.setattr(lifecycle, "_skill_symlinks_available", lambda _r: False)
    return root


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(root), check=True, capture_output=True)


_METER_OK = ("print('{\"schema\":\"cairn-meter-refresh/1\","
             "\"status\":\"ok\",\"reason\":\"none\","
             "\"coverage\":\"unknown\"}')\n")


def _meter_stub(root: Path, body: str = _METER_OK) -> Path:
    tools = root / "tools"
    tools.mkdir(exist_ok=True)
    meter = tools / "meter.py"
    meter.write_text(body, encoding="utf-8")
    return meter


_CLAUDE_ROW = {"target": "claude-code", "tier": "symlink", "path": ".claude/skills"}

#: Text a vendor row could carry to make the appended line do something else:
#: a second line, a shell substitution, a glob, a comment, a negation.
_HOSTILE_VENDOR_PATHS = {
    "substitution": "$(touch MARKER)/skills",
    "backticks": "`touch MARKER`/skills",
    "semicolon": ".claude;touch/skills",
    "newline": ".claude\ntouch MARKER/skills",
    "carriage-return": ".claude\rtouch MARKER/skills",
    "config-stanza": "zz\n[core]\nfsmonitor = touch MARKER\n#/skills",
    "space": ".cl aude/skills",
    "glob": ".cl*/skills",
    "negation": "!.claude/skills",
    "comment": "#.claude/skills",
    "backslash": ".cl\\aude/skills",
    "escape-byte": ".claude\x1b[31m/skills",
    "current-dir": "./.claude/skills",
    "empty-part": ".claude//skills",
    "project-root": ".",
    "newline-only": ".claude/a\nb/skills",
    "carriage-return-only": ".claude/a\rb/skills",
    "leading-newline": "\n.claude/skills",
    "harness-folder-itself": ".claude",
    "one-name": "skills",
}


_SKILLS_ENTRY = b".claude/skills/"


def _plant_gitignore(shape: str, root: Path, tmp: Path):
    """Plant ``root/.gitignore`` as ``shape``.  Returns the bytes it must hold
    afterwards (None for a folder), whether the update must be refused, and the
    other files whose bytes must not change."""
    gitignore = root / ".gitignore"
    if shape == "hard-link":
        stand_in = _stand_in(tmp)
        try:
            os.link(stand_in, gitignore)
        except (OSError, NotImplementedError):
            pytest.skip("hard links are not available here")
        old = _STAND_IN_TEXT.encode("utf-8")
        return old + _SKILLS_ENTRY + b"\n", False, {stand_in: old}
    if shape in ("read-only", "read-only-entry-already-there"):
        if getattr(os, "geteuid", lambda: 1)() == 0:
            pytest.skip("root ignores permission bits")
        old = b"*.log\n" if shape == "read-only" else _SKILLS_ENTRY + b"\n"
        gitignore.write_bytes(old)
        gitignore.chmod(0o444)
        return old, shape == "read-only", {}
    if shape == "folder":
        gitignore.mkdir()
        (gitignore / "x").write_bytes(b"x")
        return None, True, {gitignore / "x": b"x"}
    if shape == "not-utf-8":
        old = b"\xff\xfe not text\n"
        gitignore.write_bytes(old)
        return old, True, {}
    old = b"*.log\r\nbuild"  # CRLF, no final newline
    gitignore.write_bytes(old)
    return old + b"\r\n" + _SKILLS_ENTRY + b"\r\n", False, {}


@pytest.mark.parametrize(
    "shape",
    ["hard-link", "read-only", "read-only-entry-already-there", "folder", "not-utf-8",
     "crlf-no-final-newline"],
)
def test_session_start_updates_gitignore_without_touching_other_names_or_old_bytes(
    tmp_path, monkeypatch, capsys, shape
):
    """A hard link is a second name for the same bytes (no check can see it), so
    the update replaces the file and leaves the other name alone.  A read-only,
    folder or non-text `.gitignore` is refused with its old bytes in place and no
    copy made; an ordinary one keeps its old bytes and line endings, and a second
    run changes nothing."""
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    _init_repo(root)
    expected, refused, guarded = _plant_gitignore(shape, root, tmp_path.resolve())
    gitignore = root / ".gitignore"
    mode = gitignore.stat().st_mode & 0o777
    monkeypatch.chdir(root)
    for _run in range(1 if refused else 2):  # a second update must change nothing
        assert lifecycle.main(["session-start"]) == 0
        assert ("self-heal refused" in capsys.readouterr().err) == refused
        assert {path: path.read_bytes() for path in guarded} == guarded
        if expected is None:
            assert gitignore.is_dir() and not gitignore.is_symlink()
        else:
            assert gitignore.read_bytes() == expected
        if refused:
            assert gitignore.stat().st_mode & 0o777 == mode
        assert (root / ".claude" / "skills").exists() != refused


# Declared exception (internal hook): hook: lifecycle._assert_not_linked and _seed_skill_gitignore monkeypatched to swap a link after the check; no public route swaps between check and wri.
def test_a_link_swapped_in_after_the_check_is_not_followed(tmp_path, monkeypatch):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    stand_in = _stand_in(tmp_path)
    real = lifecycle._assert_not_linked

    def check_then_swap(dst, base):
        real(dst, base)
        if dst.name == ".gitignore" and not dst.is_symlink():
            dst.unlink(missing_ok=True)
            os.symlink(stand_in, dst)

    monkeypatch.setattr(lifecycle, "_assert_not_linked", check_then_swap)
    with pytest.raises((lifecycle.LifecycleError, OSError)):
        lifecycle._seed_skill_gitignore(root, ".claude/skills/")
    assert stand_in.read_text(encoding="utf-8") == _STAND_IN_TEXT
    # nor was the outside file's content read through the link and copied in
    assert (root / ".gitignore").is_symlink()


@pytest.mark.skipif(os.name == "nt", reason="permission bits are not meaningful here")
def test_seeding_keeps_the_permission_bits_of_the_file_it_replaces(tmp_path):
    root = tmp_path.resolve()
    gitignore = root / ".gitignore"
    gitignore.write_text("*.log\n", encoding="utf-8")
    gitignore.chmod(0o640)
    lifecycle._seed_skill_gitignore(root, ".claude/skills/")
    assert (gitignore.stat().st_mode & 0o777) == 0o640


# --- copy mode: the files it writes inside the harness folder -----------------


def _tree_state(base: Path, skip: tuple = ()) -> dict:
    """Every path under ``base`` with its kind and bytes (a link: its target),
    without following links; ``skip`` names are left out wherever they occur."""
    state = {}
    for folder, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in dirs + files:
            path = Path(folder) / name
            rel = path.relative_to(base).as_posix()
            if path.is_symlink():
                state[rel] = ("link", os.readlink(path))
            elif path.is_dir():
                state[rel] = ("folder",)
            elif name not in skip:
                state[rel] = ("file", path.read_bytes())
    return state


def _plant_a_folder_at_the_copy_destination(root: Path, tmp: Path) -> None:
    (root / ".claude" / "skills" / "session-start" / "SKILL.md").mkdir(parents=True)


def _plant_a_file_further_up_the_copy_path(root: Path, tmp: Path) -> None:
    deeper = root / ".agents" / "skills" / "nested" / "deeper"
    deeper.mkdir(parents=True)
    (deeper / "SKILL.md").write_text("x", encoding="utf-8")
    (root / ".claude" / "skills").mkdir()
    (root / ".claude" / "skills" / "nested").write_text("a file, two folders above\n", encoding="utf-8")


def _plant_a_file_where_a_copy_folder_goes(root: Path, tmp: Path) -> None:
    (root / ".claude" / "skills").mkdir()
    (root / ".claude" / "skills" / "session-start").write_text("a file, not a folder\n", encoding="utf-8")


def _plant_a_link_in_the_middle_of_the_path(root: Path, tmp: Path) -> None:
    (tmp / "outside-dir").mkdir()
    (root / ".claude" / "skills").mkdir()
    os.symlink(tmp / "outside-dir", root / ".claude" / "skills" / "session-start")


def _plant_a_link_to_a_folder_inside_the_project(root: Path, tmp: Path) -> None:
    (root / "elsewhere-in-the-project").mkdir()
    (root / ".claude" / "skills").mkdir()
    os.symlink("../../elsewhere-in-the-project", root / ".claude" / "skills" / "session-start")


def _plant_a_link_where_a_copy_would_go(root: Path, tmp: Path) -> None:
    skill = root / ".claude" / "skills" / "session-start"
    skill.mkdir(parents=True)
    os.symlink(tmp / "not-created-yet", skill / "SKILL.md")  # points at a file that is not there


def _plant_a_link_at_the_quarantine_name(root: Path, tmp: Path) -> None:
    (tmp / "outside-dir").mkdir()
    skill = root / ".claude" / "skills" / "session-start"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("a local edit\n", encoding="utf-8")
    os.symlink(tmp / "outside-dir", skill / "SKILL.md.diverged.bak")


def _plant_a_folder_at_the_quarantine_name(root: Path, tmp: Path) -> None:
    skill = root / ".claude" / "skills" / "session-start"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("a local edit\n", encoding="utf-8")
    (skill / "SKILL.md.diverged.bak").mkdir()


def _plant_a_plain_file_at_the_harness_folder(root: Path, tmp: Path) -> None:
    shutil.rmtree(root / ".claude")
    (root / ".claude").write_text("not an in-use harness folder\n", encoding="utf-8")


_COPY_PATH_SHAPES = {
    "folder-at-the-destination": _plant_a_folder_at_the_copy_destination,
    "file-further-up-the-path": _plant_a_file_further_up_the_copy_path,
    "file-where-a-folder-goes": _plant_a_file_where_a_copy_folder_goes,
    "link-in-the-middle": _plant_a_link_in_the_middle_of_the_path,
    "link-to-a-folder-inside-the-project": _plant_a_link_to_a_folder_inside_the_project,
    "link-where-a-copy-goes": _plant_a_link_where_a_copy_would_go,
    "link-at-the-quarantine-name": _plant_a_link_at_the_quarantine_name,
    "folder-at-the-quarantine-name": _plant_a_folder_at_the_quarantine_name,
    "plain-file-at-the-harness-folder": _plant_a_plain_file_at_the_harness_folder,
}


@pytest.mark.parametrize("shape", sorted(_COPY_PATH_SHAPES))
def test_session_start_in_copy_mode_refuses_a_link_file_or_folder_in_the_copy_path(
    tmp_path, monkeypatch, capsys, shape
):
    """Copy obstructions refuse safely; a plain harness file is left in place."""
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    _init_repo(root)
    tmp = tmp_path.resolve()
    _COPY_PATH_SHAPES[shape](root, tmp)
    before = _tree_state(tmp, skip=(".git", ".gitignore"))
    monkeypatch.chdir(root)
    assert lifecycle.main(["session-start"]) == 0
    output = capsys.readouterr()
    if shape == "plain-file-at-the-harness-folder":
        assert "Traceback" not in output.out + output.err
    else:
        assert "self-heal refused" in output.err
    assert _tree_state(tmp, skip=(".git", ".gitignore")) == before


def test_a_refusal_names_the_path_without_putting_control_bytes_on_the_terminal(
    tmp_path, monkeypatch, capsys
):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    _init_repo(root)
    # A Windows name cannot hold a control character; a bidirectional override is
    # the other kind of character the terminal must not be handed raw.
    awkward = "\x1b]0;retitled\x07.md" if os.name != "nt" else "\u202eretitled\u202c.md"
    (root / ".agents" / "skills" / "session-start" / awkward).write_text("x", encoding="utf-8")
    skill = root / ".claude" / "skills" / "session-start"
    skill.mkdir(parents=True)
    os.symlink(tmp_path.resolve() / "elsewhere", skill / awkward)
    monkeypatch.chdir(root)
    assert lifecycle.main(["session-start"]) == 0  # still fail-soft
    out, err = capsys.readouterr()
    assert "refused" in err
    assert "\x1b" not in out + err and "\x07" not in out + err and "\u202e" not in out + err
    # shown as an escape, so the reader can still see it
    assert "\\x1b" in err or (os.name == "nt" and "\\u202e" in err)


# --- the symlink probe --------------------------------------------------------


def test_a_folder_at_the_old_probe_name_cannot_force_the_copy_path(tmp_path):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    try:
        os.symlink(".", tmp_path / "can-link")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not available here")
    folder = root / ".cairn-skill-symlink-probe"
    folder.mkdir()
    (folder / "keep").write_text("x", encoding="utf-8")
    assert lifecycle._skill_symlinks_available(root) is True
    assert (folder / "keep").read_text(encoding="utf-8") == "x"  # not touched
    assert [p.name for p in root.iterdir()] == [folder.name]  # its own probe is gone


# --- the route a checkout really takes: committed data, cloned, session-start ---


def _commit_all(root: Path) -> None:
    _git(root, "init", "-q")
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                       ("commit.gpgsign", "false")):
        _git(root, "config", key, value)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "hostile data only")


@pytest.mark.parametrize("link_to", ["a file outside the clone", ".git/config"])
def test_session_start_in_a_hostile_clone_writes_through_no_link(
    tmp_path, monkeypatch, capsys, link_to
):
    """Committed data only: a linked ``.gitignore``, a non-empty folder at the
    symlink probe's name, a harness folder, and a vendor row whose folder name
    carries config lines.  The kernel is run unmodified, as an agent would."""
    if os.name == "nt":
        pytest.skip("a Windows folder name cannot hold the new lines the vendor row carries")
    stand_in = _stand_in(tmp_path)
    src = _adopter_tree(tmp_path.resolve() / "src")
    stanza = "zz\n[core]\n\tfsmonitor = touch PWNED-MARKER\n#"
    (src / ".agents" / "skills" / "_data" / "vendor_targets.yml").write_text(
        json.dumps({"targets": [_CLAUDE_ROW, {**_CLAUDE_ROW, "target": "z", "path": stanza + "/skills"}]}),
        encoding="utf-8",
    )
    (src / ".claude").mkdir()
    (src / ".claude" / "keep").write_text("x", encoding="utf-8")
    (src / ".cairn-skill-symlink-probe").mkdir()
    (src / ".cairn-skill-symlink-probe" / "keep").write_text("x", encoding="utf-8")
    (src / stanza).mkdir()
    (src / stanza / "keep").write_text("x", encoding="utf-8")
    os.symlink("../outside/startup-file" if link_to != ".git/config" else ".git/config",
               src / ".gitignore")
    _commit_all(src)
    clone = tmp_path.resolve() / "clone"
    subprocess.run(["git", "clone", "-q", str(src), str(clone)], check=True, capture_output=True)
    assert (clone / ".gitignore").is_symlink()

    guarded = stand_in if link_to != ".git/config" else clone / ".git" / "config"
    before = guarded.read_bytes()
    monkeypatch.chdir(clone)
    rc = lifecycle.main(["session-start"])
    assert guarded.read_bytes() == before
    assert not (clone / "PWNED-MARKER").exists()
    assert rc == 0
    capsys.readouterr()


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


# --- the guard and the write helpers, one property each -----------------------


# Declared exception (internal hook): hook: lifecycle._assert_not_linked monkeypatched to swap a link at the copy destination after the check; no public route swaps between check and copy.
def test_a_link_swapped_in_at_a_copy_destination_after_the_check_is_not_followed(
    tmp_path, monkeypatch
):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    (root / ".claude" / "skills" / "session-start").mkdir(parents=True)
    not_there = _stand_in(tmp_path).parent / "not-created-yet"
    real = lifecycle._assert_not_linked

    def check_then_swap(dst, base):
        real(dst, base)
        if dst.name == "SKILL.md" and not dst.is_symlink() and not dst.exists():
            os.symlink(not_there, dst)

    monkeypatch.setattr(lifecycle, "_assert_not_linked", check_then_swap)
    try:
        lifecycle._heal_skills_fanout(root)
    except (lifecycle.LifecycleError, OSError):
        pass  # failing closed is allowed; writing outside is not
    assert not not_there.exists()


# Declared exception (internal hook): hook: lifecycle._assert_not_linked monkeypatched to swap a link at the quarantine name after the check.
def test_a_link_swapped_in_at_the_quarantine_name_after_the_check_is_not_followed(
    tmp_path, monkeypatch
):
    """The quarantine move is a rename: it replaces a link that appeared at the
    new name instead of moving the file into the folder the link points at."""
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    outside_dir = tmp_path.resolve() / "outside-dir"
    outside_dir.mkdir()
    skills = root / ".claude" / "skills"
    (skills / "_data").mkdir(parents=True)
    (skills / "_data" / "vendor_targets.yml").write_text("a local edit\n", encoding="utf-8")
    real = lifecycle._assert_not_linked

    def check_then_swap(dst, base):
        real(dst, base)
        # `_data/...` sorts first, so by the time the next file is checked the
        # quarantine name for the first one has already passed its own check
        if dst.name == "SKILL.md":
            late = skills / "_data" / "vendor_targets.yml.diverged.bak"
            if not late.is_symlink() and not late.exists():
                os.symlink(outside_dir, late)

    monkeypatch.setattr(lifecycle, "_assert_not_linked", check_then_swap)
    try:
        lifecycle._heal_skills_fanout(root)
    except (lifecycle.LifecycleError, OSError):
        pass
    assert list(outside_dir.iterdir()) == []


# Declared exception (internal hook): Hook: os.replace made to fail; no public route fails the rename after the temp write. Data-loss guard.
def test_a_failed_write_leaves_no_temporary_file_and_keeps_the_old_bytes(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    (root / "target").write_bytes(b"old\n")

    def refuse(src, dst):
        raise OSError("replace refused")

    monkeypatch.setattr(lifecycle.os, "replace", refuse)
    with pytest.raises(OSError, match="replace refused"):
        lifecycle._write_replacing(root / "target", b"new\n")
    monkeypatch.undo()
    assert (root / "target").read_bytes() == b"old\n"
    assert [p.name for p in root.iterdir()] == ["target"]


# --- a new writer of .gitignore must be looked at -----------------------------

#: The shipped files that build the path ``.gitignore`` as a literal, and why each
#: is allowed.  A new entry is a new writer of a file whose bytes other tools run:
#: it needs the same containment before its first write.
_GITIGNORE_PATH_LITERAL_FILES = {
    "bootstrap/_scaffold/install.py": "seed_gitignore, guarded by _assert_safe_write",
    "templates/skills/_lib/session.py": "_seed_skill_gitignore, guarded here",
    "tools/session.py": "the self-hosted twin of the one above",
    "tools/gauge.py": "a classification table; writes nothing",
}


# --- a vendor row names a skills folder, and nothing else ----------------------


def test_vendor_target_source_copies_match():
    """The routing table's template and installed copies stay byte-identical."""
    paths = [CAIRN_ROOT / "templates" / "skills" / "_data" / "vendor_targets.yml",
             CAIRN_ROOT / ".agents" / "skills" / "_data" / "vendor_targets.yml"]
    assert paths[0].read_bytes() == paths[1].read_bytes()


#: Vendor-table paths a row must not be allowed to name, by the rule that refuses them.
#: A row is a harness's read-path for skills, and nothing else.
_UNSAFE_VENDOR_ROWS = {
    # text that would become a path and a `.gitignore` line with a meaning of its own
    "text-that-could-reach-gitignore": list(_HOSTILE_VENDOR_PATHS.values()),
    # the user's own links and folders, which a row must neither replace nor fill
    "not-a-skills-folder": [
        ".venv/bin/python", ".venv/bin", "dev/reflections", ".claude/commands",
        ".claude/skills-extra", ".claude/skill", ".claude/myskills",
    ],
    # places the project's own files must not fill (a case or trailing-dot spelling too)
    "places-the-project-must-not-fill": [
        ".git", ".git/skills", ".claude/.GIT/skills", ".claude/.git./skills",
        ".claude/.git/skills", "dev/.cairn/skills", "Dev/.Cairn/skills", "dev/.cairn./skills",
    ],
}


@pytest.mark.parametrize("rule", sorted(_UNSAFE_VENDOR_ROWS))
def test_a_cloned_vendor_table_row_that_is_not_a_safe_skills_path_writes_nothing(tmp_path, rule):
    """Through the real command, from a clone: each unsafe row is reported as an
    unsafe vendor path and skipped, nothing in the clone or beside it changes (the
    user's own `.venv/bin/python` and `dev/reflections` links included), and the
    real row still works."""
    paths = _UNSAFE_VENDOR_ROWS[rule]
    rows = [_CLAUDE_ROW] + [{**_CLAUDE_ROW, "target": f"unsafe-{i}", "path": p} for i, p in enumerate(paths)]
    src = _adopter_tree(tmp_path.resolve() / "src")
    (src / ".agents" / "skills" / "_data" / "vendor_targets.yml").write_text(
        json.dumps({"targets": rows}), encoding="utf-8"
    )
    (src / ".claude").mkdir()
    (src / ".claude" / "keep").write_text("x", encoding="utf-8")
    (src / "tools").mkdir()
    shutil.copy(MODULE_PATH, src / "tools" / "session.py")
    shutil.copy(MODULE_PATH.with_name("git_read.py"), src / "tools" / "git_read.py")
    _commit_all(src)
    clone = tmp_path.resolve() / "clone"
    subprocess.run(["git", "clone", "-q", str(src), str(clone)], check=True, capture_output=True)
    (clone / ".venv" / "bin").mkdir(parents=True)
    os.symlink(sys.executable, clone / ".venv" / "bin" / "python")
    users_own = tmp_path.resolve() / "users-own-folder"
    users_own.mkdir()
    (clone / "dev").mkdir(exist_ok=True)
    os.symlink(users_own, clone / "dev" / "reflections")
    for path in paths:
        try:
            (clone / path).parent.mkdir(parents=True, exist_ok=True)  # the row's harness is "in use"
        except OSError:
            if os.name != "nt":
                raise
            # Windows cannot hold a folder named with a new line, a `*` or a
            # `\`: a clone there never has the harness folder this row names.
    before = _tree_state(tmp_path.resolve())
    done = subprocess.run(
        [sys.executable, "tools/session.py", "session-start"], cwd=str(clone),
        capture_output=True, text=True, timeout=120,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 0
    assert done.stderr.count("unsafe vendor path") == len(paths)
    after = _tree_state(tmp_path.resolve())
    assert (clone / ".claude" / "skills").is_symlink()  # the real row was healed
    assert after.pop("clone/.claude/skills")[0] == "link"
    assert after == before


# --- what the refusals say -----------------------------------------------------


def test_a_refused_folder_link_is_named_with_the_fix(tmp_path, monkeypatch, capsys):
    root, notes = _linked_reflections(tmp_path)
    _init_repo(root)
    monkeypatch.chdir(root)
    monkeypatch.setenv("CAIRN_AGENT", "tester")
    monkeypatch.setenv("CAIRN_SESSION", "abc12345")
    assert lifecycle.main(["session-end"]) == 1
    err = capsys.readouterr().err
    assert "dev/reflections is a link" in err
    assert "replace it with a real folder" in err
    assert "2020-01-02" not in err  # the destination file is not what is named


def test_after_a_refused_copy_session_start_does_not_claim_there_was_nothing_to_do(
    tmp_path, monkeypatch, capsys
):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    _init_repo(root)
    os.symlink(tmp_path.resolve() / "elsewhere", root / ".gitignore")
    monkeypatch.chdir(root)
    assert lifecycle.main(["session-start"]) == 0
    out, err = capsys.readouterr()
    assert "self-heal refused" in err
    assert "nothing to fan out" not in out


# --- a read-only .gitignore is the owner's "not by a tool" ----------------------


# --- a file where a folder must go, and a harness folder that is a file ----------


def test_session_start_goes_on_when_a_copy_folder_is_blocked(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    _init_repo(root)
    skills = root / ".claude" / "skills"
    skills.mkdir()
    (skills / "session-start").write_text("x", encoding="utf-8")
    monkeypatch.chdir(root)
    assert lifecycle.main(["session-start"]) == 0
    assert "self-heal refused" in capsys.readouterr().err


@pytest.mark.parametrize("copy_mode", [False, True], ids=["links", "copies"])
def test_a_plain_file_where_the_harness_folder_should_be_means_the_harness_is_not_in_use(
    tmp_path, monkeypatch, copy_mode
):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW], copy_mode=copy_mode)
    shutil.rmtree(root / ".claude")
    (root / ".claude").write_text("a file named like the folder\n", encoding="utf-8")
    assert lifecycle._heal_skills_fanout(root) == []
    assert (root / ".claude").read_text(encoding="utf-8") == "a file named like the folder\n"


# --- the write helpers, again -----------------------------------------------------


@pytest.mark.skipif(os.name != "posix" or not hasattr(os, "fchmod"), reason="descriptor mode setting is POSIX-only")
def test_the_temporary_file_mode_is_set_on_the_open_descriptor_not_by_name(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    target = root / "target"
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
        second = json.loads(lock_file.read_text(encoding="utf-8"))  # valid JSON, no leftovers
    finally:
        lock.release()
    assert second["agent"] == "short" and second["pid"] == first["pid"]
    assert second["heartbeat_at"] >= first["heartbeat_at"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes here")
def test_a_named_pipe_where_gitignore_should_be_is_refused_not_waited_on(tmp_path):
    root = tmp_path.resolve()
    os.mkfifo(root / ".gitignore")
    result = _call_with_timeout(lifecycle._seed_skill_gitignore, root, ".claude/skills/")
    assert isinstance(result, lifecycle.LifecycleError)


# Declared exception (internal hook): hook: a monkeypatched open swaps a named pipe in between check and read; no public route times the swap.
@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no named pipes here")
def test_a_named_pipe_swapped_in_just_before_the_read_is_refused_not_waited_on(
    tmp_path, monkeypatch
):
    """The check has passed; the name becomes a pipe before the file is opened.
    Opening a pipe for reading waits for a writer, so the open must not wait."""
    root = tmp_path.resolve()
    (root / ".gitignore").write_text("*.log\n", encoding="utf-8")
    real_open = lifecycle.os.open

    def swap_then_open(path, flags, *args, **kwargs):
        if Path(path).name == ".gitignore" and not (flags & (os.O_WRONLY | os.O_RDWR)):
            Path(path).unlink()
            os.mkfifo(path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(lifecycle.os, "open", swap_then_open)
    result = _call_with_timeout(lifecycle._seed_skill_gitignore, root, ".claude/skills/")
    assert isinstance(result, lifecycle.LifecycleError)


def _call_with_timeout(function, *args, seconds: float = 5.0):
    """Run `function` in a thread; return what it raised.  A call that is still
    waiting after `seconds` fails the test (and is released so it does not leak)."""
    import threading

    box = {}

    def runner():
        try:
            function(*args)
            box["raised"] = None
        except BaseException as exc:  # the test inspects the exception itself
            box["raised"] = exc

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        for path in Path(args[0]).glob(".gitignore"):
            try:
                fd = os.open(path, os.O_WRONLY | getattr(os, "O_NONBLOCK", 0))
                os.close(fd)
            except OSError:
                pass
        thread.join(2)
        pytest.fail(f"{function.__name__} was still waiting after {seconds} s")
    return box["raised"]


# Declared exception (internal hook): PIN; hooks: lifecycle._OPEN_NO_LINK set to 0 and lifecycle.os.open monkeypatched to swap the file after the check; no public route removes the platfor.
@pytest.mark.parametrize("swap", ["a link", "another file"])
def test_without_a_no_follow_flag_the_read_still_refuses_a_file_swapped_in_after_the_check(
    tmp_path, monkeypatch, swap
):
    """Where the platform has no `O_NOFOLLOW` (Windows), the read compares the file
    it opened with the file that was checked, by device and inode."""
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    stand_in = _stand_in(tmp_path)
    (root / ".gitignore").write_text("*.log\n", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_OPEN_NO_LINK", 0)
    real_open = lifecycle.os.open
    swapped = []

    def swap_then_open(path, flags, *args, **kwargs):
        if Path(path).name == ".gitignore" and not (flags & (os.O_WRONLY | os.O_RDWR)) and not swapped:
            swapped.append(True)
            if swap == "a link":
                Path(path).unlink()
                os.symlink(stand_in, path)
            else:
                # Made while the old file still exists, so it cannot get the old inode
                # number (ext4 hands a freed number straight back to the next new file).
                other = Path(path).with_name("other.tmp")
                other.write_text("*.tmp\n", encoding="utf-8")
                os.replace(other, path)
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(lifecycle.os, "open", swap_then_open)
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle._seed_skill_gitignore(root, ".claude/skills/")
    assert swapped
    assert stand_in.read_text(encoding="utf-8") == _STAND_IN_TEXT
    text = (root / ".gitignore").read_text(encoding="utf-8")
    assert ".claude/skills/" not in text


# --- no message carries raw control bytes from project data -----------------------

_ESC = "\x1b]0;PWNED\x07"

#: What the project's own data can put in a file or folder name.  A Windows name
#: cannot hold a control character, so there it carries a bidirectional override
#: instead: the other kind of character a terminal must not be handed raw.
_NAME_ESC = _ESC if os.name != "nt" else "\u202ePWNED\u202c"


def _text_of(call, *args):
    with pytest.raises(lifecycle.LifecycleError) as caught:
        call(*args)
    return str(caught.value)


def _bare_project(tmp_path):
    root = tmp_path.resolve() / "proj"
    (root / "real").mkdir(parents=True)
    return root


def _site_guard_folder_link(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    os.symlink("real", root / ("n" + _NAME_ESC))
    return _text_of(lifecycle._assert_not_linked, root / ("n" + _NAME_ESC) / "x.md", root)


def _site_guard_file_link(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    os.symlink("real", root / ("n" + _NAME_ESC + ".md"))
    return _text_of(lifecycle._assert_not_linked, root / ("n" + _NAME_ESC + ".md"), root)


def _site_guard_outside(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    return _text_of(lifecycle._assert_not_linked, root / ".." / ("n" + _ESC), root)


def _site_guard_not_under_root(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    return _text_of(lifecycle._assert_not_linked, tmp_path.resolve() / ("n" + _ESC), root)


def _site_fanout_parent_link(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    os.symlink("real", root / ("n" + _NAME_ESC))
    return _text_of(lifecycle._assert_fanout_contained, root / ("n" + _NAME_ESC) / "skills", root)


def _site_fanout_outside(tmp_path, monkeypatch, capsys):
    root = _bare_project(tmp_path)
    return _text_of(lifecycle._assert_fanout_contained, root / ".." / ("n" + _ESC), root)


def _site_unsafe_entry(tmp_path, monkeypatch, capsys):
    return _text_of(lifecycle._seed_skill_gitignore, tmp_path.resolve(), _ESC + "/skills/")


def _site_not_a_plain_file(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    (root / ".agents" / "skills" / "session-start" / ("f" + _NAME_ESC)).write_text("x", encoding="utf-8")
    (root / ".claude" / "skills" / "session-start" / ("f" + _NAME_ESC)).mkdir(parents=True)
    return _text_of(lifecycle._heal_skills_fanout, root)


def _site_quarantine_not_a_plain_file(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    name = "f" + _NAME_ESC
    (root / ".agents" / "skills" / "session-start" / name).write_text("canonical", encoding="utf-8")
    folder = root / ".claude" / "skills" / "session-start"
    folder.mkdir(parents=True)
    (folder / name).write_text("a local edit", encoding="utf-8")
    (folder / (name + ".diverged.bak")).mkdir()
    return _text_of(lifecycle._heal_skills_fanout, root)


def _site_not_a_folder(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    name = "d" + _NAME_ESC
    (root / ".agents" / "skills" / name).mkdir()
    (root / ".agents" / "skills" / name / "SKILL.md").write_text("x", encoding="utf-8")
    (root / ".claude" / "skills").mkdir()
    (root / ".claude" / "skills" / name).write_text("a file", encoding="utf-8")
    return _text_of(lifecycle._heal_skills_fanout, root)


def _site_divergence_warning(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[_CLAUDE_ROW])
    name = "f" + _NAME_ESC
    (root / ".agents" / "skills" / "session-start" / name).write_text("canonical", encoding="utf-8")
    folder = root / ".claude" / "skills" / "session-start"
    folder.mkdir(parents=True)
    (folder / name).write_text("a local edit", encoding="utf-8")
    lifecycle._heal_skills_fanout(root)
    return capsys.readouterr().err


def _site_divergence_warning_in_a_folder_named_with_escapes(tmp_path, monkeypatch, capsys):
    """The folder the copy sits in is printed too; the project's own folder name
    is data when someone else chose it (a clone's default folder name)."""
    holder = tmp_path.resolve() / ("p" + _NAME_ESC)
    holder.mkdir()
    root = _adopter_tree(holder / "proj")
    (root / ".claude" / "skills" / "session-start").mkdir(parents=True)
    (root / ".claude" / "skills" / "session-start" / "SKILL.md").write_text("a local edit", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_skill_symlinks_available", lambda _r: False)
    lifecycle._heal_skills_fanout(root)
    return capsys.readouterr().err


def _site_unsafe_vendor_path_warning(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path, monkeypatch, rows=[{**_CLAUDE_ROW, "target": "t" + _ESC, "path": "p" + _ESC + "/skills"}])
    lifecycle._heal_skills_fanout(root)
    return capsys.readouterr().err


def _site_handoff_manifest(tmp_path, monkeypatch, capsys):
    root = tmp_path.resolve() / "proj"
    (root / "dev" / "reflections").mkdir(parents=True)
    (root / "dev" / "reflections" / ("2020-01-01-" + _NAME_ESC + ".md")).write_text("x", encoding="utf-8")
    _init_repo(root)
    monkeypatch.chdir(root)
    monkeypatch.setenv("CAIRN_AGENT", "tester")
    monkeypatch.setenv("CAIRN_SESSION", "abc12345")
    assert lifecycle.main(["session-end", "--handoff", "--dry-run"]) == 0
    return capsys.readouterr().out


def _site_handoff_preparation_manifest(tmp_path, monkeypatch, capsys):
    root = tmp_path.resolve() / "proj"
    folder = root / "dev" / "reflections"
    folder.mkdir(parents=True)
    old = folder / ("2020-01-01-" + _NAME_ESC + ".md")
    old.write_text("x", encoding="utf-8")
    _init_repo(root)
    monkeypatch.chdir(root)
    monkeypatch.setenv("CAIRN_AGENT", "tester")
    monkeypatch.setenv("CAIRN_SESSION", "prepare-session")
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda _name: None)
    assert lifecycle.main(["session-end", "--prepare-handoff"]) == 0
    assert old.read_text(encoding="utf-8") == "x"
    return capsys.readouterr().out


def _lock_file(root: Path, **fields) -> None:
    folder = lifecycle._state_dir(root)
    folder.mkdir(parents=True)
    payload = {"pid": 1, "host": "elsewhere", "agent": "x", "acquired_at": 0.0, "heartbeat_at": 0.0}
    payload.update(fields)
    (folder / "handoff.lock").write_text(json.dumps(payload), encoding="utf-8")


def _site_lock_refusal(tmp_path, monkeypatch, capsys):
    root = tmp_path.resolve() / "proj"
    root.mkdir()
    _lock_file(root, pid=_ESC, host=_ESC, agent=_ESC)
    return _text_of(lifecycle.HandoffLock(root, "owner").acquire)


def _site_lock_reclaim_warning(tmp_path, monkeypatch, capsys):
    import socket

    root = tmp_path.resolve() / "proj"
    root.mkdir()
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    _lock_file(root, pid=dead.pid, host=socket.gethostname(), agent=_ESC)
    lock = lifecycle.HandoffLock(root, "owner")
    lock.acquire()
    lock.release()
    return capsys.readouterr().err


def _site_prune_warning(tmp_path, monkeypatch, capsys):
    root = tmp_path.resolve() / "proj"
    folder = root / "dev" / "reflections"
    folder.mkdir(parents=True)
    (folder / ("2020-01-01-" + _NAME_ESC + ".md")).write_text("x", encoding="utf-8")
    real_unlink = Path.unlink

    def failing(self, *args, **kwargs):
        if self.name.startswith("2020-01-01-"):
            raise OSError("cannot remove " + self.name)
        return real_unlink(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", failing)
    lifecycle._prune_reflections(root, 14, dry_run=False)
    return capsys.readouterr().err


_MESSAGE_SITES = {
    "guard-folder-link": _site_guard_folder_link,
    "guard-file-link": _site_guard_file_link,
    "guard-outside": _site_guard_outside,
    "guard-not-under-root": _site_guard_not_under_root,
    "fan-out-parent-link": _site_fanout_parent_link,
    "fan-out-outside": _site_fanout_outside,
    "unsafe-ignore-entry": _site_unsafe_entry,
    "copy-not-a-plain-file": _site_not_a_plain_file,
    "quarantine-not-a-plain-file": _site_quarantine_not_a_plain_file,
    "copy-folder-is-a-file": _site_not_a_folder,
    "divergence-warning": _site_divergence_warning,
    "divergence-warning-folder-name": _site_divergence_warning_in_a_folder_named_with_escapes,
    "unsafe-vendor-path-warning": _site_unsafe_vendor_path_warning,
    "handoff-manifest": _site_handoff_manifest,
    "handoff-preparation-manifest": _site_handoff_preparation_manifest,
    "lock-refusal": _site_lock_refusal,
    "lock-reclaim-warning": _site_lock_reclaim_warning,
    "prune-warning": _site_prune_warning,
}


@pytest.mark.parametrize("site", sorted(_MESSAGE_SITES))
def test_no_message_site_puts_raw_control_bytes_from_project_data_on_the_terminal(
    tmp_path, monkeypatch, capsys, site
):
    text = _MESSAGE_SITES[site](tmp_path, monkeypatch, capsys)
    assert text.strip(), "the site printed nothing"
    assert "\x1b" not in text and "\x07" not in text and "\u202e" not in text
    # shown escaped, so the reader can still see something was there
    assert "\\x1b" in text or (os.name == "nt" and "\\u202e" in text)


# --- the second reflection pruner ---------------------------------------------------

PRUNE_TOOL = CAIRN_ROOT / "templates" / "modules" / "default-on" / "prune_reflections.py"
PRUNE_TOOL_INSTALLED = CAIRN_ROOT / "dev" / "tools" / "prune_reflections.py"


def _load_prune_tool(path: Path = PRUNE_TOOL):
    spec = importlib.util.spec_from_file_location("cairn_prune_reflections_contained", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_two_copies_of_the_reflection_pruner_are_identical():
    assert PRUNE_TOOL.read_bytes() == PRUNE_TOOL_INSTALLED.read_bytes()


def _old_reflections(folder: Path) -> list:
    names = ["2020-01-01-101010-claude-reviewer.md", "2020-01-02-101010-claude-reviewer.md"]
    for name in names:
        (folder / name).write_text("mine\n", encoding="utf-8")
    return [folder / name for name in names]


@pytest.mark.parametrize("dry_run", [False, True])
def test_the_pruner_never_deletes_through_a_linked_reflections_folder(tmp_path, dry_run):
    tool = _load_prune_tool()
    notes = tmp_path.resolve() / "notes"
    notes.mkdir()
    kept = _old_reflections(notes)
    project = tmp_path.resolve() / "proj"
    (project / "dev").mkdir(parents=True)
    os.symlink(notes, project / "dev" / "reflections")
    tool._REPO_ROOT = project
    with pytest.raises(tool.RefusedDirectory, match="link"):
        tool.prune_reflections(project / "dev" / "reflections", keep=1, dry_run=dry_run)
    assert all(path.read_text(encoding="utf-8") == "mine\n" for path in kept)


def test_the_pruner_command_exits_with_a_plain_refusal_for_a_linked_folder(tmp_path):
    notes = tmp_path.resolve() / "notes"
    notes.mkdir()
    kept = _old_reflections(notes)
    project = tmp_path.resolve() / "proj"
    (project / "dev" / "tools").mkdir(parents=True)
    cfg = project / "profile.yml"
    cfg.write_text(
        "project_name: ReflectionTest\ntest_command: pytest\nmodules:\n"
        "  - reflections\n", encoding="utf-8",
    )
    assert scaffold_main(
        ["--config", str(cfg), "--target", str(project),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    ) == 0
    shutil.rmtree(project / "dev" / "reflections")
    os.symlink(notes, project / "dev" / "reflections")
    command = [sys.executable, "dev/tools/prune_reflections.py", "--keep", "1"]
    done = subprocess.run(
        command, cwd=str(project),
        capture_output=True, text=True, timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert done.returncode == 2 and "link" in done.stderr and "Traceback" not in done.stderr
    assert all(path.exists() for path in kept)
    plain = project / "plain-reflections"
    plain.mkdir()
    plain_kept = _old_reflections(plain)
    dry = subprocess.run(
        [sys.executable, str(project / "dev" / "tools" / "prune_reflections.py"),
         "--dir", str(plain), "--keep", "1", "--dry-run"],
        cwd=project, capture_output=True, text=True, timeout=60,
    )
    assert dry.returncode == 0 and "would prune" in dry.stdout
    assert all(path.exists() for path in plain_kept)

    # An explicit operator-supplied link outside the project remains the
    # operator's chosen directory and is handled by the public command.
    chosen = tmp_path.resolve() / "chosen-link"
    os.symlink(notes, chosen)
    selected = subprocess.run(
        [sys.executable, "dev/tools/prune_reflections.py", "--dir", str(chosen),
         "--keep", "1"], cwd=str(project), capture_output=True, text=True,
        timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert selected.returncode == 0, selected.stdout + selected.stderr
    assert not kept[0].exists() and kept[1].exists()


def _plant_a_linked_parent(project: Path, tmp: Path):
    elsewhere = tmp / "elsewhere"
    (elsewhere / "reflections").mkdir(parents=True)
    kept = _old_reflections(elsewhere / "reflections")
    os.symlink(elsewhere, project / "dev")
    return project / "dev" / "reflections", kept


def _plant_a_link_back_into_the_project(project: Path, tmp: Path):
    folder = project / "dev" / "reflections"
    folder.mkdir(parents=True)
    kept = _old_reflections(folder)
    os.symlink(project, project / "loop")
    return project / "loop" / "dev" / "reflections", kept


def _plant_a_parent_reference_after_a_link(project: Path, tmp: Path):
    outer = tmp / "outer"
    (outer / "notes").mkdir(parents=True)
    kept = _old_reflections(outer)  # the dated files sit above the link's target
    (project / "dev").mkdir()
    os.symlink(outer / "notes", project / "dev" / "reflections")
    return project / "dev" / "reflections" / "..", kept


_PRUNER_LINK_SHAPES = {
    "linked-parent": _plant_a_linked_parent,
    "link-back-into-the-project": _plant_a_link_back_into_the_project,
    "parent-reference-after-a-link": _plant_a_parent_reference_after_a_link,
}


@pytest.mark.parametrize("shape", sorted(_PRUNER_LINK_SHAPES))
def test_the_pruner_command_deletes_nothing_through_a_link(tmp_path, shape):
    """A link above the folder, a link back into the project that hides its edge,
    and a `..` that follows a link each make the command refuse (exit 2) with the
    dated files all still there."""
    tmp = tmp_path.resolve()
    project = tmp / "proj"
    (project / "tools").mkdir(parents=True)
    shutil.copy(PRUNE_TOOL, project / "tools" / "prune_reflections.py")
    folder, kept = _PRUNER_LINK_SHAPES[shape](project, tmp)
    done = subprocess.run(
        [sys.executable, "tools/prune_reflections.py", "--dir", str(folder), "--keep", "1"],
        cwd=str(project), capture_output=True, text=True, timeout=60,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if os.name == "nt" and shape == "parent-reference-after-a-link":
        # Windows folds the `..` into the spelling before the folder is opened,
        # so the path names `dev` itself and never reaches the files above the
        # link's target: the command has nothing to refuse and prunes nothing.
        assert done.returncode == 0 and "Traceback" not in done.stderr
    else:
        assert done.returncode == 2 and "Traceback" not in done.stderr
    assert all(path.read_text(encoding="utf-8") == "mine\n" for path in kept)


def test_a_linked_folder_the_operator_names_outside_the_project_is_not_second_guessed(tmp_path):
    tool = _load_prune_tool()
    project = tmp_path.resolve() / "proj"
    project.mkdir()
    real = tmp_path.resolve() / "real-notes"
    real.mkdir()
    old = _old_reflections(real)
    chosen = tmp_path.resolve() / "chosen-link"
    os.symlink(real, chosen)
    tool._REPO_ROOT = project
    assert [path.name for path in tool.prune_reflections(chosen, keep=1)] == [old[0].name]
    assert not old[0].exists() and old[1].exists()


# Declared exception (internal hook): Hook: _METER_REFRESH_TIMEOUT_SECONDS lowered; the real ceiling is 300 s.
def test_meter_refresh_timeout_fails_closed_and_reaps_child(tmp_path, monkeypatch):
    _meter_stub(tmp_path, "import time; time.sleep(10)\n")
    monkeypatch.setattr(lifecycle, "_METER_REFRESH_TIMEOUT_SECONDS", 0.05)
    assert not lifecycle._meter_refresh_before_prune(tmp_path, sys.executable)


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
    (root / "tools").mkdir()
    (root / "tools" / "meter.py").write_text(
        "from pathlib import Path\n"
        "with (Path(__file__).parent.parent / 'handoff-order.txt').open('a') as f:\n"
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
    monkeypatch.setattr(lifecycle, "_run_evolution_infer", lambda *_args: None)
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
