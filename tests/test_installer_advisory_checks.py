"""Development checks for installer guidance and guarded advisory reads.

Guards:
- install._scaffold.cli.main
- install._scaffold.install.install_core
- install._scaffold.install.print_report
- install._scaffold.install._index_crlf_count
- install._scaffold.install.write_install_lockfile
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.upgrade._write_stage
- install._scaffold.config._CORE_MAPPINGS
- install._scaffold.config._MODULE_MAPPINGS
- templates/core/gitattributes.txt
- install._scaffold.install._install_one
- install._scaffold.config._SKILLS_MAPPINGS
- install._scaffold.install.install_modules
- install._scaffold.lockfile._KEPT_EXISTING_DSTS
- install._scaffold.lockfile._LIVING_STATE_DSTS
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._emit_lock_yaml
- install._scaffold.lockfile._sha256_hex
- install._scaffold.lockfile._git_read_helper
- templates/skills/_lib/git_read.py
- install._scaffold.install.install_manifest
- install._scaffold.install.install_onboarding
- install._scaffold.install.install_optional
- install._scaffold.config._RETIRED_INSTALLS
- templates/core/dev/PLANNING.md
- templates/core/dev/README.md
- install._scaffold.upgrade._print_upgrade_report
- install._scaffold.install._extract_seed_tasks
- install._scaffold.install._render_onboarding_slot
- install._scaffold.install._rendered_onboarding_overlay
- install._scaffold.install._substitute_slot
- install._scaffold.install._render_module_task_overlay
- install._scaffold.install._module_task_blocks
- install._scaffold.config.strip_conditional_regions
- templates/onboarding/solo-greenfield.md
- install._scaffold.merge._capped_names
- install._scaffold.upgrade._cmd_upgrade
- install._scaffold.upgrade._theirs_text
- install._scaffold.merge._three_way_merge
- install._scaffold.merge._transplant_slots
- install._scaffold.slotmerge.substitute_tokens
- install._scaffold.upgrade.FilePlan
- install._scaffold.merge.merge_file
- install._scaffold.merge.parse_slots
- install/scaffold.py
- install._scaffold.upgrade._old_path_names
- install._scaffold.upgrade._old_path_lines
- install._scaffold.upgrade._LAYOUT_MOVES
- install._scaffold.layout_migration.SourceRevision
- install._scaffold.security._assert_safe_write
- install._scaffold.security._read_regular_bytes

Whole-file guard reasons:
templates/core/gitattributes.txt — the index advisory cases exercise the install route that installs or preserves this file.
templates/skills/_lib/git_read.py — the test replaces this reader's run_git and the install's index read runs through it.
templates/core/dev/PLANNING.md — its onboarding slot determines whether this invocation can seed a task list and report it.
templates/core/dev/README.md — the slot fixtures install this template, then vary its saved and upstream copies.
templates/onboarding/solo-greenfield.md — this profile supplies the day-one tasks whose installation controls the pointer.
install/scaffold.py — the fresh install and subprocess upgrade checks exercise the public launcher and its loader.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Callable, NamedTuple

import pytest

from install import scaffold as s
from install._scaffold import install as engine
from install._scaffold.upgrade import FilePlan, _print_upgrade_report, cmd_upgrade
from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
LOCK_REL = "dev/.cairn/cairn-lock.yml"
README_DST = "dev/README.md"
README_SRC = Path("core") / "dev" / "README.md"
HEADING = "# dev/ — the development coordination space\n"
NEW_SLOT_TAIL = " -- new in this upgrade. Fill it, or write N/A: <reason>."

_requires_templates = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


# Upgrade slot notices


def slot_block(name: str, body: str = "Body.\n") -> str:
    return f"<!-- cairn:slot {name} -->\n{body}<!-- cairn:end {name} -->\n"


def with_slot_after_heading(text: str, name: str, body: str = "Body.\n") -> str:
    assert HEADING in text, "the README template's heading changed; update HEADING"
    return text.replace(HEADING, HEADING + "\n" + slot_block(name, body), 1)


# --- a real install, and a second copy of the templates as the new release -----


class Install(NamedTuple):
    cairn_root: Path   # the release the project was installed from
    project: Path


class Scenario(NamedTuple):
    cairn_root: Path   # the release the project was installed from
    project: Path
    tmp: Path

    def new_release(self, edit: Callable[[str], str]) -> Path:
        """A second copy of the templates whose README text *edit* has changed."""
        root = self.tmp / "release_b"
        shutil.copytree(self.cairn_root / "templates", root / "templates")
        copy_citation(root)
        copy_renderer_compatibility(root)
        readme = root / "templates" / README_SRC
        readme.write_text(edit(readme.read_text(encoding="utf-8")), encoding="utf-8")
        return root


def copy_citation(root: Path) -> None:
    cff = CAIRN_ROOT / "CITATION.cff"
    if cff.exists():
        shutil.copy2(cff, root / "CITATION.cff")


def copy_renderer_compatibility(root: Path) -> None:
    """Give test releases the exact metadata and renderer they claim to run."""
    destination = root / "install" / "_scaffold"
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("config.py", "install.py"):
        shutil.copy2(CAIRN_ROOT / "install" / "_scaffold" / name,
                     destination / name)


def run_scaffold(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *args],
        capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=str(cwd),
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


@pytest.fixture(scope="session")
def installed(tmp_path_factory) -> Install:
    """One real install, from a release whose README already carries one slot
    (`existing-slot`), so a test can delete, fill or rename it."""
    root = tmp_path_factory.mktemp("added_slots")
    release = root / "release_a"
    shutil.copytree(TEMPLATES_ROOT, release / "templates")
    copy_citation(release)
    copy_renderer_compatibility(release)
    readme = release / "templates" / README_SRC
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n" + slot_block("existing-slot"),
        encoding="utf-8",
    )
    project = root / "proj"
    project.mkdir()
    profile = root / "profile.yml"
    profile.write_text(
        "project_name: AddedSlots\ntest_command: pytest\npreset: solo-greenfield\n",
        encoding="utf-8",
    )
    proc = run_scaffold(
        "--config", str(profile), "--target", str(project),
        "--cairn-root", str(release), "--allow-dev", "--non-interactive",
        cwd=root,
    )
    assert proc.returncode == 0, proc.stderr
    assert "existing-slot" in (project / README_DST).read_text(encoding="utf-8")
    return Install(release, project)


@pytest.fixture
def scenario(installed, tmp_path) -> Scenario:
    project = tmp_path / "proj"
    shutil.copytree(installed.project, project, symlinks=True)
    return Scenario(installed.cairn_root, project, tmp_path)


class UpgradeResult(NamedTuple):
    returncode: int
    stdout: str
    stderr: str


def upgrade(sc: Scenario, release: Path, flag: str = "--plan") -> UpgradeResult:
    """Run one upgrade advisory through the public command in process."""
    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = cmd_upgrade([flag, "--target", str(sc.project), "--cairn-root", str(release)])
    return UpgradeResult(code, stdout.getvalue(), stderr.getvalue())


def upgrade_subprocess(sc: Scenario, release: Path, flag: str = "--plan"):
    return run_scaffold(
        "upgrade", flag, "--target", str(sc.project), "--cairn-root", str(release),
        cwd=sc.tmp,
    )


def read_readme(sc: Scenario) -> str:
    return (sc.project / README_DST).read_text(encoding="utf-8")


def write_readme(sc: Scenario, text: str) -> None:
    (sc.project / README_DST).write_text(text, encoding="utf-8")


def read_lock(project: Path) -> dict:
    lines = (project / LOCK_REL).read_text(encoding="utf-8").splitlines()
    return json.loads("\n".join(ln for ln in lines if not ln.lstrip().startswith("#")))


def write_lock(project: Path, lock: dict) -> None:
    path = project / LOCK_REL
    header = [ln for ln in path.read_text(encoding="utf-8").splitlines()
              if ln.lstrip().startswith("#")]
    path.write_text(
        "\n".join(header) + "\n" + json.dumps(lock, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def readme_record(project: Path) -> dict:
    return next(r for r in read_lock(project)["files"] if r["dst"] == README_DST)


def refresh_readme_base_digest(project: Path) -> None:
    lock = read_lock(project)
    rec = next(r for r in lock["files"] if r["dst"] == README_DST)
    base = project / rec["base_cache"]
    rec["base_hash"] = "sha256:" + hashlib.sha256(base.read_bytes()).hexdigest()
    write_lock(project, lock)


# --- reading the report --------------------------------------------------------


def new_slot_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith("  [new slot] ")]


def flag_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith("  [flag] ")]


def names_in(line: str) -> tuple[list[str], int]:
    """The names a `[new slot]` line lists, and the N of `(and N more)` (0 when
    absent).  The line is `  [new slot] <dst>: <names> -- new in this upgrade...`."""
    assert line.endswith(NEW_SLOT_TAIL), line[-200:]
    body = line[len("  [new slot] "):-len(NEW_SLOT_TAIL)]
    _dst, _, names = body.partition(": ")
    more = 0
    m = re.search(r" \(and (\d+) more\)$", names)
    if m:
        more = int(m.group(1))
        names = names[:m.start()]
    return names.split(", "), more


def is_printable_ascii(text: str) -> bool:
    return all(0x20 <= ord(ch) <= 0x7E for ch in text)


def summary_has(out: str, label: str, dst: str) -> bool:
    return re.search(rf"^  {re.escape(label)} +\d+: .*{re.escape(dst)}", out, re.M) is not None


CHANGED_PREFIX = "  [changed slot placeholder] "
CHANGED_TAIL = (" -- upstream changed this placeholder; your filled text is kept. "
                "Compare it with the new upstream text.")


def changed_slot_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith(CHANGED_PREFIX)]


def changed_names_in(line: str) -> tuple[list[str], int]:
    """Like `names_in`, for a `[changed slot placeholder]` line."""
    assert line.endswith(CHANGED_TAIL), line[-200:]
    body = line[len(CHANGED_PREFIX):-len(CHANGED_TAIL)]
    _dst, _, names = body.partition(": ")
    more = 0
    m = re.search(r" \(and (\d+) more\)$", names)
    if m:
        more = int(m.group(1))
        names = names[:m.start()]
    return names.split(", "), more


def fill_existing_slot(sc: Scenario, body: str = "Adopter text.\n") -> None:
    text = read_readme(sc)
    assert slot_block("existing-slot") in text
    write_readme(sc, text.replace(
        slot_block("existing-slot"), slot_block("existing-slot", body)))


def change_existing_placeholder(text: str) -> str:
    assert slot_block("existing-slot") in text
    return text.replace(
        slot_block("existing-slot"),
        slot_block("existing-slot", "New placeholder.\n"))


def seed_filled_slots(sc: Scenario, names: list[str]) -> Callable[[str], str]:
    """Give the saved old template and the adopter's README the same extra
    slots, the adopter's filled in.  Returns the release edit that changes the
    placeholder of every one."""
    base = sc.project / readme_record(sc.project)["base_cache"]
    base.write_text(
        base.read_text(encoding="utf-8") + "\n"
        + "".join(slot_block(n, "Old placeholder.\n") for n in names),
        encoding="utf-8")
    refresh_readme_base_digest(sc.project)
    write_readme(sc, read_readme(sc) + "\n"
                 + "".join(slot_block(n, "Adopter text.\n") for n in names))
    return lambda t: t + "\n" + "".join(
        slot_block(n, "New placeholder.\n") for n in names)


ESC_NAME = "gone\x1b[2Jslot‮"


def _hostile_adopter_slot(sc: Scenario) -> None:
    """A filled slot the new release does not have: the merge flags it."""
    write_readme(sc, read_readme(sc) + "\n" + slot_block(ESC_NAME, "Adopter text.\n"))


def _hostile_new_slot(sc: Scenario) -> Path:
    name = "new\x1b[31m\U0001F600slot"
    return sc.new_release(lambda t: with_slot_after_heading(t, name))


def _hostile_malformed_adopter(sc: Scenario) -> None:
    write_readme(sc, read_readme(sc) + "\n<!-- cairn:slot bad\x1b[2Jone‮ -->\n")


@_requires_templates
def test_file_without_added_slot_prints_no_new_slot_line(scenario):
    """Pins today's silence: a prose-only upstream change names nothing."""
    release = scenario.new_release(lambda t: t + "\nOne more sentence upstream.\n")
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert "Cairn upgrade -- plan" in proc.stdout
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_new_core_file_names_no_slot(scenario):
    """Pins today's silence: a file the lockfile does not track yet is added
    whole, so its slots are not "new in this upgrade"."""
    lock = read_lock(scenario.project)
    lock["files"] = [r for r in lock["files"] if r["dst"] != README_DST]
    write_lock(scenario.project, lock)
    (scenario.project / README_DST).unlink()
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "new core/skills (added)", README_DST), proc.stdout
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_slot_the_adopter_deleted_is_not_named(scenario):
    """`existing-slot` is in the old template and in the new one, but the adopter
    removed it.  Only the slot the release adds is named."""
    text = read_readme(scenario)
    assert slot_block("existing-slot") in text
    write_readme(scenario, text.replace(slot_block("existing-slot"), ""))
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert new_slot_lines(proc.stdout) == [
        "  [new slot] dev/README.md: fresh-slot" + NEW_SLOT_TAIL
    ], proc.stdout


