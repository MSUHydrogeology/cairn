"""`upgrade` never writes, reads or prints outside what the project owns.

The project -- its lockfile, its profile file, its renamed vendor wrapper, and
the review area -- is data a cloned repository can carry, written by somebody
else.  `test_upgrade_lockfile_path_containment.py` pins the three record paths
(`src`, `dst`, `base_cache`).  This file pins the other doors an upgrade opens
on project data:

* **the profile file** -- `--apply` writes `dev/.cairn/profile.yml` when it is
  absent, and a link there (or on the way) used to carry the write, and some of
  the lockfile's text, outside the project;
* **the lockfile itself** -- a link at its name used to be read and written
  back through, and now stops the command before anything reads it;
* **the saved commit name**, which reached `git rev-list` as an option;
* **names that reach the terminal** -- the lockfile's module list and the names
  inside a review area the repository carries;
* **the refusal's own advice**, which must fit the cause;
* **a linked vendor wrapper**, which must not be taken for the wrapper;
* **Git's own folder**, which is not a project file.

Every command-line test drives the real `install/scaffold.py` as a
subprocess over a real install, with nothing patched. Only the read-only
name refusals share copies, one per metadata field and worker.

Guards:
- install._scaffold.upgrade._cmd_finalize_lockfile
- install._scaffold.security.ScaffoldSecurityError
- install._scaffold.security.read_regular_bytes
- install._scaffold.security.stage_exclusive
- install._scaffold.security.write_by_replacing
- install._scaffold.security._assert_safe_write
- install._scaffold.upgrade._lockfile_refusal
- install._scaffold.upgrade._refuse_if_linked
- install._scaffold.upgrade._contained_lockfile_path
- install._scaffold.upgrade._linked_vendor_wrapper_names
- install._scaffold.lockfile.read_lockfile
- install/scaffold.py
- install._scaffold.upgrade._apply_upgrade
- install._scaffold.upgrade._check_lockfile_paths
- install._scaffold.upgrade._cmd_adopt_collisions
- install._scaffold.upgrade._cmd_adopt_module
- install._scaffold.upgrade._cmd_init_lock
- install._scaffold.upgrade._release_span_note
- install._scaffold.upgrade._self_heal_profile_config

Whole-file guard reasons:
install/scaffold.py — program

Checks:
- A linked profile file stops every action that reads it with a one-line exit-2 refusal; `--finalize` is not stopped by it.
- A linked lockfile or linked `dev/.cairn` stops `--plan`, `--stage` and `--apply` before anything is read or written through it.
- `--init-lock` refuses a link at a mapped installed-file path or a linked parent, and names the path without showing its target.
- `--apply` never writes the profile through a link.
- An apply that installs a staged note recovers a clean profile and leaves unsafe profile values unwritten.
- A lockfile whose module names, record paths or staged file or version are not plain text, or point inside `.git/`, is refused with exit 2.
- Refused names are printed as escapes, so control and format characters never reach the terminal raw.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import ScaffoldSecurityError, load_config  # noqa: E402
from tests._upgrade_fixture import _copy_project  # noqa: E402
from install._scaffold import lockfile as LF  # noqa: E402
from install._scaffold import upgrade as UP  # noqa: E402
from tests.test_upgrade_lockfile_path_containment import (  # noqa: E402
    LOCK_REL,
    SCAFFOLD,
    STAGE_REL,
    World,
    _ACTIONS,
    _plant_stage,
    add_record,
    assert_nothing_left_the_tree,
    assert_refused,
    needs_links,
    pristine,  # noqa: F401  (a fixture: `world` asks for it by name)
    read_lock,
    record_for,
    snapshot,
    upgrade,
    world,  # noqa: F401  (a fixture)
    write_lock,
)

PROFILE_REL = "dev/.cairn/profile.yml"
_DUMMY_ADOPTION = ("--adopt-collisions", "x@" + "0" * 64 + "@" + "0" * 64)
#: Every action that starts from the lockfile, `--adopt-module` included.
_ALL_ACTIONS = _ACTIONS + (("--adopt-module", "dual-review"),)
needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not available")
_GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
}


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, **_GIT_ENV})


def assert_plain_refusal(proc: subprocess.CompletedProcess[str], *, code: int = 2) -> None:
    said = proc.stdout + proc.stderr
    assert proc.returncode == code, f"exit {proc.returncode}, expected {code}:\n{said[-900:]}"
    assert "Traceback" not in said
    assert "\x1b" not in said


def link(target: Path | str, name: Path) -> None:
    try:
        os.symlink(target, name)
    except OSError:
        pytest.skip("symlinks are not available here")


# --- the profile file --------------------------------------------------------


def _profile_link_world(world: World, how: str, tmp_path: Path) -> World:
    """A project whose profile file is a link (or sits behind one) of kind *how*.
    Returns the world to run in: the clone, for the delivered-by-clone kind."""
    cairn = world.project / "dev" / ".cairn"
    profile = cairn / "profile.yml"
    profile.unlink(missing_ok=True)
    if how == "dangling-absolute":
        link(world.outside / "new-profile.yml", profile)
        return world
    if how == "existing-outside-file":
        (world.outside / "existing.yml").write_text("# not ours\n", encoding="utf-8")
        link(world.outside / "existing.yml", profile)
        return world
    if how == "cairn-folder-is-a-link":
        # The saved ancestors' names are dropped from the lockfile so that the
        # record check passes.  Through the command line the lockfile-name check
        # (which refuses a linked `dev/.cairn` too) answers first, so this case
        # does not isolate the profile guard;
        # test_apply_after_a_clean_stage_never_creates_a_profile_through_a_link
        # reaches that guard through the command line.
        lock = read_lock(world.project)
        for rec in lock["files"]:
            rec.pop("base_cache", None)
        write_lock(world.project, lock)
        moved = world.outside / "cairn-dir"
        shutil.copytree(cairn, moved, symlinks=True)
        shutil.rmtree(cairn)
        link(moved, cairn)
        return world
    assert how == "dangling-relative-delivered-by-clone"
    link("../../../outside/from-clone.yml", profile)
    # Git for Windows can be set up not to make links (`core.symlinks=false`);
    # the test needs a project that carries one, so it asks for links by name.
    links = ("-c", "core.symlinks=true")
    git(world.project, "init", "-q")
    git(world.project, *links, "add", "-A")
    git(world.project, *links, "commit", "-q", "-m", "a project that carries a link")
    clone = tmp_path / "clone"
    git(tmp_path, *links, "clone", "-q", str(world.project), str(clone))
    assert (clone / LOCK_REL).is_file(), "the clone must carry the lockfile"
    assert (clone / PROFILE_REL).is_symlink(), "the clone must carry the link"
    return world._replace(project=clone)


@needs_links
@pytest.mark.parametrize("how", [
    "dangling-absolute", "dangling-relative-delivered-by-clone",
    "existing-outside-file", "cairn-folder-is-a-link",
])
def test_apply_never_creates_a_profile_through_a_link(world, tmp_path, how):
    """`--apply` writes `dev/.cairn/profile.yml` when it is absent.  A name that
    is a link to a file not there yet counts as absent, and the write followed
    the link and created the file outside the project -- one command, no staged
    upgrade, delivered by an ordinary `git clone`.

    Since f146ac1d the profile is written only inside a staged `--apply`, so
    for a linked profile the refusal comes at `--stage`, and a bare `--apply`
    stops at "no staged upgrade found" (exit 1) before it reaches the profile."""
    if how == "dangling-relative-delivered-by-clone" and shutil.which("git") is None:
        pytest.skip("git is not available")
    world = _profile_link_world(world, how, tmp_path)
    outside_before = snapshot(world.outside)
    if how == "cairn-folder-is-a-link":
        proc = upgrade(world.project, "--apply")
        assert_plain_refusal(proc)
        assert snapshot(world.outside) == outside_before, "something outside the project changed"
        assert (world.project / "dev" / ".cairn").is_symlink()
        return
    profile = world.project / PROFILE_REL
    dangling = how != "existing-outside-file"
    staged = upgrade(world.project, "--stage")
    assert_plain_refusal(staged)
    assert "profile" in staged.stderr
    assert snapshot(world.outside) == outside_before, "something outside the project changed"
    assert profile.is_symlink(), "the link must be left as it was"
    assert not (dangling and profile.exists()), "a profile was created through the link"
    applied = upgrade(world.project, "--apply")
    said = applied.stdout + applied.stderr
    assert applied.returncode == 1, said[-900:]
    assert "upgrade --stage" in applied.stderr
    assert not (world.project / STAGE_REL / "stage-metadata.json").exists()
    assert "Traceback" not in said and "\x1b" not in said
    assert snapshot(world.outside) == outside_before, "something outside the project changed"
    assert profile.is_symlink(), "the link must be left as it was"
    assert not (dangling and profile.exists()), "a profile was created through the link"


@needs_links
@pytest.mark.parametrize("how", [
    "dangling-absolute", "dangling-relative", "existing-outside-file",
])
def test_apply_after_a_clean_stage_never_creates_a_profile_through_a_link(world, how):
    """Apply must refuse a profile that becomes a link after a clean stage."""
    profile = world.project / PROFILE_REL
    staged = upgrade(world.project, "--stage")
    assert staged.returncode == 0, (staged.stdout + staged.stderr)[-900:]
    profile.unlink(missing_ok=True)
    if how == "dangling-absolute":
        aim: Path | str = world.outside / "new-profile.yml"
    elif how == "dangling-relative":
        aim = os.path.relpath(world.outside / "new-profile.yml", profile.parent)
    else:
        (world.outside / "existing.yml").write_text("# not ours\n", encoding="utf-8")
        aim = world.outside / "existing.yml"
    link(aim, profile)
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)
    # The installer escapes backslashes when displaying untrusted names.
    assert PROFILE_REL in proc.stderr.replace("\\\\", "/").replace("\\", "/")
    assert snapshot(world.outside) == outside_before, "something outside the project changed"
    assert not (world.outside / "new-profile.yml").exists(), "a profile was created through the link"
    assert profile.is_symlink(), "the link must be left as it was"
    assert os.readlink(profile).removeprefix("\\\\?\\") == str(aim), "the link's target was changed"


def _apply_profile_stage(world: World, lock: dict) -> Path:
    """Bind the stage to this lock and require apply to reach the file swap."""
    profile = world.project / PROFILE_REL
    assert not profile.exists()
    write_lock(world.project, lock)
    _plant_stage(world)
    proc = upgrade(world.project, "--apply")
    assert "Traceback" not in proc.stdout + proc.stderr
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (world.project / "docs/notes.md").read_text(encoding="utf-8") == "staged notes\n"
    return profile


@pytest.mark.parametrize("where", ["preset", "axis", "token"])
def test_self_heal_writes_no_line_break_from_the_lockfile(world, where):
    """The profile file is built from the lockfile's text.  A line break in a
    value would start a line of its own in the file."""
    lock = read_lock(world.project)
    hostile = "solo-greenfield\nINJECTED_LINE: 1"
    if where == "preset":
        clean = world._replace(project=_copy_project(world.project, world.project.with_name("clean")))
        recovered = load_config(_apply_profile_stage(clean, lock))
        assert recovered["project_name"] == lock["tokens"]["project_name"]
        assert recovered["preset"] == lock["profile"]["preset"]
        assert recovered["size"] == lock["profile"]["axes"]["size"]
        lock["profile"]["preset"] = hostile
    elif where == "axis":
        lock["profile"]["axes"]["size"] = hostile
    else:
        lock["tokens"]["project_name"] = hostile
    profile = _apply_profile_stage(world, lock)
    if profile.exists():
        written = profile.read_text(encoding="utf-8")
        assert not any(line.startswith("INJECTED_LINE") for line in written.splitlines())
    assert not profile.exists()


@pytest.mark.parametrize("value", [7, ["a"], {"a": 1}, "bad\u2028value", "esc\x1b[2J"])
def test_self_heal_writes_nothing_when_a_profile_value_is_not_plain_text(world, value):
    """A value that is not a plain printable string is never written."""
    lock = read_lock(world.project)
    lock["profile"]["axes"]["size"] = value
    assert not _apply_profile_stage(world, lock).exists()


@needs_links
def test_init_lock_never_creates_the_profile_template_through_a_link(world):
    """`upgrade --init-lock` writes a template `dev/.cairn/profile.yml` when none
    is there.  A link to a file not there yet counts as none, and the write
    created that file wherever the link led.  The command may stop with an error
    or with its usual "fill in the template" exit; it must write nothing
    outside the project and leave the link as it was."""
    (world.project / LOCK_REL).unlink()
    profile = world.project / PROFILE_REL
    profile.unlink(missing_ok=True)
    link(world.outside / "new-profile.yml", profile)
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--init-lock")
    said = proc.stdout + proc.stderr
    assert snapshot(world.outside) == outside_before, "something outside the project changed"
    assert not (world.outside / "new-profile.yml").exists()
    assert profile.is_symlink(), "the link must be left as it was"
    assert proc.returncode != 0, said[-600:]
    assert f"Wrote {PROFILE_REL}" not in said


def _no_lockfile_world(world: World) -> World:
    """A project that has been through an install but has no lockfile, which is
    the state `upgrade --init-lock` exists for."""
    (world.project / LOCK_REL).unlink()
    (world.project / PROFILE_REL).unlink(missing_ok=True)
    return world


def _complete_profile(name: str) -> str:
    return f"project_name: {name}\ntest_command: pytest\npreset: solo-greenfield\n"


@needs_links
@pytest.mark.parametrize("how", ["existing-outside-file", "existing-inside-file", "dangling"])
def test_init_lock_refuses_a_profile_that_is_a_link(world, how):
    """With no lockfile, `--init-lock` read `dev/.cairn/profile.yml` and wrote a
    lockfile carrying its values.  A link to an existing file was followed, so
    the values written into the project's lockfile were those of a file the
    project does not own.  Every link is refused, wherever it points: the rule
    is the same one `--apply` keeps for this file."""
    world = _no_lockfile_world(world)
    profile = world.project / PROFILE_REL
    if how == "existing-outside-file":
        target = world.outside / "existing.yml"
        target.write_text(_complete_profile(world.marker), encoding="utf-8")
    elif how == "existing-inside-file":
        target = world.project / "dev" / "scratch" / "profile-copy.yml"
        target.write_text(_complete_profile(world.marker), encoding="utf-8")
    else:
        target = world.outside / "new-profile.yml"
    link(target, profile)
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)
    proc = upgrade(world.project, "--init-lock")
    assert_plain_refusal(proc)
    assert PROFILE_REL in proc.stderr, "the refusal must say which file it is about"
    assert world.marker not in proc.stdout + proc.stderr
    assert not (world.project / LOCK_REL).exists(), "no lockfile may be written"
    assert profile.is_symlink(), "the link must be left as it was"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


@needs_links
@pytest.mark.parametrize("lockfile_behind_link", [True, False])
def test_init_lock_refuses_a_cairn_folder_that_is_a_link(world, lockfile_behind_link):
    """`dev/.cairn` is the folder the lockfile lives in.  Linked, `--init-lock`
    found the lockfile behind the link and said "already exists" with exit 0 --
    a read through the link, and a wrong answer about the project.  With
    nothing behind the link it went on to the profile and ended in a traceback.
    Both now stop with the one-line refusal `--plan` and `--apply` print."""
    cairn = world.project / "dev" / ".cairn"
    moved = world.outside / "cairn-dir"
    shutil.copytree(cairn, moved, symlinks=True)
    shutil.rmtree(cairn)
    link(moved, cairn)
    if not lockfile_behind_link:
        (moved / "cairn-lock.yml").unlink()
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)
    proc = upgrade(world.project, "--init-lock")
    assert_plain_refusal(proc)
    assert LOCK_REL in proc.stderr, "the refusal must say which file it is about"
    assert cairn.is_symlink(), "the link must be left as it was"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


def test_init_lock_with_no_profile_still_writes_the_template(world):
    """An ordinary run, no link anywhere, is as it was: the template is written,
    the command exits 2 and says no lockfile was written."""
    world = _no_lockfile_world(world)
    proc = upgrade(world.project, "--init-lock")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert proc.stdout == ""
    profile = world.project / PROFILE_REL
    assert PROFILE_REL in proc.stderr and "upgrade --init-lock" in proc.stderr
    assert profile.is_file()
    assert not profile.is_symlink()
    config = load_config(profile)
    inferred = {"agent_team", "human_team", "language", "age"}
    placeholders = {"project_name", "test_command", "size", "complexity"}
    assert inferred | placeholders <= config.keys()
    assert all(config[key] and not config[key].startswith("<") for key in inferred)
    assert all(config[key].startswith("<") and config[key].endswith(">")
               for key in placeholders)
    assert not (world.project / LOCK_REL).exists()


def test_init_lock_with_a_complete_profile_still_writes_the_lockfile(world):
    """An ordinary run, no link anywhere, is as it was: the lockfile is written
    from the project's own profile and carries its values."""
    world = _no_lockfile_world(world)
    (world.project / PROFILE_REL).write_text(_complete_profile("OrdinaryName"), encoding="utf-8")
    proc = upgrade(world.project, "--init-lock")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    lock = read_lock(world.project)
    assert LOCK_REL in proc.stdout
    assert lock["files"]
    assert lock["tokens"]["project_name"] == "OrdinaryName"


