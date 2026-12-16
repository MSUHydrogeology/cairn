# Test host: posix
"""How the session tool finds, validates and trusts the interpreter its project binds.

The binding lives in per-worktree Git administration, while the executable it
names can still be tracked project content. These tests drive the real command
from clones built to be hostile, with a stand-in interpreter that only records
that it ran.

Guards:
- templates.skills._lib._session.interpreter._binding_untrusted
- templates.skills._lib._session.interpreter.resolve_interpreter
- templates/skills/_lib/session.py
- templates.skills._lib._session.encoder._decode_child_output
- templates.skills._lib._session.interpreter.check_interpreter_path
- templates.skills._lib._session.interpreter.load_local_env
- templates.skills._lib._session.interpreter.validate_local_env_keys
- templates.skills._lib._session.shared._intent_whoami
- templates.skills._lib._session.start.cmd_session_start

Whole-file guard reasons:
templates/skills/_lib/session.py — program

Checks:
- Session start trusts the interpreter only when Git's own record of the project admits it.
- A legacy binding file in checkout content is ignored.
- A malformed, non-UTF-8, linked or vanished binding refuses or degrades audibly, naming paths only in encoded form.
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


CAIRN_ROOT = repository_root(Path(__file__))


MODULE_PATH = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


pytestmark = [
    pytest.mark.skipif(not MODULE_PATH.exists(), reason="session.py template not available"),
    pytest.mark.skipif(os.name == "nt", reason="the stand-in interpreter is a shell script"),
]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("cairn_session_binding", MODULE_PATH)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


lifecycle = _load()


BINDING = "dev/.cairn/local-env.json"


def _git(cwd: Path, *args: str, env=None) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=str(cwd), check=True, capture_output=True,
        text=True, env=env,
    )
    return proc.stdout.strip()


def _git_identity(root: Path) -> None:
    for key, value in (("user.email", "t@example.com"), ("user.name", "T"),
                       ("commit.gpgsign", "false")):
        _git(root, "config", key, value)


def _stand_in(tmp_path: Path) -> tuple:
    """An executable that only records that it ran; returns (program, marker)."""
    outside = tmp_path.resolve() / "outside"
    outside.mkdir(exist_ok=True)
    marker = outside / "RAN"
    program = outside / "fake-python"
    program.write_text(f'#!/bin/sh\nprintf ran >> "{marker}"\nexit 0\n', encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return program, marker


def _binding_text(program) -> str:
    return json.dumps({"interpreter": str(program)})


def _source_repo(tmp_path: Path, name: str = "src") -> Path:
    """A project with the kernel and an (empty) sibling intent tool installed."""
    src = tmp_path.resolve() / name
    src.mkdir(parents=True)
    tools = install_session(src)
    (tools / "intent.py").write_text("pass\n", encoding="utf-8")
    (src / ".gitignore").write_text(BINDING + "\n", encoding="utf-8")
    _git(src, "init", "-q")
    _git_identity(src)
    return src


def _commit(src: Path, message: str = "project", force=()) -> None:
    """Commit everything; `force` names ignored files that must be committed too."""
    _git(src, "add", "-A")
    for name in force:
        _git(src, "add", "-f", "--", name)
    _git(src, "commit", "-q", "-m", message)


def _write_binding(root: Path, text: str) -> Path:
    path = Path(_git(root, "rev-parse", "--absolute-git-dir")) / "cairn" / "local-env.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_legacy_binding(root: Path, text: str) -> Path:
    path = root / BINDING
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _clone(src: Path, tmp_path: Path, name: str = "clone") -> Path:
    clone = tmp_path.resolve() / name
    subprocess.run(["git", "clone", "-q", str(src), str(clone)], check=True, capture_output=True)
    _git_identity(clone)
    return clone


def _hostile_clone(tmp_path: Path):
    """A clone whose repository *tracks* a binding that names the stand-in."""
    program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    _write_legacy_binding(src, _binding_text(program))
    _commit(src, force=[BINDING])
    return _clone(src, tmp_path), marker, program


def _run(clone: Path, command: str, *extra, path_dir=None):
    env = {k: v for k, v in os.environ.items() if k not in ("CAIRN_AGENT", "CAIRN_SESSION")}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if path_dir is not None:
        env["PATH"] = str(path_dir) + os.pathsep + env.get("PATH", "")
    return subprocess.run(
        [sys.executable, "dev/tools/session.py", command, *extra],
        cwd=str(clone), capture_output=True, text=True, env=env, timeout=120,
    )


@pytest.fixture(autouse=True)
def _fresh_warning_state(monkeypatch):
    """The warnings are printed once per process; each in-process test starts fresh."""
    monkeypatch.setattr(lifecycle, "_UNTRUSTED_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_MISSING_BINDING_WARNED", False, raising=False)
    monkeypatch.setattr(lifecycle, "_STALE_WARNED", False)


@pytest.mark.native("posix")
def test_session_start_ignores_a_legacy_binding_in_checkout_content(tmp_path):
    clone, marker, _program = _hostile_clone(tmp_path)
    assert (clone / BINDING).is_file()
    done = _run(clone, "session-start")
    assert not marker.exists(), "the legacy checkout binding's program was run"
    assert done.returncode == 0
    assert "dev/tools/session.py environment init" in done.stderr
    assert sys.executable in done.stdout


@pytest.mark.native("posix")
def test_a_plain_session_end_ignores_a_legacy_binding_in_checkout_content(tmp_path):
    """The reflection-only goodnight is the path the kernel promises can at worst
    leave a stray reflection file."""
    clone, marker, _program = _hostile_clone(tmp_path)
    done = _run(clone, "session-end")
    assert not marker.exists(), "the legacy checkout binding's program was run"
    assert done.returncode == 0
    assert "dev/tools/session.py environment init" in done.stderr


@pytest.mark.native("posix")
def test_a_binding_written_on_this_machine_is_still_used(tmp_path):
    """The control: the same binding, untracked and ignored, is honoured."""
    program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    _commit(src)
    clone = _clone(src, tmp_path)
    _write_binding(clone, _binding_text(program))
    done = _run(clone, "session-start")
    assert marker.exists(), "an untracked binding should have been used"
    assert done.returncode == 0
    assert str(program) in done.stdout

    # The same command must compare the whole path: an interpreter in a sibling
    # whose name shares the project's prefix is outside, while a tracked
    # interpreter reached through another spelling of the project is inside.
    sibling_program, sibling_marker = _stand_in(tmp_path)
    project = _source_repo(tmp_path, "Proj")
    misleading = project / "2" / "env" / "bin" / "python3"
    misleading.parent.mkdir(parents=True)
    misleading.write_text("tracked decoy\n", encoding="utf-8")
    _git(project, "add", "-A")
    _git(project, "commit", "-q", "-m", "tracked path decoy")
    sibling = tmp_path.resolve() / "Proj2" / "env" / "bin" / "python3"
    sibling.parent.mkdir(parents=True)
    shutil.copyfile(sibling_program, sibling)
    sibling.chmod(sibling.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    _write_binding(project, _binding_text(sibling))
    sibling_marker.unlink(missing_ok=True)
    outside = _run(project, "session-start")
    assert outside.returncode == 0, outside.stderr
    assert sibling_marker.exists(), "a sibling interpreter was mistaken for tracked project content"

    tracked_program, tracked_marker = _stand_in(tmp_path)
    real = _source_repo(tmp_path, "real-project")
    inside = real / "env" / "bin" / "python3"
    inside.parent.mkdir(parents=True)
    shutil.copyfile(tracked_program, inside)
    inside.chmod(inside.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    _git(real, "add", "-A")
    _git(real, "commit", "-q", "-m", "tracked interpreter")
    linked = tmp_path.resolve() / "linked-project"
    make_symlink(linked, real, target_is_directory=True)
    _write_binding(real, _binding_text(inside))
    tracked_marker.unlink(missing_ok=True)
    linked_run = _run(linked, "session-start")
    assert linked_run.returncode == 0, linked_run.stderr
    assert not tracked_marker.exists(), "a tracked in-project interpreter was run through a link"

    probe = tmp_path / "CaseProbe"
    probe.mkdir()
    if (tmp_path / "caseprobe").exists():
        case_program, case_marker = _stand_in(tmp_path)
        case_source = _source_repo(tmp_path, "case-source")
        folded_program = case_source / "env" / "bin" / "python3"
        folded_program.parent.mkdir(parents=True)
        shutil.copyfile(case_program, folded_program)
        folded_program.chmod(folded_program.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        _git(case_source, "add", "-A")
        _git(case_source, "commit", "-q", "-m", "tracked case interpreter")
        case_clone = _clone(case_source, tmp_path, "CaseProj")
        respelled = Path(str(case_clone).replace("CaseProj", "caseproj")) / "env" / "bin" / "python3"
        _write_binding(case_clone, _binding_text(respelled))
        case_marker.unlink(missing_ok=True)
        case_run = _run(case_clone, "session-start")
        assert case_run.returncode == 0, case_run.stderr
        assert not case_marker.exists(), "a case-respelled tracked interpreter was run"


@pytest.mark.native("posix")
def test_a_branch_with_a_legacy_binding_cannot_replace_git_admin_choice(tmp_path):
    """A checkout can replace legacy content without changing Git administration."""
    program, marker = _stand_in(tmp_path)
    own = Path(sys.executable).resolve()
    src = _source_repo(tmp_path)
    _commit(src)
    _git(src, "checkout", "-q", "-b", "tracks-a-binding")
    _write_legacy_binding(src, _binding_text(program))
    _commit(src, "a binding nobody should commit", force=[BINDING])
    _git(src, "checkout", "-q", "-")
    clone = _clone(src, tmp_path)

    mine = _write_binding(clone, json.dumps({"interpreter": str(own)}))
    before = _run(clone, "session-start")
    assert str(own) in before.stdout and not marker.exists()

    _git(clone, "checkout", "-q", "tracks-a-binding")
    assert json.loads(mine.read_text(encoding="utf-8"))["interpreter"] == str(own), (
        "the project checkout changed the per-worktree Git binding")
    after = _run(clone, "session-start")
    assert not marker.exists(), "the overwritten binding's program was run"
    assert after.returncode == 0
    assert str(own) in after.stdout
    assert after.stderr == before.stderr


@pytest.mark.native("posix")
def test_a_binding_git_cannot_be_asked_about_is_not_trusted(tmp_path):
    """When Git cannot verify the in-project executable, resolution refuses."""
    marker_program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    _commit(src)
    clone = _clone(src, tmp_path)
    _write_binding(clone, _binding_text(marker_program))
    wrapper_dir = tmp_path.resolve() / "wrapper"
    wrapper_dir.mkdir()
    real_git = shutil.which("git")
    wrapper = wrapper_dir / "git"
    wrapper.write_text(
        '#!/bin/sh\nfor arg do\n  if [ "$arg" = ls-files ]; then\n'
        '    echo "fatal: simulated failure" >&2; exit 128\n  fi\ndone\n'
        f'exec "{real_git}" "$@"\n', encoding="utf-8")
    wrapper.chmod(0o755)
    done = _run(clone, "session-start", path_dir=wrapper_dir)
    assert not marker.exists(), "a binding git could not vouch for was run"
    assert done.returncode == 1
    assert "git" in done.stderr and "Traceback" not in done.stderr


@pytest.mark.native("posix")
def test_without_git_the_command_refuses_before_running_anything(tmp_path):
    clone, marker, _program = _hostile_clone(tmp_path)
    no_git = tmp_path.resolve() / "no-git"
    no_git.mkdir()
    env = {"PATH": str(no_git), "PYTHONDONTWRITEBYTECODE": "1"}
    done = subprocess.run([sys.executable, "dev/tools/session.py", "session-start"],
                          cwd=str(clone), capture_output=True, text=True, env=env, timeout=120)
    assert done.returncode == 1 and "git" in done.stderr
    assert "Traceback" not in done.stderr
    assert not marker.exists()


@pytest.mark.native("posix")
def test_a_binding_reached_through_a_link_is_not_trusted(tmp_path):
    """A linked per-worktree binding folder refuses before a named tool runs."""
    program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    _commit(src)
    clone = _clone(src, tmp_path)
    git_dir = Path(_git(clone, "rev-parse", "--absolute-git-dir"))
    payload = tmp_path / "payload"
    payload.mkdir()
    (payload / "local-env.json").write_text(_binding_text(program), encoding="utf-8")
    make_symlink(git_dir / "cairn", payload, target_is_directory=True)
    done = _run(clone, "session-start")
    assert not marker.exists(), "a binding behind a link was run"
    assert done.returncode == 1
    assert (git_dir / "cairn").is_symlink()
    assert (payload / "local-env.json").read_text(encoding="utf-8") == _binding_text(program)
    assert "Traceback" not in done.stderr


@pytest.mark.native("posix")
def test_legacy_binding_spelling_never_controls_interpreter_selection(tmp_path):
    """Legacy path case-folding is irrelevant because that path is never read."""
    program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    shifted = src / "DEV" / ".CAIRN"
    shifted.mkdir(parents=True)
    (shifted / "Local-Env.json").write_text(_binding_text(program), encoding="utf-8")
    _commit(src, force=["DEV/.CAIRN/Local-Env.json"])
    clone = _clone(src, tmp_path)
    done = _run(clone, "session-start")
    assert not marker.exists(), "a binding tracked under another spelling was run"
    assert done.returncode == 0
    assert "dev/tools/session.py environment init" in done.stderr
    assert sys.executable in done.stdout


def _clone_with_untracked_binding(tmp_path: Path, monkeypatch=None):
    program, marker = _stand_in(tmp_path)
    src = _source_repo(tmp_path)
    _commit(src)
    clone = _clone(src, tmp_path)
    _write_binding(clone, _binding_text(program))
    return clone, program


@pytest.mark.native("posix")
def test_a_tracked_legacy_file_does_not_replace_the_git_admin_binding(tmp_path, capsys):
    clone, program = _clone_with_untracked_binding(tmp_path)
    assert lifecycle.resolve_interpreter(clone) == (str(program), "local-env.json")
    _write_legacy_binding(clone, _binding_text(_stand_in(tmp_path)[0]))
    _git(clone, "add", "-f", BINDING)
    interpreter, source = lifecycle.resolve_interpreter(clone)
    assert (interpreter, source) == (str(program), "local-env.json")
    assert capsys.readouterr().err == ""
    _git(clone, "rm", "-q", "--cached", BINDING)
    assert lifecycle.resolve_interpreter(clone) == (str(program), "local-env.json")


@pytest.mark.parametrize("failure", ["git-missing", "timeout", "non-zero", "os-error"])
@pytest.mark.native(
    "posix",
    variants=(
        "git-missing",
        "non-zero",
        "os-error",
        "timeout",
    ),
)
def test_when_git_cannot_answer_the_binding_is_not_trusted(tmp_path, monkeypatch, capsys, failure):
    clone, _program = _clone_with_untracked_binding(tmp_path)
    real_reader = lifecycle.load_git_read_helper()

    class BrokenReader:
        def __getattr__(self, name):
            return getattr(real_reader, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                state = "absent" if failure == "git-missing" else "failed"
                return SimpleNamespace(state=state, returncode=128, stdout=b"")
            return real_reader.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "load_git_read_helper", lambda: BrokenReader())
    with pytest.raises(lifecycle.LifecycleError, match="git"):
        lifecycle.resolve_interpreter(clone)
    assert capsys.readouterr().err == ""


@pytest.mark.native("posix")
def test_the_question_put_to_git_is_a_fixed_argument_list_with_no_shell(tmp_path, monkeypatch):
    clone, _program = _clone_with_untracked_binding(tmp_path)
    for name in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_CONFIG_COUNT", "git_dir"):
        monkeypatch.setenv(name, "set-by-the-caller")   # none of these may reach git
        # (the lower-case spelling is a different variable on POSIX and the same one
        # on Windows, where names are not case-sensitive; it is stripped either way)
    seen = []
    real_reader = lifecycle.load_git_read_helper()

    class SpyReader:
        def __getattr__(self, name):
            return getattr(real_reader, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                seen.append((target, args, kwargs))
            return real_reader.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "load_git_read_helper", lambda: SpyReader())
    lifecycle.resolve_interpreter(clone)
    assert len(seen) == 1
    target, args, kwargs = seen[0]
    assert target == str(clone)
    assert args == ("ls-files", "-z", "--cached", "--stage")
    assert kwargs["timeout"] == lifecycle._BINDING_GIT_TIMEOUT_SECONDS
    assert kwargs["output_limit"] == 64 * 1024 * 1024


@pytest.mark.native("posix")
def test_the_missing_binding_warning_is_printed_once_per_process(tmp_path, capsys):
    clone = _plain_repo(tmp_path, "missing")
    assert lifecycle.resolve_interpreter(clone) == (sys.executable, "fallback")
    assert lifecycle.resolve_interpreter(clone) == (sys.executable, "fallback")
    assert capsys.readouterr().err.count("dev/tools/session.py environment init") == 1


@pytest.mark.native("posix")
def test_a_malformed_binding_still_refuses(tmp_path):
    """The shape checks remain strict for a binding in Git administration."""
    clone, _program = _clone_with_untracked_binding(tmp_path)
    _write_binding(clone, json.dumps({"interpreter": "python3"}))
    with pytest.raises(lifecycle.LifecycleError):
        lifecycle.resolve_interpreter(clone)


@pytest.mark.native("posix")
def test_a_vanished_interpreter_keeps_the_stale_message(tmp_path, capsys):
    """Nothing is run in either case, and the stale-binding message is the older,
    more specific one."""
    clone, _program = _clone_with_untracked_binding(tmp_path)
    _write_binding(clone, json.dumps({"interpreter": "/nonexistent/python3"}))
    assert lifecycle.resolve_interpreter(clone) == (sys.executable, "fallback-stale")
    warning = capsys.readouterr().err
    assert "/nonexistent/python3" in warning and sys.executable in warning


def _plain_repo(tmp_path: Path, name: str) -> Path:
    root = tmp_path.resolve() / name
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git_identity(root)
    (root / "f.txt").write_text("x", encoding="utf-8")
    return root


def _binding_at(root: Path, relative: str, program) -> Path:
    """Write the current per-worktree binding; *relative* is legacy call syntax."""
    path = lifecycle._git_binding_path(root)
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_binding_text(program), encoding="utf-8")
    return path


def _commit_paths(root: Path, *paths: str, message: str = "project") -> None:
    _git(root, "add", "-f", "--", *paths)
    _git(root, "commit", "-q", "-m", message)


def _assert_trusted(root: Path, program) -> None:
    assert lifecycle.resolve_interpreter(root) == (str(program), "local-env.json")


@pytest.mark.parametrize("variable", ["GIT_DIR", "GIT_DIR+GIT_WORK_TREE", "GIT_INDEX_FILE",
                                      "GIT_LITERAL_PATHSPECS", "GIT_CEILING_DIRECTORIES"])
@pytest.mark.native(
    "posix",
    variants=(
        "GIT_CEILING_DIRECTORIES",
        "GIT_DIR",
        "GIT_DIR+GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_LITERAL_PATHSPECS",
    ),
)
def test_the_callers_git_environment_cannot_redirect_binding_discovery(tmp_path, monkeypatch, variable):
    """Both root discovery and index checks ignore caller Git overrides."""
    program, _marker = _stand_in(tmp_path)
    root = _plain_repo(tmp_path, "project")
    _binding_at(root, BINDING, program)
    elsewhere = _plain_repo(tmp_path, "elsewhere")
    _commit_paths(elsewhere, "f.txt")
    empty_index = tmp_path.resolve() / "empty-index"
    for name in variable.split("+"):
        if name == "GIT_DIR":
            monkeypatch.setenv("GIT_DIR", str(elsewhere / ".git"))
        elif name == "GIT_WORK_TREE":
            monkeypatch.setenv("GIT_WORK_TREE", str(elsewhere))
        elif name == "GIT_INDEX_FILE":
            monkeypatch.setenv("GIT_INDEX_FILE", str(empty_index))
        elif name == "GIT_LITERAL_PATHSPECS":
            monkeypatch.setenv("GIT_LITERAL_PATHSPECS", "1")
        else:
            monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(root.parent))
    _assert_trusted(root, program)


@pytest.mark.parametrize("failure", ["non-zero", "timeout", "os-error"])
@pytest.mark.native(
    "posix",
    variants=(
        "non-zero",
        "os-error",
        "timeout",
    ),
)
def test_git_cannot_verify_a_selected_interpreter_so_resolution_refuses(tmp_path, monkeypatch, failure):
    program, _marker = _stand_in(tmp_path)
    root = _plain_repo(tmp_path, "project")
    _binding_at(root, BINDING, program)
    real_reader = lifecycle.load_git_read_helper()

    class BrokenReader:
        def __getattr__(self, name):
            return getattr(real_reader, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                if failure == "timeout":
                    return SimpleNamespace(state="failed", returncode=None, stdout=b"")
                if failure == "os-error":
                    return SimpleNamespace(state="failed", returncode=None, stdout=b"")
                return SimpleNamespace(state="failed", returncode=128, stdout=b"")
            return real_reader.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "load_git_read_helper", lambda: BrokenReader())
    with pytest.raises(lifecycle.LifecycleError, match="git"):
        lifecycle.resolve_interpreter(root)


@pytest.mark.parametrize("body", ["exit 128\n", "echo 'fatal: stub' >&2\nexit 1\n",
                                  "exit 0\n", "printf 'nonsense\\0'\nexit 0\n"],
                         ids=["exit-128", "exit-1", "silent-success", "bad-output"])
@pytest.mark.native(
    "posix",
    variants=(
        "bad-output",
        "exit-1",
        "exit-128",
        "silent-success",
    ),
)
def test_git_index_answer_is_parsed_or_refused(tmp_path, monkeypatch, body):
    """Malformed or failed index answers refuse; a valid empty answer permits use."""
    program, _marker = _stand_in(tmp_path)
    root = _plain_repo(tmp_path, "project")
    _binding_at(root, BINDING, program)
    real_reader = lifecycle.load_git_read_helper()

    class BrokenReader:
        def __getattr__(self, name):
            return getattr(real_reader, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                if body == "exit 0\n":
                    return SimpleNamespace(state="completed", returncode=0, stdout=b"")
                if body.startswith("printf"):
                    return SimpleNamespace(state="completed", returncode=0,
                                           stdout=b"nonsense\0")
                return SimpleNamespace(state="failed", returncode=128, stdout=b"")
            return real_reader.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "load_git_read_helper", lambda: BrokenReader())
    if body == "exit 0\n":
        _assert_trusted(root, program)
    else:
        with pytest.raises(lifecycle.LifecycleError, match="git"):
            lifecycle.resolve_interpreter(root)


_NASTY = "\u009b‮"


def _assert_inert(text: str) -> None:
    assert "\u009b" not in text and "‮" not in text
    assert "\\x9b" in text and "\\u202e" in text


def _bound_project(tmp_path: Path, value: str, name: str = "project") -> Path:
    root = _plain_repo(tmp_path, name)
    _commit_paths(root, "f.txt")
    _write_binding(root, json.dumps({"interpreter": value}))
    return root


@pytest.mark.native("posix")
def test_a_vanished_interpreter_is_named_only_in_encoded_form(tmp_path, capsys):
    root = _bound_project(tmp_path, "/nonexistent/" + _NASTY + "/python")
    assert lifecycle.resolve_interpreter(root) == (sys.executable, "fallback-stale")
    _assert_inert(capsys.readouterr().err)


@pytest.mark.native("posix")
def test_a_parent_traversal_refusal_names_the_path_only_in_encoded_form(tmp_path):
    root = _bound_project(tmp_path, "/tmp/" + _NASTY + "/../python")
    with pytest.raises(lifecycle.LifecycleError, match="parent-traversal") as caught:
        lifecycle.resolve_interpreter(root)
    _assert_inert(str(caught.value))


@pytest.mark.native("posix")
def test_a_not_executable_refusal_names_the_path_only_in_encoded_form(tmp_path):
    plain = tmp_path.resolve() / ("not-" + _NASTY + "-executable")
    plain.write_text("x", encoding="utf-8")
    plain.chmod(0o644)
    root = _bound_project(tmp_path, str(plain))
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle.resolve_interpreter(root)
    assert lifecycle.encode_display_path(plain) in str(caught.value)
    _assert_inert(str(caught.value))
    plain.chmod(0o700)
    assert lifecycle.resolve_interpreter(root) == (str(plain), "local-env.json")


@pytest.mark.native("posix")
def test_a_could_not_inspect_refusal_names_the_path_only_in_encoded_form(tmp_path):
    root = _bound_project(tmp_path, f"{tmp_path.resolve()}/" + "a" * 300 + _NASTY + "/python")
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle.resolve_interpreter(root)
    assert isinstance(caught.value.__cause__, OSError)
    _assert_inert(str(caught.value))


@pytest.mark.parametrize("text", ["{", "[]"], ids=["not-json", "not-an-object"])
@pytest.mark.native(
    "posix",
    variants=(
        "not-an-object",
        "not-json",
    ),
)
def test_a_refusal_names_the_binding_file_only_in_encoded_form(tmp_path, text):
    """The folder the project sits in can be named by someone else (a clone's
    default folder name), so the binding file's path is printed encoded too."""
    root = _plain_repo(tmp_path, "p" + _NASTY)
    _commit_paths(root, "f.txt")
    _write_binding(root, text)
    with pytest.raises(lifecycle.LifecycleError) as caught:
        lifecycle.resolve_interpreter(root)
    _assert_inert(str(caught.value))


