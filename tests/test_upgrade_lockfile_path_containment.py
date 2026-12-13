"""`upgrade` never reads a path outside the tree the lockfile names it in.

A project's lockfile (`dev/.cairn/cairn-lock.yml`) is project data: a cloned
repository can carry one that somebody else wrote.  Each file record names
three paths, and `upgrade` reads all of them:

* `src` -- the upstream template, read from **Cairn's own `templates/` tree**;
* `dst` -- the project file, read from **the project**;
* `base_cache` -- the saved merge ancestor, read from **the project**.

None of them may lead out of its tree, by `..`, by an absolute name, or through
a link.  Before the fix a `src` of `../../..` made `upgrade --stage` copy any
file the user could read into the review area, and `--apply` then wrote that
text into a tracked project file.

Four groups of tests, because they ask different questions:

* **Project data alone.**  The real command line (`bootstrap/scaffold.py`, a
  subprocess) runs `upgrade` over a real install whose lockfile -- or whose
  folders -- were edited, with no patching.  Every action that reads the
  lockfile must refuse in fixed words, with a remedy, exit 2, and change
  nothing.  Nothing from outside the tree may reach the project, the review
  area, or the terminal.
* **The staged upgrade is project data too.**  `--apply` trusts the review area
  it finds; a link planted in it must be refused, not followed.
* **The guards themselves.**  The properties the command line cannot show: the
  upstream reader checks the path *before* it reads, and the lockfile check
  leaves a record with no path alone.
* **Wiring.**  Where each guard sits is pinned from the source, and the
  inventory of guards names each one.

Ordinary upgrade behaviour is pinned in `test_upgrade.py`; this file pins what
`upgrade` refuses.

Guards:
- install._scaffold.upgrade._lock_record_identity
- install._scaffold.upgrade._theirs_bytes
- install._scaffold.upgrade._theirs_text
- install._scaffold.security.ScaffoldSecurityError
- install._scaffold.security._read_regular_bytes
- install._scaffold.security._stage_exclusive
- install._scaffold.security._write_by_replacing
- install._scaffold.security._assert_safe_write
- install._scaffold.security._assert_fanout_contained
- install._scaffold.security._remove_unchanged_file
- install._scaffold.upgrade._git_read_binding_refusal
- install._scaffold.upgrade._lockfile_refusal
- install._scaffold.upgrade._refuse_if_linked
- install._scaffold.upgrade._contained_lockfile_path
- install._scaffold.upgrade._assert_stage_has_no_links
- install._scaffold.upgrade._assert_mapping_ownership
- install._scaffold.upgrade._linked_vendor_wrapper_names
- install._scaffold.upgrade._cannot_tell_refusal
- install._scaffold.lockfile.read_lockfile
- install._scaffold.lockfile._refuse_secret_tokens
- install/scaffold.py
- templates/core/NOTICE.md

Whole-file guard reasons:
install/scaffold.py — program
templates/core/NOTICE.md — copy

Checks:
- Every upgrade action that reads the lockfile refuses a record whose src,
  dst or base cache leads outside its tree, exits 2 and changes nothing.
- A refusal names the field and a remedy, and prints no outside text, no
  link target and no control characters.
- A link that stays inside the project is not refused.
- A staged upgrade holding a link is refused by apply and never followed.
- A hand-built review area cannot make apply record a path outside the
  project.
- A lockfile path with invisible characters is refused and shown escaped.
- A lockfile path that is not a plain relative name (not a string, empty, `..`,
  absolute, drive, backslash, control or format character) is refused, and the
  refusal stays short whatever the value is.
- A lockfile path that names git data is refused, whatever its letter case
  or link target.

Run from the cairn repo root:
    python -m pytest bootstrap/tests/test_upgrade_lockfile_path_containment.py
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import pytest

from tests._repo_root import repository_root

CAIRN_ROOT = repository_root(Path(__file__))
sys.path.insert(0, str(CAIRN_ROOT))

from install.scaffold import ScaffoldSecurityError  # noqa: E402  (the facade loads the engine)
from install._scaffold import upgrade as UP  # noqa: E402

SCAFFOLD = CAIRN_ROOT / "install" / "scaffold.py"
TEMPLATES_ROOT = CAIRN_ROOT / "templates"
UPGRADE_SOURCE = CAIRN_ROOT / "install" / "_scaffold" / "upgrade.py"
MUTATION_INVENTORY = CAIRN_ROOT / "install" / "_scaffold" / "SECURITY_MUTATIONS.md"
LOCK_REL = "dev/.cairn/cairn-lock.yml"
STAGE_REL = "dev/.cairn-upgrade"
BENIGN_NOTES = "notes the repository author committed\n"

#: Every upgrade action that reads the lockfile and so must refuse a bad record.
_ACTIONS = (
    ("--plan",),
    ("--stage",),
    ("--apply",),
    ("--finalize", "--force"),
    ("--adopt-collisions", "x@" + "0" * 64 + "@" + "0" * 64),
    ("--remove-retired",),
)

needs_links = pytest.mark.skipif(
    not hasattr(os, "symlink"), reason="symlinks are not available here")


# --- a real install, and the hostile data around it ---------------------------


@pytest.fixture(scope="session")
def pristine(tmp_path_factory) -> Path:
    """One real install through the real command line, copied for each test."""
    root = tmp_path_factory.mktemp("pristine")
    project = root / "proj"
    project.mkdir()
    profile = root / "profile.yml"
    profile.write_text(
        "project_name: LockPaths\ntest_command: pytest\npreset: solo-greenfield\n",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, str(SCAFFOLD), "--config", str(profile), "--target", str(project),
         "--cairn-root", str(CAIRN_ROOT), "--allow-dev", "--non-interactive"],
        capture_output=True, text=True, timeout=300,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    assert proc.returncode == 0, proc.stderr
    return project


class World(NamedTuple):
    project: Path
    outside: Path     # a folder beside the project: nothing in it may be read or changed
    secret: Path      # a file in it that holds the marker
    marker: str


@pytest.fixture
def world(pristine, tmp_path) -> World:
    project = tmp_path / "proj"
    shutil.copytree(pristine, project, symlinks=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    marker = "OUTSIDE-" + secrets.token_hex(8)
    secret = outside / "secret.md"
    secret.write_text(f"{marker}\nsecond line {marker}\n", encoding="utf-8")
    return World(project, outside, secret, marker)


def upgrade(project: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    """The real command line, as a person runs it."""
    return subprocess.run(
        [sys.executable, str(SCAFFOLD), "upgrade", *flags,
         "--target", str(project), "--cairn-root", str(CAIRN_ROOT)],
        capture_output=True, text=True, timeout=300, cwd=str(project.parent),
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )


def read_lock(project: Path) -> dict:
    lines = (project / LOCK_REL).read_text(encoding="utf-8").splitlines()
    return json.loads("\n".join(ln for ln in lines if not ln.lstrip().startswith("#")))


def write_lock(project: Path, lock: dict) -> None:
    path = project / LOCK_REL
    header = [ln for ln in path.read_text(encoding="utf-8").splitlines()
              if ln.lstrip().startswith("#")]
    path.write_text("\n".join(header) + "\n" + json.dumps(lock, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def record_for(lock: dict, dst: str) -> dict:
    return next(rec for rec in lock["files"] if rec["dst"] == dst)


def add_record(project: Path, *, src: str, dst: str, digest: str | None = None) -> None:
    """A new verbatim record.  *digest* is the hash both fields carry."""
    digest = digest or "sha256:" + "0" * 64
    lock = read_lock(project)
    lock["files"].append(
        {"src": src, "dst": dst, "verbatim": True, "hash": digest, "base_hash": digest})
    write_lock(project, lock)


def add_notes_record(project: Path, *, src: str, dst: str = "docs/notes.md") -> None:
    """A new record over a file the repository itself carries.  Its hashes match
    the file as committed, so the engine reads it as an untouched copy with an
    upstream change waiting -- the shape that is staged and applied without a
    word from anyone."""
    path = project / dst
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(BENIGN_NOTES, encoding="utf-8")
    add_record(project, src=src, dst=dst,
               digest="sha256:" + hashlib.sha256(path.read_bytes()).hexdigest())


def snapshot(root: Path) -> dict[str, tuple]:
    """Every file (bytes) and link (target) under *root*, with no link followed."""
    found: dict[str, tuple] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for name in dirnames + filenames:
            path = base / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                found[rel] = ("link", os.readlink(path))
            elif path.is_file():
                found[rel] = ("file", path.read_bytes())
    return found


def from_templates(path: Path) -> str:
    """The `src` a lockfile would need to reach *path* from Cairn's templates folder."""
    return os.path.relpath(path, TEMPLATES_ROOT)