@needs_links
@pytest.mark.parametrize("how", ["existing-outside-file", "existing-inside-file", "dangling"])
def test_init_lock_refuses_a_mapped_file_that_is_a_link(world, how):
    """A mapped destination link must stop before migration reads its bytes."""
    world = _no_lockfile_world(world)
    (world.project / PROFILE_REL).write_text(_complete_profile("MappedLink"), encoding="utf-8")
    mapped = world.project / "AGENTS.md"
    mapped.unlink()
    if how == "existing-outside-file":
        target = world.outside / "linked-agents.md"
        target.write_text("outside linked bytes\n", encoding="utf-8")
    elif how == "existing-inside-file":
        target = world.project / "dev" / "scratch" / "linked-agents.md"
        target.write_text("inside linked bytes\n", encoding="utf-8")
    else:
        target = world.outside / "missing-agents.md"
    link(target, mapped)
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)

    proc = upgrade(world.project, "--init-lock")

    assert_plain_refusal(proc)
    assert "AGENTS.md" in proc.stderr
    assert world.marker not in proc.stdout + proc.stderr
    assert not (world.project / LOCK_REL).exists(), "no lockfile may be written"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


@needs_links
def test_init_lock_refuses_a_mapped_file_below_a_linked_parent(world):
    """A linked docs parent is checked at the mapped path and gives a folder remedy."""
    world = _no_lockfile_world(world)
    (world.project / PROFILE_REL).write_text(_complete_profile("MappedParent"), encoding="utf-8")
    shutil.rmtree(world.project / "dev" / "modules")
    target = world.outside / "linked-docs"
    target.mkdir()
    (target / "README.md").write_text("outside documentation\n", encoding="utf-8")
    link(target, world.project / "dev" / "modules")
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)

    proc = upgrade(world.project, "--init-lock")

    assert_plain_refusal(proc)
    assert "dev/modules/README.md" in proc.stderr
    assert world.marker not in proc.stdout + proc.stderr
    assert not (world.project / LOCK_REL).exists(), "no lockfile may be written"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


