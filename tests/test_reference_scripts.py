"""
Tests for the reference-script install + generalization.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_modules
- install._scaffold.install._install_one
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.config.module_specs
- install._scaffold.config.reference_script_token_defaults
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.upgrade._write_stage
- install._scaffold.upgrade._apply_upgrade
- dev/release/security_check.py::scan_targets
- templates/modules/team-gated/_prose/claims.py
- templates/modules/team-gated/intent.py
- templates/modules/team-gated/_intent/__init__.py
- templates/modules/team-gated/_intent/cli.py
- templates/modules/team-gated/_intent/conflict.py
- templates/modules/team-gated/_intent/hooks.py
- templates/modules/team-gated/_intent/identity.py
- templates/modules/team-gated/_intent/record_io.py
- templates/modules/team-gated/_intent/shared.py
- templates/modules/team-gated/_prose/tracked.py
- templates/modules/team-gated/_prose/links.py
- templates/modules/team-gated/_prose/markdown.py
- templates/modules/team-gated/_prose/snippets.py
- templates/modules/team-gated/security.py
- templates/modules/team-gated/_security/core/__init__.py
- templates/modules/team-gated/_security/core/loading.py
- templates/modules/team-gated/_security/content/__init__.py
- templates/modules/team-gated/_security/content/text.py
- templates/modules/team-gated/_security/content/selection.py
- templates/modules/team-gated/_security/content/report.py
- templates/modules/team-gated/prose.py
- templates/modules/team-gated/_prose/__init__.py
- templates/modules/team-gated/_prose/diff.py
- templates/modules/team-gated/_prose/replace.py
- templates/modules/team-gated/_security/sweep/*.py
- templates/modules/team-gated/_security/audit/__init__.py
- templates/modules/team-gated/_security/audit/preflight.py
- templates/modules/team-gated/_security/audit/tools.py
- templates/modules/team-gated/_security/verify/__init__.py
- templates/modules/team-gated/_security/verify/registry.py
- templates/modules/team-gated/_security/verify/binding.py
- templates/modules/team-gated/_security/verify/child.py
- templates/modules/team-gated/_security/verify/results.py
- templates/modules/team-gated/_security/languages/__init__.py
- templates/modules/team-gated/_security/languages/python/__init__.py
- templates/modules/team-gated/_security/languages/python/packages.py
- templates/modules/team-gated/_security/languages/python/bandit.py
- templates/modules/team-gated/_security/languages/python/dependencies.py
- templates/modules/team-gated/_security/network/__init__.py
- templates/modules/team-gated/_security/network/engine.py
- templates/modules/team-gated/_security/network/net.py
- templates/modules/team-gated/_security/network/policy.py
- templates/modules/team-gated/_security/network/report.py
- templates/modules/team-gated/_security/network/api.py
- templates/modules/team-gated/_security/network/web.py
- templates/modules/team-gated/architecture.py
- templates/modules/default-on/scanner-check-allow.json
- templates/modules/team-gated/_prose/claims.py::check_file
- templates/modules/team-gated/prose.py::load_command
- templates/modules/team-gated/prose.py::main

Whole-file guard reasons:
templates/modules/team-gated/_prose/claims.py — copy
templates/modules/team-gated/intent.py — copy
templates/modules/team-gated/_intent/__init__.py — copy
templates/modules/team-gated/_intent/cli.py — copy
templates/modules/team-gated/_intent/conflict.py — copy
templates/modules/team-gated/_intent/hooks.py — copy
templates/modules/team-gated/_intent/identity.py — copy
templates/modules/team-gated/_intent/record_io.py — copy
templates/modules/team-gated/_intent/shared.py — copy
templates/modules/team-gated/_prose/tracked.py — copy
templates/modules/team-gated/_prose/links.py — copy
templates/modules/team-gated/_prose/markdown.py — copy
templates/modules/team-gated/_prose/snippets.py — copy
templates/modules/team-gated/security.py — copy
templates/modules/team-gated/_security/core/__init__.py — copy
templates/modules/team-gated/_security/core/loading.py — copy
templates/modules/team-gated/_security/content/__init__.py — copy
templates/modules/team-gated/_security/content/text.py — copy
templates/modules/team-gated/_security/content/selection.py — copy
templates/modules/team-gated/_security/content/report.py — copy
templates/modules/team-gated/prose.py — copy
templates/modules/team-gated/_prose/__init__.py — copy
templates/modules/team-gated/_prose/diff.py — copy
templates/modules/team-gated/_prose/replace.py — copy
templates/modules/team-gated/_security/sweep/*.py — copy
templates/modules/team-gated/_security/audit/__init__.py — copy
templates/modules/team-gated/_security/audit/preflight.py — copy
templates/modules/team-gated/_security/audit/tools.py — copy
templates/modules/team-gated/_security/verify/__init__.py — copy
templates/modules/team-gated/_security/verify/registry.py — copy
templates/modules/team-gated/_security/verify/binding.py — copy
templates/modules/team-gated/_security/verify/child.py — copy
templates/modules/team-gated/_security/verify/results.py — copy
templates/modules/team-gated/_security/languages/__init__.py — copy
templates/modules/team-gated/_security/languages/python/__init__.py — copy
templates/modules/team-gated/_security/languages/python/packages.py — copy
templates/modules/team-gated/_security/languages/python/bandit.py — copy
templates/modules/team-gated/_security/languages/python/dependencies.py — copy
templates/modules/team-gated/_security/network/__init__.py — copy
templates/modules/team-gated/_security/network/engine.py — copy
templates/modules/team-gated/_security/network/net.py — copy
templates/modules/team-gated/_security/network/policy.py — copy
templates/modules/team-gated/_security/network/report.py — copy
templates/modules/team-gated/_security/network/api.py — copy
templates/modules/team-gated/_security/network/web.py — copy
templates/modules/team-gated/architecture.py — copy
templates/modules/default-on/scanner-check-allow.json — copy

Covers, per the executing plan (cairn-v0.2-p1-reference-scripts):
* install-path: scripts land verbatim in scripts/ + tools/; the .md
  doctrine lands in dev/modules/; skip-if-exists / --force respected.
* a verbatim-installed script produces no spurious unfilled-token /
  block-slot warnings.
* the install destination agrees with the default command token.
* generalization gate (load-bearing): both installed scripts RUN against
  a fresh non-modflow_tools target.
* E: the file-scoped external-path allowance exempts case-study-style
  files; a genuine broken local path still flags.
* the installed scripts are standard-library only.
"""