def assert_refused(proc: subprocess.CompletedProcess[str], world: World, field: str) -> None:
    """Fixed words, a remedy, exit 2 -- and nothing from outside in what was said."""
    said = proc.stdout + proc.stderr
    assert proc.returncode == 2, f"expected a refusal (exit 2), got {proc.returncode}:\n{said[-900:]}"
    assert "Traceback" not in said
    assert f"{field!r}" in proc.stderr, "the refusal must name the field it refused"
    assert "refus" in proc.stderr
    assert "dev/.cairn/cairn-lock.yml" in proc.stderr, "the refusal must say where to look"
    assert world.marker not in said
    assert "\x1b" not in said


def assert_nothing_left_the_tree(world: World, outside_before: dict[str, tuple]) -> None:
    """The marker, and a digest of the outside file, are nowhere in the project,
    and the outside folder is exactly as it was."""
    digest = hashlib.sha256(world.secret.read_bytes()).hexdigest().encode()
    for path in world.project.rglob("*"):
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            assert world.marker.encode() not in data, f"outside text reached {path}"
            assert digest not in data, f"a digest of an outside file was recorded in {path}"
    assert snapshot(world.outside) == outside_before


# --- project data alone: the upstream side (`src`) ----------------------------


def test_a_src_that_climbs_out_of_the_source_tree_never_reaches_the_project(world):
    """The reported defect, end to end: a new record whose `src` is `../../..` to a
    file outside Cairn made `--stage` copy that file and `--apply` write it into a
    tracked project file, every step exiting 0."""
    add_notes_record(world.project, src=from_templates(world.secret))
    before, outside_before = snapshot(world.project), snapshot(world.outside)
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "src")
    assert snapshot(world.project) == before, "a refusal must change nothing"
    assert not (world.project / STAGE_REL).exists()
    assert (world.project / "docs/notes.md").read_text(encoding="utf-8") == BENIGN_NOTES
    assert_nothing_left_the_tree(world, outside_before)