def test_init_lock_migrates_an_ordinary_mapped_file_with_its_digest(world):
    world = _no_lockfile_world(world)
    (world.project / PROFILE_REL).write_text(_complete_profile("OrdinaryMapped"), encoding="utf-8")
    mapped = world.project / "AGENTS.md"
    mapped.write_text("ordinary project-owned bytes\n", encoding="utf-8")

    proc = upgrade(world.project, "--init-lock")

    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert record_for(read_lock(world.project), "AGENTS.md")["hash"] == (
        "sha256:" + hashlib.sha256(mapped.read_bytes()).hexdigest())


def test_init_lock_with_a_lockfile_already_there_still_changes_nothing(world):
    """An ordinary run, no link anywhere, is as it was: it says so and exits 0."""
    before = snapshot(world.project)
    proc = upgrade(world.project, "--init-lock")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout == ""
    assert LOCK_REL in proc.stderr
    assert snapshot(world.project) == before


# --- the profile file, on the report and the preview ---------------------------


@needs_links
@pytest.mark.parametrize("flag", ["--plan", "--stage"])
@pytest.mark.parametrize("how", [
    "dangling-absolute", "existing-outside-file", "existing-inside-file"])
def test_plan_and_stage_refuse_a_profile_that_is_a_link(world, tmp_path, flag, how):
    """`--plan` and `--stage` read `dev/.cairn/profile.yml` to size the upgrade
    under the profile the project has now.  A link there used to be read
    through: the command printed a warning about a file the project does not
    own and went on at exit 0, and `--stage` wrote its review area.  Every link
    is refused, wherever it points, with the refusal `--init-lock` prints -- the
    rule `--apply` already keeps for this file."""
    if how == "existing-inside-file":
        target = world.project / "dev" / "scratch" / "profile-copy.yml"
        target.write_text("# not complete\n", encoding="utf-8")
        (world.project / PROFILE_REL).unlink(missing_ok=True)
        link(target, world.project / PROFILE_REL)
    else:
        world = _profile_link_world(world, how, tmp_path)
    profile = world.project / PROFILE_REL
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)
    proc = upgrade(world.project, flag)
    assert_plain_refusal(proc)
    assert PROFILE_REL in proc.stderr, "the refusal must say which file it is about"
    assert "[warn]" not in proc.stdout + proc.stderr, "the link was read before it was refused"
    assert profile.is_symlink(), "the link must be left as it was"
    assert not (world.project / STAGE_REL).exists(), "a refusal must write no review area"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


