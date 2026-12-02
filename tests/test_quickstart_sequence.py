"""
2-layer regression test for ``docs/quickstart.md``.

The quickstart is the adopter-friction package's load-bearing
first-contact surface (modflow_tools plan stem:
``2026-05-28-claude-cairn-adopter-friction-package``, Chunk 3).
A page that prescribes shell commands and lifecycle steps drifts
silently across releases unless tested.  This module is the
regression gate.

**Two layers, separately named** (per accepted Plan-review
finding):

* **Layer A (deterministic shell coverage)**: drives the literal
  shell commands in Steps 1-3 of the quickstart against a temp
  repo and asserts the expected file tree after each step.
  This is the shell + scaffold portion that adopter behaviour
  faithfully mirrors.

* **Layer B (lifecycle-shape coverage via scripted surrogate)**:
  scripts the file operations the agent + maintainer would
  perform in Steps 4-6 (programmatic proposal-open, a fresh-session
  Review append, a quoted Decision, ``git mv`` to archive,
  ``CHANGELOG.md`` line).
  This is **explicitly NOT a literal AI-agent execution** --
  the test cannot faithfully exercise the prompt-mediated path.
  The module-level constant
  ``LAYER_B_IS_LIFECYCLE_SHAPE_ONLY = True`` documents the
  boundary: passing Layer B proves the lifecycle's *shape* is
  achievable on the installed tree, not that an agent reading
  the quickstart prose will produce the same shape.  The
  literal-pilot evidence (modflow_tools plan Chunk 4) is the
  only evidence the prompt-mediated path works for an adopter.

Guards:
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._SKILLS_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config.expand_preset
- install._scaffold.config.resolve_axes
- install._scaffold.config.load_config
- install._scaffold.install.install_skills
- install._scaffold.install._install_one
- install._scaffold.install.write_install_lockfile
- install._scaffold.install.print_report
- install._scaffold.slotmerge.find_block_slots
- install._scaffold.slotmerge.apply_module_merges
- install._scaffold.config.format_profile_summary
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.install_modules
- install._scaffold.install.create_dev_tree
- install._scaffold.install.install_onboarding
- install/scaffold.py
- templates/core/
- templates/modules/default-on/
- docs/quickstart.md
- install/profiles/solo-greenfield.yml

Whole-file guard reasons:
docs/quickstart.md — the test extracts and runs the commands of Steps 1 to 3 from the whole page.
install/profiles/solo-greenfield.yml — the quickstart installs from this whole profile.
install/scaffold.py — the test runs this file by path as the quickstart's install command (a subprocess), so its bytes decide every install assertion.
templates/core/ and templates/modules/default-on/ (folders) — the test compares the page's count of unfilled block slots and of listed modules with what the install of every file in them produces, so any template edit can change the counts.

Run from the cairn repo root::

    python -m pytest bootstrap/tests/test_quickstart_sequence.py
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path, PureWindowsPath

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
PROFILES_DIR = CAIRN_ROOT / "install" / "profiles"
SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
SOLO_GREENFIELD_YAML = PROFILES_DIR / "solo-greenfield.yml"

# Sentinel constant.  Documents that Layer B is lifecycle-shape
# coverage, not a literal AI-agent execution -- the test cannot
# faithfully exercise the prompt-mediated path the quickstart
# documents.  A scripted surrogate creates the proposal, appends
# the Review and the Decision, moves the proposal to archive, and adds the
# CHANGELOG line; the resulting tree shape matches what the
# quickstart describes, but no AI agent or maintainer was
# involved in producing it.
LAYER_B_IS_LIFECYCLE_SHAPE_ONLY = True


def _run_git(*args: str, cwd: Path) -> None:
    """Run a git command in ``cwd``, asserting it succeeded."""
    result = subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, (
        f"git {' '.join(args)} in {cwd} exited {result.returncode}; "
        f"stderr:\n{result.stderr}"
    )


@pytest.fixture
def disposable_repo(tmp_path: Path) -> Path:
    """A fresh disposable repo mirroring Step 1 of the quickstart:
    git init + README.md + initial commit."""
    repo = tmp_path / "cairn-quickstart-sim"
    repo.mkdir()
    _run_git("init", "-q", cwd=repo)
    # The init commit uses a deterministic author so the test does
    # not depend on the running user's git config.
    _run_git("config", "user.email", "test@example.invalid", cwd=repo)
    _run_git("config", "user.name", "Test User", cwd=repo)
    (repo / "README.md").write_text("# quickstart\n")
    _run_git("add", "README.md", cwd=repo)
    _run_git("commit", "-q", "-m", "init", cwd=repo)
    return repo


def test_quickstart_shell_paths(tmp_path: Path) -> None:
    quickstart = (CAIRN_ROOT / "docs" / "quickstart.md").read_text(encoding="utf-8")
    paths = {}
    for shell in ("bash", "powershell"):
        blocks = re.findall(r"(?ms)^```" + shell + r"\n(.*?)^```$", quickstart)
        paths[shell] = {
            reference.replace("\\", "/")
            for block in blocks
            for reference in re.findall(r'"\$CAIRN[/\\]([^"]+)"', block)
        }
        assert paths[shell], f"no Cairn source paths in the {shell} column"
        for relative in paths[shell]:
            operand = PureWindowsPath(relative)
            assert not operand.anchor and ".." not in operand.parts, relative
            source = (CAIRN_ROOT / relative).resolve()
            assert source.is_relative_to(CAIRN_ROOT) and source.is_file(), relative
    assert paths["bash"] == paths["powershell"]
    if os.name != "nt":
        return

    powershell = shutil.which("pwsh") or shutil.which("powershell")
    assert powershell, "the Windows quickstart requires PowerShell"
    # Approve the public command sequence before executing any of its text.
    # A change to the recipe must be reviewed here before it can run.
    approved = r"""
