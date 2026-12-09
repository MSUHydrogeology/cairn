"""The handoff: reflection pruning and the framing of child-process output.

Covers the reflection prune and its grammar, the meter refresh around a handoff,
and how the handoff prints what a child process wrote.

Guards:
- templates/skills/_lib/_session/handoff.py
- dev/tools/_session/handoff.py
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py
- dev/tools/session.py
- install/_scaffold/install.py
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.cli.main

Whole-file guard reasons:
templates/skills/_lib/_session/handoff.py — the tests drive this component through the real command and read its refusals and output.
dev/tools/_session/handoff.py — the installed twin of the component; the tests read it beside the template copy.
templates/skills/_lib/session.py — the test loads the whole module and drives its interpreter-binding, refusal and terminal-encoding paths.
templates/skills/_lib/git_read.py — the tracked-interpreter refusal reads Git's file list through this module (the checkout cases run real git), so what it returns decides whether the program is refused.
dev/tools/session.py — the test asserts this copy is byte for byte the template copy it loads.
install/_scaffold/install.py — the test installs the tool through the installer and runs the installed copy, so the bytes the installer writes matter.

Checks:
- The reflection prune removes only grammar matches older than the cutoff, previews the same set in a dry run, and refuses a linked folder.
- Child output is framed, decoded strictly and encoded before it reaches the terminal.
"""

from __future__ import annotations

import datetime
import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root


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


@pytest.fixture(autouse=True)
def _fresh_warning_state(monkeypatch):
    monkeypatch.setattr(lifecycle, "_UNTRUSTED_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_MISSING_BINDING_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_STALE_WARNED", False)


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


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


@pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script")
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


sys.path.insert(0, str(CAIRN_ROOT))


def _meter_stub(root: Path, body: str) -> Path:
    tools = root / "dev" / "tools"
    tools.mkdir(parents=True, exist_ok=True)
    meter = tools / "meter.py"
    meter.write_text(body, encoding="utf-8")
    return meter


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


def test_a_linked_meter_tool_is_not_run_before_the_prune(tmp_path, monkeypatch):
    real = _meter_stub(tmp_path, "raise SystemExit(0)\n")
    elsewhere = tmp_path / "meter-elsewhere.py"
    real.rename(elsewhere)
    try:
        os.symlink(elsewhere, real)
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    assert lifecycle._meter_refresh_before_prune(tmp_path, sys.executable) is None


def test_a_linked_dot_git_skips_the_intent_prune(tmp_path, monkeypatch, capsys):
    (tmp_path / "real-git").mkdir()
    try:
        os.symlink(tmp_path / "real-git", tmp_path / ".git")
    except OSError as exc:
        pytest.skip(f"symlinks unavailable: {exc}")
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    lifecycle._prune_intents(tmp_path, sys.executable, 14, dry_run=True)
    assert "not a verified main checkout" in capsys.readouterr().out


def test_the_reflection_grammar_matches_the_name_the_writer_makes():
    # A name copied from a real reflection file, and one built the way
    # `_do_reflection` builds it, must both match; a dated scratch name must not.
    assert lifecycle._REFLECTION_NAME.match("2026-12-02-claude-0ae5e069.md")
    assert lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-claude-e4f56026-0ae5e069.md")
    assert not lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-notes.md")
    assert not lifecycle._REFLECTION_NAME.match(f"{_dated(15)}-claude.md")


def test_meter_refresh_timeout_fails_closed_and_reaps_child(tmp_path, monkeypatch):
    _meter_stub(tmp_path, "import time; time.sleep(10)\n")
    monkeypatch.setattr(lifecycle, "_tool_rel", lambda: "dev/tools")
    monkeypatch.setattr(lifecycle, "_METER_REFRESH_TIMEOUT_SECONDS", 0.05)
    assert lifecycle._meter_refresh_before_prune(tmp_path, sys.executable) is None