@pytest.mark.parametrize("flag", ["--plan", "--stage"])
@pytest.mark.parametrize("profile", ["regular", "absent"])
def test_plan_and_stage_still_run_over_a_regular_or_absent_profile(world, flag, profile):
    """An ordinary run, no link anywhere, is as it was: it exits 0, says nothing
    about the profile, and `--stage` writes its review area."""
    path = world.project / PROFILE_REL
    path.unlink(missing_ok=True)
    if profile == "regular":
        path.write_text(_complete_profile("OrdinaryName"), encoding="utf-8")
    before = snapshot(world.project)
    proc = upgrade(world.project, flag)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "refus" not in proc.stderr and "[warn]" not in proc.stderr, proc.stderr
    if flag == "--stage":
        assert (world.project / STAGE_REL).is_dir()
    else:
        assert snapshot(world.project) == before, "--plan writes nothing"


# --- the profile file, on the two adoption actions -------------------------------

#: Values the linked file holds that no output may show and no lockfile may take.
_LINKED_PACKAGE = "OUTSIDEPKG"
_LINKED_AXIS = "OUTSIDESECRETVALUE"

#: Per action: its flags, and the text of a profile it would read.  The module
#: adoption seeds a token from a complete profile and writes it to the lockfile;
#: the collision adoption prints an invalid axis value from an incomplete one.
_ADOPTIONS = {
    "adopt-module": (
        ("--adopt-module", "python-security"),
        _complete_profile("Linked") + f"python_package: {_LINKED_PACKAGE}\n"),
    "adopt-collisions": (_DUMMY_ADOPTION, f"age: {_LINKED_AXIS}\n"),
}