New-Item -ItemType Directory cairn-try | Out-Null
Set-Location cairn-try
git clone https://github.com/MSUHydrogeology/cairn.git cairn
$CAIRN = Join-Path (Get-Location).Path "cairn"
New-Item -ItemType Directory quickstart | Out-Null
Set-Location quickstart
git init -q
Set-Content README.md "# quickstart"
git add README.md
git commit -q -m "init"
Copy-Item "$CAIRN\install\profiles\solo-greenfield.yml" profile.yml
python "$CAIRN\install\scaffold.py" --config profile.yml --target . --summary
python "$CAIRN\install\scaffold.py" --config profile.yml --target .
git log --oneline
Get-ChildItem dev\proposals\archive
Get-Content CHANGELOG.md
Remove-Item -Recurse -Force cairn-try
""".strip().splitlines()
    commands = [line.strip() for block in blocks for line in block.splitlines() if line.strip()]
    assert commands == approved, "review the changed PowerShell recipe before running it"
    empty_config = tmp_path / "empty.gitconfig"
    empty_config.touch()
    templates = tmp_path / "empty-git-templates"
    templates.mkdir()
    env = {
        **{key: value for key, value in os.environ.items()
           if not key.upper().startswith("GIT_")},
        "CAIRN_TEST_PYTHON": sys.executable, "CAIRN_TEST_SOURCE": str(CAIRN_ROOT),
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(empty_config),
        "GIT_TEMPLATE_DIR": str(templates),
        "GIT_AUTHOR_NAME": "Quickstart Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Quickstart Test", "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    script = ["$ErrorActionPreference = 'Stop'", "Set-Alias python $env:CAIRN_TEST_PYTHON"]
    for command in commands:
        if command.startswith("git clone "):
            continue  # The VM already holds the exact candidate to run.
        if command.startswith("Remove-Item "):
            script += ["Set-Location -LiteralPath $env:CAIRN_TEST_WORKSPACE",
                       "if (-not ((Get-Content cairn-try/quickstart/CHANGELOG.md)"
                       " -contains '## Unreleased')) { throw 'missing installed changelog' }"]
        script.append(command)
        if command.startswith(("git ", "python ")):
            script.append("if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }")
        if command.startswith("$CAIRN ="):
            script.append("$CAIRN = $env:CAIRN_TEST_SOURCE")
        if command.endswith(" --summary"):
            script.append("if (Test-Path AGENTS.md) { throw 'preview installed files' }")
    env["CAIRN_TEST_WORKSPACE"] = str(tmp_path)
    result = subprocess.run(
        [powershell, "-NoProfile", "-NonInteractive", "-Command", "\n".join(script)],
        cwd=tmp_path, env=env, capture_output=True, text=True, errors="replace",
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (tmp_path / "cairn-try").exists()


# ---------------------------------------------------------------------------
# Layer A -- deterministic shell coverage (Steps 1-3)
# ---------------------------------------------------------------------------


class TestLayerAStepsOneThroughThree:
    """Drives the literal shell commands in Steps 1-3 and asserts
    the post-step file tree.  This layer faithfully mirrors what
    an adopter sees when they copy-paste."""


    def test_step3_summary_previews_without_installing(
        self, disposable_repo: Path
    ) -> None:
        """Step 3's --summary invocation prints the profile + roster
        and exits without writing files."""
        repo = disposable_repo
        (repo / "profile.yml").write_text(SOLO_GREENFIELD_YAML.read_text())
        before = set(p.name for p in repo.iterdir())
        result = subprocess.run(
            [
                sys.executable,
                str(SCAFFOLD),
                "--config",
                str(repo / "profile.yml"),
                "--target",
                str(repo),
                "--summary",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        after = set(p.name for p in repo.iterdir())
        assert before == after, (
            f"--summary should not write files; tree changed: {after - before}"
        )
        # The preview prints the preset's identity + the default-on roster.
        assert "Preset: solo-greenfield" in result.stdout
        for default_on in ("reflections", "claim-check"):
            assert default_on in result.stdout, (
                f"--summary output should include {default_on!r}; got:\n{result.stdout}"
            )

    def test_step3_install_writes_expected_kernel_and_modules(
        self, disposable_repo: Path
    ) -> None:
        """Step 3's install (no --summary) writes the kernel
        files, the default-on module docs, and the default-on tool
        scripts."""
        repo = disposable_repo
        (repo / "profile.yml").write_text(SOLO_GREENFIELD_YAML.read_text())
        result = subprocess.run(
            [
                sys.executable,
                str(SCAFFOLD),
                "--config",
                str(repo / "profile.yml"),
                "--target",
                str(repo),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, (
            f"scaffold install exited {result.returncode}; stderr:\n{result.stderr}"
        )
        # The quickstart's "you should see" list maps to these paths.
        expected_paths = [
            "AGENTS.md",
            "VENDOR.md",
            "dev/README.md",
            "dev/PLANNING.md",
            "dev/agent_collaboration.md",
            "dev/proposals/_template.md",
            "dev/plans/_template.md",
            "dev/modules/reflections.md",
            "dev/modules/claim-check.md",
            "dev/tools/claim_check.py",
            "dev/.cairn/cairn-lock.yml",
            ".gitattributes",
            "CHANGELOG.md",
        ]
        for relative in expected_paths:
            assert (repo / relative).exists(), (
                f"quickstart Step 3 should install {relative}; not present after run"
            )
        assert "## Unreleased" in (repo / "CHANGELOG.md").read_text()
        assert not (repo / "dev" / "collaboration_agreement.md").exists()
        # Drift-gate -- close the prose<->runtime loop (the 2026-06-12
        # adopter-friction audit). NO hardcoded count lives here: the
        # quickstart's two load-bearing numbers are read FROM the doc and
        # compared to what the live solo-greenfield install actually
        # produced, so the gate fires the moment the default-on set (and
        # thus the counts) drifts -- instead of an adopter discovering the
        # mismatch at Step 3.
        quickstart = (CAIRN_ROOT / "docs" / "quickstart.md").read_text()
        # The `-> modules:` info line goes to stderr; the slot tally to
        # stdout -- search the combined stream for both.
        combined = result.stdout + result.stderr

        # Module count: the resolved roster the scaffold logged.
        live_mods = re.search(r"-> modules: ([^\n.]+)", combined)
        assert live_mods, f"scaffold did not log a resolved roster:\n{combined}"
        live_module_count = len(
            [m for m in live_mods.group(1).split(",") if m.strip()]
        )
        prose_mods = re.search(r"\*\*(\d+)\*\* modules listed", quickstart)
        assert prose_mods, (
            "docs/quickstart.md must state '**N** modules listed' for solo-greenfield"
        )
        assert int(prose_mods.group(1)) == live_module_count, (
            f"docs/quickstart.md says '**{prose_mods.group(1)}** modules' but the live "
            f"solo-greenfield install resolves {live_module_count} "
            f"({live_mods.group(1).strip()}) -- refresh the quickstart prose."
        )

        # Slot count: what the scaffold actually emitted.
        live_slots = re.search(
            r"Block slots requiring agent attention \((\d+)\)", combined
        )
        assert live_slots, f"scaffold did not report a slot count:\n{combined}"
        prose_slots = re.search(r"\*\*(\d+) unfilled block slots\*\*", quickstart)
        assert prose_slots, "docs/quickstart.md must state '**N unfilled block slots**'"
        assert prose_slots.group(1) == live_slots.group(1), (
            f"docs/quickstart.md says '{prose_slots.group(1)} unfilled block slots' "
            f"but the live install reports {live_slots.group(1)} -- refresh the "
            f"quickstart prose to match the scaffold."
        )

        # Execute the literal terminal install-commit commands from the
        # quickstart and verify the generated changelog is in that commit.
        commit_commands = re.search(
            r"Then commit the install;.*?```text\n"
            r"(?P<add>git add [^\n]+)\n(?P<commit>git commit [^\n]+)\n```",
            quickstart,
            re.DOTALL,
        )
        assert commit_commands, "quickstart must show terminal install-commit commands"
        _run_git(*shlex.split(commit_commands.group("add"))[1:], cwd=repo)
        _run_git(*shlex.split(commit_commands.group("commit"))[1:], cwd=repo)
        committed_paths = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", "HEAD"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        assert "CHANGELOG.md" in committed_paths, (
            "quickstart's documented install commit must include CHANGELOG.md"
        )
        assert ".gitattributes" in committed_paths, (
            "quickstart's documented install commit must include .gitattributes"
        )


# ---------------------------------------------------------------------------
# Layer B -- lifecycle-shape coverage via scripted surrogate (Steps 4-6)
# ---------------------------------------------------------------------------


_PROPOSAL_STEM = "2026-05-28-test-readme-tagline"
_PROPOSAL_TEXT = (
    "# README tagline\n\n"
    "**Author**: Agent\n"
    "**Status**: awaiting-review\n"
    "**Opened**: 2026-05-28\n\n"
    "## Proposal\n\nAdd a one-line project tagline to README.md.\n"
)
_REVIEW_TEXT = (
    "\n## Review -- Reviewer -- 2026-05-28\n\n"
    "**Tier**: usual\n**Findings**: none\n**Verdict**: ACCEPT\n"
)
_DECISION_TEXT = (
    "\n## Decision -- Maintainer -- 2026-05-28\n\n"
    "**ACCEPTED.** The Maintainer's authorization, quoted verbatim:\n\n"
    '> "Accepted as a light example.  Implement the tagline, run the applicable final check, record its results and omissions in the proposal, then archive it in a later commit."\n'
)


class TestLayerBLifecycleShapeOnly:
    """Layer B uses a scripted surrogate to perform the file
    operations the agent + maintainer would do in Steps 4-6.
    This is **NOT a literal AI-agent execution** -- see the
    module docstring and the ``LAYER_B_IS_LIFECYCLE_SHAPE_ONLY``
    constant.  Passing these tests proves the resulting tree
    shape is achievable, not that an adopter following the
    prompts will produce it."""

    def _install_cairn(self, repo: Path) -> None:
        """Helper: run Layer A's full Step 3 install so Layer B can
        operate on the kernel."""
        (repo / "profile.yml").write_text(SOLO_GREENFIELD_YAML.read_text())
        subprocess.run(
            [
                sys.executable,
                str(SCAFFOLD),
                "--config",
                str(repo / "profile.yml"),
                "--target",
                str(repo),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        # Commit the install per Step 3's "Commit the install" instruction.
        _run_git(
            "add", "AGENTS.md", "VENDOR.md", "dev", "tools", "scripts",
            "CHANGELOG.md", cwd=repo,
        )
        _run_git("commit", "-q", "-m", "Install Cairn kernel", cwd=repo)
