"""
Tests for the Layer-1 install manifest + provenance warning.

* The emitted manifest matches what an actual all-modules scaffold writes
  (no drift) and every manifest source exists under templates/.
* git_provenance_warning warns on a non-tagged / dirty Cairn source,
  is silenced by --allow-dev, and degrades silently on a non-git source.

Guards:
- install._scaffold.install.install_manifest
- install._scaffold.install.format_manifest
- install._scaffold.install.git_provenance_warning
- install._scaffold.install._provenance_bytes_match
- install._scaffold.install.install_modules
- install._scaffold.install.install_core
- install._scaffold.cli.main
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config._CORE_MAPPINGS
- templates.skills._lib._bounded.files.checked.checked_bytes
- templates.skills._lib._git_read.reads.run_git

"""

from __future__ import annotations

import os
import subprocess
import types
from pathlib import Path

import pytest

from install.scaffold import (  # noqa: E402
    _CORE_MAPPINGS,
    _MODULE_MAPPINGS,
    format_manifest,
    git_provenance_warning,
    install_manifest,
    main,
)

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args],
                   check=True, capture_output=True)


# ---------------------------------------------------------------------------
# Manifest
# ---------------------------------------------------------------------------

class TestInstallManifest:
    def test_manifest_covers_core_and_all_modules(self) -> None:
        manifest = install_manifest()  # all modules
        for src, dst, _v in manifest:
            assert (TEMPLATES_ROOT / src).is_file(), (
                f"manifest source does not exist under templates/: {src} "
                f"(-> {dst})"
            )
        dsts = {dst for _src, dst, _v in manifest}
        # Every core destination is present.
        for _src, dst in _CORE_MAPPINGS:
            assert dst in dsts, f"core dst missing from manifest: {dst}"
        # Every module's every spec destination is present.
        for specs in _MODULE_MAPPINGS.values():
            for spec in specs:
                assert spec.dst in dsts, f"module dst missing: {spec.dst}"

    def test_measurement_module_ownership(self) -> None:
        entries = {dst: (src, verbatim) for src, dst, verbatim in install_manifest(["claim-check", "documentation-plan"])}
        assert entries["dev/tools/_prose/counts.py"][1] is True
        assert entries["dev/tools/_prose/measurements.py"][1] is True
        assert "dev/tools/token_budget.py" not in entries
        assert "dev/tools/verify_counts.py" not in entries
        assert "dev/tools/measurements.py" not in entries
        assert entries["dev/.cairn/measurements.json"][1] is False
        unselected = {dst for _src, dst, _verbatim in install_manifest(["documentation-plan"])}
        assert not {"dev/tools/_prose/counts.py", "dev/tools/_prose/measurements.py",
                    "dev/.cairn/measurements.json"} & unselected

    def test_manifest_matches_actual_install(self, tmp_path: Path) -> None:
        """Scaffolding every module writes exactly the manifest's
        destinations -- the no-drift guarantee."""
        all_modules = sorted(_MODULE_MAPPINGS)
        cfg = tmp_path / "profile.yml"
        # Exercise the Python check alongside the other installed commands.
        cfg.write_text(
            "project_name: ManifestTest\ntest_command: pytest\n"
            "python_package: manifest_pkg\nforge: github\nmodules:\n"
            + "".join(f"  - {m}\n" for m in all_modules)
        )
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        for _src, dst, _v in install_manifest(all_modules, forge="github"):
            assert (tmp_path / dst).is_file(), (
                f"manifest lists {dst} but the scaffold did not write it"
            )

    def test_manifest_cli_needs_no_config(self) -> None:
        """`--manifest` is a read-only emit -- it must not require
        --config / --target."""
        rc = main(["--manifest", "--cairn-root", str(CAIRN_ROOT)])
        assert rc == 0

    def test_format_manifest_is_stable_and_tabbed(self) -> None:
        text = format_manifest()
        body = [ln for ln in text.splitlines() if not ln.startswith("#")]
        assert body, "manifest body is empty"
        for line in body:
            parts = line.split("\t")
            assert len(parts) == 3, f"bad manifest row: {line!r}"
            assert parts[2] in ("verbatim", "substituted")
        # Sorted by destination (column 0) for diff stability.
        dsts = [ln.split("\t")[0] for ln in body]
        assert dsts == sorted(dsts)