@pytest.mark.native("posix")
def test_the_optional_tool_fallback_repeats_a_refusal_only_in_encoded_form(tmp_path, monkeypatch, capsys):
    """`_intent_whoami` prints the resolver's refusal as a warning and goes on."""
    root = _bound_project(tmp_path, "/tmp/" + _NASTY + "/../python")
    quiet = tmp_path.resolve() / "quiet-tool.py"
    quiet.write_text("print('claude-00000000')\n", encoding="utf-8")
    monkeypatch.setattr(lifecycle, "_sibling_tool", lambda name: quiet)
    assert lifecycle._intent_whoami(root) == "claude-00000000"
    _assert_inert(capsys.readouterr().err)


@pytest.mark.native("posix")
def test_session_start_prints_the_resolved_interpreter_only_in_encoded_form(tmp_path, monkeypatch, capsys):
    """A valid binding whose program has an unusual name: the line that reports it
    is printed after every check has passed, and still goes through the encoder."""
    named = tmp_path.resolve() / ("py" + _NASTY)
    named.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    named.chmod(0o755)
    src = _source_repo(tmp_path)
    _commit(src)
    clone = _clone(src, tmp_path)
    _write_binding(clone, json.dumps({"interpreter": str(named)}))
    monkeypatch.chdir(clone)
    assert lifecycle.main(["session-start"]) == 0
    out = capsys.readouterr().out
    interpreter_line = next(line for line in out.splitlines() if "interpreter:" in line)
    assert "local-env.json" in interpreter_line
    assert lifecycle.encode_display_path(named) in interpreter_line
    _assert_inert(interpreter_line)