@_requires_templates
def test_slot_the_adopter_already_has_is_not_named(scenario):
    """The adopter added the same slot the release now adds."""
    write_readme(scenario, with_slot_after_heading(read_readme(scenario), "fresh-slot"))
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert "Cairn upgrade -- plan" in proc.stdout
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_lockfile_token_value_carrying_a_slot_pair_adds_no_name(scenario):
    """A token value is project data.  Used only in the new template, one that
    holds a slot pair would add a name if names were read after the fill."""
    lock = read_lock(scenario.project)
    lock["tokens"]["inj_tok"] = (
        "<!-- cairn:slot injected-slot -->\n<!-- cairn:end injected-slot -->")
    write_lock(scenario.project, lock)

    def edit(text: str) -> str:
        return with_slot_after_heading(text, "fresh-slot") + "\n{{inj_tok}}\n"

    release = scenario.new_release(edit)
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    # The real slot is named (the instrument works); the injected one is not.
    assert new_slot_lines(proc.stdout) == [
        "  [new slot] dev/README.md: fresh-slot" + NEW_SLOT_TAIL
    ], proc.stdout


@_requires_templates
def test_lockfile_token_value_in_the_old_template_hides_no_name(scenario):
    """The saved old template is read as shipped too.  If its names were read
    after the token fill, a value holding a slot pair could hide a real new slot
    by putting its name into the "already there" set."""
    lock = read_lock(scenario.project)
    lock["tokens"]["inj_tok"] = (
        "<!-- cairn:slot fresh-slot -->\n<!-- cairn:end fresh-slot -->")
    write_lock(scenario.project, lock)
    base = scenario.project / readme_record(scenario.project)["base_cache"]
    base.write_text(base.read_text(encoding="utf-8") + "\n{{inj_tok}}\n",
                    encoding="utf-8")
    refresh_readme_base_digest(scenario.project)
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert new_slot_lines(proc.stdout) == [
        "  [new slot] dev/README.md: fresh-slot" + NEW_SLOT_TAIL
    ], proc.stdout


