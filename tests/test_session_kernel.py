# SPDX-License-Identifier: MIT
"""The session kernel: the part of the lifecycle CLI that outlives it.

**Why this file does not skip.** Every other test of this surface loads its
module behind a ``pytest.mark.skipif`` guard, so when the file it loads goes
away those tests *skip rather than fail* -- silent, and invisible to a falling
test count. That is how a deletion sweep removes a live surface without anyone
noticing. This file reads the kernel unconditionally: if the kernel is gone,
these tests error, loudly, which is the whole point. The encoder tests that
used to sit here are in ``tests/test_session_encoder.py``.

Guards:
- dev/tools/session.py
- templates/skills/_lib/session.py
- templates/skills/_lib/git_read.py
- dev/tools/git_read.py
- dev/tools/tool_startup.py
- templates/skills/_lib/tool_startup.py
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
dev/tools/session.py — the test compares this copy's bytes with the shipped twin, and the route test rewrites one Git call in its source and runs it (protected: refusal path stays whole).
templates/skills/_lib/session.py — the shipped twin: compared byte for byte, and the route test runs it.
templates/skills/_lib/git_read.py — the route test delivers this helper beside each copy of `session.py` and the hostile-PATH refusals run through its `run_git` and `read_version` (protected: refusal path stays whole).
dev/tools/git_read.py — The route fixture copies the development Git reader beside the session command when using the development launcher.
dev/tools/tool_startup.py — The route fixture copies the development startup helper beside the session command.
templates/skills/_lib/tool_startup.py — The route fixture copies the shipped startup helper beside the session command.
dev/tools/_session/__init__.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/contained.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/encoder.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/end.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/environment.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/git_state.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/handoff.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/interpreter.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/lock.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/shared.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/skill_copies.py — The twin test compares this component byte for byte with the other session package.
dev/tools/_session/start.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/__init__.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/contained.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/encoder.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/end.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/environment.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/git_state.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/handoff.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/interpreter.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/lock.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/shared.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/skill_copies.py — The twin test compares this component byte for byte with the other session package.
templates/skills/_lib/_session/start.py — The twin test compares this component byte for byte with the other session package.

Checks:
- The self-hosted kernel and its shipped twin are byte for byte identical.
- A malformed or vanished interpreter binding refuses or falls back audibly,
  never silently.
"""

from __future__ import annotations

import ast
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root
from tests._session_tree import install_session
from tests._windows_programs import place_program

CAIRN_ROOT = repository_root(Path(__file__))
KERNEL = CAIRN_ROOT / "dev" / "tools" / "session.py"
TWIN = CAIRN_ROOT / "templates" / "skills" / "_lib" / "session.py"


class TestTheTwinIsByteIdentical:
    """The shipped copy is what an adopter actually runs. If it drifts from the
    self-hosted one, this repository stops testing what it distributes."""

    def test_both_copies_match(self) -> None:
        assert KERNEL.read_bytes() == TWIN.read_bytes()
        names = sorted(path.name for path in (TWIN.parent / "_session").glob("*.py"))
        assert names == sorted(
            path.name for path in (KERNEL.parent / "_session").glob("*.py"))
        for name in names:
            assert ((KERNEL.parent / "_session" / name).read_bytes()
                    == (TWIN.parent / "_session" / name).read_bytes()), name


# the terminal encoder, and its DIRECTIONAL drift oracle
# =============================================================================