@pytest.fixture(autouse=True)
def _fresh_warning_state_gate(monkeypatch):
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
    real = lifecycle.load_git_read_helper()

    class Stub:
        def __getattr__(self, name):
            return getattr(real, name)

        def run_git(self, target, args, **kwargs):
            if args[0] == "ls-files":
                return SimpleNamespace(state="completed", returncode=0, stdout=body)
            return real.run_git(target, args, **kwargs)

    monkeypatch.setattr(lifecycle, "load_git_read_helper", lambda: Stub())


def _disk_ignores_letter_case(tmp_path: Path) -> bool:
    probe = tmp_path / "CaseProbe"
    probe.mkdir(exist_ok=True)
    return (tmp_path / "caseprobe").exists()


@pytest.mark.native("posix")
def test_a_checkout_that_replaces_an_in_project_interpreter_makes_it_untrusted(tmp_path, capsys):
    """An ignored `env/bin/python3` is expendable to git: checking out a branch
    that tracks that path overwrites it without a word.  Before the checkout the
    untracked program is used (the control); after it, git vouches for the
    path and the kernel falls back."""
    root, program = _project_whose_other_branch_tracks_the_interpreter(tmp_path, "project")
    _bind(root, str(program))

    assert lifecycle.resolve_interpreter(root) == (str(program), "local-env.json")

    _git(root, "checkout", "-q", "other")
    assert lifecycle.resolve_interpreter(root) == (sys.executable, "fallback-untrusted")
    assert "interpreter" in capsys.readouterr().err