@_requires_templates
def test_token_value_that_breaks_the_new_text_still_reports_error(scenario):
    """The new template, token values filled in, is parsed strictly, outside the
    step that reads names.  A value that leaves a slot unclosed must give `error`,
    not an empty slot set that would flag the adopter's slot as removed."""
    lock = read_lock(scenario.project)
    lock["tokens"]["inj_tok"] = "<!-- cairn:slot unclosed -->"
    write_lock(scenario.project, lock)
    release = scenario.new_release(lambda t: t + "\n{{inj_tok}}\n")
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "error", README_DST), proc.stdout
    (flag,) = [ln for ln in flag_lines(proc.stdout) if README_DST in ln]
    assert "malformed slots:" in flag, flag


@_requires_templates
def test_changed_slot_line_follows_the_new_slot_lines(scenario):
    fill_existing_slot(scenario)

    def edit(text: str) -> str:
        return with_slot_after_heading(change_existing_placeholder(text), "fresh-slot")

    proc = upgrade(scenario, scenario.new_release(edit))
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.splitlines()
    (new_line,) = new_slot_lines(proc.stdout)
    (changed_line,) = changed_slot_lines(proc.stdout)
    assert "fresh-slot" in new_line and "existing-slot" in changed_line
    assert lines.index(new_line) < lines.index(changed_line)