_SESSION_ROUTE_OWNERS = (
    "dev/tools/session.py",
    "templates/skills/_lib/session.py",
)
_SESSION_ROUTE_SPECS = (
    ("repo-root", "_repo_root", "run_git",
     ("rev-parse", "--show-toplevel"),
     "not inside a git repository -- run the lifecycle routines from within the project checkout."),
    ("history", "_git", "run_git",
     ("log", "--grep=^Handoff", "--format=%H", "-n", "1"),
     "Git read failed; session state is unavailable"),
    ("status", "_git", "run_git",
     ("-c", "core.quotePath=false", "status", "--short"),
     "Git read failed; session state is unavailable"),
    ("tracked-interpreter", "_binding_untrusted", "run_git",
     ("ls-files", "-z", "--cached", "--stage"),
     "could not verify whether the project tracks the selected interpreter; refusing to run a sub-tool. Check that git works in this folder."),
    ("binding-version", "_git_binding_path", "read_version", ("--version",),
     "git interpreter discovery failed"),
    ("binding-root", "_git_binding_path", "run_git",
     ("rev-parse", "--show-toplevel"),
     "git could not resolve the worktree root"),
    ("binding-gitdir", "_git_binding_path", "run_git",
     ("rev-parse", "--absolute-git-dir"),
     "git could not resolve the Git administration path"),
)
_SESSION_ROUTE_CASES = tuple(
    (owner, route, function, method, args, expected)
    for owner in _SESSION_ROUTE_OWNERS
    for route, function, method, args, expected in _SESSION_ROUTE_SPECS
)


def _session_route_source(source_bytes: bytes, route: str, function: str,
                          method: str, *, unsafe: bool) -> bytes:
    source = source_bytes.decode("utf-8")
    tree = ast.parse(source)
    owners = [node for node in ast.walk(tree)
              if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
              and node.name == function]
    assert len(owners) == 1, f"missing unique route owner {function}"
    calls = [node for node in ast.walk(owners[0])
             if isinstance(node, ast.Call)
             and isinstance(node.func, ast.Attribute)
             and node.func.attr == method]
    if route == "binding-root":
        calls = [node for node in calls
                 if ast.get_source_segment(source, node.args[1])
                 == '("rev-parse", "--show-toplevel")']
    elif route == "binding-gitdir":
        calls = [node for node in calls
                 if ast.get_source_segment(source, node.args[1])
                 == '("rev-parse", "--absolute-git-dir")']
    assert len(calls) == 1, f"{route} has {len(calls)} selected calls in {function}"
    call = calls[0]
    target_source = ast.get_source_segment(source, call.args[0])
    if method == "read_version":
        args_source = '("--version",)'
    else:
        args_source = ast.get_source_segment(source, call.args[1])
    call_source = ast.get_source_segment(source, call)
    assert target_source and args_source and call_source
    wrapper = "_cairn_test_session_unsafe_route" if unsafe else "_cairn_test_session_safe_route"
    replacement = (
        f"{wrapper}({route!r}, {target_source}, {args_source}, "
        f"lambda: {call_source})"
    )
    lines = source.splitlines(keepends=True)
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    encoded = source.encode("utf-8")
    start_line, end_line = call.lineno - 1, call.end_lineno - 1
    start = len(source[:starts[start_line]].encode("utf-8")) + call.col_offset
    end = len(source[:starts[end_line]].encode("utf-8")) + call.end_col_offset
    instrumented = (encoded[:start] + replacement.encode("utf-8")
                    + encoded[end:]).decode("utf-8")
    helper_code = r'''
import json
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace


def _cairn_test_session_route(route, target, args, operation):
    if os.environ.get("CAIRN_TEST_SESSION_ROUTE") != route:
        return operation()
    selected = tuple(json.loads(os.environ["CAIRN_TEST_SESSION_ARGS"]))
    if tuple(args) != selected:
        return operation()
    Path(os.environ["CAIRN_TEST_SESSION_TRIGGER"]).write_text("reached")
    original_path = os.environ.get("PATH", "")
    os.environ["PATH"] = os.environ["CAIRN_TEST_SESSION_HOSTILE_PATH"]
    try:
        if os.environ.get("CAIRN_TEST_SESSION_UNSAFE") == "1":
            completed = subprocess.run(
                ["git", *args], cwd=target, capture_output=True, check=False,
                text=False,
            )
            return SimpleNamespace(
                state="completed", returncode=completed.returncode,
                stdout=completed.stdout, stderr=completed.stderr,
            )
        return operation()
    finally:
        os.environ["PATH"] = original_path

_cairn_test_session_safe_route = _cairn_test_session_route
_cairn_test_session_unsafe_route = _cairn_test_session_route
'''
    # The route's code sits in a component file that has no launcher block, so
    # the helper goes at the end of whichever file holds the function.
    instrumented = instrumented.rstrip("\n") + "\n\n" + helper_code
    return instrumented.encode("utf-8")


