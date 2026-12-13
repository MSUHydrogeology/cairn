"""Tests for the Fold 3 issue-capture label-bootstrap helpers (GitLab + GitHub).

Covers:
* Install-path: the script for the profile's forge lands verbatim under the
  ``issue-capture`` module; the other forge's script does not.
* Dry-run smoke: no API calls made; output reports what would happen.
* Missing-token error: the script exits non-zero with a clear "set <VAR>"
  message when no credential is found.
* ``load_manifest`` validation: shape errors surface clearly.
* ``reconcile`` logic: create-new, exists-unchanged, drift-skip, drift-update.

Run from the cairn repo root::

    python -m pytest bootstrap/tests/test_issue_capture_bootstrap.py

Guards:
- templates/modules/team-gated/issue-capture/bootstrap_github_labels.py
- templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py
- install._scaffold.config._MODULE_MAPPINGS
- templates/modules/team-gated/issue-capture/bootstrap_github_labels.py::load_manifest
- templates/modules/team-gated/issue-capture/bootstrap_github_labels.py::reconcile
- templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py::load_manifest
- templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py::reconcile

Whole-file guard reasons:
templates/modules/team-gated/issue-capture/bootstrap_github_labels.py — program
templates/modules/team-gated/issue-capture/bootstrap_gitlab_labels.py — program
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import textwrap
from pathlib import Path
from types import ModuleType

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_ISSUE_CAPTURE_DIR = TEMPLATES_ROOT / "modules" / "team-gated" / "issue-capture"
_GITLAB_SCRIPT = _ISSUE_CAPTURE_DIR / "bootstrap_gitlab_labels.py"
_GITHUB_SCRIPT = _ISSUE_CAPTURE_DIR / "bootstrap_github_labels.py"

sys.path.insert(0, str(CAIRN_ROOT))
from install.scaffold import _MODULE_MAPPINGS, main as scaffold_main  # noqa: E402

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


def _load(name: str, path: Path) -> ModuleType:
    if not path.exists():
        pytest.skip(f"Script not found: {path}")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Install-path: both scripts registered verbatim under issue-capture
# ---------------------------------------------------------------------------

class TestInstallPaths:
    """Both bootstrap scripts are registered verbatim in _MODULE_MAPPINGS;
    an install writes only the one for the profile's ``forge:``."""


    def test_gitlab_script_installed_verbatim(self, tmp_path: Path) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: TestLabels\ntest_command: pytest\nforge: gitlab\n"
            "modules:\n  - issue-capture\n"
        )
        rc = scaffold_main(
            ["--config", str(cfg), "--target", str(tmp_path),
             "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
        )
        assert rc == 0
        assert not (tmp_path / "dev" / "tools" / "bootstrap_github_labels.py").exists()
        installed = tmp_path / "dev" / "tools" / "bootstrap_gitlab_labels.py"
        assert installed.is_file(), "bootstrap_gitlab_labels.py not installed"
        assert installed.read_bytes() == _GITLAB_SCRIPT.read_bytes(), (
            "Installed bootstrap_gitlab_labels.py differs from template"
        )

    def test_github_script_installed_verbatim(self, tmp_path: Path) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(
            "project_name: TestLabels\ntest_command: pytest\nforge: github\n"
            "modules:\n  - issue-capture\n"
        )
        rc = scaffold_main(
            ["--config", str(cfg), "--target", str(tmp_path),
             "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
        )
        assert rc == 0
        assert not (tmp_path / "dev" / "tools" / "bootstrap_gitlab_labels.py").exists()
        installed = tmp_path / "dev" / "tools" / "bootstrap_github_labels.py"
        assert installed.is_file(), "bootstrap_github_labels.py not installed"
        assert installed.read_bytes() == _GITHUB_SCRIPT.read_bytes(), (
            "Installed bootstrap_github_labels.py differs from template"
        )


# ---------------------------------------------------------------------------
# GitLab: dry-run smoke + missing-token error
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def gl():
    return _load("_cairn_gitlab_bootstrap_under_test", _GITLAB_SCRIPT)


class TestGitLabDryRun:
    """Dry-run: no subprocess calls; manifest-reading path works."""

    def _make_manifest(self, root: Path) -> Path:
        gitlab_dir = root / ".gitlab"
        gitlab_dir.mkdir(parents=True, exist_ok=True)
        mf = gitlab_dir / "labels.yml"
        mf.write_text(textwrap.dedent("""\
            - {name: bug, color: '#d73a4a', description: 'Something is broken.'}
            - {name: enhancement, color: '#a2eeef', description: 'A gap or wish.'}
        """))
        return mf

    def test_load_manifest_valid(self, tmp_path: Path, gl) -> None:
        mf = self._make_manifest(tmp_path)
        data = gl.load_manifest(mf)
        assert len(data) == 2
        assert data[0]["name"] == "bug"

    def test_load_manifest_missing(self, tmp_path: Path, gl) -> None:
        with pytest.raises(SystemExit) as exc_info:
            gl.load_manifest(tmp_path / "no-such.yml")
        assert exc_info.value.code == 2

    def test_load_manifest_not_a_list(self, tmp_path: Path, gl) -> None:
        bad = tmp_path / "bad.yml"
        bad.write_text("key: value\n")
        with pytest.raises(SystemExit) as exc_info:
            gl.load_manifest(bad)
        assert exc_info.value.code == 2

    def test_reconcile_dry_run_creates(self, tmp_path: Path, gl, capsys) -> None:
        """A label absent from the project is reported as would-create."""
        manifest = [{"name": "bug", "color": "#d73a4a", "description": "A bug."}]
        existing: list[dict] = []
        n_c, n_d, n_u = gl.reconcile(
            manifest, existing, project_id=1,
            dry_run=True, force_update=False,
        )
        out = capsys.readouterr().out
        assert n_c == 1
        assert "[dry-run] would create" in out
        assert "bug" in out

    def test_reconcile_exists_unchanged(self, tmp_path: Path, gl, capsys) -> None:
        manifest = [{"name": "bug", "color": "#d73a4a", "description": "A bug."}]
        existing = [{"name": "bug", "color": "#d73a4a", "description": "A bug.", "id": 1}]
        n_c, n_d, n_u = gl.reconcile(
            manifest, existing, project_id=1,
            dry_run=True, force_update=False,
        )
        assert n_u == 1
        assert n_c == 0
        assert n_d == 0

    def test_reconcile_drift_warn_and_skip(self, tmp_path: Path, gl, capsys) -> None:
        manifest = [{"name": "bug", "color": "#ff0000", "description": "Changed."}]
        existing = [{"name": "bug", "color": "#d73a4a", "description": "Original.", "id": 1}]
        n_c, n_d, n_u = gl.reconcile(
            manifest, existing, project_id=1,
            dry_run=True, force_update=False,
        )
        out = capsys.readouterr().out
        assert n_d == 1
        assert "WARN" in out
        assert "--force-update" in out

    def test_reconcile_force_update_dry_run(self, tmp_path: Path, gl, capsys) -> None:
        manifest = [{"name": "bug", "color": "#ff0000", "description": "Changed."}]
        existing = [{"name": "bug", "color": "#d73a4a", "description": "Original.", "id": 1}]
        n_c, n_d, n_u = gl.reconcile(
            manifest, existing, project_id=1,
            dry_run=True, force_update=True,
        )
        out = capsys.readouterr().out
        assert n_d == 1
        assert "[dry-run] would update" in out


# ---------------------------------------------------------------------------
# GitHub: dry-run smoke + missing-token error
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def gh():
    return _load("_cairn_github_bootstrap_under_test", _GITHUB_SCRIPT)


class TestGitHubDryRun:
    """Dry-run: no subprocess calls; manifest-reading path works."""

    def _make_manifest(self, root: Path) -> Path:
        github_dir = root / ".github"
        github_dir.mkdir(parents=True, exist_ok=True)
        mf = github_dir / "labels.yml"
        mf.write_text(textwrap.dedent("""\
            - {name: bug, color: 'd73a4a', description: 'Something is broken.'}
            - {name: enhancement, color: 'a2eeef', description: 'A gap or wish.'}
        """))
        return mf

    def test_load_manifest_valid(self, tmp_path: Path, gh) -> None:
        mf = self._make_manifest(tmp_path)
        data = gh.load_manifest(mf)
        assert len(data) == 2
        assert data[0]["name"] == "bug"

    def test_reconcile_dry_run_creates(self, tmp_path: Path, gh, capsys) -> None:
        manifest = [{"name": "bug", "color": "d73a4a", "description": "A bug."}]
        existing: list[dict] = []
        n_c, n_d, n_u = gh.reconcile(
            manifest, existing, slug="owner/repo",
            dry_run=True, force_update=False,
        )
        out = capsys.readouterr().out
        assert n_c == 1
        assert "[dry-run] would create" in out

    def test_reconcile_color_normalization(self, tmp_path: Path, gh, capsys) -> None:
        """GitHub API may return color with or without '#'; normalize for comparison."""
        # Manifest uses '#' prefix; GitHub API returns without it.
        manifest = [{"name": "bug", "color": "#d73a4a", "description": "A bug."}]
        existing = [{"name": "bug", "color": "d73a4a", "description": "A bug.", "id": 1}]
        n_c, n_d, n_u = gh.reconcile(
            manifest, existing, slug="owner/repo",
            dry_run=True, force_update=False,
        )
        # After normalization these match -> unchanged.
        assert n_u == 1
        assert n_c == 0
        assert n_d == 0


# ---------------------------------------------------------------------------
# Both scripts: no credential -> exit 2 naming the token variable
# ---------------------------------------------------------------------------

@pytest.mark.skipif(os.name != "posix", reason="the failing CLI is a POSIX shell stub")
@pytest.mark.parametrize(
    "script, cli, token_var",
    [
        (_GITLAB_SCRIPT, "glab", "GITLAB_PRIVATE_TOKEN"),
        (_GITHUB_SCRIPT, "gh", "GITHUB_TOKEN"),
    ],
    ids=["gitlab", "github"],
)
@pytest.mark.native(
    "posix",
    variants=(
        "github",
        "gitlab",
    ),
)
def test_label_script_without_credential_exits_2_naming_the_token_variable(
    tmp_path: Path, script: Path, cli: str, token_var: str
) -> None:
    """No token in the environment and a CLI whose auth check fails: the script
    stops with exit 2, names the variable to set, and makes no call to the
    CLI beyond the auth probe."""
    cfg = tmp_path / "profile.yml"
    cfg.write_text(
        "project_name: TestLabels\ntest_command: pytest\n"
        f"forge: {'gitlab' if cli == 'glab' else 'github'}\nmodules:\n"
        "  - issue-capture\n", encoding="utf-8",
    )
    assert scaffold_main(
        ["--config", str(cfg), "--target", str(tmp_path),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev"]
    ) == 0
    installed = tmp_path / "dev" / "tools" / script.name
    assert installed.is_file()
    bindir = tmp_path / "bin"
    bindir.mkdir()
    calls = tmp_path / "calls.log"
    stub = bindir / cli
    stub.write_text(f'#!/bin/sh\necho "$@" >> "{calls}"\nexit 1\n')
    stub.chmod(0o755)
    manifest = tmp_path / "labels.yml"
    manifest.write_text("- {name: bug, color: 'd73a4a', description: 'A bug.'}\n")
    env = {
        k: v for k, v in os.environ.items()
        if k not in ("GITLAB_PRIVATE_TOKEN", "GITLAB_TOKEN", "GITHUB_TOKEN")
    }
    env["PATH"] = str(bindir)
    result = subprocess.run(
        [sys.executable, str(installed), "--manifest", str(manifest)],
        capture_output=True, text=True, env=env, cwd=tmp_path, timeout=60,
    )
    seen = calls.read_text().splitlines() if calls.exists() else []
    other_calls = [c for c in seen if not c.startswith("auth")]
    assert (result.returncode, token_var in result.stderr, other_calls) == (2, True, [])