def test_an_absolute_src_never_reaches_the_project(world):
    add_notes_record(world.project, src=str(world.secret))
    before, outside_before = snapshot(world.project), snapshot(world.outside)
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "src")
    assert snapshot(world.project) == before
    assert_nothing_left_the_tree(world, outside_before)


def test_a_mergeable_records_src_cannot_be_pointed_outside_either(world):
    """The same door on the merged-text path rather than the verbatim path: the
    outside text would be the upstream side of a three-way merge."""
    lock = read_lock(world.project)
    record_for(lock, "NOTICE.md")["src"] = from_templates(world.secret)
    write_lock(world.project, lock)
    outside_before = snapshot(world.outside)
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "src")
    assert_nothing_left_the_tree(world, outside_before)


# --- project data alone: the project side (`dst`, `base_cache`) ---------------


@pytest.mark.parametrize("how", ["dotdot", "absolute"])
def test_a_dst_that_leaves_the_project_is_refused_on_every_action(world, how):
    """`--stage` already refused to write there; the rest read the file first and
    `--finalize` recorded a digest of it in the lockfile."""
    target = world.outside / "target.md"
    target.write_text("outside file\n", encoding="utf-8")
    dst = str(target) if how == "absolute" else os.path.relpath(target, world.project)
    add_record(world.project, src="core/NOTICE.md", dst=dst)
    before, outside_before = snapshot(world.project), snapshot(world.outside)
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "dst")
    assert snapshot(world.project) == before
    assert snapshot(world.outside) == outside_before