@_requires_templates
@pytest.mark.parametrize("case", ["unfilled", "empty", "unchanged"])
def test_unfilled_empty_or_unchanged_slot_prints_no_changed_line(scenario, case):
    """Nothing to compare: the adopter never filled the slot, emptied it, or
    upstream left its placeholder alone."""
    edit = change_existing_placeholder
    if case == "empty":
        fill_existing_slot(scenario, body="")
    elif case == "unchanged":
        fill_existing_slot(scenario)
        edit = lambda t: t + "\nOne more sentence upstream.\n"  # noqa: E731
    proc = upgrade(scenario, scenario.new_release(edit))
    assert proc.returncode == 0, proc.stderr
    assert "Cairn upgrade -- plan" in proc.stdout
    assert changed_slot_lines(proc.stdout) == []


@_requires_templates
def test_changed_slot_line_names_at_most_ten_names(scenario):
    names = [f"slot-{i:04d}" for i in range(1000)]
    edit = seed_filled_slots(scenario, names)
    proc = upgrade(scenario, scenario.new_release(edit))
    assert proc.returncode == 0, proc.stderr
    (line,) = changed_slot_lines(proc.stdout)
    listed, more = changed_names_in(line)
    assert listed == names[:10]
    assert more == 990
    assert len(line) < 1200


