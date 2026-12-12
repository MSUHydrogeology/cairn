"""Mac development checks for installer guidance, profiles and wrapper retirement.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.fan_out_skills
- install._scaffold.install.install_skills
- install._scaffold.install.load_vendor_targets
- install._scaffold.install.print_report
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
- install._scaffold.cli.build_arg_parser
- install/profiles/collaborative-team.yml
- install/profiles/high-rigor-legacy.yml
- install/profiles/scientific-project.yml
- install/profiles/scientific-team.yml
- install/profiles/solo-greenfield.yml
- docs/solo-legacy-recipe.md
- install._scaffold.config._KNOWN_VENDOR_WRAPPERS
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._cmd_upgrade
- install._scaffold.upgrade._commit_lock_and_caches
- install._scaffold.upgrade._writeset_dirty_collisions
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade._cmd_retire_wrapper
- install._scaffold.upgrade._wrapper_retired
- install._scaffold.upgrade._resolve_vendor_wrapper
- install._scaffold.upgrade._linked_vendor_wrapper_names
- install._scaffold.upgrade._wrapper_record_fits
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.upgrade._print_upgrade_report
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install/verify_integrity.py
- templates/core/VENDOR.md

Whole-file guard reasons:
install/scaffold.py — the profile recipe and fallback cases import the wrapper in a fresh interpreter and call its public summary command.
install/profiles/solo-greenfield.yml — the shipped profile itself is an input to the install and summary checks.
install/profiles/collaborative-team.yml — the shipped profile itself is an input to the install and summary checks.
install/profiles/high-rigor-legacy.yml — the shipped profile itself is an input to the install and summary checks.
install/profiles/scientific-project.yml — the shipped project profile is a public selection.
install/profiles/scientific-team.yml — the shipped team profile is a public selection.
docs/solo-legacy-recipe.md — the documented worked profile is parsed as an example input.
install/verify_integrity.py — the retired-wrapper rule is repeated inline in this file and the test asserts its verdicts on whole trees.
templates/core/VENDOR.md — the retirement cases use the installed copy of this wrapper and its actual lock record.
"""
from __future__ import annotations

import io
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

from install import verify_integrity
from install._scaffold import upgrade
from install.scaffold import _DEFAULT_ON_MODULES, _emit_lock_yaml, main, read_lockfile
from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
_DEFAULT_ON = set(_DEFAULT_ON_MODULES)

_requires_templates = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