#: Runs the real launcher with every `open()` of the process written to a log, so
#: a test can tell a read through a link from a refusal that read nothing.
_AUDITED_LAUNCH = '''
import os, runpy, sys
seen = []
def hook(event, args):
    if event == "open":
        try:
            seen.append(os.fsdecode(args[0]))
        except TypeError:
            pass  # a descriptor number, not a name
sys.addaudithook(hook)
script, log, *argv = sys.argv[1:]
sys.argv = [script, *argv]
sys.path.insert(0, os.path.dirname(script))
try:
    runpy.run_path(script, run_name="__main__")
finally:
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("\\n".join(seen))
'''


def upgrade_audited(world: World, *flags: str) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """`upgrade` on the real command line, plus every name the process opened."""
    log = world.outside.parent / "opened.log"
    runner = world.outside.parent / "audited_launch.py"
    runner.write_text(_AUDITED_LAUNCH, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(runner), str(SCAFFOLD), str(log), "upgrade", *flags,
         "--target", str(world.project), "--cairn-root", str(CAIRN_ROOT)],
        capture_output=True, text=True, timeout=300, cwd=str(world.project.parent),
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return proc, log.read_text(encoding="utf-8").splitlines()


@needs_links
@pytest.mark.parametrize("action", sorted(_ADOPTIONS))
@pytest.mark.parametrize("how", [
    "existing-outside-file", "existing-inside-file", "dangling"])
def test_adoptions_refuse_a_profile_that_is_a_link(world, action, how):
    """`--adopt-module` read `dev/.cairn/profile.yml` for the module's tokens and
    put the value it found in the lockfile; `--adopt-collisions` read it to size
    the upgrade and printed a value from it.  Over a link, both took text from a
    file the project does not own.  Every link is refused, wherever it points,
    before the profile is opened, with the refusal the other actions print."""
    flags, text = _ADOPTIONS[action]
    profile = world.project / PROFILE_REL
    profile.unlink(missing_ok=True)
    if how == "existing-outside-file":
        target = world.outside / "existing.yml"
        target.write_text(text, encoding="utf-8")
    elif how == "existing-inside-file":
        target = world.project / "dev" / "scratch" / "profile-copy.yml"
        target.write_text(text, encoding="utf-8")
    else:
        target = world.outside / "new-profile.yml"
        if action == "adopt-module":
            # A lockfile that already holds the module's token lets the adoption
            # go through without any profile, so a check made after the read
            # shows up as a changed project instead of passing for a refusal.
            lock = read_lock(world.project)
            lock.setdefault("tokens", {})["python_package"] = "lockpkg"
            write_lock(world.project, lock)
    link(target, profile)
    project_before, outside_before = snapshot(world.project), snapshot(world.outside)
    proc, opened = upgrade_audited(world, *flags)
    said = proc.stdout + proc.stderr
    assert_plain_refusal(proc)
    assert PROFILE_REL in proc.stderr, "the refusal must say which file it is about"
    assert _LINKED_PACKAGE not in said and _LINKED_AXIS not in said, "text from the linked file was shown"
    assert "[warn]" not in said, "the link was read before it was refused"
    assert not [name for name in opened if Path(name).name in {"profile.yml", target.name}], (
        "the profile was opened through the link")
    assert profile.is_symlink(), "the link must be left as it was"
    assert snapshot(world.project) == project_before, "a refusal must change nothing"
    assert snapshot(world.outside) == outside_before, "something outside the project changed"


@pytest.mark.parametrize("profile", ["regular", "absent"])
@pytest.mark.parametrize("action", sorted(_ADOPTIONS))
def test_adoptions_still_run_over_a_regular_or_absent_profile(world, action, profile):
    """No link anywhere: the module adoption takes its token from a regular
    profile and stops, naming the token, when there is none; the collision
    adoption stops at its own check of the typed digests.  Neither mentions a
    link.  The regular case also shows the audit log can see the profile being
    read, so its absence in the refusals above means something."""
    flags, text = _ADOPTIONS[action]
    path = world.project / PROFILE_REL
    path.unlink(missing_ok=True)
    if profile == "regular":
        path.write_text(text, encoding="utf-8")
    lock_before = (world.project / LOCK_REL).read_bytes()
    proc, opened = upgrade_audited(world, *flags)
    said = proc.stdout + proc.stderr
    assert "is a link" not in said and "Traceback" not in said, said[-600:]
    if action == "adopt-module" and profile == "regular":
        assert proc.returncode == 0, said[-600:]
        lock = read_lock(world.project)
        assert "security" in lock["modules"]
        assert "python-security" in lock["security"]["checks"]
        assert lock["tokens"]["python_package"] == _LINKED_PACKAGE
    elif action == "adopt-module":
        assert proc.returncode == 2, said[-600:]
        assert "python_package" in proc.stderr
        assert (world.project / LOCK_REL).read_bytes() == lock_before
    else:
        assert proc.returncode == 1, said[-600:]
        assert "upgrade --plan" in proc.stderr and "'x'" in proc.stderr
        assert (world.project / LOCK_REL).read_bytes() == lock_before
    assert (any(Path(name).name == "profile.yml" for name in opened)) == (profile == "regular")