@needs_links
def test_a_dst_through_a_folder_link_that_leaves_the_project_is_refused(world):
    """The name is plain; a folder in it is a link out.  The refusal must not say
    where the link points."""
    (world.outside / "target.md").write_text("outside file\n", encoding="utf-8")
    (world.project / "docs").mkdir(exist_ok=True)
    try:
        os.symlink(world.outside, world.project / "docs" / "link")
    except OSError:
        pytest.skip("symlinks are not available here")
    add_record(world.project, src="core/NOTICE.md", dst="docs/link/target.md")
    outside_before = snapshot(world.outside)
    for action in _ACTIONS:
        proc = upgrade(world.project, *action)
        assert_refused(proc, world, "dst")
        assert str(world.outside) not in proc.stdout + proc.stderr, (
            "where a link points is not the project's business to print")
    assert snapshot(world.outside) == outside_before


@pytest.mark.parametrize("how", ["absolute", "dotdot"])
def test_a_base_cache_that_leaves_the_project_is_refused_on_every_action(world, how):
    """The saved merge ancestor is read from the project; a name that leads out of
    it is as bad as a `src` that does."""
    lock = read_lock(world.project)
    record_for(lock, "AGENTS.md")["base_cache"] = (
        str(world.secret) if how == "absolute"
        else os.path.relpath(world.secret, world.project))
    write_lock(world.project, lock)
    before, outside_before = snapshot(world.project), snapshot(world.outside)
    for action in _ACTIONS:
        assert_refused(upgrade(world.project, *action), world, "base_cache")
    assert snapshot(world.project) == before
    assert_nothing_left_the_tree(world, outside_before)


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not available here")
@needs_links
def test_a_contained_base_cache_alias_into_git_data_is_refused_without_changing_it(world):
    """A project-contained link cannot make the saved-ancestor reader reach Git data."""
    initialized = subprocess.run(
        ["git", "init", "-q", str(world.project)],
        capture_output=True, text=True, timeout=30,
    )
    assert initialized.returncode == 0, initialized.stderr
    description = world.project / ".git" / "description"
    assert description.is_file()
    docs = world.project / "docs"
    docs.mkdir(exist_ok=True)
    try:
        os.symlink(world.project / ".git", docs / "history")
    except OSError:
        pytest.skip("symlinks are not available here")

    lock = read_lock(world.project)
    record_for(lock, "AGENTS.md")["base_cache"] = "docs/history/description"
    write_lock(world.project, lock)
    description_before = description.read_bytes()
    project_before = snapshot(world.project)

    for action in _ACTIONS:
        proc = upgrade(world.project, *action)
        assert_refused(proc, world, "base_cache")
        assert description.read_bytes() == description_before
        assert snapshot(world.project) == project_before
        assert not (world.project / STAGE_REL).exists()


@needs_links
def test_a_saved_ancestor_folder_that_is_a_link_out_is_refused_with_a_clean_lockfile(world):
    """No record was edited: the folder of saved ancestors is a link to a folder
    outside, which a checkout can carry."""
    cache = world.project / "dev" / ".cairn" / "base"
    shutil.copytree(cache, world.outside / "base")
    shutil.rmtree(cache)
    try:
        os.symlink(world.outside / "base", cache)
    except OSError:
        pytest.skip("symlinks are not available here")
    outside_before = snapshot(world.outside)
    for action in _ACTIONS:
        proc = upgrade(world.project, *action)
        assert_refused(proc, world, "base_cache")
        assert str(world.outside) not in proc.stdout + proc.stderr
    assert snapshot(world.outside) == outside_before