@_requires_templates
def test_changed_slot_names_are_cut_to_eighty_characters_and_escaped(scenario):
    hostile = "chg\x1b[31m\u202e\U0001F600slot"
    edit = seed_filled_slots(scenario, ["x" * 1000, hostile])
    proc = upgrade_subprocess(scenario, scenario.new_release(edit))
    assert proc.returncode == 0, proc.stderr
    (line,) = changed_slot_lines(proc.stdout)
    assert is_printable_ascii(line), ascii(line)
    listed, more = changed_names_in(line)
    assert listed == ["x" * 77 + "...", "chg\\x1b[31m\\u202e\\U0001f600slot"]
    assert more == 0
    assert "\x1b" not in proc.stdout and "\u202e" not in proc.stdout


@_requires_templates
def test_new_slot_line_names_at_most_ten_names_of_at_most_eighty_characters(scenario):
    release = scenario.new_release(
        lambda t: with_slot_after_heading(t, "x" * 1_000_000))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    (line,) = new_slot_lines(proc.stdout)
    names, more = names_in(line)
    assert names == ["x" * 77 + "..."] and more == 0
    assert len(line) < 1200


@_requires_templates
@pytest.mark.parametrize("case", ["many-slots", "names-that-escape-longest"])
def test_new_slot_line_states_how_many_more_slots_it_left_out(scenario, case):
    """``many-slots``: a thousand short names leave 990 out.  The other row: a
    character outside the Basic Multilingual Plane prints as 10 characters
    (`\\U0001f600`), so ten names of 80 such characters are the longest line the
    cap allows: 10 x 800 plus nine separators."""
    def edit(text: str) -> str:
        if case == "many-slots":
            blocks = "".join(slot_block(f"slot-{i:04d}") for i in range(1000))
        else:
            blocks = "".join(slot_block(chr(0x1F600 + i) * 80) for i in range(11))
        return text.replace(HEADING, HEADING + "\n" + blocks, 1)

    proc = upgrade_subprocess(scenario, scenario.new_release(edit))
    assert proc.returncode == 0, proc.stderr
    (line,) = new_slot_lines(proc.stdout)
    names, more = names_in(line)
    if case == "many-slots":
        assert names == [f"slot-{i:04d}" for i in range(10)]
        assert more == 990
        assert len(line) < 1200
    else:
        assert len(names) == 10 and more == 1
        assert len(", ".join(names)) <= 8018
        assert is_printable_ascii(line)