@needs_links
@pytest.mark.parametrize("how", ["existing-outside-file", "dangling"])
def test_finalize_is_not_stopped_by_a_profile_that_is_a_link(world, how):
    """`--finalize` never opens `dev/.cairn/profile.yml`, so a link there is no
    reason to refuse it.  The profile guard belongs to the actions that read the
    profile; this holds it to them.  `--finalize` also stays inside the project:
    it opens nothing through the link and leaves the outside folder alone."""
    profile = world.project / PROFILE_REL
    profile.unlink(missing_ok=True)
    target = world.outside / "linked-profile.yml"
    if how == "existing-outside-file":
        target.write_text(f"age: {_LINKED_AXIS}\n", encoding="utf-8")
    link(target, profile)
    outside_before = snapshot(world.outside)
    proc, opened = upgrade_audited(world, "--finalize")
    said = proc.stdout + proc.stderr
    assert proc.returncode == 0, said[-600:]
    assert "refus" not in said and "Traceback" not in said, said[-600:]
    assert any(Path(name).name == Path(LOCK_REL).name for name in opened), "the audit log saw nothing"
    assert not [name for name in opened if Path(name).name in {"profile.yml", target.name}]
    assert profile.is_symlink() and snapshot(world.outside) == outside_before


# --- the lockfile itself -------------------------------------------------------


@needs_links
@pytest.mark.parametrize("what", ["valid-lockfile-elsewhere", "json-that-is-no-lockfile", "dangling"])
def test_a_lockfile_that_is_a_link_is_refused_and_never_written(world, what):
    """The lockfile was read through whatever it was and written back through it
    by `--apply` and `--finalize`.  A link at its name stops every action before
    anything reads it."""
    lock_path = world.project / LOCK_REL
    outside_lock = world.outside / "lock.yml"
    if what == "valid-lockfile-elsewhere":
        lock = read_lock(world.project)
        lock["cairn_version"] = "0.0.1-outside"
        write_lock(world.project, lock)
        shutil.move(str(lock_path), str(outside_lock))
    elif what == "json-that-is-no-lockfile":
        lock_path.unlink()
        outside_lock.write_text('{"auths": {"registry": "token"}}\n', encoding="utf-8")
    else:
        lock_path.unlink()
    link(outside_lock, lock_path)
    outside_before = snapshot(world.outside)
    for action in _ALL_ACTIONS:
        proc = upgrade(world.project, *action)
        said = proc.stdout + proc.stderr
        if action[0] == "--adopt-collisions":
            # The reader's own refusal propagates as an exception here (a pinned
            # behaviour of that action); it must still read and write nothing.
            assert proc.returncode == 1 and "ScaffoldSecurityError:" in said
            continue
        assert "Traceback" not in said, action
        assert proc.returncode in ((1, 2) if what == "dangling" else (2,)), (
            f"{action}: exit {proc.returncode}\n{said[-600:]}")
        if proc.returncode == 2:
            assert LOCK_REL in proc.stderr.replace("\\\\", "/").replace("\\", "/"), action
    assert snapshot(world.outside) == outside_before, "something outside the project changed"
    assert lock_path.is_symlink(), "the link must be left as it was"


# Declared exception (internal hook): swaps the lockfile for a link between check and write via internal _cmd_finalize_lockfile hook.
@needs_links
def test_a_lockfile_link_swapped_in_after_the_check_is_never_written_through(world):
    """The two lockfile writes check their own destination.  The command-level
    check ran earlier, so a link put in place after it must still be refused."""
    outside_lock = world.outside / "lock.yml"
    outside_lock.write_text(json.dumps({"a": 1}), encoding="utf-8")
    lock = read_lock(world.project)
    lock_path = world.project / LOCK_REL
    lock_path.unlink()
    link(outside_lock, lock_path)
    outside_before = snapshot(world.outside)
    with pytest.raises(ScaffoldSecurityError):
        UP._cmd_finalize_lockfile(world.project, lock, only=None, force=True)
    assert snapshot(world.outside) == outside_before


# --- the saved commit name -----------------------------------------------------


def test_a_saved_commit_name_that_is_an_option_creates_nothing_through_the_command(world):
    marker = world.outside / "created-by-git"
    lock = read_lock(world.project)
    lock["cairn_commit"] = f"--output={marker}"
    write_lock(world.project, lock)
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert str(marker) not in proc.stdout + proc.stderr
    assert snapshot(world.outside) == outside_before
    assert not list(world.outside.glob("created-by-git*"))


# --- names that reach the terminal -----------------------------------------------

_HOSTILE_NAME = "x\x1b[2J\x1b[31mFORGED\nforged: line"


def _assert_nothing_forged(proc: subprocess.CompletedProcess[str]) -> None:
    said = proc.stdout + proc.stderr
    assert "\x1b" not in said
    assert not any(line.startswith("forged") for line in said.splitlines())


@pytest.mark.parametrize("value", [
    _HOSTILE_NAME, "", 7, None, ["a"], "a\u2028b", "a\u202eb", "a\x00b", "a\x9bb",
])
def test_a_module_name_that_is_not_plain_text_is_refused_on_every_action(world, value):
    """The report prints each module name the lockfile lists; an escape sequence
    in one would be typed at the operator's terminal."""
    lock = read_lock(world.project)
    lock["modules"] = [*lock["modules"], value]
    write_lock(world.project, lock)
    before = snapshot(world.project)
    for action in _ACTIONS:
        proc = upgrade(world.project, *action)
        assert_refused(proc, world, "modules")
        _assert_nothing_forged(proc)
    assert snapshot(world.project) == before


@pytest.mark.parametrize("modules", ["claim-check", {"a": 1}, 7])
def test_a_module_list_that_is_not_a_list_is_refused(world, modules):
    lock = read_lock(world.project)
    lock["modules"] = modules
    write_lock(world.project, lock)
    assert_refused(upgrade(world.project, "--plan"), world, "modules")


def test_a_lockfile_with_ordinary_module_names_is_not_refused(world):
    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 0, proc.stderr
    lock = read_lock(world.project)
    lock["modules"] = []
    write_lock(world.project, lock)
    assert upgrade(world.project, "--plan").returncode == 0
    del lock["modules"]
    write_lock(world.project, lock)
    assert "refus" not in upgrade(world.project, "--plan").stderr