from __future__ import annotations

import ast
import runpy
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

# Allow tests to import scaffold without installing a package.
from install.scaffold import (  # noqa: E402
    _MODULE_MAPPINGS,
    _emit_lock_yaml,
    install_modules,
    main,
    read_lockfile,
    reference_script_token_defaults,
)
from dev.release.security_check import scan_targets  # noqa: E402

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"

# Default-on reference-script modules + their (verbatim src, dst).
_SCRIPT_MODULES = {
    "claim-check": (
        "team-gated/_prose/claims.py", "dev/tools/_prose/claims.py",
    ),
    # This dict allows only ONE (src, dst) per module name, so it models
    # the 1:1 case.  A module shipping several scripts belongs in
    # _MULTI_SCRIPT_MODULES below instead.
}


# Multi-script modules: modules that ship more than one verbatim
# script.  Verified by an explicit test below (not by the
# _SCRIPT_MODULES parametrize machinery, which assumes 1:1).
#: Modules shipping more than one verbatim script.  An EMPTY dict here does
#: not mean "no such module" -- it means the parametrize below has no cases,
#: so pytest skips the class and the property goes unchecked while the suite
#: still reads green.  It was empty for exactly that reason once, after the
#: module it named was retired and nothing took its place.
_MULTI_SCRIPT_MODULES: dict[str, list[tuple[str, str]]] = {
    "claim-check": [
        ("team-gated/_prose/claims.py", "dev/tools/_prose/claims.py"),
    ],
    "work-intents": [
        ("team-gated/intent.py", "dev/tools/intent.py"),
        ("team-gated/_intent/__init__.py", "dev/tools/_intent/__init__.py"),
        ("team-gated/_intent/shared.py", "dev/tools/_intent/shared.py"),
        ("team-gated/_intent/record_io.py", "dev/tools/_intent/record_io.py"),
        ("team-gated/_intent/identity.py", "dev/tools/_intent/identity.py"),
        ("team-gated/_intent/conflict.py", "dev/tools/_intent/conflict.py"),
        ("team-gated/_intent/hooks.py", "dev/tools/_intent/hooks.py"),
        ("team-gated/_intent/cli.py", "dev/tools/_intent/cli.py"),
    ],
    "doc-drift-prevention": [
        ("team-gated/_prose/tracked.py", "dev/tools/_prose/tracked.py"),
        ("team-gated/_prose/links.py", "dev/tools/_prose/links.py"),
        ("team-gated/_prose/markdown.py", "dev/tools/_prose/markdown.py"),
        ("team-gated/_prose/snippets.py", "dev/tools/_prose/snippets.py"),
    ],
    "content-security": [
        ("team-gated/security.py", "dev/tools/security.py"),
        ("team-gated/_security/core/__init__.py", "dev/tools/_security/core/__init__.py"),
        ("team-gated/_security/core/loading.py", "dev/tools/_security/core/loading.py"),
        ("team-gated/_security/content/__init__.py", "dev/tools/_security/content/__init__.py"),
        ("team-gated/_security/content/text.py", "dev/tools/_security/content/text.py"),
        ("team-gated/_security/content/selection.py", "dev/tools/_security/content/selection.py"),
        ("team-gated/_security/content/report.py", "dev/tools/_security/content/report.py"),
        ("team-gated/prose.py", "dev/tools/prose.py"),
        ("team-gated/_prose/__init__.py", "dev/tools/_prose/__init__.py"),
        ("team-gated/_prose/diff.py", "dev/tools/_prose/diff.py"),
        ("team-gated/_prose/replace.py", "dev/tools/_prose/replace.py"),
    ],
    "security": [
        ("team-gated/_security/sweep/__init__.py", "dev/tools/_security/sweep/__init__.py"),
        ("team-gated/_security/sweep/policy.py", "dev/tools/_security/sweep/policy.py"),
        ("team-gated/_security/sweep/workspace.py", "dev/tools/_security/sweep/workspace.py"),
        ("team-gated/_security/sweep/git.py", "dev/tools/_security/sweep/git.py"),
        ("team-gated/_security/sweep/results.py", "dev/tools/_security/sweep/results.py"),
        ("team-gated/_security/sweep/compatibility.py", "dev/tools/_security/sweep/compatibility.py"),
        ("team-gated/_security/audit/__init__.py", "dev/tools/_security/audit/__init__.py"),
        ("team-gated/_security/audit/preflight.py", "dev/tools/_security/audit/preflight.py"),
        ("team-gated/_security/audit/tools.py", "dev/tools/_security/audit/tools.py"),
        ("team-gated/_security/verify/__init__.py", "dev/tools/_security/verify/__init__.py"),
        ("team-gated/_security/verify/registry.py", "dev/tools/_security/verify/registry.py"),
        ("team-gated/_security/verify/binding.py", "dev/tools/_security/verify/binding.py"),
        ("team-gated/_security/verify/child.py", "dev/tools/_security/verify/child.py"),
        ("team-gated/_security/verify/results.py", "dev/tools/_security/verify/results.py"),
        ("team-gated/_security/languages/__init__.py", "dev/tools/_security/languages/__init__.py"),
        ("team-gated/_security/languages/python/__init__.py", "dev/tools/_security/languages/python/__init__.py"),
        ("team-gated/_security/languages/python/packages.py", "dev/tools/_security/languages/python/packages.py"),
        ("team-gated/_security/languages/python/bandit.py", "dev/tools/_security/languages/python/bandit.py"),
        ("team-gated/_security/languages/python/dependencies.py", "dev/tools/_security/languages/python/dependencies.py"),
        ("team-gated/_security/network/__init__.py", "dev/tools/_security/network/__init__.py"),
        ("team-gated/_security/network/engine.py", "dev/tools/_security/network/engine.py"),
        ("team-gated/_security/network/net.py", "dev/tools/_security/network/net.py"),
        ("team-gated/_security/network/policy.py", "dev/tools/_security/network/policy.py"),
        ("team-gated/_security/network/report.py", "dev/tools/_security/network/report.py"),
        ("team-gated/_security/network/api.py", "dev/tools/_security/network/api.py"),
        ("team-gated/_security/network/web.py", "dev/tools/_security/network/web.py"),
    ],
    "architecture-review": [
        ("team-gated/architecture.py", "dev/tools/architecture.py"),
        ("team-gated/_prose/markdown.py", "dev/tools/_prose/markdown.py"),
    ],
}

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _scaffold(target: Path, modules: list[str]) -> int:
    """Scaffold the selected modules through the public installer."""
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: GenTest\ntest_command: pytest\nmodules:\n"
        + "".join(f"  - {m}\n" for m in modules)
    )
    return main(
        ["--config", str(cfg), "--target", str(target),
         "--cairn-root", str(CAIRN_ROOT)]
    )