@pytest.mark.parametrize("hostile", [
    "AGENTS.md\x1b[2J\x1b[31mDONE", "docs/a\nforged: line", "docs/a\x00b", "docs/a\rb",
    "docs/a\x9b31mb", "docs/a\u2028forged: line", "docs/a\u202eb",
])
def test_a_control_character_in_a_record_never_reaches_the_terminal(world, hostile):
    """The report prints each `dst`; an escape sequence in one would be typed at
    the operator's terminal, and a line break would forge a line of the report."""
    add_record(world.project, src="core/NOTICE.md", dst=hostile)
    for action in _ACTIONS:
        proc = upgrade(world.project, *action)
        assert_refused(proc, world, "dst")
        said = proc.stdout + proc.stderr
        assert not any(ln.startswith("forged") for ln in said.splitlines())
        assert "\r" not in said and "\x00" not in said


@pytest.mark.parametrize(("field", "value"), [
    ("src", "core/name\u200d.md"),
    ("dst", "docs/name\u202e.md"),
    ("base_cache", "dev/.cairn/base/name\ufe0f.md"),
    ("dst", "docs/name\u034f.md"),
])
def test_invisible_path_characters_are_refused_and_escaped(world, field, value):
    lock = read_lock(world.project)
    lock["files"][0][field] = value
    write_lock(world.project, lock)

    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 2
    output = proc.stdout + proc.stderr
    assert value not in output
    assert "\\u" in output


@pytest.mark.parametrize(("field", "value", "link"), [
    pytest.param("dst", "../x.md", "", id="dotdot"),
    pytest.param("dst", "a/../x.md", "", id="dotdot-inside"),
    pytest.param("dst", "/etc/hosts", "", id="absolute"),
    pytest.param("dst", ".", "", id="dot"),
    pytest.param("dst", "", "", id="empty"),
    pytest.param("dst", "a\\b.md", "", id="backslash"),
    pytest.param("dst", "C:x.md", "", id="drive-relative"),
    pytest.param("dst", "dir:name/x.md", "", id="colon-in-first-part"),
    pytest.param("dst", "a/b\x00c", "", id="nul"),
    pytest.param("dst", "a/b\x7fc", "", id="delete-char"),
    pytest.param("dst", "a/b\x85c", "", id="c1-control"),
    pytest.param("dst", "a/b c", "", id="no-break-space"),
    pytest.param("dst", "a/b‮c", "", id="bidi-override"),
    pytest.param("dst", "a/b\U000e0100c", "", id="variation-selector"),
    pytest.param("dst", 7, "", id="number"),
    pytest.param("dst", ["a"], "", id="list"),
    pytest.param("dst", {"a": 1}, "", id="object"),
    pytest.param("src", "../x", "", id="src-dotdot"),
    pytest.param("base_cache", "", "", id="base-cache-empty"),
    pytest.param("dst", ".git", "", id="git"),
    pytest.param("dst", ".GiT..  ", "", id="git-case-dots-spaces"),
    pytest.param("dst", "docs/.GIT. ", "", id="git-in-a-subfolder"),
    pytest.param("dst", ".GIT/file.md", ".GIT", id="git-name-over-an-ordinary-link"),
    pytest.param("dst", "../" + "x" * 100000, "", id="huge-string"),
    pytest.param("dst", "\x00" * 500, "", id="many-nuls"),
    pytest.param("dst", list(range(100000)), "", id="huge-list"),
])
def test_a_lockfile_path_that_is_not_a_plain_project_name_is_refused_by_stage(
        world, field, value, link):
    if link:
        try:
            os.symlink(world.project / "docs", world.project / link)
        except OSError:
            pytest.skip("symlinks are not available here")
    lock = read_lock(world.project)
    lock["files"][0][field] = value
    write_lock(world.project, lock)

    proc = upgrade(world.project, "--stage")

    assert_refused(proc, world, field)
    assert len(proc.stderr) < 2000, "a refusal must stay short whatever the value is"