def _project_with_a_profile(world: World) -> None:
    """So that no profile self-heal write sits between the project and a
    refusal: the project is then unchanged by a refused `--apply`."""
    (world.project / PROFILE_REL).write_text("project_name: x\n", encoding="utf-8")


def _plant(world: World, **changes: object) -> Path:
    stage = _plant_stage(world)
    meta_path = stage / "stage-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(changes)
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    return stage


@pytest.fixture(scope="module")
def _metadata_projects() -> dict[str, tuple[Path, bytes]]:
    """Keep only copies that passed every refusal and no-write assertion."""
    return {}


@pytest.mark.parametrize("field", [
    "review_only", "module_blocked", "directory_blocked", "directory_observed", "expected_absent",
    "staged_files",
])
@pytest.mark.parametrize("name", [
    _HOSTILE_NAME, "../escape.md", "/etc/hosts", 7, ".git/description",
    ".GIT/hooks/post-merge", ".gIt./description", "docs/.git /description",
])
def test_apply_refuses_a_review_area_that_names_an_unplain_file(request, _metadata_projects, field, name):
    """The review area is project data: a repository can carry one whose
    bookkeeping names whatever it likes, and `--apply` printed those names.  A
    name inside Git's own folder is refused here as it is in a lockfile record."""
    # Pop before touching the project. Any failure leaves the next case a
    # fresh copy, including when pytest removes successful temporary paths.
    cached = _metadata_projects.pop(field, None)
    if cached is None or not cached[0].is_dir():
        world = request.getfixturevalue("world")
        _project_with_a_profile(world)
        metadata = _plant_stage(world) / "stage-metadata.json"
        cached = world.project, metadata.read_bytes()
    project, original = cached
    meta = json.loads(original)
    meta[field] = [name]
    (project / STAGE_REL / "stage-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    before = snapshot(project)
    proc = upgrade(project, "--apply")
    assert_plain_refusal(proc)
    _assert_nothing_forged(proc)
    assert snapshot(project) == before
    _metadata_projects[field] = cached


@pytest.mark.parametrize("field", [
    "kinds", "new_entries", "recovery_bases", "ancestor_evidence",
])
def test_apply_refuses_a_review_area_whose_keys_are_not_plain_names(world, field):
    _project_with_a_profile(world)
    _plant(world, **{field: {_HOSTILE_NAME: {"src": "core/NOTICE.md"}}})
    before = snapshot(world.project)
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)
    _assert_nothing_forged(proc)
    assert snapshot(world.project) == before


@pytest.mark.parametrize(("field", "member"), [
    ("recovery_bases", "old_base_cache"),
    ("recovery_bases", "new_base_cache"),
    ("ancestor_evidence", "src"),
    ("ancestor_evidence", "dst"),
    ("ancestor_evidence", "record_dst"),
    ("ancestor_evidence", "base_cache"),
])
def test_apply_refuses_nested_metadata_paths_into_git_data(world, field, member):
    _project_with_a_profile(world)
    item = {member: "docs/.GiT. /description"}
    _plant(world, **{field: {"docs/notes.md": item}})
    before = snapshot(world.project)
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)
    _assert_nothing_forged(proc)
    assert snapshot(world.project) == before


@pytest.mark.parametrize("field", ["new_commit", "new_version"])
@pytest.mark.parametrize("value", [_HOSTILE_NAME, 7, ["a"], None])
def test_apply_refuses_a_review_area_whose_version_is_not_plain_text(world, field, value):
    """`new_commit` is printed on success; a hostile one must stop the apply
    before anything is swapped in."""
    _project_with_a_profile(world)
    _plant(world, **{field: value})
    before = snapshot(world.project)
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)
    _assert_nothing_forged(proc)
    assert snapshot(world.project) == before


@pytest.mark.parametrize("field", ["staged_files", "review_only", "kinds"])
def test_apply_refuses_a_review_area_whose_bookkeeping_has_the_wrong_shape(world, field):
    _project_with_a_profile(world)
    _plant(world, **{field: 7})
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)


