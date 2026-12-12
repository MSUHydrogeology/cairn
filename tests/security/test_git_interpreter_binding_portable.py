"""Portable checks for the per-worktree interpreter binding boundary.

Guards:
- install._scaffold.cli.main
- dev.tools.session.main
- templates/skills/_lib/session.py
- install/_scaffold/install.py
- install/_scaffold/cli.py
- dev/tools/session.py
- dev/tools/tool_startup.py
- dev/tools/git_read.py
- templates/skills/_lib/tool_startup.py
- templates/skills/_lib/git_read.py
- dev/tools/_session/environment.py::write_binding
- dev/tools/_session/interpreter.py::check_interpreter_path
- dev/tools/_session/interpreter.py::is_tracked_program
- dev/tools/_session/interpreter.py::load_local_env
- dev/tools/_session/interpreter.py::resolve_interpreter
- dev/tools/_session/__init__.py
- dev/tools/_session/contained.py
- dev/tools/_session/encoder.py
- dev/tools/_session/end.py
- dev/tools/_session/environment.py
- dev/tools/_session/git_state.py
- dev/tools/_session/handoff.py
- dev/tools/_session/interpreter.py
- dev/tools/_session/lock.py
- dev/tools/_session/shared.py
- dev/tools/_session/skill_copies.py
- dev/tools/_session/start.py
- templates/skills/_lib/_session/__init__.py
- templates/skills/_lib/_session/contained.py
- templates/skills/_lib/_session/encoder.py
- templates/skills/_lib/_session/end.py
- templates/skills/_lib/_session/environment.py
- templates/skills/_lib/_session/git_state.py
- templates/skills/_lib/_session/handoff.py
- templates/skills/_lib/_session/interpreter.py
- templates/skills/_lib/_session/lock.py
- templates/skills/_lib/_session/shared.py
- templates/skills/_lib/_session/skill_copies.py
- templates/skills/_lib/_session/start.py

Whole-file guard reasons:
templates/skills/_lib/session.py — The test invokes the shipped session launcher for binding discovery and refusal, including hostile Git configuration and link cases.
install/_scaffold/install.py — The test calls the installer binding writer and the full installer, asserting bindings stay in the worktree Git directory and linked binding paths are refused.
install/_scaffold/cli.py — The test runs the installer command on linked binding paths and asserts refusal without changing the outside sentinel.
dev/tools/session.py — The test invokes the development session launcher for binding initialization and refusal, including unsafe records and linked paths.
dev/tools/tool_startup.py — The test copies the development startup helper beside the session launcher before checking its binding refusals.
dev/tools/git_read.py — The test copies the development Git reader beside the session launcher before checking its binding refusals.
templates/skills/_lib/tool_startup.py — The test copies the shipped startup helper beside the session launcher before checking its binding refusals.
templates/skills/_lib/git_read.py — The test copies the shipped Git reader beside the session launcher before checking its binding refusals.
dev/tools/_session/__init__.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/contained.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/encoder.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/end.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/environment.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/git_state.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/handoff.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/interpreter.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/lock.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/shared.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/skill_copies.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
dev/tools/_session/start.py — The legacy binding case reads each Python file in this package and asserts exactly one match.
templates/skills/_lib/_session/__init__.py — The shipped session route uses this component: the launcher gathers the session namespace that exposes the binding and command routes the tests invoke.
templates/skills/_lib/_session/contained.py — The shipped session route uses this component: binding validation and writes check linked and contained paths before the tests assert refusal and unchanged outside bytes.
templates/skills/_lib/_session/encoder.py — The shipped session route uses this component: the binding and command routes render refusal details before the tests check diagnostics and exit status.
templates/skills/_lib/_session/end.py — The shipped session route uses this component: the handoff command dispatches preparation whose binding refusal must precede the sibling tool.
templates/skills/_lib/_session/environment.py — The shipped session route uses this component: the installer and environment command write or refuse the bound interpreter record checked by these tests.
templates/skills/_lib/_session/git_state.py — The shipped session route uses this component: session-start gathers in-flight state before the asserted successful command completes.
templates/skills/_lib/_session/handoff.py — The shipped session route uses this component: handoff preparation resolves the binding before launching the sibling tool, and session-start surfaces intents.
templates/skills/_lib/_session/interpreter.py — The shipped session route uses this component: binding lookup, interpreter validation and hostile Git checks determine the tested refusals and interpreter choice.
templates/skills/_lib/_session/lock.py — The shipped session route uses this component: the binding writer holds a lock while publishing the record whose safe creation and refusal are asserted.
templates/skills/_lib/_session/shared.py — The shipped session route uses this component: repository discovery and sibling-tool launch use the resolved interpreter and cleaned Git environment checked by the tests.
templates/skills/_lib/_session/skill_copies.py — The shipped session route uses this component: session-start executes the receipt-owned skill refresh before its asserted successful hostile-configuration control completes.
templates/skills/_lib/_session/start.py — The shipped session route uses this component: session-start performs Git reads and resolves the binding before the test verifies that no configured program ran.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from install._scaffold import install
from install._scaffold.cli import main as scaffold_main


from tests._repo_root import repository_root
from tests._session_tree import install_session
from tests._windows_programs import make_symlink

ROOT = repository_root(Path(__file__))
SESSION_PATH = ROOT / "dev" / "tools" / "session.py"
SHIPPED_SESSION_PATH = ROOT / "templates" / "skills" / "_lib" / "session.py"


def _git(root: Path, *args: str, env=None) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=root, env=env, check=True,
        capture_output=True, text=True,
    )
    return proc.stdout.strip()


def _repo(root: Path) -> Path:
    root.mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "test@example.invalid")
    _git(root, "config", "user.name", "Test")
    return root


def _session_module(path: Path = SESSION_PATH):
    spec = importlib.util.spec_from_file_location("cairn_binding_session", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _admin_binding(root: Path) -> Path:
    git_dir = Path(_git(root, "rev-parse", "--absolute-git-dir"))
    return git_dir / "cairn" / "local-env.json"


@pytest.mark.parametrize("state", ["linked-folder", "record-folder", "subfolder", "invalid-json", "unknown-key"])
def test_init_refuses_unsafe_record_changes(tmp_path, state):
    root = _repo(tmp_path / "project")
    binding = _admin_binding(root)
    cwd = root
    if state == "linked-folder":
        outside = tmp_path / "outside"
        outside.mkdir()
        make_symlink(binding.parent, outside, target_is_directory=True)
    elif state == "record-folder":
        binding.mkdir(parents=True)
    elif state == "subfolder":
        cwd = root / "subfolder"
        cwd.mkdir()
    else:
        binding.parent.mkdir()
        content = '{' if state == 'invalid-json' else '{"interpreter": "unused", "unexpected": {}}'
        binding.write_text(content, encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(SESSION_PATH), "environment", "init", "--replace", "--confirm"],
        cwd=cwd, capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == (3 if state == "subfolder" else 1), result.stdout + result.stderr
    if state == "linked-folder":
        assert not list(outside.iterdir())
    elif state == "record-folder":
        assert binding.is_dir()
    elif state == "subfolder":
        assert not binding.parent.exists()
    else:
        assert binding.name in result.stderr
        assert binding.read_text(encoding="utf-8") == content


@pytest.mark.parametrize("case", [
    "tracked-parent-link", "outside-link-to-tracked", "venv-link", "broken-link",
    "tracked-middle-link", "parent-alias", "tracked-venv-file",
])
def test_binding_tracks_program_links_and_environment_files(tmp_path, case):
    root = _repo(tmp_path / "project").resolve()
    binding = _admin_binding(root)
    binding.parent.mkdir()
    session = _session_module()
    external = Path(sys.executable).resolve()
    program = root / ("python.exe" if os.name == "nt" else "python")
    tracked = None
    if case == "tracked-parent-link":
        alias = root / "alias"
        make_symlink(alias, external.parent, target_is_directory=True)
        program = alias / external.name
        tracked = alias
    elif case in ("outside-link-to-tracked", "parent-alias"):
        program.write_text("tracked", encoding="utf-8")
        program.chmod(0o700)
        tracked = program
        if case == "outside-link-to-tracked":
            alias = root.parent / program.name
            make_symlink(alias, program)
            program = alias
        else:
            alias = root.parent / "alias"
            make_symlink(alias, root, target_is_directory=True)
            program = alias / program.name
    elif case == "tracked-middle-link":
        tracked = root / "middle"
        make_symlink(tracked, external)
        make_symlink(program, tracked)
    elif case == "broken-link":
        make_symlink(program, root.parent / "missing")
    else:
        env = root / ".venv"
        program = env / "bin" / program.name
        program.parent.mkdir(parents=True)
        (env / "pyvenv.cfg").write_text("home = base\n", encoding="utf-8")
        make_symlink(program, external)
        if case == "tracked-venv-file":
            tracked = env / "lib/x.pth"
            tracked.parent.mkdir()
            tracked.write_text("\n", encoding="utf-8")

    binding.write_text(json.dumps({"interpreter": str(program)}), encoding="utf-8")
    if case == "broken-link":
        assert session.resolve_interpreter(root) == (sys.executable, "fallback-stale")
        return
    if case == "venv-link":
        assert session.resolve_interpreter(root) == (str(program), "local-env.json")
        tracked = program
    _git(root, "add", "-f", "--", str(tracked.relative_to(root)))
    assert session.resolve_interpreter(root) == (sys.executable, "fallback-untrusted")
    if case == "parent-alias":
        with pytest.raises(session.LifecycleError):
            session.set_environment(root, "interpreters", "python", {"path": str(program), "version": "1"})


def test_installer_writes_only_under_exact_worktree_git_admin(tmp_path):
    root = _repo(tmp_path / "project")
    result = install.write_local_env(root)
    binding = _admin_binding(root)

    assert result[3] == "installed"
    assert result[0] == binding
    assert json.loads(binding.read_text(encoding="utf-8")) == {
        "interpreter": os.path.abspath(sys.executable)
    }
    assert not (root / "dev" / ".cairn" / "local-env.json").exists()


def test_linked_worktrees_get_distinct_bindings(tmp_path):
    main = _repo(tmp_path / "main")
    (main / "tracked.txt").write_text("x\n", encoding="utf-8")
    _git(main, "add", "tracked.txt")
    _git(main, "commit", "-m", "initial")
    linked = tmp_path / "linked"
    _git(main, "worktree", "add", "-q", "-b", "linked", str(linked))

    first = install.write_local_env(main)
    second = install.write_local_env(linked)

    assert first[3] == second[3] == "installed"
    assert first[0] == _admin_binding(main)
    assert second[0] == _admin_binding(linked)
    assert first[0] != second[0]
    assert (linked / ".git").is_file()  # regular Git pointer is supported


def test_separate_git_directory_and_submodule_install(tmp_path):
    separated = tmp_path / "separated"
    admin = tmp_path / "separated-admin"
    separated.mkdir()
    subprocess.run(
        ["git", "init", "--separate-git-dir", str(admin), str(separated)],
        check=True, capture_output=True,
    )
    assert (separated / ".git").is_file()
    assert install.write_local_env(separated)[0] == _admin_binding(separated)

    child = _repo(tmp_path / "child")
    (child / "tracked.txt").write_text("child\n", encoding="utf-8")
    _git(child, "add", "tracked.txt")
    _git(child, "commit", "-m", "child")
    parent = _repo(tmp_path / "parent")
    _git(parent, "-c", "protocol.file.allow=always", "submodule", "add", "-q",
         str(child), "nested")
    submodule = parent / "nested"

    assert install.write_local_env(submodule)[0] == _admin_binding(submodule)


def test_nonrepository_and_nested_targets_install_without_binding(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    assert install.write_local_env(outside)[3] == "skipped-no-worktree"

    parent = _repo(tmp_path / "parent")
    nested = parent / "nested"
    nested.mkdir()
    assert install.write_local_env(nested)[3] == "skipped-not-root"


@pytest.mark.parametrize("session_path", [SESSION_PATH, SHIPPED_SESSION_PATH], ids=["source", "shipped"])
def test_invalid_git_directory_refuses_handoff_before_subtool(tmp_path, monkeypatch, capsys, session_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / ".git").mkdir()
    session = _session_module(session_path)
    monkeypatch.setattr(session, "_repo_root", lambda: root)
    monkeypatch.setattr(session, "_do_reflection", lambda *args: None)
    monkeypatch.setattr(session, "_do_thread_survey", lambda *args: None)
    launched = []
    monkeypatch.setattr(session, "_surface_intents", lambda *args: launched.append(True))

    assert session.main(["session-end", "--prepare-handoff", "--dry-run"]) == 1
    assert "git could not resolve the worktree root" in capsys.readouterr().err
    assert not launched


def test_discovery_ignores_hostile_git_environment(tmp_path, monkeypatch):
    root = _repo(tmp_path / "project")
    decoy = _repo(tmp_path / "decoy")
    expected = _admin_binding(root)
    monkeypatch.setenv("GIT_DIR", str(decoy / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(decoy))
    monkeypatch.setenv("GIT_INDEX_FILE", str(decoy / "missing-index"))

    result = install.write_local_env(root)

    assert result[0] == expected
    assert result[3] == "installed"
    assert not (decoy / ".git" / "cairn" / "local-env.json").exists()
    assert _session_module().resolve_interpreter(root) == (
        os.path.abspath(sys.executable), "local-env.json"
    )


@pytest.mark.parametrize("session_path", [SESSION_PATH, SHIPPED_SESSION_PATH], ids=["source", "shipped"])
def test_session_start_runs_no_program_the_repository_configures(
        tmp_path, monkeypatch, capsys, session_path):
    """Git can run a program that a repository's own config names (here
    ``core.fsmonitor``).  The binding lookup, and the rest of session-start,
    ask git about a repository whose config they do not control, so no such
    program may run, whatever the environment says.  The decoy repository and
    ``GIT_DIR`` are what an unscrubbed environment would steer git to.  The
    control first shows the sentinel runs under plain git, so a quiet
    session-start means something."""
    root = _repo(tmp_path / "project")
    decoy = _repo(tmp_path / "decoy")
    ran = tmp_path / "program-ran"
    sentinel = tmp_path / "sentinel.py"
    sentinel.write_text(
        "import pathlib\n"
        f"pathlib.Path({str(ran)!r}).write_text('ran', encoding='utf-8')\n",
        encoding="utf-8")
    for repo in (root, decoy):
        (repo / "tracked.txt").write_text("x\n", encoding="utf-8")
        _git(repo, "add", "tracked.txt")
        _git(repo, "commit", "-m", "initial")
        _git(repo, "config", "core.fsmonitor",
             f'"{Path(sys.executable).as_posix()}" "{sentinel.as_posix()}"')
    assert install.write_local_env(root)[3] == "installed"

    _git(root, "status", "--short")
    assert ran.exists(), "the sentinel is inert here, so this test proves nothing"
    ran.unlink()

    monkeypatch.chdir(root)
    monkeypatch.setenv("GIT_DIR", str(decoy / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(decoy))
    session = _session_module(session_path)
    capsys.readouterr()

    assert session.main(["session-start"]) == 0
    assert not ran.exists(), "session-start ran a program the repository configures"


def test_safe_existing_binding_is_preserved_until_force(tmp_path):
    root = _repo(tmp_path / "project")
    binding = _admin_binding(root)
    binding.parent.mkdir(parents=True)
    folders = {"scratch": str(tmp_path)}
    original = json.dumps({"interpreter": "/usr/bin/true", "folders": folders}) + "\n"
    binding.write_text(original, encoding="utf-8")

    assert install.write_local_env(root)[3] == "skipped-exists"
    assert binding.read_text(encoding="utf-8") == original
    assert install.write_local_env(root, force=True)[3] == "installed"
    assert json.loads(binding.read_text(encoding="utf-8")) == {
        "interpreter": os.path.abspath(sys.executable), "folders": folders,
    }


def test_legacy_marker_control_and_mutant(tmp_path, monkeypatch):
    """The real optional-tool entry point ignores legacy state; a redirect is caught."""
    root = _repo(tmp_path / "project")
    tools = install_session(root, lib=SESSION_PATH.parent)
    intent = tools / "intent.py"
    original = tools / "session.py"

    marker = tmp_path / "legacy-binding-ran"
    if os.name == "nt":
        # A copied interpreter makes the executable choice observable through
        # the real subprocess, without requiring a compiler or shell script.
        fake = tmp_path / "fake-python.exe"
        shutil.copy2(sys.executable, fake)
        for directory in {Path(sys.executable).parent, Path(sys.base_prefix)}:
            for dll in directory.glob("python*.dll"):
                shutil.copy2(dll, tmp_path / dll.name)
        # Conda's runtime DLLs (including zlib) live beside its interpreter.
        monkeypatch.setenv(
            "PATH", sys.base_prefix + os.pathsep + os.environ.get("PATH", ""))
        monkeypatch.setenv("PYTHONHOME", sys.base_prefix)
        intent.write_text(
            "import pathlib, sys\n"
            f"expected = pathlib.Path({str(fake)!r})\n"
            f"marker = pathlib.Path({str(marker)!r})\n"
            "if pathlib.Path(sys.executable).resolve() == expected.resolve():\n"
            "    marker.write_text('ran', encoding='utf-8')\n"
            "raise SystemExit(1)\n", encoding="utf-8",
        )
    else:
        intent.write_text("raise SystemExit(1)\n", encoding="utf-8")
        fake = tmp_path / "fake-python"
        fake.write_text(f'#!/bin/sh\nprintf ran > "{marker}"\nexit 0\n', encoding="utf-8")
        fake.chmod(fake.stat().st_mode | 0o111)
    legacy = root / "dev" / ".cairn" / "local-env.json"
    legacy.parent.mkdir(parents=True)
    legacy.write_text(json.dumps({"interpreter": str(fake)}), encoding="utf-8")

    control = _session_module(original)
    assert control._intent_whoami(root) is None
    assert not marker.exists()

    # The mutant is a second whole tool, so it does not share the control's
    # loaded package; its sibling tool is the same stand-in.
    needle = "cfg = _git_binding_path(root)"
    mutant_tools = install_session(tmp_path / "mutant", lib=SESSION_PATH.parent)
    holders = [path for path in sorted((mutant_tools / "_session").glob("*.py"))
               if needle in path.read_text(encoding="utf-8")]
    assert len(holders) == 1
    holders[0].write_text(holders[0].read_text(encoding="utf-8").replace(
        needle, 'cfg = root.joinpath("dev", ".cairn") / "local-env.json"', 1), encoding="utf-8")
    (mutant_tools / "intent.py").write_bytes(intent.read_bytes())
    mutant = _session_module(mutant_tools / "session.py")
    assert mutant._intent_whoami(root) is None
    assert marker.read_text(encoding="utf-8") == "ran"


@pytest.mark.skipif(os.name == "nt", reason="the Windows twin below covers junctions")
@pytest.mark.parametrize("location", [
    "control", "dot-git", "admin", "binding-directory", "binding-leaf",
    "binding-dangling", "binding-wrong-type", "binding-unreadable",
])
@pytest.mark.parametrize("session_path", [SESSION_PATH, SHIPPED_SESSION_PATH], ids=["source", "shipped"])
@pytest.mark.native(
    "posix",
    variants=(
        "shipped-admin",
        "shipped-binding-dangling",
        "shipped-binding-directory",
        "shipped-binding-leaf",
        "shipped-binding-unreadable",
        "shipped-binding-wrong-type",
        "shipped-control",
        "shipped-dot-git",
        "source-admin",
        "source-binding-dangling",
        "source-binding-directory",
        "source-binding-leaf",
        "source-binding-unreadable",
        "source-binding-wrong-type",
        "source-control",
        "source-dot-git",
    ),
)
def test_posix_links_and_wrong_types_refuse_binding_access(tmp_path, location, session_path):
    """The POSIX twin of the Windows reparse-point test, through the real
    command line: a linked ``.git``, a linked, dangling, wrong-typed or
    unreadable binding path makes ``session-end`` exit 1 before the handoff
    step lists the sibling tool's work-intents, and the installer refuses to
    write through it.  (The reflection step may still ask the tool who this
    session is, under the current interpreter, by design.)  The control (a
    sound binding) lists them and exits 0, so the refusals mean something."""
    if location == "binding-unreadable" and hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("root reads a directory with no permissions")
    root = _repo(tmp_path / "project")
    tools = install_session(root, lib=session_path.parent)
    calls = tmp_path / "sibling-tool-calls"
    (tools / "intent.py").write_text(
        "import sys\n"
        f"open({str(calls)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n",
        encoding="utf-8")

    def listed() -> bool:
        return calls.exists() and "list" in calls.read_text().split()
    assert install.write_local_env(root)[3] == "installed"
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sentinel"
    sentinel.write_text("keep", encoding="utf-8")
    admin = root / ".git"
    binding = _admin_binding(root)
    try:
        if location == "dot-git":
            real_admin = tmp_path / "real-admin"
            admin.rename(real_admin)
            admin.symlink_to(real_admin, target_is_directory=True)
        elif location == "admin":
            real_admin = tmp_path / "real-admin"
            admin.rename(real_admin)
            alias = tmp_path / "admin-link"
            alias.symlink_to(real_admin, target_is_directory=True)
            admin.write_text("gitdir: ../admin-link\n", encoding="utf-8")
        elif location == "binding-directory":
            shutil.rmtree(binding.parent)
            binding.parent.symlink_to(outside, target_is_directory=True)
        elif location == "binding-leaf":
            binding.unlink()
            binding.symlink_to(sentinel)
        elif location == "binding-dangling":
            binding.unlink()
            binding.symlink_to(tmp_path / "missing-binding")
        elif location == "binding-wrong-type":
            binding.unlink()
            binding.mkdir()
        elif location == "binding-unreadable":
            binding.parent.chmod(0)

        proc = subprocess.run(
            [sys.executable, str(tools / "session.py"), "session-end",
             "--prepare-handoff", "--dry-run"],
            cwd=root, capture_output=True, text=True, timeout=120,
        )
        if location == "control":
            assert proc.returncode == 0, proc.stdout + proc.stderr
            assert listed(), "the sentinel tool is inert, so this proves nothing"
            return
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert not listed(), "the handoff step ran past a refused binding"
        if location == "binding-unreadable" or session_path != SESSION_PATH:
            return  # the installer half is the same for both session copies
        config = tmp_path / "profile.yml"
        config.write_text("project_name: Test\ntest_command: pytest\nmodules: []\n",
                          encoding="utf-8")
        assert scaffold_main(["--config", str(config), "--target", str(root),
                              "--cairn-root", str(ROOT),
                              "--allow-dev", "--force"]) != 0
        assert sentinel.read_text(encoding="utf-8") == "keep"
    finally:
        if location == "binding-unreadable":
            binding.parent.chmod(0o755)


@pytest.mark.skipif(os.name != "nt", reason="requires native Windows junctions")
@pytest.mark.parametrize("location", ["dot-git", "admin", "binding-directory", "binding-leaf"])
@pytest.mark.parametrize("session_path", [SESSION_PATH, SHIPPED_SESSION_PATH], ids=["source", "shipped"])
@pytest.mark.native(
    "nt",
    variants=(
        "shipped-admin",
        "shipped-binding-directory",
        "shipped-binding-leaf",
        "shipped-dot-git",
        "source-admin",
        "source-binding-directory",
        "source-binding-leaf",
        "source-dot-git",
    ),
)
def test_windows_reparse_points_refuse_binding_access(tmp_path, location, session_path, monkeypatch):
    root = _repo(tmp_path / "project")
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sentinel"
    sentinel.write_text("keep", encoding="utf-8")
    admin = root / ".git"
    if location == "dot-git":
        target = tmp_path / "real-admin"
        admin.rename(target)
        junction = admin
    elif location == "admin":
        target = tmp_path / "real-admin"
        admin.rename(target)
        junction = tmp_path / "admin-junction"
        admin.write_text("gitdir: ../admin-junction\n", encoding="utf-8")
    elif location == "binding-directory":
        target = outside
        junction = admin / "cairn"
    else:
        junction = admin / "cairn" / "local-env.json"
        junction.parent.mkdir()
        junction.symlink_to(sentinel)  # A privilege failure leaves this case open.
    if location != "binding-leaf":
        # mklink /J creates a junction without requiring symlink privileges.
        subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)],
                       check=True, capture_output=True, text=True)
    session = _session_module(session_path)
    monkeypatch.setattr(session, "_repo_root", lambda: root)
    monkeypatch.setattr(session, "_do_reflection", lambda *args: None)
    monkeypatch.setattr(session, "_do_thread_survey", lambda *args: None)
    launched = []
    monkeypatch.setattr(session, "_surface_intents", lambda *args: launched.append(True))
    assert session.main(["session-end", "--prepare-handoff", "--dry-run"]) == 1
    assert not launched
    config = tmp_path / "profile.yml"
    config.write_text("project_name: Test\ntest_command: pytest\nmodules: []\n", encoding="utf-8")
    assert scaffold_main(["--config", str(config), "--target", str(root),
                          "--cairn-root", str(ROOT),
                          "--allow-dev", "--force"]) != 0
    assert sentinel.read_text(encoding="utf-8") == "keep"