@pytest.mark.native("posix")
def test_an_interpreter_inside_a_submodule_of_the_project_is_untrusted(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    program = _executable(root / "vendor" / "py" / "bin" / "python3")
    cfg = _bind(root, str(program))
    _stub_listing(monkeypatch, "160000 vendor/py")
    reason = lifecycle._binding_untrusted(root, cfg, program)
    assert reason == lifecycle._INTERPRETER_TRACKED


@pytest.mark.native("posix")
def test_an_interpreter_that_git_does_not_list_is_still_trusted(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    program = _executable(root / "env" / "bin" / "python3")
    cfg = _bind(root, str(program))
    _stub_listing(monkeypatch, "100644 env/bin/python3x", "160000 en")
    assert lifecycle._binding_untrusted(root, cfg, program) is None


@pytest.mark.native("posix")
def test_an_interpreter_outside_the_project_is_not_looked_up(tmp_path, monkeypatch):
    root = _repo(tmp_path)
    program = _executable(tmp_path.resolve() / "elsewhere" / "python3")
    cfg = _bind(root, str(program))
    _stub_listing(monkeypatch, "100755 python3", "100755 elsewhere/python3")
    assert lifecycle._binding_untrusted(root, cfg, program) is None


@pytest.mark.parametrize("sibling, tail", [
    ("Proj2", "2"),
    ("PROJ2", "2"),
    ("Proj-other", "-other"),
    ("Proj.d", ".d"),
], ids=["digit", "upper-digit", "hyphen", "dot"])
@pytest.mark.native(
    "posix",
    variants=(
        "digit",
        "dot",
        "hyphen",
        "upper-digit",
    ),
)
def test_a_folder_beside_the_project_whose_name_starts_like_it_is_not_inside_the_project(
        tmp_path, monkeypatch, sibling, tail):
    """The project is `Proj`; `Proj2` next to it is another folder, though its path
    begins with the project's.  If the project's path were cut off at its name
    alone, `Proj2/env/bin/python3` would read as `2/env/bin/python3` inside the
    project, and a listing that tracks that name would make the gate refuse a
    program git has no say over.  The project's own program, in the same listing,
    is the control: it shows the listing can match."""
    root = _repo(tmp_path, "Proj")
    cfg = _bind(root, "/usr/bin/true")
    inside = _executable(root / "env" / "bin" / "python3")
    beside = _executable(tmp_path.resolve() / sibling / "env" / "bin" / "python3")
    _stub_listing(monkeypatch, "100755 env/bin/python3", f"100755 {tail}/env/bin/python3")

    assert lifecycle._binding_untrusted(root, cfg, inside) == lifecycle._INTERPRETER_TRACKED
    assert lifecycle._binding_untrusted(root, cfg, beside) is None


@pytest.mark.parametrize("respell", [str.lower, str.upper], ids=["lower", "upper"])
@pytest.mark.native(
    "posix",
    variants=(
        "lower",
        "upper",
    ),
)
def test_a_checkout_is_noticed_when_the_binding_spells_the_project_folder_in_another_case(
        tmp_path, respell):
    """On a disk that opens `CaseProj` and `caseproj` as one folder, the binding
    can name the program with the folder spelled either way, while git reports
    the spelling on disk.  The in-project test must not depend on the spelling.
    On a case-sensitive disk the respelled path is absent and the binding is stale."""
    ignores_case = _disk_ignores_letter_case(tmp_path)
    root, program = _project_whose_other_branch_tracks_the_interpreter(tmp_path, "CaseProj")
    spelled = tmp_path.resolve() / respell("CaseProj") / "env" / "bin" / "python3"
    _bind(root, str(spelled))

    if not ignores_case:
        assert program.is_file() and not spelled.exists()
        assert lifecycle.resolve_interpreter(root) == (sys.executable, "fallback-stale")
        return

    assert spelled != program and spelled.is_file()
    assert lifecycle.resolve_interpreter(root) == (str(spelled), "local-env.json")

    _git(root, "checkout", "-q", "other")
    assert lifecycle.resolve_interpreter(root) == (sys.executable, "fallback-untrusted")


@pytest.mark.parametrize("entry", ["Env/bin/python3", "ENV/BIN/PYTHON3"])
@pytest.mark.native(
    "posix",
    variants=(
        "ENV/BIN/PYTHON3",
        "Env/bin/python3",
    ),
)
def test_an_interpreter_is_found_whatever_case_the_index_spells_its_folder(tmp_path, monkeypatch, entry):
    """Both sides of the comparison are folded.  The folder is `Env` on disk, so a
    side left unfolded would not meet the folded index entry, even when the two
    are spelled alike."""
    root = _repo(tmp_path)
    program = _executable(root / "Env" / "bin" / "python3")
    cfg = _bind(root, str(program))
    _stub_listing(monkeypatch, f"100755 {entry}")
    assert lifecycle._binding_untrusted(root, cfg, program) == lifecycle._INTERPRETER_TRACKED


@pytest.mark.native("posix")
def test_an_in_project_interpreter_is_found_when_the_project_is_reached_through_a_link(
        tmp_path, monkeypatch):
    """The binding spells the program by its real path; the kernel is started in
    the project through a link.  The project's own path is resolved before the
    program is looked for under it."""
    real = _repo(tmp_path)
    program = _executable(real / "env" / "bin" / "python3")
    link = tmp_path.resolve() / "link"
    make_symlink(link, real, target_is_directory=True)
    _bind(real, str(program))
    _stub_listing(monkeypatch, "100755 env/bin/python3")

    assert lifecycle.resolve_interpreter(link) == (sys.executable, "fallback-untrusted")


@pytest.mark.native("posix")
def test_the_same_project_through_a_link_still_trusts_a_program_git_does_not_list(
        tmp_path, monkeypatch):
    real = _repo(tmp_path)
    program = _executable(real / "env" / "bin" / "python3")
    link = tmp_path.resolve() / "link"
    make_symlink(link, real, target_is_directory=True)
    _bind(real, str(program))
    _stub_listing(monkeypatch, "100755 env/bin/python3x")

    assert lifecycle.resolve_interpreter(link) == (str(program), "local-env.json")


@pytest.mark.native("posix")
def test_a_binding_that_is_not_utf8_is_a_refusal_not_a_traceback(tmp_path):
    root = _repo(tmp_path)
    cfg = _bind(root, "/usr/bin/true")
    cfg.write_bytes(b'{"interpreter": "/usr/bin/\xff"}')
    with pytest.raises(lifecycle.LifecycleError, match=r"local-env\.json") as caught:
        lifecycle.resolve_interpreter(root)
    assert isinstance(caught.value.__cause__, UnicodeDecodeError)
    assert cfg.read_bytes() == b'{"interpreter": "/usr/bin/\xff"}'


@pytest.mark.native("posix")
def test_an_interpreter_holding_a_lone_surrogate_is_a_refusal_not_a_traceback(tmp_path):
    root = _repo(tmp_path)
    _bind(root, "/x\ud800y")
    with pytest.raises(lifecycle.LifecycleError, match=r"local-env\.json") as caught:
        lifecycle.resolve_interpreter(root)
    assert isinstance(caught.value.__cause__, UnicodeEncodeError)


@pytest.mark.parametrize("helper", ["prune", "surface"])
@pytest.mark.native(
    "posix",
    variants=(
        "prune",
        "surface",
    ),
)
def test_child_decoding_respects_utf8_mode(helper, tmp_path):
    root = tmp_path.resolve()
    if helper == "prune":
        (root / ".git").mkdir()
    tool = root / "tools" / "intent.py"
    tool.parent.mkdir()
    tool.write_text("import sys\nsys.stdout.buffer.write(bytes.fromhex('c3a9'))\n", encoding="utf-8")
    script = (
        "import sys; from pathlib import Path; "
        f"sys.path.insert(0, {str(Path(lifecycle.__file__).parent)!r}); "
        "import session as s; "
        f"root=Path({str(root)!r}); tool=Path({str(tool)!r}); "
        "s._sibling_tool=lambda name: tool; "
        f"helper={helper!r}; "
        "s.prune_intents(root, sys.executable, 30, dry_run=True) if helper == 'prune' "
        "else s._surface_intents(root, sys.executable)"
    )
    env = dict(os.environ, LC_ALL="C", PYTHONUTF8="1")
    result = subprocess.run([sys.executable, "-c", script], capture_output=True, env=env)
    assert result.returncode == 0, result.stderr
    assert "é" in result.stdout.decode("utf-8")

@pytest.mark.native("posix")
def test_sections_do_not_change_interpreter_validation(tmp_path):
    """Section contents are checked by their reader, not the resolver."""
    clone, program = _clone_with_untracked_binding(tmp_path)
    _write_binding(clone, json.dumps({"interpreter": str(program), "compilers": "bad"}))
    assert lifecycle.resolve_interpreter(clone) == (str(program), "local-env.json")
    binding = _write_binding(clone, json.dumps({"interpreter": str(program), "future": {}}))
    with pytest.raises(lifecycle.LifecycleError, match=r"local-env\.json"):
        lifecycle.resolve_interpreter(clone)
    assert json.loads(binding.read_text(encoding="utf-8"))["future"] == {}
