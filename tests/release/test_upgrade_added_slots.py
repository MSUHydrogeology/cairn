"""`upgrade --plan` and `--stage` name the slots an upgrade adds, and print every
note it holds as terminal-safe text.

A slot is a block in a template (`<!-- cairn:slot NAME -->` ... `<!-- cairn:end
NAME -->`) that the adopter fills or marks `N/A`.  When a new Cairn release adds
a slot to a file the adopter has already filled in, the merge keeps the adopter's
text and says nothing, so the new slot is easy to miss.  The upgrade report now
prints one `[new slot]` line per such file.

What the tests hold the code to:

* **Which slots.**  A name is printed when it is in the new template, not in the
  saved old template, and not in the adopter's file.  A slot the adopter deleted
  or already added is not "new".  Only `clean`, `clean-locally-modified` and
  `conflict` files carry names; a file new in the upgrade, a tree with no saved
  old template, a renamed filled slot, a file that needs a token value and a file
  that fails to merge carry none.
* **Where the names are read.**  From the template as shipped, before the
  project's token values are filled in.  A token value is project data, so a
  value that carries a slot pair must not add a name.
* **How much is printed.**  At most 10 names of at most 80 characters, then
  `(and N more)`.  A 1 MB name or 1,000 new slots cannot flood the terminal.
* **What reaches the terminal.**  Every `detail` the report prints goes through
  `ascii()`, so a slot name holding an ESC byte or a right-to-left override prints
  as an escape, not as the byte.  This covers the older `[flag]` and review-only
  lines too, which printed raw before.
* **A malformed adopter file stays an error.**  Reading names must never turn an
  unparseable adopter file into a clean merge.

The tests run the real command line (`install/scaffold.py upgrade`) over a real
install, with a second copy of `templates/` as the new Cairn release.

Guards:
- install._scaffold.merge._capped_names
- install._scaffold.upgrade.cmd_upgrade
- install._scaffold.upgrade._theirs_text
- install._scaffold.merge._three_way_merge
- install._scaffold.merge._transplant_slots
- install._scaffold.upgrade._compute_upgrade
- install._scaffold.merge.merge_file
- install._scaffold.merge.parse_slots
- install/scaffold.py
- install._scaffold.upgrade._print_upgrade_report

Whole-file guard reasons:
install/scaffold.py — program

Run from the cairn repo root:
    python -B dev/tools/test_graph.py run --files tests/release/test_upgrade_added_slots.py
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
from contextlib import redirect_stdout
from pathlib import Path
from typing import Callable, NamedTuple

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install._scaffold import merge as merge_module  # noqa: E402
from install._scaffold.merge import merge_file  # noqa: E402
from install._scaffold.upgrade import FilePlan, _print_upgrade_report  # noqa: E402

SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
LOCK_REL = "dev/.cairn/cairn-lock.yml"
README_DST = "dev/README.md"
README_SRC = Path("core") / "dev" / "README.md"

pytestmark = pytest.mark.skipif(
    not TEMPLATES_ROOT.exists(), reason="Cairn templates not available"
)


# --- slot text -----------------------------------------------------------------


def slot_block(name: str, body: str = "Body.\n") -> str:
    return f"<!-- cairn:slot {name} -->\n{body}<!-- cairn:end {name} -->\n"


def with_slot_after_heading(text: str, name: str, body: str = "Body.\n") -> str:
    heading = next(line for line in text.splitlines(keepends=True) if line.startswith("# "))
    return text.replace(heading, heading + "\n" + slot_block(name, body), 1)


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
        readme.write_text(edit(readme.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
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
    # Use LF for each merge input, as the installed base does.
    readme.write_text(
        readme.read_text(encoding="utf-8") + "\n" + slot_block("existing-slot"),
        encoding="utf-8", newline="\n",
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


def upgrade(sc: Scenario, release: Path, flag: str = "--plan"):
    return run_scaffold(
        "upgrade", flag, "--target", str(sc.project), "--cairn-root", str(release),
        cwd=sc.tmp,
    )


def read_readme(sc: Scenario) -> str:
    return (sc.project / README_DST).read_text(encoding="utf-8")


def write_readme(sc: Scenario, text: str) -> None:
    (sc.project / README_DST).write_text(text, encoding="utf-8", newline="\n")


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
    body = line.removeprefix("  [new slot] ").partition(" -- ")[0]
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


# --- which slots are named -----------------------------------------------------


@pytest.mark.parametrize("flag", ["--plan", "--stage"])
def test_plan_and_stage_name_a_slot_the_upgrade_adds(scenario, flag):
    release = scenario.new_release(lambda t: with_slot_after_heading(t, "fresh-slot"))
    proc = upgrade(scenario, release, flag)
    assert proc.returncode == 0, proc.stderr
    line, = new_slot_lines(proc.stdout)
    assert line.removeprefix("  [new slot] ").partition(" -- ")[0] == f"{README_DST}: fresh-slot"
    assert "N/A: <reason>" in line










@pytest.mark.parametrize("flag", ["--plan", "--stage"])
def test_conflicting_file_still_names_the_slot_the_upgrade_adds(scenario, flag):
    """The adopter and the release both change the heading line, so the file is a
    conflict; the release also adds a slot.  The conflict is reported and so is
    the slot."""
    local = read_readme(scenario)
    heading = next(line for line in local.splitlines(keepends=True) if line.startswith("# "))
    write_readme(scenario, local.replace(heading, "# adopter heading\n", 1))

    def edit(text: str) -> str:
        upstream_heading = next(line for line in text.splitlines(keepends=True) if line.startswith("# "))
        assert upstream_heading == heading
        return text.replace(
            upstream_heading, "# release heading\n\n" + slot_block("fresh-slot"), 1)

    proc = upgrade(scenario, scenario.new_release(edit), flag)
    assert proc.returncode == 0, proc.stderr
    assert summary_has(proc.stdout, "conflict", README_DST), proc.stdout
    line, = new_slot_lines(proc.stdout)
    assert line.removeprefix("  [new slot] ").partition(" -- ")[0] == f"{README_DST}: fresh-slot"
    assert "N/A: <reason>" in line


# --- what merge_file returns ---------------------------------------------------

BASE = "head\n" + slot_block("kept") + "tail\n"


def _merge(theirs: str, ours: str = BASE, base: str = BASE, tokens=None):
    return merge_file(base, theirs, ours, tokens or {})


def _added_names(*names: str) -> str:
    return "head\n" + slot_block("kept") + "".join(slot_block(n) for n in names) + "tail\n"


# Declared exception (internal hook): Hook: merge_module.parse_slots monkeypatched to raise a non-slot error on the name-read step; no public input makes that step raise.


# Declared exception (internal hook): Hook: merge_module._three_way_merge forced to fail (git merge-file unavailable); no public input makes the merge tool fail. The needs-value and slot-r.








# --- a filled slot whose placeholder upstream changed --------------------------

CHANGED_PREFIX = "  [changed slot placeholder] "


def changed_slot_lines(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if ln.startswith(CHANGED_PREFIX)]


def changed_names_in(line: str) -> tuple[list[str], int]:
    """Like `names_in`, for a `[changed slot placeholder]` line."""
    body = line.removeprefix(CHANGED_PREFIX).partition(" -- ")[0]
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
    # A placeholder-only change keeps the filled text and stages no file.
    # Change ordinary prose too so the staged merge has a recorded kind.
    return "Release note.\n\n" + text.replace(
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


@pytest.mark.parametrize("flag", ["--plan", "--stage"])
def test_plan_and_stage_name_a_filled_slot_whose_placeholder_upstream_changed(
    scenario, flag,
):
    fill_existing_slot(scenario)
    proc = upgrade(scenario, scenario.new_release(change_existing_placeholder), flag)
    assert proc.returncode == 0, proc.stderr
    line, = changed_slot_lines(proc.stdout)
    assert line.removeprefix(CHANGED_PREFIX).partition(" -- ")[0] == f"{README_DST}: existing-slot"
    assert new_slot_lines(proc.stdout) == []
    # The line is a note only: the file merges as before and keeps the adopter's text.
    assert any(re.match(r"^  .+? +\d+: ", line) and README_DST in line
               for line in proc.stdout.splitlines()), proc.stdout
    assert not summary_has(proc.stdout, "conflict", README_DST)
    if flag == "--stage":
        metadata = scenario.project / "dev/.cairn-upgrade/stage-metadata.json"
        assert json.loads(metadata.read_bytes())["kinds"][README_DST] == "clean-locally-modified"
        staged = (scenario.project / "dev" / ".cairn-upgrade" / "files"
                  / "dev" / "README.md")
        assert staged.read_text(encoding="utf-8") == "Release note.\n\n" + read_readme(scenario)
    assert "Adopter text." in read_readme(scenario)










def _filled(name: str, body: str) -> str:
    return "head\n" + slot_block(name, body) + "tail\n"












# --- how much is printed -------------------------------------------------------






# --- what reaches the terminal -------------------------------------------------

ESC_NAME = "gone\x1b[2Jslot‮"


def _hostile_adopter_slot(sc: Scenario) -> None:
    """A filled slot the new release does not have: the merge flags it."""
    write_readme(sc, read_readme(sc) + "\n" + slot_block(ESC_NAME, "Adopter text.\n"))


def _hostile_new_slot(sc: Scenario) -> Path:
    name = "new\x1b[31m\U0001F600slot"
    return sc.new_release(lambda t: with_slot_after_heading(t, name))


def _hostile_malformed_adopter(sc: Scenario) -> None:
    write_readme(sc, read_readme(sc) + "\n<!-- cairn:slot bad\x1b[2Jone‮ -->\n")




# Declared exception (internal hook): Hook: direct call to upgrade._print_upgrade_report with a hand-built review-only FilePlan; real runs print fixed text, so no public input reaches that.


# --- cases that must stay as they are ------------------------------------------