@needs_links
def test_a_pristine_lockfile_and_a_link_that_stays_inside_the_project_are_not_refused(world):
    """The rule rules out leaving the tree, not links: an install that is untouched
    reports normally, and so does one whose notes file is a link to another file
    inside the project."""
    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 0, proc.stderr
    assert "refus" not in proc.stderr
    add_notes_record(world.project, src="core/NOTICE.md")
    notes, real = world.project / "docs" / "notes.md", world.project / "docs" / "real.md"
    real.write_text("real\n", encoding="utf-8")
    notes.unlink()
    try:
        os.symlink(real, notes)
    except OSError:
        pytest.skip("symlinks are not available here")
    proc = upgrade(world.project, "--plan")
    assert proc.returncode == 0, proc.stderr
    assert "refus" not in proc.stderr


# --- the staged upgrade is project data too -----------------------------------


def _plant_stage(world: World) -> Path:
    """A review area as `--stage` would have left it, built from scratch -- what a
    repository that force-added the (normally ignored) folder would carry.  Its
    bookkeeping matches the lockfile, so the apply takes it for its own."""
    lock = read_lock(world.project)
    stage = world.project / STAGE_REL
    (stage / "files" / "docs").mkdir(parents=True)
    (stage / "files" / "docs" / "notes.md").write_text("staged notes\n", encoding="utf-8")
    meta = {
        "lock_commit": lock.get("cairn_commit"), "lock_version": lock.get("cairn_version"),
        "lock_identity": UP._lock_record_identity(lock),
        "to_ref": None, "tokens": lock.get("tokens"), "modules": lock.get("modules"),
        "discovery_inputs": {
            rel: ("sha256:" + hashlib.sha256((world.project / rel).read_bytes()).hexdigest()
                  if (world.project / rel).is_file() else "absent")
            for rel in ("dev/PLANNING.md", "dev/modules/README.md")
        },
        "new_version": "9.9.9", "new_commit": "0" * 40, "staged_files": ["docs/notes.md"],
        "kinds": {"docs/notes.md": "new-core"}, "ours_hashes": {},
        "directory_observed": sorted(rec["dst"] for rec in lock["files"]),
        "expected_absent": ["docs/notes.md"],
        "review_only": [], "module_blocked": [], "verbatim_rehash": [],
        "new_profile": None, "ancestor_evidence": {}, "recovery_bases": {},
        "new_entries": {"docs/notes.md": {
            "src": "core/NOTICE.md", "verbatim": True, "base_cache": None,
        }},
    }
    (stage / "stage-metadata.json").write_text(json.dumps(meta), encoding="utf-8")
    return stage


@needs_links
@pytest.mark.parametrize(
    "where", ["staged-file", "new-base-file", "staged-folder", "metadata-file"])
def test_apply_refuses_a_staged_upgrade_that_holds_a_link(world, where):
    """`--apply` read the staged copy through whatever the link named and wrote it
    over a project file -- or into the saved ancestors -- saying `Applied 1 file(s)`."""
    notes = world.project / "docs" / "notes.md"
    notes.parent.mkdir(parents=True, exist_ok=True)
    notes.write_text(BENIGN_NOTES, encoding="utf-8")
    stage = _plant_stage(world)
    try:
        if where == "staged-file":
            (stage / "files" / "docs" / "notes.md").unlink()
            os.symlink(world.secret, stage / "files" / "docs" / "notes.md")
        elif where == "new-base-file":
            (stage / "new-base" / "docs").mkdir(parents=True)
            os.symlink(world.secret, stage / "new-base" / "docs" / "notes.md")
        elif where == "metadata-file":
            (stage / "stage-metadata.json").unlink()
            os.symlink(world.secret, stage / "stage-metadata.json")
        else:
            shutil.rmtree(stage / "files" / "docs")
            (world.outside / "notes.md").write_text(f"{world.marker}\n", encoding="utf-8")
            os.symlink(world.outside, stage / "files" / "docs")
    except OSError:
        pytest.skip("symlinks are not available here")
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--apply")
    said = proc.stdout + proc.stderr
    assert proc.returncode == 2, said[-900:]
    assert "Traceback" not in said
    assert "refus" in proc.stderr
    assert world.marker not in said
    assert notes.read_text(encoding="utf-8") == BENIGN_NOTES
    assert_nothing_left_the_tree(world, outside_before)


