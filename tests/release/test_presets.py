"""
Tests for the governance presets + the preset-merge engine.

Guards:
- install/scaffold.py
- install._scaffold.config.expand_preset
- install._scaffold.config.resolve_axes
- install._scaffold.config.load_config
- install._scaffold.config._can_staff_module
- install._scaffold.config.succeed_retired_modules
- install._scaffold.config._as_str_list
- install._scaffold.config._minimal_yaml_parse
- install._scaffold.config._yaml_load
- install._scaffold.config._MODULE_SUCCESSORS
- install._scaffold.config._MODULE_MAPPINGS
- install._scaffold.install.install_manifest
- install._scaffold.install.format_manifest
- install._scaffold.install.install_modules
- install._scaffold.install.install_core
- install._scaffold.install._install_one
- install._scaffold.install.install_onboarding
- install._scaffold.install._substitute_module_inventory
- install._scaffold.install._render_module_inventory
- install._scaffold.config.format_profile_summary
- install._scaffold.config._PRESETS
- install._scaffold.config._DEFAULT_ON_MODULES
- install._scaffold.cli.main
- install._scaffold.cli.build_arg_parser
- install/profiles/collaborative-team.yml
- install/profiles/high-rigor-legacy.yml
- install/profiles/scientific-project.yml
- install/profiles/scientific-team.yml
- install/profiles/solo-greenfield.yml
- docs/solo-legacy-recipe.md

Whole-file guard reasons:
install/scaffold.py — the test also starts the public wrapper as a standalone command.
install/profiles/solo-greenfield.yml — the preset test discovers this existing profile filename and uses its stem as a preset case.
install/profiles/collaborative-team.yml — the preset test discovers this existing profile filename and uses its stem as a preset case.
install/profiles/high-rigor-legacy.yml — the preset test discovers this existing profile filename and uses its stem as a preset case.
install/profiles/scientific-project.yml — the preset test discovers this existing profile filename and uses its stem as a preset case.
install/profiles/scientific-team.yml — the preset test discovers this existing profile filename and uses its stem as a preset case.
docs/solo-legacy-recipe.md — the documented worked profile is parsed as an example input.

Covers, per the executing plan (cairn-v0.2-p4-governance-presets):

* resolution (one test through ``--summary``): each shipped preset lists
  only shipped modules and keeps the default-on set; preset + modules_add /
  modules_remove both directions, **remove wins** on a same-module conflict;
  an explicit add of an unstaffable module installs with a warning; an
  adopter whose real agent-team can't staff the coordination modules gets
  none in the baseline (team profile wins); the overrides resolve the same
  with and without PyYAML.
* backward-compat: modules: alone = exact list; modules: [] = none;
  modules: + preset: = hard error; neither = default-on.
* profile summary: ``--summary`` shows preset + axes + roster + overrides +
  staffability warnings, and installs nothing.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

# Allow tests to import scaffold without installing a package.
from install.scaffold import (  # noqa: E402
    _DEFAULT_ON_MODULES,
    main,
)

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_DEFAULT_ON = set(_DEFAULT_ON_MODULES)

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


# ---------------------------------------------------------------------------
# Preset resolution, read through the public `--summary` entry
# ---------------------------------------------------------------------------

_SHIPPED_PRESETS = sorted(
    p.stem for p in (CAIRN_ROOT / "install" / "profiles").glob("*.yml")
)

#: Modules only a preset's gate table can bring in (never default-on).
_GATED_MODULES = (
    "dual-review", "model-selection",
    "doc-drift-prevention", "legacy-agent",
    "security-review", "dual-language-tests",
)

_NO_YAML_DRIVER = (
    "import sys\n"
    "sys.modules['yaml'] = None\n"
    "sys.path.insert(0, {root!r})\n"
    "from install.scaffold import main\n"
    "sys.exit(main(['--summary', '--config', {cfg!r}]))\n"
)


def _run_summary(tmp_path: Path, capsys, preset: str, extra: str = "",
                 *, no_yaml: bool = False):
    """Run ``scaffold.py --summary --config`` on a one-preset profile.

    Returns ``(exit status, roster ids, staffability warning lines, the
    summary lines outside the roster)``.  With ``no_yaml`` the run is a
    subprocess in which PyYAML cannot be imported."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    cfg = tmp_path / "profile.yml"
    cfg.write_text(
        f"project_name: T\npreset: {preset}\n{extra}", encoding="utf-8")
    if no_yaml:
        proc = subprocess.run(
            [sys.executable, "-c",
             _NO_YAML_DRIVER.format(root=str(CAIRN_ROOT), cfg=str(cfg))],
            capture_output=True, text=True, cwd=str(CAIRN_ROOT),
        )
        rc, out = proc.returncode, proc.stdout
    else:
        rc = main(["--summary", "--config", str(cfg)])
        out = capsys.readouterr().out
    roster: set[str] = set()
    other: list[str] = []
    in_roster = False
    for line in out.splitlines():
        if line == "Module roster (to install):":
            in_roster = True
        elif in_roster and line.startswith("  - "):
            roster.add(line[len("  - "):])
        else:
            in_roster = False
            other.append(line)
    warnings = [ln for ln in other if "[warn] staffability:" in ln]
    return rc, roster, warnings, other


_CASE_DEFAULTS = {
    "preset": "solo-greenfield", "extra": "",
    "add": (),      # modules the roster gains over the bare preset
    "drop": (),     # modules the roster loses against the bare preset
    "warned": (),   # modules named in a staffability warning
    "shown": (),    # names the summary must show outside the roster list
    "forbid": (),   # modules that must not be in the roster at all
    "no_yaml": False,
}