def _session_route_repo(root: Path, git: str) -> tuple[str, str]:
    root.mkdir(parents=True)
    subprocess.run([git, "init", "-q"], cwd=root, check=True,
                   capture_output=True)
    subprocess.run([git, "config", "user.name", "Session Route"], cwd=root,
                   check=True, capture_output=True)
    subprocess.run([git, "config", "user.email", "session-route@example.test"],
                   cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("session route fixture\n", encoding="utf-8")
    subprocess.run([git, "add", "README.md"], cwd=root, check=True,
                   capture_output=True)
    subprocess.run([git, "commit", "-m", "Handoff"], cwd=root, check=True,
                   capture_output=True)
    handoff = subprocess.run([git, "rev-parse", "HEAD"], cwd=root, check=True,
                             capture_output=True, text=True).stdout.strip()
    gitdir = subprocess.run([git, "rev-parse", "--absolute-git-dir"], cwd=root,
                            check=True, capture_output=True, text=True).stdout.strip()
    env_path = Path(gitdir) / "cairn" / "local-env.json"
    env_path.parent.mkdir(parents=True, exist_ok=True)
    env_path.write_text(json.dumps({"interpreter": str(Path(sys.executable).resolve())}),
                        encoding="utf-8")
    return handoff, gitdir


def _session_route_command(entry: Path, cwd: Path, git: str, *, env: dict | None = None):
    command_env = dict(os.environ)
    command_env["PATH"] = str(Path(git).parent) + os.pathsep + "/usr/bin:/bin"
    if env:
        command_env.update(env)
    return subprocess.run([sys.executable, str(entry), "session-start"], cwd=cwd,
                          env=command_env, capture_output=True, text=True, check=False)


def _session_route_file(owner_path: Path, function: str) -> str:
    """The file of the session tool, relative to its folder, that defines ``function``."""
    folder = owner_path.parent
    found = [path.relative_to(folder).as_posix()
             for path in [owner_path, *sorted((folder / "_session").glob("*.py"))]
             if f"\ndef {function}(" in path.read_text(encoding="utf-8")]
    assert len(found) == 1, f"{function} is defined in {found}"
    return found[0]


def _session_route_delivery(base: Path, owner: str, relname: str, source: bytes) -> Path:
    """A whole session tool in a known place, with one file replaced by ``source``."""
    tools = install_session(base / "project", lib=(CAIRN_ROOT / owner).parent)
    (tools / relname).write_bytes(source)
    return tools / "session.py"


def _session_route_call(entry: Path, repo: Path, git: str, expected_history: str) -> None:
    result = _session_route_command(entry, repo, git)
    assert result.returncode == 0, result.stderr
    assert expected_history in result.stdout
    assert "clean working tree" in result.stdout.lower()


def _session_route_exercise(tmp_path: Path, owner: str, route: str,
                            function: str, method: str, args: tuple[str, ...] | None,
                            expected: str, *, unsafe: bool = False) -> None:
    git = shutil.which("git")
    assert git and Path(git).is_absolute()
    owner_path = CAIRN_ROOT / owner
    relname = _session_route_file(owner_path, function)
    source = (owner_path.parent / relname).read_bytes()
    actual_repo = tmp_path / "project"
    handoff, _gitdir = _session_route_repo(actual_repo, git)
    if route == "history":
        args = ("log", f"{handoff}..HEAD", "--format=%h %an  %s")
    assert args is not None
    clean_entry = _session_route_delivery(tmp_path / "clean", owner, relname, source)
    _session_route_call(clean_entry, actual_repo, git, "no commits in range")

    safe_source = _session_route_source(source, route, function, method, unsafe=False)
    hostile_entry = _session_route_delivery(tmp_path / "hostile", owner, relname, safe_source)
    hostile_bin = actual_repo / ".fixture-bin"
    hostile_bin.mkdir()
    marker = tmp_path / "decoy-git-ran"
    wrapper = hostile_bin / "git"
    if os.name == "nt":
        # A Windows program is found by an `.exe` name, so the stand-in is a
        # small compiled program that records the call and runs the real Git.
        place_program(wrapper, (
            f"#!{sys.executable}\nimport subprocess, sys\n"
            f"open({str(marker)!r}, 'a').write('ran\\n')\n"
            f"raise SystemExit(subprocess.call([{git!r}] + sys.argv[1:]))\n"))
    else:
        wrapper.write_text("#!/bin/sh\n" + f"echo ran > {shlex.quote(str(marker))}\n"
                           + f"exec {shlex.quote(git)} \"$@\"\n", encoding="utf-8")
        wrapper.chmod(0o755)
    trigger = tmp_path / "selected-route-reached"
    env = {
        "CAIRN_TEST_SESSION_ROUTE": route,
        "CAIRN_TEST_SESSION_ARGS": json.dumps(args),
        "CAIRN_TEST_SESSION_TRIGGER": str(trigger),
        "CAIRN_TEST_SESSION_HOSTILE_PATH": str(hostile_bin),
    }
    safe = _session_route_command(hostile_entry, actual_repo, git, env=env)
    assert trigger.exists(), f"{owner}:{route} selected call was not reached"
    assert not marker.exists(), f"safe {owner}:{route} invoked hostile Git"
    assert safe.returncode != 0 and expected in safe.stderr, safe.stderr

    unsafe_source = _session_route_source(source, route, function, method, unsafe=True)
    unsafe_entry = _session_route_delivery(tmp_path / "unsafe", owner, relname, unsafe_source)
    trigger.unlink()
    unsafe_env = dict(env, CAIRN_TEST_SESSION_UNSAFE="1")
    bypass = _session_route_command(unsafe_entry, actual_repo, git, env=unsafe_env)
    assert trigger.exists(), f"unsafe {owner}:{route} selected call was not reached"
    assert marker.exists(), f"unsafe {owner}:{route} failed to execute hostile Git"
    assert bypass.returncode == 0, bypass.stderr


@pytest.mark.parametrize(
    "owner,route,function,method,args,expected",
    _SESSION_ROUTE_CASES,
    # The native policy binds these identities across the move into dev/tools.
    ids=[f"{owner.removeprefix('dev/').replace('/', '-')}-{route}"
         for owner, route, *_ in _SESSION_ROUTE_CASES],
)
@pytest.mark.native(
    "posix",
    variants=(
        "templates-skills-_lib-session.py-binding-gitdir",
        "templates-skills-_lib-session.py-binding-root",
        "templates-skills-_lib-session.py-binding-version",
        "templates-skills-_lib-session.py-history",
        "templates-skills-_lib-session.py-repo-root",
        "templates-skills-_lib-session.py-status",
        "templates-skills-_lib-session.py-tracked-interpreter",
        "tools-session.py-binding-gitdir",
        "tools-session.py-binding-root",
        "tools-session.py-binding-version",
        "tools-session.py-history",
        "tools-session.py-repo-root",
        "tools-session.py-status",
        "tools-session.py-tracked-interpreter",
    ),
)
def test_session_start_git_routes_refuse_hostile_path_and_tripwire_bypass(
        tmp_path: Path, owner: str, route: str, function: str, method: str,
        args: tuple[str, ...] | None, expected: str) -> None:
    _session_route_exercise(tmp_path, owner, route, function, method, args, expected)