@_requires_templates
@pytest.mark.parametrize("flag", ["--plan", "--stage"])
@pytest.mark.parametrize("case, expected", [
    ("removed-filled-slot", "  [flag] dev/README.md: upstream removed slot(s)"),
    ("added-slot", "  [new slot] dev/README.md: "),
    ("malformed-adopter-file", "  [flag] dev/README.md: malformed slots:"),
], ids=["removed-filled-slot", "added-slot", "malformed-adopter-file"])
def test_every_flag_and_new_slot_line_is_printable_ascii(scenario, flag, case, expected):
    release = scenario.cairn_root
    if case == "removed-filled-slot":
        _hostile_adopter_slot(scenario)
    elif case == "added-slot":
        release = _hostile_new_slot(scenario)
    else:
        _hostile_malformed_adopter(scenario)
    proc = upgrade_subprocess(scenario, release, flag)
    out = proc.stdout
    # The line is there before its bytes are judged: an absent line proves nothing.
    wanted = [ln for ln in out.splitlines() if ln.startswith(expected)]
    assert len(wanted) == 1, out
    for ln in flag_lines(out) + new_slot_lines(out):
        assert is_printable_ascii(ln), ascii(ln)
    # `--stage` prints its report after it writes the stage; read all of stdout.
    assert "\x1b" not in out and "‮" not in out


@_requires_templates
# Declared exception (internal hook): Hook: direct call to upgrade._print_upgrade_report with a hand-built review-only FilePlan; real runs print fixed text, so no public input reaches that.
def test_review_only_detail_is_escaped_when_printed():
    """A real run prints fixed text on this line, so no hostile byte reaches it;
    the print site is still guarded, and only a direct call can show it."""
    plan = FilePlan("x.md", "review-only", None, "why\x1b[2J‮", "t", None)
    buf = io.StringIO()
    with redirect_stdout(buf):
        _print_upgrade_report(
            [plan], {"new_modules": [], "removed_modules": []}, None, mode="plan")
    out = buf.getvalue()
    lines = [ln for ln in out.splitlines() if ln.startswith("      x.md: ")]
    assert lines == ["      x.md: why\\x1b[2J\\u202e"], out
    assert "\x1b" not in out and "‮" not in out