_OVERRIDES = (
    "agent_team: single\n"
    "modules_add:\n  - examples-gallery\n"
    "modules_remove:\n  - security-review\n"
)

_PRESET_CASES = [
    pytest.param({**_CASE_DEFAULTS, "preset": name,
                  "forbid": _GATED_MODULES if name == "solo-greenfield" else ()},
                 id=f"{name}-alone")
    for name in _SHIPPED_PRESETS
] + [
    pytest.param({**_CASE_DEFAULTS,
                  "extra": "agent_team: concurrent-multi-type\n",
                  "add": ("dual-review",)},
                 id="team-axis-override-adds-dual-review"),
    pytest.param({**_CASE_DEFAULTS,
                  "extra": "modules_remove:\n  - testing-discipline\n",
                  "drop": ("test-graph",), "shown": ("test-graph",)},
                 id="a-retired-module-name-reads-as-its-successor"),
    pytest.param({**_CASE_DEFAULTS, "preset": "collaborative-team",
                  "extra": "agent_team: single\n",
                  "drop": ("dual-review",)},
                 id="single-agent-team-wins-over-the-preset"),
    pytest.param({**_CASE_DEFAULTS, "preset": "high-rigor-legacy",
                  "extra": "modules_remove:\n  - security-review\n",
                  "drop": ("security-review",), "shown": ("security-review",)},
                 id="remove-drops-a-baseline-module"),
    pytest.param({**_CASE_DEFAULTS,
                  "extra": ("modules_add:\n  - security-review\n"
                            "modules_remove:\n  - security-review\n"),
                  "shown": ("security-review",)},
                 id="remove-wins-over-add"),
    pytest.param({**_CASE_DEFAULTS,
                  "extra": "modules_remove:\n  - reflections\n",
                  "drop": ("reflections",), "shown": ("reflections",)},
                 id="default-on-removal-is-allowed-and-shown"),
    pytest.param({**_CASE_DEFAULTS,
                  "extra": "modules_add:\n  - dual-review\n",
                  "add": ("dual-review",), "warned": ("dual-review",)},
                 id="unstaffable-add-installs-with-a-warning"),
    pytest.param({**_CASE_DEFAULTS, "preset": "high-rigor-legacy",
                  "extra": _OVERRIDES, "add": ("examples-gallery",),
                  "drop": ("security-review", "dual-review"),
                  "shown": ("security-review",)},
                 id="overrides-together"),
    pytest.param({**_CASE_DEFAULTS, "preset": "high-rigor-legacy",
                  "extra": _OVERRIDES, "add": ("examples-gallery",),
                  "drop": ("security-review", "dual-review"),
                  "shown": ("security-review",), "no_yaml": True},
                 id="overrides-together-without-pyyaml"),
]




# ---------------------------------------------------------------------------
# Backward-compat + main()-level contract
# ---------------------------------------------------------------------------

class TestBackwardCompat:
    def _write(self, tmp_path: Path, text: str) -> Path:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(text)
        return cfg

    def test_modules_alone_is_exact_list(self, tmp_path: Path) -> None:
        cfg = self._write(
            tmp_path,
            "project_name: T\nmodules:\n  - reflections\n  - dual-review\n",
        )
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        assert (tmp_path / "dev" / "modules" / "reflections.md").is_file()
        assert (tmp_path / "dev" / "modules" / "dual-review.md").is_file()
        # An exact list does not pull in the other default-on modules.
        assert not (
            tmp_path / "dev" / "modules" / "lifecycle-metrics.md"
        ).is_file()

    def test_modules_empty_installs_none(self, tmp_path: Path) -> None:
        cfg = self._write(tmp_path, "project_name: T\nmodules: []\n")
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        mdir = tmp_path / "dev" / "modules"
        assert [p.name for p in mdir.glob("*.md")] == ["README.md"]
        assert "<!-- cairn:module id=" not in (mdir / "README.md").read_text()


    def test_preset_install_writes_roster(self, tmp_path: Path) -> None:
        cfg = self._write(
            tmp_path, "project_name: T\npreset: collaborative-team\n",
        )
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 0
        mdir = tmp_path / "dev" / "modules"
        for m in ("work-intents", "dual-review", "test-graph"):
            assert (mdir / f"{m}.md").is_file(), m


# ---------------------------------------------------------------------------
# Profile summary
# ---------------------------------------------------------------------------



# ---------------------------------------------------------------------------
# The solo-legacy adopter recipe (docs/solo-legacy-recipe.md) -- pins the
# recipe's central claim (copy-pasteability, not just resolver math) and
# documents the finding-2 behavior it routes around, per the
# Solo legacy adopter preset.
# ---------------------------------------------------------------------------

_SOLO_LEGACY_RECIPE = (
    CAIRN_ROOT / "docs" / "solo-legacy-recipe.md"
)
_SOLO_LEGACY_MARKER = "<!-- solo-legacy-recipe: canonical-profile -->"


def _extract_marked_yaml(text: str, marker: str) -> str:
    """Locate `marker`, then the single fenced ```yaml block immediately
    following it. Fails loudly (not a silent first/last-fence pick) if the
    marker or the fence is missing or duplicated -- a doc that ends up with
    a second, contrasting YAML example (e.g. for a "why not the naive
    override" callout) must not be picked up by accident."""
    assert text.count(marker) == 1, (
        f"expected exactly one {marker!r} in the recipe, found "
        f"{text.count(marker)}"
    )
    rest = text[text.index(marker) + len(marker):]
    fence_start = rest.index("```yaml") + len("```yaml")
    fence_end = rest.index("```", fence_start)
    return rest[fence_start:fence_end].lstrip("\n")