def _remove_scanner_seed_from_locked_install(target: Path) -> Path:
    """Model an older selected-module install before the settings mapping."""
    dst_rel = "dev/.cairn/scanner-check-allow.json"
    lock = read_lockfile(target)
    assert lock is not None
    records = [record for record in lock["files"] if record["dst"] == dst_rel]
    assert len(records) == 1
    record = records[0]
    lock["files"] = [item for item in lock["files"] if item["dst"] != dst_rel]
    (target / "dev/.cairn/cairn-lock.yml").write_text(
        _emit_lock_yaml(lock), encoding="utf-8")
    (target / record["base_cache"]).unlink()
    seed = target / dst_rel
    seed.unlink()
    return seed


def _installed_claims(target: Path) -> ModuleType:
    launcher = runpy.run_path(str(target / "dev/tools/prose.py"))
    return launcher["load_command"]("claims")


_SAMPLE_PROPOSAL = (
    "# Sample proposal\n\n"
    "**Author**: Alice (Strategy)\n"
    "**Date opened**: 2026-05-01\n"
    "**Status**: accepted\n\n"
    "## Review -- Bob (External Reviewer) -- 2026-05-02\n\n"
    "* **[P1]** a finding\n"
    "* **[P2]** another finding\n\n"
    "## Decision -- Carol -- 2026-05-03\n\n"
    "Accept.\n"
)