@_requires_templates
def test_malformed_adopter_file_still_reports_error_never_clean(scenario):
    write_readme(scenario, read_readme(scenario) + "\n<!-- cairn:slot broken -->\n")
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "error", README_DST), proc.stdout
    (flag,) = [ln for ln in flag_lines(proc.stdout) if README_DST in ln]
    assert "malformed slots:" in flag, flag
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_malformed_old_base_keeps_its_status_and_prints_no_name(scenario):
    """Pins the status.  An old template with an unclosed slot cannot be parsed
    for names, so none are printed; the merge goes on as it did before, and
    reports a conflict."""
    base = scenario.project / readme_record(scenario.project)["base_cache"]
    closing = "<!-- cairn:end existing-slot -->\n"
    text = base.read_text(encoding="utf-8")
    assert closing in text
    base.write_text(text.replace(closing, ""), encoding="utf-8")
    refresh_readme_base_digest(scenario.project)
    # The new slot sits next to the broken one, where the two versions meet.
    release = scenario.new_release(lambda t: t.replace(
        slot_block("existing-slot"),
        slot_block("existing-slot") + slot_block("fresh-slot")))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "conflict", README_DST), proc.stdout
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_tree_without_base_copy_names_nothing(scenario):
    base = scenario.project / readme_record(scenario.project)["base_cache"]
    base.unlink()
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "review-only", README_DST), proc.stdout
    assert new_slot_lines(proc.stdout) == []


@_requires_templates
def test_renamed_filled_slot_stays_slot_removed_and_names_no_new_slot(scenario):
    text = read_readme(scenario)
    write_readme(scenario, text.replace(
        slot_block("existing-slot"), slot_block("existing-slot", "Adopter text.\n")))
    release = scenario.new_release(
        lambda t: t.replace("existing-slot", "renamed-slot"))
    proc = upgrade(scenario, release)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "slot-removed", README_DST), proc.stdout
    (flag,) = [ln for ln in flag_lines(proc.stdout) if README_DST in ln]
    assert "existing-slot" in flag
    assert new_slot_lines(proc.stdout) == []


# Git index line endings


def _install_with_attributes(target: Path) -> int:
    cfg = target / "profile.yml"
    cfg.write_text(
        "project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
        encoding="utf-8",
    )
    return s.main([
        "--config", str(cfg), "--target", str(target),
        "--cairn-root", str(CAIRN_ROOT), "--allow-dev",
    ])