@pytest.fixture(scope="module")
def first_session_report(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, str]:
    """Capture the CLI's actual first-install invitation and vendor advice."""
    target = tmp_path_factory.mktemp("first-session-report")
    config = target / "profile.yml"
    config.write_text(
        "project_name: FirstSessionTest\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    output = io.StringIO()
    with redirect_stdout(output):
        code = main([
            "--config", str(config), "--target", str(target),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
    assert code == 0
    return target, output.getvalue()


def test_no_phantom_good_morning_and_names_the_real_invocation(first_session_report):
    _, out = first_session_report
    assert "/good-morning" not in out
    assert "python dev/tools/session.py session-start" in out


def test_skipped_vendor_absent_is_a_calm_no_action_line(first_session_report):
    """A vendor that has not created its config folder needs no error."""
    target, out = first_session_report
    assert not (target / ".claude").exists()
    fanout_lines = [line for line in out.splitlines() if "Skills fan-out" in line]
    assert fanout_lines
    claude_lines = [line for line in fanout_lines if "claude-code" in line]
    assert claude_lines
    for line in claude_lines:
        assert ".claude" in line
        assert "skipped" not in line.lower()
        assert "error" not in line.lower()
    assert "session-start" in out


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


@_requires_templates
@pytest.mark.parametrize("case", _PRESET_CASES)
def test_a_preset_with_overrides_resolves_the_module_set(
    tmp_path: Path, capsys, case: dict,
) -> None:
    """A preset, its team axis and its add/remove lists resolve to one module
    set; full presets include default-on modules and every named module ships."""
    assert main(["--manifest"]) == 0
    shipped = {
        dest[len("dev/modules/"):-len(".md")]
        for dest in (ln.split("\t", 1)[0]
                     for ln in capsys.readouterr().out.splitlines())
        if dest.startswith("dev/modules/") and dest.endswith(".md")
    }
    _rc, base, _w, _o = _run_summary(tmp_path / "base", capsys, "solo-greenfield")
    _rc, bare, _w, _o = _run_summary(tmp_path / "bare", capsys, case["preset"])
    add, drop = set(case["add"]), set(case["drop"])
    # Preconditions on the case itself: existing full presets retain their floor.
    project = {"content-security", "reflections", "claim-check", "documentation-plan"}
    levels = {"scientific-starter": {"content-security"}, "scientific-project": project,
              "scientific-team": project | {"work-intents", "model-selection"}}
    if case["preset"] in levels:
        assert bare == levels[case["preset"]]
    else:
        assert "reflections" in base and base <= bare
    assert drop <= bare and not add & bare

    rc, roster, warnings, other = _run_summary(
        tmp_path / "got", capsys, case["preset"], case["extra"],
        no_yaml=case["no_yaml"])
    outside = "\n".join(other)

    assert {
        "rc": rc,
        "roster": roster,
        "unshipped": roster - shipped,
        "forbidden": roster & set(case["forbid"]),
        "warned": {m for m in shipped if any(m in w for w in warnings)},
        "warning lines": len(warnings),
        "shown": {m for m in case["shown"] if m in outside},
    } == {
        "rc": 0,
        "roster": (bare | add) - drop,
        "unshipped": set(),
        "forbidden": set(),
        "warned": set(case["warned"]),
        "warning lines": len(case["warned"]),
        "shown": set(case["shown"]),
    }


@_requires_templates
class TestBackwardCompat:
    def _write(self, tmp_path: Path, text: str) -> Path:
        cfg = tmp_path / "profile.yml"
        cfg.write_text(text)
        return cfg

    def test_modules_plus_preset_is_hard_error(self, tmp_path: Path) -> None:
        cfg = self._write(
            tmp_path,
            "project_name: T\npreset: solo-greenfield\nmodules:\n"
            "  - reflections\n",
        )
        rc = main([
            "--config", str(cfg), "--target", str(tmp_path),
            "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
        ])
        assert rc == 1  # hard error


@_requires_templates
class TestProfileSummary:
    def test_summary_cli_exits_without_installing(self, tmp_path: Path) -> None:
        cfg = tmp_path / "profile.yml"
        cfg.write_text("project_name: T\npreset: collaborative-team\n")
        rc = main(["--summary", "--config", str(cfg)])
        assert rc == 0
        # --summary must not create the dev/ tree (no --target, no install).
        assert not (tmp_path / "dev").exists()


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


@_requires_templates
class TestSoloLegacyRecipe:
    def test_summary_cli_under_a_genuinely_forced_no_pyyaml_path(
        self, tmp_path: Path,
    ) -> None:
        # Exercises the real CLI / stderr `--summary` path
        # (format_profile_summary), not just _minimal_yaml_parse called
        # directly -- the direct call cannot catch a break in the CLI's own
        # formatting. Runs in a SUBPROCESS under sys.executable (the
        # same interpreter running this test suite, so this is portable --
        # no hardcoded /usr/bin/python3 path) with `sys.modules["yaml"] =
        # None` set before install.scaffold is ever imported, which
        # makes any attempted runtime PyYAML import fail. The CLI must still
        # parse the profile and format the summary using the stdlib parser.
        text = _SOLO_LEGACY_RECIPE.read_text(encoding="utf-8")
        yaml_text = _extract_marked_yaml(text, _SOLO_LEGACY_MARKER)
        cfg = tmp_path / "profile.yml"
        cfg.write_text(yaml_text, encoding="utf-8")

        driver = (
            "import sys\n"
            "sys.modules['yaml'] = None\n"
            f"sys.path.insert(0, {str(CAIRN_ROOT)!r})\n"
            "from install.scaffold import main\n"
            f"sys.exit(main(['--summary', '--config', {str(cfg)!r}]))\n"
        )
        result = subprocess.run(
            [sys.executable, "-c", driver],
            capture_output=True, text=True, cwd=str(CAIRN_ROOT),
        )
        assert result.returncode == 0, result.stderr
        for module in _DEFAULT_ON | {"legacy-agent"}:
            assert module in result.stdout, (
                f"{module!r} missing from --summary output:\n{result.stdout}"
            )
        assert "[warn] staffability:" not in result.stdout, result.stdout


LOCK = "dev/.cairn/cairn-lock.yml"
WRAPPER = "VENDOR.md"
SRC_WRAPPER = "core/VENDOR.md"
RETIRED_NOTE = "(1 vendor wrapper record retired by the adopter)"
DELETED_ON_PURPOSE = "vendor wrapper deleted on purpose"


@pytest.fixture(scope="module")
def installed_wrapper_project(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Install once so each isolated check gets the real wrapper and lock shape."""
    target = tmp_path_factory.mktemp("retire-wrapper-install")
    config = target / "profile.yml"
    config.write_text(
        "project_name: Retire\ntest_command: pytest\nmodules: []\n",
        encoding="utf-8",
    )
    assert main([
        "--config", str(config), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ]) == 0
    return target


@pytest.fixture
def wrapper_project(tmp_path: Path, installed_wrapper_project: Path) -> Path:
    return shutil.copytree(installed_wrapper_project, tmp_path / "project", symlinks=True)


def _upgrade(target: Path, *args: str) -> int:
    return upgrade.cmd_upgrade([
        "--target", str(target), "--cairn-root", str(CAIRN_ROOT), *args,
    ])


def _verify(target: Path) -> int:
    return verify_integrity.main(["--target", str(target)])


def _lock(target: Path) -> dict:
    return read_lockfile(target)


def _write_lock(target: Path, lock: dict) -> None:
    (target / LOCK).write_text(_emit_lock_yaml(lock), encoding="utf-8")


def _wrapper_record(lock: dict) -> dict:
    (rec,) = [row for row in lock["files"] if row["src"] == SRC_WRAPPER]
    return rec


def _script_record(lock: dict) -> dict:
    return next(row for row in lock["files"]
                if row["dst"].startswith("dev/tools/") and row["dst"].endswith(".py"))


def _plans(target: Path) -> list:
    """The engine's own plan rows for the tree (what ``--plan`` prints from)."""
    plans, _ = upgrade._compute_upgrade(
        target, CAIRN_ROOT, TEMPLATES_ROOT, _lock(target), None)
    return plans


@_requires_templates
def test_review_only_text_for_a_missing_wrapper_names_the_command(wrapper_project, capsys):
    (wrapper_project / WRAPPER).unlink()
    capsys.readouterr()

    assert _upgrade(wrapper_project) == 0
    assert "upgrade --retire-wrapper VENDOR.md" in capsys.readouterr().out


@_requires_templates
def test_retire_refuses_a_name_that_is_not_a_wrapper(wrapper_project):
    (wrapper_project / WRAPPER).unlink()
    before = (wrapper_project / LOCK).read_bytes()

    assert _upgrade(wrapper_project, "--retire-wrapper", "AGENTS.md") == 2
    assert (wrapper_project / LOCK).read_bytes() == before


@_requires_templates
def test_retire_refuses_a_wrapper_file_that_is_present(wrapper_project):
    before = (wrapper_project / LOCK).read_bytes()

    assert _upgrade(wrapper_project, "--retire-wrapper", WRAPPER) == 1
    assert (wrapper_project / LOCK).read_bytes() == before


@_requires_templates
def test_retire_refuses_a_known_wrapper_name_that_is_present(wrapper_project):
    (wrapper_project / WRAPPER).unlink()
    (wrapper_project / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    before = (wrapper_project / LOCK).read_bytes()

    assert _upgrade(wrapper_project, "--retire-wrapper", "CLAUDE.md") == 1
    assert (wrapper_project / LOCK).read_bytes() == before


@_requires_templates
def test_retire_refuses_a_lockfile_with_no_wrapper_record(wrapper_project):
    lock = _lock(wrapper_project)
    lock["files"] = [row for row in lock["files"] if row["src"] != SRC_WRAPPER]
    _write_lock(wrapper_project, lock)
    before = (wrapper_project / LOCK).read_bytes()

    assert _upgrade(wrapper_project, "--retire-wrapper", WRAPPER) == 1
    assert (wrapper_project / LOCK).read_bytes() == before


@_requires_templates
def test_tampered_record_on_a_shipped_script_still_fails(wrapper_project, capsys):
    lock = _lock(wrapper_project)
    lock["files"] = [row for row in lock["files"] if row["src"] != SRC_WRAPPER]
    script = _script_record(lock)
    script.update(src=SRC_WRAPPER, adopter_deleted=True)
    script.pop("verbatim", None)
    _write_lock(wrapper_project, lock)
    (wrapper_project / script["dst"]).unlink()
    capsys.readouterr()

    assert _verify(wrapper_project) == 1
    assert f"missing: {script['dst']}" in capsys.readouterr().err
    assert all(p.detail != DELETED_ON_PURPOSE for p in _plans(wrapper_project))


@_requires_templates
def test_tampered_record_on_agents_md_still_fails(wrapper_project, capsys):
    lock = _lock(wrapper_project)
    lock["files"] = [row for row in lock["files"] if row["src"] != SRC_WRAPPER]
    agents = next(row for row in lock["files"] if row["dst"] == "AGENTS.md")
    agents.update(src=SRC_WRAPPER, adopter_deleted=True)
    agents.pop("verbatim", None)
    _write_lock(wrapper_project, lock)
    (wrapper_project / "AGENTS.md").unlink()
    capsys.readouterr()

    assert _verify(wrapper_project) == 1
    assert "missing: AGENTS.md" in capsys.readouterr().err
    assert all(p.detail != DELETED_ON_PURPOSE for p in _plans(wrapper_project))


@_requires_templates
def test_two_wrapper_records_do_not_hide_a_deleted_file(wrapper_project, capsys):
    lock = _lock(wrapper_project)
    wrapper = _wrapper_record(lock)
    wrapper["adopter_deleted"] = True
    script = _script_record(lock)
    script.update(src=SRC_WRAPPER, adopter_deleted=True)
    script.pop("verbatim", None)
    _write_lock(wrapper_project, lock)
    (wrapper_project / WRAPPER).unlink()
    (wrapper_project / script["dst"]).unlink()
    capsys.readouterr()

    assert _verify(wrapper_project) == 1
    err = capsys.readouterr().err
    assert "missing: VENDOR.md" in err
    assert f"missing: {script['dst']}" in err
    assert all(p.detail != DELETED_ON_PURPOSE for p in _plans(wrapper_project))


@_requires_templates
def test_a_wrapper_name_with_a_drive_letter_is_never_retired(wrapper_project, capsys):
    lock = _lock(wrapper_project)
    _wrapper_record(lock).update(dst="C:x.md", adopter_deleted=True)
    _write_lock(wrapper_project, lock)
    (wrapper_project / WRAPPER).unlink()
    capsys.readouterr()

    assert _verify(wrapper_project) != 0
    assert RETIRED_NOTE not in capsys.readouterr().out
