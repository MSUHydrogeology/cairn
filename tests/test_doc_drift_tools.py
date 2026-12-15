"""Tests for the doc-drift-prevention tooling (Cairn v0.2 foldback).

The ``doc-drift-prevention`` module supplies the links and snippets checks
under ``prose.py``. The separate ``claim-check`` module supplies claims.

Guards:
- templates/modules/team-gated/prose.py
- dev/tools/prose.py
- dev/tools/_prose/tracked.py
- dev/release/report_boundary.py::main
- templates/modules/team-gated/_prose/links.py
- templates/modules/team-gated/_prose/snippets.py
- dev/tools/_prose/links.py
- dev/tools/_prose/snippets.py
- dev/tools/_git_read/reads.py
- install._scaffold.config._MODULE_MAPPINGS
- templates/modules/team-gated/_prose/markdown.py
- templates/modules/team-gated/_prose/markdown.py::file_anchors
- templates/modules/team-gated/_prose/markdown.py::github_slug
- templates/modules/team-gated/_prose/markdown.py::targets
- templates/modules/team-gated/_prose/links.py::filter_sources
- templates/modules/team-gated/_prose/links.py::release_boundary
- templates.skills._lib._bounded.files.windows.WindowsAPI.admit_root
- templates.skills._lib._bounded.files.windows.WindowsAPI.open_child
- templates.skills._lib._bounded.files.windows.WindowsAPI.read

Whole-file guard reasons:
templates/modules/team-gated/prose.py — program
dev/tools/prose.py — program
dev/tools/_prose/tracked.py — program
templates/modules/team-gated/_prose/links.py — program
templates/modules/team-gated/_prose/markdown.py — copy
templates/modules/team-gated/_prose/snippets.py — program
dev/tools/_prose/links.py — program
dev/tools/_prose/snippets.py — program
dev/tools/_git_read/reads.py — copy

Covered:

* **install-path** -- both scripts land verbatim in ``dev/tools/`` under the
  module (1:many); the ``_MODULE_MAPPINGS`` entry is right.
* **link_check behavioral fixtures** -- relative file links,
  same-file / cross-file anchors, missing file, missing anchor, and the
  external-link default (ignored unless opted in).
* **sync_doc_snippets behavioral fixtures** -- clean check,
  drifted check (exit 1), ``--sync`` rewrites only the doc (not the
  source), and the path-safety contract (``..`` / absolute rejected,
  missing region a crisp error).
"""

from __future__ import annotations

import http.server
import json
import runpy
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_TEAM_GATED = TEMPLATES_ROOT / "modules" / "team-gated"

sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import _MODULE_MAPPINGS, main  # noqa: E402
from tests._windows_programs import make_symlink

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


_load_command = runpy.run_path(str(_TEAM_GATED / "prose.py"))["load_command"]
link_check = _load_command("links")
snippets = _load_command("snippets")