# ---------------------------------------------------------------------------
# Multi-script-module install assertion
# ---------------------------------------------------------------------------


class TestMultiScriptModules:
    """A module that ships more than one verbatim script needs the
    scaffold to install ALL of them.

    The standard parametrize over `_SCRIPT_MODULES` allows one (src, dst)
    per module name, so it covers the 1:1 case only -- a module whose
    second script silently failed to install would pass it.
    """

    @pytest.mark.parametrize("module_name", sorted(_MULTI_SCRIPT_MODULES))
    def test_upgrade_adds_missing_files_for_selected_module(
        self, tmp_path: Path, module_name: str,
    ) -> None:
        """A prior lock for this selected module can gain current files."""
        assert _scaffold(tmp_path, [module_name]) == 0
        lock = read_lockfile(tmp_path)
        assert lock is not None
        assert module_name in lock["modules"]
        expected = _MULTI_SCRIPT_MODULES[module_name]
        expected_dsts = {dst for _src, dst in expected}
        original_records = lock["files"]
        assert expected_dsts <= {record["dst"] for record in original_records}

        records = {record["dst"]: record for record in original_records}
        for src_rel, dst_rel in expected:
            installed = tmp_path / dst_rel
            source = TEMPLATES_ROOT / "modules" / src_rel
            assert installed.is_file(), (
                f"{dst_rel} not installed (module={module_name})"
            )
            assert installed.read_bytes() == source.read_bytes(), (
                f"{dst_rel} differs from template source -- not verbatim"
            )
            assert dst_rel in records, f"{dst_rel} missing from lockfile"
            assert records[dst_rel]["src"] == f"modules/{src_rel}"
            assert records[dst_rel]["dst"] == dst_rel

        # Model an older selected-module install whose entries are not yet in
        # the lock or adopter tree; profile and module selection stay intact.
        lock["files"] = [
            record for record in original_records
            if record["dst"] not in expected_dsts
        ]
        lock_path = tmp_path / "dev" / ".cairn" / "cairn-lock.yml"
        lock_path.write_text(_emit_lock_yaml(lock), encoding="utf-8")
        for dst in expected_dsts:
            (tmp_path / dst).unlink()
        (tmp_path / "dev" / ".cairn" / "profile.yml").write_text(
            (tmp_path / "profile.yml").read_text(), encoding="utf-8")

        upgrade = ["upgrade", "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT)]
        assert main(upgrade + ["--stage"]) == 0
        assert main(upgrade + ["--apply"]) == 0

        updated = read_lockfile(tmp_path)
        assert updated is not None
        assert module_name in updated["modules"]
        records = {record["dst"]: record for record in updated["files"]}
        for src_rel, dst_rel in expected:
            source = TEMPLATES_ROOT / "modules" / src_rel
            installed = tmp_path / dst_rel
            assert installed.is_file(), f"upgrade omitted {dst_rel}"
            assert installed.read_bytes() == source.read_bytes()
            assert records[dst_rel]["src"] == f"modules/{src_rel}"
            assert records[dst_rel]["dst"] == dst_rel

    def test_all_expected_sources_are_scan_targets(self) -> None:
        targets = set(scan_targets())
        assert "install/labels.py" in targets
        for pairs in _MULTI_SCRIPT_MODULES.values():
            for src_rel, _dst_rel in pairs:
                assert f"templates/modules/{src_rel}" in targets


# ---------------------------------------------------------------------------
# Install-path (verbatim): warning cleanliness + destination/token agreement
# ---------------------------------------------------------------------------

class TestInstallPath:
    def test_verbatim_install_no_spurious_token_or_slot_warnings(
        self, tmp_path: Path
    ) -> None:
        """A verbatim-installed script's InstallResult carries empty
        unfilled-token and block-slot lists -- a code file's braces must
        not be scanned as template tokens / slots."""
        (tmp_path / "dev" / "modules").mkdir(parents=True)
        results = install_modules(
            TEMPLATES_ROOT, tmp_path, {}, ["claim-check"]
        )
        script_results = [
            r for r in results if str(r[0]).endswith(".py")
        ]
        assert script_results, "no .py scripts installed"
        for dst, unfilled, slots, _status in script_results:
            assert unfilled == [], f"{dst} reported unfilled tokens {unfilled}"
            assert slots == [], f"{dst} reported block slots {slots}"

    def test_rerun_skips_existing_script(self, tmp_path: Path) -> None:
        """Skip-if-exists protects an edited script on re-scaffold."""
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        installed = tmp_path / "dev" / "tools" / "_prose" / "claims.py"
        edited = installed.read_text() + "\n# adopter edit\n"
        installed.write_text(edited)
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        assert installed.read_text() == edited, (
            "re-scaffold without --force clobbered an edited script"
        )

    def test_force_overwrites_script(self, tmp_path: Path) -> None:
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        installed = tmp_path / "dev" / "tools" / "_prose" / "claims.py"
        installed.write_text("# stale\n")
        cfg = tmp_path / "profile.yml"
        assert main(
            ["--config", str(cfg), "--target", str(tmp_path),
             "--cairn-root", str(CAIRN_ROOT), "--force"]
        ) == 0
        source = TEMPLATES_ROOT / "modules" / "team-gated" / "_prose" / "claims.py"
        assert installed.read_bytes() == source.read_bytes()

    def test_command_token_agrees_with_install_dst(self) -> None:
        """The default command-token value points at the exact path
        the scaffold installs the script to."""
        defaults = reference_script_token_defaults(
            ["claim-check"]
        )
        assert defaults["claim_check_command"] == "python dev/tools/prose.py claims"
        assert reference_script_token_defaults([]) == {}
        assert any(spec.dst == "dev/tools/prose.py" and spec.verbatim
                   for spec in _MODULE_MAPPINGS["content-security"])

    def test_documentation_plan_installs_editable_scanner_seed(
        self, tmp_path: Path,
    ) -> None:
        """The documentation module owns one editable, cached settings seed."""
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        src = TEMPLATES_ROOT / "modules/default-on/scanner-check-allow.json"
        dst_rel = "dev/.cairn/scanner-check-allow.json"
        dst = tmp_path / dst_rel
        assert dst.read_bytes() == src.read_bytes()

        lock = read_lockfile(tmp_path)
        assert lock is not None
        records = {record["dst"]: record for record in lock["files"]}
        record = records[dst_rel]
        assert record["src"] == "modules/default-on/scanner-check-allow.json"
        assert record["verbatim"] is False
        assert record["base_cache"] == f"dev/.cairn/base/{dst_rel}"
        assert (tmp_path / record["base_cache"]).read_bytes() == src.read_bytes()

        customized = json.loads(dst.read_text(encoding="utf-8"))
        customized["links"][0]["reason"] = "Adopter-owned explanation."
        customized_text = json.dumps(customized, indent=2) + "\n"
        dst.write_text(customized_text, encoding="utf-8")
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        assert dst.read_text(encoding="utf-8") == customized_text

    def test_documentation_plan_upgrade_adds_missing_scanner_seed(
        self, tmp_path: Path,
    ) -> None:
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        seed = _remove_scanner_seed_from_locked_install(tmp_path)
        upgrade = ["upgrade", "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT)]
        assert main(upgrade + ["--stage"]) == 0
        assert main(upgrade + ["--apply"]) == 0
        source = TEMPLATES_ROOT / "modules/default-on/scanner-check-allow.json"
        assert seed.read_bytes() == source.read_bytes()

    def test_documentation_plan_occupied_scanner_seed_stays_untouched(
        self, tmp_path: Path,
    ) -> None:
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        seed = _remove_scanner_seed_from_locked_install(tmp_path)
        seed.write_text("adopter-owned bytes\n", encoding="utf-8")
        upgrade = ["upgrade", "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT)]
        assert main(upgrade + ["--stage"]) == 0
        assert main(upgrade + ["--apply"]) != 0
        assert seed.read_text(encoding="utf-8") == "adopter-owned bytes\n"

    def test_documentation_plan_explicit_ref_blocks_seed_addition(
        self, tmp_path: Path,
    ) -> None:
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        seed = _remove_scanner_seed_from_locked_install(tmp_path)
        upgrade = ["upgrade", "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT), "--to", "HEAD"]
        assert main(upgrade + ["--stage"]) == 0
        assert main(upgrade + ["--apply"]) != 0
        assert not seed.exists()

    def test_documentation_plan_upgrade_preserves_customized_scanner_seed(
        self, tmp_path: Path,
    ) -> None:
        assert _scaffold(tmp_path, ["documentation-plan"]) == 0
        settings_path = tmp_path / "dev/.cairn/scanner-check-allow.json"
        settings = json.loads(settings_path.read_text(encoding="utf-8"))
        settings["links"][0]["reason"] = "Adopter-maintained explanation."
        customized = json.dumps(settings, indent=2) + "\n"
        settings_path.write_text(customized, encoding="utf-8")

        upgrade = ["upgrade", "--target", str(tmp_path),
                   "--cairn-root", str(CAIRN_ROOT)]
        assert main(upgrade + ["--stage"]) == 0
        assert main(upgrade + ["--apply"]) == 0
        assert settings_path.read_text(encoding="utf-8") == customized


# ---------------------------------------------------------------------------
# Generalization gate (load-bearing): the installed scripts RUN against a
# fresh non-modflow_tools target.
# ---------------------------------------------------------------------------

class TestGeneralizationGate:
    def test_installed_claim_check_runs_on_target(
        self, tmp_path: Path
    ) -> None:
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        # A planted broken local path (dev/ exists in the scaffolded
        # target) must hard-flag.
        broken = tmp_path / "broken.md"
        broken.write_text("See `dev/does-not-exist.md` for details.\n")
        result = subprocess.run(
            [sys.executable, str(tmp_path / "dev" / "tools" / "prose.py"), "claims",
             str(broken), "--root", str(tmp_path)],
            cwd=tmp_path, text=True, capture_output=True, check=False,
        )
        assert result.returncode == 1, result.stdout + result.stderr
        assert "dev/does-not-exist.md" in result.stderr
        cc = _installed_claims(tmp_path)
        # A marker-exempt forward reference must clear.
        marked = tmp_path / "marked.md"
        marked.write_text(
            "Proposed paths: `dev/future-thing.md`.\n"
        )
        res2 = cc.check_file(marked, tmp_path)
        assert res2.hard_flags == [], (
            f"marker-exempt path was flagged: {res2.hard_flags}"
        )



# ---------------------------------------------------------------------------
# Mixed / upper-case author names in slug pairing
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# Line-bounds (path:N) negative / boundary coverage
# ---------------------------------------------------------------------------

class TestLineBoundsChecking:
    def _cc(self, tmp_path: Path) -> ModuleType:
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        return _installed_claims(tmp_path)

    def test_valid_line_citation_resolves(self, tmp_path: Path) -> None:
        cc = self._cc(tmp_path)
        doc = tmp_path / "doc.md"
        doc.write_text("See `dev/missing.md:1` for the rule.\n")
        res = cc.check_file(doc, tmp_path)
        assert any(f.kind == "line-bounds" for f in res.hard_flags), (
            f"line citation to a missing file not flagged: {res.hard_flags}"
        )

        (tmp_path / "dev" / "sample.md").write_text("a\nb\nc\n")
        doc.write_text("See `dev/sample.md:2` for the rule.\n")
        res = cc.check_file(doc, tmp_path)
        assert res.hard_flags == [], (
            f"in-bounds line citation was flagged: {res.hard_flags}"
        )

        doc.write_text("See `dev/sample.md:100`.\n")
        res = cc.check_file(doc, tmp_path)
        assert any(f.kind == "line-bounds" for f in res.hard_flags), (
            f"out-of-bounds line citation not flagged: {res.hard_flags}"
        )

# ---------------------------------------------------------------------------
# E -- file-scoped external-path allowance
# ---------------------------------------------------------------------------

class TestExternalPathAllowance:
    def test_case_study_external_paths_exempt_with_allowance(
        self, tmp_path: Path
    ) -> None:
        assert _scaffold(tmp_path, ["claim-check"]) == 0
        cc = _installed_claims(tmp_path)
        normal = tmp_path / "normal.md"
        normal.write_text("See `dev/missing.md`.\n")
        res = cc.check_file(
            normal, tmp_path, external_allow=["case-studies/*.md"])
        assert any(f.kind == "path" for f in res.hard_flags), (
            "a genuine broken local path must still flag under an "
            "unrelated allowance"
        )

        (tmp_path / "case-studies").mkdir()
        # A path whose first segment collides with a real local
        # top-level dir (dev/) but does not resolve -- an external repo's
        # path described in a case study.
        cs = tmp_path / "case-studies" / "external.md"
        cs.write_text(
            "The other repo keeps its board at `dev/their-board.md`.\n"
        )
        flagged = cc.check_file(cs, tmp_path)
        assert any(f.kind == "path" for f in flagged.hard_flags), (
            "without the allowance, a colliding external path must flag"
        )
        cleared = cc.check_file(
            cs, tmp_path, external_allow=["case-studies/*.md"])
        assert cleared.hard_flags == [], (
            f"the allowance did not exempt the case-study path: "
            f"{cleared.hard_flags}"
        )

# ---------------------------------------------------------------------------
# Dependency gate (stdlib-only)
# ---------------------------------------------------------------------------

class TestDependencyGate:
    @pytest.mark.parametrize("module_name", sorted(_SCRIPT_MODULES))
    def test_installed_script_is_stdlib_only(
        self, tmp_path: Path, module_name: str
    ) -> None:
        """The installed script imports only the standard library, so it
        never fails with ModuleNotFoundError in a bare target.  If a
        third-party dep is ever introduced, this test forces the scaffold
        to declare / contribute it."""
        assert _scaffold(tmp_path, [module_name]) == 0
        src_rel, dst_rel = _SCRIPT_MODULES[module_name]
        installed = tmp_path / dst_rel
        source = TEMPLATES_ROOT / "modules" / src_rel
        assert installed.is_file(), f"{dst_rel} not installed"
        assert installed.read_bytes() == source.read_bytes(), (
            f"{dst_rel} differs from template source -- not verbatim"
        )
        assert (tmp_path / "dev" / "modules" / f"{module_name}.md").is_file()
        tree = ast.parse(installed.read_text())
        top_modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.level == 0 and node.module:
                    top_modules.add(node.module.split(".")[0])
        stdlib = set(sys.stdlib_module_names)
        non_stdlib = {m for m in top_modules if m not in stdlib}
        assert non_stdlib == set(), (
            f"{dst_rel} imports non-stdlib module(s): {sorted(non_stdlib)}"
        )


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------