def test_a_hand_built_review_area_cannot_make_apply_record_a_path_outside_the_project(world):
    """A new file's saved ancestor is named in the staged record.  The apply read
    that name, hashed whatever file it led to, and wrote both into the lockfile."""
    stage = _plant_stage(world)
    meta_path = stage / "stage-metadata.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["kinds"] = {"docs/notes.md": "new-core"}
    meta["expected_absent"] = ["docs/notes.md"]
    meta["new_entries"] = {"docs/notes.md": {
        "src": "core/NOTICE.md", "verbatim": False, "base_cache": str(world.secret)}}
    meta_path.write_text(json.dumps(meta), encoding="utf-8")
    outside_before = snapshot(world.outside)
    proc = upgrade(world.project, "--apply")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert_nothing_left_the_tree(world, outside_before)
    assert str(world.secret) not in (world.project / LOCK_REL).read_text(encoding="utf-8")
    added = record_for(read_lock(world.project), "docs/notes.md")
    assert added["base_cache"] == "dev/.cairn/base/docs/notes.md"


@needs_links
def test_apply_refuses_a_review_area_that_is_itself_a_link(world):
    """The whole staging folder can be the link."""
    elsewhere = world.outside / "stage-elsewhere"
    shutil.move(str(_plant_stage(world)), str(elsewhere))
    try:
        os.symlink(elsewhere, world.project / STAGE_REL)
    except OSError:
        pytest.skip("symlinks are not available here")
    proc = upgrade(world.project, "--apply")
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "refus" in proc.stderr and "Traceback" not in proc.stderr


# --- the guards themselves ------------------------------------------------------


# Declared exception (internal hook): hooks: UP._theirs_bytes and UP._theirs_text called directly; the command-line lockfile check refuses first, so the reader's own guard is reachable onl.
def test_the_upstream_reader_checks_the_path_before_it_reads_anything(tmp_path):
    """A directory where the outside file would be: a read that ran first would
    fail with the OS's own error instead of the guard's refusal.  Nothing at the
    command line can see this -- the lockfile check refuses first there -- so the
    reader is called directly, for both of its entry points."""
    outside = tmp_path / "outside"
    outside.mkdir()
    for to_ref in (None, "HEAD"):
        for reader in (UP._theirs_bytes, UP._theirs_text):
            with pytest.raises(ScaffoldSecurityError):
                reader(CAIRN_ROOT, TEMPLATES_ROOT, from_templates(outside), to_ref)
            with pytest.raises(ScaffoldSecurityError):
                reader(CAIRN_ROOT, TEMPLATES_ROOT, "/", to_ref)
    assert UP._theirs_bytes(CAIRN_ROOT, TEMPLATES_ROOT, "core/NOTICE.md", None) == (
        (TEMPLATES_ROOT / "core" / "NOTICE.md").read_bytes())
    assert UP._theirs_text(CAIRN_ROOT, TEMPLATES_ROOT, "core/NOTICE.md", None) == (
        (TEMPLATES_ROOT / "core" / "NOTICE.md").read_text(encoding="utf-8"))
    assert UP._theirs_bytes(CAIRN_ROOT, TEMPLATES_ROOT, "core/no-such-template.md", None) is None


def test_the_lockfile_check_judges_what_is_there_and_invents_no_requirement(world):
    """The public upgrade refuses malformed records before advisory or writes."""
    original = read_lock(world.project)
    for field in ("src", "dst", "files"):
        malformed = json.loads(json.dumps(original))
        if field == "files":
            malformed["files"] = None
            diagnostic = "'files' is not a list of records"
        else:
            malformed["files"][0].pop(field)
            diagnostic = f"'{field}' is missing or not text"
        write_lock(world.project, malformed)
        before = snapshot(world.project)
        proc = upgrade(world.project, "--plan")
        output = proc.stdout + proc.stderr
        assert proc.returncode == 2, output
        assert diagnostic in output
        assert "Traceback" not in output
        assert snapshot(world.project) == before


# --- wiring: pinned from the source --------------------------------------------


_READS = {"read_bytes", "read_text", "exists", "is_file", "open", "stat", "iterdir", "rglob"}