# ---------------------------------------------------------------------------
# Provenance warning
# ---------------------------------------------------------------------------

class TestProvenanceWarning:
    def _has_git(self) -> bool:
        try:
            subprocess.run(["git", "--version"], check=True,
                           capture_output=True)
            return True
        except (OSError, subprocess.SubprocessError):
            return False

    def test_non_git_source_is_silent(self, tmp_path: Path) -> None:
        # A plain directory (no .git) must degrade silently.
        assert git_provenance_warning(tmp_path) is None

    def _checkout(self, root: Path) -> None:
        _git(root, "init", "-q", "-b", "main")
        (root / "f.txt").write_text("hi\n")
        _git(root, "add", "-A")
        _git(root, "-c", "user.email=t@t.t", "-c", "user.name=t",
             "commit", "-qm", "init")

    def test_git_absent_in_marked_checkout_warns(self, tmp_path: Path,
                                                  monkeypatch) -> None:
        if not self._has_git():
            pytest.skip("git not available")
        self._checkout(tmp_path)
        empty = tmp_path / "empty-path"
        empty.mkdir()
        monkeypatch.setenv("PATH", str(empty))
        warning = git_provenance_warning(tmp_path)
        assert warning is not None and "install/PROVENANCE.md" in warning

    def test_present_but_unparseable_git_version_warns(self, tmp_path: Path,
                                                        monkeypatch) -> None:
        if not self._has_git():
            pytest.skip("git not available")
        self._checkout(tmp_path)
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "git"
        fake.write_text("#!/bin/sh\nprintf 'not a git version\\n'\n", encoding="utf-8")
        fake.chmod(0o700)
        monkeypatch.setenv("PATH", str(bin_dir))
        warning = git_provenance_warning(tmp_path)
        assert warning is not None and "install/PROVENANCE.md" in warning

    def test_malformed_checkout_confirmation_is_unavailable(
            self, tmp_path: Path, monkeypatch) -> None:
        from install._scaffold import install as install_impl

        completed = types.SimpleNamespace(state="completed", returncode=0)
        confirmation = types.SimpleNamespace(
            state="completed", returncode=0, stdout=b"FALSE\n")
        calls = []

        def run_git(_target, args, **kwargs):
            calls.append(args)
            return confirmation

        fake = types.SimpleNamespace(
            worktree_exclusions=lambda _target: (str(tmp_path),),
            read_version=lambda _target: completed,
            run_git=run_git,
        )
        monkeypatch.setattr(install_impl, "_git_read_helper", lambda: fake)
        warning = install_impl.git_provenance_warning(tmp_path)
        assert warning is not None and "install/PROVENANCE.md" in warning
        assert calls == [("rev-parse", "--is-inside-work-tree")]

    def test_dirty_untagged_source_warns(self, tmp_path: Path) -> None:
        if not self._has_git():
            pytest.skip("git not available")
        _git(tmp_path, "init", "-q", "-b", "main")
        (tmp_path / "f.txt").write_text("hi\n")
        _git(tmp_path, "add", "-A")
        _git(tmp_path, "-c", "user.email=t@t.t", "-c", "user.name=t",
             "commit", "-qm", "init")
        untagged = git_provenance_warning(tmp_path)
        # Exercise both causes, then clear the missing tag by tagging HEAD.
        (tmp_path / "f.txt").write_text("changed\n")
        warning = git_provenance_warning(tmp_path)
        _git(tmp_path, "tag", "v9.9.9")
        dirty = git_provenance_warning(tmp_path)
        assert all(item and str(tmp_path) in item for item in (warning, untagged, dirty))
        assert len({warning, untagged, dirty}) == 3

    def test_clean_tagged_source_is_silent(self, tmp_path: Path) -> None:
        if not self._has_git():
            pytest.skip("git not available")
        _git(tmp_path, "init", "-q", "-b", "main")
        (tmp_path / "f.txt").write_text("hi\n")
        _git(tmp_path, "add", "-A")
        _git(tmp_path, "-c", "user.email=t@t.t", "-c", "user.name=t",
             "commit", "-qm", "release")
        _git(tmp_path, "tag", "v9.9.9")
        assert git_provenance_warning(tmp_path) is None

    def test_changed_bytes_warn_even_if_status_reports_clean(self, tmp_path, monkeypatch):
        from install._scaffold import install as install_impl

        self._checkout(tmp_path)
        _git(tmp_path, "tag", "v9.9.9")
        (tmp_path / "f.txt").write_text("edited content\n")
        helper = install_impl._git_read_helper()
        original = helper.run_git

        def clean_status(target, args, **kwargs):
            if args == ("status", "--porcelain"):
                return types.SimpleNamespace(state="completed", returncode=0, stdout=b"")
            return original(target, args, **kwargs)

        monkeypatch.setattr(helper, "run_git", clean_status)
        monkeypatch.setattr(install_impl, "_git_read_helper", lambda: helper)
        warning = git_provenance_warning(tmp_path)
        assert warning is not None and "install/PROVENANCE.md" in warning
        (tmp_path / "f.txt").write_text("hi\n")
        assert git_provenance_warning(tmp_path) is None

    def test_nested_checkout_source_warns_unavailable(self, tmp_path):
        self._checkout(tmp_path)
        _git(tmp_path, "tag", "v9.9.9")
        nested = tmp_path / "nested"
        nested.mkdir()
        assert git_provenance_warning(tmp_path) is None
        warning = git_provenance_warning(nested)
        assert warning is not None and "install/PROVENANCE.md" in warning

    @pytest.mark.skipif(os.name == "nt", reason="Windows disallows a trailing space in a directory name")
    @pytest.mark.native("posix")
    def test_clean_tagged_source_with_trailing_space_is_silent(self, tmp_path):
        root = tmp_path / "source "
        root.mkdir()
        self._checkout(root)
        _git(root, "tag", "v9.9.9")
        assert git_provenance_warning(root) is None

    @pytest.mark.parametrize("name", [
        b"../escape", b".GiT/config", ".g\u200cit/config".encode(), b"bad\\name",
    ], ids=["parent", "admin", "admin-format-character", "backslash"])
    def test_invalid_listing_refuses_before_content_read(self, tmp_path, monkeypatch, name):
        from install._scaffold import install as install_impl

        self._checkout(tmp_path)
        _git(tmp_path, "tag", "v9.9.9")
        helper = install_impl._git_read_helper()
        original = helper.run_git

        seen = []

        def refuse_read(*args):
            pytest.fail("invalid listing reached a content read")

        def invalid_listing(target, args, **kwargs):
            if args[0] == "ls-tree":
                seen.append(True)
                monkeypatch.setattr(helper.files, "checked_bytes", refuse_read)
                return types.SimpleNamespace(state="completed", returncode=0,
                    stdout=b"100644 blob " + b"a" * 40 + b"\t" + name + b"\0")
            return original(target, args, **kwargs)

        monkeypatch.setattr(helper, "run_git", invalid_listing)
        monkeypatch.setattr(install_impl, "_git_read_helper", lambda: helper)
        warning = git_provenance_warning(tmp_path)
        assert warning is not None and "install/PROVENANCE.md" in warning
        assert seen

    def test_allow_dev_silences_warning_in_main(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """--allow-dev suppresses the warning even from a dirty/untagged
        cairn-root (the real Cairn dev tree this test runs in qualifies)."""
        target = tmp_path / "tgt"
        target.mkdir()
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: T\ntest_command: pytest\nmodules: []\n")
        rc = main([
            "--config", str(cfg), "--target", str(target),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        err = capsys.readouterr().err
        assert "provenance:" not in err
