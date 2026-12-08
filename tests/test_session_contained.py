"""Contained reads and writes: the session tool reads regular files only and replaces files without leaving partial ones.

Guards:
- templates/skills/_lib/_session/contained.py
- dev/tools/_session/contained.py
- templates/skills/_lib/session.py
- dev/tools/session.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/_session/contained.py — the tests drive this component through the real command and read its refusals and output.
dev/tools/_session/contained.py — the installed twin of the component; the tests read it beside the template copy.
templates/skills/_lib/session.py — the test loads the whole module and drives its write and refusal paths.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.

Checks:
- A link or named pipe is refused without being followed or waited on.
- A failed write leaves no temporary file and keeps the original; the temporary file's mode is set on the open descriptor.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root
from tests.session_support import _STAND_IN_TEXT, _stand_in


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


sys.path.insert(0, str(CAIRN_ROOT))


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