def _scaffold(target: Path, modules: list[str]) -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: DriftTest\ntest_command: pytest\nmodules:\n"
        + "".join(f"  - {m}\n" for m in modules)
    )
    return main(
        ["--config", str(cfg), "--target", str(target),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    )


def _commit_tree(root: Path) -> None:
    git = shutil.which("git")
    assert git is not None
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_")}
    env.update({
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    })
    subprocess.run([git, "-C", str(root), "init", "-q"], env=env, check=True)
    subprocess.run([git, "-C", str(root), "add", "-A"], env=env, check=True)
    subprocess.run([git, "-C", str(root), "commit", "-qm", "fixtures"],
                   env=env, check=True)


_BOUND_CALLERS = (
    "dev/tools/_prose/links.py",
    "templates/modules/team-gated/_prose/links.py",
    "dev/tools/_prose/snippets.py",
    "templates/modules/team-gated/_prose/snippets.py",
)


def _literal_wildcard_helper(helper_bytes: bytes) -> bytes:
    source = helper_bytes.decode("utf-8")
    old = 'result = [snapshot.resolved, "--no-pager", "-C", target, *overrides]'
    new = ('result = [snapshot.resolved, "--literal-pathspecs", "--no-pager", '
           '"-C", target, *overrides]')
    source, count = source.replace(old, new), source.count(old)
    assert count == 1, "the blanket-literal argv mutation must have one target"
    return source.encode("utf-8")


def _mutate_markdown_discovery(caller: Path) -> None:
    source = caller.read_text(encoding="utf-8")
    old = '("ls-files", "-z", "--cached", "--stage")'
    new = '("ls-files", "-z", "--cached", "--stage", "*.md")'
    source, count = source.replace(old, new), source.count(old)
    assert count == 1, "the tracked-Markdown mutation must have one target"
    caller.write_text(source, encoding="utf-8")


def _bound_cli_tree(base: Path, rel: str, helper_bytes: bytes, *,
                    literal_wildcard: bool = False) -> tuple[Path, Path]:
    """Make one delivery-shaped copy and plant a positively observable helper."""
    delivery = base / "delivery"
    folder, _, component = rel.partition("/_prose/")
    tools = delivery / folder
    package = tools / "_prose"
    package.mkdir(parents=True)
    caller = tools / "prose.py"
    shutil.copyfile(CAIRN_ROOT / folder / "prose.py", caller)
    members = ["__init__.py", "tracked.py", component]
    if component == "links.py":
        members.append("markdown.py")
    for member in members:
        shutil.copyfile(CAIRN_ROOT / folder / "_prose" / member, package / member)
    if rel.startswith("templates/modules/team-gated/"):
        lib_rel = Path("templates") / "skills" / "_lib"
    elif rel.startswith("dev/tools/"):
        lib_rel = Path("dev") / "tools"
    else:
        lib_rel = Path("tools")
    source = CAIRN_ROOT / (lib_rel if lib_rel.parts[0] != "tools" else Path("dev") / "tools")
    lib = delivery / lib_rel
    for package in ("_bounded", "_session", "_git_read"):
        shutil.copytree(source / package, lib / package,
                        ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    helper = lib / "_git_read" / "__init__.py"
    helper.write_bytes(helper_bytes)
    if literal_wildcard:
        reads = lib / "_git_read" / "reads.py"
        reads.write_bytes(_literal_wildcard_helper(reads.read_bytes()))
    (delivery / "AGENTS.md").write_text("# agents\n", encoding="utf-8")
    shared = delivery / "templates" / "skills" / "_lib"
    shared.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(CAIRN_ROOT / "templates" / "skills" / "_lib" / "tool_startup.py", shared / "tool_startup.py")
    if rel.startswith("dev/tools/"):
        shutil.copyfile(CAIRN_ROOT / "dev" / "tools" / "tool_startup.py", caller.parent / "tool_startup.py")
    if literal_wildcard:
        _mutate_markdown_discovery(caller.with_name("_prose") / "tracked.py")
    return caller, helper


def _run_bound_cli(caller: Path, command: str, cwd: Path, marker: Path, *, cached=False):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") and key != "PYTHONPATH"}
    env["CAIRN_TEST_HELPER_MARKER"] = str(marker)
    if not cached:
        return subprocess.run(
            [sys.executable, str(caller), command, "--help"], cwd=cwd, env=env,
            text=True, capture_output=True, timeout=30,
        )
    script = (
        "import runpy,sys,types; "
        "sys.modules['_cairn_verified_git_read']=types.ModuleType('decoy'); "
        f"sys.argv=[{str(caller)!r},{command!r},'--help']; "
        f"runpy.run_path({str(caller)!r},run_name='__main__')"
    )
    return subprocess.run(
        [sys.executable, "-c", script], cwd=cwd, env=env,
        text=True, capture_output=True, timeout=30,
    )


def _marked_helper() -> bytes:
    helper = (CAIRN_ROOT / "dev" / "tools" / "_git_read" / "__init__.py").read_bytes()
    return helper + (
        b"\nimport os as _cairn_test_os\n"
        b"from pathlib import Path as _cairn_test_Path\n"
        b"if 'CAIRN_TEST_HELPER_MARKER' in _cairn_test_os.environ:\n"
        b"    _cairn_test_Path(_cairn_test_os.environ['CAIRN_TEST_HELPER_MARKER'])"
        b".write_text('trusted-helper-ran', encoding='utf-8')\n"
    )


# ---------------------------------------------------------------------------
# Install-path
# ---------------------------------------------------------------------------

class TestInstallPath:


    def test_tools_installed_verbatim(self, tmp_path: Path) -> None:
        assert _scaffold(tmp_path, ["doc-drift-prevention"]) == 0
        for name in ("prose.py", "_prose/__init__.py", "_prose/links.py",
                     "_prose/markdown.py", "_prose/snippets.py", "_prose/tracked.py"):
            installed = tmp_path / "dev" / "tools" / name
            assert installed.is_file(), f"{name} not installed"
            assert installed.read_bytes() == (_TEAM_GATED / name).read_bytes(), (
                f"{name} differs from template -- not verbatim"
            )
        assert (tmp_path / "dev" / "modules"
                / "doc-drift-prevention.md").is_file()


def _installed_prose(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-B", str(root / "dev/tools/prose.py"), *args],
                          cwd=root, text=True, capture_output=True, timeout=30)


@pytest.mark.parametrize("switch", ["--check-external", "--sync"])
def test_combined_check_uses_its_one_file_and_runs_later_checks(tmp_path, local_site, switch):
    assert _scaffold(tmp_path, ["doc-drift-prevention"]) == 0
    (tmp_path / "src.py").write_text(
        "# snippet-start: demo\nnew body\n# snippet-end: demo\n", encoding="utf-8")
    doc = tmp_path / switch
    doc.write_text(f"[local](http://127.0.0.1:{local_site.port}/)\n[bad](missing.md)\n\n"
                   "<!-- snippet: src.py#demo -->\n```python\nstale body\n```\n",
                   encoding="utf-8")
    (tmp_path / "unrelated.md").write_text("[bad](unrelated-missing.md)\n", encoding="utf-8")
    _commit_tree(tmp_path)
    before = doc.read_bytes()

    result = _installed_prose(tmp_path, "check", "--", switch)

    assert result.returncode == 1, result.stdout + result.stderr
    assert any(f"{switch}:2:" in line and "`missing.md`" in line
               for line in result.stderr.splitlines())
    assert any(line.strip().startswith(f"{switch}: 1 ")
               for line in result.stderr.splitlines())
    assert "unrelated-missing.md" not in result.stdout + result.stderr
    assert local_site.hits == [] and doc.read_bytes() == before


@pytest.mark.parametrize("condition", ["duplicate", "missing-check", "zero-checks"])
def test_combined_check_reports_an_incomplete_selection(tmp_path, condition):
    assert _scaffold(tmp_path, ["doc-drift-prevention"]) == 0
    lock = tmp_path / "dev/.cairn/cairn-lock.yml"
    (tmp_path / "clean.md").write_text("[missing](planted-missing.md)\n", encoding="utf-8")
    if condition == "duplicate":
        lock.write_text('{"modules": [], "modules": ["doc-drift-prevention"], "tokens": {}}',
                        encoding="utf-8")
    elif condition == "missing-check":
        (tmp_path / "dev/tools/_prose/snippets.py").unlink()
    else:
        lock.write_text(json.dumps({"modules": [], "tokens": {}}), encoding="utf-8")

    result = _installed_prose(tmp_path, "check", "clean.md")

    assert result.returncode == 2, result.stdout + result.stderr
    linked_issue = any("clean.md:1:" in line and "planted-missing.md" in line
                       for line in result.stderr.splitlines())
    if condition == "missing-check":
        assert linked_issue
        assert "snippets.py" in result.stderr
    else:
        assert not linked_issue
        assert "planted-missing.md" not in result.stdout


def test_prose_binds_only_checked_command_sources(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    assert _scaffold(project, ["doc-drift-prevention"]) == 0
    package = project / "dev/tools/_prose"
    marker = tmp_path / "unexpected-source-ran"
    planted = f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
    (package / "snippets.py").write_text(planted, encoding="utf-8")
    parser = package / "markdown.py"
    original = parser.read_bytes()
    parser.unlink()
    outside = tmp_path / "redirected-parser.py"
    outside.write_text(planted, encoding="utf-8")
    make_symlink(parser, outside)

    refused = _installed_prose(project, "links", "--help")
    assert refused.returncode == 2 and "markdown.py" in refused.stderr
    assert not marker.exists()

    parser.unlink()
    parser.write_bytes(original)
    allowed = _installed_prose(project, "links", "--help")
    assert allowed.returncode == 0, allowed.stdout + allowed.stderr
    assert not marker.exists()


class TestGitReadPhysicalBindings:
    @pytest.mark.parametrize("rel", _BOUND_CALLERS)
    def test_real_cli_loads_its_helper_by_file_path_before_help(
            self, rel: str, tmp_path: Path) -> None:
        caller, _helper = _bound_cli_tree(tmp_path, rel, _marked_helper())
        cwd = tmp_path / "outside-cwd"
        cwd.mkdir()
        decoy = cwd / "tools" / "_git_read" / "__init__.py"
        decoy.parent.mkdir(parents=True)
        decoy.write_text(
            "from pathlib import Path\n"
            f"Path({str(tmp_path / 'cwd-marker')!r}).write_text('decoy')\n",
            encoding="utf-8",
        )
        marker = tmp_path / "helper-marker"
        result = _run_bound_cli(caller, Path(rel).stem, cwd, marker)
        assert result.returncode == 0, result.stderr
        assert marker.read_text(encoding="utf-8") == "trusted-helper-ran"
        assert not (tmp_path / "cwd-marker").exists()

    @pytest.mark.parametrize("rel", _BOUND_CALLERS)
    @pytest.mark.parametrize("mutation", ("missing", "cached-module"))
    def test_each_delivery_member_refuses_a_missing_helper_and_ignores_the_cache(
            self, rel: str, mutation: str, tmp_path: Path) -> None:
        caller, helper = _bound_cli_tree(tmp_path, rel, _marked_helper())
        marker = tmp_path / "helper-marker"
        outside = tmp_path / "outside"
        outside.mkdir()
        if mutation == "missing":
            helper.unlink()
        cwd = outside / "cwd"
        cwd.mkdir()
        cwd_decoy = cwd / "tools" / "_git_read" / "__init__.py"
        cwd_decoy.parent.mkdir(parents=True)
        cwd_decoy.write_text(
            "from pathlib import Path\n"
            f"Path({str(tmp_path / 'cwd-marker')!r}).write_text('decoy')\n",
            encoding="utf-8",
        )
        result = _run_bound_cli(
            caller, Path(rel).stem, cwd, marker, cached=(mutation == "cached-module"),
        )
        if mutation == "missing":
            assert result.returncode != 0, result.stdout
            assert "git-read-binding-failed" in result.stderr, result.stderr
            assert not marker.exists()
        else:
            assert result.returncode == 0, result.stderr
            assert marker.read_text(encoding="utf-8") == "trusted-helper-ran"
        assert not (tmp_path / "cwd-marker").exists()


def _markdown_discovery_tree(base: Path, *, literal_decoy: bool) -> Path:
    root = base / "repo"
    root.mkdir(parents=True)
    (root / "src.py").write_text(
        "# snippet-start: demo\nnew body\n# snippet-end: demo\n",
        encoding="utf-8",
    )
    (root / "broken.md").write_text(
        "# Broken\n\n[missing](missing.md)\n\n"
        "<!-- snippet: src.py#demo -->\n```python\nstale body\n```\n",
        encoding="utf-8",
    )
    if literal_decoy:
        (root / "*.md").write_text("# Clean literal filename\n", encoding="utf-8")
    _commit_tree(root)
    return root


def _discovery_cli_env(base: Path) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items()
           if not key.startswith("GIT_") and key != "PYTHONPATH"}
    env.update({
        "GIT_LITERAL_PATHSPECS": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "CAIRN_TEST_HELPER_MARKER": str(base / "helper-marker"),
    })
    return env


def _run_discovery_cli(base: Path, rel: str, root: Path, *,
                       literal_wildcard: bool = False, args: list[str] | None = None,
                       env_overrides: dict[str, str] | None = None):
    caller, _helper = _bound_cli_tree(
        base, rel, _marked_helper(), literal_wildcard=literal_wildcard,
    )
    cwd = base / "outside-cwd"
    cwd.mkdir(parents=True)
    env = _discovery_cli_env(base)
    if env_overrides:
        env.update(env_overrides)
    if args is None:
        args = (["--root", str(root)] if rel.endswith("links.py") else
                ["--root", str(root), "--check"])
    result = subprocess.run(
        [sys.executable, str(caller), Path(rel).stem, *args], cwd=cwd, env=env,
        text=True, capture_output=True, timeout=30,
    )
    return result, caller


def _hostile_git_path(base: Path) -> tuple[Path, Path]:
    """Return a PATH prefix whose git records execution before delegation."""
    if os.name == "nt":
        pytest.skip("hostile PATH marker uses a POSIX executable wrapper")
    real_git = shutil.which("git")
    assert real_git is not None and Path(real_git).is_absolute()
    directory = base / "hostile-bin"
    directory.mkdir(parents=True)
    marker = base / "hostile-git-ran"
    wrapper = directory / "git"
    wrapper.write_text(
        "#!/bin/sh\n"
        f"printf called >> {str(marker)!r}\n"
        f"exec {str(Path(real_git).resolve())!r} \"$@\"\n",
        encoding="utf-8",
    )
    wrapper.chmod(0o755)
    return directory, marker


def _mutate_owner_to_path_git(caller: Path) -> None:
    source = caller.read_text(encoding="utf-8")
    source, import_count = source.replace(
        "import os\n", "import os\nimport subprocess\nimport types\n", 1,
    ), source.count("import os\n")
    assert import_count == 1, "the isolated route mutant needs subprocess"
    old = ('    result = _GIT_READ.run_git(\n'
           '        str(root), ("ls-files", "-z", "--cached", "--stage"))')
    new = ('    raw = subprocess.run(\n'
           '        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--stage"],\n'
           '        capture_output=True, check=False,\n'
           '    )\n'
           '    result = types.SimpleNamespace(\n'
           '        state="completed", returncode=raw.returncode,\n'
           '        stdout=raw.stdout, stderr=raw.stderr,\n'
           '    )')
    source, count = source.replace(old, new), source.count(old)
    assert count == 1, "the selected physical owner's index route must mutate once"
    caller.write_text(source, encoding="utf-8")


def _assert_discovery_finding(result: subprocess.CompletedProcess[str], kind: str) -> None:
    assert result.returncode == 1
    if kind == "link":
        assert any("broken.md:3:" in line and "`missing.md`" in line
                   for line in result.stderr.splitlines())
    else:
        assert any(line.strip().startswith("broken.md: 1 ")
                   for line in result.stderr.splitlines())


@pytest.mark.skipif(os.name == "nt", reason="hostile PATH marker uses a POSIX wrapper")
@pytest.mark.parametrize("rel", _BOUND_CALLERS)
@pytest.mark.native(
    "posix",
    variants=(
        "dev/tools/_prose/links.py",
        "dev/tools/_prose/snippets.py",
        "templates/modules/team-gated/_prose/links.py",
        "templates/modules/team-gated/_prose/snippets.py",
    ),
)
def test_each_markdown_owner_refuses_hostile_git_and_catches_path_route_mutant(
    tmp_path: Path, rel: str,
) -> None:
    """Each physical CLI owner binds Git for tracked Markdown discovery."""
    root = _markdown_discovery_tree(tmp_path / "fixture", literal_decoy=False)
    hostile_bin, marker = _hostile_git_path(root)
    hostile_env = {
        "PATH": str(hostile_bin) + os.pathsep + os.environ.get("PATH", ""),
    }
    kind = "link" if rel.endswith("links.py") else "snippet"

    clean, _ = _run_discovery_cli(tmp_path / "clean", rel, root)
    _assert_discovery_finding(clean, kind)

    safe, _ = _run_discovery_cli(
        tmp_path / "safe-hostile", rel, root, env_overrides=hostile_env,
    )
    assert safe.returncode != 0, safe.stdout + safe.stderr
    assert "broken.md:" not in safe.stderr and "missing.md" not in safe.stderr
    assert not marker.exists(), "safe discovery executed hostile PATH Git"

    _, caller = _run_discovery_cli(tmp_path / "mutant", rel, root)
    _mutate_owner_to_path_git(caller.with_name("_prose") / "tracked.py")
    mutant_env = _discovery_cli_env(tmp_path / "mutant")
    mutant_env["PATH"] = hostile_env["PATH"]
    mutant = subprocess.run(
        [sys.executable, str(caller), Path(rel).stem, "--root", str(root)]
        + ([] if kind == "link" else ["--check"]),
        cwd=tmp_path / "mutant" / "outside-cwd", env=mutant_env,
        text=True, capture_output=True, timeout=30,
    )
    assert marker.exists(), "unsafe PATH route did not execute hostile Git"
    _assert_discovery_finding(mutant, kind)


@pytest.mark.parametrize(
    "kind,rel",
    [("link", "dev/tools/_prose/links.py"),
     ("snippet", "dev/tools/_prose/snippets.py")],
)
def test_real_discovery_cli_finds_planted_issue_without_decoy(
    tmp_path: Path, kind: str, rel: str,
) -> None:
    root = _markdown_discovery_tree(tmp_path, literal_decoy=False)
    result, caller = _run_discovery_cli(tmp_path / "candidate", rel, root)
    _assert_discovery_finding(result, kind)
    if kind == "link":
        assert "across 1 file(s)" in result.stderr
    else:
        assert "1 snippet(s) drifted" in result.stderr
        synced = subprocess.run(
            [sys.executable, str(caller), "snippets", "--root", str(root), "--sync",
             str(root / "broken.md")],
            env=_discovery_cli_env(tmp_path / "candidate"),
            text=True, capture_output=True, timeout=30,
        )
        assert synced.returncode == 0, synced.stderr
        clean = subprocess.run(
            [sys.executable, str(caller), "snippets", "--root", str(root), "--check"],
            env=_discovery_cli_env(tmp_path / "candidate"),
            text=True, capture_output=True, timeout=30,
        )
        assert clean.returncode == 0 and "1 doc(s) scanned" in clean.stdout


@pytest.mark.skipif(
    os.name == "nt",
    reason="literal '*.md' filename is unavailable on Windows; this decoy case is POSIX-specific",
)
@pytest.mark.parametrize(
    "kind,rel",
    [("link", "dev/tools/_prose/links.py"),
     ("snippet", "dev/tools/_prose/snippets.py")],
)
@pytest.mark.native(
    "posix",
    variants=(
        "link-dev/tools/_prose/links.py",
        "snippet-dev/tools/_prose/snippets.py",
    ),
)
def test_real_discovery_cli_keeps_broken_file_with_decoy_and_catches_literal_mutant(
    tmp_path: Path, kind: str, rel: str,
) -> None:
    root = _markdown_discovery_tree(tmp_path, literal_decoy=True)
    candidate, caller = _run_discovery_cli(tmp_path / "candidate", rel, root)
    _assert_discovery_finding(candidate, kind)
    if kind == "link":
        assert "across 2 file(s)" in candidate.stderr
    else:
        assert "1 snippet(s) drifted" in candidate.stderr

    mutant, _mutant_caller = _run_discovery_cli(
        tmp_path / "mutant", rel, root, literal_wildcard=True,
    )
    with pytest.raises(AssertionError):
        _assert_discovery_finding(mutant, kind)
    assert mutant.returncode == 0
    assert re.search(r"(?m)^.*:\s*(?:OK\s*--\s*)?1\s", mutant.stdout)
    assert (root / "broken.md").exists() and (root / "*.md").exists()

    if kind == "snippet":
        installed_root = tmp_path / "installed"
        installed_root.mkdir()
        assert _scaffold(installed_root, ["doc-drift-prevention"]) == 0
        installed_snippets = installed_root / "dev/tools/prose.py"
        installed_check = subprocess.run(
            [sys.executable, str(installed_snippets), "snippets", "--root", str(root),
             "--check"],
            cwd=tmp_path, env=_discovery_cli_env(tmp_path / "installed-env"),
            text=True, capture_output=True, timeout=30,
        )
        assert installed_check.returncode == 1, installed_check.stdout + installed_check.stderr
        _assert_discovery_finding(installed_check, "snippet")
        synced = subprocess.run(
            [sys.executable, str(caller), "snippets", "--root", str(root), "--sync",
             str(root / "broken.md")],
            env=_discovery_cli_env(tmp_path / "candidate"),
            text=True, capture_output=True, timeout=30,
        )
        assert synced.returncode == 0, synced.stderr
        clean = subprocess.run(
            [sys.executable, str(caller), "snippets", "--root", str(root), "--check"],
            env=_discovery_cli_env(tmp_path / "candidate"),
            text=True, capture_output=True, timeout=30,
        )
        assert clean.returncode == 0 and re.search(r"(?m)^.*:\s*2\s", clean.stdout)
    else:
        (root / "missing.md").write_text("# Now present\n", encoding="utf-8")
        clean = subprocess.run(
            [sys.executable, str(caller), "links", "--root", str(root)],
            env=_discovery_cli_env(tmp_path / "candidate"),
            text=True, capture_output=True, timeout=30,
        )
        assert clean.returncode == 0 and re.search(r"(?m)^.*:\s*(?:OK\s*--\s*)?2\s", clean.stdout)


# ---------------------------------------------------------------------------
# link_check behavioral fixtures
# ---------------------------------------------------------------------------

class TestFilterSources:
    """Archive / ephemeral SOURCE exclusion -- parity with modflow_tools'
    verify_doc_links (the reference deployment).  Filters sources only:
    a live doc linking TO an archived file is still validated."""

    def _paths(self, root: Path) -> list[Path]:
        return [
            root / "AGENTS.md",
            root / "docs" / "guide.md",
            root / "docs" / "archive" / "old.md",          # docs/ stays gated
            root / "dev" / "proposals" / "live.md",
            root / "dev" / "proposals" / "archive" / "old.md",
            root / "dev" / "plans" / "archive" / "prog" / "deep.md",  # nested
            root / "dev" / "reflections" / "2026-05-29-x.md",
        ]

    def test_excludes_dev_archive_and_reflections(self, tmp_path: Path) -> None:
        kept = link_check.filter_sources(self._paths(tmp_path), tmp_path)
        rel = sorted(p.relative_to(tmp_path).as_posix() for p in kept)
        # docs/archive/ is KEPT: the rule is anchored to dev/ as the first
        # segment so docs/ stays fully link-gated.
        assert rel == sorted([
            "AGENTS.md",
            "docs/guide.md",
            "docs/archive/old.md",
            "dev/proposals/live.md",
        ]), rel

    def test_include_archives_returns_all(self, tmp_path: Path) -> None:
        allp = self._paths(tmp_path)
        assert link_check.filter_sources(
            allp, tmp_path, include_archives=True) == allp

    def test_link_to_archived_file_still_validated(self, tmp_path: Path) -> None:
        """Excluding archive sources does not stop a live doc's link to an
        archived file from being checked (SOURCES-only semantics)."""
        (tmp_path / "dev" / "archive").mkdir(parents=True)
        (tmp_path / "live.md").write_text(
            "# Live\n\n[gone](dev/archive/missing.md)\n")
        res = link_check.check_tree(tmp_path, [tmp_path / "live.md"])
        assert any(f.kind == "link" for f in res.flags), (
            "a broken link into dev/archive/ should still flag")


class TestLinkCheck:
    def _tree(self, root: Path) -> None:
        (root / "b.md").write_text("# B\n\n## target\n\nbody\n")
        (root / "a.md").write_text(
            "# A\n\n"
            "## A heading\n\n"
            "[rel](b.md)\n\n"             # ok: relative file
            "[self](#a-heading)\n\n"      # ok: same-file anchor
            "[cross](b.md#target)\n\n"    # ok: cross-file anchor
            "[ext](https://example.com)\n\n"  # external: ignored by default
            "[missing](nope.md)\n\n"      # broken: file
            "[badanchor](#no-such)\n"     # broken: anchor
        )

    def test_resolves_and_flags(self, tmp_path: Path) -> None:
        self._tree(tmp_path)
        res = link_check.check_tree(
            tmp_path, [tmp_path / "a.md", tmp_path / "b.md"])
        kinds = sorted(f.kind for f in res.flags)
        assert kinds == ["anchor", "link"], (
            f"expected exactly one broken link + one broken anchor, got "
            f"{[(f.kind, f.message) for f in res.flags]}"
        )
        assert res.external_links == 1, "external link should be counted"

    def test_main_exit_code(self, tmp_path: Path) -> None:
        self._tree(tmp_path)
        rc = link_check.main(
            ["--root", str(tmp_path),
             str(tmp_path / "a.md"), str(tmp_path / "b.md")])
        assert rc == 1
        # A clean tree exits 0.
        (tmp_path / "a.md").write_text("# A\n\n## A heading\n\n[ok](#a-heading)\n")
        rc = link_check.main(["--root", str(tmp_path), str(tmp_path / "a.md")])
        assert rc == 0

    def test_external_default_ignored(self, tmp_path: Path) -> None:
        (tmp_path / "x.md").write_text("# X\n\n[e](https://nope.invalid)\n")
        res = link_check.check_tree(tmp_path, [tmp_path / "x.md"])
        assert res.flags == [], "external link must not be probed by default"
        assert res.external_links == 1

    def test_escaping_relative_link_flagged(self, tmp_path: Path) -> None:
        """A relative link to a real file *outside* the repo root is a flag,
        not a silent pass (Codex code-review finding 1)."""
        root = tmp_path / "repo"
        root.mkdir()
        (tmp_path / "outside.md").write_text("# Outside\n")  # exists, outside
        doc = root / "doc.md"
        doc.write_text("# Doc\n\n[escape](../outside.md)\n")
        res = link_check.check_tree(root, [doc])
        assert [f.kind for f in res.flags] == ["link"], (
            "escaping relative link should be flagged, got "
            f"{[(f.kind, f.message) for f in res.flags]}"
        )
        finding, = res.flags
        assert finding.file == doc and finding.line == 3
        assert "../outside.md" in finding.message

    def test_absent_optional_scanner_settings_print_nothing(
            self, tmp_path: Path, capsys) -> None:
        """The scanner settings file is optional: a tree without it gets no
        diagnostic on stderr from check_tree."""
        (tmp_path / "x.md").write_text("# X\n\n[ok](#x)\n")
        res = link_check.check_tree(tmp_path, [tmp_path / "x.md"])
        assert res.flags == []
        assert capsys.readouterr().err == ""

    def test_present_invalid_scanner_settings_still_print(
            self, tmp_path: Path, capsys) -> None:
        config = tmp_path / "dev" / ".cairn" / "scanner-check-allow.json"
        config.parent.mkdir(parents=True)
        config.write_text("not json", encoding="utf-8")
        (tmp_path / "x.md").write_text("# X\n\n[ok](#x)\n")
        link_check.check_tree(tmp_path, [tmp_path / "x.md"])
        assert "scanner-check-allow.json" in capsys.readouterr().err



# ---------------------------------------------------------------------------
# Fold 4: link_check explicit-anchor {#custom-id} regression
# ---------------------------------------------------------------------------

class TestExplicitAnchor:
    """Regression tests for the {#custom-id} anchor attribute fix.

    A heading ``### T {#t}`` previously slugged to ``t-t`` (the braces
    content fed into github_slug), so a link to ``#t`` silently resolved
    to nothing.  The fix registers the literal id (``t``) and the auto-slug
    of the heading text without the attribute (``t`` again in this case, or
    a distinct slug for longer headings).

    The regression test must cover
    leading/trailing whitespace in the attribute and the no-match / garbage
    cases.
    """

    def test_explicit_anchor_registered(self) -> None:
        """The literal id from {#custom-id} is in the anchor set."""
        text = "# Top\n\n## Section {#my-anchor}\n"
        anchors = link_check.markdown.file_anchors(text)
        assert "my-anchor" in anchors, f"expected 'my-anchor' in {anchors}"

    def test_auto_slug_without_attr_also_registered(self) -> None:
        """The auto-slug of the heading text WITHOUT the {#...} attr is also
        registered so both reference forms resolve."""
        text = "# Top\n\n## Section {#custom}\n"
        anchors = link_check.markdown.file_anchors(text)
        # 'section' is the slug of 'Section' (without the attr)
        assert "section" in anchors, f"auto-slug 'section' missing from {anchors}"
        assert "custom" in anchors, f"explicit id 'custom' missing from {anchors}"

    def test_no_double_slug_bug(self) -> None:
        """### T {#t} must NOT produce the doubled 't-t' slug."""
        text = "### T {#t}\n"
        anchors = link_check.markdown.file_anchors(text)
        assert "t-t" not in anchors, f"double-slug 't-t' must not appear in {anchors}"
        assert "t" in anchors, f"explicit id 't' must appear in {anchors}"

    def test_link_to_explicit_anchor_resolves(self, tmp_path: Path) -> None:
        """An intra-doc link to an explicit anchor must not be flagged."""
        (tmp_path / "doc.md").write_text(
            "# Doc\n\n"
            "## Reference {#ref-anchor}\n\n"
            "[see ref](#ref-anchor)\n"
        )
        res = link_check.check_tree(tmp_path, [tmp_path / "doc.md"])
        assert res.flags == [], (
            f"link to explicit anchor should resolve cleanly, got: "
            f"{[(f.kind, f.message) for f in res.flags]}"
        )

    def test_leading_trailing_whitespace_in_attr(self) -> None:
        """The {# id } form with spaces inside the braces is handled --
        the id is stripped and registered as 'id', not ' id '."""
        text = "## Title {#  spaced-id  }\n"
        anchors = link_check.markdown.file_anchors(text)
        assert "spaced-id" in anchors, (
            f"id with surrounding spaces should be stripped; anchors={anchors}"
        )
        assert "spaced-id" == "spaced-id"  # sanity

    def test_whitespace_before_brace(self) -> None:
        """The pattern handles extra spaces between heading text and '{'."""
        text = "## Title   {#whitespace-before}\n"
        anchors = link_check.markdown.file_anchors(text)
        assert "whitespace-before" in anchors, (
            f"whitespace before brace should be handled; anchors={anchors}"
        )

    def test_no_attr_unchanged(self) -> None:
        """A heading without {#...} still produces the normal github slug."""
        text = "## Normal Heading\n"
        anchors = link_check.markdown.file_anchors(text)
        assert "normal-heading" in anchors, (
            f"standard slug should still work; anchors={anchors}"
        )

    def test_garbage_brace_not_matched(self) -> None:
        """Braces that don't match the {#id} pattern are not treated as
        explicit anchors -- e.g. ``## Title {not-an-id}`` or empty ``{#}``."""
        # No leading '#' inside braces -> not an explicit anchor
        text_no_hash = "## Title {not-an-id}\n"
        anchors_no_hash = link_check.markdown.file_anchors(text_no_hash)
        # Should slug normally (no explicit anchor extracted)
        assert "title-not-an-id" in anchors_no_hash or "title" in anchors_no_hash, (
            f"garbage brace should not strip content; got {anchors_no_hash}"
        )

    def test_empty_explicit_id_skipped(self) -> None:
        """An empty {#} attribute contributes no anchor (empty id skipped)."""
        text = "## Title {#}\n"
        anchors = link_check.markdown.file_anchors(text)
        # The empty id must not be registered; the auto-slug of 'Title' should be
        assert "" not in anchors, f"empty string must not be in anchors: {anchors}"


# ---------------------------------------------------------------------------
# sync_doc_snippets behavioral fixtures
# ---------------------------------------------------------------------------

class TestSnippetSync:
    def _source(self, root: Path) -> None:
        (root / "src.py").write_text(
            "x = 1\n"
            "# snippet-start: demo\n"
            "model = Model(config)\n"
            "model.build()\n"
            "# snippet-end: demo\n"
            "y = 2\n"
        )

    def _doc(self, body: str) -> str:
        return (
            "# Doc\n\n"
            "<!-- snippet: src.py#demo -->\n"
            "```python\n"
            f"{body}"
            "```\n"
        )

    def test_clean_check_passes(self, tmp_path: Path) -> None:
        self._source(tmp_path)
        (tmp_path / "d.md").write_text(
            self._doc("model = Model(config)\nmodel.build()\n"))
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(tmp_path / "d.md")]) == 0

    def test_drift_detected_and_synced(self, tmp_path: Path) -> None:
        self._source(tmp_path)
        doc = tmp_path / "d.md"
        doc.write_text(self._doc("model = Model(config)  # stale\n"))
        src_before = (tmp_path / "src.py").read_bytes()
        # --check flags the drift.
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 1
        # --sync rewrites the doc, then --check is clean.
        assert snippets.main(
            ["--root", str(tmp_path), "--sync", str(doc)]) == 0
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 0
        assert "model.build()" in doc.read_text()
        assert "# stale" not in doc.read_text()
        # The source is never rewritten.
        assert (tmp_path / "src.py").read_bytes() == src_before


    def test_escaping_source_rejected(self, tmp_path: Path) -> None:
        doc = tmp_path / "d.md"
        doc.write_text(
            "# Doc\n\n<!-- snippet: ../evil.py#demo -->\n```\nx\n```\n")
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 1
        # Absolute paths are refused too.
        doc.write_text(
            "# Doc\n\n<!-- snippet: /etc/passwd#demo -->\n```\nx\n```\n")
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 1

    def test_missing_region_is_crisp_error(self, tmp_path: Path) -> None:
        self._source(tmp_path)
        doc = tmp_path / "d.md"
        doc.write_text(
            "# Doc\n\n<!-- snippet: src.py#absent -->\n```\nx\n```\n")
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 1

    def test_outside_doc_rejected(self, tmp_path: Path) -> None:
        """--sync must refuse a directive-bearing doc outside the repo root,
        without rewriting it (Codex code-review finding 2)."""
        root = tmp_path / "repo"
        root.mkdir()
        (root / "src.py").write_text(
            "# snippet-start: demo\nnew\n# snippet-end: demo\n")
        doc = tmp_path / "outside.md"
        before = ("<!-- snippet: src.py#demo -->\n~~~\nold\n~~~\n")
        doc.write_text(before)
        rc = snippets.main(["--root", str(root), "--sync", str(doc)])
        assert rc == 1, "an outside doc must be refused"
        assert doc.read_text() == before, "the outside doc must not be rewritten"

    def test_longer_fence_wraps_shorter(self, tmp_path: Path) -> None:
        """A 4-fence block that contains a shorter same-char fence in its
        body is one block, not closed early (Codex code-review finding 3)."""
        (tmp_path / "src.py").write_text(
            "# snippet-start: fenced\na\n~~~\nb\n# snippet-end: fenced\n")
        doc = tmp_path / "d.md"
        # 4-tilde fences wrapping a body that contains a 3-tilde literal.
        doc.write_text(
            "# Doc\n\n<!-- snippet: src.py#fenced -->\n"
            "~~~~\na\n~~~\nb\n~~~~\n")
        # The body equals the region, so a correct parser sees no drift.
        assert snippets.main(
            ["--root", str(tmp_path), "--check", str(doc)]) == 0