def _git_with_clean_config(target: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return subprocess.run(
        ["git", *args], cwd=target, env=env, check=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )


@pytest.mark.parametrize(
    ("case", "line_endings"),
    [("crlf-in-index", b"\r\n"), ("lf-only", b"\n"),
     ("own-file-kept", b"\r\n"), ("read-unavailable", b"\r\n")],
)
def test_install_counts_crlf_files_in_the_index(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch,
    case: str, line_endings: bytes,
) -> None:
    version = subprocess.run(
        ["git", "--version"], check=True, capture_output=True, text=True,
    ).stdout.strip().split()[-1]
    numbers = tuple(int(part) for part in version.split(".")[:2])
    if numbers < (2, 45):
        pytest.skip(f"Git {version} is below the safe reader's 2.45 floor")
    target = tmp_path.resolve()
    target.mkdir(parents=True, exist_ok=True)
    (target / "first.txt").write_bytes(b"one" + line_endings)
    (target / "second.txt").write_bytes(b"two" + line_endings)
    if case == "own-file-kept":
        (target / ".gitattributes").write_bytes(b"# mine\n")
    _git_with_clean_config(target, "init")
    _git_with_clean_config(target, "-c", "core.autocrlf=false", "add", "-A")

    if case == "read-unavailable":
        helper = engine._git_read_helper()
        original = helper.run_git

        def unavailable(root: str, args: tuple[str, ...], **kwargs):
            if args == ("ls-files", "--eol"):
                return helper.ReadResult("failed", None, b"", "x")
            return original(root, args, **kwargs)

        monkeypatch.setattr(helper, "run_git", unavailable)
    assert _install_with_attributes(target) == 0
    captured = capsys.readouterr()
    report = captured.out + captured.err
    if case == "crlf-in-index":
        assert re.search(r"\[note\] 2 [^\n]*i/crlf", report)
    elif case == "read-unavailable":
        assert "ls-files --eol" in report
        assert "file(s) in the Git index have CRLF" not in report
    else:
        assert "i/crlf" not in report
        assert "ls-files --eol" not in report


# Install-time onboarding notices


ONBOARDING_PRESET = "solo-greenfield"
POINTER = (
    "The install also wrote the profile's day-one tasks into `dev/PLANNING.md` "
    "under Onboarding. Work through them during this dogfood run, first open "
    "task first."
)


def _install_onboarding_profile(
    target: Path, preset: str | None, *, extra: tuple[str, ...] = (),
) -> int:
    """Install through the real CLI; ``preset`` None is the no-profile path."""
    target.mkdir(parents=True, exist_ok=True)
    lines = ["project_name: InstallTimeOnboarding", "test_command: pytest"]
    if preset is None:
        lines += ["modules:", "  - reflections"]
    else:
        lines.append(f"preset: {preset}")
    cfg = target.parent / f"{target.name}-profile.yml"
    cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return s.main(["--config", str(cfg), "--target", str(target),
                   "--cairn-root", str(CAIRN_ROOT), *extra])


def test_it_is_absent_under_dry_run(tmp_path: Path, capsys) -> None:
    assert _install_onboarding_profile(tmp_path / "t", ONBOARDING_PRESET, extra=("--dry-run",)) == 0
    assert POINTER not in capsys.readouterr().out


@pytest.mark.parametrize("flags", ((), ("--dry-run",)))
def test_dry_run_and_no_profile_text_names_no_helper_or_profile_copy(
        tmp_path: Path, capsys, flags: tuple[str, ...]) -> None:
    assert _install_onboarding_profile(tmp_path / "t", ONBOARDING_PRESET, extra=flags) == 0
    out = capsys.readouterr().out
    assert "onboarding_activate" not in out
    assert "helper" not in out.lower()
    assert f"dev/modules/onboarding/{ONBOARDING_PRESET}.md" not in out
    assert _install_onboarding_profile(tmp_path / "u", None, extra=flags) == 0
    out = capsys.readouterr().out
    assert "helper + log" not in out
    assert "onboarding_activate" not in out


# Old-path advisory reads


OLD_PATH = "dev/tools/run_security_verification.py"


def _git(project: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True)


def _scaffold(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), *args], check=True, capture_output=True,
        encoding="utf-8", timeout=120,
    )


@pytest.fixture
def project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    profile = tmp_path / "profile.yml"
    profile.write_text("project_name: Demo\ntest_command: pytest\npreset: solo-greenfield\n",
                       encoding="utf-8")
    _scaffold("--config", str(profile), "--target", str(project), "--allow-dev")
    _git(project, "init", "-q")
    return project


def test_old_path_list_reads_only_what_it_may(project: Path, tmp_path: Path):
    outside = tmp_path / "outside.md"
    outside.write_text(OLD_PATH + "\n", encoding="utf-8")
    # Windows file names cannot contain an escape character. The link still
    # exercises the guarded read there.
    link = "link.md" if os.name == "nt" else "link-\x1b.md"
    (project / link).symlink_to(outside)
    (project / "oversize.md").write_bytes(OLD_PATH.encode() + b" " * (256 * 1024))
    (project / "undecodable.md").write_bytes(OLD_PATH.encode() + b"\xff")
    names = [link, "oversize.md", "undecodable.md"]
    if os.name != "nt":
        escaped = "name-\x1b.md"
        (project / escaped).write_text(OLD_PATH + "\n", encoding="utf-8")
        names.append(escaped)
    _git(project, "add", "-A")

    out = _scaffold("upgrade", "--target", str(project), "--plan").stdout
    skipped = out.split("Files skipped by the old-path check", 1)[1]
    assert all(ascii(name) in skipped for name in names)
    assert "\x1b" not in out
    assert str(outside) not in out
    assert OLD_PATH not in out