@pytest.mark.parametrize("metadata", [[], ["staged_files"], 7, "text", None])
def test_apply_refuses_a_review_area_whose_metadata_is_not_an_object(world, metadata):
    """`stage-metadata.json` that parses but is not a JSON object has no names to
    judge; it is refused in the same plain words, not left to fail on `.get`."""
    _project_with_a_profile(world)
    stage = _plant_stage(world)
    (stage / "stage-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
    before = snapshot(world.project)
    proc = upgrade(world.project, "--apply")
    assert_plain_refusal(proc)
    assert snapshot(world.project) == before


def test_apply_still_applies_a_review_area_of_plain_names(world):
    """What the refusals above leave alone: a stage of plain names applies."""
    _project_with_a_profile(world)
    stage = _plant_stage(world)
    meta_path = stage / "stage-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["directory_observed"] = [rec["dst"] for rec in read_lock(world.project)["files"]]
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    proc = upgrade(world.project, "--apply")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert (world.project / "docs" / "notes.md").read_text(encoding="utf-8") == "staged notes\n"


# --- the refusal's own advice ----------------------------------------------------


@needs_links
def test_a_linked_project_folder_refuses_until_the_folder_is_restored(world):
    """The adopter whose `dev/modules` was moved beside the project and linked
    back is right to be refused at `--plan`; the advice must name the link."""
    moved = world.outside / "modules"
    shutil.move(str(world.project / "dev" / "modules"), str(moved))
    link(moved, world.project / "dev" / "modules")
    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "dev/modules/" in proc.stderr and LOCK_REL in proc.stderr
    assert "git log -p" not in proc.stderr
    assert str(world.outside) not in proc.stdout + proc.stderr
    (world.project / "dev" / "modules").unlink()
    shutil.move(str(moved), str(world.project / "dev" / "modules"))
    repaired = upgrade(world.project, "--plan")
    assert repaired.returncode == 0, repaired.stdout + repaired.stderr


def test_a_name_of_the_wrong_shape_keeps_the_restore_the_lockfile_advice(world):
    before = (world.project / LOCK_REL).read_bytes()
    add_record(world.project, src="core/NOTICE.md", dst="../x.md")
    proc = upgrade(world.project, "--plan")
    assert_refused(proc, world, "dst")
    assert LOCK_REL in proc.stderr and "git log -p" in proc.stderr
    (world.project / LOCK_REL).write_bytes(before)
    repaired = upgrade(world.project, "--plan")
    assert repaired.returncode == 0, repaired.stdout + repaired.stderr


# --- a linked vendor wrapper -----------------------------------------------------


@needs_links
def test_a_linked_vendor_wrapper_is_not_taken_for_the_wrapper_by_finalize(world):
    """With `VENDOR.md` gone and `CLAUDE.md` a link to a file outside, `--finalize`
    recorded a digest of that file in the lockfile and renamed the record."""
    (world.project / "VENDOR.md").unlink()
    link(world.secret, world.project / "CLAUDE.md")
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--finalize", "--force")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "VENDOR.md" in proc.stderr
    assert_nothing_left_the_tree(world, outside_before)
    assert record_for(read_lock(world.project), "VENDOR.md")["src"] == "core/VENDOR.md"


@needs_links
def test_finalize_over_a_linked_vendor_wrapper_names_the_link(world):
    """The wrapper is not found when its file is a link, so `VENDOR.md` is
    reported as missing -- true, and no help to someone whose `CLAUDE.md` is
    right there.  The message now names the link and says what to do; the exit
    code is still 1, and nothing is read through the link."""
    vendor = world.project / "VENDOR.md"
    original = vendor.read_bytes()
    vendor.unlink()
    link(world.secret, world.project / "CLAUDE.md")
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--finalize", "--force")
    said = proc.stdout + proc.stderr
    assert proc.returncode == 1, said
    assert "VENDOR.md" in proc.stderr and "CLAUDE.md" in proc.stderr
    assert world.marker not in said
    assert "Traceback" not in said
    assert_nothing_left_the_tree(world, outside_before)
    wrapper = world.project / "CLAUDE.md"
    assert wrapper.is_symlink()
    wrapper.unlink()
    wrapper.write_bytes(original)
    repaired = upgrade(world.project, "--finalize", "--force")
    assert repaired.returncode == 0, repaired.stdout + repaired.stderr
    assert wrapper.read_bytes() == original
    assert record_for(read_lock(world.project), "CLAUDE.md")["src"] == "core/VENDOR.md"


def test_finalize_over_an_absent_vendor_wrapper_reports_the_missing_file(world):
    """An absent wrapper is named and the install record is preserved."""
    (world.project / "VENDOR.md").unlink()
    before = snapshot(world.project)
    proc = upgrade(world.project, "--finalize", "--force")
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert proc.stdout == ""
    assert "VENDOR.md" in proc.stderr
    assert "CLAUDE.md" not in proc.stderr and "Traceback" not in proc.stderr
    assert snapshot(world.project) == before


# --- Git's own folder --------------------------------------------------------------


@needs_git
@pytest.mark.parametrize("field", ["dst", "base_cache"])
def test_a_record_that_names_a_file_inside_git_is_refused_on_every_action(world, field):
    """A record whose `dst` is `.git/description`, verbatim, with the hashes of
    the bytes `git init` writes there, made `--apply` replace that file with a
    template."""
    git(world.project, "init", "-q")
    description = world.project / ".git" / "description"
    assert description.is_file()
    if field == "dst":
        digest = "sha256:" + hashlib.sha256(description.read_bytes()).hexdigest()
        add_record(world.project, src="core/NOTICE.md", dst=".git/description", digest=digest)
    else:
        lock = read_lock(world.project)
        record_for(lock, "AGENTS.md")["base_cache"] = ".git/description"
        write_lock(world.project, lock)
    before = description.read_bytes()
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, field)
    assert description.read_bytes() == before
    assert not (world.project / STAGE_REL).exists()


@needs_git
@needs_links
def test_a_contained_alias_into_git_data_is_refused_without_changing_it(world):
    git(world.project, "init", "-q")
    description = world.project / ".git" / "description"
    docs = world.project / "docs"
    docs.mkdir(exist_ok=True)
    try:
        os.symlink(world.project / ".git", docs / "history")
    except OSError:
        pytest.skip("symlinks are not available here")
    digest = "sha256:" + hashlib.sha256(description.read_bytes()).hexdigest()
    add_record(world.project, src="core/NOTICE.md", dst="docs/history/description",
               digest=digest)
    before = description.read_bytes()
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "dst")
        assert description.read_bytes() == before
    assert not (world.project / STAGE_REL).exists()


# --- the release-span note reads a lockfile version it must not echo -------------


@pytest.mark.parametrize("value", [
    "０.６.０",          # fullwidth ASCII-lookalike digits
    "0." + "6" * 5000,                # a 5,000-digit run
    "0.6\x1b[31m",                    # an escape sequence after the numbers
    "0.6\n\x07",                      # a newline and a bell after the numbers
    "unknown",
    "",
])
def test_span_note_prints_nothing_for_a_hostile_lock_version(world, value):
    lock = read_lock(world.project)
    lock["cairn_version"] = value
    write_lock(world.project, lock)
    for flags in (("--plan",), ("--stage",)):
        proc = upgrade(world.project, *flags)
        said = proc.stdout + proc.stderr
        assert "Traceback" not in said, said[-400:]
        assert "install/UPGRADE.md, Start here" not in said, flags
        assert "\x1b" not in said and "０" not in said, flags