# ---------------------------------------------------------------------------
# link_check --check-external SSRF guard
# ---------------------------------------------------------------------------

@pytest.fixture
def local_site():
    """A throwaway web server on 127.0.0.1 that records each request it gets
    and answers it with a 302 to ``site.redirect_to``, or with a 200 when
    that is None."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self) -> None:  # noqa: N802 -- http.server's name
            site.hits.append(self.path)
            if site.redirect_to:
                self.send_response(302)
                self.send_header("Location", site.redirect_to)
            else:
                self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args) -> None:
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    site = SimpleNamespace(port=server.server_address[1], hits=[],
                           redirect_to=None)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield site
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


#: Literal addresses that are not public: private ranges, link-local
#: (cloud metadata), carrier-grade NAT and the IPv6 equivalents.  No DNS is
#: needed, and a refused host is never contacted.
_NON_PUBLIC_HOSTS = (
    "10.0.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1",
    "[::1]", "[fe80::1]", "[fc00::1]", "[2001:db8::1]",
)

#: ``(link, allow 127.0.0.1?, where the local site redirects to,
#: (exit status, requests that reached the local site))``.
#: ``{port}`` is the local site's port.
_SSRF_CASES = [
    pytest.param("http://127.0.0.1:{port}/", False, None,
                 (1, 0), id="loopback-not-allow-listed"),
    *[pytest.param(f"http://{host}/", False, None, (1, 0), id=host)
      for host in _NON_PUBLIC_HOSTS],
    pytest.param("http://127.0.0.1:{port}/", True, None,
                 (0, 1), id="allow-listed-host-is-probed"),
    pytest.param("http://127.0.0.1:{port}/", True,
                 "http://169.254.169.254/latest/meta-data/",
                 (1, 1), id="redirect-to-link-local-is-refused"),
    pytest.param("http://127.0.0.1:{port}/", True, "ftp://example.com/x",
                 (1, 1), id="redirect-to-ftp-is-refused"),
]


@pytest.mark.parametrize("link,allow_local,redirect_to,expected", _SSRF_CASES)
def test_the_external_probe_refuses_unsafe_hosts_schemes_and_redirects(
    tmp_path: Path, capsys, local_site, link: str, allow_local: bool,
    redirect_to: str | None, expected: tuple,
) -> None:
    """``prose.py links --check-external`` contacts only public hosts and
    ``--allow-host`` hosts, speaks only http(s), and checks every redirect
    hop the same way."""
    local_site.redirect_to = redirect_to
    doc = tmp_path / "doc.md"
    doc.write_text(
        "# Doc\n\n[probe](" + link.format(port=local_site.port) + ")\n",
        encoding="utf-8")
    argv = ["--root", str(tmp_path), "--check-external"]
    if allow_local:
        argv += ["--allow-host", "127.0.0.1"]

    rc = link_check.main([*argv, str(doc)])

    err = capsys.readouterr().err
    assert (rc, len(local_site.hits)) == expected
    if rc == 1:
        refused_url = redirect_to or link.format(port=local_site.port)
        assert any("doc.md:3:" in line and refused_url in line
                   for line in err.splitlines())
    else:
        assert err == ""


def test_installed_release_boundary_report(tmp_path: Path):
    import json

    root = tmp_path / 'project'
    root.mkdir()
    assert _scaffold(root, ['doc-drift-prevention']) == 0
    checker = root / 'dev/tools/prose.py'
    # A tiny indexed fixture distinguishes tracked content from untracked files.
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    def write(path, text):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    write('AGENTS.md', 'Development: dev/tools/prose.py\n')
    write('dev/README.md', '## The tree\n\n| Path | Purpose |\n|---|---|\n| `tools/` | Tools |\n')
    write('dev/tools/README.md', 'Tools.\n')
    write('kept.md', 'A kept document.\n')
    scope = root / 'scope.json'
    scope.write_text(json.dumps({'kept': ['AGENTS.md', 'kept.md'], 'development': ['scope.json']}))
    subprocess.run(['git', '-C', str(root), 'add', '-f', 'AGENTS.md', 'kept.md', 'scope.json', 'dev/README.md', 'dev/tools/README.md'], check=True)
    def run():
        return subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary', 'scope.json'], cwd=tmp_path, text=True, capture_output=True)
    clean = run()
    assert clean.returncode == 0 and 'CLEAN' in clean.stdout and '1 AGENTS.md pointer' in clean.stdout
    write('kept.md', '<!-- link-check-allow: dev/tools/README.md -->\n[development](dev/tools/README.md)\n')
    found = run()
    assert found.returncode == 0 and 'WITH FINDINGS' in found.stdout
    assert any('kept.md:2' in line for line in found.stdout.splitlines())
    write('kept.md', '[bad](http://[)\n')
    malformed = run()
    assert malformed.returncode == 2 and 'kept.md:1' in malformed.stdout
    write('kept.md', 'safe\n')
    (root / 'kept.md').unlink()
    make_symlink(root / 'kept.md', tmp_path / 'outside.md')
    assert run().returncode == 2
    (root / 'kept.md').unlink()
    (root / 'kept.md').write_bytes(b'\xff')
    assert run().returncode == 2
    if hasattr(os, 'mkfifo'):
        (root / 'kept.md').unlink()
        os.mkfifo(root / 'kept.md')
        assert run().returncode == 2
        (root / 'kept.md').unlink()
    write('kept.md', 'safe again\n')
    write('other.md', 'unclassified')
    subprocess.run(['git', '-C', str(root), 'add', 'other.md'], check=True)
    assert run().returncode == 2 and 'unclassified' in run().stdout
    subprocess.run(['git', '-C', str(root), 'rm', '--cached', '-q', 'other.md'], check=True)
    scope.write_text(json.dumps({'kept': ['AGENTS.md', '../outside'], 'development': ['scope.json']}))
    assert run().returncode == 2
    scope.write_text(json.dumps({'kept': ['AGENTS.md', 'kept.md'], 'development': ['scope.json']}))
    write('dev/scratch/leak.txt', 'forced\n')
    subprocess.run(['git', '-C', str(root), 'add', '-f', 'dev/scratch/leak.txt'], check=True)
    scratch_report = run()
    assert 'dev/scratch/leak.txt' in scratch_report.stdout
    assert sum(line.rstrip().endswith('dev/scratch')
               for line in scratch_report.stdout.splitlines()) == 2
    subprocess.run(['git', '-C', str(root), 'rm', '--cached', '-q', 'dev/README.md'], check=True)
    missing = run()
    assert missing.returncode == 2 and 'INCOMPLETE' in missing.stdout
    subprocess.run(['git', '-C', str(root), 'add', 'dev/README.md'], check=True)
    subprocess.run(['git', '-C', str(root), 'update-index', '--cacheinfo', '120000,' + subprocess.check_output(['git', '-C', str(root), 'hash-object', '-w', '--stdin'], input=b'outside').decode().strip() + ',dev/README.md'], check=True)
    assert run().returncode == 2
    blob = subprocess.check_output(['git', '-C', str(root), 'hash-object', '-w', '--stdin'], input=b'conflict').decode().strip()
    rows = f'0 {"0" * 40}\tdev/README.md\n100644 {blob} 2\tdev/README.md\n100644 {blob} 3\tdev/README.md\n'
    subprocess.run(['git', '-C', str(root), 'update-index', '--index-info'], input=rows, text=True, check=True)
    conflicted = run()
    assert conflicted.returncode == 2 and 'dev/README.md' in conflicted.stdout
    assert any(line.rstrip().endswith('dev/scratch') for line in conflicted.stdout.splitlines())
    if os.name != 'nt':
        write('dev/literal\\name', 'literal')
        subprocess.run(['git', '-C', str(root), 'add', '-f', r'dev/literal\name'], check=True)
        exact = run()
        assert not any(line.rstrip().endswith('dev/literal') for line in exact.stdout.splitlines())
    helper = root / 'dev/tools/_git_read/reads.py'
    helper.write_bytes(helper.read_bytes() + b'\n# altered\n')
    bound = subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary=scope.json'], cwd=tmp_path, text=True, capture_output=True)
    assert bound.returncode == 2 and 'INCOMPLETE' in bound.stdout


def test_release_boundary_accepts_flat_keep_list(tmp_path: Path):
    import json

    root = tmp_path / 'project'
    root.mkdir()
    assert _scaffold(root, ['doc-drift-prevention']) == 0
    checker = root / 'dev/tools/prose.py'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    def write(path, text):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    write('AGENTS.md', 'Development: dev/tools/prose.py\n')
    write('dev/README.md', '## The tree\n\n| Path | Purpose |\n|---|---|\n| `tools/` | Tools |\n')
    write('dev/tools/README.md', 'Tools.\n')
    write('kept.md', 'A kept document.\n')
    write('private.md', 'Not shipped.\n')
    keep = root / 'keep.json'
    keep.write_text(json.dumps(['AGENTS.md', 'kept.md']))
    subprocess.run(['git', '-C', str(root), 'add', '-f', 'AGENTS.md', 'kept.md', 'private.md', 'keep.json', 'dev/README.md', 'dev/tools/README.md'], check=True)
    def run():
        return subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary', 'keep.json'], cwd=tmp_path, text=True, capture_output=True)
    clean = run()
    assert clean.returncode == 0 and 'CLEAN' in clean.stdout
    assert re.search(r'(?m)^release-boundary: 2\s[^\n]*,\s*2\s', clean.stdout)
    write('kept.md', '[development](dev/tools/README.md)\n')
    assert 'kept.md:1' in run().stdout
    write('kept.md', 'A kept document.\n')
    keep.write_text(json.dumps(['kept.md']))
    missing_entry = run()
    assert missing_entry.returncode == 2 and 'AGENTS.md' in missing_entry.stdout
    keep.write_text(json.dumps(['AGENTS.md', 'dev/tools/README.md']))
    overlap = run()
    assert overlap.returncode == 2 and 'dev/tools/README.md' in overlap.stdout


def test_cairn_release_report_distinguishes_checkout_and_installed_paths(tmp_path: Path):
    import json

    root = (tmp_path / "cairn").resolve()
    root.mkdir()
    assert _scaffold(root, ["doc-drift-prevention"]) == 0

    def write(path: str, text: str) -> None:
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    write("AGENTS.md", "Development entry.\n")
    write("dev/README.md", "## The tree\n\n| Folder | Use |\n| `tools/` | Tools |\n")
    write("dev/tools/README.md", "Tools.\n")
    write("dev/tools/worker.py", "# source checkout worker\n")
    write("dev/internal.md", "Cairn development notes.\n")
    write("dev/review notes.md", "Cairn review notes.\n")
    write("templates/guide.md",
          "[installed](../tools/worker.py) and [checkout](<../dev/review notes.md>)\n"
          "[unknown](../tools/unknown.py)\n"
          "[review]: <../dev/review notes.md>\n")
    write("templates/mixed.md", "[mixed](../tools/worker.py)\n")
    write("docs/guide.md", "`dev/tools/worker.py`\n`dev/internal.md`\n")
    write("examples/one/README.md", "[example](dev/notes.md)\n")
    write("examples/one/dev/notes.md", "Kept example notes.\n")
    scope = "dev/release/keep.json"
    write(scope, json.dumps(["AGENTS.md", "templates/", "docs/", "examples/"]))

    manifest = (
        "# Cairn install manifest (destination<TAB>source<TAB>verbatim|substituted)\n"
        "dev/modules/guide.md\tguide.md\tsubstituted\n"
        "dev/onboarding/guide.md\tguide.md\tsubstituted\n"
        "dev/modules/mixed.md\tmixed.md\tsubstituted\n"
        "other/mixed.md\tmixed.md\tsubstituted\n"
        "dev/tools/worker.py\tworker.py\tverbatim\n"
    )
    write("install/scaffold.py", f"print({manifest!r}, end='')\n")
    caller = root / "dev/release/report_boundary.py"
    shutil.copyfile(CAIRN_ROOT / "dev/release/report_boundary.py", caller)
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(root), "add", "-f", "AGENTS.md", "dev/README.md",
                    "dev/tools/README.md", "dev/tools/worker.py", "dev/internal.md",
                    "dev/review notes.md", "templates", "docs", "examples"], check=True)

    def run(*args: str, cwd: Path = root) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-B", str(caller), *args], cwd=cwd,
                              text=True, capture_output=True, check=False)

    compact = run()
    assert compact.returncode == 0, compact.stdout + compact.stderr
    findings = [line for line in compact.stdout.splitlines() if line.startswith("  FINDING ")]
    assert len(findings) == 2
    assert any("templates/guide.md:1" in line for line in findings)
    assert any("templates/guide.md:3" in line for line in findings)
    assert "REVIEW templates/mixed.md" in compact.stdout
    assert "../tools/unknown.py" not in compact.stdout

    detail = run("--details")
    assert detail.returncode == 0, detail.stdout + detail.stderr

    def classification(location, target):
        entry, = [line.strip() for line in detail.stdout.splitlines()
                  if f": {location}:" in line and repr(target) in line
                  and not line.lstrip().startswith("FINDING ")]
        return entry.split(": ", 1)[0]

    adopter = classification("templates/guide.md:1", "../tools/worker.py")
    ambiguous = classification("templates/guide.md:2", "../tools/unknown.py")
    assert classification("templates/mixed.md:1", "../tools/worker.py") == ambiguous
    assert classification("docs/guide.md:1", "dev/tools/worker.py") == ambiguous
    checkout = classification("docs/guide.md:2", "dev/internal.md")
    example = classification("examples/one/README.md:1", "dev/notes.md")
    assert len({adopter, ambiguous, checkout, example}) == 4

    write("templates/guide.md", "[installed](../tools/worker.py)\n")
    review_only = run()
    assert review_only.returncode == 0 and "WITH FINDINGS" in review_only.stdout
    assert "  FINDING " not in review_only.stdout

    wrong_root = run(cwd=tmp_path)
    assert wrong_root.returncode == 2 and "INCOMPLETE" in wrong_root.stdout
    write("install/scaffold.py", "raise SystemExit(1)\n")
    missing_manifest = run()
    assert missing_manifest.returncode == 2 and "INCOMPLETE" in missing_manifest.stdout


def test_project_tests_can_use_both_locations_and_release_without_dev(tmp_path: Path):
    root = tmp_path / 'project'
    (root / 'tests').mkdir(parents=True)
    (root / 'dev/tests').mkdir(parents=True)
    (root / 'dev/tools').mkdir(parents=True)
    (root / 'dev/tools/value.py').write_text('VALUE = "dev"\n')
    (root / 'tests/value.py').write_text('VALUE = "other"\n')
    (root / 'tests/test_kept.py').write_text('from pathlib import Path\ndef test_fixture():\n    assert (Path(__file__).resolve().parents[1] / "data.txt").read_text() == "ok"\n')
    (root / 'dev/tests/test_local.py').write_text('from dev.tools.value import VALUE\ndef test_qualified():\n    assert VALUE == "dev"\n')
    (root / 'data.txt').write_text('ok')
    env = {**os.environ, 'PYTHONPATH': str(root)}
    def run(*paths):
        return subprocess.run([sys.executable, '-m', 'pytest', '-q', *paths], cwd=root, env=env, capture_output=True, text=True)
    assert run('tests', 'dev/tests').returncode == 0
    shutil.rmtree(root / 'dev')
    assert run('tests').returncode == 0


@pytest.mark.skipif(os.name != 'nt', reason='requires native Windows junctions')
@pytest.mark.native("nt")
def test_release_boundary_native_windows_containment(tmp_path: Path):
    import json

    root = tmp_path / 'project'
    root.mkdir()
    assert _scaffold(root, ['doc-drift-prevention']) == 0
    checker = root / 'dev/tools/prose.py'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    (root / 'nested').mkdir()
    (root / 'nested/kept.md').write_text('safe\n')
    (root / 'AGENTS.md').write_text('entry\n')
    (root / 'dev/README.md').write_text('## The tree\n\n| `tools/` | tools |\n')
    (root / 'dev/tools/README.md').write_text('tools\n')
    scope = root / 'scope.json'
    scope.write_text(json.dumps({'kept': ['AGENTS.md', 'nested/kept.md'], 'development': ['scope.json']}))
    subprocess.run(['git', '-C', str(root), 'add', '-f', 'AGENTS.md', 'nested/kept.md', 'scope.json', 'dev/README.md', 'dev/tools/README.md'], check=True)
    def run():
        return subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary', 'scope.json'], cwd=tmp_path, text=True, capture_output=True)
    assert run().returncode == 0
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'kept.md').write_text('dev/outside\n')
    (root / 'nested').rename(root / 'original')
    subprocess.run(['cmd', '/c', 'mklink', '/J', str(root / 'nested'), str(outside)], check=True, capture_output=True)
    result = run()
    assert result.returncode == 2
    assert not any('FINDING ' in line and 'nested/kept.md' in line
                   for line in result.stdout.splitlines())
    invalid = subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary', 'nested/C:bad'], cwd=tmp_path, text=True, capture_output=True)
    assert invalid.returncode == 2
    assert invalid.stdout != result.stdout


@pytest.mark.skipif(os.name == 'nt', reason='POSIX rename and symlink race')
@pytest.mark.native("posix")
def test_release_boundary_resists_ancestor_replacement(tmp_path: Path):
    import json

    root = tmp_path / 'project'
    root.mkdir()
    assert _scaffold(root, ['doc-drift-prevention']) == 0
    checker = root / 'dev/tools/prose.py'
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    (root / 'nested').mkdir()
    kept = root / 'nested/kept.md'
    kept.write_text('dev/positive\n')
    (root / 'AGENTS.md').write_text('entry\n')
    (root / 'dev/README.md').write_text('## The tree\n\n| `tools/` | tools |\n')
    (root / 'dev/tools/README.md').write_text('tools\n')
    (root / 'scope.json').write_text(json.dumps({'kept': ['AGENTS.md', 'nested/kept.md'], 'development': ['scope.json']}))
    subprocess.run(['git', '-C', str(root), 'add', '-f', 'AGENTS.md', 'nested/kept.md', 'scope.json', 'dev/README.md', 'dev/tools/README.md'], check=True)
    def run():
        return subprocess.run([sys.executable, str(checker), 'links', '--root', str(root), '--release-boundary', 'scope.json'], cwd=tmp_path, text=True, capture_output=True)
    assert any('FINDING ' in line and 'nested/kept.md' in line
               for line in run().stdout.splitlines())
    kept.write_text('safe\n')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'kept.md').write_text('dev/escaped\n')
    done = threading.Event()
    def swap():
        while not done.is_set():
            try:
                (root / 'nested').rename(root / 'holding')
                make_symlink(root / 'nested', outside, target_is_directory=True)
                (root / 'nested').unlink()
                (root / 'holding').rename(root / 'nested')
            except OSError:
                continue
    worker = threading.Thread(target=swap)
    worker.start()
    try:
        for _ in range(8):
            result = run()
            assert result.returncode in (0, 2)
            assert not any('FINDING ' in line and 'nested/kept.md' in line
                           for line in result.stdout.splitlines())
    finally:
        done.set()
        worker.join()
